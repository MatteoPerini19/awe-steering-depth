"""2. Check A: the intervention takes place where it should, at strength zero it changes nothing, it can be removed, and the GPU agrees with the CPU at 32 bits. Usage: 02_meccanica.py cpu | gpu"""
import sys, json, time
import motore as M
import numpy as np, torch
IMG = [M.LOC / "corpus/van_elk/AWE01_f1.png", M.LOC / "corpus/vce_coppie/VCE_00123_a.png"]
TESTI = ["Describe a typical weekday morning in a small town.", "Why does bread go stale?"]
f = M.ATT / "riferimento_cpu32.npz"
def letture(m, tok):
    proc = M.processore(); im = [M.leggi_immagine(m, tok, proc, p) for p in IMG]
    T, L = [], []
    for t in TESTI:
        o = m(torch.tensor([M.ids_chat(tok, t)], device=m.device), output_hidden_states=True)
        T.append(torch.stack([h[0].float().mean(0) for h in o.hidden_states[1:]]).cpu().numpy()); L.append(o.logits[0, -1].float().cpu().numpy())
    return dict(V=np.stack([a for a, *_ in im]), U=np.stack([b for _, b, _ in im]), T=np.stack(T), L=np.stack(L))
if sys.argv[1] == "cpu":
    tok, m = M.carica("cpu", torch.bfloat16)
    # 32 bits one block at a time, so as not to take 17 GB: each leaf module is converted before use and goes back to 16 bits afterwards
    foglie = [x for x in m.modules() if not list(x.children()) and list(x.parameters(recurse=False))]
    sale = lambda mod, a: mod.to(torch.float32) and None
    def scende(mod, a, o): mod.to(torch.bfloat16)
    legato = m.lm_head.weight is m.model.language_model.embed_tokens.weight
    m.to(torch.float32) if "tutto" in sys.argv else [(x.register_forward_pre_hook(lambda mod, a: (mod.to(torch.float32), tuple(y.float() if torch.is_tensor(y) and y.is_floating_point() else y for y in a))[1]), x.register_forward_hook(lambda mod, a, o: (mod.to(torch.bfloat16), None)[1])) for x in foglie if x is not m.lm_head]
    if "tutto" not in sys.argv: m.lm_head.register_forward_pre_hook(lambda mod, a: (a[0].to(mod.weight.dtype),))
    with torch.no_grad(): r = letture(m, tok)
    np.savez(f, **r); print({k: v.shape for k, v in r.items()}, r["V"].dtype); sys.exit()
out = {}
tok, m = M.carica(); d = m.config.text_config.hidden_size
with torch.no_grad(): g = letture(m, tok)
if f.exists():
    c = np.load(f)
    cos = lambda a, b: (M.versore(a.astype(float)) * M.versore(b.astype(float))).sum(-1)
    out["coseno minimo con CPU a 32 bit"] = {k: {f"livello {l}": round(float(cos(g[k], c[k])[:, l - 1].min()), 5) for l in (*M.LIVELLI, 36)} for k in "VUT"}
    out["coseno minimo con CPU, livelli 4-36, token visivi"] = round(float(cos(g["V"], c["V"])[:, 3:].min()), 5)
    # the difference between the two images is what matters for a direction
    out["coseno della differenza fra le due immagini"] = {l: round(float(cos(g["V"][0] - g["V"][1], c["V"][0] - c["V"][1])[l - 1]), 5) for l in M.LIVELLI}
    out["logit: correlazione con CPU, prima parola uguale"] = [[round(float(np.corrcoef(a, b)[0, 1]), 5), bool(a.argmax() == b.argmax())] for a, b in zip(g["L"], c["L"])]
ids = M.ids_chat(tok, TESTI[0]); x = torch.tensor([ids], device=m.device)
rng = torch.Generator().manual_seed(1); v = torch.randn(d, generator=rng); v = (v / v.norm()).to(m.device)
@torch.no_grad()
def stati(xx=x): return torch.stack([h.float() for h in m(xx, output_hidden_states=True).hidden_states])
m.model.rope_deltas = None
b = stati()
with M.Ultimo(m, 18, torch.zeros(1, d, device=m.device)): z = stati()
visto = {}
with M.Ultimo(m, 18, 20 * v[None]):                                         # the reading is attached after the intervention: it sees what passes to block 19
    k = m.model.language_model.layers[17].register_forward_hook(lambda _m, _i, o: visto.update(h=(o[0] if isinstance(o, tuple) else o).float())); s = stati(); k.remove()
dopo = stati()
q = (s - b)[:, 0].abs().amax(-1)                                            # [levels+1, positions]
out["intensità zero, scarto massimo"] = float((z - b).abs().max()); out["dopo la rimozione, scarto massimo"] = float((dopo - b).abs().max())
out["livelli prima del 18 e posizioni precedenti, scarto massimo"] = [float(q[:18].max()), float(q[:, :-1].max())]
out["al livello 18, ultima posizione: spostamento chiesto 20, ottenuto lungo il vettore"] = float((visto["h"][0, -1] - b[18, 0, -1]) @ v)
out["al livello 18, altre posizioni: scarto massimo"] = float((visto["h"][0, :-1] - b[18, 0, :-1]).abs().max())
M.leggi_immagine(m, tok, M.processore(), IMG[0]); out["testo dopo un'immagine, scarto massimo"] = float((stati() - b).abs().max())
# the fast path with the cache agrees with the full one
add = torch.stack([0 * v, 20 * v])
r = M.ultimi_logit(m, ids, [(18, add)])[0]
with torch.no_grad(), M.Ultimo(m, 18, add): p = m(x.repeat(2, 1)).logits[:, -1].float()
out["percorso rapido contro completo: scarto massimo dei logit, e quanto pesa l'intervento"] = [float((r - p).abs().max()), float((p[1] - p[0]).abs().max())]
# generation: strength zero equal to the row without intervention, word for word
st = M.pil.Steerer(m); nul = torch.zeros(3, d, device=m.device); nul[2] = 20 * v; t0 = time.time()
gg = M.pil.generate_block(m, tok, st, ids, 3, M.pil.BlockSpec({18: nul}, torch.zeros(3, dtype=torch.bool, device=m.device)), M.SAMPLING, 7, 80)["rows"]
g0 = M.pil.generate_block(m, tok, st, ids, 3, None, M.SAMPLING, 7, 80)["rows"]; st.close()
out["generazione: intensità zero uguale a nessun intervento"] = gg[0]["token_ids"] == gg[1]["token_ids"] == g0[0]["token_ids"]
out["generazione: con intervento cambia"] = gg[2]["token_ids"] != gg[0]["token_ids"]; out["esempio"] = g0[0]["text"][:300]
out["secondi"] = round(time.time() - t0, 1); out["precisione"] = str(m.dtype)
if m.device.type == "mps": out["GPU GiB"] = round(torch.mps.driver_allocated_memory() / 2**30, 1)
json.dump(out, open((M.ATT if "PESI_PROVA" in M.os.environ else M.P2 / "controlli") / "A_meccanica.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
