"""03b. Direct reading of the directions of Qwen2.5-Omni-3B (layer 24): awe, joy, calm and fear from music, awe from narratives. CPU only.

Same words, sets and scores as 02_lens.py and 03_lens_images.py. The activations and the way each direction is built come from study3_music/codice/04_vettori.py:
mean of the 100 clips of an emotion minus the mean of all the other clips, at the last position after the question "How does this music make you feel?".
p values: the same direction recomputed from 100 clips drawn at random, or with a random sign for each narrative pair (5,000 draws). Intervals: resampling of the
recordings from which the clips were cut, or of narrative families (2,000 draws).
Writes results/lens_music.npz and results/lens_music.json. Usage: python -B 03b_lens_music.py"""
import csv, glob, json
from pathlib import Path
import numpy as np
from safetensors import safe_open
H = Path(__file__).resolve().parents[1]; MUS = H.parent / "study3_music"; ATT = MUS / "locale.nosync/attivazioni"; rng = np.random.default_rng(20261229); LV = 23; NF, NB = 5000, 2000
EMO = {"awe_music": "awe", "joy_music": "gioia", "calm_music": "calma", "fear_music": "paura"}; V0 = np.load(ATT / "vettori.npz")
z_ = [np.load(f) for f in sorted(glob.glob(str(ATT / "brani_[0-9][0-9].npz")))]; clip = np.concatenate([q["brano"] for q in z_]); A = np.concatenate([q["U"][:, LV] for q in z_]).astype(np.float32); del z_
info = {int(r["brano"] if "brano" in r else next(iter(r.values()))): r for r in csv.DictReader(open(MUS / "locale.nosync/brani.csv", encoding="utf-8"))}; assert len(clip) == 1841 == len(set(clip.tolist()))
group = np.array([info[int(i)]["gruppo"] for i in clip]); src, inv = np.unique([info[int(i)]["fonte"] for i in clip], return_inverse=True); MK = {e: (group == g).astype(np.float32) for e, g in EMO.items()}; assert all(x.sum() == 100 for x in MK.values())
t = np.load(ATT / "testo.npz"); part = json.load(open(H.parent / "generation/configs/partitions_awe_v2.json"))["pair_partition"]
es = np.array([part[c] == "extraction" for c in t["coppia"]]); DT = (t["X"][:, 0, LV].astype(np.float32) - t["X"][:, 1, LV])[es]; FAM = {r["pair_id"]: r["family_id"] for r in map(json.loads, open(H.parent / "materials/awe_bank/pairs.jsonl"))}; fam = np.array([FAM[c] for c in t["coppia"]])[es]
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True); z = lambda x: (x - x.mean(-1, keepdims=True)) / x.std(-1, keepdims=True)
W = [r for r in csv.DictReader(open(H / "data/words.csv")) if r["qwen_id"]]; words = [r["word"] for r in W]; at = {w: i for i, w in enumerate(words)}; ids = [int(r["qwen_id"]) for r in W]
P = MUS / "locale.nosync/pesi/Qwen2.5-Omni-3B"; ix = json.load(open(P / "model.safetensors.index.json"))["weight_map"]
def get(k):
    with safe_open(str(P / ix[k]), "pt") as f: return f.get_tensor(k).float()
M = (get("thinker.lm_head.weight")[ids] * get("thinker.model.norm.weight")).numpy().astype(np.float32)
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(P, local_files_only=True); assert all(tok.decode([i]) == " " + w for i, w in zip(ids, words))      # the word list of Qwen3 holds for this tokenizer
SETS = {k: [at[w] for w in v["rule"] if w in at] for k, v in json.load(open(H / "data/word_sets.json")).items()}; NAMES = [at[w] for w in ("calm", "fear", "joyful", "calmness", "scary", "peaceful") if w in at]
KEY = sorted(set(sum((SETS[k] for k in ("depth", "shallow", "awe", "joy", "amusement", "curiosity")), []) + NAMES))
def mdiff(w): return (w @ A) / w.sum(1, keepdims=True)
f = np.unique(fam); S1 = np.stack([DT[fam == g].sum(0) for g in f])
def draws(d, k, mode):
    """k unit directions: labels assigned at random (mode 'perm') or materials resampled (mode 'boot')."""
    if d == "awe_text":
        if mode == "perm": return unit(rng.choice([-1, 1], (k, len(DT))).astype(np.float32) @ DT)
        return unit(rng.multinomial(len(f), np.full(len(f), 1 / len(f)), k).astype(np.float32) @ S1)
    if mode == "perm":
        w = np.zeros((k, len(A)), np.float32)
        for q in range(k): w[q, rng.permutation(len(A))[:100]] = 1
        return unit(mdiff(w) - mdiff(1 - w))
    c = rng.multinomial(len(src), np.full(len(src), 1 / len(src)), k).astype(np.float32)[:, inv]; return unit(mdiff(c * MK[d]) - mdiff(c * (1 - MK[d])))
