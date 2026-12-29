# Ratings of poetic language

Three Claude raters (Sonnet, Haiku, and Opus, through Claude Code) rated how poetic the language is in three sets of texts: the narratives from which the emotion directions were computed, the 1,680 replies of Study 1, and the probes of the depth ratings (the same content written in six styles, one of them lyrical). The analysis asks whether the effect of awe steering on rated depth is an effect of poetic language. The article reports its main results in the Supplementary Results (subsection "Length, Predictability, and Style of the Replies"); all of them are in `analysis/`. The procedure is in [PLAN.md](PLAN.md). All ratings are automated evaluations; no human rated the texts.

Two ratings from 1 to 7, in separate calls: how poetic the language is, with no definition (p1), and poetic style, defined as figurative language, imagery, and heightened wording, judged on the language and not on the content (p2).

## What is here

| Path | Content |
|---|---|
| `PLAN.md` | The procedure and the analysis |
| `instruments/` | The four rating texts: p1 and p2, each in a version for replies to a message (`REPLY_*`) and in a version for narratives (`NARR_*`) |
| `code/build_packets.py` | Packets and keys (`judging/<set>/packets/A/`, `key/`, `manifest.json`), built from the files of this repository |
| `code/rate.py`, `code/run_claude.py` | The message, the check of an answer, and the launcher of the raters through Claude Code |
| `code/check_requests.py` | The check of every archived request against the acceptance rule of `PLAN.md`, section 3 |
| `code/redact_archives.py` | The placeholders of the archives (`PLAN.md`, section 3) |
| `code/analysis.R` | The analysis of `PLAN.md`, sections 7 and 8 |
| `code/figure.R` | The figure of the seven conditions in the plane of poetic style and depth (`analysis/fig_poeticness_depth.png`, `.pdf`) |
| `code/covariate_slopes.R` | The slopes of the covariate in the models of `PLAN.md`, section 8.4.2, at full precision (`analysis/covariate_slopes.csv`); it stops unless its estimates agree with `analysis/depth_with_poeticness_covariate.csv` |
| `judging/<set>/` | For the sets `narratives`, `rep_qwen3_4b`, `rep_smollm3_3b`, and `val_probes`: packets, keys, kept answers (`results/`), and every attempt with its message, request, and response (`raw/`) |
| `logs/ledger.jsonl` | One line per attempt |
| `analysis/` | The results of `code/analysis.R`, `code/figure.R`, and `code/covariate_slopes.R` |

In the archives, the account's e-mail address, the account and device identifiers, and the home folder's path are replaced by placeholders (`PLAN.md`, section 3). Every archived request passes `code/check_requests.py --run`.

## Running it

From this folder. The raters need Claude Code 2.1.339 with a subscription login, and the empty working folder `/Users/Shared/rs_20261208/w`. The analysis needs R with lme4, afex, emmeans, and jsonlite, as the main analysis does, and the figure needs ggplot2.

```bash
python3 -B code/build_packets.py --repo ..                                                  # once; stops if a set already has packets
python3 -B code/rate.py --raters sonnet haiku opus --sets narratives --inst p1 --diag          # test calls
python3 -B code/check_requests.py --diag
python3 -B code/run_claude.py --raters sonnet haiku opus --workers 6                           # the 1,710 calls
python3 -B code/check_requests.py --run
Rscript code/analysis.R .. ../abstraction/ratings/analysis_six_raters/panel_means_by_reply.csv analysis
Rscript code/figure.R analysis
Rscript code/covariate_slopes.R .. analysis
```

The rating of comparison with another domain, which the analysis uses as a covariate in a sensitivity analysis, comes from the ratings of abstraction (`../abstraction/`).
