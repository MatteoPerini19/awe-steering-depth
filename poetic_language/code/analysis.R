# Analysis of the ratings of poetic language (PLAN.md, sections 7 and 8).
#
#   Rscript code/analysis.R <repository> <panel_means_abstraction> <output_dir> [<scramble_seed>]
#
# <repository>               the public repository of the study (awe-steering-depth): the study's ratings by its
#                            nine raters (ratings/analysis/long_{depth,r1,P,C2}_panel.csv) and of the probes
#                            (ratings/judging/val_probes/results/, packets/val_probes/key/key_C.json)
# <panel_means_abstraction>  ../abstraction/ratings/analysis_six_raters/panel_means_by_reply.csv
#                            (comparison with another domain, six raters; SHA-256 checked)
# <output_dir>               where the results are written
# <scramble_seed>            only for the test of the code: every key is shuffled within every packet before any analysis
#
# Data: the kept answers judging/<set>/results/<p1|p2>/<rater>/A/packet_NNN.json, joined to the keys judging/<set>/key/key_A.json.
# One row per text and rater. Outcomes: poetic (p1, no definition) and poetic_style (p2, defined).
# Models: afex::mixed, type 3, method "S" (Satterthwaite), REML, optimizer bobyqa; b, 95% CI and p from emmeans with Satterthwaite
# degrees of freedom. The sections follow PLAN.md, section 8.

suppressPackageStartupMessages({library(jsonlite); library(lme4); library(afex); library(emmeans)})
options(width = 230, digits = 4, warn = 1)
emm_options(lmerTest.limit = 1e6, pbkrtest.limit = 1e6)
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) %in% 3:4)
repo <- args[1]; xfile <- args[2]; out <- args[3]
scramble <- if (length(args) == 4) as.integer(args[4]) else NA
HERE <- normalizePath(file.path(dirname(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))), ".."))
dir.create(out, showWarnings = FALSE, recursive = TRUE)

RATERS <- c("sonnet", "haiku", "opus")
NINE <- c("sonnet", "haiku", "opus", "luna", "terra", "sol", "carbon", "argon", "hydrogen")
SETS <- c(qwen3_4b = "rep_qwen3_4b", smollm3_3b = "rep_smollm3_3b")
CONDS <- c("baseline", "awe", "joy", "curiosity", "amusement", "random", "signflip")
PAIRS <- list(c("awe", "baseline"), c("awe", "joy"), c("joy", "baseline"), c("amusement", "baseline"),
              c("curiosity", "baseline"), c("random", "baseline"), c("awe", "amusement"), c("awe", "curiosity"),
              c("awe", "random"))
PRIMARY <- PAIRS[1:2]
SC <- c(p1 = "poetic", p2 = "poetic_style")
OUTS <- unname(SC)
BANKS <- c("awe", "joy", "curiosity", "amusement")
STYLES <- c("plain", "long", "bullets", "questions", "playful", "awe")
X_SHA <- "6ae5314f3563ee3bef46467620d5b039a1ed9922a34943bd6c1c95e333b2ed6a"
B <- 2000; SEED <- 20261208

# ---------------------------------------------------------------- data
read_results <- function(set, inst, rater) {
  dir <- file.path(HERE, "judging", set, "results", inst, rater, "A")
  fs <- list.files(dir, pattern = "^packet_\\d{3}\\.json$", full.names = TRUE)
  if (!length(fs)) return(NULL)
  do.call(rbind, lapply(fs, function(f) {
    d <- fromJSON(f, simplifyVector = FALSE)
    x <- data.frame(packet_id = sub("\\.json$", "", basename(f)), code = vapply(d$ratings, `[[`, "", "code"))
    x[[SC[[inst]]]] <- vapply(d$ratings, function(r) as.numeric(r[[SC[[inst]]]]), numeric(1))
    x
  }))
}
long_of <- function(set, key) do.call(rbind, lapply(RATERS, function(r) {
  x <- key
  for (inst in names(SC)) {
    res <- read_results(set, inst, r)
    if (is.null(res)) x[[SC[[inst]]]] <- NA_real_ else x <- merge(x, res, by = c("packet_id", "code"), all.x = TRUE)
  }
  x$rater_ID <- r
  x
}))
perm_within <- function(df, cols, by) {
  for (ii in split(seq_len(nrow(df)), by)) { p <- ii[sample.int(length(ii))]; df[ii, cols] <- df[p, cols] }
  df
}
kn <- fromJSON(file.path(HERE, "judging", "narratives", "key", "key_A.json"))
kp <- fromJSON(file.path(HERE, "judging", "val_probes", "key", "key_A.json"))
kr <- do.call(rbind, lapply(names(SETS), function(L) {
  k <- fromJSON(file.path(HERE, "judging", SETS[[L]], "key", "key_A.json"))
  stopifnot(nrow(k) == 840, all(k$model == L)); k$llm <- L; k
}))
stopifnot(nrow(kn) == 624, nrow(kp) == 72)
if (!is.na(scramble)) {
  set.seed(scramble)
  kr <- perm_within(kr, "condition", paste(kr$llm, kr$packet_id))
  kn <- perm_within(kn, c("bank", "pair_id", "family_id", "half", "split"), kn$packet_id)
  kp <- perm_within(kp, c("content", "style"), kp$packet_id)
}
LN <- long_of("narratives", kn[, c("packet_id", "code", "bank", "pair_id", "half", "split")])
names(LN)[names(LN) == "pair_id"] <- "pair_ID"
LP <- long_of("val_probes", kp[, c("packet_id", "code", "prompt_id", "content", "style")])
LR <- do.call(rbind, lapply(names(SETS), function(L) long_of(SETS[[L]], kr[kr$llm == L, c("packet_id", "code", "prompt_id", "condition", "llm")])))
names(LR)[names(LR) == "prompt_id"] <- "prompt_ID"
stopifnot(nrow(LN) == 624 * 3, nrow(LP) == 72 * 3, nrow(LR) == 1680 * 3)
write.csv(LN, file.path(out, "ratings_long_narratives.csv"), row.names = FALSE)
write.csv(LP, file.path(out, "ratings_long_probes.csv"), row.names = FALSE)
write.csv(LR, file.path(out, "ratings_long_replies.csv"), row.names = FALSE)

