"""3. Activations. brani: mean over the audio tokens and last position after the question, 36 levels, for the 1,841 clips (one file per 200; it resumes from where it was).
testo: stories of Study 1, mean after the opening sentence. scala: mean norm of the residual stream in the replies without intervention, 16 development requests of Study 1.
Usage: 03_attivazioni.py brani | testo | scala [limit]"""
import json, sys, time
import motore as M
import numpy as np, torch
cosa = sys.argv[1]; lim = int(sys.argv[2]) if len(sys.argv) > 2 else None; PREC = getattr(torch, json.load(open(M.P / "controlli/precisione.json"))["precisione"]) if (M.P / "controlli/precisione.json").exists() else torch.float16
tok, m = M.carica(dtype=PREC, audio=cosa == "brani"); t0 = time.time()
if cosa == "brani":
    est = M.estrattore(); fs = sorted((M.LOC / "audio").glob("*.wav"))[:lim]
    for k in range(0, len(fs), 200):
        f = M.ATT / f"brani_{k // 200:02d}.npz"
        if f.exists(): continue
        t = time.time(); z = [M.leggi_audio(m, tok, est, p) for p in fs[k:k + 200]]
        np.savez(f, V=np.stack([a for a, _, _ in z]), U=np.stack([b for _, b, _ in z]), token=[n for *_, n in z], brano=[int(p.stem) for p in fs[k:k + 200]])
        print(time.strftime("%T"), f.name, f"{(time.time() - t) / len(z):.2f} s per brano, token {min(n for *_, n in z)}-{max(n for *_, n in z)}", f"GPU {torch.mps.driver_allocated_memory() / 2**30:.1f} GiB" if m.device.type == "mps" else "", flush=True)
        if m.device.type == "mps": torch.mps.empty_cache()
elif cosa == "testo":
    r_ = M.read_jsonl(M.ROOT / "materials/awe_bank/pairs.jsonl")[:lim]
    A = np.stack([[M.pil.narrative_activations(m, tok, r[k], r["scene"])["post"][1:] for k in ("awe_text", "neutral_text")] for r in r_]); np.savez(M.ATT / "testo.npz", X=A.astype("float32"), coppia=[r["pair_id"] for r in r_]); print("narrazioni", A.shape)
else:
    st = M.pil.Steerer(m); r = {l: [] for l in M.LIVELLI}; txt = []
    for p in [x for x in M.read_jsonl(M.PILOT / "instruments/calibration_prompts_v2.jsonl") if x["split"] == "development"][:lim]:
        o, s = M.genera(m, tok, st, p["text"], M.stable_int(M.SEME, p["prompt_id"]) % 2**31, [None]); [r[l].append(s[l]["mean_resid_norm"][0]) for l in r]; txt.append(o[0] | {"richiesta": p["text"]})
    json.dump(dict(norma={l: float(np.mean(v)) for l, v in r.items()}, per_richiesta=r, risposte=txt), open(M.CTRL / "scala.json", "w"), indent=1, ensure_ascii=False); print({l: round(float(np.mean(v)), 1) for l, v in r.items()}, txt[0]["testo"][:300])
print("COMPLETO", cosa, round(time.time() - t0), "s")
