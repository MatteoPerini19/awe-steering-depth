"""5b. Chooses reading point, level, and strength on the 36 development messages. Usage: python -B codice/05b_scelta.py [prova]   (prova = conditions shuffled within the message, to test the code)"""
import glob, json, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
P = Path(__file__).resolve().parents[1]; D = P / "judging/sviluppo"; prova = "prova" in sys.argv
K = pd.DataFrame(json.load(open(D / "key/key_A.json"))); T = pd.DataFrame([json.loads(x) for x in open(P / "materiali/risposte_sviluppo.jsonl")])
if prova: r = np.random.default_rng(1); K["condizione"] = K.groupby("prompt_id").condizione.transform(lambda x: r.permutation(x.values))
R = pd.DataFrame([dict(code=x["code"], valutatore=Path(f).parts[-3], y=x["depth_profundity"]) for f in glob.glob(str(D / "results/r1/*/A/*.json")) for x in json.load(open(f))["ratings"]]).merge(K, on="code")
print("valutazioni", R.groupby("valutatore").size().to_dict()); Y = R.pivot_table(index="prompt_id", columns="condizione", values="y"); q = {c: T.pivot(index="prompt_id", columns="condizione", values=c) for c in ("nll", "ripetizioni", "parole")}; righe = []
for c in [c for c in T.condizione.unique() if c != "nessuno"]:
    d = (Y[c] - Y["nessuno"]).dropna(); h = stats.t.ppf(.975, len(d) - 1) * d.sem(); n, z, w = ((v[c] - v["nessuno"]).mean() for v in q.values()); k, l, f = c.split("_")
    righe.append(dict(cella=c, lettura=k, livello=int(l), dose=float(f), profondita=d.mean(), lo=d.mean() - h, hi=d.mean() + h, **{v: (g[c] - g["nessuno"]).mean() for v, g in ((v, x.pivot(index="prompt_id", columns="condizione", values="y")) for v, x in R.groupby("valutatore"))}, d_nll=n, d_ripetizioni=z, d_parole=w, integra=bool(n <= .44 and z <= .02)))
t = pd.DataFrame(righe).sort_values(["profondita", "dose"], ascending=[False, True]); print("media senza steering", round(Y["nessuno"].mean(), 2)); print(t.round(3).to_string(index=False)); a = t[t.integra]; s = None if a.empty else a.iloc[0]
print("scelta:", None if s is None else s.cella)
if not prova: t.to_csv(P / "controlli/sviluppo_celle.csv", index=False); json.dump(None if s is None else dict(lettura=s.lettura, livello=int(s.livello), dose=float(s.dose), profondita=round(float(s.profondita), 3), ic=[round(float(s.lo), 3), round(float(s.hi), 3)]), open(P / "controlli/scelta_sviluppo.json", "w"), indent=1)
