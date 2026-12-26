# Analysis of the ratings of abstraction (PLAN.md, sections 7 and 8).
#
#   Rscript code/analysis.R <repository> <lexical_output_dir> <output_dir> [<scramble_seed>]
#
# <repository>          the public repository of the study (awe-steering-depth): the study's ratings by its nine raters,
#                       ratings/analysis/long_{P,C2,depth,r1}_panel.csv
# <lexical_output_dir>  ../analysis/output: specificity_by_reply.csv and concreteness_by_reply.csv (one row per reply)
# <output_dir>          where the results are written
# <scramble_seed>       only for the test of the code: the conditions are shuffled within every packet before any model
#
# Data: the kept answers judging/<set>/results/<a1|a2345>/<rater>/A/packet_NNN.json, joined to the keys judging/<set>/key/
# key_A.json. One row per reply and rater. Outcomes: abstract (a1); generality, underlying_structure, intangible_content,
# cross_domain_comparison (a2345); S_minus_T and G_minus_T, differences between two ratings of the same reply by the same rater.
#
# Models (MIXED_MODEL_PROTOCOL.md, with Satterthwaite degrees of freedom): afex::mixed, type 3, treatment coding with the
# comparison condition as reference, optimizer bobyqa, REML; one model per pair of conditions, per steered model and per
# outcome: outcome ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID); b, 95% CI and p from emmeans.
# The sections below follow PLAN.md, section 8.
#
# Raters: the environment variable RATERS, a comma-separated list (PLAN.md, section 8); with no list, the three
# Claude raters. With raters of two families, section 8.12 (family of the rater) and the agreement between the families are added.
#   RATERS=sonnet,haiku,opus,luna,terra,sol Rscript code/analysis.R <repository> <lexical_output_dir> <output_dir>

suppressPackageStartupMessages({library(jsonlite); library(lme4); library(afex); library(emmeans)})
options(width = 220, digits = 4, warn = 1)
emm_options(lmerTest.limit = 1e6, pbkrtest.limit = 1e6)
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) %in% 3:4)
repo <- args[1]; lex_dir <- args[2]; out <- args[3]
scramble <- if (length(args) == 4) as.integer(args[4]) else NA
HERE <- normalizePath(file.path(dirname(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))), ".."))
dir.create(out, showWarnings = FALSE, recursive = TRUE)

SETS <- c(qwen3_4b = "rep_qwen3_4b", smollm3_3b = "rep_smollm3_3b")
RATERS <- strsplit(Sys.getenv("RATERS", "sonnet,haiku,opus"), ",")[[1]]
FAMILY <- c(sonnet = "Anthropic", haiku = "Anthropic", opus = "Anthropic", luna = "OpenAI", terra = "OpenAI", sol = "OpenAI")
stopifnot(length(RATERS) >= 2, !anyDuplicated(RATERS), all(RATERS %in% names(FAMILY)))
API <- c("luna", "terra", "sol")
NR <- length(RATERS)
CONDS <- c("baseline", "awe", "joy", "curiosity", "amusement", "random", "signflip")
PAIRS <- list(c("awe", "baseline"), c("awe", "joy"), c("joy", "baseline"), c("amusement", "baseline"),
              c("curiosity", "baseline"), c("random", "baseline"), c("awe", "amusement"), c("awe", "curiosity"),
              c("awe", "random"))
PRIMARY <- PAIRS[1:2]
SCORES <- list(a1 = "abstract", a2345 = c("generality", "underlying_structure", "intangible_content", "cross_domain_comparison"))
RATINGS <- unlist(SCORES, use.names = FALSE)
OUTCOMES <- c(RATINGS, "S_minus_T", "G_minus_T")
LABEL <- c(abstract = "abstract, no definition (a1)", generality = "generality (G)", underlying_structure = "underlying structure (S)",
           intangible_content = "intangible content (T)", cross_domain_comparison = "comparison with another domain (X)",
           S_minus_T = "S - T", G_minus_T = "G - T")
HINT <- "steer\\w*|\\bawe\\b|activation|\\bvector"