point = {**{e: V0[f"U_{g}"][LV] for e, g in EMO.items()}, "awe_text": V0["testo"][LV]}
for e in EMO: assert np.allclose(unit(mdiff(MK[e][None]) - mdiff(1 - MK[e][None]))[0], point[e], atol=1e-3), e
assert np.allclose(unit(DT.mean(0)), point["awe_text"], atol=1e-3)
def means(V): S = z(V.astype(np.float32) @ M.T); return {k: S[:, i].mean(1) for k, i in SETS.items()}, S
out, S0, BS = {"n_words": len(words), "n_clips": len(A), "n_recordings": len(src), "directions": {}}, {}, {}
ci = lambda b, d=2: [round(float(x), d) for x in np.quantile(b, [.025, .975])]
for e, v in point.items():
    obs, S = means(v[None]); S0[e] = S[0]; n1, n2, b1, bk = [], [], [], []
    for q in range(0, NF, 500): a, b = means(draws(e, 500, "perm")); n1.append(a); n2.append(b[:, KEY])
    for q in range(0, NB, 500): a, b = means(draws(e, 500, "boot")); b1.append(a); bk.append(b[:, KEY])
    n2, bk = np.concatenate(n2), np.concatenate(bk); BS[e] = {k: np.concatenate([b[k] for b in b1]) for k in SETS}; r = {"sets": {}, "words": {}, "top40": [words[i] for i in np.argsort(-S[0])[:40]], "bottom20": [words[i] for i in np.argsort(S[0])[:20]]}
    for k in SETS: nul = np.concatenate([a[k] for a in n1]); r["sets"][k] = {"mean_z": round(float(obs[k][0]), 2), "ci": ci(BS[e][k]), "p_perm": float((1 + (nul >= obs[k][0]).sum()) / (1 + NF)), "null_sd": round(float(nul.std()), 2)}
    for j, i in enumerate(KEY): r["words"][words[i]] = {"z": round(float(S[0][i]), 2), "rank": int((S[0] > S[0][i]).sum()) + 1, "p_perm": float((1 + (n2[:, j] >= S[0][i]).sum()) / (1 + NF)), "ci": ci(bk[:, j]), "null90": [round(float(x), 2) for x in np.quantile(n2[:, j], [.05, .95])]}
    out["directions"][e] = r
out["contrasts"] = {f"awe_music - {o}": {k: {"diff": round(float(S0["awe_music"][SETS[k]].mean() - S0[o][SETS[k]].mean()), 2), "ci": ci(BS["awe_music"][k] - BS[o][k])} for k in ("depth", "shallow", "intensifier", "large", "awe")} for o in point if o != "awe_music"}
KW = [at[w] for w in ("awe", "profound", "profoundly", "deep", "deeply")]; tx = S0["awe_text"]; top = lambda s, k=10: np.argsort(-np.minimum(s, tx))[:k]; hits = lambda s: len(set(top(s).tolist()) & set(KW)); rr = lambda s: (s @ tx) / len(tx)
def shared(e):
    r_, h_, b_ = [], [], []
    for _ in range(NF // 500): x = z(draws(e, 500, "perm") @ M.T); r_.append(rr(x)); h_ += [hits(s) for s in x]
    for _ in range(NB // 500): x, y = z(draws(e, 500, "boot") @ M.T), z(draws("awe_text", 500, "boot") @ M.T); b_.append((x * y).mean(1))
    r_, h_, s = np.concatenate(r_), np.array(h_), S0[e]; low = np.minimum(s, tx)
    return {"cosine of the two directions": round(float(point[e] @ point["awe_text"]), 5), "r over words": round(float(rr(s)), 5), "ci": ci(np.concatenate(b_), 5), "p_perm": float((1 + (abs(r_) >= abs(rr(s))).sum()) / (1 + NF)), "top 25 by the lower score": [words[i] for i in top(s, 25)],
            "rank by the lower score": {words[i]: int((low > low[i]).sum()) + 1 for i in KW}, "of the five words, in the first ten": hits(s), "p_perm of that number": float((1 + (h_ >= hits(s)).sum()) / (1 + NF)), "null distribution of that number": np.bincount(h_, minlength=6).tolist()}
out["shared_with_awe_narratives"] = {e: shared(e) for e in EMO}
np.savez(H / "results/lens_music.npz", words=np.array(words), **S0); json.dump(out, open(H / "results/lens_music.json", "w"), indent=1)
for e, r in out["directions"].items(): print(f"\n== {e}\n  ", {k: (v["mean_z"], v["ci"], round(v["p_perm"], 4)) for k, v in r["sets"].items()}, "\n  ", {w: (v["z"], v["rank"], round(v["p_perm"], 3)) for w, v in r["words"].items()}, "\n   top:", ", ".join(r["top40"][:30]))
print("\n", json.dumps(out["contrasts"])); print(json.dumps(out["shared_with_awe_narratives"]))
