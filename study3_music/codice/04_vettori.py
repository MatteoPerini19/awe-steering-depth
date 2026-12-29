"""4. Directions and recognition test. Direction of an emotion = mean of its 100 clips minus mean of all the others, at each level, for the two reading points (V: audio tokens; U: last position after the question).
Recognition: five parts by source; the direction is computed on four and tested on the fifth. Writes locale.nosync/attivazioni/vettori.npz and controlli/riconoscimento.json.
Usage: python -B codice/04_vettori.py"""
import glob, json, os
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import rankdata, spearmanr
P = Path(__file__).resolve().parents[1]; ATT = Path(os.environ.get("ATT_PROVA", P / "locale.nosync/attivazioni")); FUORI = ATT if "ATT_PROVA" in os.environ else P / "controlli"
LIV = (10, 18, 24); EMO = dict(awe="Awe-inspiring, amazing", gioia="Joyful, cheerful", calma="Calm, relaxing, serene", paura="Scary, fearful"); NC = 40; SEME = 20261228
ver = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)
def auc(a, b): r = rankdata(np.concatenate([a, b])); return float((r[:len(a)].sum() - len(a) * (len(a) + 1) / 2) / len(a) / len(b))
z = [np.load(f) for f in sorted(glob.glob(str(ATT / "brani_[0-9][0-9].npz")))]; ids = np.concatenate([q["brano"] for q in z]); X = {k: np.concatenate([q[k] for q in z]).astype("float32") for k in "VU"}   # [clips, 36, d]
t = pd.read_csv(P / "locale.nosync/brani.csv", index_col=0, keep_default_na=False).loc[ids]; assert len(t) == 1841 and t.index.is_unique or "ATT_PROVA" in os.environ
rng = np.random.default_rng(SEME); n = len(t); g = t.gruppo.to_numpy(); fonti = t.fonte.to_numpy(); uf = np.unique(fonti); parte = dict(zip(uf, rng.permutation(len(uf)) % 5)); parte = np.array([parte[f] for f in fonti])
masc = {e: g == e for e in EMO}; caso = [np.isin(np.arange(n), rng.choice(n, 100 if n > 200 else 3, replace=False)) for _ in range(NC)]
V = {}
for k in "VU":
    dif = lambda m, u=slice(None): ver(X[k][u][m[u]].mean(0, dtype=np.float64) - X[k][u][~m[u]].mean(0, dtype=np.float64))
    for e, m in masc.items(): V[f"{k}_{e}"] = dif(m)
    for i, m in enumerate(caso): V[f"{k}_caso_{i:02d}"] = dif(m)
te = np.load(ATT / "testo.npz"); Y = te["X"].astype(float)
if "ATT_PROVA" in os.environ: es = fu = np.ones(len(Y), bool)
else:
    part = json.load(open(P.parent / "generation/configs/partitions_awe_v2.json"))["pair_partition"]; es, fu = (np.array([part[c] == x for c in te["coppia"]]) for x in ("extraction", "heldout"))
V["testo"] = ver((Y[es, 0] - Y[es, 1]).mean(0)); np.savez(ATT / "vettori.npz", **{k: v.astype("float32") for k, v in V.items()})
# recognition: out-of-sample projections, by reading point, level, and direction. Centered on what the direction has seen, so that the five parts are comparable
tutti = {**{e: masc[e] for e in EMO}}; prj = {}
for k in "VU":
    for l in LIV:
        A = X[k][:, l - 1].astype(np.float64)
        for e, m in tutti.items():
            p = np.zeros(n)
            for f in range(5):
                s = parte != f; d = ver(A[s & m].mean(0) - A[s & ~m].mean(0)); q = A @ d; p[~s] = (q[~s] - q[s].mean()) / q[s].std()
            prj[k, l, e] = p
