# Lexical specificity of the 1,680 replies of the awe-steering study, and its relation to the ratings.
#
#   Rscript specificity.R <repository> <concreteness_norms.txt> <wordnet_dict_dir> <specificity_norms.csv> <output_dir>
#
# <repository>:            the public repository of the study (awe-steering-depth).
# <concreteness_norms.txt>: Concreteness_ratings_Brysbaert_et_al_BRM.txt (Brysbaert, Warriner, & Kuperman, 2014).
# <wordnet_dict_dir>:      the folder with index.noun and data.noun of WordNet 3.0.
# <specificity_norms.csv>: Specificity_Ratings_Eng.04.17.2025.csv (Muraki & Pexman, 2026; https://osf.io/bz635/),
#                          with the columns Word, PoS and Value.
#
# Measures, one value per reply. Words are identified as in concreteness.R.
#   spec_wn         mean WordNet specificity of the nouns: Specificity 3 of Bolognesi, Burgers, & Caselli (2020),
#                   (1 + d) / 20, where d is the number of hypernyms between the first noun sense of the word
#                   and the root of the taxonomy (longest path) and 20 is the depth of the taxonomy.
#                   1/20 = the most generic noun (entity); 1 = the most specific. A noun is a word whose
#                   dominant part of speech in the concreteness norms is Noun and that has a noun sense in WordNet.
#   spec_wn_nofeel  the same without the nouns whose first sense is in WordNet's file noun.feeling.
#   spec_norm       mean human specificity rating (0 = generic, 1 = specific; Muraki & Pexman, 2026) of the
#                   content words found in those norms.
#   spec_norm_noun  the same for nouns only.
#   conc            mean concreteness of the content words (the measure of concreteness.R).
#   overlap         share of the content words of the reply that are also content words of the message.
#
# Models (MIXED_MODEL_PROTOCOL.md, with Satterthwaite degrees of freedom): afex::mixed, type 3,
# treatment coding, one model per pair of conditions and per steered model; estimates, intervals and
# p values from emmeans.
#   A. measure ~ condition + (1 | prompt_ID)
#   B. rating ~ condition [+ covariates] + (1 + condition | rater_ID) + (1 + condition | prompt_ID)
#      the study's model without covariates, with each specificity measure, and with concreteness and
#      the two specificity measures together
#   C. within-message correlations among the measures and with the mean rating of the nine raters

suppressPackageStartupMessages({library(jsonlite); library(lme4); library(afex); library(emmeans)})
options(width = 170, digits = 4)
emm_options(lmerTest.limit = 1e5, pbkrtest.limit = 1e5)
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 5)
repo <- args[1]; norms_file <- args[2]; wn_dir <- args[3]; spec_file <- args[4]; out <- args[5]
dir.create(out, showWarnings = FALSE, recursive = TRUE)

LLMS <- c("qwen3_4b", "smollm3_3b")
CONDS <- c("baseline", "awe", "joy", "curiosity", "amusement", "random", "signflip")
PAIRS <- list(c("awe", "baseline"), c("awe", "joy"), c("joy", "baseline"), c("amusement", "baseline"),
              c("curiosity", "baseline"), c("random", "baseline"), c("awe", "amusement"),
              c("awe", "curiosity"), c("awe", "random"))

# ---------------------------------------------------------------- concreteness norms (as in concreteness.R)
norms <- read.delim(norms_file, quote = "", stringsAsFactors = FALSE)
norms <- norms[norms$Bigram == 0, ]
stopifnot(nrow(norms) == 37058, !anyDuplicated(norms$Word))
conc <- setNames(norms$Conc.M, norms$Word)
pos <- setNames(norms$Dom_Pos, norms$Word)
CLOSED <- c("Preposition", "Number", "Pronoun", "Interjection", "Conjunction", "Determiner", "Article",
            "Ex", "Letter", "Not", "To", "Name", "0", "Unclassified")
