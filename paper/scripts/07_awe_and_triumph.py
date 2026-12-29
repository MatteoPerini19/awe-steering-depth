"""Study 3: does the awe direction from music recognize awe, or only triumph?
Listeners marked the awe clips as triumphant about as often as awe-inspiring. The test repeats the recognition test of
study3_music/codice/04_vettori.py (same five parts of the recordings, same seed, layer 24, last position of
the prompt) and relates the held-out projections to the share of listeners who marked awe, at an equal share for triumph.
It also asks whether the results hold for the listeners of each country, with the ratings by country that the authors provide.
Reads the saved activations of the clips and the authors' ratings (local, not shared) and writes analysis/awe_and_triumph.csv and
analysis/awe_by_country.csv, read by 03_numbers.py.
Usage, from the paper's folder:  python -B scripts/07_awe_and_triumph.py
"""
import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

HERE = Path(__file__).resolve().parents[1]
S3 = HERE.parent / "study3_music"
LAYER, SEED, B = 24, 20261228, 1000

z = [np.load(f) for f in sorted(glob.glob(str(S3 / "locale.nosync/attivazioni/brani_[0-9][0-9].npz")))]
ids = np.concatenate([q["brano"] for q in z])
A = np.concatenate([q["U"][:, LAYER - 1] for q in z]).astype(np.float64)
t = pd.read_csv(S3 / "locale.nosync/brani.csv", index_col=0, keep_default_na=False).loc[ids]
n = len(t)
assert n == 1841 and t.index.is_unique
source = t.fonte.to_numpy()
awe_set = (t.gruppo == "awe").to_numpy()
awe, triumph = (t[c].astype(float).to_numpy() for c in ("Awe-inspiring, amazing", "Triumphant, heroic"))

# the five parts of the original test
rng = np.random.default_rng(SEED)
u = np.unique(source)
part = dict(zip(u, rng.permutation(len(u)) % 5))
part = np.array([part[s] for s in source])

proj = np.zeros(n)
for k in range(5):
    s = part != k
    d = A[s & awe_set].mean(0) - A[s & ~awe_set].mean(0)
    q = A @ (d / np.linalg.norm(d))
    proj[~s] = (q[~s] - q[s].mean()) / q[s].std()


def auc(a, b):
    r = rankdata(np.concatenate([a, b]))
    return (r[: len(a)].sum() - len(a) * (len(a) + 1) / 2) / len(a) / len(b)


def partial(i, y, given=None):
    """Spearman correlation of the projection with y over the clips i, at equal `given`."""
    Z = np.ones((len(i), 1)) if given is None else np.column_stack([np.ones(len(i)), rankdata(given[i])])
    res = lambda v: v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
    return np.corrcoef(res(rankdata(proj[i])), res(rankdata(y[i])))[0, 1]


less = awe_set & (triumph < awe)
more = awe_set & ~less
stat = {
    "rho_awe": lambda i: partial(i, awe),
    "rho_awe_given_triumph": lambda i: partial(i, awe, triumph),
    "rho_triumph_given_awe": lambda i: partial(i, triumph, awe),
    "auc_awe": lambda i: auc(proj[i][awe_set[i]], proj[i][~awe_set[i]]),
    "auc_awe_less_triumph": lambda i: auc(proj[i][less[i]], proj[i][~awe_set[i]]),
    "auc_awe_more_triumph": lambda i: auc(proj[i][more[i]], proj[i][~awe_set[i]]),
}
published = json.load(open(S3 / "controlli/riconoscimento.json"))["U, livello 24"]["awe"]["AUC contro il resto"]
everything = np.arange(n)
assert abs(stat["auc_awe"](everything) - published) < .001, (stat["auc_awe"](everything), published)

# 95% intervals from resampling recordings
clips = [np.flatnonzero(source == s) for s in u]
r = np.random.default_rng(1)
boot = {k: [] for k in stat}
for _ in range(B):
    i = np.concatenate([clips[j] for j in r.integers(0, len(u), len(u))])
    for k, fun in stat.items():
        boot[k].append(fun(i))
out = pd.DataFrame([dict(statistic=k, estimate=fun(everything), ci_low=np.quantile(boot[k], .025), ci_high=np.quantile(boot[k], .975)) for k, fun in stat.items()])
out["n_clips"] = [n, n, n, n, int(less.sum()), int(more.sum())]
out.to_csv(HERE / "analysis/awe_and_triumph.csv", index=False)
print(out.round(3).to_string(index=False))

# the listeners of each country, from the ratings by country that the authors provide
ORDER = list(t.columns[t.columns.get_loc("Amusing"):t.columns.get_loc("Triumphant, heroic") + 1])
assert len(ORDER) == 28
AWE, JOY, FEAR = (ORDER.index(c) for c in ("Awe-inspiring, amazing", "Joyful, cheerful", "Scary, fearful"))
rows = []
for country, code in (("us", "USA"), ("china", "CHN")):
    text = (S3 / f"locale.nosync/ufficiali_autori/giudizi/MeanCategoryRatings{code}.csv").read_text(encoding="utf-8").splitlines()
    head = text[0].split(",")[1:]
    assert [h.split("/")[0] for h in head] == [c.split(",")[0].lower() for c in ORDER], head
    x = {f[0].strip('"'): [float(v) for v in f[1:]] for f in (line.rsplit(",", 28) for line in text[1:] if line)}
    x = np.array([x[f] for f in t.file])
    assert x.shape == (n, 28)
    stat = {
        "share_awe_clips": lambda i: 100 * x[i][awe_set[i], AWE].mean(),
        "share_other_clips": lambda i: 100 * x[i][~awe_set[i], AWE].mean(),
        "r_awe_joy": lambda i: np.corrcoef(x[i, AWE], x[i, JOY])[0, 1],
        "r_awe_fear": lambda i: np.corrcoef(x[i, AWE], x[i, FEAR])[0, 1],
        "rho_direction_awe": lambda i: partial(i, x[:, AWE]),
    }
    r = np.random.default_rng(2)
    draws = [np.concatenate([clips[j] for j in r.integers(0, len(u), len(u))]) for _ in range(B)]
    for k, fun in stat.items():
        b = [fun(i) for i in draws]
        rows.append(dict(country=country, statistic=k, estimate=fun(everything), ci_low=np.quantile(b, .025), ci_high=np.quantile(b, .975)))
out = pd.DataFrame(rows)
out.to_csv(HERE / "analysis/awe_by_country.csv", index=False)
print(out.round(3).to_string(index=False))
