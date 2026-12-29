"""07. Analysis of 04_in_context.py: which words does steering make more probable while the model replies? CPU only.

For each message and condition: mean change of log p(word) over the positions of the unsteered reply, minus the mean change over all the words of the universe
(in nats; exp of it is the factor by which the word gains on the average word). Set means and contrasts are averaged over messages, with t intervals.
Ranks and correlations with the human norms are taken on the change averaged over messages. Writes results/in_context_<model>.json / .npz.
When 04b_in_context_resampling.py has run, "with materials" gives intervals that also cover the narratives or images behind each direction: the squared standard
errors of the messages and of the resampled directions are added.
For Qwen3-VL-4B the messages are the 120 of the paper; --all adds the other 60 of the visual study and writes in_context_images_all.json / .npz.
images_0.125 and music_0.375 are the results of 04_in_context.py with --strength.
Usage: python -B 07_in_context_analysis.py qwen3_4b|smollm3_3b|images|images_0.125|music|music_0.375 [--test] [--all]"""
import csv, json, sys
from pathlib import Path
import numpy as np
from scipy import stats
import norms as NM
H = Path(__file__).resolve().parents[1]; m = sys.argv[1]; T_ = "_test" if "--test" in sys.argv else ""; ALL = "--all" in sys.argv; F = sorted((H / f"data/in_context.nosync/{m}{T_}").glob("*.npz" if ALL or m != "images" else "DQ_*.npz")); T_ += "_all" if ALL else ""; col = "smol_id" if m == "smollm3_3b" else "qwen_id"
W = [r for r in csv.DictReader(open(H / "data/words.csv")) if r[col]]; words = [r["word"] for r in W]; at = {w: i for i, w in enumerate(words)}; SETS = {k: [at[w] for w in v["rule"] if w in at] for k, v in json.load(open(H / "data/word_sets.json")).items()}
Z = [np.load(f) for f in F]; cond = [str(c) for c in Z[0]["cond"]][1:]; D = np.stack([z["dlogp"] for z in Z]).astype(np.float64); P = np.stack([z["p"] for z in Z]).astype(np.float64); assert D.shape[1:] == (len(cond), len(words)); n = len(F)
D -= D.mean(2, keepdims=True); G = D.mean(0); Zs = (G - G.mean(1, keepdims=True)) / G.std(1, keepdims=True); T = NM.table(W)
def ci(x): x = np.asarray(x); h = stats.t.ppf(.975, len(x) - 1) * x.std(ddof=1) / len(x) ** .5; return [round(float(v), 5) for v in (x.mean(), x.mean() - h, x.mean() + h)] + [float(f"{2 * stats.t.sf(abs(x.mean()) / (x.std(ddof=1) / len(x) ** .5), len(x) - 1):.3g}")]
key = [w for w in ("awe", "joy", "amusement", "curiosity", "curious", "deep", "deeply", "depth", "profound", "profoundly", "shallow", "superficial") if w in at]
out = {"model": m, "messages": n, "words": len(words), "conditions": {}}
for c, k in enumerate(cond):
    r = {n_: float(x[0]) for n_, x in NM.correlations(G[c][None], T).items()}; rm = {n_: ci(x)[1:3] for n_, x in NM.correlations(D[:, c], T).items()}
    out["conditions"][k] = {"sets": {s: {"shift": ci(D[:, c][:, i].mean(1)), "z": round(float(Zs[c, i].mean()), 2), "expected per 1000 tokens, none and steered": [round(float(1000 * P[:, q][:, i].sum(1).mean()), 3) for q in (0, c + 1)]} for s, i in SETS.items()},
        "words": {w: {"shift": ci(D[:, c, at[w]])[:3], "z": round(float(Zs[c, at[w]]), 2), "rank": int((G[c] > G[c, at[w]]).sum()) + 1} for w in key}, "norms": {n_: {"r": round(r[n_], 5), "ci of the r per message": [round(v, 5) for v in rm[n_]]} for n_ in T}, "top40": [words[i] for i in np.argsort(-G[c])[:40]]}