AUX <- c("be", "am", "is", "are", "was", "were", "been", "being", "have", "has", "had", "having",
         "do", "does", "did", "doing", "done", "can", "could", "will", "would", "shall", "should",
         "may", "might", "must")

# ---------------------------------------------------------------- WordNet 3.0: depth of the first noun sense
dn <- readLines(file.path(wn_dir, "data.noun")); dn <- dn[!grepl("^  ", dn)]
f <- strsplit(sub(" \\| .*$", "", dn), " ", fixed = TRUE)
offset <- vapply(f, `[`, "", 1)
lexfile <- setNames(as.integer(vapply(f, `[`, "", 2)), offset)
hyper <- lapply(f, function(x) {
  i <- 5 + 2 * strtoi(x[4], 16L); p <- as.integer(x[i])
  if (p == 0) return(character(0))
  q <- matrix(x[(i + 1):(i + 4 * p)], nrow = 4)
  q[2, q[1, ] %in% c("@", "@i")]                           # hypernyms and instance hypernyms
})
hyper <- list2env(setNames(hyper, offset))
depth_cache <- new.env()
depth <- function(o) {                                     # longest path from the synset to the root
  if (!is.null(v <- depth_cache[[o]])) return(v)
  h <- hyper[[o]]
  v <- if (!length(h)) 0L else 1L + max(vapply(h, depth, integer(1)))
  assign(o, v, envir = depth_cache); v
}
ix <- readLines(file.path(wn_dir, "index.noun")); ix <- ix[!grepl("^  ", ix)]
g <- strsplit(ix, " ", fixed = TRUE)
first_sense <- setNames(vapply(g, function(x) x[7 + as.integer(x[4])], ""), vapply(g, `[`, "", 1))
all_depths <- vapply(offset, depth, integer(1))
stopifnot(length(offset) == 82115, max(all_depths) == 19,   # 1 + 19 = 20, the depth of the taxonomy
          depth(first_sense[["entity"]]) == 0, depth(first_sense[["dog"]]) == 13)
NOUN_FEELING <- 12L                                        # lexicographer file noun.feeling

# ---------------------------------------------------------------- human specificity norms
sn <- read.csv(spec_file, stringsAsFactors = FALSE)
stopifnot(nrow(sn) == 8513, !anyDuplicated(sn$Word))
spec_norm <- setNames(sn$Value, tolower(sn$Word))

