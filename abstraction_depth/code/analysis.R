# Rated depth at equal abstraction: the depth ratings of the awe-steering study (nine raters) analysed with the ratings of
# abstraction of the same replies (six raters) and the concreteness of their words as covariates.
#
#   Rscript code/analysis.R <repository> <abstraction_six_raters_dir> <output_dir>
#
# <repository>                 the public repository of the study (awe-steering-depth): ratings/analysis/long_{depth,r1,P,C2}_panel.csv,
#                              one row per reply and rater, nine raters
# <abstraction_six_raters_dir> ../abstraction/ratings/analysis_six_raters: panel_means_by_reply.csv (per reply:
#                              the mean of the six raters on the five ratings of abstraction, and the mean concreteness of its content
#                              words) and ratings_long.csv (one row per reply and rater)
# <output_dir>                 where the results are written
#
# Models: those of fit_pair() of ../poetic_language/code/analysis.R: afex::mixed, type 3, method "S"
# (Satterthwaite), REML, optimizer bobyqa; outcome ~ condition [+ covariate] + (1 + condition | rater_ID) + (1 + condition | prompt_ID);
# b, 95% CI and p from emmeans with Satterthwaite degrees of freedom. The covariate is a property of the reply (the same for every
# rater of depth), centred on its mean over the replies of the two conditions.
suppressPackageStartupMessages({library(lme4); library(afex); library(emmeans)})
options(width = 230, digits = 4, warn = 1)
emm_options(lmerTest.limit = 1e6, pbkrtest.limit = 1e6)
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 3)
repo <- args[1]; adir <- args[2]; out <- args[3]
dir.create(out, showWarnings = FALSE, recursive = TRUE)
sink(file.path(out, "analysis_output.txt"), split = TRUE)

NINE <- c("sonnet", "haiku", "opus", "luna", "terra", "sol", "carbon", "argon", "hydrogen")
SIX <- c("sonnet", "haiku", "opus", "luna", "terra", "sol")
LLMS <- c("qwen3_4b", "smollm3_3b")
CONDS <- c("baseline", "awe", "joy", "curiosity", "amusement", "random", "signflip")
PAIRS <- list(c("awe", "baseline"), c("awe", "joy"), c("joy", "baseline"))
STUDY <- c(depth = "depth", r1 = "depth with no definition", P = "principles", C2 = "complexity")
COVS <- c("intangible_content", "underlying_structure", "conc")
RATED <- c("intangible_content", "underlying_structure")
B <- 2000; SEED <- 20261212

sha <- function(f) sub(" .*", "", system2("shasum", c("-a", "256", shQuote(f)), stdout = TRUE))
cat("Inputs (SHA-256)\n")
files <- c(file.path(repo, "ratings", "analysis", sprintf("long_%s_panel.csv", names(STUDY))),
           file.path(adir, "panel_means_by_reply.csv"), file.path(adir, "ratings_long.csv"))
for (f in files) cat(" ", sha(f), f, "\n")
cat("repository commit:", system2("git", c("-C", shQuote(repo), "rev-parse", "HEAD"), stdout = TRUE), "\n")
print(sessionInfo())

# ---------------------------------------------------------------- data
study <- lapply(names(STUDY), function(o) {
  x <- read.csv(file.path(repo, "ratings", "analysis", sprintf("long_%s_panel.csv", o)), stringsAsFactors = FALSE)
  names(x)[3] <- "y"; stopifnot(setequal(unique(x$rater_ID), NINE), nrow(x) > 15000); x
})
names(study) <- names(STUDY)
panel <- read.csv(file.path(adir, "panel_means_by_reply.csv"), stringsAsFactors = FALSE)
long <- read.csv(file.path(adir, "ratings_long.csv"), stringsAsFactors = FALSE)
stopifnot(nrow(panel) == 1680, nrow(long) == 1680 * 6, setequal(unique(long$rater_ID), SIX), !anyNA(panel[, c(COVS, names(STUDY))]),
          !anyNA(long[, RATED]), setequal(unique(panel$condition), CONDS))
rk <- function(d) paste(d$llm, d$prompt_ID, d$condition)
# the panel means of abstraction are the means of the six raters of ratings_long.csv
chk <- aggregate(long[, RATED], by = long[, c("llm", "prompt_ID", "condition")], FUN = mean)
stopifnot(max(abs(as.matrix(chk[match(rk(panel), rk(chk)), RATED]) - as.matrix(panel[, RATED]))) < 1e-9)
# the study's panel means in that file are the means of the nine raters of the repository
for (o in names(STUDY)) {
  pm <- aggregate(y ~ llm + prompt_ID + condition, study[[o]], mean)
  stopifnot(max(abs(pm$y[match(rk(panel), rk(pm))] - panel[[o]])) < 1e-9)
}