# ---------------------------------------------------------------- data
key <- do.call(rbind, lapply(names(SETS), function(L) {
  k <- fromJSON(file.path(HERE, "judging", SETS[[L]], "key", "key_A.json"))
  stopifnot(nrow(k) == 840, all(k$model == L))
  k$llm <- L; k
}))
if (!is.na(scramble)) {
  set.seed(scramble)
  key$condition <- ave(key$condition, key$llm, key$packet_id, FUN = function(v) v[sample.int(length(v))])
}
texts <- do.call(rbind, lapply(names(SETS), function(L) {
  fs <- list.files(file.path(HERE, "judging", SETS[[L]], "packets", "A"), pattern = "^packet_\\d{3}\\.json$", full.names = TRUE)
  stopifnot(length(fs) == 120)
  do.call(rbind, lapply(fs, function(f) {
    p <- fromJSON(f, simplifyVector = FALSE)
    data.frame(llm = L, packet_id = p$packet_id, code = vapply(p$groups[[1]]$replies, `[[`, "", "code"),
               text = vapply(p$groups[[1]]$replies, `[[`, "", "text"))
  }))
}))
read_results <- function(set, inst, rater) {
  dir <- file.path(HERE, "judging", set, "results", inst, rater, "A")
  fs <- list.files(dir, pattern = "^packet_\\d{3}\\.json$", full.names = TRUE)
  if (!length(fs)) return(NULL)
  do.call(rbind, lapply(fs, function(f) {
    d <- fromJSON(f, simplifyVector = FALSE)
    x <- data.frame(packet_id = sub("\\.json$", "", basename(f)), code = vapply(d$ratings, `[[`, "", "code"))
    for (k in SCORES[[inst]]) x[[k]] <- vapply(d$ratings, function(r) as.numeric(r[[k]]), numeric(1))
    x
  }))
}
long <- do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(RATERS, function(r) {
  x <- key[key$llm == L, c("packet_id", "code", "prompt_id", "condition")]
  for (inst in names(SCORES)) {
    res <- read_results(SETS[[L]], inst, r)
    if (is.null(res)) { for (k in SCORES[[inst]]) x[[k]] <- NA_real_ } else x <- merge(x, res, by = c("packet_id", "code"), all.x = TRUE)
  }
  data.frame(llm = L, packet_id = x$packet_id, code = x$code, prompt_ID = x$prompt_id, condition = x$condition, rater_ID = r,
             x[, RATINGS])
}))))
long$S_minus_T <- long$underlying_structure - long$intangible_content
long$G_minus_T <- long$generality - long$intangible_content
stopifnot(nrow(long) == 1680 * length(RATERS))
write.csv(long, file.path(out, "ratings_long.csv"), row.names = FALSE)

lex <- read.csv(file.path(lex_dir, "specificity_by_reply.csv"), stringsAsFactors = FALSE)
lex$n_words <- read.csv(file.path(lex_dir, "concreteness_by_reply.csv"), stringsAsFactors = FALSE)$n_words[
  match(paste(lex$llm, lex$prompt_ID, lex$condition),
        with(read.csv(file.path(lex_dir, "concreteness_by_reply.csv"), stringsAsFactors = FALSE), paste(llm, prompt_ID, condition)))]
stopifnot(nrow(lex) == 1680, !anyNA(lex[, c("conc", "spec_wn", "spec_norm", "overlap", "n_words")]))
rk <- function(d) paste(d$llm, d$prompt_ID, d$condition)
i <- match(rk(long), rk(lex)); stopifnot(!anyNA(i))
long[, c("conc", "spec_wn", "spec_norm", "overlap", "n_words")] <- lex[i, c("conc", "spec_wn", "spec_norm", "overlap", "n_words")]
STUDY <- c(P = "principles", C2 = "complexity", depth = "depth", r1 = "rating without definition")
study <- lapply(names(STUDY), function(o) {
  x <- read.csv(file.path(repo, "ratings", "analysis", sprintf("long_%s_panel.csv", o)), stringsAsFactors = FALSE)
  names(x)[3] <- "y"; x
})
names(study) <- names(STUDY)

sink(file.path(out, "analysis_output.txt"), split = TRUE)
cat("R", as.character(getRversion()), "| lme4", as.character(packageVersion("lme4")), "| afex", as.character(packageVersion("afex")),
    "| emmeans", as.character(packageVersion("emmeans")), "\n")
if (!is.na(scramble)) cat("TEST RUN: conditions shuffled within every packet (seed", scramble, "); the results mean nothing.\n")
cat(sprintf("Rows (reply x rater): %d; ratings present: %s\n", nrow(long),
            paste(sprintf("%s %d", RATINGS, colSums(!is.na(long[, RATINGS]))), collapse = ", ")))

