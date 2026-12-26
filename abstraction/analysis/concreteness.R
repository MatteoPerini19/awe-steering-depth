# Lexical concreteness of the 1,680 replies of the awe-steering study, and its relation to the ratings.
#
#   Rscript concreteness.R <repository> <norms.txt> <output_dir>
#
# <repository>: the public repository of the study (awe-steering-depth).
# <norms.txt>:  Concreteness_ratings_Brysbaert_et_al_BRM.txt (Brysbaert, Warriner, & Kuperman, 2014),
#               tab-separated, with the columns Word, Bigram, Conc.M and Dom_Pos.
#
# Measure. For each reply, the mean concreteness rating (1 = abstract, 5 = concrete) of its content
# words: every word token found in the norms, except words of the closed classes and auxiliary and
# modal verbs. Two other versions are computed as checks: all word tokens found in the norms, and
# nouns only.
#
# Models (MIXED_MODEL_PROTOCOL.md, with Satterthwaite degrees of freedom): afex::mixed, type 3,
# treatment coding, one model per pair of conditions and per steered model; estimates, intervals and
# p values from emmeans.
#   A. concreteness ~ condition + (1 | prompt_ID)      one reply per message and condition, so the
#                                                      message has a random intercept only
#   B. rating ~ condition [+ concreteness] + (1 + condition | rater_ID) + (1 + condition | prompt_ID)
#                                                      the study's model, without and with the
#                                                      concreteness of the reply as a covariate
#   C. within-message correlation between the concreteness of a reply and its mean rating over the
#      nine raters, over the seven replies to a message (values centred on the message mean)

suppressPackageStartupMessages({library(jsonlite); library(lme4); library(afex); library(emmeans)})
options(width = 150, digits = 4)
emm_options(lmerTest.limit = 1e5, pbkrtest.limit = 1e5)
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 3)
repo <- args[1]; norms_file <- args[2]; out <- args[3]
dir.create(out, showWarnings = FALSE, recursive = TRUE)

LLMS <- c("qwen3_4b", "smollm3_3b")
CONDS <- c("baseline", "awe", "joy", "curiosity", "amusement", "random", "signflip")
PAIRS <- list(c("awe", "baseline"), c("awe", "joy"), c("joy", "baseline"), c("amusement", "baseline"),
              c("curiosity", "baseline"), c("random", "baseline"), c("awe", "amusement"),
              c("awe", "curiosity"), c("awe", "random"))

# ---------------------------------------------------------------- norms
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

# ---------------------------------------------------------------- words of a reply
tokens <- function(text) {
  s <- tolower(text)
  s <- gsub("[‘’]", "'", s)
  s <- gsub("n't\\b", "", s, perl = TRUE)                 # doesn't -> does
  s <- gsub("'[a-z]+", "", s, perl = TRUE)                # you're -> you, friend's -> friend
  regmatches(s, gregexpr("[a-z]+", s))[[1]]
}
# A word absent from the norms is replaced by the first of these forms that is in the norms.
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
score <- function(text) {
  tk <- tokens(text)
  hit <- vapply(tk, lookup, character(1), USE.NAMES = FALSE)
  found <- !is.na(hit); h <- hit[found]
  aux <- tk[found] %in% AUX | h %in% AUX
  content <- !(pos[h] %in% CLOSED) & !aux
  c(n_words = length(tk), n_found = sum(found), n_content = sum(content),
    conc_content = mean(conc[h][content]), conc_all = mean(conc[h]),
    conc_noun = mean(conc[h][pos[h] == "Noun" & !aux]))
}

# ---------------------------------------------------------------- replies
replies <- do.call(rbind, lapply(LLMS, function(L) {
  f <- file.path(repo, "generation", "models", L, "generations", paste0(L, "__rep.jsonl"))
  x <- stream_in(file(f), verbose = FALSE)
  data.frame(llm = L, prompt_ID = x$prompt_id, condition = x$cell_id, text = x$text, stringsAsFactors = FALSE)
}))
stopifnot(nrow(replies) == 1680, all(table(replies$llm, replies$condition) == 120), all(nchar(replies$text) > 0))
sc <- t(vapply(replies$text, score, numeric(6), USE.NAMES = FALSE))
colnames(sc) <- c("n_words", "n_found", "n_content", "conc_content", "conc_all", "conc_noun")
replies <- cbind(replies, sc)
stopifnot(!anyNA(replies$conc_content))
write.csv(replies[, names(replies) != "text"], file.path(out, "concreteness_by_reply.csv"), row.names = FALSE)

sink(file.path(out, "concreteness_output.txt"), split = TRUE)
cat("R", as.character(getRversion()), "| lme4", as.character(packageVersion("lme4")), "| afex", as.character(packageVersion("afex")),
    "| emmeans", as.character(packageVersion("emmeans")), "\n")
cat(sprintf("Replies: %d. Word tokens: %.0f; found in the norms: %.1f%%; content words: %.1f%% of all tokens (mean %.1f per reply, minimum %.0f).\n",
            nrow(replies), sum(replies$n_words), 100 * sum(replies$n_found) / sum(replies$n_words),
            100 * sum(replies$n_content) / sum(replies$n_words), mean(replies$n_content), min(replies$n_content)))
cat("\nMean (SD) concreteness of content words by steered model and condition\n")
desc <- aggregate(cbind(conc_content, conc_all, conc_noun, n_words) ~ condition + llm, replies,
                  function(v) sprintf("%.3f (%.3f)", mean(v), sd(v)))
desc <- desc[order(desc$llm, match(desc$condition, CONDS)), ]
print(desc, row.names = FALSE)
write.csv(desc, file.path(out, "concreteness_descriptives.csv"), row.names = FALSE)

