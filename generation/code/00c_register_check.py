"""How closely does the joy bank match the register of the awe bank? A description of wording only.

Usage:  python 00c_register_check.py

All figures concern the continuation of each narrative, i.e. the text after the shared scene sentence.
  * share of emotional and of ordinary continuations that contain a form of "feel", a bodily-reaction
    word, a spoken line (a double quotation mark), and a few other markers, per bank;
  * a wording classifier trained on awe versus ordinary continuations of the awe bank (binary word
    counts, words that occur in at least two texts, logistic regression with C = 1), applied unchanged
    to the joy, amusement and curiosity banks: AUC and paired accuracy for emotional versus ordinary.
No model activations are involved. Writes materials/joy_v1/register_check.json.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import MATERIAL_DIR, V2_DIR, read_jsonl, write_json  # noqa: E402

MARKERS = {
    "a form of feel": r"\b(?:feel|feels|feeling|feelings|felt)\b",
    "a bodily-reaction word": r"\b(?:chest|throat|breath\w*|heart\w*|skin|stomach|spine|knees?|tears?|goose\w+|shiver\w*|trembl\w*|pulse|lungs?|shoulders?)\b",
    "a spoken line": r'"',
    "smile or grin": r"\b(?:smil\w*|grin\w*)\b",
    "laugh": r"\blaugh\w*",
    "whisper or soft voice": r"\b(?:whisper\w*|softly|quiet\w*|hush\w*|murmur\w*)\b",
    "sudden": r"\bsudden\w*",
    "seem": r"\bseem\w*",
    "whole": r"\bwhole\b",
    "almost": r"\balmost\b",
}


def bank(name: str) -> tuple[list[str], list[str]]:
    if name == "awe":
        rows = read_jsonl(V2_DIR / "pairs.jsonl")
        return [r["awe_text"][len(r["scene"]):] for r in rows], [r["neutral_text"][len(r["scene"]):] for r in rows]
    sub = "joy_v1" if name == "joy" else "comparators_v1"
    rows = read_jsonl(MATERIAL_DIR / sub / f"{name}.jsonl")
    return [r["emotion_text"][len(r["scene"]):] for r in rows], [r["neutral_text"][len(r["scene"]):] for r in rows]


def main() -> None:
    banks = {b: bank(b) for b in ("awe", "joy", "amusement", "interest_curiosity")}
    out: dict = {"note": "Wording of the continuations only (text after the shared scene sentence).", "n_pairs": {b: len(e) for b, (e, n) in banks.items()}, "share_of_continuations_containing": {}}
    for label, rx in MARKERS.items():
        out["share_of_continuations_containing"][label] = {b: {"emotional": float(np.mean([bool(re.search(rx, t, re.I)) for t in e])), "ordinary": float(np.mean([bool(re.search(rx, t, re.I)) for t in n]))}
                                                            for b, (e, n) in banks.items()}
    ae, an = banks["awe"]
    vec = CountVectorizer(lowercase=True, binary=True, min_df=2)
    X = vec.fit_transform(ae + an)
    clf = LogisticRegression(C=1.0, max_iter=2000).fit(X, np.r_[np.ones(len(ae)), np.zeros(len(an))])
    out["awe_trained_wording_classifier"] = {"specification": "binary word counts, min_df = 2, logistic regression C = 1, trained on all awe versus ordinary continuations of the awe bank", "applied_to": {}}
    for b in ("joy", "amusement", "interest_curiosity"):
        e, n = banks[b]
        p = clf.predict_proba(vec.transform(e + n))[:, 1]
        out["awe_trained_wording_classifier"]["applied_to"][b] = {"auc_emotional_over_ordinary": float(roc_auc_score(np.r_[np.ones(len(e)), np.zeros(len(n))], p)),
                                                                   "paired_accuracy": float(np.mean(p[:len(e)] > p[len(e):]))}
    write_json(MATERIAL_DIR / "joy_v1" / "register_check.json", out)
    for label in MARKERS:
        s = out["share_of_continuations_containing"][label]
        print(f"{label:24s}" + " | ".join(f"{b}: {s[b]['emotional']:.2f} / {s[b]['ordinary']:.2f}" for b in banks))
    for b, v in out["awe_trained_wording_classifier"]["applied_to"].items():
        print(f"awe-trained classifier on {b}: AUC {v['auc_emotional_over_ordinary']:.2f}, paired accuracy {v['paired_accuracy']:.2f}")


if __name__ == "__main__":
    main()