# ---------------------------------------------------------------- 8.10 replies left out and packets lost
lost <- do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(RATERS, function(r) do.call(rbind, lapply(names(SCORES), function(inst) {
  dir <- file.path(HERE, "judging", SETS[[L]], "results", inst, r, "A")
  have <- sub("\\.json$", "", list.files(dir, pattern = "^packet_\\d{3}\\.json$"))
  dropped <- unlist(lapply(file.path(dir, paste0(have, ".json")), function(f) names(fromJSON(f, simplifyVector = FALSE)[["_dropped"]])))
  missing_packets <- setdiff(unique(key$packet_id[key$llm == L]), have)
  k <- key[key$llm == L, ]
  rbind(if (length(dropped)) data.frame(llm = L, rater = r, inst = inst, what = "reply left out", packet_id = k$packet_id[match(dropped, k$code)],
                                        condition = k$condition[match(dropped, k$code)]),
        if (length(missing_packets)) data.frame(llm = L, rater = r, inst = inst, what = "packet lost", packet_id = missing_packets, condition = NA))
}))))))
cat("\n8.10 Replies left out by partial acceptance and packets lost:", if (is.null(lost)) "none\n" else "\n")
if (!is.null(lost)) { print(lost, row.names = FALSE); write.csv(lost, file.path(out, "left_out.csv"), row.names = FALSE) }

# ---------------------------------------------------------------- the collection
use <- do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(RATERS, function(r) do.call(rbind, lapply(names(SCORES), function(inst) {
  fs <- list.files(file.path(HERE, "judging", SETS[[L]], "results", inst, r, "A"), pattern = "^packet_\\d{3}\\.json$", full.names = TRUE)
  do.call(rbind, lapply(fs, function(f) {
    cl <- fromJSON(f, simplifyVector = FALSE)[["_call"]]
    if (r %in% API) {
      u <- cl$usage
      data.frame(rater = r, inst = inst, thinking = u$output_tokens_details$reasoning_tokens, output = u$output_tokens,
                 input = u$input_tokens, cost = cl$cost_usd, seconds = cl$seconds, attempt = cl$attempt, model = cl$model_returned,
                 version = paste("LiteLLM", cl$litellm))
    } else {
      mu <- cl$model_usage[[1]]
      data.frame(rater = r, inst = inst, thinking = mu$thinkingTokens, output = mu$outputTokens, input = NA, cost = cl$cost_usd_list,
                 seconds = cl$seconds, attempt = as.integer(sub(".*attempt(\\d+).*", "\\1", cl$raw_tag)), model = names(cl$model_usage)[1],
                 version = cl$version)
    }
  }))
}))))))
cat("\nCollection: attempts in the ledgers by rater and instrument (usable = an answer that passed the check, of all attempts;\n")
cat("    for the API raters, attempts = ledger lines, usable = kept answers)\n")
att <- NULL
if (any(!RATERS %in% API)) {
  led <- stream_in(file(file.path(HERE, "logs", "ledger.jsonl")), verbose = FALSE)
  led <- led[led$rater %in% RATERS, ]
  led$usable <- is.na(led$error) & is.na(led$fatal) & led$n_bad == 0
  att <- aggregate(usable ~ rater + inst, led, function(v) sprintf("%d of %d", sum(v), length(v)))
}
if (any(RATERS %in% API)) {
  al <- stream_in(file(file.path(HERE, "logs", "api_ledger.jsonl")), verbose = FALSE)
  al <- al[al$rater %in% RATERS, ]
  n_att <- aggregate(packet ~ rater + instrument, al, length)
  n_use <- aggregate(attempt ~ rater + inst, use[use$rater %in% API, ], length)
  att <- rbind(att, data.frame(rater = n_att$rater, inst = n_att$instrument,
                               usable = sprintf("%d of %d", n_use$attempt[match(paste(n_att$rater, n_att$instrument), paste(n_use$rater, n_use$inst))], n_att$packet)))
}
print(att, row.names = FALSE)
cat("Kept calls: thinking tokens per call (mean, max), output and input tokens per call, cost at list price (Claude raters: not\n")
cat("    charged, subscription; OpenAI raters: charged), median seconds, kept answers at attempt 1\n")
print(do.call(rbind, lapply(split(use, list(use$rater, use$inst)), function(u) data.frame(rater = u$rater[1], inst = u$inst[1], calls = nrow(u),
      thinking_mean = mean(u$thinking), thinking_max = max(u$thinking), output_mean = mean(u$output), input_mean = mean(u$input),
      cost_usd = sum(u$cost), seconds_median = median(u$seconds), at_attempt_1 = sum(u$attempt == 1),
      model = paste(unique(u$model), collapse = " "), version = paste(unique(u$version), collapse = " ")))), row.names = FALSE)

