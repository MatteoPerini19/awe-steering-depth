"""Cosines between the emotion directions at the steered layers (writes analysis/joy_vector_cosines.json).

Usage:  python 03b_joy_cosines.py

Reads the saved unit directions (models/<model>/vectors/<bank>__post__meandiff.npy, one row per layer)
of the awe, joy, amusement and interest/curiosity banks and reports their pairwise cosines at the
layers that are steered (Qwen3-4B: 24; SmolLM3-3B: 16 and 17), and the range of the awe-joy cosine
over all layers. First computed on November 18 at 01:52, before generation; saved as a script afterwards.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import ANALYSIS_DIR, CONFIG_DIR, MODEL_DIR, MODELS, read_json, write_json  # noqa: E402

BANKS = ("awe_v2", "joy", "amusement", "interest_curiosity")


def main() -> None:
    out = {}
    for m in MODELS:
        layers = [int(x) for x in str(read_json(CONFIG_DIR / m / "final_configuration.json")["site_layers"]).split("+")]
        V = {b: np.load(MODEL_DIR / m / "vectors" / f"{b}__post__meandiff.npy") for b in BANKS}
        cos = lambda a, b, l: float(V[a][l] @ V[b][l] / (np.linalg.norm(V[a][l]) * np.linalg.norm(V[b][l])))
        res = {f"L{l}:{a}~{b}": round(cos(a, b, l), 4) for l in layers for i, a in enumerate(BANKS) for b in BANKS[i + 1:]}
        allc = [cos("awe_v2", "joy", l) for l in range(1, V["joy"].shape[0])]
        out[m] = {"cosines_at_steered_layers": res, "awe_joy_cosine_range_all_layers": [round(min(allc), 3), round(max(allc), 3)]}
    ANALYSIS_DIR.mkdir(exist_ok=True)
    write_json(ANALYSIS_DIR / "joy_vector_cosines.json", out)
    for m, v in out.items():
        print(m, {k: x for k, x in v["cosines_at_steered_layers"].items() if "awe_v2" in k})


if __name__ == "__main__":
    main()
