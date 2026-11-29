# Likelihood-ratio test of condition for the linear model (PLAN.md, section 10.6), for rating 1 and the primary contrasts:
# ML fits of rating ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID) with and without the fixed effect of
# condition (same random effects), bobyqa. Usage: Rscript lrt_linear.R <long_r1_panel.csv> <output.csv>
suppressPackageStartupMessages(library(lme4))
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1], stringsAsFactors = TRUE)
ctrl <- lmerControl(optimizer = "bobyqa", calc.derivs = TRUE, optCtrl = list(maxfun = 1e6))
rows <- list()
for (L in levels(d$llm)) for (pr in list(c("awe", "baseline"), c("awe", "joy"))) {
  x <- droplevels(d[d$llm == L & d$condition %in% pr, ]); x$c2 <- as.numeric(x$condition == pr[1])
  m1 <- suppressMessages(lmer(depth ~ c2 + (1 + c2 | rater_ID) + (1 + c2 | prompt_ID), data = x, REML = FALSE, control = ctrl))
  m0 <- suppressMessages(lmer(depth ~ 1 + (1 + c2 | rater_ID) + (1 + c2 | prompt_ID), data = x, REML = FALSE, control = ctrl))
  chi <- as.numeric(2 * (logLik(m1) - logLik(m0)))
  rows[[length(rows) + 1]] <- data.frame(llm = L, a = pr[1], b = pr[2], estimate_ML = unname(fixef(m1)["c2"]), lr_chisq = chi, df = 1,
                                         p_lr = pchisq(chi, 1, lower.tail = FALSE), singular_full = isSingular(m1, tol = 1e-4))
}
res <- do.call(rbind, rows); write.csv(res, args[2], row.names = FALSE); print(res, digits = 4)
