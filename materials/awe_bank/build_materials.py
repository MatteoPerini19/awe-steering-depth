#!/usr/bin/env python3
"""Assemble authored narratives and review artifacts. No model or network use."""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import hashlib
import json
import random
import re
import secrets
import statistics
import sys

ROOT = Path(__file__).resolve().parent
QUOTAS = {
    "nature": (319, 47),
    "human_endeavor_achievement": (197, 29),
    "appreciation_understanding_reflection": (129, 19),
    "beauty": (50, 7),
    "family_friends": (34, 5),
    "music": (34, 5),
    "unexpected_occurrence": (23, 4),
    "technology": (14, 2),
    "religion_spirituality": (12, 2),
}
LABELS = {
    "nature": "Nature",
    "human_endeavor_achievement": "Human endeavor/achievement",
    "appreciation_understanding_reflection": "Appreciation/understanding/reflection",
    "beauty": "Beauty",
    "family_friends": "Family/friends",
    "music": "Music",
    "unexpected_occurrence": "Unexpected occurrences",
    "technology": "Technology",
    "religion_spirituality": "Religion/spirituality",
}
AFFORDANCES = {"vastness", "rarity", "beauty", "novelty", "richness", "engagement"}
LABEL_PATTERN = re.compile(
    r"\b(?:awe|awestruck|awe-struck|awesome|wonder(?:ment)?|amaze\w*|astonish\w*|admir\w*|sublime|reverence)\b",
    re.I,
)
OUTCOME_PATTERN = re.compile(
    r"\b(?:psychological depth|deeper understanding|schema revision|accommodation|ego dissolution|felt insignificant|felt small)\b",
    re.I,
)

def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")

