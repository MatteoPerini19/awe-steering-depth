# The slopes of the covariate in the models of PLAN.md, section 8.4.2, with poetic style as the covariate, at full precision.
# code/analysis.R wrote them rounded to three decimals (column 'slope' of analysis/depth_with_poeticness_covariate.csv), which does
# not settle a rounding to two decimals when the third is 5. Written for the Supplementary
# Materials of the paper. The models are those of fit_pair() in code/analysis.R (same data, centring, formula and settings); the
# script stops unless the estimates of condition and the rounded slopes agree with analysis/depth_with_poeticness_covariate.csv.
#
#   Rscript code/covariate_slopes.R <repository> analysis
#
# <repository>  the public repository of the study (awe-steering-depth), as for code/analysis.R
# Writes analysis/covariate_slopes.csv.

suppressPackageStartupMessages({library(lme4); library(afex); library(emmeans)})
emm_options(lmerTest.limit = 1e6, pbkrtest.limit = 1e6)
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2)
repo <- args[1]; a <- args[2]
panel <- read.csv(file.path(a, "panel_means_replies.csv"), stringsAsFactors = FALSE)
cov <- read.csv(file.path(a, "depth_with_poeticness_covariate.csv"), stringsAsFactors = FALSE)
stopifnot(nrow(panel) == 1680)
rk <- function(d) paste(d$llm, d$prompt_ID, d$condition)
two_level <- function(v, ref) { v <- relevel(factor(v), ref = ref); contrasts(v) <- contr.treatment(2); v }
NINE <- c("sonnet", "haiku", "opus", "luna", "terra", "sol", "carbon", "argon", "hydrogen")
PRIMARY <- list(c("awe", "baseline"), c("awe", "joy"))

rows <- list()
for (o in c("depth", "r1", "P", "C2")) {
  x0 <- read.csv(file.path(repo, "ratings", "analysis", sprintf("long_%s_panel.csv", o)), stringsAsFactors = FALSE)
  names(x0)[3] <- "y"; stopifnot(setequal(unique(x0$rater_ID), NINE), nrow(x0) > 15000)
  x0$poetic_style <- panel$poetic_style[match(rk(x0), rk(panel))]
  stopifnot(!anyNA(x0$poetic_style))
  for (L in c("qwen3_4b", "smollm3_3b")) for (p in PRIMARY) {
    x <- droplevels(x0[x0$llm == L & x0$condition %in% p & !is.na(x0$y), ])
    x$condition <- two_level(x$condition, p[2]); x$prompt_ID <- factor(x$prompt_ID); x$rater_ID <- factor(x$rater_ID)
    x$poetic_style <- x$poetic_style - mean(tapply(x$poetic_style, paste(x$prompt_ID, x$condition), mean))
    m <- suppressMessages(suppressWarnings(mixed(y ~ condition + poetic_style + (1 + condition | rater_ID) + (1 + condition | prompt_ID),
                                                 data = x, type = 3, method = "S", test_intercept = TRUE, check_contrasts = FALSE,
                                                 progress = FALSE, control = lmerControl(optimizer = "bobyqa"))))
    e <- summary(pairs(emmeans(m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
    s <- summary(m$full_model)$coefficients["poetic_style", ]
    q <- qt(.975, s[["df"]])
    r <- data.frame(outcome = o, llm = L, contrast = paste(p, collapse = " - "), n = nrow(x), b = e$estimate, lo = e$lower.CL,
                    hi = e$upper.CL, slope = s[["Estimate"]], slope_lo = s[["Estimate"]] - q * s[["Std. Error"]],
                    slope_hi = s[["Estimate"]] + q * s[["Std. Error"]], slope_df = s[["df"]], slope_p = s[["Pr(>|t|)"]])
    ref <- cov[cov$outcome == o & cov$llm == L & cov$contrast == r$contrast & cov$covariate == "poetic_style", ]
    stopifnot(nrow(ref) == 1, ref$n == r$n, abs(ref$b - r$b) < 1e-6, abs(ref$lo - r$lo) < 1e-6, abs(ref$hi - r$hi) < 1e-6)
    v3 <- as.numeric(regmatches(ref$slope, gregexpr("-?[0-9]+\\.[0-9]{3}", ref$slope))[[1]][1:3])
    stopifnot(all(abs(v3 - c(r$slope, r$slope_lo, r$slope_hi)) <= 0.0005 + 1e-9))
    rows[[length(rows) + 1]] <- r
    cat(sprintf("%-6s %-11s %-15s b = %.4f  slope = %.6f [%.6f, %.6f]\n", o, L, r$contrast, r$b, r$slope, r$slope_lo, r$slope_hi))
  }
}
out <- do.call(rbind, rows)
stopifnot(nrow(out) == 16)
write.csv(out, file.path(a, "covariate_slopes.csv"), row.names = FALSE)
cat("written:", file.path(a, "covariate_slopes.csv"), "\n")
