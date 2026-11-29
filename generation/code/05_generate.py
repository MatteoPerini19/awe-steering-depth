"""Run a generation plan: every prompt is answered once per cell, all cells from identical prompt tokens.

Usage:  python 05_generate.py --plan configs/plans/<plan_id>.json

A plan lists prompts and cells. A cell is a list of additive steering sites, each
  {"layer": l, "vector": <name>, "alpha": a}
with <name> one of
  "<bank>__<pool>__<estimator>"   a saved unit direction, e.g. awe_v2__post__meandiff
  "random"                        an isotropic random unit vector, drawn per (prompt, cell, layer)
  "signflip:<bank>:<pool>"        mean of extraction pair differences with balanced random signs,
                                  drawn per (prompt, cell, layer) and unit-normalized
  (both control vectors are orthogonalized to the awe, interest/curiosity, and amusement directions of
  the same layer before normalization)
  "resid:<saved direction>"       that direction with the other two emotion directions of the same
                                  layer projected out, unit-normalized
and a position mode ("gen" or "all"). An empty site list is the unsteered baseline.

Records are appended one prompt at a time (flushed and fsynced), so an interrupted run resumes by
skipping completed prompts. Every record keeps the raw text, token ids, seed, realized perturbation
norms, residual norms, awe-direction projections, and automatic text measures.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import bank_file, CONFIG_DIR, MODEL_DIR, MODELS, RUN_DIR, append_jsonl, read_json, read_jsonl, stable_int  # noqa: E402
from awe2.modeling import BlockSpec, Steerer, encode_prompt, generate_block, load_model, render_chat, unsteered_nll  # noqa: E402
from awe2.textmetrics import text_metrics  # noqa: E402

MAX_ROWS = 24
EMOTION_DIRECTIONS = ("awe_v2__post__meandiff", "interest_curiosity__post__meandiff", "amusement__post__meandiff", "joy__post__meandiff")
MIN_FREE_DISK_GIB = 2.0


def free_disk_gib() -> float:
    import shutil

    return shutil.disk_usage(str(RUN_DIR)).free / 2**30


class VectorStore:
    def __init__(self, model_key: str, hidden: int):
        self.model_key = model_key
        self.hidden = hidden
        self._saved: dict[str, np.ndarray] = {}
        self._pairdiff: dict[tuple[str, str], np.ndarray] = {}

    def saved(self, name: str) -> np.ndarray:
        if name not in self._saved:
            self._saved[name] = np.load(MODEL_DIR / self.model_key / "vectors" / f"{name}.npy")
        return self._saved[name]

    def pairdiff(self, bank: str, pool: str) -> np.ndarray:
        """Extraction-partition pair differences [n_ext, L+1, d] for sign-flip controls."""
        key = (bank, pool)
        if key not in self._pairdiff:
            z = np.load(MODEL_DIR / self.model_key / "activations.nosync" / f"{bank}.npz", allow_pickle=False)
            if bank == "awe_v2":
                part = read_json(CONFIG_DIR / "partitions_awe_v2.json")["pair_partition"]
            else:
                part = {r["pair_id"]: r["split"] for r in read_jsonl(bank_file(bank))}
            cond, pair = z["condition"], z["pair_id"]
            t = {p: i for i, (p, c) in enumerate(zip(pair, cond)) if c == "target"}
            n = {p: i for i, (p, c) in enumerate(zip(pair, cond)) if c == "neutral"}
            ids = sorted(p for p in t if part[p] == "extraction")
            self._pairdiff[key] = z[pool][[t[p] for p in ids]] - z[pool][[n[p] for p in ids]]
        return self._pairdiff[key]

    def unit_vector(self, name: str, layer: int, seed: int) -> np.ndarray:
        if name == "random":
            v = np.random.default_rng(seed).standard_normal(self.hidden)
        elif name.startswith("signflip:"):
            _, bank, pool = name.split(":")
            delta = self.pairdiff(bank, pool)[:, layer, :]
            n = delta.shape[0]
            signs = np.ones(n)
            signs[: n // 2] = -1.0
            if n % 2 == 1:
                signs[-1] = 0.0  # drop one pair so the common component cancels exactly
            np.random.default_rng(seed).shuffle(signs)
            v = (signs[:, None] * delta).sum(0)
        elif name.startswith("resid:"):
            # An emotion direction with the other emotion directions of this layer projected out.
            base = name.split(":", 1)[1]
            v = self.saved(base)[layer].astype(np.float64)
            others = [self.saved(e)[layer].astype(np.float64) for e in EMOTION_DIRECTIONS if e != base]
            q, _r = np.linalg.qr(np.stack(others, axis=1))
            v = v - q @ (q.T @ v)
        else:
            v = self.saved(name)[layer]
        v = v.astype(np.float64)
        if name == "random" or name.startswith("signflip:"):
            # Perturbation controls carry no component of any steered emotion direction at this layer.
            basis = []
            for emo in EMOTION_DIRECTIONS:
                path = MODEL_DIR / self.model_key / "vectors" / f"{emo}.npy"
                if path.exists():
                    basis.append(self.saved(emo)[layer].astype(np.float64))
            if basis:
                q, _r = np.linalg.qr(np.stack(basis, axis=1))
                v = v - q @ (q.T @ v)
        nrm = np.linalg.norm(v)
        if nrm < 1e-9:
            raise RuntimeError(f"zero vector for {name} layer {layer}")
        return (v / nrm).astype(np.float32)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    args = ap.parse_args()
    plan = read_json(Path(args.plan))
    model_key = plan["model"]
    cfg = MODELS[model_key]
    out_path = MODEL_DIR / model_key / "generations" / f"{plan['plan_id']}.jsonl"
    done: dict[str, set] = {}
    if out_path.exists():
        for r in read_jsonl(out_path):
            done.setdefault(r["prompt_id"], set()).add(r["cell_id"])
    cells = plan["cells"]
    cell_ids = [c["cell_id"] for c in cells]
    assert len(set(cell_ids)) == len(cell_ids)
    todo = [p for p in plan["prompts"] if done.get(p["prompt_id"], set()) != set(cell_ids)]
    if any(done.get(p["prompt_id"]) for p in todo):
        raise RuntimeError("partially written prompt found; inspect the output file before resuming")
    print(f"plan {plan['plan_id']}: {len(plan['prompts'])} prompts x {len(cells)} cells; {len(todo)} prompts to run", flush=True)
    if not todo:
        return

    tok, model = load_model(model_key)
    device = next(model.parameters()).device
    hidden = int(model.config.hidden_size)
    L = len(model.model.layers)
    store = VectorStore(model_key, hidden)
    probe_name = plan.get("probe_vector")
    record_all = plan.get("record_layers") == "all"
    steered_layers = sorted({int(s["layer"]) for c in cells for s in c.get("steer", [])})
    probe_layers = sorted(set(plan.get("probe_layers", steered_layers)))
    sampling = plan.get("sampling", cfg["sampling"])
    t0 = time.time()
    n_tokens_total = 0

    with Steerer(model) as steerer:
        for pi, prompt in enumerate(todo):
            rendered = render_chat(tok, model_key, prompt["text"], plan["system_prompt"])
            prompt_ids = encode_prompt(tok, rendered)
            seed = stable_int(plan["seed"], prompt["prompt_id"])
            probe = {}
            if probe_name:
                pv = store.saved(probe_name)
                probe = {l: torch.tensor(pv[l], device=device) for l in probe_layers}
            records = []
            for start in range(0, len(cells), MAX_ROWS):
                chunk = cells[start : start + MAX_ROWS]
                add: dict[int, torch.Tensor] = {}
                allpos = torch.zeros(len(chunk), dtype=torch.bool, device=device)
                site_meta = []
                for b, c in enumerate(chunk):
                    allpos[b] = c.get("positions", "gen") == "all"
                    meta = []
                    for s in c.get("steer", []):
                        l = int(s["layer"])
                        vseed = stable_int(plan["seed"], prompt["prompt_id"], c["cell_id"], l)
                        v = store.unit_vector(s["vector"], l, vseed)
                        if l not in add:
                            add[l] = torch.zeros((len(chunk), hidden), dtype=torch.float32, device=device)
                        add[l][b] += float(s["alpha"]) * torch.tensor(v, device=device)
                        m = {"layer": l, "vector": s["vector"], "alpha": float(s["alpha"])}
                        if probe_name and s["vector"] not in (probe_name,):
                            m["cos_with_probe"] = float(np.dot(v, store.saved(probe_name)[l]))
                        meta.append(m)
                    site_meta.append(meta)
                spec = BlockSpec(add=add, all_positions=allpos, probe=probe)
                rec_layers = set(range(1, L + 1)) if record_all else set(probe_layers)
                res = generate_block(model, tok, steerer, prompt_ids, len(chunk), spec, sampling, seed, plan["max_new_tokens"], rec_layers)
                nll = unsteered_nll(model, prompt_ids, [r["token_ids"] for r in res["rows"]])
                for b, c in enumerate(chunk):
                    row = res["rows"][b]
                    stats = {}
                    for l, st in res["stats"].items():
                        d = {"mean_resid_norm": st["mean_resid_norm"][b]}
                        if "mean_probe_projection" in st:
                            d["mean_probe_projection"] = st["mean_probe_projection"][b]
                        if "add_norm" in st:
                            d["add_norm"] = st["add_norm"][b]
                        stats[str(l)] = d
                    n_tokens_total += row["n_new_tokens"]
                    records.append({
                        "plan_id": plan["plan_id"], "model": model_key, "prompt_id": prompt["prompt_id"], "cell_id": c["cell_id"],
                        "positions": c.get("positions", "gen"), "sites": site_meta[b], "seed": seed,
                        "text": row["text"], "token_ids": row["token_ids"], "n_new_tokens": row["n_new_tokens"],
                        "ended_with_eos": row["ended_with_eos"], "nll_unsteered": nll[b],
                        "metrics": text_metrics(row["text"]), "stats": stats,
                    })
                if device.type == "mps":
                    torch.mps.empty_cache()
            append_jsonl(out_path, records)
            if free_disk_gib() < MIN_FREE_DISK_GIB:
                raise SystemExit(f"stopping after {prompt['prompt_id']}: only {free_disk_gib():.2f} GiB of disk free (completed prompts are saved; rerun to resume)")
            if (pi + 1) % 4 == 0 or pi + 1 == len(todo):
                dt = time.time() - t0
                print(f"  {pi + 1}/{len(todo)} prompts, {n_tokens_total} new tokens, {dt:.0f}s ({n_tokens_total / max(dt, 1e-9):.0f} tok/s)", flush=True)
    print("wrote", out_path.relative_to(RUN_DIR))


if __name__ == "__main__":
    main()
