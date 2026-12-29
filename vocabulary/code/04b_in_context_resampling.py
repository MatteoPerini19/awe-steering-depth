"""04b. How much does the effect of 04_in_context.py depend on the narratives (or images) that define each direction? Needs the GPU (5 to 8 minutes per model).

Each direction is computed again from a resample of its narrative families (02_lens.py), of the images inside each collection (03_lens_images.py) or of the recordings
from which the clips of music were cut (03b_lens_music.py), 40 times,
and added while the model reads its own unsteered reply to 12 messages, the first two of each domain. The standard deviation over the 40 directions of the mean
change over the 12 messages is the standard error due to the materials; 07_in_context_analysis.py adds it to the variation between messages.
Usage: python -B 04b_in_context_resampling.py qwen3_4b|smollm3_3b|images|music [--strength X]      (resumes, one file per message)"""
import csv, importlib.util, json, sys, time
from pathlib import Path
import numpy as np, torch
H = Path(__file__).resolve().parents[1]; ROOT = H.parent; m = sys.argv[1]; NB, BATCH = 40, 12; FS = float(sys.argv[sys.argv.index("--strength") + 1]) if "--strength" in sys.argv else .25; OUT = H / f"data/in_context.nosync/{m}{'' if FS == .25 else f'_{FS:g}'}_resampled"; OUT.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(20261229)
sys.path.insert(0, str(H / "code")); W = list(csv.DictReader(open(H / "data/words.csv"))); W = [r for r in W if r["smol_id" if m == "smollm3_3b" else "qwen_id"]]; words = [r["word"] for r in W]; ids_w = [int(r["smol_id" if m == "smollm3_3b" else "qwen_id"]) for r in W]; dev = "mps"
def upto(f, mark, argv):                                                        # the code that builds the directions, run up to a given line
    G = {"__file__": str(H / "code" / f), "__name__": f}; a, sys.argv = sys.argv, argv; src = (H / "code" / f).read_text(); assert src.count(mark) == 1, mark; exec(compile(src.split(mark)[0], f, "exec"), G); sys.argv = a; return G
if m == "images":
    G = upto("03_lens_images.py", "\npoint = {", ["x"]); G["rng"] = rng; Z = {"awe_images": "awe", "awe_text": "testo", "amusement_images": "positiva"}; COND = list(Z)
    P3 = ROOT / "study2_images/step3"; C = json.load(open(P3.parent / "step2/controlli/configurazione.json")); L = C["livello"]; a = FS * C["norma_residuo"]
    V = {e: a * np.concatenate([G["V0"][k][L - 1][None], G["draws"](e, NB, "boot")])[:, None] for e, k in Z.items()}; LAY = [L]
    sys.path.insert(0, str(P3.parent / "step2/codice")); import motore as M; tok, model = M.carica(); encode = lambda msg: M.ids_chat(tok, msg); inner = model.model.language_model
    none = {r["prompt_id"]: r for r in map(json.loads, open(P3 / "materiali/risposte_0.25.jsonl")) if r["condizione"] == "nessuno" and r["prompt_id"].startswith("DQ_")}; items = [(p, p.split("_")[1], r["messaggio"], r["testo"]) for p, r in none.items()]
elif m == "music":
    G = upto("03b_lens_music.py", "\npoint = {", ["x"]); G["rng"] = rng; Z = {"awe_music": "U_awe", "joy_music": "U_gioia", "calm_music": "U_calma", "fear_music": "U_paura", "awe_text": "testo"}; COND = list(Z)
    P3 = ROOT / "study3_music"; C = json.load(open(P3 / "controlli/configurazione.json")); L = C["livello"]; a = FS * C["norma_residuo"]
    V = {e: a * np.concatenate([G["V0"][k][L - 1][None], G["draws"](e, NB, "boot")])[:, None] for e, k in Z.items()}; LAY = [L]
    sys.path.insert(0, str(P3 / "codice")); import motore as M; tok, model = M.carica(audio=False); encode = lambda msg: M.ids_chat(tok, msg); inner = model.model.language_model
    none = {r["prompt_id"]: r for r in map(json.loads, open(P3 / "materiali/risposte_prova.jsonl")) if r["condizione"] == "nessuno" and r["prompt_id"].startswith("DQ_")}; items = [(p, p.split("_")[1], r["messaggio"], r["testo"]) for p, r in none.items()]
