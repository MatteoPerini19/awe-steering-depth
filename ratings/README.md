# Depth of steered replies, rated with the four ratings of the preregistration "Shared Awe and Depth in Conversations"

Language-model raters score the depth of replies that two small language models wrote with and without steering of their activations, using the four holistic 1–7 ratings that the preregistration fixes for transcripts. The ratings are automated evaluations. The procedure is in [PLAN.md](PLAN.md).

## What is here

| Path | Content |
|---|---|
| `PLAN.md` | The procedure: material, instruments and message, departures from the preregistration, raters and what each route sends, collection, validation and acceptance, admission to the panel, outcomes, analysis |
| `instruments/PREREG_R1_DEPTH_PROFUNDITY_v1.md` | Rating 1: depth or profundity, no definition |
| `instruments/PREREG_R234_PRINCIPLES_DIFFERENTIATION_INTEGRATION_v2.md` | Ratings 2 to 4: engagement with fundamental principles, differentiation of ideas, integration of ideas |
| `code/rate.py` | Claude raters through Claude Code; also the message (`build_prompt`), the system text and the check of an answer (`validate`), which every launcher imports |
| `code/run_claude.py` | The Claude raters on the steered models' packets in the order of the plan (packet by packet, alternating the two steered models), through `rate.py`'s functions |
| `code/rate_api.py` | Raters reached through a provider's API (OpenAI, Gemini), built on LiteLLM |
| `code/requirements_api.txt` | Pinned Python packages of `rate_api.py` |
| `code/check_requests.py` | Check of every archived request against the acceptance rule of PLAN.md, section 5 |
| `code/redact_archives.py` | Replacement of the account's e-mail address, the account and device identifiers and the home folder's path by the placeholders of PLAN.md, section 5 |
| `code/mixed_models.R`, `multistart.R`, `profile_tau.R`, `ordinal_models.R`, `sensitivity.R`, `lrt_linear.R` | The statistical models of PLAN.md, section 10 |
| `code/analysis.py`, `code/analysis_steps.py`, `code/run_analysis.sh` | The analysis, with the list of raters as a parameter; `analysis/REPORT.md` is its report |
| `judging/<set>/results/<instrument>/<rater>/<pass>/packet_NN.json` | Kept answers, with the call's metadata in `_call` and the replies left out in `_dropped` |
| `judging/<set>/raw/…` (Claude Code) and `judging/<set>/raw_api/…` (API) | Every attempt: the message, the request and the response as sent and received, with the placeholders of PLAN.md, section 5 |
| `logs/ledger.jsonl`, `logs/api_ledger.jsonl` | One line per attempt, Claude Code and API raters |
| `blinding/CODING.md`, `blinding/closing_answer_codes.csv`, `blinding/coding_files/` | The coding of what the raters' closing answers name (PLAN.md, section 10.11): its rules, the codes with the passages that support them, and the coders' files |
| `analysis/` | Long data, model outputs, tables and the report, for the raters listed in `analysis/panel.json` |

The packets and keys are read from `../packets/`. The local rater (Qwen) has its launcher and records in `../local_rater/`.

## Running it

Claude raters, from this folder:

```bash
python3 code/rate.py --raters sonnet haiku opus --sets val_probes --claude-auth login --workers 2
python3 code/run_claude.py --raters sonnet haiku opus --workers 2
```

API raters, from this folder, with an empty environment (one key file per run; a test call first, then the jobs):

```bash
python3 -m venv ~/.venvs/prereg_depth_api && ~/.venvs/prereg_depth_api/bin/pip install -r code/requirements_api.txt
env -i HOME="$HOME" PATH=/usr/bin:/bin ~/.venvs/prereg_depth_api/bin/python code/rate_api.py --diag --rater carbon
env -i HOME="$HOME" PATH=/usr/bin:/bin ~/.venvs/prereg_depth_api/bin/python code/rate_api.py \
    --job val_probes:r1:carbon:C --job val_probes:r234:carbon:C --workers 3
```

Each launcher skips the packets already kept, so it can be stopped and started again. The keys are read from `~/.config/api-keys/`: `OPENAI_API_KEY` for the OpenAI raters, `GEMINI_API_KEY` for the Gemini raters (paid tier). At most three calls run at a time over all runs of `rate_api.py`.

Analysis, with the raters whose collection is complete (a rater of another folder is given as name=folder, for example `qwen=../local_rater/judging`). The outputs in `analysis/` come from:

```bash
bash code/run_analysis.sh sonnet haiku opus luna terra sol carbon argon hydrogen
```

The local rater did not reach the required coverage of the replies, so it is not in the list (`../local_rater/README.md`).

The analysis requires every input to be read in full and the models to be fitted in a local folder, since a file of a synced folder such as iCloud Drive can be cloud-only and read empty; `run_analysis.sh` does both, and its outputs replace those in `analysis/`.
