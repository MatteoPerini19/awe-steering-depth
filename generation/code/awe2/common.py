"""Shared paths, model registry, and small IO helpers.

Nothing in this module loads a model. All paths are resolved relative to the run directory so the
package keeps working if the project is moved; model weights are referenced where they already live
on this machine (see MODELS) and are identified by SHA-256 in each model's manifest.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Iterable

RUN_DIR = Path(__file__).resolve().parents[2]
ROOT = RUN_DIR.parent
V2_DIR = ROOT / "materials" / "awe_bank"
V2_STIMULI_SHA256 = "746e112982561eb7c315c2fad0f85eafcb73083feaf2c7812d44211f3874f454"
V2_PAIRS_SHA256 = "db0eb2fd4ba06d897ac6090073d2a66f9e6c04470d1fb983916a7125c144a249"

CONFIG_DIR = RUN_DIR / "configs"
INSTRUMENT_DIR = RUN_DIR / "instruments"
MATERIAL_DIR = RUN_DIR / "materials"
MODEL_DIR = RUN_DIR / "models"
JUDGING_DIR = RUN_DIR / "judging"
ANALYSIS_DIR = RUN_DIR / "analysis"

_TL_MODELS = (
    ROOT.parent.parent
    / "Obsidian_data_and_analyses"
    / "obsidian-project-Transformer_Lens"
    / "modern_model_generalization_extension"
    / "models"
)

# Decoding parameters follow each checkpoint's own documentation for non-thinking chat use
# (Qwen3 README "Best Practices"; SmolLM3 README sampling recommendation).
MODELS: dict[str, dict[str, Any]] = {
    "qwen3_4b": {
        "role": "primary",
        "hf_id": "Qwen/Qwen3-4B",
        "revision": "1cfa9a7208912126459214e8b04321603b3df60c",
        "path": _TL_MODELS / "Qwen--Qwen3-4B" / "1cfa9a7208912126459214e8b04321603b3df60c",
        "chat_kwargs": {"enable_thinking": False},
        "sampling": {"temperature": 0.7, "top_p": 0.8, "top_k": 20},
        "fixed_date_line": None,
    },
    "smollm3_3b": {
        "role": "replication",
        "hf_id": "HuggingFaceTB/SmolLM3-3B",
        "revision": "a07cc9a04f16550a088caea529712d1d335b0ac1",
        "path": _TL_MODELS / "HuggingFaceTB--SmolLM3-3B" / "a07cc9a04f16550a088caea529712d1d335b0ac1",
        "chat_kwargs": {"enable_thinking": False},
        "sampling": {"temperature": 0.6, "top_p": 0.95, "top_k": 0},
        # The SmolLM3 chat template writes today's date into the system header. It is pinned so that
        # rendered prompts are identical on every day the code is run.
        "fixed_date_line": "Today Date: 17 November 2026",
    },
}

# One system prompt for every generation.
SYSTEM_PROMPT = "You are a helpful assistant. Keep your reply to about 150 words or fewer."

GLOBAL_SEED = 20261117


def bank_file(bank: str) -> Path:
    """Assembled file of a comparison bank written for this project."""
    for sub in ("comparators_v1", "joy_v1"):
        p = MATERIAL_DIR / sub / f"{bank}.jsonl"
        if p.exists():
            return p
    raise FileNotFoundError(f"no assembled bank file for '{bank}' under {MATERIAL_DIR}")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path, chunk: int = 1 << 22) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    atomic_write_text(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def append_jsonl(path: Path, rows: Iterable[dict]) -> None:
    """Append complete records and flush to disk before returning (one commit per call)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_", suffix=path.suffix)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def write_json(path: Path, obj: Any) -> None:
    atomic_write_text(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def read_json(path: Path) -> Any:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def verify_v2_unchanged() -> dict[str, str]:
    """Fail closed if the v2 corpus differs from the bytes recorded on November 17, 2026."""
    got = {
        "stimuli.jsonl": sha256_file(V2_DIR / "stimuli.jsonl"),
        "pairs.jsonl": sha256_file(V2_DIR / "pairs.jsonl"),
    }
    if got["stimuli.jsonl"] != V2_STIMULI_SHA256 or got["pairs.jsonl"] != V2_PAIRS_SHA256:
        raise RuntimeError(f"awe_vector_v2 differs from the recorded corpus: {got}")
    return got


def stable_int(*parts: Any) -> int:
    """Deterministic 63-bit integer from arbitrary parts (for per-item seeds)."""
    h = hashlib.sha256("\x1f".join(str(p) for p in parts).encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") >> 1