# ---------------------------------------------------------------- words of a text (as in concreteness.R)
tokens <- function(text) {
  s <- tolower(text)
  s <- gsub("[‘’]", "'", s)
  s <- gsub("n't\\b", "", s, perl = TRUE)
  s <- gsub("'[a-z]+", "", s, perl = TRUE)
  regmatches(s, gregexpr("[a-z]+", s))[[1]]
}
candidates <- function(w) {
  n <- nchar(w); out <- character(0)
  cut <- function(k) substr(w, 1, n - k)
  undouble <- function(x) { m <- nchar(x); if (m > 2 && substr(x, m, m) == substr(x, m - 1, m - 1)) substr(x, 1, m - 1) else NA }
  if (n > 4 && grepl("ies$", w)) out <- c(out, paste0(cut(3), "y"))
  if (n > 3 && grepl("es$", w))  out <- c(out, cut(2), cut(1))
  if (n > 3 && grepl("s$", w) && !grepl("ss$", w)) out <- c(out, cut(1))
  if (n > 4 && grepl("ied$", w)) out <- c(out, paste0(cut(3), "y"))
  if (n > 3 && grepl("ed$", w))  out <- c(out, cut(2), cut(1), undouble(cut(2)))
  if (n > 4 && grepl("ing$", w)) out <- c(out, cut(3), paste0(cut(3), "e"), undouble(cut(3)))
  unique(out[!is.na(out)])
}
lookup_cache <- new.env()
lookup <- function(w) {
  if (!is.null(v <- lookup_cache[[w]])) return(v)
  v <- if (!is.na(conc[w])) w else { c0 <- candidates(w); c0 <- c0[c0 %in% names(conc)]; if (length(c0)) c0[1] else NA_character_ }
  assign(w, v, envir = lookup_cache); v
}
# The content words of a text, in the form under which the concreteness norms list them.
content_words <- function(text) {
  tk <- tokens(text)
  hit <- vapply(tk, lookup, character(1), USE.NAMES = FALSE)
  found <- !is.na(hit); h <- hit[found]
  aux <- tk[found] %in% AUX | h %in% AUX
  h[!(pos[h] %in% CLOSED) & !aux]
}
wn_spec <- function(w) (1 + vapply(first_sense[w], depth, integer(1), USE.NAMES = FALSE)) / 20
score <- function(text, message) {
  h <- content_words(text)
  noun <- h[pos[h] == "Noun"]
  nw <- noun[noun %in% names(first_sense)]
  feel <- lexfile[first_sense[nw]] == NOUN_FEELING
  hs <- h[h %in% names(spec_norm)]; ns <- noun[noun %in% names(spec_norm)]
  c(n_content = length(h), n_noun = length(noun), n_noun_wn = length(nw), n_feeling = sum(feel),
    n_norm = length(hs), n_norm_noun = length(ns),
    spec_wn = mean(wn_spec(nw)), spec_wn_nofeel = mean(wn_spec(nw[!feel])),
    spec_norm = mean(spec_norm[hs]), spec_norm_noun = mean(spec_norm[ns]),
    conc = mean(conc[h]), overlap = mean(h %in% content_words(message)))
}
MEASURES <- c("spec_wn", "spec_wn_nofeel", "spec_norm", "spec_norm_noun", "conc", "overlap")

# ---------------------------------------------------------------- replies and messages
replies <- do.call(rbind, lapply(LLMS, function(L) {
  x <- stream_in(file(file.path(repo, "generation", "models", L, "generations", paste0(L, "__rep.jsonl"))), verbose = FALSE)
  plan <- fromJSON(file.path(repo, "generation", "configs", "plans", paste0(L, "__rep.json")))$prompts
  data.frame(llm = L, prompt_ID = x$prompt_id, condition = x$cell_id, text = x$text,
             message = plan$text[match(x$prompt_id, plan$prompt_id)], stringsAsFactors = FALSE)
}))
stopifnot(nrow(replies) == 1680, all(table(replies$llm, replies$condition) == 120), all(nchar(replies$text) > 0),
          !anyNA(replies$message))
sc <- t(mapply(score, replies$text, replies$message, USE.NAMES = FALSE))
replies <- cbind(replies, sc)
stopifnot(!anyNA(replies[, MEASURES]))
write.csv(replies[, !(names(replies) %in% c("text", "message"))], file.path(out, "specificity_by_reply.csv"), row.names = FALSE)

sink(file.path(out, "specificity_output.txt"), split = TRUE)
cat("R", as.character(getRversion()), "| lme4", as.character(packageVersion("lme4")), "| afex", as.character(packageVersion("afex")),
    "| emmeans", as.character(packageVersion("emmeans")), "\n")
tot <- colSums(replies[, c("n_content", "n_noun", "n_noun_wn", "n_feeling", "n_norm", "n_norm_noun")])
cat(sprintf("Replies: %d. Content words: %.0f. Nouns: %.0f, of which with a noun sense in WordNet: %.1f%% (mean %.1f per reply, minimum %.0f); in noun.feeling: %.1f%% of these.\n",
            nrow(replies), tot[["n_content"]], tot[["n_noun"]], 100 * tot[["n_noun_wn"]] / tot[["n_noun"]],
            mean(replies$n_noun_wn), min(replies$n_noun_wn), 100 * tot[["n_feeling"]] / tot[["n_noun_wn"]]))
