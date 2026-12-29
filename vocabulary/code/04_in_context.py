"""04. Effect of steering on the probability of every word while the model replies. Needs the GPU (about 5 minutes per model).

For each message the unsteered reply is the fixed context. The model reads it once without steering and once under each condition of the study, with the same
directions, strength and positions as in the study (from the last position of the prompt onward). For every word of the universe (01_words.py) the script
takes log p(word) at each position of the reply and averages the change from no steering over the positions. Saved per message.
For images and music the strength is 0.25 unless --strength gives another one; the results of another strength go in a folder of their own (images_0.125, music_0.375).
Usage: python -B 04_in_context.py qwen3_4b|smollm3_3b|images|music [--strength X] [--test]      (resumes; --test runs a small random model on two messages)"""
import csv, importlib.util, json, sys, time
from pathlib import Path
import numpy as np, torch
H = Path(__file__).resolve().parents[1]; ROOT = H.parent; m = sys.argv[1]; TEST = "--test" in sys.argv; FS = float(sys.argv[sys.argv.index("--strength") + 1]) if "--strength" in sys.argv else .25; assert FS == .25 or m in ("images", "music"); OUT = H / "data/in_context.nosync" / (m + ("" if FS == .25 else f"_{FS:g}") + ("_test" if TEST else "")); OUT.mkdir(parents=True, exist_ok=True)
dev = "cpu" if TEST else "mps"; W = list(csv.DictReader(open(H / "data/words.csv"))); col = "smol_id" if m == "smollm3_3b" else "qwen_id"; ids_w = [int(r[col]) for r in W if r[col]]
if m == "images":
    P3 = ROOT / "study2_images/step3"; C = json.load(open(P3.parent / "step2/controlli/configurazione.json")); L = C["livello"]; Z = np.load(P3.parent / "locale.nosync/attivazioni/vettori.npz")
    sys.path.insert(0, str(P3.parent / "step2/codice")); import motore as M
    rep = [r for r in map(json.loads, open(P3 / "materiali/risposte_0.25.jsonl"))]; none = {r["prompt_id"]: r for r in rep if r["condizione"] == "nessuno"}; perm = {r["prompt_id"]: r["vettore"] for r in rep if r["condizione"] == "permutata"}
    COND = ["awe_images", "awe_text", "amusement_images", "permuted"]; key = {"awe_images": "awe", "awe_text": "testo", "amusement_images": "positiva"}; a = FS * C["norma_residuo"]
    items = [(p, r["messaggio"], r["testo"]) for p, r in none.items() if FS == .25 or p.startswith("DQ_")]; adds = lambda p: {L: np.stack([np.zeros(Z["awe"].shape[1])] + [a * Z[key.get(c, perm[p])][L - 1] for c in COND])}
elif m == "music":
    P3 = ROOT / "study3_music"; C = json.load(open(P3 / "controlli/configurazione.json")); L = C["livello"]; Z = np.load(P3 / "locale.nosync/attivazioni/vettori.npz"); assert C["lettura"] == "U"; sys.path.insert(0, str(P3 / "codice")); import motore as M
    rep = [r for r in map(json.loads, open(P3 / "materiali/risposte_prova.jsonl")) if r["prompt_id"].startswith("DQ_")]; none = {r["prompt_id"]: r for r in rep if r["condizione"] == "nessuno"}; rand = {r["prompt_id"]: r["vettore"] for r in rep if r["condizione"] == "caso"}
    COND = ["awe_music", "joy_music", "calm_music", "fear_music", "random_clips", "awe_text"]; key = {"awe_music": "U_awe", "joy_music": "U_gioia", "calm_music": "U_calma", "fear_music": "U_paura", "awe_text": "testo"}; a = FS * C["norma_residuo"]
    items = [(p, r["messaggio"], r["testo"]) for p, r in none.items()]; adds = lambda p: {L: np.stack([np.zeros(Z["U_awe"].shape[1])] + [a * Z[key.get(c, rand[p])][L - 1] for c in COND])}
