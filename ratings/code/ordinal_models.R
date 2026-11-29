# Ordinal mixed models for the ratings that are a single whole number from 1 to 7 (PLAN.md, section 10.6).
#   rating ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID)
# ordinal::clmm, logit link, flexible thresholds, Laplace approximation. One model per pair of conditions and per steered
# model, with the pairs, the treatment coding and the reference (the comparison condition) of code/mixed_models.R.
# Reported per model:
#   - the log odds ratio of a higher rating under condition a than under b, and the odds ratio;
#   - a 95% profile-likelihood interval for it: the condition effect is held at each value through an offset and every other
#     parameter (thresholds, random-effect SDs and correlations) is estimated again; the bounds are where twice the drop in
#     log-likelihood reaches the 95% point of chi-square with 1 df;
#   - the likelihood-ratio test of condition, against the same model without the fixed effect of condition;
#   - the difference in expected rating for a typical rater and message (random effects at zero; the quantity of
#     emmeans' mode "mean.class", computed directly from the thresholds and the coefficient), for reading on the
#     1-7 scale; it is a point estimate (no Wald interval is reported);
#   - convergence (code, largest gradient, condition number of the Hessian), warnings, and estimates on the boundary
#     (a random-effect SD below 1e-3 or a correlation beyond +/-0.995).
# Optimizer: nlminb with iteration limits raised from its defaults (150 iterations, 200 evaluations) to 10,000 and 20,000,
# as the linear model runs bobyqa with maxfun = 1e6 (ucminf cannot fit these models).
# Each profile point is fitted from the default start and from the nearest point already fitted, and the higher
# log-likelihood is kept; a point neither reaches is approached in eight steps from the nearest one. The fit without the
# fixed effect of condition is the profile point at 0. If a profile point lies above the full fit, the full model is
# fitted again from it. The random effects are never changed. The expected ratings are computed from the thresholds and the coefficient, which does not
# need the Hessian (emmeans needs it, and it can be undefined at the boundary).
# A fit that does not converge (this changes the numerical method only: the model, its random effects, the link, the
# outcome's coding and the data stay as they are):
#   - a fit has converged when its optimizer reports success and the largest absolute gradient over the parameters that are
#     not on a bound is below 0.002 (lme4's default tolerance);
#   - full model: if the first fit (nlminb from clmm's default start, then from the second start) has not converged, the same
#     objective (ordinal's Laplace approximation of the log-likelihood, as clmm computes it) is minimized by four optimizers,
#     each from the default and the second start: nlminb with ten times the iterations, bobyqa (minqa), Nelder-Mead (lme4) and
#     BOBYQA (nloptr); then by nlminb with ten times the iterations from ten random starts (fixed seed; random-effect SDs
#     between 0.1 and 3, the other covariance parameters between -1 and 1; thresholds and coefficient from the model without
#     random effects). The fit with the highest log-likelihood among those that converge is kept; if none converges, the model
#     is reported as not converged. Every attempt is written to <output_prefix>_attempts.csv;
#   - a profile point, or the fit without the fixed effect of condition, whose two first fits both fail is fitted by the
#     same four optimizers from the nearest point already fitted, and the highest log-likelihood among those that converge is
#     kept; if none converges, the usual continuation follows.
# Usage: Rscript ordinal_models.R <long_data.csv> <output_prefix> [cores] [tests]
#   With "tests" as the fourth argument only the tests of the hypothesis are fitted (awe vs baseline, awe vs joy).
suppressPackageStartupMessages({library(ordinal); library(parallel)})
options(width = 140, digits = 5)
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1], stringsAsFactors = TRUE)
prefix <- args[2]
cores <- if (length(args) >= 3) as.integer(args[3]) else 8
d$prompt_ID <- as.factor(d$prompt_ID); d$rater_ID <- as.factor(d$rater_ID)
stopifnot(all(d$depth == round(d$depth)), all(d$depth >= 1 & d$depth <= 7))
PAIRS <- list(c("awe", "baseline"), c("joy", "baseline"), c("amusement", "baseline"), c("curiosity", "baseline"), c("random", "baseline"),
              c("awe", "joy"), c("awe", "amusement"), c("awe", "curiosity"), c("awe", "random"))
