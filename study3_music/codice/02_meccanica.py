"""2. Technical checks: weights read correctly; the intervention takes place where it should; at strength zero it changes nothing; it can be removed; the GPU at 16 bits agrees with the CPU at 32 bits.
Usage: 02_meccanica.py cpu | gpu [bf16]"""
import json, sys, time
import motore as M
import numpy as np, torch
BR = [1, 300, 900]; TESTI = ["Describe a typical weekday morning in a small town.", "Why does bread go stale?"]; f = M.ATT / "riferimento_cpu32.npz"
def letture(m, tok):
    est = M.estrattore(); au = [M.leggi_audio(m, tok, est, M.LOC / f"audio/{i:04d}.wav") for i in BR]; T, L = [], []
    for t in TESTI:
        o = m(input_ids=torch.tensor([M.ids_chat(tok, t)], device=m.device), output_hidden_states=True)
        T.append(torch.stack([h[0].float().mean(0) for h in o.hidden_states[1:]]).cpu().numpy()); L.append(o.logits[0, -1].float().cpu().numpy())
    return dict(V=np.stack([a for a, *_ in au]), U=np.stack([b for _, b, _ in au]), T=np.stack(T), L=np.stack(L))
if sys.argv[1] == "cpu":
    tok, m = M.carica("cpu", torch.bfloat16)                                # 32 bits one module at a time, so as not to take 16 GB
    for x in [x for x in m.modules() if not list(x.children()) and list(x.parameters(recurse=False))]:
        if x is m.lm_head: x.register_forward_pre_hook(lambda mod, a: (a[0].to(mod.weight.dtype),)); continue
        x.register_forward_pre_hook(lambda mod, a: (mod.to(torch.float32), tuple(y.float() if torch.is_tensor(y) and y.is_floating_point() else y for y in a))[1]); x.register_forward_hook(lambda mod, a, o: (mod.to(torch.bfloat16), None)[1])
    with torch.no_grad(): r = letture(m, tok)
    np.savez(f, **r); print({k: v.shape for k, v in r.items()}, r["V"].dtype); sys.exit()
out = {}; tok, m = M.carica(dtype=torch.bfloat16 if "bf16" in sys.argv else torch.float16); d = m.config.text_config.hidden_size; out["precisione"] = str(m.dtype)
from safetensors import safe_open                                           # every weight of the loaded model is that of the file
nomi = {"model.audio_tower.": "thinker.audio_tower.", "model.language_model.": "thinker.model.", "lm_head.": "thinker.lm_head."}; idx = json.load(open(M.PESI / "model.safetensors.index.json"))["weight_map"]; dif = 0; tot = 0; ap = {}
for n, p in m.named_parameters():
    k = next(n.replace(a, b, 1) for a, b in nomi.items() if n.startswith(a)); s = ap.setdefault(idx[k], safe_open(M.PESI / idx[k], "pt")); tot += 1; dif += not torch.equal(p.cpu(), s.get_tensor(k).to(p.dtype))
out["pesi controllati, diversi dal file"] = [tot, dif]; out["pesi del file non usati (parte che legge e scrive, senza visione)"] = sum(k.startswith("thinker.") and not k.startswith("thinker.visual") for k in idx) - tot
with torch.no_grad(): t0 = time.time(); g = letture(m, tok); out["secondi per 3 brani e 2 testi"] = round(time.time() - t0, 1)
if f.exists():
    c = np.load(f); cos = lambda a, b: (M.versore(a.astype(float)) * M.versore(b.astype(float))).sum(-1)
    out["coseno minimo con CPU a 32 bit"] = {k: {f"livello {l}": round(float(cos(g[k], c[k])[:, l - 1].min()), 5) for l in (*M.LIVELLI, 36)} for k in "VUT"}
    out["coseno della differenza fra due brani"] = {k: {l: round(float(cos(g[k][0] - g[k][1], c[k][0] - c[k][1])[l - 1]), 5) for l in M.LIVELLI} for k in "VU"}
    out["logit: correlazione con CPU, prima parola uguale"] = [[round(float(np.corrcoef(a, b)[0, 1]), 5), bool(a.argmax() == b.argmax())] for a, b in zip(g["L"], c["L"])]
ids = M.ids_chat(tok, TESTI[0]); x = torch.tensor([ids], device=m.device); rng = torch.Generator().manual_seed(1); v = torch.randn(d, generator=rng); v = (v / v.norm()).to(m.device); K = 40.
st = M.pil.Steerer(m); spec = lambda a: M.pil.BlockSpec({18: a}, torch.zeros(len(a), dtype=torch.bool, device=m.device))
@torch.no_grad()
def stati(sp=None):
    vis = {}; hs = [b.register_forward_hook(lambda _m, _i, o, l=l: vis.update({l: (o[0] if isinstance(o, tuple) else o)[0].float()})) for l, b in enumerate(M.pil.decoder_layers(m), 1)]
    st.begin_block(sp); m(input_ids=x); st.begin_block(None); [h.remove() for h in hs]; return torch.stack([vis[l] for l in range(1, 37)])   # attached after the intervention: they see what passes to the next block
b = stati(); z = stati(spec(torch.zeros(1, d, device=m.device))); s = stati(spec(K * v[None])); dopo = stati(); q = (s - b).abs().amax(-1)
out["intensità zero, scarto massimo"] = float((z - b).abs().max()); out["dopo la rimozione, scarto massimo"] = float((dopo - b).abs().max())
out["livelli prima del 18, e posizioni precedenti: scarto massimo"] = [float(q[:17].max()), float(q[:, :-1].max())]
out["livello 18, ultima posizione: spostamento chiesto e ottenuto lungo il vettore"] = [K, round(float((s[17, -1] - b[17, -1]) @ v), 3)]
t0 = time.time(); r0, _ = M.genera(m, tok, st, TESTI[0], 7, [None] * 3); r, _ = M.genera(m, tok, st, TESTI[0], 7, [None, (18, 0 * v), (18, K * v)])
out["generazione: intensità zero uguale a nessun intervento"] = r0[0]["testo"] == r[0]["testo"] == r[1]["testo"]; out["generazione: con intervento cambia"] = r[2]["testo"] != r[0]["testo"]; out["secondi per 6 risposte"] = round(time.time() - t0, 1); out["esempio"] = r0[0]
if m.device.type == "mps": out["GPU GiB"] = round(torch.mps.driver_allocated_memory() / 2**30, 1)
json.dump(out, open(M.CTRL / f"A_meccanica_{'bf16' if 'bf16' in sys.argv else 'f16'}.json", "w"), indent=1, ensure_ascii=False); print(json.dumps(out, indent=1, ensure_ascii=False))
