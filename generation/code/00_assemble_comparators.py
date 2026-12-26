"""Validate and assemble the comparator narrative banks (interest/curiosity, amusement).

Reads   materials/comparators_v1/authoring/<bank>.jsonl   (authored and editorially reviewed rows)
Writes  materials/comparators_v1/<bank>.jsonl             (assembled pairs with IDs, texts, split)
        materials/comparators_v1/quality_report.json
        materials/comparators_v1/MANIFEST.json

Structural rules mirror awe_vector_v2: shared opening sentence, 60-74 words per narrative, at most 6
words of within-pair difference, no emotion-label words. Two of the eight families of each bank
(seeded draw) form a development split for the readout check; six define the direction.
No model is loaded. The v2 corpus is not read or written.
"""
from __future__ import annotations

import collections
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import GLOBAL_SEED, MATERIAL_DIR, read_jsonl, sha256_file, write_json, write_jsonl  # noqa: E402

BANKS = {"interest_curiosity": "IC1", "amusement": "AM1"}
COMMON_FORBIDDEN = r"awe\w*|amaz\w*|astonish\w*|admir\w*|sublime|reverence"
FORBIDDEN = {
    "interest_curiosity": re.compile(rf"\b(?:curio\w*|interest\w*|intrigu\w*|fascinat\w*|wonder\w*|inquisitive\w*|puzzled|{COMMON_FORBIDDEN})\b", re.I),
    "amusement": re.compile(rf"\b(?:amus\w*|funn\w*|hilari\w*|humor\w*|humour\w*|comic\w*|ridiculous\w*|{COMMON_FORBIDDEN})\b", re.I),
}


def wc(s: str) -> int:
    return len(s.split())


def main() -> None:
    base = MATERIAL_DIR / "comparators_v1"
    report: dict = {"status": "structural_checks_only_no_human_review", "banks": {}}
    all_ok = True
    for bank, prefix in BANKS.items():
        rows = read_jsonl(base / "authoring" / f"{bank}.jsonl")
        errors = []
        fam = collections.defaultdict(list)
        for r in rows:
            fam[r["family_id"]].append(r)
        if len(rows) != 48:
            errors.append(f"expected 48 pairs, found {len(rows)}")
        if len(fam) != 8:
            errors.append(f"expected 8 families, found {len(fam)}")
        fam_ids = sorted(fam)
        rng = random.Random(f"{GLOBAL_SEED}:{bank}:split")
        dev_fams = set(rng.sample(fam_ids, 2))
        out, scenes, texts = [], set(), set()
        n = 0
        for f in fam_ids:
            persp = collections.Counter(r["perspective"] for r in fam[f])
            if len(fam[f]) != 6 or persp["first_person"] != 3 or persp["third_person"] != 3:
                errors.append(f"{f}: {len(fam[f])} pairs, perspectives {dict(persp)}")
            for r in fam[f]:
                n += 1
                pid = f"{prefix}_{n:03d}"
                scene = r["scene"].strip()
                et = scene + " " + r["emotion_continuation"].strip()
                nt = scene + " " + r["neutral_continuation"].strip()
                we, wn, ws = wc(et), wc(nt), wc(scene)
                if not (18 <= ws <= 26):
                    errors.append(f"{pid} ({r['title']}): scene has {ws} words")
                for lab, w in (("emotion", we), ("neutral", wn)):
                    if not (60 <= w <= 74):
                        errors.append(f"{pid} ({r['title']}): {lab} narrative has {w} words")
                if abs(we - wn) > 6:
                    errors.append(f"{pid} ({r['title']}): paired difference {abs(we - wn)} words")
                for lab, t in (("emotion", et), ("neutral", nt)):
                    m = FORBIDDEN[bank].findall(t)
                    if m:
                        errors.append(f"{pid} ({r['title']}): forbidden word(s) in {lab}: {m}")
                if scene in scenes:
                    errors.append(f"{pid}: duplicate scene")
                scenes.add(scene)
                for t in (et, nt):
                    if t in texts:
                        errors.append(f"{pid}: duplicate narrative")
                    texts.add(t)
                out.append({"pair_id": pid, "family_id": f, "title": r["title"], "perspective": r["perspective"], "scene": scene,
                            "emotion_text": et, "neutral_text": nt, "word_counts": {"emotion": we, "neutral": wn},
                            "split": "development" if f in dev_fams else "extraction"})
        we_all = [o["word_counts"]["emotion"] for o in out]
        wn_all = [o["word_counts"]["neutral"] for o in out]
        report["banks"][bank] = {
            "pairs": len(out), "narratives": 2 * len(out), "families": len(fam_ids), "development_families": sorted(dev_fams),
            "split_counts": dict(collections.Counter(o["split"] for o in out)),
            "perspectives": dict(collections.Counter(o["perspective"] for o in out)),
            "word_counts": {"emotion_mean": sum(we_all) / len(we_all), "neutral_mean": sum(wn_all) / len(wn_all),
                            "min": min(we_all + wn_all), "max": max(we_all + wn_all),
                            "max_paired_difference": max(abs(a - b) for a, b in zip(we_all, wn_all))},
            "errors": errors,
        }
        if errors:
            all_ok = False
            print(f"{bank}: {len(errors)} structural problems")
            for e in errors:
                print("   ", e)
        else:
            write_jsonl(base / f"{bank}.jsonl", out)
            print(f"{bank}: OK, {len(out)} pairs, dev families {sorted(dev_fams)}, words emotion/neutral mean "
                  f"{report['banks'][bank]['word_counts']['emotion_mean']:.1f}/{report['banks'][bank]['word_counts']['neutral_mean']:.1f}")
    write_json(base / "quality_report.json", report)
    if all_ok:
        files = sorted(p for p in base.rglob("*") if p.is_file() and p.name != "MANIFEST.json")
        write_json(base / "MANIFEST.json", {"package": "comparators_v1", "date": "2026-11-17",
                                            "sha256": {str(p.relative_to(base)): sha256_file(p) for p in files}})
    else:
        raise SystemExit("structural problems found; fix the authoring files and rerun")


if __name__ == "__main__":
    main()