if (length(args) >= 4 && args[4] == "tests") PAIRS <- PAIRS[c(1, 6)]
CRIT <- qchisq(0.95, 1)
outdir <- paste0(prefix, "_per_model"); dir.create(outdir, showWarnings = FALSE)

CTRL <- clmm.control(method = "nlminb", iter.max = 10000, eval.max = 20000)
CONV_TOL <- 0.002                        # largest absolute gradient of a converged fit (lme4's default tolerance)
BIG <- 1e10                              # objective where the Laplace approximation cannot be evaluated (alternative optimizers)

# Alternative optimizers for a fit that does not converge: each minimizes the objective that clmm minimizes, over the same
# parameters and bounds; convergence = 0 when the optimizer reports success.
OPTS <- list(
  nlminb_more = function(par, fn, lower) {
    r <- nlminb(par, fn, lower = lower, control = list(iter.max = 1e5, eval.max = 2e5))
    list(par = r$par, convergence = r$convergence, message = r$message) },
  bobyqa = function(par, fn, lower) {
    r <- minqa::bobyqa(par, fn, lower = lower, control = list(maxfun = 1e6, rhobeg = 0.1, rhoend = 1e-8))
    list(par = r$par, convergence = r$ierr, message = r$msg) },
  nelder_mead = function(par, fn, lower) {
    r <- lme4::Nelder_Mead(fn, par, lower = lower, control = list(maxfun = 1e6))
    list(par = r$par, convergence = r$convergence, message = r$message) },
  nloptr_bobyqa = function(par, fn, lower) {
    r <- nloptr::nloptr(par, fn, lb = lower, opts = list(algorithm = "NLOPT_LN_BOBYQA", maxeval = 1e6, xtol_rel = 1e-10, ftol_abs = 1e-10))
    list(par = r$solution, convergence = if (r$status > 0) 0L else r$status, message = r$message) })

# clmm with another optimizer: ordinal's clmm, whose fitting step (clmm.fit.env) is replaced by the same step with the
# optimizer given; everything else (model frame, random-effect terms, Laplace approximation, gradient, Hessian) is ordinal's.
make_clmm <- function(opt) {
  e <- new.env(parent = asNamespace("ordinal")); e$OPT <- opt; e$BIG <- BIG
  fit_env <- function(rho, control = list(), method = "nlminb", Hess = FALSE) {
    lwr <- c(-Inf, 0)[parConstraints(rho) + 1]
    fn <- function(par) { v <- tryCatch(getNLA(rho, par), error = function(e) NA_real_); if (is.na(v) || !is.finite(v)) BIG else v }
    fit <- tryCatch(OPT(getPar.clmm(rho), fn, lwr), error = function(e) NULL)
    if (is.null(fit) || !all(is.finite(fit$par))) stop("the optimizer stopped with an error", call. = FALSE)
    obj <- fn(fit$par)
    if (obj >= BIG) stop("the objective cannot be evaluated at the optimizer's solution", call. = FALSE)
    fit$objective <- obj
    setPar.clmm(rho, fit$par); nllFast.u(rho); update.u(rho)
    names(rho$ST) <- names(rho$dims$nlev.re)
    res <- list(coefficients = fit$par[1:rho$dims$nfepar], ST = rho$ST, logLik = -obj, dims = rho$dims, u = rho$u,
                optRes = fit, fitted.values = rho$fitted, L = rho$L, Zt = rho$Zt)
    if (rho$allST1) {
      res$ranef <- rep.int(unlist(rho$ST), rho$dims$nlev.re) * rho$u
      res$condVar <- as.vector(diag(solve(rho$L)) * rep.int(unlist(rho$ST)^2, rho$dims$nlev.re))
    } else {
      Lambda <- getLambda(rho$ST, rho$dims$nlev.re)
      res$ranef <- Lambda %*% rho$u
      res$condVar <- tcrossprod(Lambda %*% solve(rho$L), Lambda)
    }
    bound <- as.logical(paratBoundary2(rho)); optpar <- fit$par[!bound]
    if (Hess) { gH <- deriv12(function(par) getNLA(rho, par, which = !bound), x = optpar); res$gradient <- gH$gradient; res$Hessian <- gH$Hessian }
    else res$gradient <- grad.ctr(function(par) getNLA(rho, par, which = !bound), x = optpar)
    res$Niter <- rho$Niter; res$neval <- rho$neval
    res
  }
  environment(fit_env) <- e; e$clmm.fit.env <- fit_env
  f <- ordinal::clmm; environment(f) <- e; f
}
CLMM_ALT <- lapply(OPTS, make_clmm)
converged <- function(m) !is.null(m) && isTRUE(as.integer(m$optRes$convergence) == 0L) && is.finite(as.numeric(logLik(m))) &&
  all(is.finite(m$gradient)) && max(abs(m$gradient)) < CONV_TOL

