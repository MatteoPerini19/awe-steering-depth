"""Build generation plans (configs/plans/<model>__<stage>.json). Each plan file is the exact record of
what a stage ran: prompts, cells, strengths, seed, token limit, system prompt.

The stage of this study is `rep`: the 120 messages under the seven conditions of configs/<model>/stage_rep.json.

Usage:  python 04_plans.py --model qwen3_4b --stage rep
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import CONFIG_DIR, GLOBAL_SEED, INSTRUMENT_DIR, MODEL_DIR, MODELS, SYSTEM_PROMPT, read_json, read_jsonl, write_json  # noqa: E402

AWE = "awe_v2__post__meandiff"
MAX_NEW_TOKENS = 260


def calib_prompts(split: str) -> list[dict]:
    return [{"prompt_id": r["prompt_id"], "text": r["text"], "format": r["format"]}
            for r in read_jsonl(INSTRUMENT_DIR / "calibration_prompts_v2.jsonl") if r["split"] == split]


def depth_prompts(split: str) -> list[dict]:
    return [{"prompt_id": r["prompt_id"], "text": r["text"], "domain": r["domain"], "ask_type": r["ask_type"]}
            for r in read_jsonl(INSTRUMENT_DIR / "depth_prompts_v2.jsonl") if r["split"] == split]


def resid_norms(model: str) -> dict[int, float]:
    d = read_json(CONFIG_DIR / model / "resid_norms.json")
    return {int(k): float(v) for k, v in d["R_by_layer"].items()}


def site(layer: int, vector: str, f: float, R: dict[int, float]) -> dict:
    return {"layer": layer, "vector": vector, "alpha": round(f * R[layer], 6), "dose_fraction": f}


def base_plan(model: str, stage: str, prompts: list[dict], cells: list[dict], max_new_tokens: int = MAX_NEW_TOKENS, **extra) -> dict:
    plan = {
        "plan_id": f"{model}__{stage}",
        "model": model,
        "stage": stage,
        "seed": GLOBAL_SEED,
        "system_prompt": SYSTEM_PROMPT,
        "sampling": MODELS[model]["sampling"],
        "max_new_tokens": max_new_tokens,
        "probe_vector": AWE,
        "prompts": prompts,
        "cells": cells,
    }
    plan.update(extra)
    return plan


def build(model: str, stage: str) -> dict:
    if stage == "norms":
        return base_plan(model, stage, calib_prompts("development"), [{"cell_id": "baseline", "steer": []}],
                         record_layers="all", probe_vector=None)
    R = resid_norms(model)
    if stage == "bracket":
        prompts = [p for p in calib_prompts("development") if p["prompt_id"].endswith("D1")]
        cells = [{"cell_id": "baseline", "steer": []}]
        for l in (8, 12, 16, 20, 24, 28):
            for f in (0.05, 0.10, 0.20, 0.30, 0.45):
                cells.append({"cell_id": f"awe_L{l}_f{f:.2f}", "positions": "gen", "steer": [site(l, AWE, f, R)]})
        return base_plan(model, stage, prompts, cells, max_new_tokens=96, automatic_only=True)
    spec_path = CONFIG_DIR / model / f"stage_{stage}.json"
    if not spec_path.exists():
        raise SystemExit(f"stage '{stage}' needs its specification file {spec_path}")
    spec = read_json(spec_path)
    prompts = {"calibration_development": lambda: calib_prompts("development"), "calibration_heldout": lambda: calib_prompts("heldout"),
               "depth_development": lambda: depth_prompts("development"), "depth_final": lambda: depth_prompts("final_evaluation"),
               "depth_replication": lambda: [{"prompt_id": r["prompt_id"], "text": r["text"], "domain": r["domain"], "ask_type": r["ask_type"]}
                                             for r in read_jsonl(INSTRUMENT_DIR / "depth_prompts_v3.jsonl")]}[spec["prompt_set"]]()
    if "prompt_ids" in spec:
        prompts = [p for p in prompts if p["prompt_id"] in set(spec["prompt_ids"])]
    cells = []
    for c in spec["cells"]:
        cells.append({"cell_id": c["cell_id"], "positions": c.get("positions", "gen"),
                      "steer": [site(int(s["layer"]), s["vector"], float(s["f"]), R) for s in c.get("steer", [])],
                      **({"label": c["label"]} if "label" in c else {})})
    return base_plan(model, stage, prompts, cells, max_new_tokens=spec.get("max_new_tokens", MAX_NEW_TOKENS),
                     spec_file=str(spec_path.relative_to(CONFIG_DIR.parent)), **({"automatic_only": True} if spec.get("automatic_only") else {}))


def finalize_norms(model: str) -> None:
    """Turn the norms-stage generations into the dose unit R_l (mean reply-position residual norm)."""
    rows = read_jsonl(MODEL_DIR / model / "generations" / f"{model}__norms.jsonl")
    layers = sorted(int(k) for k in rows[0]["stats"])
    R = {l: float(np.mean([r["stats"][str(l)]["mean_resid_norm"] for r in rows])) for l in layers}
    sd = {l: float(np.std([r["stats"][str(l)]["mean_resid_norm"] for r in rows], ddof=1)) for l in layers}
    write_json(CONFIG_DIR / model / "resid_norms.json", {
        "model": model,
        "definition": "mean L2 norm of the residual stream after decoder block l-1, averaged over the final prompt position and all generated positions of unsteered replies to the 16 development calibration prompts",
        "n_replies": len(rows),
        "mean_new_tokens": float(np.mean([r["n_new_tokens"] for r in rows])),
        "fraction_ended_with_eos": float(np.mean([r["ended_with_eos"] for r in rows])),
        "mean_words": float(np.mean([r["metrics"]["n_words"] for r in rows])),
        "R_by_layer": {str(l): R[l] for l in layers},
        "between_prompt_sd_by_layer": {str(l): sd[l] for l in layers},
    })
    print("R_l:", {l: round(R[l], 1) for l in layers if l % 4 == 0})
    print("mean new tokens", np.mean([r["n_new_tokens"] for r in rows]), "ended with eos", np.mean([r["ended_with_eos"] for r in rows]),
          "mean words", np.mean([r["metrics"]["n_words"] for r in rows]), "max words", max(r["metrics"]["n_words"] for r in rows))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=list(MODELS))
    ap.add_argument("--stage", required=True)
    ap.add_argument("--finalize-norms", action="store_true")
    args = ap.parse_args()
    if args.finalize_norms:
        finalize_norms(args.model)
        return
    plan = build(args.model, args.stage)
    out = CONFIG_DIR / "plans" / f"{plan['plan_id']}.json"
    write_json(out, plan)
    print(f"{out.name}: {len(plan['prompts'])} prompts x {len(plan['cells'])} cells = {len(plan['prompts']) * len(plan['cells'])} replies, max_new_tokens={plan['max_new_tokens']}")


if __name__ == "__main__":
    main()