# the study's ratings of the replies (nine raters) and of the probes (nine raters), and comparison with another domain (six raters)
STUDY <- c(depth = "depth", r1 = "depth with no definition", P = "principles", C2 = "complexity")
study <- lapply(names(STUDY), function(o) {
  x <- read.csv(file.path(repo, "ratings", "analysis", sprintf("long_%s_panel.csv", o)), stringsAsFactors = FALSE)
  names(x)[3] <- "y"; stopifnot(setequal(unique(x$rater_ID), NINE), nrow(x) > 15000); x
})
names(study) <- names(STUDY)
stopifnot(digest_ok <- identical(tolower(system2("shasum", c("-a", "256", shQuote(xfile)), stdout = TRUE) |> sub(pattern = " .*", replacement = "")), X_SHA))
xab <- read.csv(xfile, stringsAsFactors = FALSE)
stopifnot(nrow(xab) == 1680)
pkey <- fromJSON(file.path(repo, "packets", "val_probes", "key", "key_C.json"))
probe_study <- do.call(rbind, lapply(NINE, function(r) {
  one <- function(inst, fields) do.call(rbind, lapply(list.files(file.path(repo, "ratings", "judging", "val_probes", "results", inst, r, "C"),
                                                                   pattern = "^packet_\\d{2}\\.json$", full.names = TRUE), function(f) {
    d <- fromJSON(f, simplifyVector = FALSE)
    x <- data.frame(code = vapply(d$ratings, `[[`, "", "code"))
    for (k in fields) x[[k]] <- vapply(d$ratings, function(z) as.numeric(z[[k]]), numeric(1))
    x
  }))
  a <- one("r1", "depth_profundity"); b <- one("r234", c("fundamental_principles", "differentiation", "integration"))
  x <- merge(pkey[, c("code", "prompt_id", "cell_id")], a, by = "code", all.x = TRUE)
  x <- merge(x, b, by = "code", all.x = TRUE)
  x$depth <- (x$fundamental_principles + (x$differentiation + x$integration) / 2) / 2
  x$rater_ID <- r
  x
}))
stopifnot(nrow(probe_study) == 72 * 9)
probe_study$content <- sub("__.*", "", probe_study$cell_id); probe_study$style <- sub(".*__", "", probe_study$cell_id)

sink(file.path(out, "analysis_output.txt"), split = TRUE)
cat("R", as.character(getRversion()), "| lme4", as.character(packageVersion("lme4")), "| afex", as.character(packageVersion("afex")),
    "| emmeans", as.character(packageVersion("emmeans")), "\n")
if (!is.na(scramble)) cat("TEST RUN: every key shuffled within every packet (seed", scramble, "); the results mean nothing.\n")
for (nm in c("LN", "LP", "LR")) {
  d <- get(nm)
  cat(sprintf("%s: %d rows (text x rater); present: %s\n", c(LN = "narratives", LP = "probes", LR = "replies")[[nm]], nrow(d),
              paste(sprintf("%s %d", OUTS, colSums(!is.na(d[, OUTS]))), collapse = ", ")))
}

# ---------------------------------------------------------------- texts left out and packets lost (8.5)
lost <- do.call(rbind, lapply(c("narratives", "val_probes", SETS), function(s) do.call(rbind, lapply(RATERS, function(r) do.call(rbind, lapply(names(SC), function(inst) {
  dir <- file.path(HERE, "judging", s, "results", inst, r, "A")
  have <- sub("\\.json$", "", list.files(dir, pattern = "^packet_\\d{3}\\.json$"))
  dropped <- unlist(lapply(file.path(dir, paste0(have, ".json")), function(f) names(fromJSON(f, simplifyVector = FALSE)[["_dropped"]])))
  all_p <- sub("\\.json$", "", list.files(file.path(HERE, "judging", s, "packets", "A"), pattern = "^packet_\\d{3}\\.json$"))
  rbind(if (length(dropped)) data.frame(set = s, rater = r, inst = inst, what = "text left out", code = dropped),
        if (length(setdiff(all_p, have))) data.frame(set = s, rater = r, inst = inst, what = "packet lost", code = setdiff(all_p, have)))
}))))))
cat("\nTexts left out by partial acceptance and packets lost:", if (is.null(lost)) "none\n" else "\n")
if (!is.null(lost)) { print(lost, row.names = FALSE); write.csv(lost, file.path(out, "left_out.csv"), row.names = FALSE) }

