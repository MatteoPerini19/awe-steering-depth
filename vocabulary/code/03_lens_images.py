"""03. Direct reading of the directions of Qwen3-VL-4B-Instruct (layer 24): awe from images, awe from narratives, amusement from images. CPU only.

Same words, sets and scores as 02_lens.py. The activations and the way each direction is built come from study2_images/step2/codice/04_vettori.py.
p values: the same direction recomputed after shuffling the labels of the images inside each collection (paired collections: random signs), or with a random
sign for each narrative pair (5,000 draws). Intervals: resampling of images inside each collection, or of narrative families (2,000 draws).
Writes results/lens_images.npz and results/lens_images.json. Usage: python -B 03_lens_images.py"""
import csv, json
from pathlib import Path
import numpy as np
from safetensors import safe_open
import norms as NM
H = Path(__file__).resolve().parents[1]; VIS = H.parent / "study2_images"; P2 = VIS / "step2"; rng = np.random.default_rng(20261228); LV = 23; NF, NB = 5000, 2000
G = {"__file__": str(P2 / "codice/04_vettori.py"), "__name__": "vettori"}; exec(compile((P2 / "codice/04_vettori.py").read_text().rsplit("\nmain()", 1)[0], "04_vettori.py", "exec"), G)
R, AWE, CART, ATT = (G[k] for k in ("R", "AWE", "CART", "ATT")); POS = "van Elk, positivo - neutro"; V0 = np.load(ATT / "vettori.npz")
U = {}
for n, d in R.carica().items():
    a = G["attivazioni"](CART.get(n, "van_elk"), "V"); A, B, app = G["unita"](d, np.stack([a[i] for i in d.immagine])); U[n] = (A[:, LV].astype(np.float32), B[:, LV].astype(np.float32), app)
t = np.load(ATT / "testo.npz"); part = json.load(open(VIS.parent / "generation/configs/partitions_awe_v2.json"))["pair_partition"]
es = np.array([part[c] == "extraction" for c in t["coppia"]]); DT = (t["X"][:, 0, LV] - t["X"][:, 1, LV])[es].astype(np.float32); fam = t["famiglia"][es]
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True); z = lambda x: (x - x.mean(-1, keepdims=True)) / x.std(-1, keepdims=True)
W = [r for r in csv.DictReader(open(H / "data/words.csv")) if r["qwen_id"]]; words = [r["word"] for r in W]; at = {w: i for i, w in enumerate(words)}; ids = [int(r["qwen_id"]) for r in W]
P = VIS / "locale.nosync/pesi/Qwen3-VL-4B-Instruct"; ix = json.load(open(P / "model.safetensors.index.json"))["weight_map"]
def get(k):
    with safe_open(str(P / ix[k]), "pt") as f: return f.get_tensor(k).float()
M = (get("model.language_model.embed_tokens.weight")[ids] * get("model.language_model.norm.weight")).numpy().astype(np.float32)
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(P); assert all(tok.decode([i]) == " " + w for i, w in list(zip(ids, words))[::50])
SETS = {k: [at[w] for w in v["rule"] if w in at] for k, v in json.load(open(H / "data/word_sets.json")).items()}; KEY = sorted(set(sum((SETS[k] for k in ("depth", "shallow", "awe", "joy", "amusement", "curiosity")), [])))
T, Q = NM.table(W), NM.basis(W, np.linalg.norm(M, axis=1)); COMP = ("depth", "shallow", "intensifier", "large")
def wmeans(n, k, mode):
    """k draws of the mean difference of a collection: labels shuffled (mode 'perm') or units resampled (mode 'boot')."""
    A, B, paired = U[n]; na, nb = len(A), len(B)
    if mode == "perm":
        if paired: return rng.choice([-1, 1], (k, na)).astype(np.float32) @ (A - B) / na
        T = np.concatenate([A, B]); w = np.full((k, na + nb), -1 / nb, np.float32)
        for q in range(k): w[q, rng.permutation(na + nb)[:na]] = 1 / na
        return w @ T
    ca = rng.multinomial(na, np.full(na, 1 / na), k).astype(np.float32) / na; cb = ca if paired else rng.multinomial(nb, np.full(nb, 1 / nb), k).astype(np.float32) / nb
    return ca @ A - cb @ B