else:
    G = upto("02_lens.py", "\ndef score(", ["x", m]); COND = list(G["DIF"]); LAY = G["LAYERS"]; REP = ROOT / "generation"; plan = json.load(open(REP / f"configs/plans/{m}__rep.json")); cells = {c["cell_id"]: c for c in plan["cells"]}
    al = {t["layer"]: t["alpha"] for t in cells["awe"]["steer"]}; assert sorted(al) == sorted(LAY); V = {}
    for e, (D, fam, _) in G["DIF"].items():
        d = D[:, LAY].astype(np.float32); f = np.unique(fam); by = [np.where(fam == g)[0] for g in f]
        x = np.stack([d.mean(0)] + [d[np.concatenate([by[g] for g in rng.integers(0, len(f), len(f))])].mean(0) for _ in range(NB)]); V[e] = G["unit"](x) * np.array([al[l] for l in LAY])[None, :, None]
    sys.path.insert(0, str(REP / "code")); from awe2.modeling import encode_prompt, load_model, render_chat
    tok, model = load_model(m, dev); encode = lambda msg: encode_prompt(tok, render_chat(tok, m, msg, plan["system_prompt"])); inner = model.model
    none = {r["prompt_id"]: r for r in map(json.loads, open(REP / f"models/{m}/generations/{m}__rep.jsonl")) if r["cell_id"] == "baseline"}; items = [(p["prompt_id"], p["prompt_id"].split("_")[1], p["text"], none[p["prompt_id"]]["token_ids"]) for p in plan["prompts"]]
by = {}; [by.setdefault(x[1], []).append(x) for x in items]; items = [x for d in sorted(by) for x in by[d][:2]]; assert len(items) == 12
lab = [(e, b) for b in range(NB + 1) for e in COND]; A = np.stack([V[e][b] for e, b in lab]).astype(np.float32)                # directions x layers x d; draw 0 is the direction of the study
head = model.get_output_embeddings().weight; iw = torch.tensor(ids_w, device=dev); state = {}
def hook(j):
    def f(_, __, o):
        h = o[0] if isinstance(o, tuple) else o; h = h.clone(); h[1:, state["from"]:] += state["add"][:, j][:, None].to(h.dtype); return (h, *o[1:]) if isinstance(o, tuple) else h
    return f
hs = [inner.layers[l - 1].register_forward_hook(hook(j)) for j, l in enumerate(LAY)]; t0 = time.time()
for p, _, msg, reply in items:
    f = OUT / f"{p}.npz"
    if f.exists(): continue
    pid = list(encode(msg)); rid = tok(reply, add_special_tokens=False)["input_ids"] if isinstance(reply, str) else list(reply); R = np.zeros((len(lab), len(words)), np.float32)
    for q in range(0, len(lab), BATCH):
        add = torch.tensor(A[q:q + BATCH], device=dev); state = {"add": add, "from": len(pid) - 1}; ids = torch.tensor([pid + rid], device=dev).repeat(len(add) + 1, 1)
        with torch.no_grad():
            o = model.model(input_ids=ids, use_cache=False).last_hidden_state[:, len(pid) - 1: -1]; lp = []
            for b in range(len(o)): g = (o[b].to(head.dtype) @ head.T).float(); lp.append((g[:, iw] - torch.logsumexp(g, -1, keepdim=True)).mean(0).cpu())
        lp = torch.stack(lp).numpy(); assert np.isfinite(lp).all(); R[q:q + len(add)] = lp[1:] - lp[0]
    np.savez(f, dlogp=R.astype(np.float16), direction=np.array([e for e, _ in lab]), draw=np.array([b for _, b in lab])); torch.mps.empty_cache(); print(time.strftime("%T"), m, p, len(rid), f"{time.time() - t0:.0f} s", flush=True)
print("COMPLETE", m, len(list(OUT.glob("*.npz"))), f"{time.time() - t0:.0f} s")
