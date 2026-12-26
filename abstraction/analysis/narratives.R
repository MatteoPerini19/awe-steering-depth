# Lexical concreteness and specificity of the narratives from which the steering directions were computed.
#
#   Rscript narratives.R <repository> <concreteness_norms.txt> <wordnet_dict_dir> <specificity_norms.csv> <output_dir>
#
# Each direction of the study is the mean, over the extraction pairs of its bank, of the difference between the activations
# of an emotion narrative and of its neutral twin, pooled over the tokens after their shared opening sentence (generation/
# code/03_vectors.py of the repository). Both narratives of a pair start with the same opening (field "scene").
#
# Banks (in the repository):
#   awe        materials/awe_bank/pairs.jsonl (awe_text, neutral_text); split from generation/configs/partitions_awe_v2.json
#   joy        generation/materials/joy_v1/joy.jsonl (emotion_text, neutral_text, split)
#   curiosity  generation/materials/comparators_v1/interest_curiosity.jsonl
#   amusement  generation/materials/comparators_v1/amusement.jsonl
#
# Measures, on the text after the shared opening, with the words and norms of concreteness.R and specificity.R:
#   conc       mean concreteness (1-5) of the content words (Brysbaert, Warriner, & Kuperman, 2014)
#   spec_wn    mean WordNet specificity, (1 + d) / 20, of the nouns (Bolognesi, Burgers, & Caselli, 2020)
#   spec_norm  mean human specificity rating (0-1) of the content words found in the norms (Muraki & Pexman, 2026)
# For each bank and measure: the paired difference emotion - neutral over the extraction pairs (the pairs the direction was
# computed from), with its 95% t interval, p and d_z; the same over all pairs of the bank as a check.

suppressPackageStartupMessages(library(jsonlite))
options(width = 150, digits = 4)
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 5)
repo <- args[1]; norms_file <- args[2]; wn_dir <- args[3]; spec_file <- args[4]; out <- args[5]
dir.create(out, showWarnings = FALSE, recursive = TRUE)

# ---------------------------------------------------------------- norms (as in concreteness.R and specificity.R)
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
dn <- readLines(file.path(wn_dir, "data.noun")); dn <- dn[!grepl("^  ", dn)]
f <- strsplit(sub(" \\| .*$", "", dn), " ", fixed = TRUE)
offset <- vapply(f, `[`, "", 1)
hyper <- lapply(f, function(x) {
  i <- 5 + 2 * strtoi(x[4], 16L); p <- as.integer(x[i])
  if (p == 0) return(character(0))
  q <- matrix(x[(i + 1):(i + 4 * p)], nrow = 4)
  q[2, q[1, ] %in% c("@", "@i")]
})
hyper <- list2env(setNames(hyper, offset))
depth_cache <- new.env()
depth <- function(o) {
  if (!is.null(v <- depth_cache[[o]])) return(v)
  h <- hyper[[o]]
  v <- if (!length(h)) 0L else 1L + max(vapply(h, depth, integer(1)))
  assign(o, v, envir = depth_cache); v
}
ix <- readLines(file.path(wn_dir, "index.noun")); ix <- ix[!grepl("^  ", ix)]
g <- strsplit(ix, " ", fixed = TRUE)
first_sense <- setNames(vapply(g, function(x) x[7 + as.integer(x[4])], ""), vapply(g, `[`, "", 1))
stopifnot(depth(first_sense[["entity"]]) == 0, depth(first_sense[["dog"]]) == 13)
sn <- read.csv(spec_file, stringsAsFactors = FALSE)
stopifnot(nrow(sn) == 8513, !anyDuplicated(sn$Word))
spec_norm <- setNames(sn$Value, tolower(sn$Word))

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
content_words <- function(text) {
  tk <- tokens(text)
  hit <- vapply(tk, lookup, character(1), USE.NAMES = FALSE)
  found <- !is.na(hit); h <- hit[found]
  aux <- tk[found] %in% AUX | h %in% AUX
  h[!(pos[h] %in% CLOSED) & !aux]
}
score <- function(text) {
  h <- content_words(text)
  nw <- h[pos[h] == "Noun" & h %in% names(first_sense)]
  hs <- h[h %in% names(spec_norm)]
  c(n_content = length(h), n_noun_wn = length(nw), n_norm = length(hs), conc = mean(conc[h]),
    spec_wn = if (length(nw)) mean((1 + vapply(first_sense[nw], depth, integer(1))) / 20) else NA,
    spec_norm = if (length(hs)) mean(spec_norm[hs]) else NA)
}

