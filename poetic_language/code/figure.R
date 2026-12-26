# Figure: the seven conditions in the plane of poetic style and depth,
# with the line through the six conditions other than awe, and the probes of the depth ratings (the same content in plain and in
# lyrical style). Reads the outputs of code/analysis.R.
#
#   Rscript code/figure.R analysis
#
# Writes analysis/fig_poeticness_depth.png and .pdf.

suppressPackageStartupMessages(library(ggplot2))
args <- commandArgs(trailingOnly = TRUE); stopifnot(length(args) == 1)
a <- args[1]
cm <- read.csv(file.path(a, "condition_means_plane.csv"))
pr <- read.csv(file.path(a, "probes_by_style.csv"))
ln <- read.csv(file.path(a, "awe_against_line_of_other_conditions.csv"))
ln <- ln[ln$outcome == "depth" & ln$poeticness == "poetic_style", ]
val <- read.csv(file.path(a, "probes_validity.csv"))

MODELS <- c(qwen3_4b = "Qwen3-4B", smollm3_3b = "SmolLM3-3B")
COND <- c(baseline = "nessuno steering", awe = "awe", joy = "gioia", curiosity = "curiosità", amusement = "divertimento",
          random = "direzione casuale", signflip = "segno invertito")
INK <- "#191919"; INK2 <- "#666666"; GRID <- "#e6e6e6"; GRAY <- "#8c8c8c"
COL <- c(awe = "#257de0", joy = "#f47230", other = GRAY); PROBE <- "#00b894"

cm$model <- factor(MODELS[cm$llm], levels = MODELS)
cm$group <- ifelse(cm$condition %in% c("awe", "joy"), cm$condition, "other")

# the line through the six other conditions, from the smallest of their x to awe's x
lines <- do.call(rbind, lapply(names(MODELS), function(L) {
  x <- cm[cm$llm == L & cm$condition != "awe", ]; m <- lm(depth ~ poetic_style, x)
  aw <- cm[cm$llm == L & cm$condition == "awe", ]
  xs <- c(min(x$poetic_style), aw$poetic_style)
  data.frame(model = MODELS[[L]], x = xs[1], xend = xs[2], y = sum(coef(m) * c(1, xs[1])), yend = sum(coef(m) * c(1, xs[2])),
             awe_x = aw$poetic_style, awe_y = aw$depth, pred = sum(coef(m) * c(1, xs[2])))
}))
lines$model <- factor(lines$model, levels = MODELS)
stopifnot(all(abs(lines$pred - ln$awe_predicted[match(names(MODELS)[match(lines$model, MODELS)], ln$llm)]) < 1e-9))

# labels of the conditions, placed by hand
lab <- rbind(
  data.frame(llm = "qwen3_4b", condition = c("awe", "joy", "amusement", "curiosity", "cluster"),
             x = c(3.41, 3.37, 2.57, 1.50, 1.00), y = c(3.99, 3.44, 3.22, 3.30, 2.74), hjust = c(1, 0, 0, 0.5, 0)),
  data.frame(llm = "smollm3_3b", condition = c("awe", "joy", "amusement", "curiosity", "cluster"),
             x = c(2.54, 2.18, 1.84, 1.05, 1.00), y = c(3.96, 3.28, 2.95, 3.25, 2.62), hjust = c(1, 0, 0, 0, 0)))
lab$text <- ifelse(lab$condition == "cluster", "nessuno steering, direzione casuale, segno invertito", COND[lab$condition])
lab$model <- factor(MODELS[lab$llm], levels = MODELS)

