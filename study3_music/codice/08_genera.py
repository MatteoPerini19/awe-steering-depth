"""8. Replies to the 180 messages in the seven conditions, with controlli/configurazione.json. Same random numbers for the seven replies to a message; it resumes from where it was.
Usage: 08_genera.py [0.375]      (without a number, the strength of the configuration, 0.25)"""
import json, sys, time
import motore as M
import numpy as np, torch
C = json.load(open(M.CTRL / "configurazione.json")); L, k = C["livello"], C["lettura"]; C["dose"] = float(sys.argv[1]) if len(sys.argv) > 1 else C["dose"]
f = M.P / f"materiali/risposte_{ {.25: 'prova', .375: 'prova375'}[C['dose']] }.jsonl"
A = [dict(r, serie="pilot") for r in M.read_jsonl(M.PILOT / "instruments/depth_prompts_v2.jsonl") if r["split"] == "final_evaluation"]; B = [dict(r, serie="replica") for r in M.read_jsonl(M.ROOT / "generation/instruments/depth_prompts_v3.jsonl")]; assert (len(A), len(B)) == (60, 120)
fatti = {json.loads(x)["prompt_id"] for x in open(f)} if f.exists() else set(); tok, m = M.carica(dtype=getattr(torch, C["precisione"]), audio=False); Z = np.load(M.ATT / "vettori.npz"); st = M.pil.Steerer(m); t0 = time.time()
for i, p in enumerate(A + B):
    if p["prompt_id"] in fatti: continue
    cond = [("nessuno", None), *((e, f"{k}_{e}") for e in ("awe", "gioia", "calma", "paura")), ("caso", f"{k}_caso_{i % 40:02d}"), ("testo", "testo")]; s = M.stable_int(M.SEME, p["prompt_id"]) % 2**31
    o, _ = M.genera(m, tok, st, p["text"], s, [None if v is None else (L, C["dose"] * C["norma_residuo"] * Z[v][L - 1]) for _, v in cond])
    with open(f, "a") as h: h.write("".join(json.dumps(dict(prompt_id=p["prompt_id"], serie=p["serie"], domain=p["domain"], messaggio=p["text"], condizione=c, vettore=v, seme=s, **r), ensure_ascii=False) + "\n" for (c, v), r in zip(cond, o)))
    if m.device.type == "mps": torch.mps.empty_cache()
    if i % 10 == 0: print(time.strftime("%T"), i, f"{time.time() - t0:.0f} s", flush=True)
print("COMPLETO prova")
