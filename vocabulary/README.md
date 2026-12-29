# The vocabulary of the directions

Which words do the directions make more probable? The analysis covers the four steered models of the article and asks above all about the words of depth: those by which the rating instruction names it and their derivatives (*deep, deeply, depth, profound, profoundly*), with their opposites (*shallow, superficial*). The method and the results are in the Supplementary Materials ([`../paper/awe_depth.pdf`](../paper/awe_depth.pdf), *Supplementary Study: The Vocabulary of the Directions*). No text was rated for it.

| Path | Content |
|---|---|
| `data/words.csv` | The words, with their token in the two tokenizers and the sets to which they belong |
| `data/word_sets.json` | The sets of words and the rules that define them |
| `results/lens_<model>.json`, `.npz` | The directions read through the output matrix of the model: summary, and score of every word |
| `results/in_context_<model>.json`, `.npz` | The change in the probability of every word while the model replies |
| `results/words_in_narratives.json` | The same words in the stories of Study 1 |
| `code/` | The scripts |

`<model>` is `qwen3_4b` or `smollm3_3b` (Study 1, stories), `images` (Study 2), or `music` (Study 3). The change in probability is given at strength 0.25 for images and music, and also at 0.125 for images (`images_0.125`) and at 0.375 for music (`music_0.375`).

## Running it

The use of each script is in its first lines. The weights of Qwen3-VL-4B and Qwen2.5-Omni-3B are where the scripts of Studies 2 and 3 download them. The scripts look for those of Qwen3-4B and SmolLM3-3B in two ways, and both must lead to the folder `<organization>--<model>/<revision>/` on your computer:

- `01_words.py` and `02_lens.py` read `local_path` in `../generation/models/<model>/model_manifest.json`: write there the path of `<organization>--<model>/` in the place of `<LOCAL_MODEL_DIR>`; the revision is already written after it.
- `04_in_context.py` and `04b_in_context_resampling.py` load the models with the code of Study 1: set the environment variable `AWE_MODELS` to the folder that holds the two `<organization>--<model>` folders (without it, `../generation/weights/`).

With the environment of `../generation/env/requirements.lock.txt`:

| Script | What it does | What it needs |
|---|---|---|
| `01_words.py` | The words and the sets | The norms below, WordNet 3.0, and the two tokenizers |
| `02_lens.py`, `03_lens_images.py`, `03b_lens_music.py` | The reading through the output matrix, with chance and intervals | The activations of single stories, images, and clips, which the scripts of the three studies compute |
| `04_in_context.py`, `04b_in_context_resampling.py` | The change in probability while the model replies, and its dependence on the materials behind each direction | The models, the activations, and a GPU (3 to 8 minutes per model and strength) |
| `05c_words_in_narratives.py` | The words in the stories | Nothing else |
| `07_in_context_analysis.py` | The analysis of `04` and `04b` | Their outputs |

The numbers, the tables, and the figures of the Supplementary Materials are written from `results/` by `../paper/scripts/06_vocabulary.py`.

## The norms of the words

They are not redistributed, and `data/words.csv` leaves out their columns; `01_words.py` writes them again. The scripts look for them here:

- `data/norms/Concreteness_ratings_Brysbaert_et_al_BRM.txt`: Brysbaert, Warriner, and Kuperman (2014), *Behavior Research Methods*;
- `data/norms/Glasgow_norms_Scott_et_al_2019.csv`: Scott et al. (2019), *Behavior Research Methods*;
- `data/norms/Lancaster_sensorimotor_norms_for_39707_words.csv`: Lynott et al. (2020), *Behavior Research Methods*;
- `data/wordnet_3.0/`: the `dict` files of WordNet 3.0 (Princeton University, https://wordnet.princeton.edu/).