# ---------------------------------------------------------------- descriptives (panel means)
panel <- aggregate(long[, OUTCOMES], by = long[, c("llm", "prompt_ID", "condition")], FUN = function(v) mean(v, na.rm = TRUE))
panel[, c("conc", "spec_wn", "spec_norm", "overlap", "n_words")] <- lex[match(rk(panel), rk(lex)), c("conc", "spec_wn", "spec_norm", "overlap", "n_words")]
for (o in names(STUDY)) {
  g <- aggregate(y ~ llm + prompt_ID + condition, study[[o]], mean)
  panel[[o]] <- g$y[match(rk(panel), rk(g))]
}
stopifnot(nrow(panel) == 1680, !anyNA(panel[, c(OUTCOMES, names(STUDY))]))
write.csv(panel, file.path(out, "panel_means_by_reply.csv"), row.names = FALSE)
desc <- aggregate(panel[, OUTCOMES], by = panel[, c("condition", "llm")], FUN = function(v) sprintf("%.2f (%.2f)", mean(v), sd(v)))
desc <- desc[order(desc$llm, match(desc$condition, CONDS)), ]
cat("\nPanel mean (SD) over the 120 messages, by steered model and condition\n"); print(desc, row.names = FALSE)
write.csv(desc, file.path(out, "descriptives.csv"), row.names = FALSE)