# ---------------------------------------------------------------- A. concreteness by condition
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
             t = e$t.ratio, df = e$df, p = e$p.value, dz = mean(dif) / sd(dif), singular = isSingular(m$full_model, tol = 1e-4))
}
resA <- do.call(rbind, lapply(c("conc_content", "conc_all", "conc_noun"), function(y)
  do.call(rbind, lapply(LLMS, function(L) do.call(rbind, lapply(PAIRS, function(p) fitA(L, p[1], p[2], y)))))))
write.csv(resA, file.path(out, "concreteness_contrasts.csv"), row.names = FALSE)
cat("\n\nA. Difference in concreteness between two conditions (negative = the first condition is more abstract)\n")
print(format(resA, digits = 3), row.names = FALSE)

# ---------------------------------------------------------------- ratings
OUTCOMES <- c(P = "principles", C2 = "complexity", D = "differentiation", I = "integration", depth = "depth", r1 = "rating without definition")
ratings <- lapply(names(OUTCOMES), function(o) {
  x <- read.csv(file.path(repo, "ratings", "analysis", sprintf("long_%s_panel.csv", o)), stringsAsFactors = FALSE)
  names(x)[3] <- "y"; x
})
names(ratings) <- names(OUTCOMES)
key <- function(d) paste(d$llm, d$prompt_ID, d$condition)
for (o in names(ratings)) {
  i <- match(key(ratings[[o]]), key(replies)); stopifnot(!anyNA(i), length(unique(ratings[[o]]$rater_ID)) == 9)
  ratings[[o]]$conc <- replies$conc_content[i]
}

# ---------------------------------------------------------------- B. the study's model, without and with the covariate
fitB <- function(o, L, a, b, covariate) {
  x <- droplevels(ratings[[o]][ratings[[o]]$llm == L & ratings[[o]]$condition %in% c(a, b), ])
  x$condition <- relevel(factor(x$condition), ref = b); contrasts(x$condition) <- contr.treatment(2)
  x$prompt_ID <- factor(x$prompt_ID); x$rater_ID <- factor(x$rater_ID)
  x$conc_c <- x$conc - mean(tapply(x$conc, paste(x$prompt_ID, x$condition), mean))
  f <- if (covariate) y ~ condition + conc_c + (1 + condition | rater_ID) + (1 + condition | prompt_ID) else
                      y ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID)
  w <- character(0)
  m <- withCallingHandlers(
    mixed(f, data = x, type = 3, method = "S", test_intercept = TRUE, check_contrasts = FALSE, progress = FALSE,
          control = lmerControl(optimizer = "bobyqa")),
    warning = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleWarning") },
    message = function(c) { w <<- c(w, conditionMessage(c)); invokeRestart("muffleMessage") })
  e <- summary(pairs(emmeans(m, ~ condition, lmer.df = "satterthwaite"), reverse = TRUE), infer = TRUE)
  r <- data.frame(outcome = OUTCOMES[[o]], llm = L, contrast = paste(a, "-", b), covariate = covariate, n = nrow(x),
                  b = e$estimate, lo = e$lower.CL, hi = e$upper.CL, t = e$t.ratio, df = e$df, p = e$p.value,
                  b_conc = NA, lo_conc = NA, hi_conc = NA, p_conc = NA,
                  singular = isSingular(m$full_model, tol = 1e-4), warnings = paste(unique(trimws(w)), collapse = " | "))
  if (covariate) {
    s <- summary(m$full_model)$coefficients["conc_c", ]
    q <- qt(.975, s[["df"]])
    r[, c("b_conc", "lo_conc", "hi_conc", "p_conc")] <- c(s[["Estimate"]], s[["Estimate"]] - q * s[["Std. Error"]],
                                                           s[["Estimate"]] + q * s[["Std. Error"]], s[["Pr(>|t|)"]])
  }
  r
}
resB <- do.call(rbind, lapply(c("P", "C2", "depth", "r1"), function(o) do.call(rbind, lapply(LLMS, function(L)
  do.call(rbind, lapply(PAIRS[1:2], function(p) rbind(fitB(o, L, p[1], p[2], FALSE), fitB(o, L, p[1], p[2], TRUE))))))))
write.csv(resB, file.path(out, "ratings_with_concreteness_covariate.csv"), row.names = FALSE)
cat("\n\nB. The study's contrasts without and with the concreteness of the reply as a covariate\n")
cat("   (b_conc = change in the rating per point of concreteness, at equal condition)\n")
print(format(resB, digits = 3), row.names = FALSE)

# ---------------------------------------------------------------- C. within-message correlation
resC <- do.call(rbind, lapply(names(OUTCOMES), function(o) do.call(rbind, lapply(LLMS, function(L) {
  x <- ratings[[o]][ratings[[o]]$llm == L, ]
  g <- aggregate(cbind(y, conc) ~ prompt_ID + condition, x, mean)
  yc <- g$y - ave(g$y, g$prompt_ID); cc <- g$conc - ave(g$conc, g$prompt_ID)
  r <- cor(yc, cc); dfr <- nrow(g) - length(unique(g$prompt_ID)) - 1
  ci <- tanh(atanh(r) + c(-1, 1) * qnorm(.975) / sqrt(dfr - 1))
  data.frame(outcome = OUTCOMES[[o]], llm = L, replies = nrow(g), r = r, lo = ci[1], hi = ci[2], df = dfr,
             p = 2 * pt(-abs(r * sqrt(dfr / (1 - r^2))), dfr))
}))))
write.csv(resC, file.path(out, "within_message_correlations.csv"), row.names = FALSE)
cat("\n\nC. Within-message correlation between concreteness and the mean rating of the nine raters (seven replies per message)\n")
print(format(resC, digits = 3), row.names = FALSE)
sink()
