# The geometry of the emotion directions

The cosines between the directions of the four emotions of Study 1 (stories; Qwen3-4B, and SmolLM3-3B at both steered layers) and of Study 3 (music; Qwen2.5-Omni-3B), and the scripts that draw each set of four directions as a tetrahedron with its exact distances. They are the source of Figure S2 of the article.

| Path | Content |
|---|---|
| `text_figure/text_cosines.csv` | Study 1: model, layer, pair of emotions, cosine |
| `text_figure/draw_text.py` | Computes them from `../generation/models/<model>/vectors/` |
| `music_figure/music_cosines_L24.csv` | Study 3: pair of emotions, cosine at layer 24 |
| `music_figure/draw_music.py` | Computes them from the directions of `../study3_music/` |

`../paper/scripts/05_geometry.py` reads the two tables and draws the panels of the figure.
