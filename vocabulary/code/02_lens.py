"""02. Direct reading of the emotion directions through the output matrix (logit lens), Qwen3-4B and SmolLM3-3B. CPU only, from the saved activations.

Score of a word w on a direction v at layer l:  s = u_w . (g * v), with u_w the row of the output matrix (tied to the embeddings) and g the scale of the
final normalization; standardized over the word universe of 01_words.py. In SmolLM3-3B, steered at two layers, the score is the mean of the two layers.
p values: the same direction recomputed with a random sign for each narrative pair (10,000 draws). Intervals: resampling of narrative families (2,000 draws).
Writes results/lens_<model>.npz (scores of every word), results/lens_<model>.json. Usage: python -B 02_lens.py qwen3_4b|smollm3_3b"""
import csv, json, re, sys
from pathlib import Path
import numpy as np, torch
from safetensors import safe_open
import norms as NM
H = Path(__file__).resolve().parents[1]; REP = H.parent / "generation"; m = sys.argv[1]; rng = np.random.default_rng(20261228)
LAYERS = {"qwen3_4b": [24], "smollm3_3b": [16, 17]}[m]; COL = {"qwen3_4b": "qwen_id", "smollm3_3b": "smol_id"}[m]; NF, NB = 10000, 2000
BANK = {"awe": "awe_v2", "joy": "joy", "amusement": "amusement", "curiosity": "interest_curiosity"}
W = [r for r in csv.DictReader(open(H / "data/words.csv")) if r[COL]]; words = [r["word"] for r in W]; at = {w: i for i, w in enumerate(words)}; ids = [int(r[COL]) for r in W]
SETS = {k: [at[w] for w in v["rule"] if w in at] for k, v in json.load(open(H / "data/word_sets.json")).items()}
P = Path(json.load(open(REP / f"models/{m}/model_manifest.json"))["local_path"]); ix = json.load(open(P / "model.safetensors.index.json"))["weight_map"]
def get(k):
    with safe_open(str(P / ix[k]), "pt") as f: return f.get_slice(k)[:] if "norm" in k else f.get_tensor(k)
U = (get("model.embed_tokens.weight")[ids].float() * get("model.norm.weight").float()).numpy().astype(np.float32)   # words x d, scaled
Ucos = U / np.linalg.norm(U, axis=1, keepdims=True); norm = np.linalg.norm(U, axis=1)
T, Q = NM.table(W), NM.basis(W, norm); COMP = ("depth", "shallow", "intensifier", "large")
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True); z = lambda x: (x - x.mean(-1, keepdims=True)) / x.std(-1, keepdims=True)

def differences(e):
    """Pair differences (emotional - ordinary narrative) of the extraction pairs: n x layers x d; with families and texts."""
    b = BANK[e]; d = np.load(REP / f"models/{m}/activations.nosync/{b}.npz", allow_pickle=False); c, p = d["condition"], d["pair_id"]
    src = H.parent / "materials/awe_bank/pairs.jsonl" if e == "awe" else next((REP / "materials").glob(f"*/{b}.jsonl")); T = {r["pair_id"]: r for r in map(json.loads, open(src))}
    part = json.load(open(REP / "configs/partitions_awe_v2.json"))["pair_partition"] if e == "awe" else {k: r["split"] for k, r in T.items()}
    pid = sorted(k for k in set(p.tolist()) if part[k] == "extraction"); ti, ni = {k: i for i, (k, x) in enumerate(zip(p, c)) if x == "target"}, {k: i for i, (k, x) in enumerate(zip(p, c)) if x == "neutral"}
    X = d["post"]; D = X[[ti[k] for k in pid]] - X[[ni[k] for k in pid]]
    v = unit(D.mean(0)[1:]); s = np.load(REP / f"models/{m}/vectors/{b}__post__meandiff.npy")[1:]; assert np.allclose(v, s, atol=1e-4), e        # the direction used for steering
    pole = re.compile(r"\b(deep\w*|depths?|profound\w*|profundit\w*|shallow\w*|superficial\w*)\b", re.I); k = "awe_text" if e == "awe" else "emotion_text"
    has = np.array([bool(pole.search(T[q][k]) or pole.search(T[q]["neutral_text"])) for q in pid]); return D, np.array([T[q]["family_id"] for q in pid]), has

