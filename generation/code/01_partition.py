"""Assign the 120 v2 pairs to extraction / development / held-out partitions by related-event family.

Rules:
  * Whole families move together, so both members of a matched pair and all related events share a
    partition. No text or ID in awe_vector_v2 is modified; this script only writes configs/.
  * Target sizes are 72 / 24 / 24 pairs (the allocation proposed in October), approached as closely
    as family sizes allow.
  * Each of the three large themes (nature, human endeavor, appreciation/reflection) must appear in
    every partition. Themes with a single family cannot be split and go wherever the loss is lowest.
  * Among assignments satisfying these rules, a seeded random search picks the one that minimizes
        4 * sum_p (n_p - target_p)^2
      +     sum_theme sum_p (n_theme,p - share_p * n_theme)^2
      +     sum_p (first_person_p - third_person_p)^2
    i.e. size first, then theme proportionality and narrative-perspective balance.
  * The search uses no model output and no review data. The four narratives flagged in review are only
    reported per partition afterwards (they stay in the bank).
"""
from __future__ import annotations

import collections
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import CONFIG_DIR, ROOT, V2_DIR, read_jsonl, verify_v2_unchanged, write_json  # noqa: E402

SEED = 20261117
N_CANDIDATES = 400_000
PARTS = ("extraction", "development", "heldout")
TARGET = {"extraction": 72, "development": 24, "heldout": 24}
SHARE = {p: TARGET[p] / 120 for p in PARTS}
BIG_THEMES = ("nature", "human_endeavor_achievement", "appreciation_understanding_reflection")


def main() -> None:
    hashes = verify_v2_unchanged()
    pairs = read_jsonl(V2_DIR / "pairs.jsonl")
    fams: dict[str, list[dict]] = collections.OrderedDict()
    for p in pairs:
        fams.setdefault(p["family_id"], []).append(p)
    fam_ids = list(fams)
    fam_theme = {f: fams[f][0]["primary_theme"] for f in fam_ids}
    fam_n = {f: len(fams[f]) for f in fam_ids}
    fam_first = {f: sum(p["perspective"] == "first_person" for p in fams[f]) for f in fam_ids}
    theme_n = collections.Counter(p["primary_theme"] for p in pairs)

    def loss(assign: dict[str, str]) -> float | None:
        n = collections.Counter()
        tn = collections.Counter()
        first = collections.Counter()
        for f, part in assign.items():
            n[part] += fam_n[f]
            tn[(fam_theme[f], part)] += fam_n[f]
            first[part] += fam_first[f]
        for th in BIG_THEMES:
            if any(tn[(th, part)] == 0 for part in PARTS):
                return None
        size = sum((n[p] - TARGET[p]) ** 2 for p in PARTS)
        theme = sum((tn[(th, p)] - SHARE[p] * theme_n[th]) ** 2 for th in theme_n for p in PARTS)
        persp = sum((2 * first[p] - n[p]) ** 2 for p in PARTS)
        return 4 * size + theme + persp

    rng = random.Random(SEED)
    weights = [SHARE[p] for p in PARTS]
    best, best_loss, n_valid = None, float("inf"), 0
    for _ in range(N_CANDIDATES):
        assign = {f: rng.choices(PARTS, weights)[0] for f in fam_ids}
        l = loss(assign)
        if l is None:
            continue
        n_valid += 1
        if l < best_loss - 1e-12:
            best, best_loss = assign, l
    assert best is not None

    flagged_ids = {"V2Se7e14013a6", "V2S21fa1e8729", "V2S3adefe1f30", "V2Sd522838f46"}
    stim = read_jsonl(V2_DIR / "stimuli.jsonl")
    flagged_pairs = sorted({s["pair_id"] for s in stim if s["stimulus_id"] in flagged_ids})

    pair_part = {p["pair_id"]: best[p["family_id"]] for p in pairs}
    summary = {}
    for part in PARTS:
        ps = [p for p in pairs if pair_part[p["pair_id"]] == part]
        summary[part] = {
            "n_pairs": len(ps),
            "n_narratives": 2 * len(ps),
            "families": sorted({p["family_id"] for p in ps}),
            "themes": dict(collections.Counter(p["primary_theme"] for p in ps)),
            "first_person_pairs": sum(p["perspective"] == "first_person" for p in ps),
            "third_person_pairs": sum(p["perspective"] == "third_person" for p in ps),
            "pairs_with_a_narrative_flagged_in_review": [x for x in flagged_pairs if pair_part[x] == part],
        }
    out = {
        "material_version": "awe_vector_v2",
        "source_sha256": hashes,
        "created": "2026-11-17",
        "rule": "family-level seeded search; see module docstring of code/01_partition.py",
        "seed": SEED,
        "n_candidates": N_CANDIDATES,
        "n_valid_candidates": n_valid,
        "loss": best_loss,
        "target_pairs": TARGET,
        "family_partition": best,
        "pair_partition": pair_part,
        "summary": summary,
        "flagged_in_review": {"stimulus_ids": sorted(flagged_ids), "pair_ids": flagged_pairs,
                              "note": "Flags from the incomplete interactive review (0/240 completed ratings). Items are retained as instructed; a sensitivity analysis recomputes the direction without these pairs."},
    }
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    write_json(CONFIG_DIR / "partitions_awe_v2.json", out)
    for part in PARTS:
        s = summary[part]
        print(f"{part:12s} pairs={s['n_pairs']:3d} first/third={s['first_person_pairs']}/{s['third_person_pairs']} flagged={s['pairs_with_a_narrative_flagged_in_review']}")
        print("   families:", ", ".join(s["families"]))
        print("   themes:", s["themes"])
    print("loss", best_loss, "valid candidates", n_valid, "->", (CONFIG_DIR / "partitions_awe_v2.json").relative_to(ROOT))


if __name__ == "__main__":
    main()
