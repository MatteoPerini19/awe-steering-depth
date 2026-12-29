"""3. Activations. For each image: mean over the visual tokens and last position, at all 36 levels. For each story of Study 1: mean after the opening sentence.
Usage: 03_attivazioni.py costruzione | testo | esterne   (images of the direction | stories | external images). It resumes from where it was: one file per 100 images."""
import sys, time
import motore as M
import numpy as np, torch
CART = dict(costruzione=["van_elk", "vce_coppie", "foto_coppie", "bogaert"], esterne=["oasis_prova", "foto_prova", "laigai_prova", "vce_prova", "ginevra"])
parte = sys.argv[1]; limite = int(sys.argv[2]) if len(sys.argv) > 2 else None
if parte == "esterne": assert (M.P2 / "controlli/configurazione.json").exists(), "manca controlli/configurazione.json"
tok, m = M.carica()
if parte == "testo":
    righe = M.read_jsonl(M.ROOT / "materials/awe_bank/pairs.jsonl")[:limite]
    A = np.stack([[M.pil.narrative_activations(m, tok, r[k], r["scene"])["post"][1:] for k in ("awe_text", "neutral_text")] for r in righe])
    np.savez(M.ATT / "testo.npz", X=A.astype("float32"), coppia=[r["pair_id"] for r in righe], famiglia=[r["family_id"] for r in righe])
    print("narrazioni", A.shape); sys.exit()
proc = M.processore()
for c in CART[parte]:
    fs = sorted((M.LOC / "corpus" / c).glob("*.png"))[:limite]
    for k in range(0, len(fs), 100):
        f = M.ATT / f"{c}_{k // 100:02d}.npz"
        if f.exists(): continue
        t = time.time(); z = [M.leggi_immagine(m, tok, proc, p) for p in fs[k:k + 100]]
        np.savez(f, V=np.stack([a for a, _, _ in z]), U=np.stack([b for _, b, _ in z]), token=[n for *_, n in z], nome=[p.name for p in fs[k:k + 100]])
        print(time.strftime("%T"), f.name, f"{(time.time() - t) / len(z):.2f} s per immagine", f"token {min(n for *_, n in z)}-{max(n for *_, n in z)}", f"GPU {torch.mps.driver_allocated_memory() / 2**30:.1f} GiB" if m.device.type == "mps" else "", flush=True)
        if m.device.type == "mps": torch.mps.empty_cache()
