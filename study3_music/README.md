# Study 3: awe from music

Clips of music that people had marked as awe-inspiring, joyful, calm, or fearful, played to Qwen2.5-Omni-3B, give one direction for each emotion in the model's activations (layer 24). Each direction is added while the model replies to 180 personal messages that contain only text, at two strengths (0.25 and 0.375), and nine rater models score the replies. The method and the results are in the article ([`../paper/awe_depth.pdf`](../paper/awe_depth.pdf), Study 3) and in its Supplementary Materials. All ratings of the replies are automated evaluations.

The scripts, their messages, and the labels in the data are in Italian. [The glossary](#glossary) translates the main ones; the comments of the scripts are in English.

## What is here

| Path | Content |
|---|---|
| `metadati/insiemi.csv` | The set of each of the 1,841 clips, by its number in the collection of Cowen et al. (2020) |
| `direzioni/vettori.npz` | The directions at every layer: awe, joy, calm, fear, and the 40 sets of random clips, each for both reading points, and awe from stories |
| `controlli/` | Technical checks, recognition of the emotions, choice of the layer and of the reading point, configuration of the replies |
| `materiali/` | The 36 messages used for that choice, and the replies: `risposte_sviluppo.jsonl` (the 36 messages), `risposte_prova.jsonl` (strength 0.25), `risposte_prova375.jsonl` (strength 0.375) |
| `instruments/` | The rating instructions |
| `judging/<set>/` | For the sets `sviluppo`, `prova`, and `prova375`: packets, keys, kept answers (`results/`), and the archive of the calls: the request and the response behind every kept answer, and what was recorded of the calls that failed (an interrupted call may have no response) |
| `logs/` | The ledgers of the calls: Claude Code, OpenAI API, Antigravity |
| `codice/` | The scripts, in the order shown [below](#running-it) |

The archives of requests and responses are packed: `raw.tar.xz` holds the calls of the Anthropic and of the Google raters, `raw_api.tar.xz` those of the OpenAI raters. The set `sviluppo` was rated by the Anthropic raters alone. To unpack all of them:

```bash
for f in judging/*/*.tar.xz; do tar -xJf "$f" -C "$(dirname "$f")"; done
```

## The music

The clips and the listeners' judgments are those of Cowen, Fang, Sauter, and Keltner (2020, *PNAS*). They are not redistributed. The authors provide the audio files through [a form](https://goo.gl/forms/SvcNjZdkmwoojhI82), for non-commercial use, and show the judgments in [an interactive map](https://www.ocf.berkeley.edu/~acowen/music.html). With both, `codice/01_brani.py` builds the table of the clips again and writes the same `metadati/insiemi.csv`.

Qwen2.5-Omni-3B has a license for research use only.

## Running it

Python 3.13 on a computer with Apple silicon, with the environment of `../generation/env/requirements.lock.txt`, and `ffmpeg`. Put the authors' files in `locale.nosync/brani/`, or name their folder in the environment variable `BRANI`, and save the page of the map as `locale.nosync/fonti/mappa_cowen.html`.

```bash
bash codice/00_scarica.sh                                          # the weights
python -B codice/01_brani.py                                       # the sets of clips and the audio at 16 kHz
python -B codice/02_meccanica.py cpu; python -B codice/02_meccanica.py gpu; python -B codice/02_meccanica.py gpu bf16
for s in brani testo scala; do python -B codice/03_attivazioni.py $s; done
python -B codice/04_vettori.py                                     # the directions and the recognition test
python -B codice/00b_messaggi_sviluppo.py
python -B codice/05_sviluppo.py                                    # replies to the 36 messages
python3 -B codice/06_pacchetti.py sviluppo
python3 -B codice/run_claude.py --set sviluppo --workers 6         # the three Anthropic raters on them (see The raters)
python -B codice/05b_scelta.py                                     # the layer and the reading point
python -B codice/07_integrita.py                                   # the text with every direction; the configuration
python -B codice/08_genera.py; python -B codice/08_genera.py 0.375
python3 -B codice/06_pacchetti.py prova; python3 -B codice/06_pacchetti.py prova375
```

**To run a step again,** work in a copy of the repository and first remove from it the results of that step. The scripts of this table do not write over what they find: some stop, the others skip what is already there, so that an interrupted run can be resumed. A fresh copy of the repository has no `locale.nosync/`.

| Step | Results to remove |
|---|---|
| `03_attivazioni.py brani` | `brani_NN.npz` in `locale.nosync/attivazioni/` |
| `00b_messaggi_sviluppo.py` | `materiali/messaggi_sviluppo.jsonl` |
| `05_sviluppo.py`, `08_genera.py` | `materiali/risposte_<set>.jsonl` |
| `06_pacchetti.py` | `judging/<set>/` |
| `07_integrita.py` | `controlli/configurazione.json` |
| The raters | `results/` and the archives of the set in `judging/<set>/`, and `logs/`. The launcher of the OpenAI raters counts the cost in the ledger against the cap in `configs/spending_caps.json`: set there the cap of the new run |

To generate replies with the published directions, without the clips, download the weights with `00_scarica.sh`, copy `direzioni/vettori.npz` to `locale.nosync/attivazioni/vettori.npz` and start from `08_genera.py`, with the configuration in `controlli/configurazione.json`.

### The raters

The Anthropic raters need Claude Code 2.1.358 with a subscription login, the empty folder `/Users/Shared/rs_20261228m/w`, and the folder `/Users/Shared/rs_20261228m/o`. The OpenAI raters need LiteLLM 1.106.12 and a key in `~/.config/api-keys/OPENAI_API_KEY`. The Google raters need Antigravity 1.6.4 with a subscription login and the folder `/Users/Shared/rs_20261228g/ag`, an empty git repository that holds only `.agents/agents/rater.md`, the agent file written in `../study2_images/step3/codice/rate_agy.py` (`AGENT`). Each launcher skips the packets already kept, so it can be stopped and started again. The checks read the archives: unpack them all first.

```bash
python3 -B codice/run_claude.py --set prova --workers 6            # then prova375
env -i HOME="$HOME" PATH=/usr/bin:/bin "$(command -v python)" -B codice/rate_api.py --job prova:r1:luna:A --job prova:r234:luna:A --workers 6      # then terra, sol; then prova375
python3 -B codice/rate_agy.py --run --set prova --workers 10       # then prova375
python3 -B codice/check_requests.py --run                          # every request of Claude Code
python3 -B codice/check_api.py --run                               # every request to the OpenAI API
python3 -B codice/check_agy.py --run prova                         # the request behind every answer of Antigravity; then prova375
```

These scripts compare every archived request with the content it should have. A request that departed from it was set aside unread and sent again: 52 of the Anthropic raters, whose first line lacked one mark of the program (`cc_exact_input=true`), and 21 of the Google raters, which lacked the line that names the model. The archives do not include them; the ledgers do.

Three instructions were used: `r1`, depth or profundity with no definition; `r234`, engagement with fundamental principles, differentiation, and integration; `eq`, by one rater (Sonnet) at strength 0.25, eleven ratings of emotion, style, and quality. The article uses three of them: figurative language, coherence, and expressed awe.

The mixed models and every number of the article come from `../paper/scripts/`.

## Glossary

| Label | Meaning |
|---|---|
| `nessuno` | no steering |
| `awe`, `gioia`, `calma`, `paura` | awe, joy, calm, fear from music |
| `caso`, `caso_N` | direction from 100 clips drawn at random |
| `testo` | awe from stories, the pairs of Study 1 |
| `prova`, `prova375` | the replies at strength 0.25, at strength 0.375 |
| `sviluppo` | the 36 messages used to choose the layer and the reading point |
| `V`, `U` | reading point: mean over the audio tokens (without those whose norm exceeds three times the median), last position after the question; `U_24_0.25` is a reading point, a layer, and a strength |
| `serie`: `pilot`, `replica` | the first set of 60 messages, the second set of 120 |
| `brano`, `gruppo` | clip number, set of the clip (empty for the other clips) |
| `condizione`, `dose`, `livello`, `lettura` | condition, steering strength, layer, reading point |
| `messaggio`, `testo`, `parole`, `finita` | message, text of the reply, its number of words, whether it ended before the limit of tokens |
| `nll`, `ripetizioni`, `seme`, `vettore` | mean negative log-probability of the reply without steering, share of repeated four-word sequences, seed, direction used |
| `scala`, `norma` | mean norm of the residual stream |
| `riconoscimento`, `scelta`, `integrita` | recognition test, choice of the setting, checks of the text |
| `codice`, `materiali`, `controlli`, `metadati`, `direzioni` | code, materials, checks, metadata, directions |
| `locale.nosync/` | local folder for audio, activations, and weights; not in this repository |
