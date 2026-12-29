# Abstraction of the replies

Two kinds of measures of the abstraction of the 1,680 replies of Study 1. The article reports the ratings of underlying structure and of intangible content in the Supplementary Results (subsection "Underlying Structure of the Replies of Study 1"); all the results are in this folder.

- **Ratings** (`ratings/`). Six rater models of two families rated every reply on five ratings from 1 to 7: how abstract the reply is, with no definition; generality; underlying structure; intangible content; and comparison with another domain. The raters were Sonnet, Haiku, and Opus, through Claude Code, and Luna, Terra, and Sol, through the OpenAI API. Each call held one message and its seven replies. The procedure is in [ratings/PLAN.md](ratings/PLAN.md). All ratings are automated evaluations; no human rated the replies.
- **Words** (`analysis/`). The concreteness of the content words of each reply and of the narratives behind the directions (norms of Brysbaert, Warriner, & Kuperman, 2014), and the specificity of the words of each reply (WordNet 3.0; norms of Muraki & Pexman). The analysis of the ratings uses them as covariates and in its checks of validity.

## What is here

| Path | Content |
|---|---|
| `ratings/PLAN.md` | The procedure and the analysis of the ratings |
| `ratings/instruments/` | The two rating texts: `REPLY_A1_ABSTRACT_v1.md` (no definition) and `REPLY_A2345_FOUR_FEATURES_v1.md` (the four other ratings) |
| `ratings/code/build_packets.py` | Packets and keys (`judging/<set>/packets/A/`, `key/`, `manifest.json`), built from the files of this repository |
| `ratings/code/rate.py`, `ratings/code/run_claude.py` | The message, the check of an answer, and the launcher of the Claude raters through Claude Code |
| `ratings/code/rate_api.py`, `ratings/code/requirements_api.txt`, `ratings/configs/spending_caps.json` | The launcher of the OpenAI raters (built on LiteLLM, with pinned packages) and its spending cap |
| `ratings/code/check_requests.py` | The check of every archived request, of both routes, against the acceptance rules of `ratings/PLAN.md`, section 3 |
| `ratings/code/redact_archives.py` | The placeholders of the archives (`ratings/PLAN.md`, section 3) |
| `ratings/code/analysis.R` | The analysis of `ratings/PLAN.md`, sections 7 and 8, for the list of raters given in `RATERS` |
| `ratings/judging/<set>/` | Packets, keys, kept answers (`results/`), and every attempt with its message, request, and response: Claude raters in `raw/`, OpenAI raters in `raw_api/` |
| `ratings/logs/ledger.jsonl`, `ratings/logs/api_ledger.jsonl` | One line per attempt: Claude raters, OpenAI raters |
| `ratings/analysis_six_raters/` | The results of the analysis with the six raters |
| `analysis/concreteness.R` | The concreteness of the words of each reply, and its relation to the study's ratings |
| `analysis/specificity.R` | The specificity of the words of each reply, and its relation to the study's ratings |
| `analysis/narratives.R` | The concreteness and specificity of the narratives from which the directions were computed |
| `analysis/output/` | The results of the three scripts |

In the archives of the Claude raters, the account's e-mail address, the account and device identifiers, and the home folder's path are replaced by placeholders; the archives of the OpenAI raters hold no key (`ratings/PLAN.md`, section 3). Every archived request passes `ratings/code/check_requests.py --run`.

## The norms of the words

The norms are not redistributed here. The scripts in `analysis/` take their paths as arguments:

- concreteness: `Concreteness_ratings_Brysbaert_et_al_BRM.txt`, the supplementary material of Brysbaert, M., Warriner, A. B., & Kuperman, V. (2014), Concreteness ratings for 40 thousand generally known English word lemmas, *Behavior Research Methods*, 46(3), 904–911;
- WordNet 3.0: the folder holding `index.noun` and `data.noun` (Princeton University, https://wordnet.princeton.edu/);
- specificity: `Specificity_Ratings_Eng.04.17.2025.csv`, the English specificity norms of Muraki, E. J., & Pexman, P. M. (https://osf.io/bz635/).

## Running it

The words, from this folder:

```bash
Rscript analysis/concreteness.R .. <concreteness norms> analysis/output
Rscript analysis/specificity.R .. <concreteness norms> <WordNet folder> <specificity norms> analysis/output
Rscript analysis/narratives.R .. <concreteness norms> <WordNet folder> <specificity norms> analysis/output
```

The ratings, from `ratings/`. The Claude raters need Claude Code 2.1.333 with a subscription login, and the empty working folder `/Users/Shared/rs_20261202/w`; the OpenAI raters need a key in `~/.config/api-keys/OPENAI_API_KEY`. The analysis needs R with lme4, afex, emmeans, and jsonlite, as the main analysis does.

```bash
python3 -B code/build_packets.py --repo ../..                                              # once; stops if a set already has packets
python3 -B code/rate.py --raters sonnet haiku opus --sets rep_qwen3_4b --inst a1 --diag    # test calls
python3 -B code/check_requests.py --diag
python3 -B code/run_claude.py --raters sonnet haiku opus --workers 6                       # the 1,440 calls of the Claude raters
python3 -m venv ~/.venvs/abstraction_api && ~/.venvs/abstraction_api/bin/pip install -r code/requirements_api.txt
env -i HOME="$HOME" PATH=/usr/bin:/bin ~/.venvs/abstraction_api/bin/python -B code/rate_api.py --diag --rater luna    # test call; then terra, sol
env -i HOME="$HOME" PATH=/usr/bin:/bin ~/.venvs/abstraction_api/bin/python -B code/rate_api.py --workers 6 \
    --job rep_qwen3_4b:a1:luna:A --job rep_qwen3_4b:a2345:luna:A --job rep_smollm3_3b:a1:luna:A --job rep_smollm3_3b:a2345:luna:A   # and terra, sol
python3 -B code/check_requests.py --run
RATERS=sonnet,haiku,opus,luna,terra,sol Rscript code/analysis.R ../.. ../analysis/output analysis_six_raters
```

Each launcher skips the packets already kept, so it can be stopped and started again.
