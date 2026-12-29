# The mixed models of the three studies. For every steered model, rating and pair of conditions:
#   rating ~ condition + (1 + condition | rater) + (1 + condition | message)
# REML, Satterthwaite degrees of freedom; estimates, intervals and p values from the estimated marginal means.
# Usage, from the paper's folder:  Rscript scripts/02_mixed_models.R <main|nll|words|style> [cores]
suppressPackageStartupMessages({ library(lme4); library(lmerTest); library(afex); library(emmeans); library(parallel) })
emm_options(lmerTest.limit = 1e5, pbkrtest.limit = 1e5)
args <- commandArgs(trailingOnly = TRUE)
what <- if (length(args)) args[1] else "main"
cores <- if (length(args) > 1) as.integer(args[2]) else 4L

d <- read.csv(gzfile("analysis/ratings.csv.gz"), stringsAsFactors = FALSE)
d$cell <- paste(d$study, d$model, d$dose, sep = "|")
if (what != "main") {
  r <- read.csv(gzfile("analysis/replies.csv.gz"), stringsAsFactors = FALSE)
  r$cell <- paste(r$study, r$model, r$dose, sep = "|")
  k <- match(paste(d$cell, d$message, d$condition), paste(r$cell, r$message, r$condition))
  stopifnot(!anyNA(k))
  d$covariate <- r[[what]][k]
  d <- d[!is.na(d$covariate), ]
  if (what != "words") d <- d[d$rating == "depth", ]
}
others <- list("1" = c("joy", "curiosity", "amusement", "random", "signflip"),
               "2" = c("amusement", "permuted", "narrative_awe"),
               "3" = c("joy", "calm", "fear", "random_clips", "narrative_awe"))
jobs <- list()
for (cl in unique(d$cell)) {
  s <- strsplit(cl, "|", fixed = TRUE)[[1]][1]
  o <- others[[s]]
  pairs <- c(list(c("awe", "none")), lapply(o, function(x) c("awe", x)), lapply(o, function(x) c(x, "none")))
  if (s == "2" && what == "main") pairs <- c(pairs, list(c("awe_films", "none"), c("awe_others", "none")))
  for (q in unique(d$rating)) for (p in pairs) jobs[[length(jobs) + 1]] <- list(cell = cl, rating = q, a = p[1], b = p[2])
}

fit <- function(j) {
  x <- d[d$cell == j$cell & d$rating == j$rating & d$condition %in% c(j$a, j$b), ]
  both <- names(which(rowSums(table(x$message, x$condition) > 0) == 2))
  x <- x[x$message %in% both, ]
  x$condition <- relevel(factor(x$condition), ref = j$b)
  contrasts(x$condition) <- contr.treatment(2)
  x$rater <- factor(x$rater); x$message <- factor(x$message)
  form <- value ~ condition + (1 + condition | rater) + (1 + condition | message)
  if (what != "main") { x$z <- x$covariate - mean(x$covariate); form <- update(form, . ~ . + z) }
  w <- character(0)
  m <- withCallingHandlers(
    mixed(form, data = x, type = 3, method = "S", test_intercept = TRUE, check_contrasts = FALSE, progress = FALSE,
          control = lmerControl(optimizer = "bobyqa", calc.derivs = TRUE, optCtrl = list(maxfun = 1e6))),
    warning = function(e) { w <<- c(w, conditionMessage(e)); invokeRestart("muffleWarning") },
    message = function(e) { w <<- c(w, trimws(conditionMessage(e))); invokeRestart("muffleMessage") })
  fm <- m$full_model
  conv <- c(fm@optinfo$conv$lme4$messages, fm@optinfo$warnings)
  conv <- conv[!grepl("singular", conv, ignore.case = TRUE)]
  e <- emmeans(fm, ~ condition, lmer.df = "satterthwaite")
  k <- contrast(e, "trt.vs.ctrl", ref = j$b); s <- summary(k); ci <- confint(k); em <- summary(e)
  vc <- as.data.frame(VarCorr(fm))
  slope <- function(g) sum(vc$vcov[vc$grp == g & is.na(vc$var2) & grepl("^condition", vc$var1)])
  pm <- tapply(x$value, list(x$message, x$condition), mean); dp <- pm[, j$a] - pm[, j$b]
  part <- strsplit(j$cell, "|", fixed = TRUE)[[1]]
  data.frame(study = part[1], model = part[2], dose = part[3], rating = j$rating, a = j$a, b = j$b,
             estimate = s$estimate, se = s$SE, df = s$df, t = s$t.ratio, p = s$p.value, ci_low = ci$lower.CL, ci_high = ci$upper.CL,
             mean_a = em$emmean[em$condition == j$a], mean_b = em$emmean[em$condition == j$b],
             d_z = mean(dp) / sd(dp), raw_diff = mean(dp), sd_rater_slope = sqrt(slope("rater")), sd_message_slope = sqrt(slope("message")),
             sigma = sigma(fm), d_model = s$estimate / sqrt(slope("rater") + slope("message") + 2 * sigma(fm)^2),
             singular = isSingular(fm, tol = 1e-4), convergence = if (length(conv)) paste(conv, collapse = " | ") else "none",
             covariate = what, slope_covariate = if (what == "main") NA else fixef(fm)[["z"]],
             n_ratings = nrow(x), n_messages = nlevels(x$message), n_raters = nlevels(x$rater), stringsAsFactors = FALSE)
}
res <- mclapply(jobs, fit, mc.cores = cores, mc.preschedule = FALSE)
bad <- vapply(res, function(r) !is.data.frame(r), logical(1))
if (any(bad)) { print(res[bad][1:min(3, sum(bad))]); stop(sum(bad), " models failed") }
res <- do.call(rbind, res)
write.csv(res, sprintf("analysis/mixed_%s.csv", what), row.names = FALSE)
cat(sprintf("%s: %d models; singular %d; with a convergence message %d\n", what, nrow(res), sum(res$singular), sum(res$convergence != "none")))
