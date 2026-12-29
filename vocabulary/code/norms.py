"""Human norms and word covariates shared by 02_lens.py, 03_lens_images.py and 07_in_context_analysis.py."""
import csv
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]; NAMES = ("size", "valence", "arousal", "visual", "interoceptive", "concreteness")

def table(rows):
    """rows of data/words.csv -> {norm: (indices of the words that have it, values)}; Glasgow (Scott et al., 2019), Lancaster (Lynott et al., 2020), Brysbaert et al. (2014)."""
    at = {r["word"]: i for i, r in enumerate(rows)}; T = {n: {} for n in NAMES}
    g = list(csv.reader(open(H / "data/norms/Glasgow_norms_Scott_et_al_2019.csv", encoding="utf-8"))); h = g[0]; col = {"size": h.index("SIZE"), "valence": h.index("VAL"), "arousal": h.index("AROU")}
    for r in g[2:]:
        if r[0] in at:                                                        # the entries with a disambiguating word in parentheses are left out
            for n, c in col.items(): T[n][at[r[0]]] = float(r[c])
    for r in csv.DictReader(open(H / "data/norms/Lancaster_sensorimotor_norms_for_39707_words.csv", encoding="utf-8")):
        w = r["Word"].lower()
        if w in at: T["visual"][at[w]] = float(r["Visual.mean"]); T["interoceptive"][at[w]] = float(r["Interoceptive.mean"])
    for i, r in enumerate(rows): T["concreteness"][i] = float(r["concreteness"])
    return {n: (np.array(sorted(t)), np.array([t[i] for i in sorted(t)])) for n, t in T.items()}

def correlations(S, T):
    """S: draws x words -> {norm: r of each draw with the norm, over the words that have it}."""
    out = {}
    for n, (i, y) in T.items():
        x = S[:, i]; x = x - x.mean(1, keepdims=True); y0 = y - y.mean(); out[n] = (x @ y0) / np.sqrt((x ** 2).sum(1) * (y0 ** 2).sum())
    return out

def basis(rows, out_norm):
    """Orthonormal basis of the word covariates: log frequency (SUBTLEX), concreteness, norm of the output vector, each linear and squared."""
    s = lambda x: (x - x.mean()) / x.std(); f, c, n = s(np.log10(1 + np.array([float(r["subtlex"]) for r in rows]))), s(np.array([float(r["concreteness"]) for r in rows])), s(np.log(out_norm))
    return np.linalg.qr(np.stack([np.ones(len(rows)), f, f ** 2, c, c ** 2, n, n ** 2], 1))[0].astype(np.float32)

def adjusted(S, Q):
    """Scores with the covariates taken out, standardized again."""
    R = S - (S @ Q) @ Q.T; return R / R.std(1, keepdims=True)