DIF = {e: differences(e) for e in BANK}
def score(V, M=U):
    """V: draws x layers x d (unit) -> standardized scores, mean over the steered layers: draws x words."""
    return np.mean([z(V[:, j] @ M.T) for j in range(V.shape[1])], 0)
def setmeans(V, M=U): S = score(V, M); return {k: S[:, i].mean(1) for k, i in SETS.items()}, S
KEY = sorted(set(sum((SETS[k] for k in ("depth", "shallow", "awe", "joy", "amusement", "curiosity")), []))); LX = [l - 1 + 1 for l in LAYERS]     # index in D: 0 = embeddings, l = layer l
out = {"model": m, "layers": LAYERS, "n_words": len(words), "pairs": {e: int(len(DIF[e][0])) for e in BANK}, "families": {e: int(len(set(DIF[e][1]))) for e in BANK}, "pairs_with_depth_words": {e: int(DIF[e][2].sum()) for e in BANK}, "directions": {}}
S0, BS, NUL, BR = {}, {}, {}, {}
out["words_with_norm"] = {n: len(i) for n, (i, _) in T.items()}
for e, (D, fam, has) in DIF.items():
    d = D[:, LX].astype(np.float32); v = unit(d.mean(0))[None]; obs, S = setmeans(v); S0[e] = S[0]
    nul = {k: [] for k in SETS}; nw = []; nr = {n: [] for n in T}; na = {k: [] for k in COMP}; ob_r, ob_a = NM.correlations(S, T), NM.adjusted(S, Q)
    for q in range(0, NF, 500):
        sg = rng.choice([-1, 1], (500, len(d))).astype(np.float32); sm, Sx = setmeans(unit(np.einsum("bn,nld->bld", sg, d))); [nul[k].append(sm[k]) for k in SETS]; nw.append(Sx[:, KEY]); [nr[n].append(x) for n, x in NM.correlations(Sx, T).items()]; ax = NM.adjusted(Sx, Q); [na[k].append(ax[:, SETS[k]].mean(1)) for k in COMP]
    nul = {k: np.concatenate(x) for k, x in nul.items()}; nw = np.concatenate(nw); NUL[e] = nul
    f = np.unique(fam); byf = [np.where(fam == g)[0] for g in f]; bs = {k: [] for k in SETS}; bw = []; br = {n: [] for n in T}; ba = {k: [] for k in COMP}
    for q in range(0, NB, 200):
        V = np.stack([d[np.concatenate([byf[g] for g in rng.integers(0, len(f), len(f))])].mean(0) for _ in range(200)]); sm, Sx = setmeans(unit(V)); [bs[k].append(sm[k]) for k in SETS]; bw.append(Sx[:, KEY]); [br[n].append(x) for n, x in NM.correlations(Sx, T).items()]; ax = NM.adjusted(Sx, Q); [ba[k].append(ax[:, SETS[k]].mean(1)) for k in COMP]
    BS[e] = {k: np.concatenate(x) for k, x in bs.items()}; bw = np.concatenate(bw)
    BR[e] = {n: np.concatenate(x) for n, x in br.items()}; ba = {k: np.concatenate(x) for k, x in ba.items()}
    p1 = lambda o, n: float((1 + (n >= o).sum()) / (1 + len(n))); ci = lambda b: [round(float(x), 2) for x in np.quantile(b, [.025, .975])]; rank = lambda i: int((S[0] > S[0][i]).sum()) + 1
    clean = unit(d[~has].mean(0))[None]; cs = setmeans(clean)[0]; co = setmeans(v, Ucos)[0]
    out["directions"][e] = {"sets": {k: {"mean_z": round(float(obs[k][0]), 2), "ci": ci(BS[e][k]), "p_sign": p1(obs[k][0], nul[k]), "null_sd": round(float(nul[k].std()), 2), "without_pairs_with_depth_words": round(float(cs[k][0]), 2), "cosine_version": round(float(co[k][0]), 2)} for k in SETS},
        "words": {words[i]: {"z": round(float(S[0][i]), 2), "rank": rank(i), "ci": ci(bw[:, j]), "p_sign": p1(S[0][i], nw[:, j]), "null90": [round(float(x), 2) for x in np.quantile(nw[:, j], [.05, .95])]} for j, i in enumerate(KEY)}, "top40": [words[i] for i in np.argsort(-S[0])[:40]], "bottom20": [words[i] for i in np.argsort(S[0])[:20]]}
    two = lambda o, n: float((1 + (abs(n) >= abs(o)).sum()) / (1 + len(n)))
    out["directions"][e]["norms"] = {n: {"r": round(float(ob_r[n][0]), 5), "ci": [round(float(x), 5) for x in np.quantile(BR[e][n], [.025, .975])], "p_sign": two(ob_r[n][0], np.concatenate(nr[n]))} for n in T}
    out["directions"][e]["adjusted"] = {k: {"mean_z": round(float(ob_a[0, SETS[k]].mean()), 2), "ci": ci(ba[k]), "p_sign": p1(ob_a[0, SETS[k]].mean(), np.concatenate(na[k]))} for k in COMP}
    L = D.shape[1] - 1; al = z(unit(D.mean(0)[1:]).astype(np.float32) @ U.T); out["directions"][e]["by_layer"] = {k: [round(float(x), 2) for x in al[:, SETS[k]].mean(1)] for k in ("depth", "shallow", e, "intensifier", "large")}