fit_one <- function(job) {
  L <- job[1]; a <- job[2]; b <- job[3]
  x <- droplevels(d[d$llm == L & d$condition %in% c(a, b), ])
  x$condition <- relevel(x$condition, ref = b)                       # treatment (dummy) coding, reference = comparison condition
  contrasts(x$condition) <- contr.treatment(2)
  x$y <- factor(x$depth, levels = sort(unique(x$depth)), ordered = TRUE)
  x$xa <- as.numeric(x$condition == a)
  msgs <- character(0)
  quiet <- function(expr) withCallingHandlers(expr,
    warning = function(e) { msgs <<- c(msgs, conditionMessage(e)); invokeRestart("muffleWarning") },
    message = function(e) { msgs <<- c(msgs, trimws(conditionMessage(e))); invokeRestart("muffleMessage") })
  last_err <- NA_character_
  fit_try <- function(form, dat, start = NULL, fitter = clmm) {
    last_err <<- NA_character_
    tryCatch(quiet(if (is.null(start)) fitter(form, data = dat, link = "logit", threshold = "flexible", control = CTRL)
                   else fitter(form, data = dat, link = "logit", threshold = "flexible", control = CTRL, start = start)),
             error = function(e) { msgs <<- c(msgs, conditionMessage(e)); last_err <<- conditionMessage(e); NULL })
  }
  FULL <- y ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID)
  OFF <- y ~ offset(off) + (1 + condition | rater_ID) + (1 + condition | prompt_ID)
  stpar <- function(m) { p <- m$optRes$par; p[-seq_len(length(m$alpha) + length(m$beta))] }
  t0 <- Sys.time()
  att <- data.frame()
  note <- function(optimizer, start, m, secs, err = last_err) {
    att <<- rbind(att, data.frame(llm = L, a = a, b = b, attempt = nrow(att) + 1, optimizer = optimizer, start = start,
      error = if (is.null(m)) err else NA_character_, code = if (is.null(m)) NA_integer_ else as.integer(m$optRes$convergence),
      loglik = if (is.null(m)) NA_real_ else as.numeric(logLik(m)), max_grad = if (is.null(m)) NA_real_ else max(abs(m$gradient)),
      converged = converged(m), seconds = round(secs, 1), kept = FALSE))
  }
  timed <- function(expr) { t <- Sys.time(); v <- expr; list(v = v, s = as.numeric(Sys.time() - t, units = "secs")) }
  start2 <- NULL
  second_start <- function() {
    # second start: the coefficient of the model without random effects; thresholds and random-effect
    # parameters from the fit with the condition effect held at that value
    mc <- tryCatch(clm(y ~ condition, data = x, link = "logit"), error = function(e) NULL)
    if (is.null(mc)) return(NULL)
    bg <- unname(coef(mc)[grep("^condition", names(coef(mc)))])
    x$off <- bg * x$xa
    mo <- fit_try(OFF, x)
    if (is.null(mo)) NULL else list(c(mo$alpha, bg), stpar(mo))
  }
  r <- timed(fit_try(FULL, x)); m1 <- r$v; note("nlminb (first)", "default", m1, r$s)
  if (is.null(m1)) {
    start2 <- second_start()
    if (!is.null(start2)) {
      r <- timed(fit_try(FULL, x, start2)); m1 <- r$v; note("nlminb (first)", "second", m1, r$s)
      if (!is.null(m1)) msgs <- c(msgs, "full model fitted from the second start")
    }
  }
  fit_method <- "first"
  if (!converged(m1)) {
    # the fit did not converge: the attempts of the rule above (28 November 2026)
    if (is.null(start2)) start2 <- second_start()
    cand <- list()
    for (o in names(OPTS)) for (s in c("default", "second")) {
      if (s == "second" && is.null(start2)) next
      r <- timed(fit_try(FULL, x, if (s == "second") start2 else NULL, CLMM_ALT[[o]])); note(o, s, r$v, r$s)
      cand[nrow(att)] <- list(r$v)
    }
    mc <- tryCatch(clm(y ~ condition, data = x, link = "logit"), error = function(e) NULL)
    if (!is.null(mc)) {
      con <- ordinal:::STconstraints(clmm(FULL, data = x, link = "logit", threshold = "flexible", doFit = FALSE)$ST)
      set.seed(20261128 + sum(utf8ToInt(paste(L, a, b))))
      for (k in 1:10) {
        st <- ifelse(con == 1, runif(length(con), 0.1, 3), runif(length(con), -1, 1))
        r <- timed(fit_try(FULL, x, list(c(mc$alpha, mc$beta), st), CLMM_ALT$nlminb_more)); note("nlminb_more", paste("random", k), r$v, r$s)
        cand[nrow(att)] <- list(r$v)
      }
    }
    if (converged(m1)) cand[[1]] <- m1
    ok_i <- which(vapply(seq_len(nrow(att)), function(i) i <= length(cand) && converged(cand[[i]]), TRUE))
    if (length(ok_i)) {
      best <- ok_i[which.max(att$loglik[ok_i])]
      att$kept[best] <- TRUE; m1 <- cand[[best]]
      fit_method <- paste0(att$optimizer[best], ", ", att$start[best], " start")
      msgs <- c(msgs, paste("first fit not converged; kept:", fit_method))
    } else m1 <- NULL
  } else att$kept[nrow(att)] <- TRUE
  if (nrow(att) > 1 || !att$kept[nrow(att)]) write.csv(att, file.path(outdir, sprintf("%s__%s_vs_%s_attempts.csv", L, a, b)), row.names = FALSE)
  if (is.null(m1)) stop("the full model did not converge: ", paste(unique(msgs), collapse = " | "))
  est <- unname(m1$beta[1]); ll1 <- as.numeric(logLik(m1))
  # Profile points: the fit at each fixed value of the condition effect. Each new point is fitted from the default start
  # and from the parameters of the nearest point already fitted; the higher log-likelihood is kept. If both fail, the
  # point is reached from the nearest one in eight steps, each started from the last (a continuation).
  pts <- data.frame(b0 = est, ll = ll1); fits <- list(list(alpha = m1$alpha, st = stpar(m1)))
  cache <- new.env(); n_cont <- 0; n_fail <- 0; n_warm_better <- 0; n_alt <- 0
  prof_fit <- function(b0, start) { x$off <- b0 * x$xa; fit_try(OFF, x, start) }
  prof <- function(b0) {
    key <- sprintf("%.8f", b0)
    if (!is.null(cache[[key]])) return(cache[[key]])
    j <- which.min(abs(pts$b0 - b0)); near <- fits[[j]]
    mw <- prof_fit(b0, list(near$alpha, near$st)); md <- prof_fit(b0, NULL)
    ok <- Filter(Negate(is.null), list(mw, md))
    if (!length(ok)) {
      # both first fits failed: the alternative optimizers from the nearest point
      alt <- lapply(names(OPTS), function(o) { x$off <- b0 * x$xa; fit_try(OFF, x, list(near$alpha, near$st), CLMM_ALT[[o]]) })
      alt <- Filter(converged, alt)
      if (length(alt)) { n_alt <<- n_alt + 1; ok <- alt }
    }
    if (!length(ok)) {
      cur <- near; bf <- pts$b0[j]; mm <- NULL
      for (s in 1:8) { mm <- prof_fit(bf + (b0 - bf) * s / 8, list(cur$alpha, cur$st)); if (is.null(mm)) break; cur <- list(alpha = mm$alpha, st = stpar(mm)) }
      if (is.null(mm)) { n_fail <<- n_fail + 1; cache[[key]] <- NA_real_; return(NA_real_) }
      n_cont <<- n_cont + 1; ok <- list(mm)
    }
    lls <- vapply(ok, function(m) as.numeric(logLik(m)), 0)
    if (!is.null(mw) && !is.null(md) && as.numeric(logLik(mw)) > as.numeric(logLik(md)) + 1e-6) n_warm_better <<- n_warm_better + 1
    m <- ok[[which.max(lls)]]
    pts <<- rbind(pts, data.frame(b0 = b0, ll = max(lls))); fits[[length(fits) + 1]] <<- list(alpha = m$alpha, st = stpar(m))
    cache[[key]] <- max(lls); max(lls)
  }
  co <- suppressWarnings(coef(summary(m1))); se <- unname(co[names(m1$beta)[1], "Std. Error"])
  f <- function(b0) { v <- prof(b0); if (is.na(v)) stop("profile fit failed"); 2 * (ll1 - v) - CRIT }
  bound <- function(dir) tryCatch({
    step <- if (is.finite(se)) max(4 * se, 0.25) else 0.5
    lo <- est; flo <- -CRIT; hi <- est + dir * step; fhi <- f(hi); k <- 0
    while (fhi < 0 && k < 8) { lo <- hi; flo <- fhi; k <- k + 1; hi <- est + dir * step * 2^k; fhi <- f(hi) }
    if (fhi < 0) NA_real_
    else if (dir > 0) uniroot(f, c(lo, hi), f.lower = flo, f.upper = fhi, tol = 1e-3)$root
    else uniroot(f, c(hi, lo), f.lower = fhi, f.upper = flo, tol = 1e-3)$root
  }, error = function(e) { msgs <<- c(msgs, paste("profile interval:", conditionMessage(e))); NA_real_ })
  refit <- "no"
  for (round in 1:2) {
    lower <- bound(-1); upper <- bound(+1)
    ll0 <- prof(0)                                                     # the fit without the fixed effect of condition
    if (max(pts$ll, na.rm = TRUE) <= ll1 + 1e-3) break
    # a profile point is above the full fit: refit the full model from that point, then recompute once
    j <- which.max(pts$ll)
    m1b <- fit_try(FULL, x, list(c(fits[[j]]$alpha, pts$b0[j]), fits[[j]]$st))
    if (is.null(m1b) || as.numeric(logLik(m1b)) <= ll1 + 1e-6) break
    m1 <- m1b; est <- unname(m1$beta[1]); ll1 <- as.numeric(logLik(m1)); refit <- "yes"
    co <- suppressWarnings(coef(summary(m1))); se <- unname(co[names(m1$beta)[1], "Std. Error"])
  }
  lr <- 2 * (ll1 - ll0)
  vals <- as.numeric(levels(x$y))                                    # expected rating at random effects of zero
  expected <- function(cond01) { cum <- plogis(m1$alpha - est * cond01); sum(vals * diff(c(0, cum, 1))) }
  ea <- expected(1); eb <- expected(0)
  e <- data.frame(condition = c(b, a), expected_rating = c(eb, ea))
  s1 <- suppressWarnings(summary(m1))
  vc <- VarCorr(m1)
  sdv <- function(g, i) unname(attr(vc[[g]], "stddev")[i])
  cr <- function(g) unname(attr(vc[[g]], "correlation")[1, 2])
  sds <- c(sdv("rater_ID", 1), sdv("rater_ID", 2), sdv("prompt_ID", 1), sdv("prompt_ID", 2))
  crs <- c(cr("rater_ID"), cr("prompt_ID"))
  boundary <- c(if (any(sds[1:2] < 1e-3) || abs(crs[1]) > 0.995) "rater" else NULL, if (any(sds[3:4] < 1e-3) || abs(crs[2]) > 0.995) "prompt" else NULL)
  secs <- as.numeric(Sys.time() - t0, units = "secs")
  sink(file.path(outdir, sprintf("%s__%s_vs_%s.txt", L, a, b)))
  cat(sprintf("================ %s : %s vs %s  (%d ratings, %d prompts, %d raters, %d rating levels) ================\n", L, a, b, nrow(x), nlevels(x$prompt_ID), nlevels(x$rater_ID), nlevels(x$y)))
  print(s1); cat("\nVarCorr:\n"); print(vc)
  cat(sprintf("\nLikelihood-ratio test of condition: logLik without the fixed effect %.4f, with it %.4f; chi-square(1) = %.4f, p = %.6g\n",
              ll0, ll1, lr, pchisq(lr, 1, lower.tail = FALSE)))
  cat(sprintf("\nprofile 95%% interval for the log odds ratio: [%.4f, %.4f]; %d profile points; highest profile log-likelihood %.4f against %.4f for the full fit; full model refitted from a profile point: %s\n",
              lower, upper, nrow(pts) - 1, max(pts$ll[-1], na.rm = TRUE), ll1, refit))
  cat(sprintf("profile fits reached by continuation: %d; profile points that failed: %d; points where the start from the nearest point gave the higher log-likelihood: %d\n", n_cont, n_fail, n_warm_better))
  cat(sprintf("full model: %s (%d attempts); profile points fitted by an alternative optimizer: %d\n", fit_method, nrow(att), n_alt))
  cat("\nexpected rating for a typical rater and message (random effects at zero):\n"); print(e)
  cat("\nwarnings/messages:", if (length(msgs)) paste(unique(msgs), collapse = " | ") else "none", "\n")
  sink()
  data.frame(llm = L, a = a, b = b, log_odds = est, se_wald = se, odds_ratio = exp(est), ci_low = lower, ci_high = upper,
             or_low = exp(lower), or_high = exp(upper), lr_chisq = lr, p_lr = pchisq(lr, 1, lower.tail = FALSE),
             expected_a = ea, expected_b = eb, expected_diff = ea - eb, sd_rater_int = sds[1], sd_rater_slope = sds[2],
             sd_prompt_int = sds[3], sd_prompt_slope = sds[4], cor_rater = crs[1], cor_prompt = crs[2],
             boundary = if (length(boundary)) paste(boundary, collapse = "+") else "none",
             convergence_code = m1$optRes$convergence, max_grad = s1$info$max.grad, cond_hessian = s1$info$cond.H, hessian_defined = is.finite(se),
             full_refitted_from_profile = refit, profile_points = nrow(pts) - 1, profile_continuations = n_cont, profile_failures = n_fail,
             profile_warm_start_better = n_warm_better, profile_alternative_optimizer = n_alt, profile_max_loglik = max(pts$ll[-1], na.rm = TRUE), full_loglik = ll1,
             fit_method = fit_method, attempts = nrow(att),
             profile_above_full = max(pts$ll[-1], na.rm = TRUE) > ll1 + 1e-3,
             warnings = if (length(msgs)) paste(unique(msgs), collapse = " | ") else "none",
             n = nrow(x), n_prompts = nlevels(x$prompt_ID), n_raters = nlevels(x$rater_ID), n_levels = nlevels(x$y), seconds = round(secs, 1))
}

