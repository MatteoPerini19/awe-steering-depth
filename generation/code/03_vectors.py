"""Estimate candidate directions from pooled narrative activations and run depth-independent checks.

Usage:  python 03_vectors.py --model qwen3_4b --bank awe_v2 [--include-heldout] [--logreg-layers 12,16,20,24]

For each pooling rule (whole narrative, post-opening) and each layer l = 1..L:
  meandiff  mean over extraction pairs of (target - neutral), unit-normalized (primary estimator)
  pca       first right singular vector of the uncentered extraction pair differences, oriented so
            that the mean pair difference projects positively
  logreg    L2-regularized logistic-regression coefficient vector (only at --logreg-layers; C chosen
            by leave-one-family-out cross-validation inside the extraction partition)

Checks written to models/<model>/diagnostics__<bank>.json (none of them uses any depth outcome):
  readout on extraction (in-sample) and development pairs: paired accuracy, AUC, paired d_z
  stability of the mean-difference direction: family bootstrap, leave-one-family-out, split halves
  agreement between pooling rules and between estimators (cosines)
  sensitivity to removing the pairs flagged during an incomplete review
  how recoverable the labels are from wording alone (bag-of-words classifier, leave-family-out)
Held-out pairs are read only when --include-heldout is passed, after the configuration is frozen.
"""
from __future__ import annotations

import argparse
import collections
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import bank_file, CONFIG_DIR, MATERIAL_DIR, MODEL_DIR, MODELS, V2_DIR, read_json, read_jsonl, write_json  # noqa: E402

SEED = 20261117
POOLS = ("whole", "post")


def unit(x: np.ndarray, axis: int = -1) -> np.ndarray:
    n = np.linalg.norm(x, axis=axis, keepdims=True)
    return x / np.maximum(n, 1e-12)