# ---------------------------------------------------------------- helpers
quiet_mixed <- function(f, x) {
  w <- character(0)
  m <- withCallingHandlers(
    mixed(f, data = x, type = 3, method = "S", test_intercept = TRUE, check_contrasts = FALSE, progress = FALSE,
          control = lmerControl(optimizer = "bobyqa")),
    warning = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleWarning") },
    message = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleMessage") })
  conv <- w[grepl("converge|Hessian|degenerate|eigenvalue", w, ignore.case = TRUE) & !grepl("singular", w)]
  list(m = m, conv = paste(unique(trimws(conv)), collapse = " | "), singular = isSingular(m$full_model, tol = 1e-4))
}
two_level <- function(v, ref) { v <- relevel(factor(v), ref = ref); contrasts(v) <- contr.treatment(2); v }
icc_cm <- function(M) {  # consistency of the mean of the raters
  M <- M[complete.cases(M), , drop = FALSE]; n <- nrow(M); k <- ncol(M)
  gm <- mean(M); SSR <- k * sum((rowMeans(M) - gm)^2); SSC <- n * sum((colMeans(M) - gm)^2)
  SSE <- sum((M - gm)^2) - SSR - SSC
  MSR <- SSR / (n - 1); MSE <- SSE / ((n - 1) * (k - 1))
  (MSR - MSE) / MSR
}
show <- function(x) print(format(x, digits = 3), row.names = FALSE)

fit_pair <- function(d, a, b, cv = character(0)) {
  x <- droplevels(d[d$condition %in% c(a, b) & !is.na(d$y), ])
  x$condition <- two_level(x$condition, b)
  x$prompt_ID <- factor(x$prompt_ID); x$rater_ID <- factor(x$rater_ID)
  for (v in cv) x[[v]] <- x[[v]] - mean(tapply(x[[v]], paste(x$prompt_ID, x$condition), mean))
  f <- quiet_mixed(reformulate(c("condition", cv, "(1 + condition | rater_ID)", "(1 + condition | prompt_ID)"), "y"), x)
  m <- f$m
  e <- summary(pairs(emmeans(m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
  vc <- VarCorr(m$full_model)
  r <- data.frame(contrast = paste(a, "-", b), n = nrow(x), b = e$estimate, lo = e$lower.CL, hi = e$upper.CL, df = e$df, p = e$p.value,
                  sd_rater_slope = sqrt(vc$rater_ID[2, 2]), sd_prompt_slope = sqrt(vc$prompt_ID[2, 2]), singular = f$singular, convergence = f$conv,
                  slope = NA, slope_lo = NA, slope_hi = NA, slope_df = NA, slope_p = NA)
  if (length(cv) == 1) {
    s <- summary(m$full_model)$coefficients[cv, ]; q <- qt(.975, s[["df"]])
    r$slope <- s[["Estimate"]]; r$slope_lo <- s[["Estimate"]] - q * s[["Std. Error"]]; r$slope_hi <- s[["Estimate"]] + q * s[["Std. Error"]]
    r$slope_df <- s[["df"]]; r$slope_p <- s[["Pr(>|t|)"]]
  }
  r
}

# ---------------------------------------------------------------- 1. the study's contrasts at equal abstraction (covariate models)
cat("\n================ 1. THE STUDY'S MIXED MODEL ON ITS NINE RATERS, WITHOUT AND WITH A PROPERTY OF THE REPLY AS A COVARIATE\n")
rows <- list()
for (o in names(STUDY)) {
  x0 <- study[[o]]
  for (v in COVS) x0[[v]] <- panel[[v]][match(rk(x0), rk(panel))]
  stopifnot(!anyNA(x0[, COVS]))
  for (L in LLMS) for (p in PAIRS) for (cv in c(list(character(0)), as.list(COVS))) {
    r <- fit_pair(x0[x0$llm == L, ], p[1], p[2], cv)
    rows[[length(rows) + 1]] <- cbind(outcome = o, llm = L, covariate = if (length(cv)) cv else "none", r)
  }
}
cov <- do.call(rbind, rows)
stopifnot(nrow(cov) == length(STUDY) * 2 * length(PAIRS) * (1 + length(COVS)))
show(cov[, c("outcome", "llm", "contrast", "covariate", "n", "b", "lo", "hi", "df", "p", "slope", "slope_lo", "slope_hi", "singular", "convergence")])
write.csv(cov, file.path(out, "depth_with_abstraction_covariate.csv"), row.names = FALSE)

# ---------------------------------------------------------------- 2. per-message differences, corrected for the unreliability of the covariate
cat("\n================ 2. PER-MESSAGE DIFFERENCES: difference in the outcome (nine raters) regressed on the difference in the rating of\n")
cat("                 abstraction (six raters) over the 120 messages; corrected = slope divided by the reliability of that difference\n")
cat("                 (consistency of the mean of the six raters' differences); bootstrap 95% interval, ", B, " resamples of messages\n", sep = "")
wide6 <- function(d, v) {
  w <- reshape(d[, c("prompt_ID", "rater_ID", v)], idvar = "prompt_ID", timevar = "rater_ID", direction = "wide")
  M <- as.matrix(w[, paste0(v, ".", SIX)]); rownames(M) <- w$prompt_ID; M
}
set.seed(SEED)
pm_rows <- list()
for (L in LLMS) for (p in PAIRS) for (o in c("depth", "r1")) for (v in RATED) {
  a <- panel[panel$llm == L & panel$condition == p[1], ]; b <- panel[panel$llm == L & panel$condition == p[2], ]
  b <- b[match(a$prompt_ID, b$prompt_ID), ]
  dd <- a[[o]] - b[[o]]; dv <- a[[v]] - b[[v]]
  D <- wide6(long[long$llm == L & long$condition == p[1], ], v)[a$prompt_ID, ] - wide6(long[long$llm == L & long$condition == p[2], ], v)[a$prompt_ID, ]
  stopifnot(max(abs(rowMeans(D) - dv)) < 1e-9)
  fit <- function(i) {
    m <- lm(dd[i] ~ dv[i]); rel <- icc_cm(D[i, , drop = FALSE]); sl <- unname(coef(m)[2]); slc <- if (rel >= .5) sl / rel else NA
    c(intercept = unname(coef(m)[1]), slope = sl, rel = rel, slope_corr = slc, intercept_corr = mean(dd[i]) - slc * mean(dv[i]))
  }
  est <- fit(seq_along(dd)); ci <- confint(lm(dd ~ dv))
  boot <- t(replicate(B, fit(sample.int(length(dd), replace = TRUE))))
  q <- function(z) quantile(z, c(.025, .975), na.rm = TRUE)
  nm <- dv <= 0
  pm_rows[[length(pm_rows) + 1]] <- data.frame(
    llm = L, contrast = paste(p, collapse = " - "), outcome = o, covariate = v, messages = length(dd), mean_outcome_diff = mean(dd), mean_covariate_diff = mean(dv),
    intercept = est[["intercept"]], intercept_lo = ci[1, 1], intercept_hi = ci[1, 2], slope = est[["slope"]], slope_lo = ci[2, 1], slope_hi = ci[2, 2],
    reliability_of_covariate_diff = est[["rel"]], intercept_corrected = est[["intercept_corr"]], ic_lo = q(boot[, "intercept_corr"])[1], ic_hi = q(boot[, "intercept_corr"])[2],
    slope_corrected = est[["slope_corr"]], boot_share_reliability_below_.50 = mean(boot[, "rel"] < .5),
    messages_covariate_not_higher = sum(nm), covariate_diff_in_those = mean(dv[nm]), outcome_diff_in_those = mean(dd[nm]), outcome_diff_in_those_lo = t.test(dd[nm])$conf.int[1], outcome_diff_in_those_hi = t.test(dd[nm])$conf.int[2])
}
per_msg <- do.call(rbind, pm_rows)
show(per_msg)
write.csv(per_msg, file.path(out, "per_message_regression.csv"), row.names = FALSE)

# ---------------------------------------------------------------- 3. the conditions in one plane
cat("\n================ 3. CONDITION MEANS, AND THE LINE THROUGH THE SIX CONDITIONS OTHER THAN AWE\n")
plane <- aggregate(panel[, c(RATED, "abstract", "generality", "cross_domain_comparison", "conc", "depth", "r1", "P", "C2")], by = panel[, c("llm", "condition")], FUN = mean)
plane <- plane[order(match(plane$llm, LLMS), match(plane$condition, CONDS)), ]
pl <- do.call(rbind, lapply(LLMS, function(L) do.call(rbind, lapply(c("depth", "r1"), function(o) do.call(rbind, lapply(RATED, function(v) {
  x <- plane[plane$llm == L, ]; others <- x[x$condition != "awe", ]; aw <- x[x$condition == "awe", ]
  m <- lm(reformulate(v, o), others); pr <- predict(m, aw, interval = "prediction")
  data.frame(llm = L, outcome = o, covariate = v, slope_six_conditions = unname(coef(m)[2]), intercept_six_conditions = unname(coef(m)[1]), R2_six = summary(m)$r.squared,
             awe_covariate = aw[[v]], awe_observed = aw[[o]], awe_predicted = pr[1, "fit"], awe_above_line = aw[[o]] - pr[1, "fit"],
             prediction_lo = pr[1, "lwr"], prediction_hi = pr[1, "upr"])
}))))))
show(plane); show(pl)
write.csv(plane, file.path(out, "condition_means_plane.csv"), row.names = FALSE)
write.csv(pl, file.path(out, "awe_against_line_of_other_conditions.csv"), row.names = FALSE)
sink()
