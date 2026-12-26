# Steering Small Language Models With an Awe Direction: Effects on the Rated Depth of Their Replies

Data, code, and materials of the study reported in the article of this title by Matteo Perini (Behavioural Science Institute, Radboud University). The article and its Supplementary Materials are in [`paper/`](paper/).

Two small open-weight language models (Qwen3-4B and SmolLM3-3B) each replied to 120 personal messages under seven conditions: no steering; a direction computed from narratives of awe, joy, curiosity, or amusement added to their activations; a random direction; and a sign-flipped awe direction. Nine language models rated the depth of the 1,680 replies without being told the conditions. For the Supplementary Results, three of these rater models also rated how poetic the language of the replies, of the narratives, and of the probes is, and six of them rated how abstract the replies are. All ratings are automated evaluations by language models; no human rated any reply.

## What is here

| Folder | Content |
|---|---|
| `paper/` | The article and the Supplementary Materials (PDF and LaTeX), the generated tables and figures, and the scripts that write every number, table, and figure from the files of this repository. `paper/NUMBERS_SOURCES.md` gives the source file and column of each number. |
| `materials/awe_bank/` | The bank of matched awe and ordinary narratives, with its theme quotas and authoring brief. |
| `generation/` | The joy, curiosity, and amusement banks (`materials/`); the 120 messages (`instruments/`); the code that computes the directions, steers the models, and generates the replies (`code/`); the settings (`configs/`); the directions (`models/<model>/vectors/`); and the 1,680 replies (`models/<model>/generations/`). |
| `packets/` | The packets in which the replies and the probes were given to the raters, and the keys that link reply codes to conditions. |
| `ratings/` | The plan of the ratings (`PLAN.md`), the rating instructions (`instruments/`), the code that calls the raters and checks their answers (`code/`), the kept answers with every archived request and response (`judging/`), one line per attempt (`logs/`), the coding of the raters' closing answers (`blinding/`), and the analysis with its outputs (`analysis/`, `code/*.R`). |
| `local_rater/` | The same for the local rater (Qwen3.5 9B through Ollama), which was not admitted and is reported on its own. |
| `poetic_language/` | Supplementary Results, "Poetic Language": the ratings of poetic language by three raters (plan, instructions, code, kept answers with every archived request and response, ledger) and their analysis. |
| `abstraction/` | Supplementary Results, "Abstraction": the ratings of abstraction by six raters, laid out as in `poetic_language/`, and the concreteness and specificity of the words of the replies and of the narratives. |
| `abstraction_depth/` | Supplementary Results, "Abstraction": the study's ratings of depth analysed with the ratings of abstraction as covariates. |

## Reproducing the numbers, tables, and figures of the article

No statistical model is fitted in this step: the scripts read the analysis outputs and the data files and write the numbers and tables that the LaTeX sources call.

```bash
cd paper
python -B scripts/make_numbers.py     # needs pandas and numpy; writes generated/ and NUMBERS_SOURCES.md
python -B scripts/make_figures.py     # needs matplotlib; writes figures/
bash scripts/build.sh                 # needs TeX Live with apa7, biblatex-apa, and biber; writes the two PDFs
```

## Running the analysis, the raters, or the generation

- **Analysis.** `ratings/README.md` gives the command (`code/run_analysis.sh` with the list of raters). It needs R 4.5.2 with lme4 2.0-1, afex 1.5-1, emmeans 2.0.3, pbkrtest 0.5.5, and ordinal 2025.12-29, and Python with pandas. The analyses of the Supplementary Results have their commands in the README of their folders (`poetic_language/`, `abstraction/`, `abstraction_depth/`).
- **Raters.** `ratings/README.md` and `ratings/PLAN.md` describe each route. The raters are not deterministic, and each route needs its own account or key.
- **Generation.** The scripts in `generation/code/` run in the order of their numbers. The model weights are not included: `generation/models/<model>/model_manifest.json` gives each model's repository, revision, and file hashes. The per-narrative activations (1.2 GB) are not included either; `02_extract.py` rebuilds them. Python packages are pinned in `generation/env/requirements.lock.txt`.

## Privacy

In the archived requests and responses, the account's e-mail address, account and device identifiers, and the home folder's path are replaced by placeholders (`ratings/PLAN.md`, section 5; `poetic_language/PLAN.md` and `abstraction/ratings/PLAN.md`, section 3). In `generation/models/<model>/model_manifest.json`, the local path of the model weights is replaced by `<LOCAL_MODEL_DIR>`.

## License and citation

Code: MIT License (`LICENSE`). Data, materials, and text: Creative Commons Attribution 4.0 International (`LICENSE-DATA.md`). The two steered models and the rater models are the property of their developers and are not redistributed here, nor are the norms of words used in `abstraction/analysis/` (`abstraction/README.md` gives their sources). To cite this repository, see `CITATION.cff`.
