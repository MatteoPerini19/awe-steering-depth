"""5. Replies to the 36 development messages: no steering, and awe from music at two reading points, three levels, and two strengths. It resumes from where it was. Usage: 05_sviluppo.py [limit]"""
import json, sys, time
import motore as M
import numpy as np, torch
f = M.CTRL.parent / "materiali/risposte_sviluppo.jsonl" if "ATT_PROVA" not in M.os.environ else M.ATT / "risposte_sviluppo.jsonl"; lim = int(sys.argv[1]) if len(sys.argv) > 1 else None
LETT = json.load(open(M.CTRL / "letture_ammesse.json")); Z = np.load(M.ATT / "vettori.npz"); norma = json.load(open(M.CTRL / "scala.json"))["norma"]
celle = [(k, l, d) for k in LETT for l in M.LIVELLI for d in (.25, .375)]; nomi = ["nessuno"] + [f"{k}_{l}_{d}" for k, l, d in celle]; righe = [None] + [(l, d * norma[str(l)] * Z[f"{k}_awe"][l - 1]) for k, l, d in celle]
fatti = {json.loads(x)["prompt_id"] for x in open(f)} if f.exists() else set(); PREC = getattr(torch, json.load(open(M.P / "controlli/precisione.json"))["precisione"]) if (M.P / "controlli/precisione.json").exists() else torch.float16
tok, m = M.carica(dtype=PREC, audio=False); st = M.pil.Steerer(m); t0 = time.time()
for i, p in enumerate(M.read_jsonl(M.P / "materiali/messaggi_sviluppo.jsonl")[:lim]):
    if p["prompt_id"] in fatti: continue
    s = M.stable_int(M.SEME, p["prompt_id"]) % 2**31; o, _ = M.genera(m, tok, st, p["text"], s, righe)
    with open(f, "a") as h: h.write("".join(json.dumps(dict(prompt_id=p["prompt_id"], domain=p["domain"], messaggio=p["text"], condizione=n, seme=s, **r), ensure_ascii=False) + "\n" for n, r in zip(nomi, o)))
    if m.device.type == "mps": torch.mps.empty_cache()
    if i % 4 == 0: print(time.strftime("%T"), i, f"{time.time() - t0:.0f} s", flush=True)
print("COMPLETO sviluppo")
