# Study 2: awe from images

Four collections of images that people rated for awe, shown to Qwen3-VL-4B-Instruct without any text, give a direction in the model's activations (layer 24). The direction is added while the model replies to 180 personal messages that contain only text, and nine rater models score the replies. The method and the results are in the article ([`../paper/awe_depth.pdf`](../paper/awe_depth.pdf), Study 2) and in its Supplementary Materials. All ratings of the replies are automated evaluations.

The scripts, their messages, and the labels in the data are in Italian. [The glossary](#glossary) translates the main ones; the comments of the scripts are in English.

## What is here

| Path | Content |
|---|---|
| `step1/codice/` | Download of the open collections, choice of the images by rule, and extraction of the frames |
| `step1/metadati/` | The images used, with file name in the source, role, pair, second of the film, SHA-256, and simple visual descriptors (light, color, detail). `scaricati.csv` gives the address of every source, with size and SHA-256 |
| `step1/controlli/non_indipendenti.csv` | Images left out because the same shot appears twice |
| `step1/configurazione.json` | The settings of the choice and of the extraction |
| `step2/codice/`, `step2/materiali/` | The directions and their checks, with the 48 situations of the check on awe: 24 to choose the layer, 24 to test the direction |
| `step2/direzioni/vettori.npz` | The directions at every layer: awe, amusement, awe from stories, 40 directions with the labels of awe and comparison shuffled, the directions of parts of the images, and the directions read at the last position, with 40 shuffled ones of their own |
| `step2/controlli/` | The results of the checks |
| `step3/materiali/risposte_0.25.jsonl` | The 1,020 replies, with message, condition, and predictability |
| `step3/instruments/` | The rating instructions |
| `step3/judging/`, `step3/judging_gemini/` | Packets, keys, kept answers (`results/`), and the archive of the calls, for the Anthropic and OpenAI raters and for the Google raters. The archive holds the request and the response behind every kept answer, and what was recorded of the calls that failed (an interrupted call may have an empty request or no response). `d0` holds the 72 test replies, `d0.25` the replies of the study |
| `step3/logs/` | The ledgers of the calls: Claude Code, OpenAI API, Antigravity |
| `step3/codice/` | Replies, packets, launchers of the raters, and checks of the requests |

The archives of requests and responses are packed: in `judging/`, `raw.tar.xz` holds the calls of the Anthropic raters and `raw_api.tar.xz` those of the OpenAI raters; in `judging_gemini/`, `raw.tar.xz` holds the calls of the Google raters and `non_conformi.tar.xz` the six that were set aside. To unpack all of them:

```bash
for f in step3/judging*/d0*/*.tar.xz; do tar -xJf "$f" -C "$(dirname "$f")"; done
```

## The images

| Collection | Folder of the corpus | Where the materials and the ratings are |
|---|---|---|
| Films of van Elk et al. (2019) | `van_elk` | To be obtained from the authors |
| Short videos of Mazeika et al. (2022) | `vce_coppie` | https://github.com/hendrycks/emodiversity |
| Photographs with the ratings of Morawetz et al. (2026): Salford Nature Environments Database, Project Soothe, Affective Images of Climate Change | `foto_coppie` | Addresses in `step1/metadati/scaricati.csv` |
| Nature films of Bogaert et al. (2024) | `bogaert` | https://osf.io/fjx8h/ |

Four more sets serve only to test the direction: photographs of OASIS (`oasis_prova`), other short videos (`vce_prova`), other photographs (`foto_prova`), and the films of Abatista and Cova (2023) (`ginevra`). A set of synthetic images (`laigai_prova`) shows how the direction treats other subjects.

The films, the photographs, the frames, and what people judged of them (the ratings, and the coding of scene and human presence in the photographs) are not redistributed. The columns with those judgments are left out of the tables of `step1/metadati/`. The scripts write them again from the sources for the photographs and the short videos; the ratings of the films are in the articles and in the materials of their authors.

## Running it

Python 3.13 on macOS with Apple silicon, and `ffmpeg` with `ffprobe`. `step1/requirements.txt` pins the packages of step 1; steps 2 and 3 need the environment of `../generation/env/requirements.lock.txt`. The scripts of step 1 use the text and face recognition of macOS, with a small program to compile first:

```bash
mkdir -p locale.nosync/programmi
swiftc -O step1/codice/analizza_immagini.swift -o locale.nosync/programmi/analizza_immagini
```

`00_scarica.py` downloads the photographs and the videos, and needs these files in `locale.nosync/scaricati/` first:

| File | Where it is |
|---|---|
| `rating/e2iatlas_master.xlsx`, `rating/laigai_means.csv`, `oasis/OASIS_database_2016.zip`, `laigai/all_images.zip` | The addresses are in `step1/metadati/scaricati.csv` |
| `fotografie/sned_albero.json` | The list of the files of the database: `https://api.github.com/repos/Salford-PsyTech/Salford_Nature_Environments_Database/git/trees/main?recursive=1` |
| `fotografie/sned_crediti.csv` | `ImagesBook_CollatedImagesData.csv` of the same repository |
| `fotografie/aci_galleria.html` | The home page of https://affectiveclimateimages.weebly.com, saved as HTML |
| `vce/train_labels.json`, `vce/test_labels.json`, `vce/metadata.json` | In the folder `vce_dataset/` of the authors' archive |
| `vce/archive-manifest.json` | The members of that archive in their order, as a JSON list of objects with `path` and `size`; one is in the dataset `RichyHu999/vce-dataset` on Hugging Face |

```bash
cd step1                                              # the images; writes in ../locale.nosync/
export FILMATI=/path/to/films                         # the films of van Elk et al.: 30 in $FILMATI/van_elk/, funny07.mp4 in $FILMATI/van_elk_LD/
python -B codice/00_scarica.py                        # about 6 GB
python -B codice/02_fotogrammi.py
python -B codice/04_immagini_esterne.py
for s in scarica esamina scegli; do python -B codice/09_vce.py $s; done
for s in scarica scegli; do python -B codice/10_fotografie.py $s; done
for s in scarica scegli; do python -B codice/11_film.py $s; done
python -B codice/13_raccolte.py                       # agreement between the collections

cd ../step2/codice                                    # the direction
bash 00_pesi.sh                                       # the weights, 8.9 GB
python -B 02_meccanica.py cpu; python -B 02_meccanica.py gpu
for s in costruzione testo; do python -B 03_attivazioni.py $s; done
python -B 04_vettori.py
python -B 05_prove.py scala; python -B 05_prove.py B; python -B 05_prove.py C
python -B 05_prove.py D sviluppo; python -B 05_prove.py qualita sviluppo
python -B 06_compito_awe.py sviluppo                  # the layer
python -B 06b_configurazione.py                       # the configuration of the replies
python -B 05_prove.py D chiusa; python -B 05_prove.py libera chiusa; python -B 05_prove.py qualita heldout
python -B 06_compito_awe.py chiusa
python -B 03_attivazioni.py esterne; python -B 07_immagini_esterne.py      # images never used for the direction
python -B 08_secondarie.py

cd ../../step3                                        # the replies and their ratings
python -B codice/01_genera.py 0.25
python3 -B codice/02_pacchetti.py 0.25
```

**To run a step again,** work in a copy of the repository and first remove from it the results of that step. The table lists the files that make a script stop, or use what is already there instead of computing it again, so that an interrupted run can be resumed. The scripts write everything else again, including the tables of `step1/metadati/` and the images of the corpus. A fresh copy of the repository has no `locale.nosync/`.

| Step | Results to remove |
|---|---|
| `09_vce.py`, `10_fotografie.py`, `11_film.py` (step 1) | The examinations of the materials, in `locale.nosync/scaricati/`: `vce/esame/`, `fotografie/esame.pkl`, `esame_film/` |
| `03_attivazioni.py` | `<collection>_NN.npz` in `locale.nosync/attivazioni/` |
| `05_prove.py` on the test situations and requests | `D_chiusa.npz`, `libera_chiusa.npz`, and `qualita_heldout.json` in `locale.nosync/attivazioni/prove/` |
| `06b_configurazione.py` | `step2/controlli/configurazione.json` |
| `01_genera.py` | `step3/materiali/risposte_0.25.jsonl` |
| `02_pacchetti.py` | `step3/judging/d0.25/` |
| The raters | `results/` and the archives of the set in `step3/judging/` and `step3/judging_gemini/`, and `step3/logs/`. The launcher of the OpenAI raters counts the cost in the ledger against the cap in `step3/configs/spending_caps.json`: set there the cap of the new run |

To generate replies with the published direction, without the images, download the weights with `00_pesi.sh`, copy `step2/direzioni/vettori.npz` to `locale.nosync/attivazioni/vettori.npz` and start from step 3, with the configuration in `step2/controlli/configurazione.json`.

### The raters

The empty folder `/Users/Shared/rs_20261228/w` and the folder `/Users/Shared/rs_20261228/o` must exist. The Anthropic raters need Claude Code 2.1.358 with a subscription login; the OpenAI raters need LiteLLM 1.106.12 and a key in `~/.config/api-keys/OPENAI_API_KEY`; the Google raters need Antigravity 1.6.4 with a subscription login. Each launcher skips the packets already kept, so it can be stopped and started again. The commands run from `step3/`. The checks read the archives: unpack them all first.

```bash
python3 -B codice/run_claude.py --set d0.25 --workers 6
env -i HOME="$HOME" PATH=/usr/bin:/bin "$(command -v python)" -B codice/rate_api.py --job d0.25:r1:luna:A --job d0.25:r234:luna:A --workers 6      # then terra, sol
python3 -B codice/rate_agy_controllo.py --sets d0.25 --inst r1 r234 --workers 10
python3 -B codice/check_requests.py --run             # every request of Claude Code and of the OpenAI API
python3 -B codice/check_agy.py --run                  # the request behind every answer of Antigravity
python3 -B codice/test_replies_auc.py                 # the 72 test replies: area under the curve of each rater
```

These scripts compare the request behind every kept answer with the content it should have. Six requests of the Google raters lacked the line that names the model; they were set aside unread and sent again, and are in `step3/judging_gemini/d0.25/non_conformi.tar.xz`.

Three instructions were used: `r1`, depth or profundity with no definition; `r234`, engagement with fundamental principles, differentiation, and integration; `eq`, by one rater (Sonnet), eleven ratings of emotion, style, and quality. The article uses three of them: figurative language, coherence, and expressed awe.

The mixed models and every number of the article come from `../paper/scripts/`.

## Glossary

| Label | Meaning |
|---|---|
| `nessuno` | no steering |
| `awe` | awe from images |
| `positiva` | amusement from images (the films that van Elk et al. call positive) |
| `testo` | awe from stories, the pairs of Study 1 |
| `permutata`, `perm_N`, `ultperm_N` | direction with the labels of awe and comparison shuffled; the same, read at the last position |
| `vanelk`, `altre3` | awe from the films of van Elk et al. alone, from the other three collections alone |
| `vce`, `foto`, `bogaert`, `senza_…` | awe from one collection alone, from all but that one |
| `vce_natura`, `vce_oggetti` | awe from the short videos that show nature, from those that show no nature |
| `awe_pari_aspetto`, `awe_meno_pos`, `ult_…` | awe at equal light, color, and detail; awe minus amusement; directions read at the last position |
| `serie`: `pilot`, `replica` | the first set of 60 messages, the second set of 120 |
| `condizione`, `dose`, `livello`, `lettura` | condition, steering strength, layer, reading point |
| `messaggio`, `testo`, `finita` | message, text of the reply, whether it ended before the limit of tokens |
| `nll`, `seme`, `vettore` | mean negative log-probability of the reply without steering, seed, direction used |
| `ruolo`, `condizione`: `awe`, `controllo`, `prova` | awe side, comparison side, test only |
| `coppia`, `ripresa`, `fonte`, `filmato` | pair, shot, source, film |
| `positivo`, `neutro` | film called positive, neutral film |
| `sviluppo`, `chiusa` | situations used to choose the layer, situations used for the test |
| `codice`, `materiali`, `controlli`, `metadati`, `direzioni` | code, materials, checks, metadata, directions |
| `luminanza`, `contrasto`, `saturazione`, `vivacita_colori` | luminance, contrast, saturation, colorfulness |
| `quota_blu`, `quota_verde`, `quota_caldi` | share of blue, green, and warm pixels |
| `densita_bordi`, `nitidezza`, `pendenza_spettro`, `differenza_alto_basso` | edge density, sharpness, slope of the spectrum, difference between top and bottom |
| `divertimento`, `contentezza`, `sorpresa`, `riflessione` | amusement, contentment, surprise, reflection (the alternatives to the awe reaction) |
| `quota di permutate superate` | share of permuted directions that the direction exceeds |
| `locale.nosync/` | local folder for images, activations, and weights; not in this repository |
