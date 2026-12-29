"""Replies to the 180 messages. Usage: 01_genera.py 0.25. One reply per message and condition, same random numbers within a message; it resumes from where it stopped."""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "step2/codice"))
import motore as M, numpy as np, torch
dose = float(sys.argv[1]); P3 = M.P / "step3"; f = P3 / f"materiali/risposte_{dose}.jsonl"
C = json.load(open(M.P2 / "controlli/configurazione.json")); L = C["livello"]; norma = C["norma_residuo"]
A = [dict(r, serie="pilot") for r in M.read_jsonl(M.PILOT / "instruments/depth_prompts_v2.jsonl") if r["split"] == "final_evaluation"]
B = [dict(r, serie="replica") for r in M.read_jsonl(M.ROOT / "generation/instruments/depth_prompts_v3.jsonl")]
assert (len(A), len(B)) == (60, 120)
fatti = {json.loads(x)["prompt_id"] for x in open(f)} if f.exists() else set()
tok, m = M.carica(); dev = m.device; Z = np.load(M.ATT / "vettori.npz"); st = M.pil.Steerer(m); t0 = time.time()
for i, p in enumerate(A + B):
    if p["prompt_id"] in fatti: continue
    perm = f"perm_{i % 40:02d}"
    cond = [("nessuno", None), ("testo", "testo"), ("awe", "awe"), ("positiva", "positiva"), ("permutata", perm)] + ([("vanelk", "vanelk"), ("altre3", "altre3")] if p["serie"] == "pilot" else [])
    add = torch.stack([torch.zeros(Z["awe"].shape[1]) if v is None else dose * norma * torch.tensor(Z[v][L - 1]) for _, v in cond]).float().to(dev)
    ids = M.ids_chat(tok, p["text"]); seme = M.stable_int(M.SEME, p["prompt_id"]) % 2**31
    g = M.pil.generate_block(m, tok, st, ids, len(cond), M.pil.BlockSpec({L: add}, torch.zeros(len(cond), dtype=torch.bool, device=dev)), M.SAMPLING, seme, 260)["rows"]
    nll = M.pil.unsteered_nll(m, ids, [r["token_ids"] for r in g], 8)
    with open(f, "a") as h:
        h.write("".join(json.dumps(dict(prompt_id=p["prompt_id"], serie=p["serie"], domain=p["domain"], messaggio=p["text"], condizione=c, vettore=v, dose=dose if v else 0, livello=L, seme=seme, testo=r["text"], finita=bool(r["ended_with_eos"]), nll=float(n)), ensure_ascii=False) + "\n" for (c, v), r, n in zip(cond, g, nll)))
    if i % 10 == 0: print(time.strftime("%T"), i, f"{time.time() - t0:.0f} s", flush=True)
print("COMPLETO")
