"""Capture pooled residual-stream activations for every narrative of a bank.

Usage:  python 02_extract.py --model qwen3_4b --bank awe_v2
        python 02_extract.py --model qwen3_4b --bank interest_curiosity
        python 02_extract.py --model qwen3_4b --bank amusement

Each narrative is presented alone as plain text after one BOS token: no chat wrapper, no instruction,
no emotion or affordance label. Three pools are stored for every layer (see
awe2.modeling.narrative_activations). Bulky per-narrative arrays go to models/<model>/activations.nosync/
(regenerable, kept out of iCloud sync); a small manifest goes to models/<model>/.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import MATERIAL_DIR, MODEL_DIR, MODELS, V2_DIR, bank_file, read_jsonl, sha256_file, verify_v2_unchanged, write_json  # noqa: E402
from awe2.modeling import load_model, narrative_activations  # noqa: E402


def load_bank(bank: str) -> tuple[list[dict], str]:
    """Return rows {item_id, pair_id, family_id, condition(target|neutral), perspective, opening, text}."""
    rows = []
    if bank == "awe_v2":
        verify_v2_unchanged()
        src = V2_DIR / "pairs.jsonl"
        stim = {(s["pair_id"], s["condition"]): s["stimulus_id"] for s in read_jsonl(V2_DIR / "stimuli.jsonl")}
        for p in read_jsonl(src):
            for cond, key in (("target", "awe_text"), ("neutral", "neutral_text")):
                v2cond = "awe" if cond == "target" else "neutral"
                rows.append({"item_id": stim[(p["pair_id"], v2cond)], "pair_id": p["pair_id"], "family_id": p["family_id"],
                             "condition": cond, "perspective": p["perspective"], "opening": p["scene"], "text": p[key]})
    else:
        src = bank_file(bank)
        for p in read_jsonl(src):
            for cond, key in (("target", "emotion_text"), ("neutral", "neutral_text")):
                rows.append({"item_id": f"{p['pair_id']}_{'T' if cond == 'target' else 'N'}", "pair_id": p["pair_id"],
                             "family_id": p["family_id"], "condition": cond, "perspective": p["perspective"],
                             "opening": p["scene"], "text": p[key]})
    return rows, sha256_file(src)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=list(MODELS))
    ap.add_argument("--bank", required=True)
    args = ap.parse_args()

    rows, src_hash = load_bank(args.bank)
    tok, model = load_model(args.model)
    t0 = time.time()
    pools = {"whole": [], "post": [], "last": []}
    n_tok, n_post = [], []
    for i, r in enumerate(rows):
        a = narrative_activations(model, tok, r["text"], r["opening"])
        for k in pools:
            pools[k].append(a[k])
        n_tok.append(a["n_tokens"])
        n_post.append(a["n_post_tokens"])
        if (i + 1) % 60 == 0:
            print(f"  {i + 1}/{len(rows)} narratives, {time.time() - t0:.0f}s", flush=True)
    out_dir = MODEL_DIR / args.model / "activations.nosync"
    out_dir.mkdir(parents=True, exist_ok=True)
    np.savez(
        out_dir / f"{args.bank}.npz",
        item_id=np.array([r["item_id"] for r in rows]),
        pair_id=np.array([r["pair_id"] for r in rows]),
        family_id=np.array([r["family_id"] for r in rows]),
        condition=np.array([r["condition"] for r in rows]),
        perspective=np.array([r["perspective"] for r in rows]),
        n_tokens=np.array(n_tok),
        n_post_tokens=np.array(n_post),
        **{k: np.stack(v).astype(np.float32) for k, v in pools.items()},
    )
    L = len(model.model.layers)
    manifest = {
        "model_key": args.model,
        "hf_id": MODELS[args.model]["hf_id"],
        "revision": MODELS[args.model]["revision"],
        "bank": args.bank,
        "bank_source_sha256": src_hash,
        "n_narratives": len(rows),
        "n_layers": L,
        "hidden_size": int(model.config.hidden_size),
        "dtype": "float16 weights on " + str(next(model.parameters()).device) + "; pooled activations stored as float32",
        "presentation": "BOS + narrative text; no wrapper, instruction, or label; BOS position excluded from pools",
        "pools": {"whole": "mean over narrative tokens", "post": "mean over tokens starting at or after the end of the shared opening sentence", "last": "final narrative token"},
        "site": "hidden_states[l], l = 1..L = residual stream after decoder block l-1 (index 0 = embeddings)",
        "token_counts": {"mean": float(np.mean(n_tok)), "min": int(np.min(n_tok)), "max": int(np.max(n_tok)),
                         "mean_post_opening": float(np.mean(n_post))},
        "torch": torch.__version__,
        "seconds": round(time.time() - t0, 1),
    }
    write_json(MODEL_DIR / args.model / f"extraction_manifest__{args.bank}.json", manifest)
    print(manifest)


if __name__ == "__main__":
    main()
