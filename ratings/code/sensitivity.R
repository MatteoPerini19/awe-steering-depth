# Sensitivity analyses of PLAN.md, section 10.7, for depth and the primary contrasts (awe vs no steering, awe vs joy):
#   rater fixed:  depth ~ condition * rater_ID + (1 + condition | prompt_ID)
#   family fixed: depth ~ condition * family + (1 + condition | rater_ID) + (1 + condition | prompt_ID)
# REML, bobyqa; the condition effect averaged over raters (or families) from emmeans with Kenward-Roger degrees of freedom. For the
# family model, also the condition effect within each family, from the same fit (PLAN.md, section 10.7).
# Usage: Rscript sensitivity.R <long_depth_panel.csv> <long_depth_family.csv> <output.csv>
suppressPackageStartupMessages({library(lme4); library(emmeans); library(pbkrtest)})
emm_options(lmerTest.limit = 1e5, pbkrtest.limit = 1e5)
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1], stringsAsFactors = TRUE); f <- read.csv(args[2], stringsAsFactors = TRUE)
ctrl <- lmerControl(optimizer = "bobyqa", calc.derivs = TRUE, optCtrl = list(maxfun = 1e6))
rows <- list()
one <- function(x, form, label, L, a, b, by_family = FALSE) {
  x <- droplevels(x[x$llm == L & x$condition %in% c(a, b), ]); x$condition <- relevel(x$condition, ref = b)
  w <- character(0)
  m <- withCallingHandlers(lmer(form, data = x, REML = TRUE, control = ctrl),
                           warning = function(e) { w <<- c(w, conditionMessage(e)); invokeRestart("muffleWarning") },
                           message = function(e) { w <<- c(w, conditionMessage(e)); invokeRestart("muffleMessage") })
  ctr <- contrast(emmeans(m, ~ condition, lmer.df = "kenward-roger"), "trt.vs.ctrl", ref = b)
  s <- summary(ctr, infer = TRUE)
  rows[[length(rows) + 1]] <<- data.frame(analysis = label, llm = L, a = a, b = b, estimate = s$estimate, ci_low = s$lower.CL, ci_high = s$upper.CL,
    df = s$df, p = s$p.value, singular = isSingular(m, tol = 1e-4), warnings = if (length(w)) gsub("\n", " ", paste(unique(w), collapse = " | ")) else "none",
    n = nrow(x), n_raters = nlevels(x$rater_ID))
  if (by_family) {
    sf <- summary(contrast(emmeans(m, ~ condition | family, lmer.df = "kenward-roger"), "trt.vs.ctrl", ref = b), infer = TRUE)
    for (i in seq_len(nrow(sf))) {
      fam <- as.character(sf$family[i]); xf <- x[x$family == fam, ]
      rows[[length(rows) + 1]] <<- data.frame(analysis = paste0(label, ", within the ", fam, " raters"), llm = L, a = a, b = b,
        estimate = sf$estimate[i], ci_low = sf$lower.CL[i], ci_high = sf$upper.CL[i], df = sf$df[i], p = sf$p.value[i],
        singular = isSingular(m, tol = 1e-4), warnings = if (length(w)) gsub("\n", " ", paste(unique(w), collapse = " | ")) else "none",
        n = nrow(xf), n_raters = length(unique(as.character(xf$rater_ID))))
    }
  }
}
for (L in levels(d$llm)) for (pr in list(c("awe", "baseline"), c("awe", "joy"))) {
  one(d, depth ~ condition * rater_ID + (1 + condition | prompt_ID), "rater as a fixed factor", L, pr[1], pr[2])
  one(f, depth ~ condition * family + (1 + condition | rater_ID) + (1 + condition | prompt_ID), "rater family as a fixed factor", L, pr[1], pr[2], by_family = TRUE)
}
res <- do.call(rbind, rows); write.csv(res, args[3], row.names = FALSE); print(res, digits = 3)
