# Comparator Narrative Banks v1: Interest/Curiosity and Amusement

**Status:** Not reviewed or validated by a human rater. Labels are the authors' operational classifications.

These banks exist to estimate two comparison directions with the same procedure as the awe direction. They are kept apart from `materials/awe_bank/`, which this run reads and never writes.

| File | Contents |
|---|---|
| [AUTHORING_BRIEF.md](AUTHORING_BRIEF.md) | The brief every author and reviewer worked from: format, the two emotion definitions, boundaries, wording rules. |
| `authoring/interest_curiosity.jsonl`, `authoring/amusement.jsonl` | Reviewed authoring rows: family, title, perspective, shared scene sentence, emotional continuation, ordinary continuation. |
| `interest_curiosity.jsonl`, `amusement.jsonl` | Assembled pairs with IDs (`IC1_###`, `AM1_###`), full narrative texts, word counts, and the extraction/development split. These are the model inputs. |
| `quality_report.json` | Structural checks from `code/00_assemble_comparators.py`. |
| `MANIFEST.json` | SHA-256 of every file in this package. |

## What each bank contains

- 48 matched pairs (96 narratives) per emotion, in 8 related-event families of 6 pairs, 3 first-person and 3 third-person per family.
- Each pair shares its opening sentence, protagonist, and physical event. One version shows the target emotion; the other shows an ordinary, engaged response.
- Narratives are 60–74 words with at most 6 words of within-pair difference, in the present tense, with no emotion-label words (checked by script).
- 6 families (36 pairs) define the direction; 2 families (12 pairs, seeded draw) are a development readout check.

**Interest/curiosity** is treated as one family of exploratory interest: attentive engagement with a desire to discover, explore, or understand more. **Amusement** is light-hearted mirth at something funny, playful, or harmlessly absurd. Both banks avoid awe-typical scenes and admiration.

## How they were produced

Language models (four per emotion, two families each) wrote the pairs from the brief and verified word counts and forbidden words by script. A further language model per emotion then audited all 48 pairs for emotion clarity, boundaries, the ordinary version, variety, and format, and wrote the reviewed file. The amusement reviewer changed 28 pairs (1 rewritten); the interest/curiosity reviewer changed 24 (1 rewritten). Most changes removed repeated stock reactions or near-duplicate events across authors.

## Known limits

- No human has rated these narratives. Whether a reader would name the intended emotion is untested.
- The banks are smaller than the awe bank (36 versus 71 extraction pairs) and were written in one pass on one day.
- The narratives are slightly longer than the awe narratives (about 72 versus 66–67 words on average).
- Some expressive behaviors recur within a bank (for example laughing and grinning in the amusement bank), as bodily reactions recur in the awe bank. A direction estimated from them may partly encode those surface patterns.
- Each comparator direction must pass its own manipulation check before its depth result is read as a test of awe specificity (see `PROTOCOL.md`, section 6).
