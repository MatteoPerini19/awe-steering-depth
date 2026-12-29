# Awe Deepens What Language Models Write: Evidence From Stories, Images, and Music

Data, code, and materials of the article of this title by Matteo Perini (Behavioural Science Institute, Radboud University). The article, with its Supplementary Materials, is [`paper/awe_depth.pdf`](paper/awe_depth.pdf).

A direction computed from materials that elicit awe was added to the activations of a language model while it replied to personal messages, and other language models rated how deep the replies are, without being told the conditions. In Study 1 the direction came from stories (Qwen3-4B and SmolLM3-3B), in Study 2 from images (Qwen3-VL-4B-Instruct), and in Study 3 from music (Qwen2.5-Omni-3B). Awe was compared with no steering, with other emotions, and with control directions. A supplementary study asks which words the directions make more probable. All ratings are automated evaluations by language models; no human rated any reply.

## What is here

| Folder | Content |
|---|---|
| `paper/` | The article and the Supplementary Materials (PDF and LaTeX), the tables of ratings and replies of the three studies, the mixed models, and the scripts that write every number, table, and figure. |
| **Study 1** | |
| `materials/awe_bank/` | The bank of matched awe and ordinary stories, with its theme quotas and authoring brief. |
| `generation/` | The joy, curiosity, and amusement banks (`materials/`); the messages (`instruments/`); the code that computes the directions, steers the models, and generates the replies (`code/`); the settings (`configs/`); the directions (`models/<model>/vectors/`); and the 1,680 replies (`models/<model>/generations/`). |
| `packets/` | The packets in which the replies and the test replies were given to the raters, and the keys that link codes to conditions. |
| `ratings/` | The plan of the ratings, the rating instructions, the code that calls the raters and checks their answers, the kept answers with every archived request and response, and the analysis. |
| `local_rater/` | The same for a local rater, which did not reach the required coverage and is not among the nine. |
| `poetic_language/` | Ratings of how poetic the replies, the stories, and the test replies are, and their analysis. |
| `abstraction/`, `abstraction_depth/` | Ratings of how abstract the replies are, the concreteness and specificity of their words, and the ratings of depth at equal abstraction. |
| `study1_numbers/` | The register of the numbers of Study 1 that the article takes from the folders above. |
| **Study 2** | |
| `study2_images/` | The collections of images (sources, rules, and list of the images used), the direction and its checks, the 1,020 replies, and their ratings with every archived request and response. |
| **Study 3** | |
| `study3_music/` | The sets of clips (by number), the directions and their checks, the choice of layer and reading point, the replies at two strengths (1,260 each), and their ratings with every archived request and response. |
| **Across the studies** | |
| `vocabulary/` | The supplementary study on the words that the directions favor. |
| `geometry/` | The cosines between the directions of Studies 1 and 3, and the scripts that draw them. |

The folders have a README, except `generation/`, `packets/`, and `materials/`, which are described here and in `ratings/README.md`. Studies 2 and 3 were run with scripts whose names, messages, and condition labels are in Italian; their READMEs give the English of the main labels.

## Reproducing the numbers, tables, and figures of the article

From `paper/`, with Python (numpy, pandas, scipy, matplotlib) and R 4.5.2 (lme4, lmerTest, afex, emmeans):

```bash
python3 -B scripts/01_build_data.py                                                   # one table of ratings and one of replies
for w in main nll words style; do Rscript scripts/02_mixed_models.R $w 4; done        # the mixed models
python3 -B scripts/03_numbers.py                                                      # the numbers and tables of the three studies
python3 -B scripts/04_figures.py                                                      # Figures 2 to 5 and S1
python3 -B scripts/05_geometry.py                                                     # Figure S2
python3 -B scripts/06_vocabulary.py                                                   # the supplementary study
bash scripts/build.sh                                                                 # the PDFs, with TeX Live
```

Every input of these commands is in this repository. [`paper/README.md`](paper/README.md) describes each step.

## Running the raters or the generation

- **Raters.** Three models of each of three providers: Anthropic models through Claude Code, OpenAI models through the API, and Google models through the API (Study 1) or through Antigravity (Studies 2 and 3). The READMEs of `ratings/`, `study2_images/`, and `study3_music/` give the commands. The raters are not deterministic, and each route needs its own account or key.
- **Generation.** The model weights are not included. `generation/models/<model>/model_manifest.json`, `study2_images/step2/codice/00_pesi.sh`, and `study3_music/codice/00_scarica.sh` give the repository and the revision of each model. The code of Study 1 looks for the weights in the folder named by the environment variable `AWE_MODELS`, under `<organization>--<model>/<revision>/`. The activations of single stories, images, and clips are not included either; the scripts compute them again.

## What is not redistributed

- **Films, photographs, and music** belong to their owners. For Study 2 the code downloads the open collections from their sources; the films of van Elk et al. (2019) have to be obtained from their authors. For Study 3 the clips are those that Cowen et al. (2020) provide on request, for non-commercial use, through [their form](https://goo.gl/forms/SvcNjZdkmwoojhI82).
- **The ratings that people gave to these materials**, collected by the authors of each collection. The READMEs of the two studies say where they are.
- **Word norms** (Brysbaert et al., 2014, and the others named in `abstraction/README.md` and `vocabulary/README.md`) and WordNet.
- **Model weights.** Qwen2.5-Omni-3B has a license for research use only.
- **One further rating.** One rater (Opus) also scored the 60 messages of the first set of Studies 2 and 3 on two scales of an unpublished instrument. The article does not use these scores, and neither they nor the instrument are included.

## Privacy

In the archived requests and responses, the account's e-mail address, account and device identifiers, the home folder's path, and the addresses of login pages are replaced by placeholders. In `generation/models/<model>/model_manifest.json`, the local path of the model weights is replaced by `<LOCAL_MODEL_DIR>`.

## License and citation

Code: MIT License (`LICENSE`). Data, materials, and text: Creative Commons Attribution 4.0 International, with a limit for the replies and the directions of Study 3 (`LICENSE-DATA.md`). The steered models and the rater models are the property of their developers. To cite this repository, see `CITATION.cff`.
