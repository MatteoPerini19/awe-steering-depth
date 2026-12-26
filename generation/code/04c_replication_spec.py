"""Write the stage specification of the study (configs/<model>/stage_rep.json).

Usage:  python 04c_replication_spec.py --model qwen3_4b

Site and dose are those of configs/<model>/final_configuration.json. Seven conditions, all non-baseline conditions at the same perturbation norm:
  baseline    no steering
  awe         awe direction
  joy         joy direction (positive-emotion control; materials/joy_v1)
  curiosity   interest/curiosity direction
  amusement   amusement direction
  random      per-prompt isotropic random direction, orthogonal to the four emotion directions
  signflip    per-prompt sign-flipped mean of the awe extraction pair differences, same orthogonalization
Prompts: the 120 messages of instruments/depth_prompts_v3.jsonl.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import CONFIG_DIR, MODELS, read_json, write_json  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=list(MODELS))
    args = ap.parse_args()
    cfg = read_json(CONFIG_DIR / args.model / "final_configuration.json")
    layers = [int(x) for x in str(cfg["site_layers"]).split("+")]
    f = float(cfg["f_awe"])
    pool = cfg["pooling"]

    def cell(cell_id: str, vector: str | None) -> dict:
        return {"cell_id": cell_id, "positions": cfg["positions"], "steer": [{"layer": l, "vector": vector, "f": f} for l in layers] if vector else []}

    cells = [cell("baseline", None), cell("awe", f"awe_v2__{pool}__meandiff"), cell("joy", f"joy__{pool}__meandiff"),
             cell("curiosity", f"interest_curiosity__{pool}__meandiff"), cell("amusement", f"amusement__{pool}__meandiff"),
             cell("random", "random"), cell("signflip", f"signflip:awe_v2:{pool}")]
    write_json(CONFIG_DIR / args.model / "stage_rep.json", {
        "note": "The 120 messages, seven conditions, with joy as a positive-emotion control.",
        "prompt_set": "depth_replication", "max_new_tokens": 260,
        "configuration": {"layers": layers, "f_per_layer": f, "positions": cfg["positions"], "pooling": pool, "estimator": cfg["estimator"]},
        "cells": cells})
    print(f"{args.model}: stage_rep.json written, layers {layers}, f = {f}, {len(cells)} conditions")


if __name__ == "__main__":
    main()
