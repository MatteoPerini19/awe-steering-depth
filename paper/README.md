# The article and its Supplementary Materials

| File | Content |
|---|---|
| [awe_depth.pdf](awe_depth.pdf) | The article, followed by the Supplementary Materials |
| [awe_depth_manuscript.pdf](awe_depth_manuscript.pdf) | The article alone, double-spaced |
| [awe_depth_supplement.pdf](awe_depth_supplement.pdf) | The Supplementary Materials alone |
| `body.tex`, `preamble.tex`, `awe_depth*.tex`, `strauss_epigraph.tex`, `references.bib` | The LaTeX sources |
| `analysis/` | The tables behind every number: ratings and replies of the three studies, mixed models, means, agreement of the raters |
| `generated/` | The numbers and the tables called by the LaTeX sources. `numbers.json` gives each number with its source; `numbers_vocabulary.json` gives the numbers of the supplementary study, computed from `../vocabulary/results/` |
| `figures/` | The figures |
| `scripts/` | The scripts |

## From the ratings to the PDF

From this folder, with Python (numpy, pandas, scipy, matplotlib 3.11) and R 4.5.2 (lme4, lmerTest, afex, emmeans):

| Step | Script | Reads | Writes |
|---|---|---|---|
| 1 | `scripts/01_build_data.py` | Study 1: the ratings in `../ratings/analysis/`, the replies in `../generation/`, and the ratings of style in `../poetic_language/analysis/`. Studies 2 and 3: the raters' answers, the keys, and the replies | `analysis/ratings.csv.gz`, `analysis/replies.csv.gz` |
| 2 | `scripts/02_mixed_models.R` with `main`, `nll`, `words`, or `style`, and the number of cores | Step 1 | `analysis/mixed_*.csv` |
| 3 | `scripts/03_numbers.py` | Steps 1, 2, 7, and 8, the checks and the rating instructions of Studies 2 and 3, and `../study1_numbers/` | `generated/numbers.tex` and `.json`, `generated/tab_*.tex`, and the tables of means, families, and agreement in `analysis/` |
| 4 | `scripts/04_figures.py` | Steps 2 and 3 | Figures 2 to 5 and S1 |
| 5 | `scripts/05_geometry.py` | Step 2, `../geometry/`, and the directions and settings of Study 1 in `../generation/` | Figure S2 |
| 6 | `scripts/06_vocabulary.py` | `../vocabulary/results/` | The numbers, the tables, and Figures S3 and S4 of the supplementary study |
| 7 | `scripts/07_awe_and_triumph.py` | The activations of the clips and the judgments of the listeners | `analysis/awe_and_triumph.csv`, `analysis/awe_by_country.csv` |
| 8 | `scripts/08_clips_and_films.py` | What people had said of the clips and of the films | `analysis/clips_and_films.csv` |
| – | `scripts/build.sh` | The sources, the numbers, and the figures | Figure 1 and the three PDFs |

Steps 1 to 6 and the PDFs need only files of this repository. The outputs of steps 7 and 8 are in `analysis/`; to run them again takes materials that are not redistributed:

- **Both:** `../study3_music/locale.nosync/brani.csv`, written by `../study3_music/codice/01_brani.py`.
- **Step 7:** the activations of the clips, written by `../study3_music/codice/03_attivazioni.py`, and the listeners' judgments by country, `MeanCategoryRatingsUSA.csv` and `MeanCategoryRatingsCHN.csv`, which the authors provide with the clips. They go in `../study3_music/locale.nosync/ufficiali_autori/giudizi/`.
- **Step 8:** the mean arousal and valence of each film of van Elk et al. (2019), from their authors, added to `../study2_images/step1/metadati/filmati.csv` as the columns `arousal` and `valenza`.

```bash
python3 -B scripts/01_build_data.py
for w in main nll words style; do Rscript scripts/02_mixed_models.R $w 4; done
python3 -B scripts/03_numbers.py
python3 -B scripts/04_figures.py
python3 -B scripts/05_geometry.py
python3 -B scripts/06_vocabulary.py
bash scripts/build.sh
```

`build.sh` needs TeX Live with `latexmk`, Biber, `apa7`, `biblatex-apa`, `pdfpages`, `bookmark`, `pax`, and `newpax`.

## The tables of ratings and replies

`analysis/ratings.csv.gz` has one row per rater, reply, and rating (187,890 rows); `analysis/replies.csv.gz` has one row per reply and strength (5,220 rows: the 180 unsteered replies of Study 3 appear at both strengths). Study, model, strength (`dose`), message, condition, rater, family of the rater, and rating have the same English names in all three studies.

## The epigraph

Bars 5 to 8 of Richard Strauss's *Also sprach Zarathustra*, Op. 30, transcribed for piano by Karl Schmalz (Aibl / Universal Edition, 1903), from the [public-domain edition on IMSLP](https://imslp.org/wiki/Also_sprach_Zarathustra,_Op.30_(Strauss,_Richard)).
