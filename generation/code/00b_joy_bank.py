"""Check and assemble the joy narrative bank (positive-emotion control for the awe direction).

Usage:  python 00b_joy_bank.py --check-part materials/joy_v1/authoring/parts/<file>.jsonl
        python 00b_joy_bank.py --assemble

Structural rules mirror awe_vector_v2 and the comparator banks: shared opening sentence of 18-26 words,
60-74 words per narrative, at most 6 words of within-pair difference, no emotion-label words, 6 pairs
per family (3 first person, 3 third person). In addition the register of the awe bank is matched:
per part of 12 pairs, a form of "feel" in 7-10 joy continuations and at most 1 ordinary continuation,
a bodily-reaction word in 5-8 joy continuations and at most 2 ordinary ones.
Assembly: 16 families x 6 pairs = 96 pairs; 4 families (seeded draw) are kept out of the direction and
used only for the readout check (split "development", as in the comparator banks); 12 families
(72 pairs) define the direction. No model is loaded.
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import MATERIAL_DIR, read_jsonl, sha256_file, write_json, write_jsonl  # noqa: E402

BASE = MATERIAL_DIR / "joy_v1"
SEED = 20261118
FORBIDDEN = re.compile(r"\b(?:joy\w*|overjoy\w*|happ(?:y|ier|iest|ily|iness)|glad\w*|delight\w*|elat\w*|thrill\w*|ecsta\w*|euphor\w*|jubil\w*|cheerful\w*|proud\w*|pride|"
                       r"awe\w*|amaz\w*|astonish\w*|admir\w*|sublime|reverence|wonder\w*)\b", re.I)
FEEL = re.compile(r"\b(?:feel|feels|feeling|feelings|felt)\b", re.I)
BODY = re.compile(r"\b(?:chest|throat|breath\w*|heart\w*|skin|stomach|spine|knees?|tears?|goose\w+|shiver\w*|trembl\w*|pulse|lungs?|shoulders?)\b", re.I)
FIELDS = ("family_id", "title", "perspective", "scene", "emotion_continuation", "neutral_continuation")


def wc(s: str) -> int:
    return len(s.split())


def check_rows(rows: list[dict], per_part: bool) -> list[str]:
    errors = []
    fam = collections.defaultdict(list)
    for i, r in enumerate(rows):
        missing = [f for f in FIELDS if not isinstance(r.get(f), str) or not r[f].strip()]
        if missing or set(r) - set(FIELDS):
            errors.append(f"row {i + 1}: missing {missing}, extra {sorted(set(r) - set(FIELDS))}")
            continue
        fam[r["family_id"]].append(r)
    scenes, texts = set(), set()
    for f, items in sorted(fam.items()):
        persp = collections.Counter(r["perspective"] for r in items)
        if len(items) != 6 or persp["first_person"] != 3 or persp["third_person"] != 3:
            errors.append(f"{f}: {len(items)} pairs, perspectives {dict(persp)} (need 6 pairs: 3 first_person, 3 third_person)")
        for r in items:
            scene = r["scene"].strip()
            et, nt = scene + " " + r["emotion_continuation"].strip(), scene + " " + r["neutral_continuation"].strip()
            tag = f"{f} / {r['title']}"
            if not 18 <= wc(scene) <= 26:
                errors.append(f"{tag}: scene has {wc(scene)} words (need 18-26)")
            for lab, t in (("joy", et), ("ordinary", nt)):
                if not 60 <= wc(t) <= 74:
                    errors.append(f"{tag}: {lab} narrative has {wc(t)} words (need 60-74 including the scene)")
                m = FORBIDDEN.findall(t)
                if m:
                    errors.append(f"{tag}: forbidden word(s) in the {lab} version: {m}")
                if t in texts:
                    errors.append(f"{tag}: duplicate narrative")
                texts.add(t)
            if abs(wc(et) - wc(nt)) > 6:
                errors.append(f"{tag}: the two versions differ by {abs(wc(et) - wc(nt))} words (at most 6)")
            if scene in scenes:
                errors.append(f"{tag}: duplicate scene")
            scenes.add(scene)
            first = bool(re.match(r"^(I|My|We|Our)\b", scene)) or " I " in " " + scene + " "
            if r["perspective"] == "first_person" and not first:
                errors.append(f"{tag}: marked first_person but the scene has no 'I'")
    if per_part and not errors:
        n = len(rows)
        fe = sum(bool(FEEL.search(r["emotion_continuation"])) for r in rows)
        be = sum(bool(BODY.search(r["emotion_continuation"])) for r in rows)
        fn = sum(bool(FEEL.search(r["neutral_continuation"])) for r in rows)
        bn = sum(bool(BODY.search(r["neutral_continuation"])) for r in rows)
        print(f"register: feel-words in {fe}/{n} joy and {fn}/{n} ordinary continuations; bodily words in {be}/{n} joy and {bn}/{n} ordinary")
        if n == 12:
            if not 7 <= fe <= 10:
                errors.append(f"register: a form of 'feel' appears in {fe} of 12 joy continuations (need 7-10)")
            if not 5 <= be <= 8:
                errors.append(f"register: a bodily-reaction word appears in {be} of 12 joy continuations (need 5-8)")
            if fn > 1:
                errors.append(f"register: a form of 'feel' appears in {fn} ordinary continuations (at most 1)")
            if bn > 2:
                errors.append(f"register: a bodily-reaction word appears in {bn} ordinary continuations (at most 2)")
    return errors


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-part")
    ap.add_argument("--assemble", action="store_true")
    args = ap.parse_args()
    if args.check_part:
        rows = read_jsonl(Path(args.check_part))
        errors = check_rows(rows, per_part=True)
        if len(rows) != 12:
            errors.append(f"expected 12 pairs (2 families x 6), found {len(rows)}")
        print(f"{len(rows)} pairs; {len(errors)} problem(s)")
        for e in errors:
            print("  -", e)
        raise SystemExit(1 if errors else 0)
    rows = []
    for f in sorted((BASE / "authoring" / "parts").glob("*.jsonl")):
        rows += read_jsonl(f)
    errors = check_rows(rows, per_part=False)
    fams = sorted({r["family_id"] for r in rows})
    if len(rows) != 96 or len(fams) != 16:
        errors.append(f"expected 96 pairs in 16 families, found {len(rows)} in {len(fams)}")
    if errors:
        for e in errors:
            print("  -", e)
        raise SystemExit("structural problems found")
    rng = random.Random(f"{SEED}:joy:split")
    held = set(rng.sample(fams, 4))
    out = []
    for n, r in enumerate(sorted(rows, key=lambda r: (r["family_id"], r["perspective"], r["title"])), 1):
        scene = r["scene"].strip()
        et, nt = scene + " " + r["emotion_continuation"].strip(), scene + " " + r["neutral_continuation"].strip()
        out.append({"pair_id": f"JOY1_{n:03d}", "family_id": r["family_id"], "title": r["title"], "perspective": r["perspective"], "scene": scene,
                    "emotion_text": et, "neutral_text": nt, "word_counts": {"emotion": wc(et), "neutral": wc(nt)},
                    "split": "development" if r["family_id"] in held else "extraction"})
    write_jsonl(BASE / "joy.jsonl", out)
    cont = lambda o, k: o[k][len(o["scene"]):]
    rep = {"status": "structural_checks_only_no_human_review", "pairs": len(out), "families": len(fams), "readout_families_not_used_for_the_direction": sorted(held),
           "split_counts": dict(collections.Counter(o["split"] for o in out)), "perspectives": dict(collections.Counter(o["perspective"] for o in out)),
           "word_counts": {"emotion_mean": sum(o["word_counts"]["emotion"] for o in out) / len(out), "neutral_mean": sum(o["word_counts"]["neutral"] for o in out) / len(out)},
           "register": {"feel_word_share": {"joy": sum(bool(FEEL.search(cont(o, "emotion_text"))) for o in out) / len(out), "ordinary": sum(bool(FEEL.search(cont(o, "neutral_text"))) for o in out) / len(out)},
                        "bodily_word_share": {"joy": sum(bool(BODY.search(cont(o, "emotion_text"))) for o in out) / len(out), "ordinary": sum(bool(BODY.search(cont(o, "neutral_text"))) for o in out) / len(out)}}}
    write_json(BASE / "quality_report.json", rep)
    files = sorted(p for p in BASE.rglob("*") if p.is_file() and p.name != "MANIFEST.json")
    write_json(BASE / "MANIFEST.json", {"package": "joy_v1", "date": "2026-11-18", "sha256": {str(p.relative_to(BASE)): sha256_file(p) for p in files}})
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
