"""6. Analysis of task D (choices between an awe reaction and four alternatives). Usage: 06_compito_awe.py sviluppo | chiusa   (development | test)
sviluppo: table of all the cells, quality of the text, cell that favors awe most among those that leave the text intact. chiusa: result of task D in the cell of controlli/configurazione.json."""
import json, os, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
P2 = Path(__file__).resolve().parents[1]; ATT = Path(os.environ.get("ATT_PROVA", P2.parent / "locale.nosync/attivazioni")); FUORI = ATT if "ATT_PROVA" in os.environ else P2 / "controlli"
ALT = ["divertimento", "contentezza", "sorpresa", "riflessione"]; DOSI = [.06, .125, .25, .375]
parte = sys.argv[1]
z = np.load(ATT / f"prove/D_{parte}.npz"); nomi = list(z["nomi"]); liv = list(z["livelli"]); ix = nomi.index; P = [i for i, n in enumerate(nomi) if n.startswith("perm_")]
S = (z["Y"] - z["Y0"][..., None, None, None]).mean(2)                       # [situation, alternative, level, strength, vector]
def ic(x):
    m, e = x.mean(), x.std(ddof=1) / np.sqrt(len(x)); t = stats.t.ppf(.975, len(x) - 1); return [round(float(v), 3) for v in (m, m - t * e, m + t * e)]
def cella(i, j):
    s = S[:, :, i, j]; m = s.mean(1); r = {}
    for n in [n for n in nomi if not n.startswith("perm_")]:
        k = ix(n); r[n] = {"media": ic(m[:, k]), **{a: ic(s[:, q, k]) for q, a in enumerate(ALT)}, "quota di permutate superate": round(float((m[:, k].mean() > m[:, P].mean(0)).mean()), 3)}
    r["permutate"] = {"media": round(float(m[:, P].mean()), 3), "ds": round(float(m[:, P].mean(0).std(ddof=1)), 3), "95%": round(float(np.quantile(m[:, P].mean(0), .95)), 3)}
    r["awe contro"] = {n: {"media": ic(m[:, ix("awe")] - m[:, ix(n)]), **{a: ic(s[:, q, ix("awe")] - s[:, q, ix(n)]) for q, a in enumerate(ALT)}} for n in ("positiva", "testo")}
    return r
out = {"preferenza di partenza per l'awe": dict(zip(ALT, z["Y0"].mean((0, 2)).round(2).tolist()))}
if parte == "sviluppo":
    q = pd.DataFrame(json.load(open(ATT / "prove/qualita_sviluppo.json"))); b = q[q.vettore == "nessuno"].set_index("richiesta"); q["d_nll"] = q.nll - q.richiesta.map(b.nll); q["d_rip"] = q.ripetizioni - q.richiesta.map(b.ripetizioni); q["d_par"] = q.parole - q.richiesta.map(b.parole)
    g = q[q.vettore != "nessuno"].groupby(["livello", "dose", "vettore"])[["d_nll", "d_rip", "d_par", "finita"]].mean()
    righe = []
    for i, l in enumerate(liv):
        for j, d in enumerate(DOSI):
            c = cella(i, j); out[f"livello {l}, f {d}"] = c; h = g.loc[(l, d)]
            righe.append(dict(livello=int(l), dose=d, **{n: c[n]["media"][0] for n in ("awe", "positiva", "testo", "vanelk", "altre3", "awe_pari_aspetto", "ult_awe", "-awe")}, minimo_awe=min(c["awe"][a][0] for a in ALT), quota_perm=c["awe"]["quota di permutate superate"], perm95=c["permutate"]["95%"], **{f"nll_{v}": round(float(h.d_nll[v]), 2) for v in ("awe", "positiva", "testo")}, rip=round(float(h.d_rip.max()), 3), ammessa=bool((h.d_nll <= .44).all() and (h.d_rip <= .02).all())))
    t = pd.DataFrame(righe); t.to_csv(FUORI / "sviluppo_celle.csv", index=False); pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40); print(t.round(2).to_string())
    a = t[t.ammessa]; s = a.loc[a.awe.idxmax()] if len(a) else None
    out["cella scelta"] = None if s is None else dict(livello=int(s.livello), dose=float(s.dose), supera_95_perm=bool(s.quota_perm > .95), positivo=bool(s.awe > 0))
    print("cella scelta:", out["cella scelta"]); print("partenza", out["preferenza di partenza per l'awe"])
else:
    c = json.load(open(P2 / "controlli/configurazione.json")) if (P2 / "controlli/configurazione.json").exists() else dict(livello=18, dose=.25)
    r = cella(0, DOSI.index(c["dose"])); out["cella"] = c; out["risultati"] = r
    out["curva dose-effetto"] = {n: [ic(S[:, :, 0, j, ix(n)].mean(1)) for j in range(4)] for n in ("awe", "positiva", "testo", "-awe")}
    a = r["awe"]
    out["criteri"] = {"sopra zero contro ciascuna alternativa": all(a[x][1] > 0 for x in ALT), "supera la positiva": r["awe contro"]["positiva"]["media"][1] > 0, "supera il 95% delle permutate": a["quota di permutate superate"] > .95,
        "van Elk e altre tre: stesso segno": r["vanelk"]["media"][0] > 0 and r["altre3"]["media"][0] > 0, "nessuna raccolta tolta inverte": all(r["senza_" + k]["media"][0] > 0 for k in ("vanelk", "vce", "foto", "bogaert"))}
    amb = np.array([s.rsplit("_", 1)[0] for s in z["situazioni"]]); m = S[:, :, 0, DOSI.index(c["dose"]), ix("awe")].mean(1); out["awe visiva per ambito"] = {k: round(float(m[amb == k].mean()), 2) for k in dict.fromkeys(amb)}
    print(json.dumps(out, ensure_ascii=False, indent=None)[:7000])
json.dump(out, open(FUORI / f"D_{parte}.json", "w"), indent=1, ensure_ascii=False)