cat(sprintf("Content words with a human specificity rating: %.1f%% (mean %.1f per reply, minimum %.0f); nouns: %.1f%% (mean %.1f, minimum %.0f).\n",
            100 * tot[["n_norm"]] / tot[["n_content"]], mean(replies$n_norm), min(replies$n_norm),
            100 * tot[["n_norm_noun"]] / tot[["n_noun"]], mean(replies$n_norm_noun), min(replies$n_norm_noun)))
cat("\nMean (SD) by steered model and condition\n")
desc <- aggregate(cbind(spec_wn, spec_wn_nofeel, spec_norm, spec_norm_noun, conc, overlap) ~ condition + llm, replies,
                  function(v) sprintf("%.3f (%.3f)", mean(v), sd(v)))
desc <- desc[order(desc$llm, match(desc$condition, CONDS)), ]
print(desc, row.names = FALSE)
write.csv(desc, file.path(out, "specificity_descriptives.csv"), row.names = FALSE)

# ---------------------------------------------------------------- A. each measure by condition
fitA <- function(L, a, b, y) {
  x <- droplevels(replies[replies$llm == L & replies$condition %in% c(a, b), ])
  x$condition <- relevel(factor(x$condition), ref = b); contrasts(x$condition) <- contr.treatment(2)
  x$prompt_ID <- factor(x$prompt_ID); x$y <- x[[y]]
  m <- mixed(y ~ condition + (1 | prompt_ID), data = x, type = 3, method = "S", test_intercept = TRUE,
             check_contrasts = FALSE, progress = FALSE, control = lmerControl(optimizer = "bobyqa"))
  e <- summary(pairs(emmeans(m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
  w <- reshape(x[, c("prompt_ID", "condition", "y")], idvar = "prompt_ID", timevar = "condition", direction = "wide")
  dif <- w[[paste0("y.", a)]] - w[[paste0("y.", b)]]
  data.frame(llm = L, contrast = paste(a, "-", b), measure = y, b = e$estimate, lo = e$lower.CL, hi = e$upper.CL,
             t = e$t.ratio, df = e$df, p = e$p.value, dz = mean(dif) / sd(dif), sd_baseline = sd(replies[[y]][replies$llm == L & replies$condition == "baseline"]),
             singular = isSingular(m$full_model, tol = 1e-4))
}
resA <- do.call(rbind, lapply(MEASURES, function(y)
  do.call(rbind, lapply(LLMS, function(L) do.call(rbind, lapply(PAIRS, function(p) fitA(L, p[1], p[2], y)))))))
write.csv(resA, file.path(out, "specificity_contrasts.csv"), row.names = FALSE)
cat("\n\nA. Difference between two conditions (specificity: negative = the first condition is more generic)\n")
print(format(resA, digits = 3), row.names = FALSE)

# ---------------------------------------------------------------- ratings
OUTCOMES <- c(P = "principles", C2 = "complexity", depth = "depth", r1 = "rating without definition")
ratings <- lapply(names(OUTCOMES), function(o) {
  x <- read.csv(file.path(repo, "ratings", "analysis", sprintf("long_%s_panel.csv", o)), stringsAsFactors = FALSE)
  names(x)[3] <- "y"; x
})
names(ratings) <- names(OUTCOMES)
key <- function(d) paste(d$llm, d$prompt_ID, d$condition)
COV <- c("spec_wn", "spec_norm", "conc")
for (o in names(ratings)) {
  i <- match(key(ratings[[o]]), key(replies)); stopifnot(!anyNA(i), length(unique(ratings[[o]]$rater_ID)) == 9)
  ratings[[o]][, COV] <- replies[i, COV]
}

# ---------------------------------------------------------------- B. the study's model, without and with covariates
SETS <- list(none = character(0), spec_wn = "spec_wn", spec_norm = "spec_norm", all = COV)
fitB <- function(o, L, a, b, set) {
  x <- droplevels(ratings[[o]][ratings[[o]]$llm == L & ratings[[o]]$condition %in% c(a, b), ])
  x$condition <- relevel(factor(x$condition), ref = b); contrasts(x$condition) <- contr.treatment(2)
  x$prompt_ID <- factor(x$prompt_ID); x$rater_ID <- factor(x$rater_ID)
  for (v in COV) x[[v]] <- x[[v]] - mean(tapply(x[[v]], paste(x$prompt_ID, x$condition), mean))
  f <- reformulate(c("condition", SETS[[set]], "(1 + condition | rater_ID)", "(1 + condition | prompt_ID)"), "y")
  w <- character(0)
  m <- withCallingHandlers(
    mixed(f, data = x, type = 3, method = "S", test_intercept = TRUE, check_contrasts = FALSE, progress = FALSE,
          control = lmerControl(optimizer = "bobyqa")),
    warning = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleWarning") },
    message = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleMessage") })
  e <- summary(pairs(emmeans(m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
  co <- summary(m$full_model)$coefficients
  slope <- function(v) if (v %in% SETS[[set]]) sprintf("%.2f (p = %.3f)", co[v, "Estimate"], co[v, "Pr(>|t|)"]) else ""
  data.frame(outcome = OUTCOMES[[o]], llm = L, contrast = paste(a, "-", b), covariates = set, n = nrow(x),
             b = e$estimate, lo = e$lower.CL, hi = e$upper.CL, t = e$t.ratio, df = e$df, p = e$p.value,
             b_spec_wn = slope("spec_wn"), b_spec_norm = slope("spec_norm"), b_conc = slope("conc"),
             singular = isSingular(m$full_model, tol = 1e-4), warnings = paste(unique(trimws(w)), collapse = " | "))
}
resB <- do.call(rbind, lapply(names(OUTCOMES), function(o) do.call(rbind, lapply(LLMS, function(L)
  do.call(rbind, lapply(PAIRS[1:2], function(p) do.call(rbind, lapply(names(SETS), function(s) fitB(o, L, p[1], p[2], s)))))))))
write.csv(resB, file.path(out, "ratings_with_specificity_covariates.csv"), row.names = FALSE)
cat("\n\nB. The study's contrasts without and with lexical covariates\n")
cat("   (b_... = change in the rating per unit of the covariate, at equal condition)\n")
print(format(resB, digits = 3), row.names = FALSE)

# ---------------------------------------------------------------- C. within-message correlations
within <- function(v, id) v - ave(v, id)
rci <- function(a, b, n_id) {
  r <- cor(a, b); dfr <- length(a) - n_id - 1
  ci <- tanh(atanh(r) + c(-1, 1) * qnorm(.975) / sqrt(dfr - 1))
  c(r = r, lo = ci[1], hi = ci[2], df = dfr, p = 2 * pt(-abs(r * sqrt(dfr / (1 - r^2))), dfr))
}
resC <- do.call(rbind, lapply(LLMS, function(L) {
  x <- replies[replies$llm == L, ]
  for (o in names(OUTCOMES)) {
    g <- aggregate(y ~ prompt_ID + condition, ratings[[o]][ratings[[o]]$llm == L, ], mean)
    x[[OUTCOMES[[o]]]] <- g$y[match(paste(x$prompt_ID, x$condition), paste(g$prompt_ID, g$condition))]
  }
  vars <- c(MEASURES, unname(OUTCOMES)); n_id <- length(unique(x$prompt_ID))
  pr <- subset(expand.grid(a = MEASURES, b = vars, stringsAsFactors = FALSE), match(a, vars) < match(b, vars))
  cbind(llm = L, pr, t(mapply(function(a, b) rci(within(x[[a]], x$prompt_ID), within(x[[b]], x$prompt_ID), n_id), pr$a, pr$b)))
}))
write.csv(resC, file.path(out, "specificity_within_message_correlations.csv"), row.names = FALSE)
cat("\n\nC. Within-message correlations (seven replies per message; ratings = mean of the nine raters)\n")
print(format(resC, digits = 2), row.names = FALSE)
sink()