out["contrasts_awe_minus"] = {o: {k: {"diff": round(float(S0["awe"][SETS[k]].mean() - S0[o][SETS[k]].mean()), 2), "ci": [round(float(x), 2) for x in np.quantile(BS["awe"][k] - BS[o][k], [.025, .975])]} for k in ("depth", "shallow", "intensifier", "large")} for o in ("joy", "amusement", "curiosity")}
out["norms_awe_minus"] = {o: {n: {"diff": round(out["directions"]["awe"]["norms"][n]["r"] - out["directions"][o]["norms"][n]["r"], 5), "ci": [round(float(x), 5) for x in np.quantile(BR["awe"][n] - BR[o][n], [.025, .975])]} for n in T} for o in ("joy", "amusement", "curiosity")}
g = lambda e, ws: float(np.mean([S0[e][at[w]] for w in ws])); out["alternatives"] = {e: {"deeply, profoundly": round(g(e, ["deeply", "profoundly"]), 2), "other intensifiers": round(float(S0[e][SETS["intensifier"]].mean()), 2), "intensifiers above the mean of deeply and profoundly": [words[i] for i in SETS["intensifier"] if S0[e][i] > g(e, ["deeply", "profoundly"])],
    "deep, profound": round(g(e, ["deep", "profound"]), 2), "large adjectives": round(float(S0[e][SETS["large"]].mean()), 2), "large adjectives above the mean of deep and profound": [words[i] for i in SETS["large"] if S0[e][i] > g(e, ["deep", "profound"])], "deep - shallow": round(g(e, ["deep"]) - g(e, ["shallow"]), 2), "profound - superficial": round(g(e, ["profound"]) - g(e, ["superficial"]), 2)} for e in BANK}
np.savez(H / f"results/lens_{m}.npz", words=np.array(words), out_norm=norm, **{e: S0[e] for e in S0}); json.dump(out, open(H / f"results/lens_{m}.json", "w"), indent=1)
for e, r in out["directions"].items():
    print(f"\n== {m} {e}"); print("  ", {k: (v["mean_z"], v["ci"], round(v["p_sign"], 4)) for k, v in r["sets"].items()}); print("  ", {w: (v["z"], v["rank"]) for w, v in r["words"].items()}); print("  top:", ", ".join(r["top40"][:24]))
for e, r in out["directions"].items(): print(e, "NORMS", {n: (v["r"], v["ci"], round(v["p_sign"], 4)) for n, v in r["norms"].items()}, "\n    ADJUSTED", {k: (v["mean_z"], v["ci"], round(v["p_sign"], 4)) for k, v in r["adjusted"].items()})
print("NORMS awe minus", json.dumps(out["norms_awe_minus"]), out["words_with_norm"])
print("\ncontrasts", json.dumps(out["contrasts_awe_minus"])); print("alternatives", json.dumps(out["alternatives"]))