jobs <- list()
for (L in levels(d$llm)) for (pr in PAIRS) if (all(pr %in% levels(d$condition))) jobs[[length(jobs) + 1]] <- c(L, pr[1], pr[2])
res <- mclapply(jobs, function(j) tryCatch(fit_one(j), error = function(e) data.frame(llm = j[1], a = j[2], b = j[3], error = conditionMessage(e))),
                mc.cores = cores, mc.preschedule = FALSE)
errs <- Filter(function(r) "error" %in% names(r), res)
# a model that does not converge is reported, not dropped silently, and does not stop the others
if (length(errs)) { fl <- do.call(rbind, errs); print(fl); write.csv(fl, paste0(prefix, "_failures.csv"), row.names = FALSE) }
ok <- Filter(function(r) !("error" %in% names(r)), res)
jobs <- jobs[vapply(res, function(r) !("error" %in% names(r)), TRUE)]
res <- do.call(rbind, ok)
write.csv(res, paste0(prefix, "_results.csv"), row.names = FALSE)
out <- file(paste0(prefix, "_output.txt"), "w")
for (j in jobs) writeLines(readLines(file.path(outdir, sprintf("%s__%s_vs_%s.txt", j[1], j[2], j[3]))), out)
af <- list.files(outdir, pattern = "_attempts[.]csv$", full.names = TRUE)
if (length(af)) write.csv(do.call(rbind, lapply(sort(af), read.csv)), paste0(prefix, "_attempts.csv"), row.names = FALSE)
writeLines(capture.output(sessionInfo()), out); close(out)
unlink(outdir, recursive = TRUE)
print(res[, c("llm", "a", "b", "log_odds", "ci_low", "ci_high", "p_lr", "expected_diff", "boundary", "convergence_code", "seconds")], digits = 3)