# ---------------------------------------------------------------- 8.1 and 8.2 the mixed model
centre <- function(x, v) x[[v]] - mean(tapply(x[[v]], paste(x$prompt_ID, x$condition), mean))
fit_pair <- function(d, a, b, y, extra = character(0), allfit = FALSE) {
  x <- droplevels(d[d$condition %in% c(a, b) & !is.na(d[[y]]), ])
  x$condition <- relevel(factor(x$condition), ref = b); contrasts(x$condition) <- contr.treatment(2)
  x$prompt_ID <- factor(x$prompt_ID); x$rater_ID <- factor(x$rater_ID); x$y <- x[[y]]
  for (v in extra) x[[v]] <- centre(x, v)
  f <- reformulate(c("condition", extra, "(1 + condition | rater_ID)", "(1 + condition | prompt_ID)"), "y")
  w <- character(0)
  m <- withCallingHandlers(
    mixed(f, data = x, type = 3, method = "S", test_intercept = TRUE, check_contrasts = FALSE, progress = FALSE,
          control = lmerControl(optimizer = "bobyqa")),
    warning = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleWarning") },
    message = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleMessage") })
  e <- summary(pairs(emmeans(m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
  vc <- VarCorr(m$full_model); s2 <- sigma(m$full_model)^2
  tr <- vc$rater_ID[2, 2]; tp <- vc$prompt_ID[2, 2]
  at <- m$anova_table["condition", ]
  pm <- aggregate(y ~ prompt_ID + condition, x, mean)
  ww <- reshape(pm, idvar = "prompt_ID", timevar = "condition", direction = "wide")
  ya <- ww[[paste0("y.", a)]]; yb <- ww[[paste0("y.", b)]]; dif <- ya - yb
  tt <- t.test(dif)
  conv <- w[grepl("converge|Hessian|degenerate|eigenvalue", w, ignore.case = TRUE) & !grepl("singular", w)]
  r <- data.frame(contrast = paste(a, "-", b), n = nrow(x), b = e$estimate, lo = e$lower.CL, hi = e$upper.CL, t = e$t.ratio,
                  df = e$df, p = e$p.value, F = at[["F"]], F_df = sprintf("1, %.1f", at[["den Df"]]),
                  d_model = e$estimate / sqrt(2 * s2 + tr + tp), d_z = mean(dif) / sd(dif), d_av = mean(dif) / mean(c(sd(ya), sd(yb))),
                  panel_diff = mean(dif), panel_lo = tt$conf.int[1], panel_hi = tt$conf.int[2],
                  sd_rater_slope = sqrt(tr), sd_prompt_slope = sqrt(tp), sigma = sqrt(s2),
                  singular = isSingular(m$full_model, tol = 1e-4), convergence = paste(unique(trimws(conv)), collapse = " | "))
  for (v in extra) {
    s <- summary(m$full_model)$coefficients[v, ]
    r[[paste0("b_", v)]] <- sprintf("%.3f (p = %.3f)", s[["Estimate"]], s[["Pr(>|t|)"]])
  }
  if (allfit && nzchar(r$convergence)) {
    # allFit cannot refit the model object that afex returns, so the same model is refitted with lme4::lmer on the same
    # data (REML, bobyqa) and allFit runs on that fit; the condition coefficient of every optimizer is reported.
    m0 <- suppressWarnings(suppressMessages(lme4::lmer(f, data = x, REML = TRUE, control = lmerControl(optimizer = "bobyqa"))))
    af <- tryCatch(suppressWarnings(suppressMessages(allFit(m0, data = x, verbose = FALSE))), error = function(e) e)
    attr(r, "allfit") <- if (inherits(af, "error")) data.frame(optimizer = "allFit", b = NA, message = conditionMessage(af)) else
      do.call(rbind, lapply(names(af), function(o) {
        g <- af[[o]]
        if (inherits(g, "error")) data.frame(optimizer = o, b = NA, message = conditionMessage(g)) else
          data.frame(optimizer = o, b = unname(fixef(g)[2]), message = paste(c(g@optinfo$conv$lme4$messages, g@optinfo$warnings), collapse = " | "))
      }))
  }
  r
}
allfits <- list()
run_contrasts <- function(d, outcomes, pairs, extra = character(0), tag = "") {
  do.call(rbind, lapply(outcomes, function(o) do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(pairs, function(p) {
    prim <- list(p) %in% PRIMARY && !length(extra)
    r <- fit_pair(d[d$llm == L, ], p[1], p[2], o, extra, allfit = prim)
    if (!is.null(attr(r, "allfit"))) allfits[[paste(tag, o, L, r$contrast)]] <<- cbind(outcome = o, llm = L, contrast = r$contrast, attr(r, "allfit"))
    cbind(outcome = o, llm = L, r)
  }))))))
}
show_tab <- function(x, cols) print(format(x[, cols], digits = 3), row.names = FALSE)
COLS <- c("outcome", "llm", "contrast", "b", "lo", "hi", "df", "p", "d_model", "d_z", "singular", "convergence")

main <- run_contrasts(long, OUTCOMES, PAIRS)
write.csv(main, file.path(out, "contrasts.csv"), row.names = FALSE)
cat(sprintf("\n8.1 Mixed model, %d raters (%s): b = difference", NR, paste(RATERS, collapse = ", ")), " in scale points (first condition minus second)\n")
cat("    primary contrasts\n"); show_tab(main[main$contrast %in% c("awe - baseline", "awe - joy"), ], COLS)
cat("    the other contrasts\n"); show_tab(main[!main$contrast %in% c("awe - baseline", "awe - joy"), ], COLS)
cat("\n8.2 and 8.3 Effect sizes and paired differences of panel means (primary contrasts)\n")
show_tab(main[main$contrast %in% c("awe - baseline", "awe - joy"), ],
     c("outcome", "llm", "contrast", "F", "F_df", "d_model", "d_z", "d_av", "panel_diff", "panel_lo", "panel_hi", "sd_rater_slope", "sd_prompt_slope", "sigma"))
if (length(allfits)) {
  af <- do.call(rbind, allfits); write.csv(af, file.path(out, "allfit_primary.csv"), row.names = FALSE)
  cat("\nPrimary contrasts with a convergence warning, refitted with every optimizer of allFit:\n"); print(af, row.names = FALSE)
} else cat("\nNo primary contrast gave a convergence warning.\n")

# ---------------------------------------------------------------- 8.3 ICC
icc <- function(M) {
  M <- M[complete.cases(M), , drop = FALSE]; n <- nrow(M); k <- ncol(M)
  gm <- mean(M); SSR <- k * sum((rowMeans(M) - gm)^2); SSC <- n * sum((colMeans(M) - gm)^2)
  SSE <- sum((M - gm)^2) - SSR - SSC
  MSR <- SSR / (n - 1); MSC <- SSC / (k - 1); MSE <- SSE / ((n - 1) * (k - 1))
  c(replies = n, consistency_single = (MSR - MSE) / (MSR + (k - 1) * MSE),
    agreement_single = (MSR - MSE) / (MSR + (k - 1) * MSE + k * (MSC - MSE) / n),
    consistency_mean = (MSR - MSE) / MSR, agreement_mean = (MSR - MSE) / (MSR + (MSC - MSE) / n))
}
iccs <- do.call(rbind, lapply(RATINGS, function(o) do.call(rbind, lapply(c(names(SETS), "both"), function(L) {
  x <- if (L == "both") long else long[long$llm == L, ]
  w <- reshape(x[, c("llm", "prompt_ID", "condition", "rater_ID", o)], idvar = c("llm", "prompt_ID", "condition"),
               timevar = "rater_ID", direction = "wide")
  data.frame(outcome = o, llm = L, t(icc(as.matrix(w[, paste0(o, ".", RATERS)]))))
}))))
write.csv(iccs, file.path(out, "icc.csv"), row.names = FALSE)
cat(sprintf("\n8.3 ICC among the %d raters (two-way; consistency and absolute agreement; single rater and mean of %d)\n", NR, NR))
print(format(iccs, digits = 3), row.names = FALSE)
mean_by_rater <- aggregate(long[, RATINGS], by = long[, c("rater_ID", "llm")], FUN = function(v) round(mean(v, na.rm = TRUE), 2))
cat("\nMean rating by rater (all conditions)\n"); print(mean_by_rater, row.names = FALSE)

# ---------------------------------------------------------------- 8.4 validity: within-message correlations
within <- function(v, id) v - ave(v, id)
rci <- function(a, b, n_id) {
  r <- cor(a, b); dfr <- length(a) - n_id - 1
  ci <- tanh(atanh(r) + c(-1, 1) * qnorm(.975) / sqrt(dfr - 1))
  c(r = r, lo = ci[1], hi = ci[2], df = dfr, p = 2 * pt(-abs(r * sqrt(dfr / (1 - r^2))), dfr))
}
VARS <- c(RATINGS, "conc", "spec_wn", "spec_norm", "overlap", "n_words", names(STUDY))
cors <- do.call(rbind, lapply(names(SETS), function(L) {
  x <- panel[panel$llm == L, ]; n_id <- length(unique(x$prompt_ID))
  pr <- subset(expand.grid(a = RATINGS, b = VARS, stringsAsFactors = FALSE), match(a, VARS) < match(b, VARS))
  cbind(llm = L, pr, t(mapply(function(a, b) rci(within(x[[a]], x$prompt_ID), within(x[[b]], x$prompt_ID), n_id), pr$a, pr$b)))
}))
write.csv(cors, file.path(out, "correlations_within_message.csv"), row.names = FALSE)
cat("\n8.4 Within-message correlations of panel means (seven replies per message; lexical measures from ../analysis;\n")
cat("    P, C2, depth, r1 = the study's ratings by its nine raters)\n")
cw <- cors; cw$r <- sprintf("%.2f [%.2f, %.2f]", cw$r, cw$lo, cw$hi)
print(reshape(cw[, c("llm", "a", "b", "r")], idvar = c("a", "b"), timevar = "llm", direction = "wide"), row.names = FALSE)

# ---------------------------------------------------------------- 8.5 what the rating with no definition follows
reg <- do.call(rbind, lapply(names(SETS), function(L) {
  x <- panel[panel$llm == L, ]
  z <- function(v) { u <- within(x[[v]], x$prompt_ID); (u - mean(u)) / sd(u) }
  one <- function(preds, set) {
    dd <- data.frame(y = z("abstract"), sapply(preds, z)); m <- lm(reformulate(preds, "y"), dd)
    ci <- confint(m)
    data.frame(llm = L, predictors = set, term = preds, beta = coef(m)[preds], lo = ci[preds, 1], hi = ci[preds, 2],
               R2 = summary(m)$r.squared)
  }
  rbind(one(c("generality", "underlying_structure", "intangible_content", "cross_domain_comparison"), "four features"),
        one(c("conc", "spec_wn"), "lexical"))
}))
write.csv(reg, file.path(out, "a1_regressions.csv"), row.names = FALSE)
cat("\n8.5 Rating with no definition (a1) regressed on the four features, and on the lexical measures (within-message,\n")
cat("    standardized; description: the intervals do not take the grouping by message into account)\n")
print(format(reg, digits = 3), row.names = FALSE)

# ---------------------------------------------------------------- 8.6 lexical covariates and length
cov_lex <- run_contrasts(long, c("underlying_structure", "generality", "intangible_content"), PRIMARY, c("conc", "spec_wn"), "lex")
cov_len <- run_contrasts(long, RATINGS, PRIMARY, "n_words", "len")
write.csv(rbind(cbind(covariates = "conc + spec_wn", cov_lex[, setdiff(names(cov_lex), c("b_conc", "b_spec_wn"))],
                      slopes = paste("conc", cov_lex$b_conc, "; spec_wn", cov_lex$b_spec_wn)),
                cbind(covariates = "n_words", cov_len[, setdiff(names(cov_len), "b_n_words")], slopes = paste("n_words", cov_len$b_n_words))),
          file.path(out, "contrasts_with_covariates.csv"), row.names = FALSE)
cat("\n8.6 Primary contrasts with lexical concreteness and WordNet specificity as covariates\n")
show_tab(cov_lex, c("outcome", "llm", "contrast", "b", "lo", "hi", "p", "b_conc", "b_spec_wn", "singular"))
cat("    with the length of the reply in words as a covariate\n")
show_tab(cov_len, c("outcome", "llm", "contrast", "b", "lo", "hi", "p", "b_n_words", "singular"))

# ---------------------------------------------------------------- 8.7 the same raters on the study's ratings
cal <- do.call(rbind, lapply(c("P", "depth"), function(o) do.call(rbind, lapply(c("nine raters", paste(RATERS, collapse = ", ")), function(s) {
  x <- study[[o]]; if (s != "nine raters") x <- x[x$rater_ID %in% RATERS, ]
  x$y_ <- x$y
  r <- run_contrasts(transform(x, outcome = y_), "outcome", PRIMARY)
  cbind(study_outcome = STUDY[[o]], raters = s, r)
}))))
write.csv(cal, file.path(out, "study_ratings_by_rater_set.csv"), row.names = FALSE)
cat("\n8.7 The study's principles and depth, primary contrasts, with its nine raters and with the raters of this analysis alone\n")
show_tab(cal, c("study_outcome", "raters", "llm", "contrast", "b", "lo", "hi", "p", "singular"))

# ---------------------------------------------------------------- 8.8 sensitivity
fixed_rater <- do.call(rbind, lapply(OUTCOMES, function(o) do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(PRIMARY, function(p) {
  x <- droplevels(long[long$llm == L & long$condition %in% p & !is.na(long[[o]]), ])
  x$condition <- relevel(factor(x$condition), ref = p[2]); contrasts(x$condition) <- contr.treatment(2)
  x$prompt_ID <- factor(x$prompt_ID); x$rater_ID <- factor(x$rater_ID); x$y <- x[[o]]
  m <- suppressWarnings(suppressMessages(mixed(y ~ condition * rater_ID + (1 + condition | prompt_ID), data = x, type = 3, method = "S",
                                               test_intercept = TRUE, check_contrasts = FALSE, progress = FALSE,
                                               control = lmerControl(optimizer = "bobyqa"))))
  e <- summary(pairs(emmeans(m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
  data.frame(outcome = o, llm = L, contrast = paste(p, collapse = " - "), analysis = "rater fixed, crossed with condition",
             b = e$estimate, lo = e$lower.CL, hi = e$upper.CL, p = e$p.value, singular = isSingular(m$full_model, tol = 1e-4))
}))))))
loo <- do.call(rbind, lapply(RATERS, function(r) {
  x <- run_contrasts(long[long$rater_ID != r, ], OUTCOMES, PRIMARY, tag = paste("without", r))
  data.frame(outcome = x$outcome, llm = x$llm, contrast = x$contrast, analysis = paste("without", r), b = x$b, lo = x$lo, hi = x$hi,
             p = x$p, singular = x$singular)
}))
sens <- rbind(fixed_rater, loo)
write.csv(sens, file.path(out, "sensitivity.csv"), row.names = FALSE)
cat("\n8.8 Sensitivity analyses, primary contrasts\n"); print(format(sens, digits = 3), row.names = FALSE)

# ---------------------------------------------------------------- 8.9 breakdown by rater
by_rater <- do.call(rbind, lapply(OUTCOMES, function(o) do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(RATERS, function(r)
  do.call(rbind, lapply(PRIMARY, function(p) {
    x <- droplevels(long[long$llm == L & long$rater_ID == r & long$condition %in% p & !is.na(long[[o]]), ])
    x$condition <- relevel(factor(x$condition), ref = p[2]); contrasts(x$condition) <- contr.treatment(2)
    x$prompt_ID <- factor(x$prompt_ID); x$y <- x[[o]]
    m <- suppressWarnings(suppressMessages(mixed(y ~ condition + (1 | prompt_ID), data = x, type = 3, method = "S", test_intercept = TRUE,
                                                 check_contrasts = FALSE, progress = FALSE, control = lmerControl(optimizer = "bobyqa"))))
    e <- summary(pairs(emmeans(m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
    data.frame(outcome = o, llm = L, rater = r, contrast = paste(p, collapse = " - "), b = e$estimate, lo = e$lower.CL, hi = e$upper.CL, p = e$p.value)
  }))))))))
write.csv(by_rater, file.path(out, "by_rater.csv"), row.names = FALSE)
cat("\n8.9 Breakdown by rater (one model per rater: outcome ~ condition + (1 | prompt_ID)), primary contrasts\n")
print(format(by_rater, digits = 3), row.names = FALSE)

# ---------------------------------------------------------------- 8.12 family of the rater (PLAN.md, section 8)
if (length(unique(FAMILY[RATERS])) > 1) {
  long$family <- unname(FAMILY[long$rater_ID])
  fam <- do.call(rbind, lapply(OUTCOMES, function(o) do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(PRIMARY, function(p) {
    x <- droplevels(long[long$llm == L & long$condition %in% p & !is.na(long[[o]]), ])
    x$condition <- relevel(factor(x$condition), ref = p[2]); contrasts(x$condition) <- contr.treatment(2)
    x$family <- factor(x$family); contrasts(x$family) <- contr.sum(2)
    x$prompt_ID <- factor(x$prompt_ID); x$rater_ID <- factor(x$rater_ID); x$y <- x[[o]]
    w <- character(0)
    m <- withCallingHandlers(
      mixed(y ~ condition * family + (1 + condition | rater_ID) + (1 + condition | prompt_ID), data = x, type = 3, method = "S",
            test_intercept = TRUE, check_contrasts = FALSE, progress = FALSE, control = lmerControl(optimizer = "bobyqa")),
      warning = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleWarning") },
      message = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleMessage") })
    conv <- w[grepl("converge|Hessian|degenerate|eigenvalue", w, ignore.case = TRUE) & !grepl("singular", w)]
    by_f <- summary(pairs(emmeans(m, ~ condition | family, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
    avg <- summary(pairs(emmeans(m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
    it <- m$anova_table["condition:family", ]
    rbind(data.frame(outcome = o, llm = L, contrast = paste(p, collapse = " - "), family = as.character(by_f$family), b = by_f$estimate,
                     lo = by_f$lower.CL, hi = by_f$upper.CL, p = by_f$p.value),
          data.frame(outcome = o, llm = L, contrast = paste(p, collapse = " - "), family = "average of the two", b = avg$estimate,
                     lo = avg$lower.CL, hi = avg$upper.CL, p = avg$p.value)) |>
      transform(F_interaction = it[["F"]], F_interaction_df = sprintf("1, %.1f", it[["den Df"]]), p_interaction = it[["Pr(>F)"]],
                singular = isSingular(m$full_model, tol = 1e-4), convergence = paste(unique(trimws(conv)), collapse = " | "))
  }))))))
  write.csv(fam, file.path(out, "family_contrasts.csv"), row.names = FALSE)
  cat("\n8.12 Family of the rater: outcome ~ condition * family + (1 + condition | rater_ID) + (1 + condition | prompt_ID), family in sum\n")
  cat("    coding; the contrast within each family and averaged over the two, and the F test of condition x family (primary contrasts)\n")
  show_tab(fam, c("outcome", "llm", "contrast", "family", "b", "lo", "hi", "p", "F_interaction", "F_interaction_df", "p_interaction", "singular", "convergence"))
  fp <- aggregate(long[, RATINGS], by = long[, c("llm", "prompt_ID", "condition", "family")], FUN = function(v) mean(v, na.rm = TRUE))
  agree <- do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(RATINGS, function(o) {
    a <- fp[fp$llm == L & fp$family == "Anthropic", ]; b <- fp[fp$llm == L & fp$family == "OpenAI", ]
    b <- b[match(paste(a$prompt_ID, a$condition), paste(b$prompt_ID, b$condition)), ]
    data.frame(llm = L, outcome = o, t(rci(within(a[[o]], a$prompt_ID), within(b[[o]], b$prompt_ID), length(unique(a$prompt_ID)))),
               mean_anthropic = mean(a[[o]]), mean_openai = mean(b[[o]]))
  }))))
  write.csv(agree, file.path(out, "family_agreement.csv"), row.names = FALSE)
  cat("\n    Agreement between the families: within-message correlation of the Anthropic panel mean with the OpenAI panel mean\n")
  print(format(agree, digits = 3), row.names = FALSE)
}

# ---------------------------------------------------------------- 8.11 words that could hint at the manipulation
tx <- merge(texts, key[, c("llm", "packet_id", "code", "prompt_id", "condition")], by = c("llm", "packet_id", "code"))
stopifnot(nrow(tx) == 1680)
tx$hint <- grepl(HINT, tx$text, ignore.case = TRUE, perl = TRUE)
cat("\n8.11 Replies containing", HINT, "(case-insensitive), by steered model and condition\n")
print(table(tx$llm, factor(tx$condition, CONDS), factor(tx$hint, levels = c(FALSE, TRUE)))[, , "TRUE"])
ctx <- do.call(rbind, lapply(which(tx$hint), function(i) {
  m <- gregexpr(HINT, tx$text[i], ignore.case = TRUE, perl = TRUE)[[1]]
  data.frame(llm = tx$llm[i], condition = tx$condition[i], prompt_ID = tx$prompt_id[i],
             context = vapply(m, function(s) substr(tx$text[i], max(1, s - 60), s + 60), ""))
}))
if (!is.null(ctx)) write.csv(ctx, file.path(out, "hint_words_context.csv"), row.names = FALSE)
sink()
