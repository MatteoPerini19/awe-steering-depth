# Material Specification — V2

## Canonical material and derived artifacts

Eight pipe-delimited authoring files contain new, item-specific prose. Each row has one primary source theme, a related-event family ID, affordance tags, an editorial title, a shared opening scene, an awe continuation, and an ordinary-response continuation. No generic response template supplies the individual endings. The standard-library build script assembles and checks this text; it loads no model and makes no network requests.

| File | Role |
|---|---|
| authoring/*.psv | Canonical newly authored scene and continuation text. |
| pairs.jsonl | Complete pairs, intended labels, source themes, family IDs, tags, perspectives, and word counts. |
| stimuli.jsonl | One row per standalone narrative, with opaque stimulus ID and author metadata. |
| model_inputs/all_candidates.jsonl | Opaque ID and text only, for all 240 unpartitioned candidates. |
| PAIRED_BANK.md / EXAMPLES.md | Labeled material for editorial inspection. |
| review/ORDER.json | Persistent random seed, ordered IDs, and exact review text snapshot. |
| review/REVIEW_RANDOMIZED.md / FIRST_10.md | Unlabeled review text in that fixed order. |
| review/REVIEW_KEY.jsonl | Separate intended-condition and pair key; keep from independent raters. |
| review/human_review_TEMPLATE.jsonl | Empty review records, never completed ratings. |
| quality_report.json | Structural checks, length statistics, and descriptive wording imbalances. |
| MANIFEST.json | SHA-256 hashes of package files, excluding the manifest itself. |

Only narrative text is candidate model content. Source themes, affordance tags, titles, intended labels, and authoring notes must stay outside the prompt. The exact wrapper and token capture remain part of the later protocol.

## Units and partitions

A pair shares its first sentence, physical encounter, protagonist, and perspective. Source themes determine quotas; affordances may overlap. First/third person is exactly balanced overall and differs by at most one pair within each odd-sized source theme.

Related-event families group similar scenes, including the several own-heart, own-voice, body-image, and personal-history variants. No partition is assigned in v2. After item review, specify family-level extraction, development, and held-out sets and any replacements needed to preserve the intended coverage. Small themes do not justify copying the same family into several partitions. Do not call all 120 pairs extraction examples.

Model-input candidates are supplied for later preparation, not execution. Exact model, capture site, pooling, estimator, layer configuration, dose, prompt wrapper, and validation criteria remain open where indicated in the Method.

## Rebuilding and reviews

Run build_materials.py with Python 3 only during material preparation. It recreates derived artifacts and the blank review template while retaining the saved random seed. It refuses a rebuild if a nonempty ratings JSONL file is present under review. Once ratings begin, retain this version and make revisions in a separate version with an explicit item correspondence. Record actual responses separately from human_review_TEMPLATE.jsonl.

Human ratings should reference this material version plus its opaque stimulus ID or the fixed review position. V1 positions and ratings must not be reassigned to v2 texts.

The unrestricted review permutation is reproducible from its seed and recorded Python version; the saved order is authoritative. No hand rearrangement or balancing by intended condition has been applied.