else:
    REP = ROOT / "generation"; sys.path.insert(0, str(REP / "code")); s = importlib.util.spec_from_file_location("gen05", REP / "code/05_generate.py"); G = importlib.util.module_from_spec(s); s.loader.exec_module(G)
    from awe2.common import stable_int; from awe2.modeling import encode_prompt, load_model, render_chat
    plan = json.load(open(REP / f"configs/plans/{m}__rep.json")); cells = {c["cell_id"]: c for c in plan["cells"]}; none = {r["prompt_id"]: r for r in map(json.loads, open(REP / f"models/{m}/generations/{m}__rep.jsonl")) if r["cell_id"] == "baseline"}
    COND = ["awe", "joy", "amusement", "curiosity", "signflip", "random"]; items = [(p["prompt_id"], p["text"], none[p["prompt_id"]]["token_ids"]) for p in plan["prompts"]]; store = None
    def adds(p):
        A = {}
        for b, c in enumerate(COND, 1):
            for t in cells[c]["steer"]: A.setdefault(t["layer"], np.zeros((len(COND) + 1, store.hidden)))[b] += t["alpha"] * store.unit_vector(t["vector"], t["layer"], stable_int(plan["seed"], p, c, t["layer"]))
        return A
if TEST:
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer
    path = M.PESI if m in ("images", "music") and hasattr(M, "PESI") else (ROOT / "study2_images/locale.nosync/pesi/Qwen3-VL-4B-Instruct" if m == "images" else json.load(open(REP / f"models/{m}/model_manifest.json"))["local_path"])
    tok = AutoTokenizer.from_pretrained(path)
    if m in ("images", "music"): sys.exit("test the image and music branches on the GPU")
    cfg = AutoConfig.from_pretrained(path); cfg.num_hidden_layers = 26; cfg.intermediate_size = 64; cfg.layer_types = None if not hasattr(cfg, "layer_types") else ["full_attention"] * 26
    if getattr(cfg, "no_rope_layers", None): cfg.no_rope_layers = cfg.no_rope_layers[:26]
    model = AutoModelForCausalLM.from_config(cfg, dtype=torch.float32).eval(); items = items[:2]
elif m == "images": tok, model = M.carica()
elif m == "music": tok, model = M.carica(audio=False)
else: tok, model = load_model(m, dev)
if m not in ("images", "music"): store = G.VectorStore(m, int(model.config.hidden_size))
inner = model.model.language_model if m in ("images", "music") else model.model; layers = inner.layers; head = model.get_output_embeddings().weight; iw = torch.tensor(ids_w, device=dev); state = {}
def hook(l):
    def f(_, __, o):
        if l not in state["add"]: return None
        h = o[0] if isinstance(o, tuple) else o; h = h.clone(); h[:, state["from"]:] += state["add"][l][:, None].to(h.dtype); return (h, *o[1:]) if isinstance(o, tuple) else h
    return f
hs = [layers[i].register_forward_hook(hook(i + 1)) for i in range(len(layers))]; t0 = time.time()
for q, (p, msg, reply) in enumerate(items):
    f = OUT / f"{p}.npz"
    if f.exists(): continue
    pid = M.ids_chat(tok, msg) if m in ("images", "music") else encode_prompt(tok, render_chat(tok, m, msg, plan["system_prompt"])); rid = tok(reply, add_special_tokens=False)["input_ids"] if isinstance(reply, str) else list(reply); n = len(COND) + 1
    ids = torch.tensor([list(pid) + rid], device=dev).repeat(n, 1); state = {"add": {l: torch.tensor(v, dtype=torch.float32, device=dev) for l, v in adds(p).items()}, "from": len(pid) - 1}
    with torch.no_grad():
        o = model.model(input_ids=ids, use_cache=False).last_hidden_state[:, len(pid) - 1: -1]
        lp, pr = [], []
        for b in range(n):
            g = (o[b].to(head.dtype) @ head.T).float(); x = g[:, iw] - torch.logsumexp(g, -1, keepdim=True); lp.append(x.mean(0).cpu()); pr.append(x.exp().mean(0).cpu())
    lp, pr = torch.stack(lp).numpy(), torch.stack(pr).numpy(); assert np.isfinite(lp).all()
    np.savez(f, dlogp=(lp[1:] - lp[0]).astype(np.float32), p=pr.astype(np.float32), n=len(rid), cond=np.array(["none"] + COND))
    if dev == "mps": torch.mps.empty_cache()
    if q % 10 == 0: print(time.strftime("%T"), m, q, len(items), f"{time.time() - t0:.0f} s", flush=True)
print("COMPLETE", m, len(list(OUT.glob("*.npz"))), f"{time.time() - t0:.0f} s")
