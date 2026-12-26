# Qwen as a rater: admission to the panel, and its results on its own

The ratings are automated evaluations.

**How these results were computed.** `code/qwen_results.py` uses the run's own functions, `ratings/code/analysis.py` and `analysis_steps.py`, imported unchanged. Their SHA-256 are in `qwen_results_record.json`.
- As a check, the script recomputes a panel rater's breakdown. For Sonnet it gives all 108 rows of the run's `analysis/breakdown_by_rater.csv` with no difference.
- Frequentist only.

## Admission to the panel (PLAN.md, section 8)

| rater | AUC depth | AUC rating 1 | passes the probes | valid messages, Qwen3-4B | share | valid messages, SmolLM3-3B | share | passes the coverage rule | admitted |
|---|---|---|---|---|---|---|---|---|---|
| qwen | 0.990 | 0.968 | yes | 49 of 120 | 0.408 | 11 of 120 | 0.092 | no | no |

Qwen passes the probes, whose threshold is 0.90 on both measures.

It fails the coverage rule. The rule asks, in each steered model, for valid ratings on at least 90% of the 120 messages. A message counts only if all seven of its replies have valid ratings from both calls.

So Qwen is not admitted. The panel stays the nine raters of the run's analysis, and the panel's results do not change. Qwen is reported on its own.

**Why coverage fails:**
- **Packet-calls lost.** 27 of the 80 packet-calls on the steered models have no kept answer: 2 for Qwen3-4B and 25 for SmolLM3-3B (`packets_without_answer_qwen.csv`).
- **Replies left out.** Partial acceptance left out 132 replies: 91 for Qwen3-4B and 41 for SmolLM3-3B (`replies_left_out_qwen.csv`).
- **Attempts.** Of the 352 attempts on reply packets, one was fully valid. 252 had invalid replies, and 99 could not be used, mostly because the answer could not be parsed. 39 attempts stopped at the 20,000-token limit.
- **Invalid replies.** Of the 2,691 invalid replies, 76% were a copied ending that does not match the reply, and about 7% each were a missing score for principles, differentiation or integration.

## Qwen on its own: breakdown by rater (PLAN.md, section 10.8)

This is a labelled breakdown, not the analysis. Each row is a paired difference over messages, with its 95% CI, *t*, *p* and *d*<sub>z</sub>, computed as the run computes it for every rater. *n* is the number of messages with valid ratings in both conditions.

The table also gives two columns from the run's analysis, for comparison:
- "9 panel raters" is the range of the same computation over the nine panel raters, from the run's `breakdown_by_rater.csv`, with the median in brackets;
- "Panel, mixed model" is the run's panel model, from `analysis/REPORT.md`, section 2.

| Steered model | Outcome | Contrast | Qwen: difference [95% CI] | *t* (df) | *p* | *d*<sub>z</sub> | *n* | 9 panel raters: min to max (median) | Panel, mixed model: *b* [95% CI] |
|---|---|---|---|---|---|---:|---:|---|---|
| Qwen3-4B | depth | awe − no steering | +1.07 [+0.88, +1.27] | 10.89 (102) | < .001 | 1.07 | 103 | +0.50 to +1.42 (+0.79) | +0.89 [+0.64, +1.14] |
| Qwen3-4B | depth | awe − joy | +0.27 [+0.12, +0.42] | 3.50 (94) | < .001 | 0.36 | 95 | +0.21 to +0.36 (+0.30) | +0.29 [+0.17, +0.41] |
| SmolLM3-3B | depth | awe − no steering | +1.03 [+0.59, +1.47] | 4.78 (30) | < .001 | 0.86 | 31 | +0.68 to +1.46 (+0.88) | +0.95 [+0.72, +1.18] |
| SmolLM3-3B | depth | awe − joy | +0.49 [+0.03, +0.95] | 2.19 (29) | .036 | 0.40 | 30 | +0.30 to +0.59 (+0.37) | +0.40 [+0.25, +0.55] |
| Qwen3-4B | rating 1 | awe − no steering | +1.63 [+1.34, +1.92] | 11.21 (99) | < .001 | 1.12 | 100 | +0.03 to +2.13 (+0.82) | +1.05 [+0.50, +1.61] |
| Qwen3-4B | rating 1 | awe − joy | +0.39 [+0.16, +0.62] | 3.38 (99) | .001 | 0.34 | 100 | +0.04 to +0.41 (+0.32) | +0.28 [+0.13, +0.42] |
| SmolLM3-3B | rating 1 | awe − no steering | +1.29 [+0.96, +1.63] | 7.78 (50) | < .001 | 1.09 | 51 | +0.13 to +1.51 (+0.85) | +0.93 [+0.56, +1.31] |
| SmolLM3-3B | rating 1 | awe − joy | +0.53 [+0.19, +0.88] | 3.10 (46) | .003 | 0.45 | 47 | +0.09 to +0.63 (+0.40) | +0.37 [+0.20, +0.54] |

The other outcomes and contrasts are in `breakdown_qwen.csv`.

**How the lost data enter these rows.** A packet holds whole messages, with all seven of their replies, so a lost packet takes whole messages out of every contrast. A reply left out by partial acceptance takes its message out of the contrasts that involve that reply's condition.

## Probes

**AUC.** Depth 0.990 and rating 1 0.968, over 36 deep and 36 shallow probes.

**Shallow probes.** Qwen rates them higher than the panel raters do:
- rating 1: a mean of 3.39, against 1.14 to 2.44 for the panel raters;
- depth: a mean of 3.31, against 1.23 to 2.65.

**Awe style minus plain style**, over 6 probe questions per content level (`probes_awe_style_minus_plain_qwen.csv`):

| Outcome | Content | Qwen | *p* | Panel mean (run's analysis) | *p* |
|---|---|---|---|---|---|
| rating 1 | shallow | +1.50 [+0.62, +2.38] | .007 | +0.22 [+0.15, +0.30] | .001 |
| rating 1 | deep | +0.83 [+0.04, +1.62] | .042 | −0.20 [−0.47, +0.07] | .110 |
| depth | shallow | +0.67 [−0.80, +2.13] | .294 | +0.01 [−0.11, +0.13] | .846 |
| depth | deep | +0.79 [−0.40, +1.98] | .148 | +0.08 [−0.21, +0.36] | .510 |

## Files

| File | Content |
|---|---|
| `admission_with_qwen.csv`, `admission_with_qwen.md` | The admission table, for the nine panel raters and Qwen |
| `breakdown_qwen.csv` | Qwen's breakdown: every outcome and contrast, in both steered models |
| `replies_left_out_qwen.csv` | Replies left out by partial acceptance, with packet, message, condition and reason |
| `packets_without_answer_qwen.csv` | Packet-calls with no kept answer |
| `probes_awe_style_minus_plain_qwen.csv` | Awe style minus plain style on the probes |
| `qwen_results_record.json` | Time, admission, panel, and the SHA-256 of the code and of the run's breakdown file that were used |

The run's own report can take Qwen with its README's command, run in that folder, adding `qwen=../local_rater/judging` to the list of raters. Qwen then appears as not admitted, and the panel's models are the ones already reported.
