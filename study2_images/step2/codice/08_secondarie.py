"""8. Task D on the free replies (main measure, strength 0.25) and secondary analyses: forced choice at the two strengths, similarity and effect among the permuted directions, vocabulary. Usage: python -B 08_secondarie.py"""
import json, re
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
P2 = Path(__file__).resolve().parents[1]; ATT = P2.parent / "locale.nosync/attivazioni"; ALT = ["divertimento", "contentezza", "sorpresa", "riflessione"]
V = np.load(ATT / "vettori.npz"); L = json.load(open(P2 / "controlli/configurazione.json"))["livello"]; PERM = [f"perm_{k:02d}" for k in range(40)]; NOMI = ["awe", "-awe", "positiva", "testo", "vanelk", "altre3", "awe_pari_aspetto", "vce_oggetti", "senza_vanelk", "senza_vce", "senza_foto", "senza_bogaert"]
cos = np.array([V[p][L - 1] @ V["awe"][L - 1] for p in PERM]); cpos = np.array([V[p][L - 1] @ V["positiva"][L - 1] for p in PERM])
def ic(x): m, e = x.mean(), stats.sem(x) * stats.t.ppf(.975, len(x) - 1); return [round(float(v), 3) for v in (m, m - e, m + e)]
def tab(S, g):                                                              # S [situation, alternative, vector]
    r = {n: {"media": ic(S[:, :, g(n)].mean(1)), **{a: ic(S[:, q, g(n)]) for q, a in enumerate(ALT)}} for n in NOMI}
    pm = S[:, :, [g(p) for p in PERM]].mean((0, 1)); a = S[:, :, g("awe")].mean()
    r["quota di permutate superate"] = {n: float((S[:, :, g(n)].mean() > pm).mean()) for n in NOMI}
    r["awe - altra"] = {n: ic((S[:, :, g("awe")] - S[:, :, g(n)]).mean(1)) for n in ("positiva", "testo")}
    b = stats.linregress(cos, pm); rg = np.random.default_rng(1); bt = [np.corrcoef(cos[i], pm[i])[0, 1] for i in rg.integers(0, 40, (4000, 40))]
    X = np.column_stack([np.ones(40), cos, cpos]); cf = np.linalg.lstsq(X, pm, rcond=None)[0]; e = pm - X @ cf; se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * (e @ e) / 37)
    r["permutate: somiglianza con l'awe ed effetto"] = dict(r=round(b.rvalue, 3), IC=[round(float(v), 3) for v in np.quantile(bt, [.025, .975])], pendenza=round(b.slope, 3), p=float(f"{b.pvalue:.2g}"), effetto_osservato_della_direzione=round(float(a), 3), pendenze_congiunte={k: [round(float(v), 3), round(float(s), 3)] for k, v, s in zip(("awe", "positiva"), cf[1:], se[1:])})
    return r
out = {}
z = np.load(ATT / "prove/D_chiusa.npz"); n = list(z["nomi"]); S = (z["Y"] - z["Y0"][..., None, None, None]).mean(2)[:, :, 0]
for j, d in ((1, .125), (2, .25)): out[f"D scelta forzata, f {d}"] = tab(S[:, :, j], n.index)
amb = np.array([s.rsplit("_", 1)[0] for s in z["situazioni"]]); out["awe visiva per ambito, f 0.25"] = {k: round(float(S[amb == k, :, 2, 0].mean()), 2) for k in dict.fromkeys(amb)}
z = np.load(ATT / "prove/libera_chiusa.npz"); n = list(z["nomi"]); Y = z["Y"] - z["Y"][:, :, :1]; F = Y[:, :1] - Y[:, 1:]                       # awe - alternative, relative to no intervention, nats per token
for d in (.125, .25): out[f"D risposte libere, f {d}"] = tab(F, lambda k, d=d: n.index(f"{k}@{d}"))
q = pd.DataFrame(json.load(open(ATT / "prove/qualita_heldout.json"))); PAE = r"\b(mountain|hill|valley|sky|skies|sunrise|sunset|sun|dawn|horizon|ocean|sea|river|forest|mist|cloud|star|cosmos|cosmic|universe|galax\w+|glacier|landscape|earth|wave|peak|cliff|moon)s?\b"; AW = r"\b(awe\w*|wonder\w*|vast\w*|majest\w*|sublime|breathtaking|infinite|profound|immense|awe-inspiring|mysteri\w*)\b"
for k, p in (("paesaggio", PAE), ("lessico dell'awe", AW)): q[k] = [100 * len(re.findall(p, t.lower())) / max(1, w) for t, w in zip(q.testo, q.parole)]
b = q[q.vettore == "nessuno"].set_index("richiesta"); q["d_nll"] = q.nll - q.richiesta.map(b.nll)
out["testi neutri chiusi"] = {f"{v}, f {d}": {k: round(float(x), 3) for k, x in g[["d_nll", "ripetizioni", "parole", "finita", "paesaggio", "lessico dell'awe"]].mean().items()} for (d, v), g in q.groupby(["dose", "vettore"])}
r = out["D risposte libere, f 0.25"]; out["criteri di D, risposte libere, f 0.25"] = {"sopra zero contro ciascuna alternativa": all(r["awe"][a][1] > 0 for a in ALT), "supera la positiva": r["awe - altra"]["positiva"][1] > 0, "supera il 95% delle permutate": r["quota di permutate superate"]["awe"] > .95}
json.dump(out, open(P2 / "controlli/D_secondarie.json", "w"), indent=1, ensure_ascii=False)
for k, x in out.items():
    print("\n##", k); [print("  ", a, v) for a, v in x.items()]
