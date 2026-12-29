"""7. With the chosen cell, does the text stay intact with every direction from music? 16 requests of Study 1, strengths .25, .19, and .125. Then it writes controlli/configurazione.json. Usage: 07_integrita.py"""
import json, time
import motore as M
import numpy as np, torch
F = M.CTRL / "configurazione.json"; assert not F.exists(), "esiste già"; S = json.load(open(M.CTRL / "scelta_sviluppo.json")); k, L = S["lettura"], S["livello"]; norma = json.load(open(M.CTRL / "scala.json"))["norma"]; Z = np.load(M.ATT / "vettori.npz")
PREC = json.load(open(M.P / "controlli/precisione.json"))["precisione"]; tok, m = M.carica(dtype=getattr(torch, PREC), audio=False); st = M.pil.Steerer(m); MUS = [f"{k}_{e}" for e in ("awe", "gioia", "calma", "paura")] + ["caso", "testo"]
RIC = [x for x in M.read_jsonl(M.PILOT / "instruments/calibration_prompts_v2.jsonl") if x["split"] == "development"]; tab = {}; DOSE = None
for d in sorted({S["dose"], .25, .19, .125}, reverse=True):
    if d > S["dose"]: continue
    A = []
    for i, p in enumerate(RIC):
        v = [Z[(f"{k}_caso_{i:02d}" if n == "caso" else n)][L - 1] for n in MUS]; o, _ = M.genera(m, tok, st, p["text"], M.stable_int(M.SEME, p["prompt_id"]) % 2**31, [None] + [(L, d * norma[str(L)] * x) for x in v]); A.append([[r["nll"], r["ripetizioni"], r["parole"]] for r in o])
    A = np.array(A); q = (A[:, 1:] - A[:, :1]).mean(0); tab[d] = {n: [round(float(y), 3) for y in q[j]] for j, n in enumerate(MUS)}; ok = all(q[j, 0] <= .44 and q[j, 1] <= .02 for j, n in enumerate(MUS) if n != "testo"); print(time.strftime("%T"), d, tab[d], ok, flush=True)
    if ok: DOSE = d; break
assert DOSE, "nessuna dose lascia integro il testo"
c = dict(modello="Qwen/Qwen2.5-Omni-3B f75b40e3da2003cdd6e1829b1f420ca70797c34e", precisione=PREC, lettura=k, livello=L, dose=DOSE, scelta_sviluppo=S, norma_residuo=norma[str(L)], integrita={str(d): t for d, t in tab.items()}, colonne_integrita=["nll per token", "ripetizioni", "parole"],
         posizioni="ultima del prompt e ogni token generato", campionamento=M.SAMPLING | dict(max_token=M.MAX_TOKEN), seme=M.SEME)
json.dump(c, open(F, "w"), indent=1, ensure_ascii=False); print("COMPLETO", {x: c[x] for x in ("lettura", "livello", "dose", "norma_residuo")})
