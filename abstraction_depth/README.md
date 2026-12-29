# Rated depth at equal abstraction

The ratings of depth of Study 1 (nine raters) analysed with the ratings of abstraction of the same replies (six raters, `../abstraction/ratings/`) and the concreteness of their words as covariates. The article reports the results at equal underlying structure and at equal intangible content in the Supplementary Results (subsection "Underlying Structure of the Replies of Study 1"); all of them are in `analysis/`. No rating was collected for this analysis.

Frequentist mixed models, as in the study: `outcome ~ condition [+ covariate] + (1 + condition | rater_ID) + (1 + condition | prompt_ID)`, fitted with `afex::mixed` (type 3, REML, optimizer bobyqa); *b*, 95% CI, and *p* from `emmeans` with Satterthwaite degrees of freedom. The covariate is a property of the reply, the same for every rater of depth, centred on its mean over the replies of the two conditions compared.

## What is here

| Path | Content |
|---|---|
| `code/analysis.R` | The analysis. It checks the row counts and that each panel mean equals the mean of the raters' rows, and it prints the SHA-256 of every input. |
| `analysis/depth_with_abstraction_covariate.csv` | Awe − no steering, awe − joy, and joy − no steering on depth, the rating without definition, principles, and complexity: without a covariate, and with the intangible content, the underlying structure, or the concreteness of the words of the reply as a covariate. Without a covariate the estimates are those of the article. |
| `analysis/per_message_regression.csv` | Over the 120 messages, the difference in depth (or in the rating without definition) between the two replies regressed on their difference in a rating of abstraction, with the slope divided by the reliability of that difference, and intervals from 2,000 bootstrap resamples of messages (seed 20261212); and the messages in which the first reply was rated no higher than the second on the rating of abstraction. |
| `analysis/condition_means_plane.csv`, `analysis/awe_against_line_of_other_conditions.csv` | The means of the seven conditions on a rating of abstraction and on depth, and the distance of awe from the line through the six other conditions. |
| `analysis/analysis_output.txt` | Everything the script prints, with the R session. |

## Running it

From this folder, with R, lme4, afex, and emmeans (about 30 seconds):

```bash
Rscript code/analysis.R .. ../abstraction/ratings/analysis_six_raters analysis
```
