# Is the fit of the mixed model the REML optimum (PLAN.md, section 10.2)? The model is fitted again from 60 starting values of the
# rater covariance. Same model and optimizer as code/mixed_models.R: depth ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID), REML, bobyqa.
# Usage: Rscript multistart.R <long.csv> <llm> <a> <b> [<llm> <a> <b> ...]
suppressPackageStartupMessages({library(lme4); library(emmeans); library(pbkrtest)})
emm_options(lmerTest.limit = 1e5, pbkrtest.limit = 1e5)
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1], stringsAsFactors = TRUE); d$prompt_ID <- as.factor(d$prompt_ID); d$rater_ID <- as.factor(d$rater_ID)
cases <- matrix(args[-1], ncol = 3, byrow = TRUE)
quiet <- function(e) suppressWarnings(suppressMessages(e))
for (k in seq_len(nrow(cases))) {
  L <- cases[k, 1]; a <- cases[k, 2]; b <- cases[k, 3]
  x <- droplevels(d[d$llm == L & d$condition %in% c(a, b), ]); x$c2 <- as.numeric(x$condition == a)
  f <- depth ~ c2 + (1 + c2 | rater_ID) + (1 + c2 | prompt_ID)
  ctrl <- lmerControl(optimizer = "bobyqa", calc.derivs = TRUE, optCtrl = list(maxfun = 1e6))
  m0 <- quiet(lmer(f, data = x, REML = TRUE, control = ctrl))
  th0 <- getME(m0, "theta"); nm <- names(th0); ir <- grep("rater_ID", nm); ip <- grep("prompt_ID", nm)
  grid <- expand.grid(r11 = c(0, 0.02, 0.1, 0.4), r21 = c(-0.4, -0.1, 0, 0.1, 0.4), r22 = c(0, 0.05, 0.3))
  res <- list()
  for (i in seq_len(nrow(grid))) {
    st <- th0; st[ir] <- as.numeric(grid[i, ]); st[ip] <- c(1, 0, 1)
    m <- tryCatch(quiet(lmer(f, data = x, REML = TRUE, control = ctrl, start = list(theta = st))), error = function(e) NULL)
    if (is.null(m)) next
    m2 <- tryCatch(quiet(update(m, start = list(theta = getME(m, "theta")))), error = function(e) m)   # one restart from the end point
    if (as.numeric(logLik(m2)) > as.numeric(logLik(m))) m <- m2
    res[[length(res) + 1]] <- list(ll = as.numeric(logLik(m)), m = m)
  }
  ll <- sapply(res, function(z) z$ll); best <- res[[which.max(ll)]]$m
  # confirm the best with other optimizers started from it
  alt <- sapply(c("Nelder_Mead", "nloptwrap"), function(o) as.numeric(logLik(quiet(update(best, control = lmerControl(optimizer = o), start = list(theta = getME(best, "theta")))))))
  vc <- as.data.frame(VarCorr(best)); v0 <- as.data.frame(VarCorr(m0))
  g <- function(v, grp, v1, v2 = NA) { z <- v[v$grp == grp & v$var1 == v1 & (if (is.na(v2)) is.na(v$var2) else (!is.na(v$var2) & v$var2 == v2)), "sdcor"]; if (length(z)) z else NA }
  s <- function(m) summary(contrast(emmeans(m, ~ c2, at = list(c2 = c(0, 1)), lmer.df = "kenward-roger"), "trt.vs.ctrl"), infer = TRUE)
  s0 <- s(m0); sb <- s(best)
  cat(sprintf("\n%s %s - %s: %d starts; REML logLik: protocol start %.4f | best %.4f | spread over starts %.4f (number within 1e-4 of best: %d) | other optimizers from the best: %s\n",
              L, a, b, length(ll), as.numeric(logLik(m0)), max(ll), max(ll) - min(ll), sum(ll > max(ll) - 1e-4), paste(sprintf("%.4f", alt), collapse = ", ")))
  cat(sprintf("   protocol start: rater SD intercept %.4f slope %.4f corr %s | b %.4f [%.4f, %.4f] df %.2f p %.4f\n", g(v0, "rater_ID", "(Intercept)"), g(v0, "rater_ID", "c2"), format(g(v0, "rater_ID", "(Intercept)", "c2"), digits = 3), s0$estimate, s0$lower.CL, s0$upper.CL, s0$df, s0$p.value))
  cat(sprintf("   best fit:       rater SD intercept %.4f slope %.4f corr %s | b %.4f [%.4f, %.4f] df %.2f p %.4f\n", g(vc, "rater_ID", "(Intercept)"), g(vc, "rater_ID", "c2"), format(g(vc, "rater_ID", "(Intercept)", "c2"), digits = 3), sb$estimate, sb$lower.CL, sb$upper.CL, sb$df, sb$p.value))
}