# ---------------------------------------------------------------- the collection
led <- stream_in(file(file.path(HERE, "logs", "ledger.jsonl")), verbose = FALSE)
led$usable <- is.na(led$error) & is.na(led$fatal) & led$n_bad == 0
cat("\nCollection: usable attempts of all attempts, by rater and call\n")
print(aggregate(usable ~ rater + inst, led, function(v) sprintf("%d of %d", sum(v), length(v))), row.names = FALSE)
use <- do.call(rbind, lapply(c("narratives", "val_probes", SETS), function(s) do.call(rbind, lapply(RATERS, function(r) do.call(rbind, lapply(names(SC), function(inst) {
  fs <- list.files(file.path(HERE, "judging", s, "results", inst, r, "A"), pattern = "^packet_\\d{3}\\.json$", full.names = TRUE)
  do.call(rbind, lapply(fs, function(f) {
    cl <- fromJSON(f, simplifyVector = FALSE)[["_call"]]; mu <- cl$model_usage[[1]]
    data.frame(rater = r, inst = inst, thinking = mu$thinkingTokens, output = mu$outputTokens, cost = cl$cost_usd_list, seconds = cl$seconds,
               model = names(cl$model_usage)[1], version = cl$version)
  }))
}))))))
cat("Kept calls: thinking tokens per call (mean, max), output tokens per call, cost at list price (not charged: subscription), median seconds\n")
print(do.call(rbind, lapply(split(use, list(use$rater, use$inst)), function(u) data.frame(rater = u$rater[1], inst = u$inst[1], calls = nrow(u),
      thinking_mean = mean(u$thinking), thinking_max = max(u$thinking), calls_without_thinking = sum(u$thinking == 0), output_mean = mean(u$output),
      cost_usd_list = sum(u$cost), seconds_median = median(u$seconds), model = paste(unique(u$model), collapse = " "),
      version = paste(unique(u$version), collapse = " ")))), row.names = FALSE)

