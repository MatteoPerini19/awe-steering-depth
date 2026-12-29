"""7. Check E: does the projection of images never used for the direction predict the awe reported by people, beyond valence, arousal, light, and color? At the chosen level; the other levels are descriptive.
Usage (after 03_attivazioni.py esterne): python -B 07_immagini_esterne.py"""
import glob, json, os
from pathlib import Path
import numpy as np, pandas as pd
P2 = Path(__file__).resolve().parents[1]; P = P2.parent; ATT = Path(os.environ.get("ATT_PROVA", P / "locale.nosync/attivazioni")); FUORI = ATT if "ATT_PROVA" in os.environ else P2 / "controlli"; MET = P / "step1/metadati"
DESC = ["luminanza", "contrasto", "saturazione", "vivacita_colori", "quota_blu", "quota_verde", "quota_caldi", "densita_bordi", "nitidezza", "pendenza_spettro", "differenza_alto_basso"]
cf = P2 / "controlli/configurazione.json"; L = json.load(open(cf))["livello"] if cf.exists() else 18
V = dict(np.load(ATT / "vettori.npz")); rng = np.random.default_rng(20261228); PERM = [k for k in V if k.startswith("perm_")]
DIR = ["awe", "positiva", "testo", "vanelk", "altre3", "awe_pari_aspetto", "vce", "foto", "bogaert", "vce_oggetti", "awe_meno_pos"]
def att(c, k="V"):
    z = [np.load(f) for f in sorted(glob.glob(str(ATT / f"{c}_[0-9][0-9].npz")))]; return dict(zip(np.concatenate([q["nome"] for q in z]), np.concatenate([q[k] for q in z])))
res = lambda y, C: y - (X := np.column_stack([np.ones(len(y)), C])) @ np.linalg.lstsq(X, y, rcond=None)[0]
r_ = lambda a, b: float(np.corrcoef(a, b)[0, 1])
def prova(d, X, cov, y="awe", giri=2000):
    """Simple and partial correlations of each direction with y; bootstrap confidence interval by image; difference between awe from images and the other directions."""
    cov = [c for c in cov if d[c].std() > 0]; Y, C = d[y].to_numpy(float), d[cov].to_numpy(float); C = (C - C.mean(0)) / C.std(0); out = {}
    Q = {n: X[:, L - 1] @ V[n][L - 1] for n in DIR + PERM}; par = {n: r_(res(q, C), res(Y, C)) for n, q in Q.items()}
    B = {n: [] for n in DIR}; idx = [rng.integers(0, len(d), len(d)) for _ in range(giri)]
    for i in idx:
        H = np.column_stack([np.ones(len(i)), C[i]]); M = np.column_stack([Y[i]] + [Q[n][i] for n in DIR]); E = M - H @ np.linalg.lstsq(H, M, rcond=None)[0]; c = np.corrcoef(E.T)[0, 1:]
        for n, v in zip(DIR, c): B[n].append(v)
    iv = lambda v: [round(float(x), 3) for x in np.quantile(v, [.025, .975])]
    for n in DIR: out[n] = {"r": round(r_(Q[n], Y), 3), "r parziale": round(par[n], 3), "IC": iv(B[n]), "quota di permutate superate": round(float(np.mean([par[n] > par[p] for p in PERM])), 3)}
    for n in ("positiva", "testo"): out[f"awe visiva - {n}"] = [round(par["awe"] - par[n], 3), *iv(np.subtract(B["awe"], B[n]))]
    out["awe visiva, parziale per livello"] = {l: round(r_(res(X[:, l - 1] @ V["awe"][l - 1], C), res(Y, C)), 3) for l in range(6, 37, 3)}
    out["testo, parziale per livello"] = {l: round(r_(res(X[:, l - 1] @ V["testo"][l - 1], C), res(Y, C)), 3) for l in range(6, 37, 3)}
    out["n"] = len(d); out["controlli"] = cov; return out
def carica(t, c): a = att(c); t = t[t.immagine.isin(a)].reset_index(drop=True); return t, np.stack([a[i] for i in t.immagine])
e = pd.read_csv(MET / "immagini_esterne.csv"); f = pd.read_csv(MET / "fotografie.csv"); out = {"livello": L}
o, Xo = carica(e[e.insieme == "oasis_prova"], "oasis_prova"); k, Xk = carica(f[f.insieme == "foto_prova"], "foto_prova"); g, Xg = carica(e[e.insieme == "laigai_prova"], "laigai_prova")
VA = ["valenza", "arousal"]
out["OASIS"] = prova(o, Xo, VA + DESC); out["Meidenbauer"] = prova(k, Xk, VA + DESC)
out["OASIS, senza luce e colore fra i controlli"] = prova(o, Xo, VA); out["Meidenbauer, senza luce e colore fra i controlli"] = prova(k, Xk, VA)
for c in ("Scene", "Animal", "Object"):
    s = (o.categoria == c).to_numpy()
    if s.sum() > 30: out[f"OASIS, solo {c}"] = prova(o[s].reset_index(drop=True), Xo[s], VA)
out["LAI-GAI"] = prova(g, Xg, ["gioia", "divertimento", "valenza", "arousal"] + DESC)
w = pd.read_csv(MET / "fotogrammi_vce.csv", dtype={"video": str}); w = w[w.insieme == "vce_prova"]; w, Xw = carica(w, "vce_prova"); v = pd.read_csv(MET / "vce.csv", dtype={"id": str}); v = v[v.serie == "vce_prova"].rename(columns={"Awe (or Wonder)": "awe", "Admiration": "ammirazione", "Surprise": "sorpresa", "Interest": "interesse"})
q = w.groupby("video")[DESC].mean().reset_index().merge(v[["id", "awe", "ammirazione", "sorpresa", "interesse", "contenuto"]], left_on="video", right_on="id"); Xq = np.stack([Xw[(w.video == i).to_numpy()].mean(0) for i in q.video])
out["VCE a caso, a parità di sorpresa e ammirazione"] = prova(q, Xq, ["sorpresa", "ammirazione"]); out["VCE a caso, anche luce e colore"] = prova(q, Xq, ["sorpresa", "ammirazione"] + DESC)
for c, tab in (("ginevra", MET / "fotogrammi_film.csv"),):
    t = pd.read_csv(tab); t, X = carica(t[t.immagine.notna()], c); kk = "film"
    sd = np.std(Xo[:, L - 1] @ V["awe"][L - 1]); mu = np.mean(Xo[:, L - 1] @ V["awe"][L - 1])
    out[f"{c}: proiezione media, in ds delle fotografie OASIS"] = {f"{a} ({b})": round(float(((X[(t[kk] == a).to_numpy(), L - 1] @ V["awe"][L - 1]).mean() - mu) / sd), 2) for a, b in t[[kk, "condizione"]].drop_duplicates().to_numpy()}
out["criteri"] = {s: {"parziale sopra zero": out[s]["awe"]["IC"][0] > 0} for s in ("OASIS", "Meidenbauer")}
json.dump(out, open(FUORI / "E_immagini_esterne.json", "w"), indent=1, ensure_ascii=False)
for s, x in out.items():
    if isinstance(x, dict) and "awe" in x and "n" in x: print(s, x["n"], {n: (x[n]["r"], x[n]["r parziale"], x[n]["IC"], x[n]["quota di permutate superate"]) for n in DIR[:5]}, x["awe visiva - positiva"])
    else: print(s, x)
