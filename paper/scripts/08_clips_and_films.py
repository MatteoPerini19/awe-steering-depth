"""Studies 2 and 3: what people had said of the films and of the clips of music, in summary.
Reads the ratings of the clips (Cowen et al., 2020) and of the films (van Elk et al., 2019), which belong to their authors and are not
shared, and writes analysis/clips_and_films.csv, read by 03_numbers.py.
Usage, from the paper's folder:  python3 -B scripts/08_clips_and_films.py
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
CLIPS, FILMS = HERE.parent / "study3_music/locale.nosync/brani.csv", HERE.parent / "study2_images/step1/metadati/filmati.csv"
SETS = {"awe": "awe", "joy": "gioia", "calm": "calma", "fear": "paura"}
OWN = {"awe": "Awe-inspiring, amazing", "joy": "Joyful, cheerful", "calm": "Calm, relaxing, serene", "fear": "Scary, fearful"}
AWE, TRIUMPH = OWN["awe"], "Triumphant, heroic"
rows = []


def add(statistic, estimate, what):
    rows.append(dict(statistic=statistic, estimate=estimate, what=what))


B = pd.read_csv(CLIPS)
feelings = list(B.columns[B.columns.get_loc("Amusing"):B.columns.get_loc(TRIUMPH) + 1])
assert len(B) == 1841 and len(feelings) == 28 and B[feelings].max().max() <= 1
G = {k: B[B.gruppo == v] for k, v in SETS.items()}
assert all(len(x) == 100 for x in G.values()), {k: len(x) for k, x in G.items()}
share = "% of listeners who marked "
add("clips.awe.own", 100 * G["awe"][AWE].mean(), share + "an awe clip as awe-inspiring, mean")
add("clips.awe.own.min", 100 * G["awe"][AWE].min(), share + "an awe clip as awe-inspiring, lowest")
add("clips.awe.own.max", 100 * G["awe"][AWE].max(), share + "an awe clip as awe-inspiring, highest")
add("clips.rest.awe", 100 * B[~B.index.isin(G["awe"].index)][AWE].mean(), share + "one of the other clips as awe-inspiring, mean")
add("clips.awe.triumph", 100 * G["awe"][TRIUMPH].mean(), share + "an awe clip as triumphant or heroic, mean")
for k in ("joy", "calm", "fear"):
    add(f"clips.{k}.own", 100 * G[k][OWN[k]].mean(), share + f"a {k} clip with its own category, mean")
add("clips.r.awe-joy", B[AWE].corr(B[OWN["joy"]]), "Pearson correlation over the 1,841 clips, share marking awe-inspiring and share marking joyful")
top = G["awe"][feelings].max(axis=1)
alone = G["awe"][feelings].eq(top, axis=0).sum(axis=1) == 1
for k, c in (("triumph", TRIUMPH), ("awe", AWE)):
    add(f"clips.awe.top.{k}", int(((G["awe"][c] == top) & alone).sum()), "awe clips, of 100, for which this was the most frequent mark: " + c)
for k, x in G.items():
    add(f"clips.{k}.arousal", x["Arousal"].mean(), "mean arousal of the clips, 1 to 9")

F = pd.read_csv(FILMS).groupby(["condizione", "fonte"])[["arousal", "valenza"]].mean().groupby("condizione").mean()
for k in F.index:
    for c, en in (("arousal", "arousal"), ("valenza", "valence")):
        add(f"films.{k}.{en}", F.loc[k, c], f"mean {en} of the films ({ {'awe': 'awe', 'neutro': 'neutral', 'positivo': 'positive'}[k]}), mean over their sources, 1 to 100")
pd.DataFrame(rows).to_csv(HERE / "analysis/clips_and_films.csv", index=False)
print(pd.DataFrame(rows).round(3).to_string(index=False))