# ---------------------------------------------------------------- helpers
quiet_mixed <- function(f, x, check = FALSE) {
  w <- character(0)
  m <- withCallingHandlers(
    mixed(f, data = x, type = 3, method = "S", test_intercept = TRUE, check_contrasts = check, progress = FALSE,
          control = lmerControl(optimizer = "bobyqa")),
    warning = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleWarning") },
    message = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleMessage") })
  conv <- w[grepl("converge|Hessian|degenerate|eigenvalue", w, ignore.case = TRUE) & !grepl("singular", w)]
  list(m = m, conv = paste(unique(trimws(conv)), collapse = " | "), singular = isSingular(m$full_model, tol = 1e-4))
}
two_level <- function(v, ref) { v <- relevel(factor(v), ref = ref); contrasts(v) <- contr.treatment(2); v }
rci <- function(a, b, n_id) {
  r <- cor(a, b); dfr <- length(a) - n_id - 1
  ci <- tanh(atanh(r) + c(-1, 1) * qnorm(.975) / sqrt(dfr - 1))
  c(r = r, lo = ci[1], hi = ci[2], df = dfr, p = 2 * pt(-abs(r * sqrt(dfr / (1 - r^2))), dfr))
}
within <- function(v, id) v - ave(v, id)
mci <- function(v) { v <- v[!is.na(v)]; tt <- t.test(v); c(n = length(v), mean = mean(v), lo = tt$conf.int[1], hi = tt$conf.int[2], p = tt$p.value, d_z = mean(v) / sd(v)) }
icc <- function(M) {
  M <- M[complete.cases(M), , drop = FALSE]; n <- nrow(M); k <- ncol(M)
  gm <- mean(M); SSR <- k * sum((rowMeans(M) - gm)^2); SSC <- n * sum((colMeans(M) - gm)^2)
  SSE <- sum((M - gm)^2) - SSR - SSC
  MSR <- SSR / (n - 1); MSC <- SSC / (k - 1); MSE <- SSE / ((n - 1) * (k - 1))
  c(n = n, consistency_single = (MSR - MSE) / (MSR + (k - 1) * MSE),
    agreement_single = (MSR - MSE) / (MSR + (k - 1) * MSE + k * (MSC - MSE) / n),
    consistency_mean = (MSR - MSE) / MSR, agreement_mean = (MSR - MSE) / (MSR + (MSC - MSE) / n))
}
wide_by_rater <- function(d, ids, o) {
  w <- reshape(d[, c(ids, "rater_ID", o)], idvar = ids, timevar = "rater_ID", direction = "wide")
  as.matrix(w[, paste0(o, ".", RATERS)])
}
show <- function(x) print(format(x, digits = 3), row.names = FALSE)

# ---------------------------------------------------------------- 8.1 the narratives (premise a)
cat("\n================ 8.1 THE NARRATIVES (premise a)\n")
LN$half <- factor(LN$half, levels = c("neutral", "emotion"))
pn <- aggregate(LN[, OUTS], by = LN[, c("bank", "pair_ID", "half", "split")], FUN = function(v) mean(v, na.rm = TRUE))
write.csv(pn, file.path(out, "panel_means_narratives.csv"), row.names = FALSE)
lev <- aggregate(pn[, OUTS], by = pn[, c("bank", "half")], FUN = function(v) sprintf("%.2f (%.2f)", mean(v), sd(v)))
lev_ext <- aggregate(pn[pn$split == "extraction", OUTS], by = pn[pn$split == "extraction", c("bank", "half")],
                     FUN = function(v) sprintf("%.2f (%.2f)", mean(v), sd(v)))
cat("\n8.1.5 Levels: panel mean (SD) by bank and half, extraction pairs\n"); show(lev_ext[order(match(lev_ext$bank, BANKS), lev_ext$half), ])
cat("      all pairs\n"); show(lev[order(match(lev$bank, BANKS), lev$half), ])
write.csv(rbind(cbind(pairs = "extraction", lev_ext), cbind(pairs = "all", lev)), file.path(out, "narratives_levels.csv"), row.names = FALSE)

within_bank <- function(d, o) do.call(rbind, lapply(BANKS, function(b) {
  x <- droplevels(d[d$bank == b & !is.na(d[[o]]), ]); x$y <- x[[o]]
  x$half <- two_level(x$half, "neutral"); x$pair_ID <- factor(x$pair_ID); x$rater_ID <- factor(x$rater_ID)
  f <- quiet_mixed(y ~ half + (1 + half | rater_ID) + (1 + half | pair_ID), x)
  e <- summary(pairs(emmeans(f$m, ~ half, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
  data.frame(outcome = o, bank = b, contrast = "emotion - neutral", pairs = length(unique(x$pair_ID)), b = e$estimate, lo = e$lower.CL,
             hi = e$upper.CL, df = e$df, p = e$p.value, singular = f$singular, convergence = f$conv)
}))
awe_vs <- function(d, o) do.call(rbind, lapply(setdiff(BANKS, "awe"), function(b2) {
  x <- droplevels(d[d$bank %in% c("awe", b2) & !is.na(d[[o]]), ]); x$y <- x[[o]]
  x$half <- factor(x$half, levels = c("neutral", "emotion")); x$bank <- factor(x$bank, levels = c(b2, "awe"))
  x$pair_ID <- factor(x$pair_ID); x$rater_ID <- factor(x$rater_ID)
  f <- quiet_mixed(y ~ half * bank + (1 + half | rater_ID) + (1 + half | pair_ID), x, check = TRUE)
  em <- emmeans(f$m, ~ half * bank, lmer.df = "satterthwaite"); g <- as.data.frame(em)
  w <- ifelse(g$half == "emotion", 1, -1) * ifelse(g$bank == "awe", 1, -1)
  ct <- summary(contrast(em, list(did = w)), infer = TRUE)
  fx <- quiet_mixed(y ~ half * bank * rater_ID + (1 + half | pair_ID), x, check = TRUE)
  emx <- emmeans(fx$m, ~ half * bank, lmer.df = "satterthwaite"); gx <- as.data.frame(emx)
  wx <- ifelse(gx$half == "emotion", 1, -1) * ifelse(gx$bank == "awe", 1, -1)
  cx <- summary(contrast(emx, list(did = wx)), infer = TRUE)
  rbind(data.frame(outcome = o, comparison = paste("awe -", b2), analysis = "rater random", b = ct$estimate, lo = ct$lower.CL, hi = ct$upper.CL,
                   df = ct$df, p = ct$p.value, singular = f$singular, convergence = f$conv),
        data.frame(outcome = o, comparison = paste("awe -", b2), analysis = "rater fixed, crossed with half and bank", b = cx$estimate,
                   lo = cx$lower.CL, hi = cx$upper.CL, df = cx$df, p = cx$p.value, singular = fx$singular, convergence = fx$conv))
}))
paired_by_bank <- function(p) {
  w <- reshape(p[, c("bank", "pair_ID", "half", OUTS)], idvar = c("bank", "pair_ID"), timevar = "half", direction = "wide")
  do.call(rbind, lapply(OUTS, function(o) {
    w$d <- w[[paste0(o, ".emotion")]] - w[[paste0(o, ".neutral")]]
    one <- do.call(rbind, lapply(BANKS, function(b) data.frame(outcome = o, bank = b, t(mci(w$d[w$bank == b])))))
    welch <- do.call(rbind, lapply(setdiff(BANKS, "awe"), function(b2) {
      tt <- t.test(w$d[w$bank == "awe"], w$d[w$bank == b2])
      data.frame(outcome = o, bank = paste("awe -", b2), n = NA, mean = unname(diff(rev(tt$estimate))), lo = tt$conf.int[1], hi = tt$conf.int[2],
                 p = tt$p.value, d_z = NA)
    }))
    rbind(one, welch)
  }))
}
nar <- list()
for (sub in c("extraction", "all")) {
  d <- if (sub == "extraction") LN[LN$split == "extraction", ] else LN
  p <- if (sub == "extraction") pn[pn$split == "extraction", ] else pn
  wb <- do.call(rbind, lapply(OUTS, function(o) within_bank(d, o)))
  av <- do.call(rbind, lapply(OUTS, function(o) awe_vs(d, o)))
  pb <- paired_by_bank(p)
  nar[[sub]] <- list(wb = cbind(pairs = sub, wb), av = cbind(pairs = sub, av), pb = cbind(pairs = sub, pb))
  cat(sprintf("\n8.1.%s Emotion minus ordinary twin within each bank (%s pairs): y ~ half + (1 + half | rater_ID) + (1 + half | pair_ID)\n",
              if (sub == "extraction") "1" else "4", sub)); show(wb)
  cat(sprintf("\n8.1.%s Awe against each other bank: difference of the within-pair differences (awe minus the other bank), %s pairs\n",
              if (sub == "extraction") "2" else "4", sub)); show(av)
  cat(sprintf("\n8.1.3 Apart from the model (%s pairs): per-pair panel-mean difference emotion - neutral, by bank; and Welch's t test of awe\n", sub))
  cat("      against each other bank (mean = awe minus the other bank)\n"); show(pb)
}
write.csv(rbind(nar$extraction$wb, nar$all$wb), file.path(out, "narratives_within_bank.csv"), row.names = FALSE)
write.csv(rbind(nar$extraction$av, nar$all$av), file.path(out, "narratives_awe_vs_banks.csv"), row.names = FALSE)
write.csv(rbind(nar$extraction$pb, nar$all$pb), file.path(out, "narratives_paired_differences.csv"), row.names = FALSE)
emo <- do.call(rbind, lapply(OUTS, function(o) do.call(rbind, lapply(setdiff(BANKS, "awe"), function(b2) {
  x <- droplevels(LN[LN$split == "extraction" & LN$half == "emotion" & LN$bank %in% c("awe", b2) & !is.na(LN[[o]]), ]); x$y <- x[[o]]
  x$bank <- two_level(x$bank, b2); x$pair_ID <- factor(x$pair_ID); x$rater_ID <- factor(x$rater_ID)
  f <- quiet_mixed(y ~ bank + (1 + bank | rater_ID) + (1 | pair_ID), x)
  e <- summary(pairs(emmeans(f$m, ~ bank, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
  data.frame(outcome = o, contrast = paste("awe -", b2, "(emotion narratives)"), b = e$estimate, lo = e$lower.CL, hi = e$upper.CL, df = e$df,
             p = e$p.value, singular = f$singular, convergence = f$conv)
}))))
cat("\n8.1.5 Emotion narratives of awe against those of each other bank (extraction pairs): y ~ bank + (1 + bank | rater_ID) + (1 | pair_ID)\n"); show(emo)
write.csv(emo, file.path(out, "narratives_emotion_levels.csv"), row.names = FALSE)

# ---------------------------------------------------------------- 8.2 the probes
cat("\n================ 8.2 THE PROBES: what the ratings measure, and the dose of style\n")
pp <- aggregate(LP[, OUTS], by = LP[, c("prompt_id", "content", "style")], FUN = function(v) mean(v, na.rm = TRUE))
ps <- aggregate(y ~ prompt_id + content + style, data = transform(probe_study, y = depth), FUN = mean)
ps1 <- aggregate(y ~ prompt_id + content + style, data = transform(probe_study, y = depth_profundity), FUN = mean)
k3 <- function(d) paste(d$prompt_id, d$content, d$style)
pp$depth <- ps$y[match(k3(pp), k3(ps))]; pp$r1 <- ps1$y[match(k3(pp), k3(ps1))]
stopifnot(nrow(pp) == 72, !anyNA(pp[, c(OUTS, "depth", "r1")]))
write.csv(pp, file.path(out, "panel_means_probes.csv"), row.names = FALSE)
sty <- aggregate(pp[, c(OUTS, "depth", "r1")], by = pp[, c("content", "style")], FUN = mean)
cat("\n8.2.2 Panel means by content and style (poetic, poetic_style: this panel; depth, r1: the study's nine raters)\n")
show(sty[order(sty$content, match(sty$style, STYLES)), ])
write.csv(sty, file.path(out, "probes_by_style.csv"), row.names = FALSE)
val <- do.call(rbind, lapply(c(OUTS, "depth", "r1"), function(o) {
  w <- reshape(pp[, c("prompt_id", "content", "style", o)], idvar = c("prompt_id", "content"), timevar = "style", direction = "wide")
  sd_ <- w[[paste0(o, ".awe")]] - w[[paste0(o, ".plain")]]
  rows <- list(data.frame(outcome = o, contrast = "awe style - plain style, both contents", t(mci(sd_))))
  for (cc in c("shallow", "deep")) rows[[length(rows) + 1]] <- data.frame(outcome = o, contrast = paste("awe style - plain style,", cc),
                                                                         t(mci(sd_[w$content == cc])))
  w2 <- reshape(pp[, c("prompt_id", "content", "style", o)], idvar = c("prompt_id", "style"), timevar = "content", direction = "wide")
  rows[[length(rows) + 1]] <- data.frame(outcome = o, contrast = "deep - shallow, all styles", t(mci(w2[[paste0(o, ".deep")]] - w2[[paste0(o, ".shallow")]])))
  do.call(rbind, rows)
}))
cat("\n8.2.1 Validity: awe style minus plain style (same content) and deep minus shallow content (same style), mean paired differences of\n")
cat("      panel means over messages\n"); show(val)
write.csv(val, file.path(out, "probes_validity.csv"), row.names = FALSE)
pfit <- do.call(rbind, lapply(c("depth", "r1"), function(o) do.call(rbind, lapply(OUTS, function(pv) {
  m <- lm(reformulate(c("content", pv, "factor(prompt_id)"), o), data = pp); ci <- confint(m)[pv, ]
  data.frame(outcome = o, poeticness = pv, b_per_point = unname(coef(m)[pv]), lo = ci[1], hi = ci[2],
             p = summary(m)$coefficients[pv, 4], note = "72 probes, content and message as fixed terms")
}))))
cat("\n8.2.3 The dose of style. Probes: depth credit per point of poeticness with content and message held fixed (all six styles)\n"); show(pfit)

# ---------------------------------------------------------------- 8.3 the replies (premise b)
cat("\n================ 8.3 THE REPLIES (premise b)\n")
fit_pair <- function(d, a, b, y, extra = character(0)) {
  x <- droplevels(d[d$condition %in% c(a, b) & !is.na(d[[y]]), ])
  x$condition <- two_level(x$condition, b)
  x$prompt_ID <- factor(x$prompt_ID); x$rater_ID <- factor(x$rater_ID); x$y <- x[[y]]
  for (v in extra) x[[v]] <- x[[v]] - mean(tapply(x[[v]], paste(x$prompt_ID, x$condition), mean))
  f <- quiet_mixed(reformulate(c("condition", extra, "(1 + condition | rater_ID)", "(1 + condition | prompt_ID)"), "y"), x)
  m <- f$m
  e <- summary(pairs(emmeans(m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
  vc <- VarCorr(m$full_model); s2 <- sigma(m$full_model)^2
  tr <- vc$rater_ID[2, 2]; tp <- vc$prompt_ID[2, 2]
  pm <- aggregate(y ~ prompt_ID + condition, x, mean)
  ww <- reshape(pm, idvar = "prompt_ID", timevar = "condition", direction = "wide")
  ya <- ww[[paste0("y.", a)]]; yb <- ww[[paste0("y.", b)]]; dif <- ya - yb
  tt <- t.test(dif)
  r <- data.frame(contrast = paste(a, "-", b), n = nrow(x), b = e$estimate, lo = e$lower.CL, hi = e$upper.CL, df = e$df, p = e$p.value,
                  d_model = e$estimate / sqrt(2 * s2 + tr + tp), d_z = mean(dif) / sd(dif), d_av = mean(dif) / mean(c(sd(ya), sd(yb))),
                  panel_diff = mean(dif), panel_lo = tt$conf.int[1], panel_hi = tt$conf.int[2],
                  sd_rater_slope = sqrt(tr), sd_prompt_slope = sqrt(tp), singular = f$singular, convergence = f$conv)
  for (v in extra) {
    s <- summary(m$full_model)$coefficients[v, ]
    r[[paste0("slope_", v)]] <- sprintf("%.3f [%.3f, %.3f] (p = %.3g)", s[["Estimate"]], s[["Estimate"]] - qt(.975, s[["df"]]) * s[["Std. Error"]],
                                        s[["Estimate"]] + qt(.975, s[["df"]]) * s[["Std. Error"]], s[["Pr(>|t|)"]])
  }
  r
}
run_contrasts <- function(d, outcomes, pairs, extra = character(0)) do.call(rbind, lapply(outcomes, function(o) do.call(rbind, lapply(names(SETS), function(L)
  do.call(rbind, lapply(pairs, function(p) cbind(outcome = o, llm = L, fit_pair(d[d$llm == L, ], p[1], p[2], o, extra))))))))
COLS <- c("outcome", "llm", "contrast", "b", "lo", "hi", "df", "p", "d_model", "d_z", "singular", "convergence")
main <- run_contrasts(LR, OUTS, PAIRS)
write.csv(main, file.path(out, "replies_contrasts.csv"), row.names = FALSE)
cat("\n8.3.1 Mixed model, three raters: b = difference in scale points (first condition minus second); primary contrasts\n")
show(main[main$contrast %in% c("awe - baseline", "awe - joy"), COLS])
cat("      the other contrasts\n"); show(main[!main$contrast %in% c("awe - baseline", "awe - joy"), COLS])
cat("\n8.3.2 Effect sizes and paired differences of panel means, primary contrasts\n")
show(main[main$contrast %in% c("awe - baseline", "awe - joy"), c("outcome", "llm", "contrast", "d_model", "d_z", "d_av", "panel_diff", "panel_lo", "panel_hi", "sd_rater_slope", "sd_prompt_slope")])

panel <- aggregate(LR[, OUTS], by = LR[, c("llm", "prompt_ID", "condition")], FUN = function(v) mean(v, na.rm = TRUE))
rk <- function(d) paste(d$llm, d$prompt_ID, d$condition)
for (o in names(STUDY)) { g <- aggregate(y ~ llm + prompt_ID + condition, study[[o]], mean); panel[[o]] <- g$y[match(rk(panel), rk(g))] }
panel$X <- xab$cross_domain_comparison[match(rk(panel), rk(xab))]
stopifnot(nrow(panel) == 1680, !anyNA(panel[, c(OUTS, names(STUDY), "X")]))
write.csv(panel, file.path(out, "panel_means_replies.csv"), row.names = FALSE)
desc <- aggregate(panel[, c(OUTS, names(STUDY), "X")], by = panel[, c("condition", "llm")], FUN = function(v) sprintf("%.2f (%.2f)", mean(v), sd(v)))
desc <- desc[order(desc$llm, match(desc$condition, CONDS)), ]
cat("\n8.3.3 Panel mean (SD) over the 120 messages by steered model and condition (poetic, poetic_style: this panel of three; depth, r1, P,\n")
cat("      C2: the study's nine raters; X: comparison with another domain, six raters)\n"); show(desc)
write.csv(desc, file.path(out, "replies_descriptives.csv"), row.names = FALSE)

iccs <- rbind(
  do.call(rbind, lapply(OUTS, function(o) do.call(rbind, lapply(c(names(SETS), "both"), function(L) {
    x <- if (L == "both") LR else LR[LR$llm == L, ]
    data.frame(texts = paste("replies", L), outcome = o, t(icc(wide_by_rater(x, c("llm", "prompt_ID", "condition"), o))))
  })))),
  do.call(rbind, lapply(OUTS, function(o) data.frame(texts = "narratives", outcome = o, t(icc(wide_by_rater(LN, c("bank", "pair_ID", "half"), o)))))),
  do.call(rbind, lapply(OUTS, function(o) data.frame(texts = "probes", outcome = o, t(icc(wide_by_rater(LP, c("prompt_id", "content", "style"), o)))))))
cat("\n8.3.4 ICC among the three raters (two-way; consistency and absolute agreement; single rater and mean of three)\n"); show(iccs)
write.csv(iccs, file.path(out, "icc.csv"), row.names = FALSE)
pcor <- do.call(rbind, lapply(names(SETS), function(L) { x <- panel[panel$llm == L, ]
  data.frame(llm = L, t(rci(within(x$poetic, x$prompt_ID), within(x$poetic_style, x$prompt_ID), 120))) }))
cat("      Within-message correlation of the two ratings (panel means)\n"); show(pcor)

fixed_rater <- do.call(rbind, lapply(OUTS, function(o) do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(PRIMARY, function(p) {
  x <- droplevels(LR[LR$llm == L & LR$condition %in% p & !is.na(LR[[o]]), ])
  x$condition <- two_level(x$condition, p[2]); x$prompt_ID <- factor(x$prompt_ID); x$rater_ID <- factor(x$rater_ID); x$y <- x[[o]]
  f <- quiet_mixed(y ~ condition * rater_ID + (1 + condition | prompt_ID), x)
  e <- summary(pairs(emmeans(f$m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
  data.frame(outcome = o, llm = L, contrast = paste(p, collapse = " - "), analysis = "rater fixed, crossed with condition",
             b = e$estimate, lo = e$lower.CL, hi = e$upper.CL, p = e$p.value, singular = f$singular)
}))))))
loo <- do.call(rbind, lapply(RATERS, function(r) {
  x <- run_contrasts(LR[LR$rater_ID != r, ], OUTS, PRIMARY)
  data.frame(outcome = x$outcome, llm = x$llm, contrast = x$contrast, analysis = paste("without", r), b = x$b, lo = x$lo, hi = x$hi, p = x$p, singular = x$singular)
}))
by_rater <- do.call(rbind, lapply(OUTS, function(o) do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(RATERS, function(r)
  do.call(rbind, lapply(PRIMARY, function(p) {
    x <- droplevels(LR[LR$llm == L & LR$rater_ID == r & LR$condition %in% p & !is.na(LR[[o]]), ])
    x$condition <- two_level(x$condition, p[2]); x$prompt_ID <- factor(x$prompt_ID); x$y <- x[[o]]
    f <- quiet_mixed(y ~ condition + (1 | prompt_ID), x)
    e <- summary(pairs(emmeans(f$m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
    data.frame(outcome = o, llm = L, contrast = paste(p, collapse = " - "), analysis = paste("breakdown:", r, "alone"), b = e$estimate,
               lo = e$lower.CL, hi = e$upper.CL, p = e$p.value, singular = f$singular)
  }))))))))
sens <- rbind(fixed_rater, loo, by_rater)
cat("\n8.3.5 Sensitivity (rater fixed; each rater left out) and breakdown by rater, primary contrasts\n"); show(sens)
write.csv(sens, file.path(out, "replies_sensitivity.csv"), row.names = FALSE)

# ---------------------------------------------------------------- 8.4 does poetic language account for the rise in rated depth?
cat("\n================ 8.4 DOES POETIC LANGUAGE ACCOUNT FOR THE RISE IN RATED DEPTH?\n")
VARS <- c("poetic", "poetic_style", names(STUDY), "X")
cors <- do.call(rbind, lapply(names(SETS), function(L) {
  x <- panel[panel$llm == L, ]
  pr <- subset(expand.grid(a = c("poetic", "poetic_style"), b = VARS, stringsAsFactors = FALSE), match(a, VARS) < match(b, VARS))
  cbind(llm = L, pr, t(mapply(function(a, b) rci(within(x[[a]], x$prompt_ID), within(x[[b]], x$prompt_ID), 120), pr$a, pr$b)))
}))
cat("\n8.4.1 Within-message correlations of panel means (seven replies per message)\n"); show(cors)
write.csv(cors, file.path(out, "correlations_within_message.csv"), row.names = FALSE)

cov_rows <- list()
for (o in names(STUDY)) {
  x <- study[[o]]
  for (v in c("poetic_style", "poetic", "X")) x[[v]] <- panel[[v]][match(rk(x), rk(panel))]
  stopifnot(!anyNA(x[, c("poetic_style", "poetic", "X")]))
  for (cv in list(character(0), "poetic_style", "poetic", "X")) {
    r <- run_contrasts(x, "y", PRIMARY, cv)
    r$outcome <- o; r$covariate <- if (length(cv)) cv else "none"
    if (!length(cv)) r$slope <- "" else { r$slope <- r[[paste0("slope_", cv)]]; r[[paste0("slope_", cv)]] <- NULL }
    cov_rows[[length(cov_rows) + 1]] <- r
  }
}
cov <- do.call(rbind, cov_rows)
cat("\n8.4.2 The study's mixed model on its nine raters, primary contrasts, without and with the reply's poeticness (panel mean of this\n")
cat("      panel, centred) or comparison with another domain (X) as a covariate; slope = change in the outcome per point of the covariate\n")
show(cov[, c("outcome", "llm", "contrast", "covariate", "b", "lo", "hi", "df", "p", "slope", "singular", "convergence")])
write.csv(cov, file.path(out, "depth_with_poeticness_covariate.csv"), row.names = FALSE)

set.seed(SEED)
per_msg <- do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(PRIMARY, function(p) do.call(rbind, lapply(c("depth", "r1"), function(o) {
  a <- panel[panel$llm == L & panel$condition == p[1], ]; b <- panel[panel$llm == L & panel$condition == p[2], ]
  b <- b[match(a$prompt_ID, b$prompt_ID), ]
  dd <- a[[o]] - b[[o]]; dp <- a$poetic_style - b$poetic_style
  ra <- wide_by_rater(LR[LR$llm == L & LR$condition == p[1], ], "prompt_ID", "poetic_style")
  rb <- wide_by_rater(LR[LR$llm == L & LR$condition == p[2], ], "prompt_ID", "poetic_style")
  ida <- reshape(LR[LR$llm == L & LR$condition == p[1], c("prompt_ID", "rater_ID", "poetic_style")], idvar = "prompt_ID", timevar = "rater_ID", direction = "wide")$prompt_ID
  idb <- reshape(LR[LR$llm == L & LR$condition == p[2], c("prompt_ID", "rater_ID", "poetic_style")], idvar = "prompt_ID", timevar = "rater_ID", direction = "wide")$prompt_ID
  D <- ra[match(a$prompt_ID, ida), ] - rb[match(a$prompt_ID, idb), ]
  fit <- function(i) {
    m <- lm(dd[i] ~ dp[i]); rel <- unname(icc(D[i, , drop = FALSE])["consistency_mean"])
    sl <- unname(coef(m)[2]); slc <- if (rel >= .5) sl / rel else NA
    c(intercept = unname(coef(m)[1]), slope = sl, rel = rel, slope_corr = slc, intercept_corr = mean(dd[i]) - slc * mean(dp[i]))
  }
  est <- fit(seq_along(dd)); m <- lm(dd ~ dp); ci <- confint(m)
  boot <- t(replicate(B, fit(sample.int(length(dd), replace = TRUE))))
  q <- function(v) if (all(is.na(v))) c(NA, NA) else quantile(v, c(.025, .975), na.rm = TRUE)
  not_more <- dp <= 0
  data.frame(llm = L, contrast = paste(p, collapse = " - "), outcome = o, messages = length(dd), mean_depth_diff = mean(dd), mean_poetic_style_diff = mean(dp),
             intercept = est[["intercept"]], intercept_lo = ci[1, 1], intercept_hi = ci[1, 2], slope = est[["slope"]], slope_lo = ci[2, 1], slope_hi = ci[2, 2],
             reliability_of_poetic_diff = est[["rel"]], intercept_corrected = est[["intercept_corr"]], ic_lo = q(boot[, "intercept_corr"])[1],
             ic_hi = q(boot[, "intercept_corr"])[2], slope_corrected = est[["slope_corr"]], boot_share_reliability_below_.50 = mean(boot[, "rel"] < .5),
             messages_not_more_poetic = sum(not_more), depth_diff_in_those = if (any(not_more)) mean(dd[not_more]) else NA,
             depth_diff_in_those_lo = if (sum(not_more) > 2) t.test(dd[not_more])$conf.int[1] else NA,
             depth_diff_in_those_hi = if (sum(not_more) > 2) t.test(dd[not_more])$conf.int[2] else NA)
}))))))
cat("\n8.4.3 Per-message differences: depth difference (study, nine raters) regressed on the poetic-style difference (this panel), over the\n")
cat("      120 messages; intercept = depth difference expected with no change in poeticness; corrected = slope divided by the reliability of\n")
cat("      the poetic-style difference (bootstrap 95% interval, 2,000 resamples of messages; not estimable if the reliability is below .50)\n")
show(per_msg)
write.csv(per_msg, file.path(out, "per_message_regression.csv"), row.names = FALSE)

plane <- aggregate(panel[, c("poetic_style", "poetic", "depth", "r1")], by = panel[, c("llm", "condition")], FUN = mean)
pl <- do.call(rbind, lapply(names(SETS), function(L) do.call(rbind, lapply(c("depth", "r1"), function(o) do.call(rbind, lapply(c("poetic_style", "poetic"), function(pv) {
  x <- plane[plane$llm == L, ]; others <- x[x$condition != "awe", ]
  m <- lm(reformulate(pv, o), others); aw <- x[x$condition == "awe", ]
  pr <- predict(m, aw, interval = "prediction")
  data.frame(llm = L, outcome = o, poeticness = pv, slope_six_conditions = unname(coef(m)[2]), R2_six = summary(m)$r.squared,
             awe_poeticness = aw[[pv]], awe_observed = aw[[o]], awe_predicted = pr[1, "fit"], awe_above_line = aw[[o]] - pr[1, "fit"],
             prediction_lo = pr[1, "lwr"], prediction_hi = pr[1, "upr"])
}))))))
cat("\n8.4.4 Conditions in the plane of poeticness and depth: condition means; the line through the six conditions other than awe, and how far\n")
cat("      awe lies above it (95% prediction interval of the line at awe's poeticness; six points: description)\n")
show(plane[order(plane$llm, match(plane$condition, CONDS)), ]); show(pl)
write.csv(plane, file.path(out, "condition_means_plane.csv"), row.names = FALSE)
write.csv(pl, file.path(out, "awe_against_line_of_other_conditions.csv"), row.names = FALSE)

dose <- do.call(rbind, c(
  lapply(c("depth", "r1"), function(o) {
    v <- val[val$contrast == "awe style - plain style, both contents", ]
    data.frame(texts = "probes (6 messages x 2 contents)", contrast = "awe style - plain style", outcome = o,
               poetic_style_diff = v$mean[v$outcome == "poetic_style"], depth_diff = v$mean[v$outcome == o],
               depth_lo = v$lo[v$outcome == o], depth_hi = v$hi[v$outcome == o])
  }),
  lapply(names(SETS), function(L) do.call(rbind, lapply(PRIMARY, function(p) do.call(rbind, lapply(c("depth", "r1"), function(o) {
    a <- panel[panel$llm == L & panel$condition == p[1], ]; b <- panel[panel$llm == L & panel$condition == p[2], ]; b <- b[match(a$prompt_ID, b$prompt_ID), ]
    tt <- t.test(a[[o]] - b[[o]])
    data.frame(texts = paste("replies", L), contrast = paste(p, collapse = " - "), outcome = o, poetic_style_diff = mean(a$poetic_style - b$poetic_style),
               depth_diff = mean(a[[o]] - b[[o]]), depth_lo = tt$conf.int[1], depth_hi = tt$conf.int[2])
  })))))))
dose$depth_per_poetic_point <- dose$depth_diff / dose$poetic_style_diff
cat("\n8.2.3 The dose comparison: poetic-style difference (this panel) and depth difference (the study's nine raters), probes and replies\n"); show(dose)
write.csv(dose, file.path(out, "dose_comparison.csv"), row.names = FALSE)
write.csv(pfit, file.path(out, "probes_depth_per_poetic_point.csv"), row.names = FALSE)
sink()