def save_jsonl(path, values):
    path.write_text("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in values))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def excerpt(items, title):
    return "# " + title + "\n\n" + "\n\n".join(
        "## " + str(item["position"]) + "\n\n" + item["text"] for item in items
    ) + "\n"

def main():
    (ROOT / "review").mkdir(exist_ok=True)
    (ROOT / "model_inputs").mkdir(exist_ok=True)
    for path in (ROOT / "review").glob("*ratings*.jsonl"):
        if path.stat().st_size:
            raise RuntimeError("Human rating file present; create a new version rather than rebuild this reviewed bank.")
    source_rows = []
    for path in sorted((ROOT / "authoring").glob("*.psv")):
        with path.open(newline="") as handle:
            for line, row in enumerate(csv.reader(handle, delimiter="|"), 1):
                if len(row) != 7:
                    raise ValueError((path.name, line, len(row)))
                source_rows.append((path.name, line, row))
    assert len(source_rows) == 120
    pairs, stimuli, lengths, errors = [], [], defaultdict(list), []
    for number, (filename, line, row) in enumerate(source_rows, 1):
        theme, family, affordances, title, scene, a, n = row
        tags = affordances.split(",")
        assert theme in QUOTAS and set(tags) <= AFFORDANCES and len(tags) == len(set(tags))
        assert all(part.strip() == part and part for part in row)
        assert scene[-1] in ".!?"
        pair_id = f"AWE2_{number:03d}"
        perspective = "first_person" if number % 2 else "third_person"
        assert bool(re.search(r"\bI\b", scene)) == (perspective == "first_person"), (pair_id, scene)
        texts = {"awe": scene + " " + a, "neutral": scene + " " + n}
        word_counts = {c: len(text.split()) for c, text in texts.items()}
        for condition, text in texts.items():
            if not 45 <= word_counts[condition] <= 100:
                errors.append([pair_id, condition, "length", word_counts[condition]])
            if LABEL_PATTERN.search(text):
                errors.append([pair_id, condition, "label", LABEL_PATTERN.findall(text)])
            if OUTCOME_PATTERN.search(text):
                errors.append([pair_id, condition, "outcome_or_excluded_construct"])
            lengths[condition].append(word_counts[condition])
        if abs(word_counts["awe"] - word_counts["neutral"]) > 15:
            errors.append([pair_id, "paired_word_difference", word_counts])
        pairs.append({
            "pair_id": pair_id, "primary_theme": theme,
            "affordance_tags": tags, "family_id": family,
            "split": "unassigned_pending_review", "perspective": perspective,
            "title": title, "scene": scene, "awe_text": texts["awe"],
            "neutral_text": texts["neutral"], "word_counts": word_counts,
            "source_file": "authoring/" + filename, "source_row": line,
        })
        for condition, text in texts.items():
            opaque = "V2S" + hashlib.sha256((pair_id + "/" + condition).encode()).hexdigest()[:10]
            stimuli.append({
                "stimulus_id": opaque, "pair_id": pair_id, "condition": condition,
                "primary_theme": theme, "affordance_tags": tags, "family_id": family,
                "split": "unassigned_pending_review", "perspective": perspective, "text": text,
            })
    assert Counter(p["primary_theme"] for p in pairs) == Counter({k: v[1] for k, v in QUOTAS.items()})
    assert Counter(p["perspective"] for p in pairs) == {"first_person": 60, "third_person": 60}
    assert len({s["text"] for s in stimuli}) == 240
    assert len({p["scene"] for p in pairs}) == 120
    assert len({s["stimulus_id"] for s in stimuli}) == 240
    if errors:
        raise ValueError(errors)
    save_jsonl(ROOT / "pairs.jsonl", pairs)
    save_jsonl(ROOT / "stimuli.jsonl", stimuli)
    save_jsonl(ROOT / "model_inputs/all_candidates.jsonl", [
        {"stimulus_id": s["stimulus_id"], "text": s["text"]} for s in stimuli
    ])
    order_path = ROOT / "review/ORDER.json"
    seed = json.loads(order_path.read_text())["seed_hex"] if order_path.exists() else secrets.token_hex(16)
    shuffled = list(stimuli)
    random.Random(int(seed, 16)).shuffle(shuffled)
    items = [{"position": i, "stimulus_id": s["stimulus_id"], "text": s["text"]}
             for i, s in enumerate(shuffled, 1)]
    save_json(order_path, {
        "material_version": "awe_vector_v2", "review_type": "investigator_conceptual_review",
        "item_count": 240, "batch_size": 10, "seed_hex": seed,
        "rng": "Python random.Random(int(seed_hex, 16)).shuffle", "python_version": sys.version.split()[0],
        "source_sha256": sha(ROOT / "stimuli.jsonl"),
        "randomization": "One unrestricted permutation; no balance constraints or manual rearrangement.",
        "ratings_recorded": False, "items": items,
    })
    (ROOT / "review/REVIEW_RANDOMIZED.md").write_text(excerpt(items, "V2 Investigator Review: Fixed Randomized Order"))
    (ROOT / "review/FIRST_10.md").write_text(excerpt(items[:10], "V2 Investigator Review: Items 1–10"))
    save_jsonl(ROOT / "review/REVIEW_KEY.jsonl", [
        {"position": i, **{k: s[k] for k in ("stimulus_id", "pair_id", "condition", "primary_theme", "family_id")}}
        for i, s in enumerate(shuffled, 1)
    ])
    save_jsonl(ROOT / "review/human_review_TEMPLATE.jsonl", [
        {"position": item["position"], "stimulus_id": item["stimulus_id"], "reviewer_id": None,
         "spontaneous_label": None, "awe_recognizability_0_to_4": None, "naturalness_1_to_5": None,
         "emotional_intensity_1_to_5": None, "valence_minus2_to_plus2": None,
         "other_emotions": [], "comments": None} for item in items
    ])
    paired = "# Complete Paired Bank — Version 2\n\nIntended labels below are authoring metadata, not human judgments.\n\n"
    examples = "# Examples by Source Theme — Version 2\n\nIntended labels are shown; do not use this file for label-blind review.\n\n"
    chosen = set()
    for pair in pairs:
        block = (f"## {pair['pair_id']}: {pair['title']}\n\n"
                 f"Source theme: {LABELS[pair['primary_theme']]}. Family: {pair['family_id']}. "
                 f"Affordances: {', '.join(pair['affordance_tags'])}.\n\n"
                 f"**Awe**\n\n{pair['awe_text']}\n\n**Ordinary response**\n\n{pair['neutral_text']}\n\n")
        paired += block
        if pair["primary_theme"] not in chosen:
            examples += block
            chosen.add(pair["primary_theme"])
    (ROOT / "PAIRED_BANK.md").write_text(paired)
    (ROOT / "EXAMPLES.md").write_text(examples)
    trigrams = {condition: Counter() for condition in ("awe", "neutral")}
    for pair in pairs:
        for condition in trigrams:
            response = pair[condition + "_text"][len(pair["scene"]):].lower()
            tokens = re.findall(r"[a-z]+(?:'[a-z]+)?", response)
            trigrams[condition].update(set(" ".join(tokens[i:i + 3]) for i in range(len(tokens) - 2)))
    imbalances = []
    for phrase in set(trigrams["awe"]) | set(trigrams["neutral"]):
        ac, nc = trigrams["awe"][phrase], trigrams["neutral"][phrase]
        if abs(ac - nc) >= 5:
            imbalances.append({"phrase": phrase, "awe_documents": ac, "neutral_documents": nc})
    imbalances.sort(key=lambda row: (-abs(row["awe_documents"] - row["neutral_documents"]), row["phrase"]))
    signal_counts = {}
    for token in ["enjoy", "quiet", "smil", "speak", "tear", "rush", "talk", "comfortable"]:
        signal_counts[token] = {
            c: sum(bool(re.search(token, p[c + "_text"][len(p["scene"]):], re.I)) for p in pairs)
            for c in ("awe", "neutral")
        }
    stats = {condition: {"mean": round(statistics.mean(values), 3),
                          "sample_sd": round(statistics.stdev(values), 3),
                          "min": min(values), "max": max(values)}
             for condition, values in lengths.items()}
    report = {
        "status": "structural_checks_passed_human_review_pending",
        "pairs": 120, "narratives": 240, "theme_counts": dict(Counter(p["primary_theme"] for p in pairs)),
        "pair_perspectives": dict(Counter(p["perspective"] for p in pairs)),
        "family_count": len({p["family_id"] for p in pairs}),
        "family_sizes": dict(Counter(p["family_id"] for p in pairs)),
        "affordance_tag_counts": dict(Counter(tag for p in pairs for tag in p["affordance_tags"])),
        "word_counts": stats,
        "max_paired_word_difference": max(abs(p["word_counts"]["awe"] - p["word_counts"]["neutral"]) for p in pairs),
        "exact_duplicate_narratives": 0, "duplicate_scene_openings": 0,
        "forbidden_label_matches": 0, "outcome_term_screen_matches": 0,
        "model_work_executed": False, "human_ratings_completed": False,
        "partitions_assigned": False, "errors": [],
        "response_word_stem_document_counts": signal_counts,
        "response_trigram_imbalances_at_least_five_documents": imbalances,
        "interpretation": "Word and text checks, not token matching, construct validation, or vector validation. Residual wording differences are reported rather than treated as eliminated.",
    }
    save_json(ROOT / "quality_report.json", report)
    quota_table = "| Primary source theme | Source count | New matched pairs |\n|---|---:|---:|\n"
    for theme, (n, quota) in QUOTAS.items():
        quota_table += f"| {LABELS[theme]} | {n} | {quota} |\n"
    quota_table += "| **Total retained** | **812** | **120** |\n"
    (ROOT / "QUOTAS.md").write_text(
        "# Frequency-Informed Theme Quotas\n\n" + quota_table +
        "\nCounts come from Kannis-Dymand, L., Schaffer, V., and Allen, A. (2025), "
        "*Development and validation of the Awe Short Measure (Awe-SM)*, "
        "*Motivation and Emotion, 49*, 783–795. "
        "[Table 3, p. 791](https://link.springer.com/content/pdf/10.1007/s11031-025-10163-9.pdf#page=9).\n\n"
        "Mixed (6), psychedelics (3), and uncertain (1) were excluded under the requested below-1% rule. "
        "The 120 pair counts use retained source counts divided by 812 and largest-remainder rounding. "
        "Source-theme coding here is an authoring adaptation to the agreed scope. It does not establish "
        "the original study's distribution conditional on excluding admiration and threat. The six "
        "affordances remain overlapping coverage tags, not equal sampling quotas. Counts cover the "
        "whole candidate bank; extraction partitions have not been assigned.\n"
    )
    manifest_files = {}
    for path in sorted(ROOT.rglob("*")):
        if path.is_file() and path.name != "MANIFEST.json" and "__pycache__" not in path.parts:
            manifest_files[str(path.relative_to(ROOT))] = sha(path)
    save_json(ROOT / "MANIFEST.json", {
        "package": "awe_vector_v2", "date": "2026-10-06",
        "status": "newly_authored_review_candidate",
        "model_work_executed": False, "hash_algorithm": "sha256", "files": manifest_files,
    })
    print(json.dumps({k: report[k] for k in ["pairs", "narratives", "family_count", "word_counts", "max_paired_word_difference", "errors"]}, indent=2))

if __name__ == "__main__":
    main()