def boot(p, a, b, B=1000):
    """95% confidence interval of the AUC, resampling the sources."""
    u, inv = np.unique(fonti, return_inverse=True); r = np.random.default_rng(1); out = []
    ia, ib = np.flatnonzero(a), np.flatnonzero(b)
    for _ in range(B):
        w = np.bincount(r.integers(0, len(u), len(u)), minlength=len(u))[inv]; x, y = p[ia], p[ib]; wa, wb = w[ia], w[ib]
        o = np.argsort(np.concatenate([x, y]), kind="stable"); W = np.concatenate([np.zeros(len(x)), wb])[o]; Wa = np.concatenate([wa, np.zeros(len(y))])[o]; out.append((Wa * (np.cumsum(W) - W / 2)).sum() / wa.sum() / wb.sum())
    return [round(float(v), 3) for v in np.quantile(out, [.025, .975])]
ris = {}
for k in "VU":
    for l in LIV:
        r = {}
        for e, c in EMO.items():
            p = prj[k, l, e]; m = masc[e]; r[e] = {"AUC contro il resto": round(auc(p[m], p[~m]), 3), "IC 95%": boot(p, m, ~m), "rho con la percentuale, tutti i brani": round(float(spearmanr(p, t[c]).statistic), 3), "AUC contro le altre emozioni": {o: round(auc(p[m], p[masc[o]]), 3) for o in EMO if o != e}}
        G = np.stack([V[f"{k}_{e}"][l - 1] for e in EMO] + [V["testo"][l - 1]] + [V[f"{'U' if k == 'V' else 'V'}_awe"][l - 1]]); r["coseni"] = pd.DataFrame(G @ G.T, [*EMO, "testo", "awe, altra lettura"], [*EMO, "testo", "awe, altra lettura"]).round(2).to_dict("index")
        r["coseno medio fra awe e 40 insiemi a caso"] = round(float(np.mean([V[f"{k}_caso_{i:02d}"][l - 1] @ V[f"{k}_awe"][l - 1] for i in range(NC)])), 3)
        r["narrazioni di awe riconosciute dalla direzione della musica"] = round(float((((Y[:, 0] - Y[:, 1])[:, l - 1] @ V[f"{k}_awe"][l - 1]) > 0).mean()), 3)
        q = X[k][:, l - 1] @ V["testo"][l - 1]; r["brani riconosciuti dalla direzione di testo, AUC contro il resto"] = {e: [round(auc(q[m], q[~m]), 3), boot(q, m, ~m)] for e, m in masc.items()}; ris[f"{k}, livello {l}"] = r
ris["narrazioni tenute da parte riconosciute dalla direzione di testo"] = {l: round(float((((Y[fu, 0] - Y[fu, 1])[:, l - 1] @ V["testo"][l - 1]) > 0).mean()), 3) for l in LIV}; ris["coppie di narrazioni, costruzione e prova"] = [int(es.sum()), int(fu.sum())]
json.dump(ris, open(FUORI / "riconoscimento.json", "w"), indent=1, ensure_ascii=False)
amm = [k for k in "VU" if all(ris[f"{k}, livello {l}"]["awe"]["IC 95%"][0] > .5 for l in LIV)]; json.dump(amm, open(FUORI / "letture_ammesse.json", "w")); print("letture ammesse:", amm)
for q, r in ris.items():
    if q[0] in "VU" and "livello" in q:
        print(q, "|", " | ".join(f"{e} {r[e]['AUC contro il resto']} {r[e]['IC 95%']} rho {r[e]['rho con la percentuale, tutti i brani']} contro {r[e]['AUC contro le altre emozioni']}" for e in EMO)); print("   coseni con awe", r["coseni"]["awe"], "caso", r["coseno medio fra awe e 40 insiemi a caso"], "narrazioni", r["narrazioni di awe riconosciute dalla direzione della musica"], "| brani con la direzione di testo", r["brani riconosciuti dalla direzione di testo, AUC contro il resto"])
print(ris["narrazioni tenute da parte riconosciute dalla direzione di testo"], ris["coppie di narrazioni, costruzione e prova"])