# the probes: the six styles of each content, and the arrow from plain to lyrical style; repeated in both panels
pr <- do.call(rbind, lapply(MODELS, function(M) cbind(pr, model = M)))
pr$model <- factor(pr$model, levels = MODELS)
arr <- do.call(rbind, lapply(c("deep", "shallow"), function(cn) {
  p <- pr[pr$content == cn & pr$style == "plain", ]; w <- pr[pr$content == cn & pr$style == "awe", ]
  dd <- val$mean[val$outcome == "depth" & val$contrast == paste("awe style - plain style,", cn)]
  ds <- val$mean[val$outcome == "poetic_style" & val$contrast == paste("awe style - plain style,", cn)]
  data.frame(model = p$model, content = cn, x = p$poetic_style, y = p$depth, xend = w$poetic_style, yend = w$depth,
             text = sprintf("Sonde, contenuto %s: da stile piano a lirico (stile %+.1f, profondità %+.2f)",
                            c(deep = "profondo", shallow = "superficiale")[[cn]], ds, dd),
             ty = ifelse(cn == "deep", p$depth + 0.27, p$depth + 0.25))
}))

g <- ggplot() +
  geom_point(data = pr, aes(poetic_style, depth), shape = 21, size = 2.2, fill = PROBE, colour = "white", stroke = 0.6, alpha = 0.55) +
  geom_segment(data = arr, aes(x, y, xend = xend, yend = yend), colour = PROBE, linewidth = 0.7,
               arrow = arrow(length = unit(2.2, "mm"), type = "closed")) +
  geom_text(data = arr, aes(3.55, ty, label = text), colour = INK2, size = 2.8, hjust = 0.5) +
  geom_segment(data = lines, aes(x, y, xend = xend, yend = yend), colour = INK2, linewidth = 0.6, linetype = "22") +
  geom_segment(data = lines, aes(awe_x, pred, xend = awe_x, yend = awe_y), colour = COL[["awe"]], linewidth = 0.5) +
  geom_text(data = lines, aes(awe_x + 0.08, (pred + awe_y) / 2, label = sprintf("%+.2f", awe_y - pred)), colour = INK,
            size = 2.8, hjust = 0) +
  geom_point(data = cm, aes(poetic_style, depth, fill = group), shape = 21, size = 3.2, colour = "white", stroke = 0.7) +
  geom_text(data = lab, aes(x, y, label = text, hjust = hjust), colour = INK, size = 2.9) +
  scale_fill_manual(values = COL, guide = "none") +
  facet_wrap(~ model, nrow = 1) +
  scale_x_continuous("Stile poetico (1-7; media di tre valutatori Claude)", limits = c(0.9, 6.2), breaks = 1:6) +
  scale_y_continuous("Profondità (1-7; media dei nove valutatori dello studio)", limits = c(1.5, 5.8), breaks = 2:5) +
  labs(title = "Lo stile poetico da solo non sposta la profondità",
       subtitle = paste0("Le sonde (stesso contenuto) si spostano a destra senza salire. Tra le condizioni di steering le più poetiche ",
                         "sono anche le più profonde;\nawe sta sopra la retta delle altre sei condizioni."),
       caption = paste0("Punti grandi: medie per condizione sulle 120 risposte di ciascun modello. Retta tratteggiata: regressione sulle sei ",
                        "condizioni diverse da awe (descrittiva, sei punti);\nsegmento blu: distanza di awe dalla retta. Punti piccoli: ",
                        "le sei versioni di stile delle sonde (le stesse nei due pannelli).")) +
  theme_minimal(base_size = 10) +
  theme(panel.grid.minor = element_blank(), panel.grid.major = element_line(colour = GRID, linewidth = 0.3),
        strip.text = element_text(colour = INK, face = "bold", size = 10, hjust = 0),
        axis.title = element_text(colour = INK2, size = 9), axis.text = element_text(colour = INK2),
        plot.title = element_text(colour = INK, face = "bold", size = 12),
        plot.subtitle = element_text(colour = INK2, size = 9), plot.caption = element_text(colour = INK2, size = 7.5, hjust = 0),
        plot.background = element_rect(fill = "white", colour = NA), panel.spacing = unit(1.2, "lines"))
ggsave(file.path(a, "fig_poeticness_depth.png"), g, width = 10, height = 5.6, dpi = 200, device = ragg::agg_png, bg = "white")
ggsave(file.path(a, "fig_poeticness_depth.pdf"), g, width = 10, height = 5.6, device = grDevices::pdf, bg = "white")
cat("written\n")
