"""Check the descriptive ordering in Figure S2 and stage the three vector panels.
Run after preparing the two sets of maps and analysis/mixed_main.csv.
"""
import csv
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Polygon

from figure_colors import AWE, AWE_TEXT, FACETS

HERE = Path(__file__).resolve().parents[1]
MAPS = HERE.parent / 'geometry'
TEXT = MAPS / 'text_figure'
MUSIC = MAPS / 'music_figure'

def rows(path):
    with path.open(newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def check():
    stories = rows(TEXT / 'text_cosines.csv')
    music = rows(MUSIC / 'music_cosines_L24.csv')
    fits = rows(HERE / 'analysis/mixed_main.csv')
    # Both SmolLM3 layers entered one intervention. The two music doses
    # used the same vectors. Neither contributes a new independent model.
    for model, label, layers, doses, order in [
        ('qwen3_4b', 'Qwen3-4B', [24], [.375], ['joy','amusement','curiosity']),
        ('smollm3_3b', 'SmolLM3-3B', [16,17], [.20], ['joy','amusement','curiosity']),
        ('qwen25omni_3b', 'Qwen2.5-Omni-3B', [24], [.25,.375], ['fear','joy','calm'])
    ]:
        for layer in layers:
            pairs = music if model == 'qwen25omni_3b' else [
                r for r in stories if r['model']==label and int(r['layer'])==layer]
            assert len(pairs)==6
            cosine = {r['emotion_2'].lower():float(r['cosine_similarity'])
                      for r in pairs if r['emotion_1']=='Awe'}
            assert set(cosine)==set(order)
            assert cosine[order[0]] > cosine[order[1]] > cosine[order[2]]
            print(label, layer, 'cosines', [(k,cosine[k]) for k in order])
        for dose in doses:
            selected = [r for r in fits if r['model']==model and float(r['dose'])==dose
                        and r['rating']=='depth' and r['b']=='none' and r['a'] in order]
            assert len(selected)==3
            for field in ('mean_a','estimate'):
                values = {r['a']:float(r[field]) for r in selected}
                assert values[order[0]] > values[order[1]] > values[order[2]]
                print(label,dose,field,[(k,values[k]) for k in order])

def music_panel(draw_music):
    """Draw panel C from the six saved cosines, without loading model activations."""
    names = draw_music.EMOTIONS
    gram = np.eye(len(names))
    for row in rows(MUSIC / 'music_cosines_L24.csv'):
        i, j = (names.index(row[key]) for key in ('emotion_1', 'emotion_2'))
        gram[i, j] = gram[j, i] = float(row['cosine_similarity'])
    # The rows of L have the same dot products as the original unit vectors.
    # The map's own basis and projection preserve the original orientation.
    tips = draw_music.coords(np.linalg.cholesky(gram), gram)
    return draw_music.design(tips, gram)


def save_panel(panel, letter):
    for label in panel.axes[0].texts:
        if label.get_color() == AWE:
            label.set_color(AWE_TEXT)
    # Only the two translucent faces are tinted. The floor stays neutral.
    faces = [p for p in panel.axes[0].patches
             if isinstance(p, Polygon) and 0 < p.get_alpha() < 1]
    for face, color in zip(faces, FACETS, strict=True):
        face.set_facecolor(color)
    panel.savefig(HERE / 'figures' / f'fig_geometry_{letter}.pdf')
    plt.close(panel)


if __name__ == '__main__':
    check()
    sys.path[:0] = [str(TEXT), str(MUSIC)]
    import draw_music
    import draw_text
    from matplotlib import pyplot as plt

    # Override the map modules' accent only in this paper build.
    draw_text.PURPLE = draw_music.PURPLE = AWE
    entries = {item['site']: item for item in draw_text.design()}
    for letter, site in [('a', ('qwen3_4b', 24)), ('b', ('smollm3_3b', 16))]:
        save_panel(draw_text.figure([entries[site]], head=False), letter)
    save_panel(music_panel(draw_music), 'c')