# ---------------------------------------------------------------- banks
rd <- function(p) stream_in(file(file.path(repo, p)), verbose = FALSE)
awe <- rd("materials/awe_bank/pairs.jsonl")
part <- fromJSON(file.path(repo, "generation/configs/partitions_awe_v2.json"))$pair_partition
awe$split <- unlist(part[awe$pair_id])
stopifnot(nrow(awe) == 120, !anyNA(awe$split))
banks <- list(
  awe = data.frame(pair_id = awe$pair_id, split = awe$split, opening = awe$scene, emotion = awe$awe_text, neutral = awe$neutral_text),
  joy = with(rd("generation/materials/joy_v1/joy.jsonl"), data.frame(pair_id, split, opening = scene, emotion = emotion_text, neutral = neutral_text)),
  curiosity = with(rd("generation/materials/comparators_v1/interest_curiosity.jsonl"), data.frame(pair_id, split, opening = scene, emotion = emotion_text, neutral = neutral_text)),
  amusement = with(rd("generation/materials/comparators_v1/amusement.jsonl"), data.frame(pair_id, split, opening = scene, emotion = emotion_text, neutral = neutral_text)))
rows <- do.call(rbind, lapply(names(banks), function(b) {
  x <- banks[[b]]
  stopifnot(all(startsWith(x$emotion, x$opening)), all(startsWith(x$neutral, x$opening)))
  post <- function(t, o) substr(t, nchar(o) + 1, nchar(t))
  se <- t(vapply(seq_len(nrow(x)), function(i) score(post(x$emotion[i], x$opening[i])), numeric(6)))
  sn_ <- t(vapply(seq_len(nrow(x)), function(i) score(post(x$neutral[i], x$opening[i])), numeric(6)))
  rbind(data.frame(bank = b, pair_id = x$pair_id, split = x$split, text = "emotion", se),
        data.frame(bank = b, pair_id = x$pair_id, split = x$split, text = "neutral", sn_))
}))
write.csv(rows, file.path(out, "narratives_by_text.csv"), row.names = FALSE)

sink(file.path(out, "narratives_output.txt"), split = TRUE)
cat("R", as.character(getRversion()), "\n")
cat("Pairs by bank and split:\n"); print(table(rows$bank[rows$text == "emotion"], rows$split[rows$text == "emotion"]))
cat("\nMean content words, WordNet nouns and words with a specificity rating per text, after the shared opening:\n")
print(aggregate(cbind(n_content, n_noun_wn, n_norm) ~ bank + text, rows, mean), row.names = FALSE)
res <- do.call(rbind, lapply(names(banks), function(b) do.call(rbind, lapply(c("extraction", "all"), function(s) {
  do.call(rbind, lapply(c("conc", "spec_wn", "spec_norm"), function(m) {
    x <- rows[rows$bank == b & (s == "all" | rows$split == s), ]
    e <- x[x$text == "emotion", ]; n <- x[x$text == "neutral", ]
    stopifnot(identical(e$pair_id, n$pair_id))
    d <- e[[m]] - n[[m]]; d <- d[!is.na(d)]
    tt <- t.test(d)
    data.frame(bank = b, pairs = s, measure = m, n = length(d), mean_emotion = mean(e[[m]], na.rm = TRUE),
               mean_neutral = mean(n[[m]], na.rm = TRUE), diff = mean(d), lo = tt$conf.int[1], hi = tt$conf.int[2],
               p = tt$p.value, dz = mean(d) / sd(d))
  }))
}))))
write.csv(res, file.path(out, "narratives_differences.csv"), row.names = FALSE)
cat("\nEmotion minus neutral narrative, after the shared opening (conc: negative = the emotion narrative is more abstract;\n")
cat("spec_wn and spec_norm: negative = the emotion narrative is more generic)\n")
print(format(res, digits = 3), row.names = FALSE)
sink()