f = np.unique(fam); S1 = np.stack([DT[fam == g].sum(0) for g in f]); cnt = np.array([(fam == g).sum() for g in f])
def draws(d, k, mode):
    if d == "awe_images": return unit(np.mean([unit(wmeans(n, k, mode)) for n in AWE], 0))
    if d == "amusement_images": return unit(wmeans(POS, k, mode))
    if mode == "perm": return unit(rng.choice([-1, 1], (k, len(DT))).astype(np.float32) @ DT)
    return unit(rng.multinomial(len(f), np.full(len(f), 1 / len(f)), k).astype(np.float32) @ S1)
point = {"awe_images": V0["awe"][LV], "awe_text": V0["testo"][LV], "amusement_images": V0["positiva"][LV], "awe_images_vanelk": V0["vanelk"][LV], "awe_images_other3": V0["altre3"][LV]}
chk = unit(np.mean([unit(U[n][0].mean(0) - U[n][1].mean(0)) for n in AWE], 0)); assert np.allclose(chk, point["awe_images"], atol=1e-3)
def means(V): S = z(V.astype(np.float32) @ M.T); return {k: S[:, i].mean(1) for k, i in SETS.items()}, S
out, S0, BS, BR = {"n_words": len(words), "n_images": {n: [len(U[n][0]), len(U[n][1])] for n in [*AWE, POS]}, "directions": {}}, {}, {}, {}
for e, v in point.items():
    obs, S = means(v[None]); S0[e] = S[0]; r = {"sets": {k: {"mean_z": round(float(obs[k][0]), 2)} for k in SETS}, "words": {words[i]: {"z": round(float(S[0][i]), 2), "rank": int((S[0] > S[0][i]).sum()) + 1} for i in KEY}, "top40": [words[i] for i in np.argsort(-S[0])[:40]]}
    if e in ("awe_images", "awe_text", "amusement_images"):
        n1, n2 = [], []; nr = {n: [] for n in T}; na = {k: [] for k in COMP}; br = {n: [] for n in T}; ba = {k: [] for k in COMP}; ob_r, ob_a = NM.correlations(S, T), NM.adjusted(S, Q)
        for q in range(0, NF, 500): a, b = means(draws(e, 500, "perm")); n1.append(a); n2.append(b[:, KEY]); [nr[n].append(x) for n, x in NM.correlations(b, T).items()]; ax = NM.adjusted(b, Q); [na[k].append(ax[:, SETS[k]].mean(1)) for k in COMP]
        b1, bk = [], []
        for _ in range(NB // 500): a, b = means(draws(e, 500, "boot")); b1.append(a); bk.append(b[:, KEY]); [br[n].append(x) for n, x in NM.correlations(b, T).items()]; ax = NM.adjusted(b, Q); [ba[k].append(ax[:, SETS[k]].mean(1)) for k in COMP]
        BR[e] = {n: np.concatenate(x) for n, x in br.items()}; ci = lambda b, d=2: [round(float(x), d) for x in np.quantile(b, [.025, .975])]
        r["norms"] = {n: {"r": round(float(ob_r[n][0]), 5), "ci": ci(BR[e][n], 5), "p_perm": float((1 + (abs(np.concatenate(nr[n])) >= abs(ob_r[n][0])).sum()) / (1 + NF))} for n in T}
        r["adjusted"] = {k: {"mean_z": round(float(ob_a[0, SETS[k]].mean()), 2), "ci": ci(np.concatenate(ba[k])), "p_perm": float((1 + (np.concatenate(na[k]) >= ob_a[0, SETS[k]].mean()).sum()) / (1 + NF))} for k in COMP}
        n2 = np.concatenate(n2); BS[e] = {k: np.concatenate([b[k] for b in b1]) for k in SETS}
        for k in SETS: nul = np.concatenate([a[k] for a in n1]); r["sets"][k] |= {"ci": [round(float(x), 2) for x in np.quantile(BS[e][k], [.025, .975])], "p_perm": float((1 + (nul >= obs[k][0]).sum()) / (1 + NF)), "null_sd": round(float(nul.std()), 2)}
        bk = np.concatenate(bk)
        for j, i in enumerate(KEY): r["words"][words[i]] |= {"p_perm": float((1 + (n2[:, j] >= S[0][i]).sum()) / (1 + NF)), "ci": ci(bk[:, j]), "null90": [round(float(x), 2) for x in np.quantile(n2[:, j], [.05, .95])]}
    out["directions"][e] = r
out["contrasts"] = {f"awe_images - {o}": {k: {"diff": round(float(S0["awe_images"][SETS[k]].mean() - S0[o][SETS[k]].mean()), 2), "ci": [round(float(x), 2) for x in np.quantile(BS["awe_images"][k] - BS[o][k], [.025, .975])]} for k in ("depth", "shallow", "intensifier", "large", "awe")} for o in ("amusement_images", "awe_text")}
out["norms_awe_images_minus"] = {o: {n: {"diff": round(out["directions"]["awe_images"]["norms"][n]["r"] - out["directions"][o]["norms"][n]["r"], 5), "ci": [round(float(x), 5) for x in np.quantile(BR["awe_images"][n] - BR[o][n], [.025, .975])]} for n in T} for o in ("awe_text", "amusement_images")}; out["words_with_norm"] = {n: len(i) for n, (i, _) in T.items()}
g = lambda e, ws: float(np.mean([S0[e][at[w]] for w in ws])); out["alternatives"] = {e: {"deeply, profoundly": round(g(e, ["deeply", "profoundly"]), 2), "other intensifiers": round(float(S0[e][SETS["intensifier"]].mean()), 2), "deep, profound": round(g(e, ["deep", "profound"]), 2), "large adjectives": round(float(S0[e][SETS["large"]].mean()), 2), "deep - shallow": round(g(e, ["deep"]) - g(e, ["shallow"]), 2), "profound - superficial": round(g(e, ["profound"]) - g(e, ["superficial"]), 2)} for e in S0}
# what a direction from images shares with the awe direction from narratives: correlation of the scores over the words, and the words ranked by the lower of the two scores
KW = [at[w] for w in ("awe", "profound", "profoundly", "deep", "deeply")]; tx = S0["awe_text"]; top = lambda s, k=10: np.argsort(-np.minimum(s, tx))[:k]; hits = lambda s: len(set(top(s).tolist()) & set(KW)); rr = lambda s: (s @ tx) / len(tx)
def shared(e):
    r_, h_, b_ = [], [], []
    for _ in range(NF // 500): x = z(draws(e, 500, "perm").astype(np.float32) @ M.T); r_.append(rr(x)); h_ += [hits(s) for s in x]
    for _ in range(NB // 500): x, y = z(draws(e, 500, "boot").astype(np.float32) @ M.T), z(draws("awe_text", 500, "boot").astype(np.float32) @ M.T); b_.append((x * y).mean(1))
    r_, h_, s = np.concatenate(r_), np.array(h_), S0[e]; low = np.minimum(s, tx)
    return {"cosine of the two directions": round(float(point[e] @ point["awe_text"]), 5), "r over words": round(float(rr(s)), 5), "ci": [round(float(x), 5) for x in np.quantile(np.concatenate(b_), [.025, .975])], "p_perm": float((1 + (abs(r_) >= abs(rr(s))).sum()) / (1 + NF)),
            "top 25 by the lower score": [words[i] for i in top(s, 25)], "rank by the lower score": {words[i]: int((low > low[i]).sum()) + 1 for i in KW}, "of the five words, in the first ten": hits(s), "p_perm of that number": float((1 + (h_ >= hits(s)).sum()) / (1 + NF)), "null distribution of that number": np.bincount(h_, minlength=6).tolist()}
out["shared_with_awe_narratives"] = {e: shared(e) for e in ("awe_images", "amusement_images")}; print("SHARED", json.dumps(out["shared_with_awe_narratives"], indent=1))
np.savez(H / "results/lens_images.npz", words=np.array(words), **S0); json.dump(out, open(H / "results/lens_images.json", "w"), indent=1)
for e, r in out["directions"].items(): print(f"\n== {e}\n  ", {k: (v["mean_z"], v.get("ci"), round(v.get("p_perm", 9), 4)) for k, v in r["sets"].items()}, "\n  ", {w: (v["z"], v["rank"], round(v.get("p_perm", 9), 3)) for w, v in r["words"].items()}, "\n   top:", ", ".join(r["top40"][:26]))
print("\n", json.dumps(out["contrasts"]), "\n", json.dumps(out["alternatives"]))
for e, r in out["directions"].items():
    if "norms" in r: print(e, "NORMS", {n: (v["r"], v["ci"], round(v["p_perm"], 4)) for n, v in r["norms"].items()}, "\n    ADJUSTED", {k: (v["mean_z"], v["ci"], round(v["p_perm"], 4)) for k, v in r["adjusted"].items()})
print("NORMS awe images minus", json.dumps(out["norms_awe_images_minus"]))