first = next(c for c in ("awe_images", "awe_music", "awe") if c in cond)
pole = lambda c: D[:, c][:, SETS["depth"]].mean(1) - D[:, c][:, SETS["shallow"]].mean(1); two = lambda c, a_, b_: D[:, c, at[a_]] - D[:, c, at[b_]]
for c, k in enumerate(cond): out["conditions"][k]["depth minus the opposite pole"] = {"sets": ci(pole(c)), "deep - shallow": ci(two(c, "deep", "shallow")), "profound - superficial": ci(two(c, "profound", "superficial"))}
out["contrasts"] = {f"{first} - {k}": {s: ci((D[:, cond.index(first)] - D[:, c])[:, SETS[s]].mean(1)) for s in ("depth", "shallow", "intensifier", "large")} | {"depth minus the opposite pole": ci(pole(cond.index(first)) - pole(c))} for c, k in enumerate(cond) if k != first}
# the control directions were drawn anew for every message: how many of them move a set as much as each emotion direction does on average?
CT = [k for k in ("signflip", "random", "permuted", "random_clips") if k in cond]; sh = {k: {s: D[:, c][:, SETS[s]].mean(1) for s in ("depth", "awe")} for c, k in enumerate(cond)}
out["control directions that reach the mean change of a direction"] = {k: {s: {q: [int((sh[q][s] >= sh[k][s].mean()).sum()), n] for q in CT} for s in ("depth", "awe")} for k in cond if k not in CT}
B = sorted((H / f"data/in_context.nosync/{m}_resampled").glob("*.npz")) if "--test" not in sys.argv else []
if B:
    b0 = np.load(B[0]); lab, dr = b0["direction"], b0["draw"]; X = np.stack([np.load(f)["dlogp"] for f in B]).astype(np.float64); X -= X.mean(2, keepdims=True); assert len(B) == 12; out["resampled directions"] = {"messages": len(B), "draws": int(dr.max())}
    def of(x): return {"depth": x[..., SETS["depth"]].mean(-1), "shallow": x[..., SETS["shallow"]].mean(-1), "awe": x[..., at["awe"]], "poles": x[..., SETS["depth"]].mean(-1) - x[..., SETS["shallow"]].mean(-1)} | {w: x[..., at[w]] for w in ("profound", "profoundly", "deep", "deeply")}
    sub = [F.index(H / f"data/in_context.nosync/{m}/{f.name}") for f in B]; se_m, se_d, est = {}, {}, {}
    for c, k in enumerate(cond):
        if k not in set(lab): continue
        full, o = of(D[:, c]), of(X[:, lab == k]); assert dr[lab == k][0] == 0
        for q in full: est[k, q] = full[q].mean(); se_m[k, q] = full[q]; se_d[k, q] = o[q][:, 1:].mean(0).std(ddof=1); assert q not in ("depth", "awe") or abs(o[q][:, 0].mean() - full[q][sub].mean()) < .05, (k, q, o[q][:, 0].mean(), full[q][sub].mean())
    iv = lambda e, v: [round(float(e), 5), round(float(e - 1.96 * v ** .5), 5), round(float(e + 1.96 * v ** .5), 5)]; var = lambda x: x.var(ddof=1) / len(x); KS = [k for k in cond if (k, "depth") in est]; QS = sorted({q for _, q in est})
    out["with materials"] = {k: {q: iv(est[k, q], var(se_m[k, q]) + se_d[k, q] ** 2) for q in QS} for k in KS}
    out["contrasts with materials"] = {f"{first} - {k}": {q: iv(est[first, q] - est[k, q], var(se_m[first, q] - se_m[k, q]) + se_d[first, q] ** 2 + se_d[k, q] ** 2) for q in QS} for k in KS if k != first}
    print("\nwith materials", json.dumps(out["with materials"]), "\n\ncontrasts with materials", json.dumps(out["contrasts with materials"]), "\n")
np.savez(H / f"results/in_context_{m}{T_}.npz", words=np.array(words), cond=np.array(cond), shift=G.astype(np.float32), z=Zs.astype(np.float32)); json.dump(out, open(H / f"results/in_context_{m}{T_}.json", "w"), indent=1)
for k, r in out["conditions"].items(): print(f"\n== {m} {k}\n  ", {s: (v["shift"][:3], v["z"], v["expected per 1000 tokens, none and steered"]) for s, v in r["sets"].items()}, "\n  ", {w: (v["z"], v["rank"]) for w, v in r["words"].items()}, "\n  ", {a: b["r"] for a, b in r["norms"].items()}, "\n   top:", ", ".join(r["top40"][:28]))
print("\ncontrasts", json.dumps(out["contrasts"])); print("\npoles", {k: r["depth minus the opposite pole"] for k, r in out["conditions"].items()}); print("\ncontrols", json.dumps(out["control directions that reach the mean change of a direction"]))
