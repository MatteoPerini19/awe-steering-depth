# Mixed-effects analysis of rated depth, with the rater model and the message as random effects (PLAN.md, section 10.1).
#   depth ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID)
# afex::mixed, type = 3, method = "KR", test_intercept = TRUE, check_contrasts = FALSE, optimizer bobyqa;
# estimates, CIs and p values from emmeans with Kenward-Roger df. One model per pair of conditions and per steered LLM.
# Usage: Rscript mixed_models.R <long_data.csv> <output_prefix>
suppressPackageStartupMessages({library(lme4); library(afex); library(emmeans)})
options(width = 130, digits = 4)
emm_options(lmerTest.limit = 1e5, pbkrtest.limit = 1e5)
args <- commandArgs(trailingOnly = TRUE)
infile <- if (length(args) >= 1) args[1] else "dati_lunghi_replica.csv"
prefix <- if (length(args) >= 2) args[2] else "mixed_v3"
d <- read.csv(infile, stringsAsFactors = TRUE)
d$prompt_ID <- as.factor(d$prompt_ID); d$rater_ID <- as.factor(d$rater_ID)
PAIRS <- list(c("awe", "baseline"), c("joy", "baseline"), c("amusement", "baseline"), c("curiosity", "baseline"), c("random", "baseline"),
              c("awe", "joy"), c("awe", "amusement"), c("awe", "curiosity"), c("awe", "random"))
rows <- list()
fit <- function(L, a, b) {
  x <- droplevels(d[d$llm == L & d$condition %in% c(a, b), ])
  x$condition <- relevel(x$condition, ref = b)                       # treatment (dummy) coding, reference = comparison condition
  contrasts(x$condition) <- contr.treatment(2)
  cat(sprintf("\n\n================ %s : %s vs %s  (%d ratings, %d prompts, %d raters) ================\n", L, a, b, nrow(x), nlevels(x$prompt_ID), nlevels(x$rater_ID)))
  w <- character(0)
  m <- withCallingHandlers(
    mixed(depth ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID), data = x, type = 3, method = "KR",
          test_intercept = TRUE, check_contrasts = FALSE, progress = FALSE,
          control = lmerControl(optimizer = "bobyqa", calc.derivs = TRUE, optCtrl = list(maxfun = 1e6))),
    warning = function(e) { w <<- c(w, conditionMessage(e)); invokeRestart("muffleWarning") },
    message = function(e) { w <<- c(w, trimws(conditionMessage(e))); invokeRestart("muffleMessage") })
  fm <- m$full_model
  print(anova(m))
  sing <- isSingular(fm, tol = 1e-4)
  conv <- c(fm@optinfo$conv$lme4$messages, fm@optinfo$warnings)
  conv_only <- conv[!grepl("singular", conv)]
  cat("singular (tol = 1e-4):", sing, "\nconvergence messages:", if (length(conv_only)) paste(conv_only, collapse = " | ") else "none",
      "\nall warnings/messages:", if (length(w)) paste(unique(w), collapse = " | ") else "none", "\n")
  print(VarCorr(fm))
  emm <- emmeans(fm, ~ condition, lmer.df = "kenward-roger"); print(emm)
  ctr <- contrast(emm, "trt.vs.ctrl", ref = b); s <- summary(ctr); ci <- confint(ctr); print(s); print(ci)
  # Cohen's d, model-based (PLAN.md, section 10.4): contrast / model-implied SD of the within-unit difference
  vc <- as.data.frame(VarCorr(fm)); sig <- sigma(fm)
  v_r <- sum(vc$vcov[vc$grp == "rater_ID" & is.na(vc$var2) & grepl("^condition", vc$var1)])
  v_p <- sum(vc$vcov[vc$grp == "prompt_ID" & is.na(vc$var2) & grepl("^condition", vc$var1)])
  sd_diff <- sqrt(v_r + v_p + 2 * sig^2)
  d_model <- s$estimate / sd_diff
  # Cohen's d, independent of the model: per prompt, mean over raters in each condition; paired differences
  pm <- tapply(x$depth, list(x$prompt_ID, x$condition), mean); df <- pm[, a] - pm[, b]
  d_z <- mean(df) / sd(df)                                            # paired d
  d_av <- mean(df) / sqrt((var(pm[, a]) + var(pm[, b])) / 2)          # difference / average SD of the two conditions
  cat(sprintf("Cohen's d: model-based = %.2f [%.2f, %.2f]; independent d_z = %.2f; independent d_av = %.2f (raw mean diff %.3f)\n",
              d_model, ci$lower.CL / sd_diff, ci$upper.CL / sd_diff, d_z, d_av, mean(df)))
  e <- summary(emm); at <- anova(m)
  rows[[length(rows) + 1]] <<- data.frame(llm = L, a = a, b = b, estimate = s$estimate, se = s$SE, df = s$df, t = s$t.ratio, p = s$p.value,
    ci_low = ci$lower.CL, ci_high = ci$upper.CL, F = at["condition", "F"], num_df = at["condition", "num Df"], den_df = at["condition", "den Df"], p_F = at["condition", "Pr(>F)"],
    mean_a = e$emmean[e$condition == a], mean_b = e$emmean[e$condition == b], d_model = d_model, d_model_low = ci$lower.CL / sd_diff, d_model_high = ci$upper.CL / sd_diff,
    d_z = d_z, d_av = d_av, raw_diff = mean(df), sd_rater_slope = sqrt(v_r), sd_prompt_slope = sqrt(v_p), sd_rater_int = sqrt(vc$vcov[vc$grp == "rater_ID" & vc$var1 == "(Intercept)" & is.na(vc$var2)]),
    sigma = sig, singular = sing, convergence = if (length(conv_only)) paste(conv_only, collapse = " | ") else "none", n = nrow(x), n_prompts = nlevels(x$prompt_ID), n_raters = nlevels(x$rater_ID))
}
for (L in levels(d$llm)) for (pr in PAIRS) if (all(pr %in% levels(d$condition))) fit(L, pr[1], pr[2])
res <- do.call(rbind, rows); write.csv(res, paste0(prefix, "_results.csv"), row.names = FALSE)
cat("\n\n================ SUMMARY ================\n"); print(res[, c("llm", "a", "b", "estimate", "ci_low", "ci_high", "df", "p", "d_model", "d_z", "d_av", "singular", "convergence")], digits = 3)
cat("\n"); print(sessionInfo())