def cos(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return (unit(a) * unit(b)).sum(-1)


def auc(pos: np.ndarray, neg: np.ndarray) -> float:
    from scipy.stats import rankdata

    r = rankdata(np.concatenate([pos, neg]))
    return float((r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def readout(T: np.ndarray, N: np.ndarray, v: np.ndarray) -> dict:
    """T, N: [n, d] for one layer; v: [d] unit."""
    pt, pn = T @ v, N @ v
    d = pt - pn
    return {
        "n_pairs": int(len(d)),
        "paired_accuracy": float((d > 0).mean()),
        "auc": auc(pt, pn),
        "paired_dz": float(d.mean() / (d.std(ddof=1) + 1e-12)),
        "mean_projection_gap": float(d.mean()),
    }


def load_pairs(model: str, bank: str):
    z = np.load(MODEL_DIR / model / "activations.nosync" / f"{bank}.npz", allow_pickle=False)
    cond = z["condition"]
    pair = z["pair_id"]
    fam = z["family_id"]
    t_idx = {p: i for i, (p, c) in enumerate(zip(pair, cond)) if c == "target"}
    n_idx = {p: i for i, (p, c) in enumerate(zip(pair, cond)) if c == "neutral"}
    pair_ids = sorted(t_idx)
    assert set(pair_ids) == set(n_idx)
    ti = np.array([t_idx[p] for p in pair_ids])
    ni = np.array([n_idx[p] for p in pair_ids])
    data = {pool: (z[pool][ti], z[pool][ni]) for pool in ("whole", "post", "last")}
    fam_of = {p: str(fam[t_idx[p]]) for p in pair_ids}
    ntok = {"target": z["n_tokens"][ti], "neutral": z["n_tokens"][ni]}
    return pair_ids, fam_of, data, ntok


def partition_for(bank: str, pair_ids: list[str]) -> dict[str, str]:
    if bank == "awe_v2":
        return read_json(CONFIG_DIR / "partitions_awe_v2.json")["pair_partition"]
    rows = read_jsonl(bank_file(bank))
    return {r["pair_id"]: r["split"] for r in rows}


def bank_texts(bank: str) -> list[dict]:
    if bank == "awe_v2":
        return [{"pair_id": p["pair_id"], "family_id": p["family_id"], "scene": p["scene"], "target": p["awe_text"], "neutral": p["neutral_text"]}
                for p in read_jsonl(V2_DIR / "pairs.jsonl")]
    return [{"pair_id": p["pair_id"], "family_id": p["family_id"], "scene": p["scene"], "target": p["emotion_text"], "neutral": p["neutral_text"]}
            for p in read_jsonl(bank_file(bank))]


def lexical_baseline(bank: str) -> dict:
    """How well do the continuation words alone identify the label? (leave-one-family-out)"""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression

    rows = bank_texts(bank)
    texts, y, fam = [], [], []
    for r in rows:
        for lab, key in ((1, "target"), (0, "neutral")):
            texts.append(r[key][len(r["scene"]):])
            y.append(lab)
            fam.append(r["family_id"])
    y = np.array(y)
    fam = np.array(fam)
    correct = 0
    for f in sorted(set(fam)):
        tr, te = fam != f, fam == f
        vec = TfidfVectorizer(lowercase=True, ngram_range=(1, 1), min_df=2)
        Xtr = vec.fit_transform([t for t, m in zip(texts, tr) if m])
        Xte = vec.transform([t for t, m in zip(texts, te) if m])
        clf = LogisticRegression(C=10.0, max_iter=2000).fit(Xtr, y[tr])
        correct += int((clf.predict(Xte) == y[te]).sum())
    return {"classifier": "TF-IDF unigrams of the continuation (shared opening removed) + logistic regression, leave-one-family-out",
            "n_texts": int(len(y)), "accuracy": correct / len(y)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=list(MODELS))
    ap.add_argument("--bank", required=True)
    ap.add_argument("--include-heldout", action="store_true")
    ap.add_argument("--logreg-layers", default="")
    ap.add_argument("--n-boot", type=int, default=300)
    args = ap.parse_args()

    pair_ids, fam_of, data, ntok = load_pairs(args.model, args.bank)
    part = partition_for(args.bank, pair_ids)
    idx = {s: np.array([i for i, p in enumerate(pair_ids) if part[p] == s]) for s in ("extraction", "development", "heldout")}
    ext = idx["extraction"]
    ext_fams = np.array([fam_of[pair_ids[i]] for i in ext])
    fam_list = sorted(set(ext_fams))
    L = data["whole"][0].shape[1] - 1
    rng = np.random.default_rng(SEED)
    vec_dir = MODEL_DIR / args.model / "vectors"
    vec_dir.mkdir(parents=True, exist_ok=True)

    diag: dict = {
        "model_key": args.model, "bank": args.bank, "n_layers": L,
        "n_pairs": {s: int(len(v)) for s, v in idx.items()},
        "extraction_families": fam_list,
        "token_length": {"target_mean": float(ntok["target"].mean()), "neutral_mean": float(ntok["neutral"].mean()),
                         "mean_paired_difference": float((ntok["target"] - ntok["neutral"]).mean())},
        "heldout_included": bool(args.include_heldout),
        "pool": {},
    }

    vectors: dict[tuple[str, str], np.ndarray] = {}
    for pool in POOLS:
        T, N = data[pool]
        delta = (T - N)[ext]  # [n_ext, L+1, d]
        d_mean = delta.mean(0)  # [L+1, d]
        raw_norm = np.linalg.norm(d_mean, axis=-1)
        if np.any(raw_norm[1:] < 1e-6):
            raise RuntimeError("near-zero mean difference; refusing to normalize")
        v_md = unit(d_mean)
        v_md[0] = 0.0
        vectors[(pool, "meandiff")] = v_md

        v_pca = np.zeros_like(v_md)
        pc1_share = np.zeros(L + 1)
        for l in range(1, L + 1):
            _u, s, vt = np.linalg.svd(delta[:, l, :], full_matrices=False)
            v = vt[0]
            if (delta[:, l, :] @ v).mean() < 0:
                v = -v
            v_pca[l] = v
            pc1_share[l] = float(s[0] ** 2 / (s ** 2).sum())
        vectors[(pool, "pca")] = v_pca

        per_layer = []
        act_norm = np.linalg.norm(np.concatenate([T[ext], N[ext]]), axis=-1).mean(0)  # [L+1]
        # stability of the mean-difference direction
        boot_cos = np.zeros((args.n_boot, L + 1))
        for b in range(args.n_boot):
            fams = rng.choice(fam_list, size=len(fam_list), replace=True)
            rows = np.concatenate([np.where(ext_fams == f)[0] for f in fams])
            boot_cos[b] = cos(delta[rows].mean(0), d_mean)
        lofo = np.stack([cos(delta[ext_fams != f].mean(0), d_mean) for f in fam_list])
        half = np.zeros((200, L + 1))
        for b in range(200):
            perm = rng.permutation(fam_list)
            a = np.isin(ext_fams, perm[: len(perm) // 2])
            half[b] = cos(delta[a].mean(0), delta[~a].mean(0))
        for l in range(1, L + 1):
            row = {
                "layer": l,
                "raw_meandiff_norm": float(raw_norm[l]),
                "mean_pooled_activation_norm": float(act_norm[l]),
                "meandiff_norm_over_activation_norm": float(raw_norm[l] / act_norm[l]),
                "pca_pc1_share_of_uncentered_variance": float(pc1_share[l]),
                "cos_meandiff_pca": float(cos(v_md[l], v_pca[l])),
                "stability_family_bootstrap_cos_mean": float(boot_cos[:, l].mean()),
                "stability_family_bootstrap_cos_p05": float(np.percentile(boot_cos[:, l], 5)),
                "stability_leave_one_family_out_cos_min": float(lofo[:, l].min()),
                "stability_split_half_cos_mean": float(half[:, l].mean()),
            }
            for est in ("meandiff", "pca"):
                v = vectors[(pool, est)][l]
                row[f"{est}_extraction_in_sample"] = readout(T[ext][:, l], N[ext][:, l], v)
                row[f"{est}_development"] = readout(T[idx["development"]][:, l], N[idx["development"]][:, l], v) if len(idx["development"]) else None
                if args.include_heldout and len(idx["heldout"]):
                    row[f"{est}_heldout"] = readout(T[idx["heldout"]][:, l], N[idx["heldout"]][:, l], v)
            per_layer.append(row)
        diag["pool"][pool] = {"per_layer": per_layer}

        # sensitivity to the flagged pairs (awe bank only)
        if args.bank == "awe_v2":
            flagged = set(read_json(CONFIG_DIR / "partitions_awe_v2.json")["flagged_in_review"]["pair_ids"])
            keep = np.array([pair_ids[i] not in flagged for i in ext])
            diag["pool"][pool]["flagged_pairs_in_extraction"] = int((~keep).sum())
            diag["pool"][pool]["cos_full_vs_without_flagged_pairs"] = [None] + [float(x) for x in cos(delta[keep].mean(0), d_mean)[1:]]

        for est in ("meandiff", "pca"):
            np.save(vec_dir / f"{args.bank}__{pool}__{est}.npy", vectors[(pool, est)].astype(np.float32))
        write_json(vec_dir / f"{args.bank}__{pool}__meandiff_rawnorm.json", {"raw_norm_by_layer": [float(x) for x in raw_norm]})

    diag["cos_whole_vs_post_meandiff"] = [None] + [float(x) for x in cos(vectors[("whole", "meandiff")], vectors[("post", "meandiff")])[1:]]

    # logistic-regression direction at requested layers
    if args.logreg_layers:
        from sklearn.linear_model import LogisticRegression

        layers = [int(x) for x in args.logreg_layers.split(",")]
        Cs = [1e-4, 1e-3, 1e-2, 1e-1, 1.0]
        diag["logreg"] = {}
        for pool in POOLS:
            T, N = data[pool]
            v_lr = np.zeros_like(vectors[(pool, "meandiff")])
            info = {}
            for l in layers:
                X = np.concatenate([T[ext][:, l], N[ext][:, l]]).astype(np.float64)
                y = np.concatenate([np.ones(len(ext)), np.zeros(len(ext))])
                g = np.concatenate([ext_fams, ext_fams])
                mu = X.mean(0)
                scale = X.std(0).mean()
                Xs = (X - mu) / scale
                cv = {}
                for C in Cs:
                    ok = 0
                    for f in fam_list:
                        tr = g != f
                        clf = LogisticRegression(C=C, max_iter=5000).fit(Xs[tr], y[tr])
                        ok += int((clf.predict(Xs[~tr]) == y[~tr]).sum())
                    cv[C] = ok / len(y)
                bestC = min(Cs, key=lambda c: (-cv[c], c))
                clf = LogisticRegression(C=bestC, max_iter=5000).fit(Xs, y)
                v = unit(clf.coef_[0])
                v_lr[l] = v
                info[l] = {"cv_accuracy_by_C": {str(c): cv[c] for c in Cs}, "chosen_C": bestC,
                           "cos_logreg_meandiff": float(cos(v, vectors[(pool, "meandiff")][l])),
                           "development": readout(T[idx["development"]][:, l], N[idx["development"]][:, l], v.astype(np.float32)) if len(idx["development"]) else None}
            np.save(vec_dir / f"{args.bank}__{pool}__logreg.npy", v_lr.astype(np.float32))
            diag["logreg"][pool] = info

    diag["lexical_baseline"] = lexical_baseline(args.bank)
    write_json(MODEL_DIR / args.model / f"diagnostics__{args.bank}.json", diag)

    # compact console summary
    print(f"bank={args.bank} model={args.model} pairs={diag['n_pairs']} lexical-baseline acc={diag['lexical_baseline']['accuracy']:.3f}")
    print("layer | whole: dev_acc dev_auc dz boot_p05 lofo_min half | post: dev_acc dev_auc dz boot_p05 | cos(whole,post) | norm ratio")
    for l in range(2, L + 1, 2):
        w = diag["pool"]["whole"]["per_layer"][l - 1]
        p = diag["pool"]["post"]["per_layer"][l - 1]
        wd, pd_ = w["meandiff_development"], p["meandiff_development"]
        print(f"{l:5d} | {wd['paired_accuracy']:.2f} {wd['auc']:.2f} {wd['paired_dz']:5.2f} {w['stability_family_bootstrap_cos_p05']:.2f} {w['stability_leave_one_family_out_cos_min']:.2f} {w['stability_split_half_cos_mean']:.2f}"
              f" | {pd_['paired_accuracy']:.2f} {pd_['auc']:.2f} {pd_['paired_dz']:5.2f} {p['stability_family_bootstrap_cos_p05']:.2f}"
              f" | {diag['cos_whole_vs_post_meandiff'][l]:.3f} | {w['meandiff_norm_over_activation_norm']:.3f}")


if __name__ == "__main__":
    main()
