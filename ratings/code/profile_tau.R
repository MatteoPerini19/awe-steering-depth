# What the data say about the SD of the rater slope (tau), for one pair of conditions (PLAN.md, section 10.3):
#  (a) profile likelihood of tau, REML and ML: for each fixed tau the other six parameters are re-estimated;
#  (b) the Kenward-Roger interval of the condition effect that the mixed model gives when the variance components are
#      those of the fit constrained to that tau: at which tau does the interval reach zero?
# The model is that of code/mixed_models.R: depth ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID). No new model is fitted:
# this evaluates the same likelihood away from its maximum.
# Usage: Rscript profile_tau.R <long.csv> <llm> <a> <b> <tau_max> <tau_step> <tag>
suppressPackageStartupMessages({library(lme4); library(pbkrtest)})
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1], stringsAsFactors = TRUE); d$prompt_ID <- as.factor(d$prompt_ID); d$rater_ID <- as.factor(d$rater_ID)
L <- args[2]; a <- args[3]; b <- args[4]; tmax <- as.numeric(args[5]); tstep <- as.numeric(args[6]); tag <- args[7]
x <- droplevels(d[d$llm == L & d$condition %in% c(a, b), ]); x$c2 <- as.numeric(x$condition == a)
f <- depth ~ c2 + (1 + c2 | rater_ID) + (1 + c2 | prompt_ID)
n <- nrow(x); p <- 2
quiet <- function(e) suppressWarnings(suppressMessages(e))
setup <- function(REML) {
  lf <- quiet(lFormula(f, data = x, REML = REML)); dev <- do.call(mkLmerDevfun, lf); rho <- environment(dev)
  nm <- names(lf$reTrms$theta); if (is.null(nm)) nm <- unlist(lapply(names(lf$reTrms$cnms), function(g) paste(g, c("i", "is", "s"))))
  list(lf = lf, dev = dev, rho = rho, REML = REML)
}
grp <- function(S) names(S$lf$reTrms$cnms)                     # order of the grouping factors in theta
idx <- function(S, g) { k <- which(grp(S) == g); (3 * (k - 1) + 1):(3 * k) }
unprof <- function(S, theta, sigma) {                           # -2 log-likelihood at (theta, sigma), sigma not profiled out
  S$dev(theta); pw <- S$rho$resp$wrss() + S$rho$pp$sqrL(1); ld <- S$rho$pp$ldL2()
  if (S$REML) (n - p) * log(2 * pi * sigma^2) + ld + S$rho$pp$ldRX2() + pw / sigma^2 else n * log(2 * pi * sigma^2) + ld + pw / sigma^2
}
sig_hat <- function(S, theta) { S$dev(theta); pw <- S$rho$resp$wrss() + S$rho$pp$sqrL(1); sqrt(pw / (if (S$REML) n - p else n)) }
theta_of <- function(S, par) {                                  # par = (prompt 3, rater a, kappa, phi)
  th <- numeric(6); th[idx(S, "prompt_ID")] <- par[1:3]; th[idx(S, "rater_ID")] <- c(par[4], par[5] * cos(par[6]), par[5] * sin(par[6])); th
}
best_free <- function(S) {                                      # unconstrained optimum from several starts
  best <- NULL
  for (r1 in c(0.02, 0.3, 0.8)) for (r2 in c(-0.3, 0, 0.3)) for (r3 in c(0.02, 0.3)) {
    st <- numeric(6); st[idx(S, "prompt_ID")] <- c(1, 0, 1); st[idx(S, "rater_ID")] <- c(r1, r2, r3)
    lo <- rep(-Inf, 6); lo[c(idx(S, "prompt_ID")[c(1, 3)], idx(S, "rater_ID")[c(1, 3)])] <- 0
    o <- quiet(optim(st, S$dev, method = "L-BFGS-B", lower = lo, control = list(maxit = 2000, factr = 1e3)))
    o <- quiet(optim(o$par, S$dev, method = "L-BFGS-B", lower = lo, control = list(maxit = 2000, factr = 10)))
    if (is.null(best) || o$value < best$value) best <- o
  }
  best
}
constrained <- function(S, tau, warm) {                         # minimum of -2 logLik over the other parameters, SD of the rater slope fixed at tau
  lo <- c(0, -Inf, 0, 0, 1e-5, 0); up <- c(Inf, Inf, Inf, Inf, 20, pi)
  if (tau == 0) {
    obj <- function(q) { th <- numeric(6); th[idx(S, "prompt_ID")] <- q[1:3]; th[idx(S, "rater_ID")] <- c(q[4], 0, 0); S$dev(th) }
    best <- NULL
    for (a0 in c(0.01, 0.3, 0.8)) { o <- quiet(optim(c(1, 0, 1, a0), obj, method = "L-BFGS-B", lower = lo[1:4], control = list(maxit = 2000, factr = 10))); if (is.null(best) || o$value < best$value) best <- o }
    return(list(value = best$value, par = c(best$par, 0, pi / 2)))
  }
  obj <- function(q) unprof(S, theta_of(S, q), tau / q[5])
  starts <- list()
  s0 <- 0.5
  for (a0 in c(0.01, 0.4)) for (ph in c(0.02, pi / 2, pi - 0.02)) starts[[length(starts) + 1]] <- c(1, 0, 1, a0, tau / s0, ph)
  if (!is.null(warm)) starts[[length(starts) + 1]] <- pmin(pmax(c(warm[1:4], max(warm[5], 1e-3), warm[6]), lo), up)
  best <- NULL
  for (st in starts) {
    o <- quiet(optim(st, obj, method = "L-BFGS-B", lower = lo, upper = up, control = list(maxit = 3000, factr = 1e3)))
    o <- quiet(optim(o$par, obj, method = "L-BFGS-B", lower = lo, upper = up, control = list(maxit = 3000, factr = 10)))
    if (is.null(best) || o$value < best$value) best <- o
  }
  best
}
kr_at <- function(S, theta) {                                   # the model object at these variance parameters, and its Kenward-Roger interval
  fv <- S$dev(theta)
  m <- mkMerMod(S$rho, list(par = theta, fval = fv, conv = 0, feval = 1, message = "fixed"), S$lf$reTrms, fr = S$lf$fr,
                mc = quote(lmer(formula = depth ~ c2 + (1 + c2 | rater_ID) + (1 + c2 | prompt_ID), data = x, REML = TRUE)))
  Lc <- matrix(c(0, 1), nrow = 1); Va <- vcovAdj(m); est <- as.numeric(Lc %*% fixef(m)); se <- sqrt(as.numeric(Lc %*% as.matrix(Va) %*% t(Lc)))
  df <- Lb_ddf(Lc, vcov(m), Va); t <- qt(.975, df)
  vc <- as.data.frame(VarCorr(m)); sd_s <- vc$sdcor[vc$grp == "rater_ID" & vc$var1 == "c2" & is.na(vc$var2)]
  c(est = est, se = se, df = df, lo = est - t * se, hi = est + t * se, sd_slope = sd_s, sigma = sigma(m))
}
SR <- setup(TRUE); SM <- setup(FALSE)
fr <- best_free(SR); fm <- best_free(SM)
k0 <- kr_at(SR, fr$par)
cat(sprintf("%s %s - %s | REML optimum: -2logLik %.4f (logLik %.4f); SD of the rater slope %.4f; b %.4f [%.4f, %.4f], df %.2f\n", L, a, b, fr$value, -fr$value / 2, k0["sd_slope"], k0["est"], k0["lo"], k0["hi"], k0["df"]))
taus <- seq(0, tmax, by = tstep); out <- NULL; wr <- NULL; wm <- NULL
for (tau in taus) {
  cr <- constrained(SR, tau, wr); cm <- constrained(SM, tau, wm); wr <- cr$par; wm <- cm$par
  th <- if (tau == 0) { z <- numeric(6); z[idx(SR, "prompt_ID")] <- cr$par[1:3]; z[idx(SR, "rater_ID")] <- c(cr$par[4], 0, 0); z } else theta_of(SR, cr$par)
  k <- kr_at(SR, th)
  out <- rbind(out, data.frame(tau = tau, D_REML = cr$value - fr$value, D_ML = cm$value - fm$value, est = k["est"], lo = k["lo"], hi = k["hi"], df = k["df"], sd_slope_at_fit = k["sd_slope"], row.names = NULL))
}
out$D_REML <- out$D_REML - min(0, min(out$D_REML)); out$D_ML <- out$D_ML - min(0, min(out$D_ML))
write.csv(out, paste0("profile_", tag, ".csv"), row.names = FALSE)
cross_up <- function(tv, y, level) { i <- which.min(y); j <- which(y > level & seq_along(y) > i)[1]; if (is.na(j)) return(NA); tv[j - 1] + (level - y[j - 1]) / (y[j] - y[j - 1]) * (tv[j] - tv[j - 1]) }
cross_dn <- function(tv, y, level) { i <- which.min(y); j <- rev(which(y > level & seq_along(y) < i))[1]; if (is.na(j)) return(0); tv[j] + (y[j] - level) / (y[j] - y[j + 1]) * (tv[j + 1] - tv[j]) }
zero <- { j <- which(out$lo <= 0)[1]; if (is.na(j)) NA else if (j == 1) 0 else out$tau[j - 1] + out$lo[j - 1] / (out$lo[j - 1] - out$lo[j]) * (out$tau[j] - out$tau[j - 1]) }
cat(sprintf("   profile likelihood, REML: minimum at tau = %.2f; 95%% interval (3.84) [%.3f, %.3f]; upper bound at 2.71: %.3f\n", out$tau[which.min(out$D_REML)], cross_dn(out$tau, out$D_REML, 3.841), cross_up(out$tau, out$D_REML, 3.841), cross_up(out$tau, out$D_REML, 2.706)))
cat(sprintf("   profile likelihood, ML:   minimum at tau = %.2f; 95%% interval (3.84) [%.3f, %.3f]; upper bound at 2.71: %.3f\n", out$tau[which.min(out$D_ML)], cross_dn(out$tau, out$D_ML, 3.841), cross_up(out$tau, out$D_ML, 3.841), cross_up(out$tau, out$D_ML, 2.706)))
cat(sprintf("   Kenward-Roger interval of the difference reaches zero at tau = %s\n", if (is.na(zero)) paste0("more than ", tmax) else sprintf("%.3f", zero)))
sel <- out[round(out$tau / tstep) %% max(1, round(0.05 / tstep)) == 0, ]
print(format(sel, digits = 3), row.names = FALSE)
