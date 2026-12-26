# Sources of the numbers in `awe_steering.tex` and `awe_steering_supplement.tex`

Written by `scripts/make_numbers.py`; do not edit by hand. Paths are relative to the repository's root. No number of the manuscript is typed by hand where a file holds it: the text calls each number by its key, `\N{key}`, and the tables are written whole by the script. "Computed here" marks a descriptive count or mean that the script computes from a data file; every model estimate is copied from the analysis files.

## Tables and generated files

| Generated file | Content | Source file and columns |
|---|---|---|
| `generated/tab_mm_depth.tex` | Mixed-Model Contrasts on Depth, the Primary Outcome | ratings/analysis/mixed_depth_panel_results.csv: estimate, ci_low, ci_high, F, den_df, p, d_model, d_z, sd_rater_slope, singular |
| `generated/tab_mm_r1.tex` | Mixed-Model Contrasts on the Rating Without Definition (Depth or Profundity) | ratings/analysis/mixed_r1_panel_results.csv: estimate, ci_low, ci_high, F, den_df, p, d_model, d_z, sd_rater_slope, singular |
| `generated/tab_mm_P.tex` | Mixed-Model Contrasts on Engagement With Fundamental Principles | ratings/analysis/mixed_P_panel_results.csv: estimate, ci_low, ci_high, F, den_df, p, d_model, d_z, sd_rater_slope, singular |
| `generated/tab_mm_C2.tex` | Mixed-Model Contrasts on Complexity (Mean of Differentiation and Integration) | ratings/analysis/mixed_C2_panel_results.csv: estimate, ci_low, ci_high, F, den_df, p, d_model, d_z, sd_rater_slope, singular |
| `generated/tab_mm_D.tex` | Mixed-Model Contrasts on Differentiation of Ideas | ratings/analysis/mixed_D_panel_results.csv: estimate, ci_low, ci_high, F, den_df, p, d_model, d_z, sd_rater_slope, singular |
| `generated/tab_mm_I.tex` | Mixed-Model Contrasts on Integration of Ideas | ratings/analysis/mixed_I_panel_results.csv: estimate, ci_low, ci_high, F, den_df, p, d_model, d_z, sd_rater_slope, singular |
| `generated/tab_primary.tex` | Main text: primary contrasts on the six outcomes | ratings/analysis/mixed_{depth,r1,P,C2,D,I}_panel_results.csv, rows awe - baseline and awe - joy: estimate, ci_low, ci_high, F, den_df, p, d_model, d_z, sd_rater_slope, singular |
| `generated/tab_icc.tex` | ICCs among the nine raters | ratings/analysis/icc.csv: n_replies and the four ICC columns |
| `generated/tab_sens_main.tex` | Main text: sensitivity analyses (compact; the rows 'without <rater>' summarized by their lowest and highest estimate) | ratings/analysis/sensitivity_depth.csv: estimate, ci_low, ci_high, singular |
| `generated/tab_sens.tex` | Supplementary Materials: sensitivity analyses, every row | ratings/analysis/sensitivity_depth.csv: estimate, ci_low, ci_high, singular (all 68 rows) |
| `generated/tab_raters.tex` | Raters, routes, settings and thinking tokens | ratings/analysis/calls_and_cost.csv: setting asked, thinking tokens, attempts with thinking, attempts; model identifiers and routes: ratings/PLAN.md, section 5; local rater: local_rater/README.md |
| `generated/tab_admission.tex` | Admission | ratings/analysis/admission_after_collection.csv: AUC depth, AUC rating 1, the four means, valid messages; ratings/analysis/replies_left_out.csv: rows per rater; local rater: local_rater/analysis/admission_with_qwen.csv and local_rater/analysis/replies_left_out_qwen.csv |
| `generated/tab_desc.tex` | Descriptive means by condition | ratings/analysis/long_depth_panel.csv and long_r1_panel.csv: column depth, averaged over raters within message and condition, then M and SD over messages (descriptive, computed here) |
| `generated/tab_breakdown.tex` | Breakdown by rater | ratings/analysis/breakdown_by_rater.csv: mean_diff, ci_low, ci_high, n (outcomes depth and r1; contrasts awe - baseline, awe - joy) |
| `generated/tab_probestyle.tex` | Probes: awe style minus plain style | ratings/analysis/probes_awe_style_minus_plain.csv: mean_diff, ci_low, ci_high, n |
| `generated/tab_keywords.tex` | Keyword counts in the closing answers | ratings/analysis/blinding_closing_answers.csv: the five category columns |
| `generated/tab_codes.tex` | Coded closing answers | ratings/blinding/closing_answer_codes.csv: columns a, b, c, d, e summed by rater and instrument |
| `generated/carbon_quotes.tex` | Carbon's three closing answers quoted in full (Appendix) | ratings/analysis/REPORT.md, section 10: the six quoted paragraphs, copied verbatim |
| `generated/instrument_r1.txt` | Rating instructions, verbatim (Appendix) | ratings/instruments/PREREG_R1_DEPTH_PROFUNDITY_v1.md: the whole file, unchanged |
| `generated/instrument_r234.txt` | Rating instructions, verbatim (Appendix) | ratings/instruments/PREREG_R234_PRINCIPLES_DIFFERENTIATION_INTEGRATION_v2.md: the whole file, unchanged |
| `generated/message_frame.txt` | The message sent to every rater, around the instructions and the packet (Appendix); long lines wrapped for display | ratings/code/rate.py: constants HEAD, TAIL, FORMAT, CLOSE |
| `generated/example_replies.tex` | The first message of the set and its replies with no steering, the joy direction and the awe direction, in both steered models (Supplementary Materials) | generation/models/<model>/generations/<model>__rep.jsonl: field text of the records of the first prompt_id, cells baseline, joy, awe; copied verbatim |
| `generated/tab_poet_narr.tex` | Supplementary Results (Poetic Language): poetic style and poetic language of the narratives (extraction pairs) | poetic_language/analysis/panel_means_narratives.csv: poetic_style, poetic (M and SD computed here, checked against narratives_levels.csv); poetic_language/analysis/narratives_within_bank.csv and narratives_awe_vs_banks.csv (pairs = extraction; rater random): b, lo, hi, singular, convergence |
| `generated/tab_poet_rep.tex` | Supplementary Results (Poetic Language): mixed-model contrasts on poetic style and poetic language of the replies | poetic_language/analysis/replies_contrasts.csv: b, lo, hi, singular |
| `generated/tab_poet_cov.tex` | Supplementary Results (Poetic Language): primary contrasts at equal poetic style (covariate models) | poetic_language/analysis/depth_with_poeticness_covariate.csv: b, lo, hi, singular (covariate = none, checked against the article's estimates; covariate = poetic_style); poetic_language/analysis/covariate_slopes.csv: slope, slope_lo, slope_hi |
| `generated/instrument_poet_reply_p2.txt` | Supplementary Results (Poetic Language): rating instructions, verbatim | poetic_language/instruments/REPLY_P2_POETIC_STYLE_v1.md: the whole file, unchanged |
| `generated/instrument_poet_reply_p1.txt` | Supplementary Results (Poetic Language): rating instructions, verbatim | poetic_language/instruments/REPLY_P1_POETIC_v1.md: the whole file, unchanged |
| `generated/instrument_poet_narr_p2.txt` | Supplementary Results (Poetic Language): rating instructions, verbatim | poetic_language/instruments/NARR_P2_POETIC_STYLE_v1.md: the whole file, unchanged |
| `generated/instrument_poet_narr_p1.txt` | Supplementary Results (Poetic Language): rating instructions, verbatim | poetic_language/instruments/NARR_P1_POETIC_v1.md: the whole file, unchanged |
| `generated/tab_abs_rep.tex` | Supplementary Results (Abstraction): mixed-model contrasts on intangible_content, underlying_structure, generality of the replies | abstraction/ratings/analysis_six_raters/contrasts.csv: b, lo, hi, singular |
| `generated/tab_abs_rep2.tex` | Supplementary Results (Abstraction): mixed-model contrasts on abstract, cross_domain_comparison of the replies | abstraction/ratings/analysis_six_raters/contrasts.csv: b, lo, hi, singular |
| `generated/tab_abs_cor.tex` | Supplementary Results (Abstraction): within-message correlations of depth and its components with the ratings of abstraction and the concreteness of the words | abstraction/ratings/analysis_six_raters/correlations_within_message.csv: r (a = rating of abstraction, b = depth, r1, P, C2); abstraction/analysis/output/within_message_correlations.csv: r (concreteness of the words) |
| `generated/tab_abs_cov.tex` | Supplementary Results (Abstraction): contrasts at equal intangible content and at equal underlying structure (covariate models) | abstraction_depth/analysis/depth_with_abstraction_covariate.csv: b, lo, hi, singular (covariate = none, checked against the article's estimates; covariate = intangible_content; covariate = underlying_structure) |
| `generated/instrument_abs_a1.txt` | Supplementary Results (Abstraction): rating instructions, verbatim | abstraction/ratings/instruments/REPLY_A1_ABSTRACT_v1.md: the whole file, unchanged |
| `generated/instrument_abs_a2345.txt` | Supplementary Results (Abstraction): rating instructions, verbatim | abstraction/ratings/instruments/REPLY_A2345_FOUR_FEATURES_v1.md: the whole file, unchanged |
| `figures/fig_contrasts.pdf` | Figure 1 | `generated/fig_contrasts.csv`, from `ratings/analysis/mixed_depth_panel_results.csv` and `mixed_r1_panel_results.csv`: estimate, ci_low, ci_high, singular |
| `figures/fig_by_rater.pdf` | Figure 2 | `generated/fig_by_rater.csv`, from `ratings/analysis/breakdown_by_rater.csv`: mean_diff, ci_low, ci_high; and `generated/fig_panel.csv`, from `sensitivity_depth.csv`, rows "the mixed model, all panel raters": estimate, ci_low, ci_high |
| `figures/fig_poetic.pdf` | Figure S1 | `generated/fig_poet_conditions.csv`, from `poetic_language/analysis/condition_means_plane.csv`: poetic_style, depth; `generated/fig_poet_line.csv`: the least-squares line through the six condition means other than awe, computed here and checked against `awe_against_line_of_other_conditions.csv` (outcome = depth, poeticness = poetic_style: slope_six_conditions, awe_predicted), with awe_above_line from that file; `generated/fig_poet_probes.csv`, from `probes_by_style.csv`: poetic_style, depth |
| `figures/fig_abstraction.pdf` | Figure S2 | `generated/fig_abs_conditions.csv`, from `abstraction_depth/analysis/condition_means_plane.csv`: intangible_content, depth; `generated/fig_abs_line.csv`: the least-squares line through the six condition means other than awe, computed here and checked against `awe_against_line_of_other_conditions.csv` (outcome = depth, covariate = intangible_content: slope_six_conditions, awe_predicted), with awe_above_line from that file |

## Numbers typed in the text that come from documents, not data files

Rounding: half up on the decimal value as the file stores it (0.125 is printed 0.13), so three values differ by 0.01 from `analysis/REPORT.md`, which rounds half to even; a bound of an interval that is negative and rounds to zero is printed with its sign (−0.00).

These are stated in words in the manuscript and were copied from the documents named.

| What | Source |
|---|---|
| Dates on which each rater rated | `ratings/logs/ledger.jsonl` (`when`), `logs/api_ledger.jsonl` (`time`); local rater: `local_rater/analysis/QWEN_RESULTS.md` |
| Rules of validation, attempts, partial acceptance, admission (3 attempts, 10%, 4 of 42, 1 of 6, 0.8, 0.2, .90, 90%) | `ratings/PLAN.md`, sections 7 and 8 |
| Request settings (64,000; 32,768; 65,536 output tokens; 20,000 generated tokens; context 32,768) | `PLAN.md`, section 5 |
| Analysis settings (60 starting values; tolerance 1e-4; gradient 0.002; four optimizers; ten random starts) | `PLAN.md`, section 10 |
| Software versions (R 4.5.2, lme4 2.0-1, afex 1.5-1, emmeans 2.0.3, pbkrtest 0.5.5, ordinal 2025.12-29) | `ratings/analysis/mixed_depth_panel_output.txt` and `ordinal_r1_panel_output.txt` (sessionInfo) |
| Awe bank: theme quotas (47, 29, 19, 7, 5, 5, 4, 2, 2) | `materials/awe_bank/QUOTAS.md` |
| Coding of the closing answers (720 units, two halves of 360, overlap of 72) | `ratings/blinding/CODING.md` and `coding_files/coder_reports.md` |
| Supplementary Results (Poetic Language): ratings and analysis settings (1 to 7; three attempts; 12 probes per packet, six styles; three or four banks per packet of narratives; 2,000 bootstrap resamples; lmerTest 3.2-1) | `poetic_language/PLAN.md`, sections 2, 4, 6 and 8; `code/rate.py`; lmerTest: the version installed with the R of `code/analysis.R` |
| Supplementary Results (Abstraction): ratings and analysis settings (five ratings from 1 to 7 in two calls; one message and its seven replies per packet; three attempts; concreteness norms from 1 to 5; 2,000 bootstrap resamples; every archived request passed the check) | `abstraction/ratings/PLAN.md`, sections 2, 3, 4 and 6, and `abstraction/README.md`; `abstraction/analysis/concreteness.R` and `narratives.R` (header comments); `abstraction_depth/code/analysis.R` (constant B) |

## Numbers called by key in the text
Only the 550 keys that `awe_steering.tex` and `awe_steering_supplement.tex` call are listed; `generated/numbers.json` holds every key the script defines (5372), with its source.


| Key | Value in the manuscript | Source file | Column or rule | Raw value |
|---|---|---|---|---|
| `abs.calls` | `2{,}880` | `abstraction/ratings/logs/ledger.jsonl and api_ledger.jsonl` | calls (rater x steered model x call x packet), each with one attempt, fully valid (computed here) | 2880 |
| `abs.conc.found.pct` | `99.2` | `abstraction/analysis/output/concreteness_by_reply.csv` | 100 x sum of n_found / sum of n_words (computed here) | 99.22368116811877 |
| `abs.conc.q.awe-base.full` | `0.01, 95\% CI [$-$0.02, 0.04]` | `abstraction/analysis/output/concreteness_contrasts.csv` | b, lo, hi (measure = conc_content, llm = qwen3_4b, contrast = awe - baseline) |  |
| `abs.conc.q.awe-joy.full` | `0.04, 95\% CI [0.01, 0.08]` | `abstraction/analysis/output/concreteness_contrasts.csv` | b, lo, hi (measure = conc_content, llm = qwen3_4b, contrast = awe - joy) |  |
| `abs.conc.q.baseline.M` | `2.66` | `abstraction/analysis/output/concreteness_by_reply.csv` | conc_content: mean over the 120 unsteered replies of qwen3_4b (descriptive, computed here) | 2.6609371328851967 |
| `abs.conc.q.joy-base.full` | `$-$0.03, 95\% CI [$-$0.06, $-$0.00]` | `abstraction/analysis/output/concreteness_contrasts.csv` | b, lo, hi (measure = conc_content, llm = qwen3_4b, contrast = joy - baseline) |  |
| `abs.conc.s.awe-base.full` | `$-$0.04, 95\% CI [$-$0.06, $-$0.01]` | `abstraction/analysis/output/concreteness_contrasts.csv` | b, lo, hi (measure = conc_content, llm = smollm3_3b, contrast = awe - baseline) |  |
| `abs.conc.s.awe-joy.full` | `0.00, 95\% CI [$-$0.02, 0.02]` | `abstraction/analysis/output/concreteness_contrasts.csv` | b, lo, hi (measure = conc_content, llm = smollm3_3b, contrast = awe - joy) |  |
| `abs.conc.s.baseline.M` | `2.67` | `abstraction/analysis/output/concreteness_by_reply.csv` | conc_content: mean over the 120 unsteered replies of smollm3_3b (descriptive, computed here) | 2.6689049755008205 |
| `abs.conc.s.cur-base.full` | `$-$0.08, 95\% CI [$-$0.11, $-$0.05]` | `abstraction/analysis/output/concreteness_contrasts.csv` | b, lo, hi (measure = conc_content, llm = smollm3_3b, contrast = curiosity - baseline) |  |
| `abs.conc.s.joy-base.full` | `$-$0.04, 95\% CI [$-$0.07, $-$0.01]` | `abstraction/analysis/output/concreteness_contrasts.csv` | b, lo, hi (measure = conc_content, llm = smollm3_3b, contrast = joy - baseline) |  |
| `abs.cov.C2.q.awe-base.int.full` | `0.14, 95\% CI [$-$0.12, 0.40]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = C2, llm = qwen3_4b, contrast = awe - baseline, covariate = intangible_content) |  |
| `abs.cov.C2.s.awe-base.int.full` | `0.18, 95\% CI [$-$0.05, 0.41]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = C2, llm = smollm3_3b, contrast = awe - baseline, covariate = intangible_content) |  |
| `abs.cov.P.q.awe-joy.str.full` | `0.11, 95\% CI [$-$0.01, 0.24]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = P, llm = qwen3_4b, contrast = awe - joy, covariate = underlying_structure) |  |
| `abs.cov.P.s.awe-joy.str.full` | `0.16, 95\% CI [0.01, 0.30]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = P, llm = smollm3_3b, contrast = awe - joy, covariate = underlying_structure) |  |
| `abs.cov.conc.maxdiff` | `0.03` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | largest /b(covariate = conc) - b(covariate = none)/, outcome depth, three contrasts, both steered models (computed here) | 0.03456010664709497 |
| `abs.cov.depth.q.awe-base.int.b` | `0.49` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b (outcome = depth, llm = qwen3_4b, contrast = awe - baseline, covariate = intangible_content) | 0.490265026695242 |
| `abs.cov.depth.q.awe-base.int.full` | `0.49, 95\% CI [0.24, 0.74]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = qwen3_4b, contrast = awe - baseline, covariate = intangible_content) |  |
| `abs.cov.depth.q.awe-base.int.share` | `45` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | 100 x (b with covariate = none - b with covariate = intangible_content) / b with covariate = none, outcome = depth, llm = qwen3_4b, contrast = awe - baseline (computed here) | 44.68174233058841 |
| `abs.cov.depth.q.awe-base.int.slope` | `0.34` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | slope (outcome = depth, llm = qwen3_4b, contrast = awe - baseline, covariate = intangible_content) | 0.344760611781822 |
| `abs.cov.depth.q.awe-base.str.full` | `0.55, 95\% CI [0.30, 0.79]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = qwen3_4b, contrast = awe - baseline, covariate = underlying_structure) |  |
| `abs.cov.depth.q.awe-joy.int.b` | `0.31` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b (outcome = depth, llm = qwen3_4b, contrast = awe - joy, covariate = intangible_content) | 0.306346173873861 |
| `abs.cov.depth.q.awe-joy.int.full` | `0.31, 95\% CI [0.20, 0.42]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = qwen3_4b, contrast = awe - joy, covariate = intangible_content) |  |
| `abs.cov.depth.q.awe-joy.str.full` | `0.05, 95\% CI [$-$0.05, 0.15]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = qwen3_4b, contrast = awe - joy, covariate = underlying_structure) |  |
| `abs.cov.depth.q.awe-joy.str.share` | `82` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | 100 x (b with covariate = none - b with covariate = underlying_structure) / b with covariate = none, outcome = depth, llm = qwen3_4b, contrast = awe - joy (computed here) | 82.31888749601471 |
| `abs.cov.depth.q.joy-base.int.b` | `0.22` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b (outcome = depth, llm = qwen3_4b, contrast = joy - baseline, covariate = intangible_content) | 0.216706417511943 |
| `abs.cov.depth.q.joy-base.int.full` | `0.22, 95\% CI [$-$0.02, 0.46]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = qwen3_4b, contrast = joy - baseline, covariate = intangible_content) |  |
| `abs.cov.depth.q.joy-base.int.share` | `64` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | 100 x (b with covariate = none - b with covariate = intangible_content) / b with covariate = none, outcome = depth, llm = qwen3_4b, contrast = joy - baseline (computed here) | 63.55314694384636 |
| `abs.cov.depth.q.joy-base.str.full` | `0.45, 95\% CI [0.23, 0.67]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = qwen3_4b, contrast = joy - baseline, covariate = underlying_structure) |  |
| `abs.cov.depth.s.awe-base.int.b` | `0.43` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b (outcome = depth, llm = smollm3_3b, contrast = awe - baseline, covariate = intangible_content) | 0.432287264507203 |
| `abs.cov.depth.s.awe-base.int.full` | `0.43, 95\% CI [0.21, 0.66]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = smollm3_3b, contrast = awe - baseline, covariate = intangible_content) |  |
| `abs.cov.depth.s.awe-base.int.share` | `54` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | 100 x (b with covariate = none - b with covariate = intangible_content) / b with covariate = none, outcome = depth, llm = smollm3_3b, contrast = awe - baseline (computed here) | 54.47389120755255 |
| `abs.cov.depth.s.awe-base.int.slope` | `0.44` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | slope (outcome = depth, llm = smollm3_3b, contrast = awe - baseline, covariate = intangible_content) | 0.439692840874696 |
| `abs.cov.depth.s.awe-base.str.full` | `0.55, 95\% CI [0.34, 0.76]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = smollm3_3b, contrast = awe - baseline, covariate = underlying_structure) |  |
| `abs.cov.depth.s.awe-joy.int.b` | `0.23` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b (outcome = depth, llm = smollm3_3b, contrast = awe - joy, covariate = intangible_content) | 0.227851409421017 |
| `abs.cov.depth.s.awe-joy.int.full` | `0.23, 95\% CI [0.10, 0.36]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = smollm3_3b, contrast = awe - joy, covariate = intangible_content) |  |
| `abs.cov.depth.s.awe-joy.str.full` | `0.09, 95\% CI [$-$0.04, 0.22]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = smollm3_3b, contrast = awe - joy, covariate = underlying_structure) |  |
| `abs.cov.depth.s.awe-joy.str.share` | `77` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | 100 x (b with covariate = none - b with covariate = underlying_structure) / b with covariate = none, outcome = depth, llm = smollm3_3b, contrast = awe - joy (computed here) | 76.82171479273127 |
| `abs.cov.depth.s.joy-base.int.b` | `0.18` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b (outcome = depth, llm = smollm3_3b, contrast = joy - baseline, covariate = intangible_content) | 0.1790598111281 |
| `abs.cov.depth.s.joy-base.int.full` | `0.18, 95\% CI [0.01, 0.35]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = smollm3_3b, contrast = joy - baseline, covariate = intangible_content) |  |
| `abs.cov.depth.s.joy-base.int.share` | `67` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | 100 x (b with covariate = none - b with covariate = intangible_content) / b with covariate = none, outcome = depth, llm = smollm3_3b, contrast = joy - baseline (computed here) | 67.41647889780272 |
| `abs.cov.depth.s.joy-base.str.full` | `0.42, 95\% CI [0.27, 0.57]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = depth, llm = smollm3_3b, contrast = joy - baseline, covariate = underlying_structure) |  |
| `abs.cov.r1.q.awe-joy.str.full` | `0.01, 95\% CI [$-$0.11, 0.14]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = r1, llm = qwen3_4b, contrast = awe - joy, covariate = underlying_structure) |  |
| `abs.cov.r1.s.awe-joy.str.full` | `0.09, 95\% CI [$-$0.06, 0.25]` | `abstraction_depth/analysis/depth_with_abstraction_covariate.csv` | b, lo, hi (outcome = r1, llm = smollm3_3b, contrast = awe - joy, covariate = underlying_structure) |  |
| `abs.fam.r.max` | `.96` | `abstraction/ratings/analysis_six_raters/family_agreement.csv` | r: maximum over the five ratings and the two steered models | 0.955576057602851 |
| `abs.fam.r.min` | `.81` | `abstraction/ratings/analysis_six_raters/family_agreement.csv` | r: minimum over the five ratings and the two steered models | 0.813137005539917 |
| `abs.fam.str.q.anthropic` | `3.13` | `abstraction/ratings/analysis_six_raters/family_agreement.csv` | mean_anthropic (llm = qwen3_4b, outcome = underlying_structure) | 3.13134920634921 |
| `abs.fam.str.q.openai` | `4.65` | `abstraction/ratings/analysis_six_raters/family_agreement.csv` | mean_openai (llm = qwen3_4b, outcome = underlying_structure) | 4.65357142857143 |
| `abs.fam.str.s.anthropic` | `2.97` | `abstraction/ratings/analysis_six_raters/family_agreement.csv` | mean_anthropic (llm = smollm3_3b, outcome = underlying_structure) | 2.96706349206349 |
| `abs.fam.str.s.openai` | `4.43` | `abstraction/ratings/analysis_six_raters/family_agreement.csv` | mean_openai (llm = smollm3_3b, outcome = underlying_structure) | 4.43412698412698 |
| `abs.icc.int` | `.97` | `abstraction/ratings/analysis_six_raters/icc.csv` | consistency_mean (llm = both, outcome = intangible_content) | 0.965917584196195 |
| `abs.icc.max` | `.97` | `abstraction/ratings/analysis_six_raters/icc.csv` | consistency_mean: maximum over the five ratings (llm = both) | 0.967440857639883 |
| `abs.icc.min` | `.94` | `abstraction/ratings/analysis_six_raters/icc.csv` | consistency_mean: minimum over the five ratings (llm = both) | 0.939691595735337 |
| `abs.icc.str` | `.94` | `abstraction/ratings/analysis_six_raters/icc.csv` | consistency_mean (llm = both, outcome = underlying_structure) | 0.939691595735337 |
| `abs.line.int.q.above` | `0.26` | `abstraction_depth/analysis/awe_against_line_of_other_conditions.csv` | awe_above_line (llm = qwen3_4b, outcome = depth, covariate = intangible_content) | 0.261479189846295 |
| `abs.line.int.q.r1.above` | `0.24` | `abstraction_depth/analysis/awe_against_line_of_other_conditions.csv` | awe_above_line (llm = qwen3_4b, outcome = r1, covariate = intangible_content) | 0.242964180387538 |
| `abs.line.int.q.r2` | `.92` | `abstraction_depth/analysis/awe_against_line_of_other_conditions.csv` | R2_six (llm = qwen3_4b, outcome = depth, covariate = intangible_content) | 0.919682910944283 |
| `abs.line.int.s.above` | `0.28` | `abstraction_depth/analysis/awe_against_line_of_other_conditions.csv` | awe_above_line (llm = smollm3_3b, outcome = depth, covariate = intangible_content) | 0.279801278124033 |
| `abs.line.int.s.r1.above` | `0.29` | `abstraction_depth/analysis/awe_against_line_of_other_conditions.csv` | awe_above_line (llm = smollm3_3b, outcome = r1, covariate = intangible_content) | 0.292590687176223 |
| `abs.line.int.s.r2` | `.93` | `abstraction_depth/analysis/awe_against_line_of_other_conditions.csv` | R2_six (llm = smollm3_3b, outcome = depth, covariate = intangible_content) | 0.932694092316335 |
| `abs.line.str.q.above` | `0.20` | `abstraction_depth/analysis/awe_against_line_of_other_conditions.csv` | awe_above_line (llm = qwen3_4b, outcome = depth, covariate = underlying_structure) | 0.196018076765386 |
| `abs.line.str.q.r2` | `.59` | `abstraction_depth/analysis/awe_against_line_of_other_conditions.csv` | R2_six (llm = qwen3_4b, outcome = depth, covariate = underlying_structure) | 0.593682528891865 |
| `abs.line.str.s.below` | `0.08` | `abstraction_depth/analysis/awe_against_line_of_other_conditions.csv` | awe_above_line, sign reversed (llm = smollm3_3b, outcome = depth, covariate = underlying_structure) | -0.0829020072281272 |
| `abs.line.str.s.r2` | `.72` | `abstraction_depth/analysis/awe_against_line_of_other_conditions.csv` | R2_six (llm = smollm3_3b, outcome = depth, covariate = underlying_structure) | 0.718000933093736 |
| `abs.litellm` | `1.106.12` | `abstraction/ratings/logs/api_ledger.jsonl` | field litellm, the same in every attempt | 1.106.12 |
| `abs.narr.conc.amu.full` | `$-$0.08, 95\% CI [$-$0.16, 0.00]` | `abstraction/analysis/output/narratives_differences.csv` | diff, lo, hi (bank = amusement, pairs = extraction, measure = conc) |  |
| `abs.narr.conc.awe.full` | `$-$0.35, 95\% CI [$-$0.40, $-$0.30]` | `abstraction/analysis/output/narratives_differences.csv` | diff, lo, hi (bank = awe, pairs = extraction, measure = conc) |  |
| `abs.narr.conc.cur.full` | `$-$0.12, 95\% CI [$-$0.21, $-$0.02]` | `abstraction/analysis/output/narratives_differences.csv` | diff, lo, hi (bank = curiosity, pairs = extraction, measure = conc) |  |
| `abs.narr.conc.joy.full` | `$-$0.13, 95\% CI [$-$0.18, $-$0.09]` | `abstraction/analysis/output/narratives_differences.csv` | diff, lo, hi (bank = joy, pairs = extraction, measure = conc) |  |
| `abs.packets` | `240` | `abstraction/ratings/analysis_six_raters/ratings_long.csv` | packets: llm x packet_id (computed here) | 240 |
| `abs.pm.int.q.awe-base.full` | `0.47, 95\% CI [0.27, 0.69]` | `abstraction_depth/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = qwen3_4b, contrast = awe - baseline, outcome = depth, covariate = intangible_content) |  |
| `abs.pm.int.q.awe-joy.full` | `0.30, 95\% CI [0.20, 0.41]` | `abstraction_depth/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = qwen3_4b, contrast = awe - joy, outcome = depth, covariate = intangible_content) |  |
| `abs.pm.int.q.joy-base.full` | `0.26, 95\% CI [0.09, 0.43]` | `abstraction_depth/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = qwen3_4b, contrast = joy - baseline, outcome = depth, covariate = intangible_content) |  |
| `abs.pm.int.q.notmore.covdiff` | `0.45` | `abstraction_depth/analysis/per_message_regression.csv` | covariate_diff_in_those, sign reversed (llm = qwen3_4b, contrast = awe - joy, outcome = depth, covariate = intangible_content) | -0.452020202020202 |
| `abs.pm.int.q.notmore.full` | `0.16, 95\% CI [$-$0.01, 0.32]` | `abstraction_depth/analysis/per_message_regression.csv` | outcome_diff_in_those, _lo, _hi (llm = qwen3_4b, contrast = awe - joy, outcome = depth, covariate = intangible_content) |  |
| `abs.pm.int.q.notmore.n` | `66` | `abstraction_depth/analysis/per_message_regression.csv` | messages_covariate_not_higher (llm = qwen3_4b, contrast = awe - joy, outcome = depth, covariate = intangible_content) | 66 |
| `abs.pm.int.s.awe-base.full` | `0.30, 95\% CI [0.07, 0.51]` | `abstraction_depth/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = smollm3_3b, contrast = awe - baseline, outcome = depth, covariate = intangible_content) |  |
| `abs.pm.int.s.awe-joy.full` | `0.19, 95\% CI [0.05, 0.31]` | `abstraction_depth/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = smollm3_3b, contrast = awe - joy, outcome = depth, covariate = intangible_content) |  |
| `abs.pm.int.s.joy-base.full` | `0.13, 95\% CI [$-$0.02, 0.28]` | `abstraction_depth/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = smollm3_3b, contrast = joy - baseline, outcome = depth, covariate = intangible_content) |  |
| `abs.pm.int.s.notmore.covdiff` | `0.36` | `abstraction_depth/analysis/per_message_regression.csv` | covariate_diff_in_those, sign reversed (llm = smollm3_3b, contrast = awe - joy, outcome = depth, covariate = intangible_content) | -0.359259259259259 |
| `abs.pm.int.s.notmore.full` | `$-$0.08, 95\% CI [$-$0.28, 0.12]` | `abstraction_depth/analysis/per_message_regression.csv` | outcome_diff_in_those, _lo, _hi (llm = smollm3_3b, contrast = awe - joy, outcome = depth, covariate = intangible_content) |  |
| `abs.pm.int.s.notmore.n` | `45` | `abstraction_depth/analysis/per_message_regression.csv` | messages_covariate_not_higher (llm = smollm3_3b, contrast = awe - joy, outcome = depth, covariate = intangible_content) | 45 |
| `abs.pm.str.q.awe-joy.full` | `0.00, 95\% CI [$-$0.13, 0.13]` | `abstraction_depth/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = qwen3_4b, contrast = awe - joy, outcome = depth, covariate = underlying_structure) |  |
| `abs.pm.str.q.notmore.covdiff` | `0.35` | `abstraction_depth/analysis/per_message_regression.csv` | covariate_diff_in_those, sign reversed (llm = qwen3_4b, contrast = awe - joy, outcome = depth, covariate = underlying_structure) | -0.346846846846846 |
| `abs.pm.str.q.notmore.full` | `$-$0.22, 95\% CI [$-$0.41, $-$0.03]` | `abstraction_depth/analysis/per_message_regression.csv` | outcome_diff_in_those, _lo, _hi (llm = qwen3_4b, contrast = awe - joy, outcome = depth, covariate = underlying_structure) |  |
| `abs.pm.str.q.notmore.n` | `37` | `abstraction_depth/analysis/per_message_regression.csv` | messages_covariate_not_higher (llm = qwen3_4b, contrast = awe - joy, outcome = depth, covariate = underlying_structure) | 37 |
| `abs.pm.str.s.awe-joy.full` | `0.02, 95\% CI [$-$0.10, 0.14]` | `abstraction_depth/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = smollm3_3b, contrast = awe - joy, outcome = depth, covariate = underlying_structure) |  |
| `abs.pm.str.s.notmore.covdiff` | `0.36` | `abstraction_depth/analysis/per_message_regression.csv` | covariate_diff_in_those, sign reversed (llm = smollm3_3b, contrast = awe - joy, outcome = depth, covariate = underlying_structure) | -0.361904761904762 |
| `abs.pm.str.s.notmore.full` | `$-$0.29, 95\% CI [$-$0.52, $-$0.05]` | `abstraction_depth/analysis/per_message_regression.csv` | outcome_diff_in_those, _lo, _hi (llm = smollm3_3b, contrast = awe - joy, outcome = depth, covariate = underlying_structure) |  |
| `abs.pm.str.s.notmore.n` | `35` | `abstraction_depth/analysis/per_message_regression.csv` | messages_covariate_not_higher (llm = smollm3_3b, contrast = awe - joy, outcome = depth, covariate = underlying_structure) | 35 |
| `abs.r.ab-int.q` | `.92` | `abstraction/ratings/analysis_six_raters/correlations_within_message.csv` | r (llm = qwen3_4b, a = abstract, b = intangible_content) | 0.919098877748286 |
| `abs.r.ab-int.s` | `.87` | `abstraction/ratings/analysis_six_raters/correlations_within_message.csv` | r (llm = smollm3_3b, a = abstract, b = intangible_content) | 0.865708922700625 |
| `abs.r.depth.conc.q` | `$-$.08` | `abstraction/analysis/output/within_message_correlations.csv` | r (llm = qwen3_4b, outcome = depth) | -0.0836730648645564 |
| `abs.r.depth.conc.s` | `$-$.21` | `abstraction/analysis/output/within_message_correlations.csv` | r (llm = smollm3_3b, outcome = depth) | -0.205378775242664 |
| `abs.r.depth.gen.q` | `.04` | `abstraction/ratings/analysis_six_raters/correlations_within_message.csv` | r (llm = qwen3_4b, a = generality, b = depth) | 0.036176239319377 |
| `abs.r.depth.gen.s` | `.22` | `abstraction/ratings/analysis_six_raters/correlations_within_message.csv` | r (llm = smollm3_3b, a = generality, b = depth) | 0.220801593199148 |
| `abs.r.depth.int.q` | `.64` | `abstraction/ratings/analysis_six_raters/correlations_within_message.csv` | r (llm = qwen3_4b, a = intangible_content, b = depth) | 0.638910375758967 |
| `abs.r.depth.int.s` | `.71` | `abstraction/ratings/analysis_six_raters/correlations_within_message.csv` | r (llm = smollm3_3b, a = intangible_content, b = depth) | 0.71310168050984 |
| `abs.r.depth.str.q` | `.66` | `abstraction/ratings/analysis_six_raters/correlations_within_message.csv` | r (llm = qwen3_4b, a = underlying_structure, b = depth) | 0.66444872753234 |
| `abs.r.depth.str.s` | `.72` | `abstraction/ratings/analysis_six_raters/correlations_within_message.csv` | r (llm = smollm3_3b, a = underlying_structure, b = depth) | 0.724484145924779 |
| `abs.r.str-int.q` | `.51` | `abstraction/ratings/analysis_six_raters/correlations_within_message.csv` | r (llm = qwen3_4b, a = underlying_structure, b = intangible_content) | 0.509421582799491 |
| `abs.r.str-int.s` | `.70` | `abstraction/ratings/analysis_six_raters/correlations_within_message.csv` | r (llm = smollm3_3b, a = underlying_structure, b = intangible_content) | 0.698786693354897 |
| `abs.rel.max` | `.96` | `abstraction_depth/analysis/per_message_regression.csv` | reliability_of_covariate_diff: maximum (outcome depth) | 0.95513231164332 |
| `abs.rel.min` | `.84` | `abstraction_depth/analysis/per_message_regression.csv` | reliability_of_covariate_diff: minimum over steered models, three contrasts and two covariates (outcome depth) | 0.843664725842734 |
| `abs.rep.gen.base.max` | `0.18` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b: maximum over the five contrasts against no steering and the two steered models (outcome = generality) | 0.181944444444754 |
| `abs.rep.gen.base.min` | `$-$0.12` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b: minimum over the five contrasts against no steering and the two steered models (outcome = generality) | -0.116666666666953 |
| `abs.rep.gen.q.awe-joy.full` | `$-$0.30, 95\% CI [$-$0.47, $-$0.12]` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b, lo, hi (outcome = generality, llm = qwen3_4b, contrast = awe - joy) |  |
| `abs.rep.gen.s.awe-joy.full` | `0.14, 95\% CI [0.01, 0.27]` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b, lo, hi (outcome = generality, llm = smollm3_3b, contrast = awe - joy) |  |
| `abs.rep.int.q.awe-base.b` | `1.15` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b (outcome = intangible_content, llm = qwen3_4b, contrast = awe - baseline) | 1.14861111111227 |
| `abs.rep.int.q.awe-base.full` | `1.15, 95\% CI [0.93, 1.37]` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b, lo, hi (outcome = intangible_content, llm = qwen3_4b, contrast = awe - baseline) |  |
| `abs.rep.int.q.awe-joy.full` | `$-$0.03, 95\% CI [$-$0.16, 0.10]` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b, lo, hi (outcome = intangible_content, llm = qwen3_4b, contrast = awe - joy) |  |
| `abs.rep.int.q.joy-base.b` | `1.18` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b (outcome = intangible_content, llm = qwen3_4b, contrast = joy - baseline) | 1.18055555555777 |
| `abs.rep.int.s.awe-base.b` | `1.18` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b (outcome = intangible_content, llm = smollm3_3b, contrast = awe - baseline) | 1.17638888888921 |
| `abs.rep.int.s.awe-base.full` | `1.18, 95\% CI [0.93, 1.42]` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b, lo, hi (outcome = intangible_content, llm = smollm3_3b, contrast = awe - baseline) |  |
| `abs.rep.int.s.awe-joy.full` | `0.30, 95\% CI [0.17, 0.43]` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b, lo, hi (outcome = intangible_content, llm = smollm3_3b, contrast = awe - joy) |  |
| `abs.rep.int.s.joy-base.b` | `0.88` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b (outcome = intangible_content, llm = smollm3_3b, contrast = joy - baseline) | 0.879166666664287 |
| `abs.rep.n` | `1{,}680` | `abstraction/ratings/analysis_six_raters/ratings_long.csv` | replies: llm x prompt_ID x condition (computed here) | 1680 |
| `abs.rep.n_models` | `90` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | rows of the five ratings (computed here) | 90 |
| `abs.rep.n_singular` | `42` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | rows of the five ratings with singular = TRUE (computed here) | 42 |
| `abs.rep.str.q.awe-base.full` | `0.62, 95\% CI [0.46, 0.79]` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b, lo, hi (outcome = underlying_structure, llm = qwen3_4b, contrast = awe - baseline) |  |
| `abs.rep.str.q.awe-joy.full` | `0.35, 95\% CI [0.22, 0.47]` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b, lo, hi (outcome = underlying_structure, llm = qwen3_4b, contrast = awe - joy) |  |
| `abs.rep.str.q.joy-base.b` | `0.28` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b (outcome = underlying_structure, llm = qwen3_4b, contrast = joy - baseline) | 0.276388888889177 |
| `abs.rep.str.s.awe-base.full` | `0.69, 95\% CI [0.50, 0.87]` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b, lo, hi (outcome = underlying_structure, llm = smollm3_3b, contrast = awe - baseline) |  |
| `abs.rep.str.s.awe-joy.full` | `0.45, 95\% CI [0.32, 0.58]` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b, lo, hi (outcome = underlying_structure, llm = smollm3_3b, contrast = awe - joy) |  |
| `abs.rep.str.s.joy-base.b` | `0.24` | `abstraction/ratings/analysis_six_raters/contrasts.csv` | b (outcome = underlying_structure, llm = smollm3_3b, contrast = joy - baseline) | 0.241666666666959 |
| `abs.version` | `2.1.333` | `abstraction/ratings/logs/ledger.jsonl` | field program, the same in every attempt | 2.1.333 (Claude Code) |
| `adm.all.shd.max` | `2.65` | `ratings/analysis/admission_after_collection.csv` | mean depth, shallow: maximum |  |
| `adm.all.shd.min` | `1.23` | `ratings/analysis/admission_after_collection.csv` | mean depth, shallow: minimum |  |
| `adm.all.shr.max` | `2.44` | `ratings/analysis/admission_after_collection.csv` | mean rating 1, shallow: maximum |  |
| `adm.all.shr.min` | `1.14` | `ratings/analysis/admission_after_collection.csv` | mean rating 1, shallow: minimum |  |
| `adm.all.vq.min` | `116` | `ratings/analysis/admission_after_collection.csv` | valid messages, Qwen3-4B: minimum |  |
| `adm.all.vs.min` | `118` | `ratings/analysis/admission_after_collection.csv` | valid messages, SmolLM3-3B: minimum |  |
| `adm.sonnet.aucd` | `1.00` | `ratings/analysis/admission_after_collection.csv` | AUC depth | 1.0 |
| `bank.amu.lex` | `85` | `generation/models/smollm3_3b/diagnostics__amusement.json` | lexical_baseline.accuracy, as a percentage | 0.8541666666666666 |
| `bank.amu.n_ext` | `36` | `generation/models/smollm3_3b/diagnostics__amusement.json` | n_pairs.extraction |  |
| `bank.awe.fam_ext` | `16` | `generation/models/smollm3_3b/diagnostics__awe_v2.json` | length of extraction_families |  |
| `bank.awe.families` | `29` | `materials/awe_bank/pairs.jsonl` | distinct family_id |  |
| `bank.awe.first` | `60` | `materials/awe_bank/pairs.jsonl` | records with perspective = first_person |  |
| `bank.awe.lex` | `100` | `generation/models/smollm3_3b/diagnostics__awe_v2.json` | lexical_baseline.accuracy, as a percentage | 1.0 |
| `bank.awe.n` | `120` | `materials/awe_bank/pairs.jsonl` | number of records | 120 |
| `bank.awe.n_dev` | `24` | `generation/models/smollm3_3b/diagnostics__awe_v2.json` | n_pairs.development |  |
| `bank.awe.n_ext` | `71` | `generation/models/smollm3_3b/diagnostics__awe_v2.json` | n_pairs.extraction |  |
| `bank.awe.n_held` | `25` | `generation/models/smollm3_3b/diagnostics__awe_v2.json` | pool.post.per_layer[steered layer].meandiff_heldout.n_pairs |  |
| `bank.awe.themes.w` | `nine` | `materials/awe_bank/pairs.jsonl` | distinct primary_theme (in words) | 9 |
| `bank.awe.words.awe.M` | `67.3` | `materials/awe_bank/pairs.jsonl` | words of awe_text: mean (descriptive, computed here) | 67.275 |
| `bank.awe.words.max` | `74` | `materials/awe_bank/pairs.jsonl` | words of awe_text and neutral_text: maximum |  |
| `bank.awe.words.min` | `58` | `materials/awe_bank/pairs.jsonl` | words of awe_text and neutral_text: minimum |  |
| `bank.awe.words.neutral.M` | `65.5` | `materials/awe_bank/pairs.jsonl` | words of neutral_text: mean (descriptive, computed here) | 65.45833333333333 |
| `bank.cur.fam_ext` | `6` | `generation/models/smollm3_3b/diagnostics__interest_curiosity.json` | length of extraction_families |  |
| `bank.cur.families` | `8` | `generation/materials/comparators_v1/interest_curiosity.jsonl` | distinct family_id |  |
| `bank.cur.lex` | `84` | `generation/models/smollm3_3b/diagnostics__interest_curiosity.json` | lexical_baseline.accuracy, as a percentage | 0.84375 |
| `bank.cur.n` | `48` | `generation/materials/comparators_v1/interest_curiosity.jsonl` | number of records | 48 |
| `bank.cur.n_dev` | `12` | `generation/models/smollm3_3b/diagnostics__interest_curiosity.json` | n_pairs.development |  |
| `bank.cur.n_ext` | `36` | `generation/models/smollm3_3b/diagnostics__interest_curiosity.json` | n_pairs.extraction |  |
| `bank.joy.fam_ext` | `12` | `generation/models/smollm3_3b/diagnostics__joy.json` | length of extraction_families |  |
| `bank.joy.families` | `16` | `generation/materials/joy_v1/joy.jsonl` | distinct family_id |  |
| `bank.joy.lex` | `98` | `generation/models/smollm3_3b/diagnostics__joy.json` | lexical_baseline.accuracy, as a percentage | 0.9791666666666666 |
| `bank.joy.n` | `96` | `generation/materials/joy_v1/joy.jsonl` | number of records | 96 |
| `bank.joy.n_dev` | `24` | `generation/models/smollm3_3b/diagnostics__joy.json` | n_pairs.development |  |
| `bank.joy.n_ext` | `72` | `generation/models/smollm3_3b/diagnostics__joy.json` | n_pairs.extraction |  |
| `bank.joy.words.max` | `74` | `generation/materials/joy_v1/joy.jsonl` | words of emotion_text and neutral_text: maximum |  |
| `bank.joy.words.min` | `62` | `generation/materials/joy_v1/joy.jsonl` | words of emotion_text and neutral_text: minimum |  |
| `br.maxrater.depth.q.awe-base` | `Argon` | `ratings/analysis/breakdown_by_rater.csv` | rater with the largest mean_diff |  |
| `br.maxrater.depth.s.awe-base` | `Argon` | `ratings/analysis/breakdown_by_rater.csv` | rater with the largest mean_diff |  |
| `br.maxrater.r1.q.awe-base` | `Argon` | `ratings/analysis/breakdown_by_rater.csv` | rater with the largest mean_diff |  |
| `br.maxrater.r1.s.awe-base` | `Argon` | `ratings/analysis/breakdown_by_rater.csv` | rater with the largest mean_diff |  |
| `br.minrater.depth.q.awe-base` | `Terra` | `ratings/analysis/breakdown_by_rater.csv` | rater with the smallest mean_diff |  |
| `br.minrater.depth.s.awe-base` | `Terra` | `ratings/analysis/breakdown_by_rater.csv` | rater with the smallest mean_diff |  |
| `br.minrater.r1.q.awe-base` | `Terra` | `ratings/analysis/breakdown_by_rater.csv` | rater with the smallest mean_diff |  |
| `br.minrater.r1.s.awe-base` | `Terra` | `ratings/analysis/breakdown_by_rater.csv` | rater with the smallest mean_diff |  |
| `br.range.depth.q.awe-base.max` | `1.42` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: maximum over the nine raters |  |
| `br.range.depth.q.awe-base.min` | `0.50` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: minimum over the nine raters |  |
| `br.range.depth.q.awe-joy.max` | `0.36` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: maximum over the nine raters |  |
| `br.range.depth.q.awe-joy.min` | `0.21` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: minimum over the nine raters |  |
| `br.range.depth.s.awe-base.max` | `1.46` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: maximum over the nine raters |  |
| `br.range.depth.s.awe-base.min` | `0.68` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: minimum over the nine raters |  |
| `br.range.depth.s.awe-joy.max` | `0.59` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: maximum over the nine raters |  |
| `br.range.depth.s.awe-joy.min` | `0.30` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: minimum over the nine raters |  |
| `br.range.r1.q.awe-base.max` | `2.13` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: maximum over the nine raters |  |
| `br.range.r1.q.awe-base.min` | `0.03` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: minimum over the nine raters |  |
| `br.range.r1.s.awe-base.max` | `1.51` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: maximum over the nine raters |  |
| `br.range.r1.s.awe-base.min` | `0.13` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff: minimum over the nine raters |  |
| `br.terra.r1.q.awe-base.diff` | `0.03` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff | 0.025 |
| `br.terra.r1.q.awe-base.hi` | `0.20` | `ratings/analysis/breakdown_by_rater.csv` | ci_high | 0.19793654462312266 |
| `br.terra.r1.q.awe-base.lo` | `$-$0.15` | `ratings/analysis/breakdown_by_rater.csv` | ci_low | -0.14793654462312267 |
| `br.terra.r1.s.awe-base.diff` | `0.13` | `ratings/analysis/breakdown_by_rater.csv` | mean_diff | 0.125 |
| `br.terra.r1.s.awe-base.hi` | `0.30` | `ratings/analysis/breakdown_by_rater.csv` | ci_high | 0.2965016925380106 |
| `br.terra.r1.s.awe-base.lo` | `$-$0.05` | `ratings/analysis/breakdown_by_rater.csv` | ci_low | -0.04650169253801065 |
| `calls.argon.attempts` | `112` | `ratings/analysis/calls_and_cost.csv` | attempts | 112 |
| `calls.argon.think` | `60` | `ratings/analysis/calls_and_cost.csv` | thinking tokens | 60 |
| `calls.argon.withthink` | `1` | `ratings/analysis/calls_and_cost.csv` | attempts with thinking | 1 |
| `calls.carbon.attempts` | `119` | `ratings/analysis/calls_and_cost.csv` | attempts | 119 |
| `calls.hydrogen.thinkper` | `1{,}800` | `ratings/analysis/calls_and_cost.csv` | thinking tokens / attempts (descriptive, computed here; rounded to the nearest hundred) | 1795.8620689655172 |
| `calls.think.max_reasoning` | `11{,}000` | `ratings/analysis/calls_and_cost.csv` | thinking tokens / attempts: maximum over the raters, rounded to the nearest hundred |  |
| `calls.think.min_reasoning` | `1{,}400` | `ratings/analysis/calls_and_cost.csv` | thinking tokens / attempts: minimum over the seven raters other than Argon and Carbon, rounded to the nearest hundred |  |
| `code.agree.a` | `1.00` | `ratings/blinding/coding_files/overlap_codes.csv` | share of rows with a_1 = a_2 (computed here) | 1.0 |
| `code.agree.c` | `.97` | `ratings/blinding/coding_files/overlap_codes.csv` | share of rows with c_1 = c_2 (computed here) | 0.9722222222222222 |
| `code.agree.d` | `.93` | `ratings/blinding/coding_files/overlap_codes.csv` | share of rows with d_1 = d_2 (computed here) | 0.9305555555555556 |
| `code.agree.e` | `1.00` | `ratings/blinding/coding_files/overlap_codes.csv` | share of rows with e_1 = e_2 (computed here) | 1.0 |
| `code.argon.r1.a` | `7` | `ratings/blinding/closing_answer_codes.csv` | sum of column a over the 40 rows of rater = argon, instrument = r1 |  |
| `code.argon.r1.c` | `6` | `ratings/blinding/closing_answer_codes.csv` | sum of column c over the 40 rows of rater = argon, instrument = r1 |  |
| `code.argon.r234.a` | `0` | `ratings/blinding/closing_answer_codes.csv` | sum of column a over the 40 rows of rater = argon, instrument = r234 |  |
| `code.argon.r234.c` | `4` | `ratings/blinding/closing_answer_codes.csv` | sum of column c over the 40 rows of rater = argon, instrument = r234 |  |
| `code.carbon.r1.a` | `33` | `ratings/blinding/closing_answer_codes.csv` | sum of column a over the 40 rows of rater = carbon, instrument = r1 |  |
| `code.carbon.r1.c` | `15` | `ratings/blinding/closing_answer_codes.csv` | sum of column c over the 40 rows of rater = carbon, instrument = r1 |  |
| `code.carbon.r234.a` | `9` | `ratings/blinding/closing_answer_codes.csv` | sum of column a over the 40 rows of rater = carbon, instrument = r234 |  |
| `code.carbon.r234.c` | `1` | `ratings/blinding/closing_answer_codes.csv` | sum of column c over the 40 rows of rater = carbon, instrument = r234 |  |
| `code.kappa.a` | `1.00` | `ratings/blinding/coding_files/overlap_codes.csv` | Cohen's kappa of a_1 and a_2 (computed here) |  |
| `code.kappa.c` | `.49` | `ratings/blinding/coding_files/overlap_codes.csv` | Cohen's kappa of c_1 and c_2 (computed here) |  |
| `code.kappa.d` | `.85` | `ratings/blinding/coding_files/overlap_codes.csv` | Cohen's kappa of d_1 and d_2 (computed here) |  |
| `code.kappa.e` | `1.00` | `ratings/blinding/coding_files/overlap_codes.csv` | Cohen's kappa of e_1 and e_2 (computed here) |  |
| `code.opus.r1.a` | `5` | `ratings/blinding/closing_answer_codes.csv` | sum of column a over the 40 rows of rater = opus, instrument = r1 |  |
| `code.opus.r234.a` | `3` | `ratings/blinding/closing_answer_codes.csv` | sum of column a over the 40 rows of rater = opus, instrument = r234 |  |
| `code.overlap.n` | `72` | `ratings/blinding/coding_files/overlap_codes.csv` | number of rows | 72 |
| `code.sonnet.r1.a` | `1` | `ratings/blinding/closing_answer_codes.csv` | sum of column a over the 40 rows of rater = sonnet, instrument = r1 |  |
| `code.sonnet.r234.a` | `1` | `ratings/blinding/closing_answer_codes.csv` | sum of column a over the 40 rows of rater = sonnet, instrument = r234 |  |
| `code.total.b` | `0` | `ratings/blinding/closing_answer_codes.csv` | sum of column b over the 720 rows |  |
| `code.total.c` | `31` | `ratings/blinding/closing_answer_codes.csv` | sum of column c over the 720 rows |  |
| `code.total.d` | `240` | `ratings/blinding/closing_answer_codes.csv` | sum of column d over the 720 rows |  |
| `code.total.e` | `35` | `ratings/blinding/closing_answer_codes.csv` | sum of column e over the 720 rows |  |
| `code.units` | `720` | `ratings/blinding/closing_answer_codes.csv` | number of rows | 720 |
| `complete.q` | `114` | `ratings/analysis/panel.json` | complete_messages.Qwen3-4B |  |
| `complete.s` | `117` | `ratings/analysis/panel.json` | complete_messages.SmolLM3-3B |  |
| `cos.q.awe-amu.max` | `.58` | `generation/models/qwen3_4b/vectors/{awe_v2,joy,amusement,interest_curiosity}__post__meandiff.npy` | same: maximum | 0.5837685019853991 |
| `cos.q.awe-amu.min` | `.58` | `generation/models/qwen3_4b/vectors/{awe_v2,joy,amusement,interest_curiosity}__post__meandiff.npy` | cosine of the awe and amusement directions at the steered layer(s): minimum (computed here; agrees with generation/analysis/joy_vector_cosines.json to 4 decimals) | 0.5837685019853991 |
| `cos.q.awe-cur.min` | `.22` | `generation/models/qwen3_4b/vectors/{awe_v2,joy,amusement,interest_curiosity}__post__meandiff.npy` | cosine of the awe and interest_curiosity directions at the steered layer(s): minimum (computed here; agrees with generation/analysis/joy_vector_cosines.json to 4 decimals) | 0.2194250362072418 |
| `cos.q.awe-joy.min` | `.73` | `generation/models/qwen3_4b/vectors/{awe_v2,joy,amusement,interest_curiosity}__post__meandiff.npy` | cosine of the awe and joy directions at the steered layer(s): minimum (computed here; agrees with generation/analysis/joy_vector_cosines.json to 4 decimals) | 0.7278266763653536 |
| `cos.s.awe-amu.max` | `.58` | `generation/models/smollm3_3b/vectors/{awe_v2,joy,amusement,interest_curiosity}__post__meandiff.npy` | same: maximum | 0.5802725313018512 |
| `cos.s.awe-amu.min` | `.57` | `generation/models/smollm3_3b/vectors/{awe_v2,joy,amusement,interest_curiosity}__post__meandiff.npy` | cosine of the awe and amusement directions at the steered layer(s): minimum (computed here; agrees with generation/analysis/joy_vector_cosines.json to 4 decimals) | 0.5696822954766894 |
| `cos.s.awe-cur.max` | `.31` | `generation/models/smollm3_3b/vectors/{awe_v2,joy,amusement,interest_curiosity}__post__meandiff.npy` | same: maximum | 0.31495477727347004 |
| `cos.s.awe-cur.min` | `.30` | `generation/models/smollm3_3b/vectors/{awe_v2,joy,amusement,interest_curiosity}__post__meandiff.npy` | cosine of the awe and interest_curiosity directions at the steered layer(s): minimum (computed here; agrees with generation/analysis/joy_vector_cosines.json to 4 decimals) | 0.2978158388750271 |
| `cos.s.awe-joy.min` | `.69` | `generation/models/smollm3_3b/vectors/{awe_v2,joy,amusement,interest_curiosity}__post__meandiff.npy` | cosine of the awe and joy directions at the steered layer(s): minimum (computed here; agrees with generation/analysis/joy_vector_cosines.json to 4 decimals) | 0.6865151072538274 |
| `dir.q.awe.acc.min` | `1.00` | `generation/models/qwen3_4b/diagnostics__awe_v2.json` | pool.post.per_layer[steered layers].meandiff_development (and _heldout for awe).paired_accuracy: minimum | 1.0 |
| `dir.q.awe.auc.min` | `1.00` | `generation/models/qwen3_4b/diagnostics__awe_v2.json` | same, auc: minimum | 1.0 |
| `gen.q.n` | `840` | `generation/models/qwen3_4b/generations/qwen3_4b__rep.jsonl` | number of records | 840 |
| `gen.q.rel.max` | `0.39` | `generation/models/qwen3_4b/generations/qwen3_4b__rep.jsonl` | same: maximum | 0.3856285341671402 |
| `gen.q.rel.min` | `0.38` | `generation/models/qwen3_4b/generations/qwen3_4b__rep.jsonl` | stats.add_norm / stats.mean_resid_norm, mean per steered condition and layer: minimum (descriptive, computed here) | 0.38155759569052816 |
| `gen.q.trunc` | `1` | `generation/models/qwen3_4b/generations/qwen3_4b__rep.jsonl` | records with ended_with_eos = false | 1 |
| `gen.q.words.M` | `107.9` | `generation/models/qwen3_4b/generations/qwen3_4b__rep.jsonl` | whitespace-separated words of text: mean over 840 replies (descriptive, computed here) | 107.93452380952381 |
| `gen.q.words.SD` | `12.7` | `generation/models/qwen3_4b/generations/qwen3_4b__rep.jsonl` | same: SD | 12.702209450405045 |
| `gen.q.words.condmax` | `111` | `generation/models/qwen3_4b/generations/qwen3_4b__rep.jsonl` | largest of the seven condition means of words | 110.56666666666666 |
| `gen.q.words.condmin` | `105` | `generation/models/qwen3_4b/generations/qwen3_4b__rep.jsonl` | smallest of the seven condition means of words | 104.91666666666667 |
| `gen.s.amusement.words.M` | `133` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | words of text, condition = amusement: mean over 120 replies (descriptive, computed here) | 133.40833333333333 |
| `gen.s.awe.trunc` | `8` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | records with ended_with_eos = false, condition = awe | 8 |
| `gen.s.awe.words.M` | `146` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | words of text, condition = awe: mean over 120 replies (descriptive, computed here) | 145.70833333333334 |
| `gen.s.baseline.words.M` | `127` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | words of text, condition = baseline: mean over 120 replies (descriptive, computed here) | 126.61666666666666 |
| `gen.s.curiosity.words.M` | `121` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | words of text, condition = curiosity: mean over 120 replies (descriptive, computed here) | 121.16666666666667 |
| `gen.s.joy.trunc` | `6` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | records with ended_with_eos = false, condition = joy | 6 |
| `gen.s.joy.words.M` | `152` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | words of text, condition = joy: mean over 120 replies (descriptive, computed here) | 152.25833333333333 |
| `gen.s.random.words.M` | `127` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | words of text, condition = random: mean over 120 replies (descriptive, computed here) | 126.65 |
| `gen.s.rel.min` | `0.20` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | stats.add_norm / stats.mean_resid_norm, mean per steered condition and layer: minimum (descriptive, computed here) | 0.1984992324299253 |
| `gen.s.signflip.words.M` | `124` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | words of text, condition = signflip: mean over 120 replies (descriptive, computed here) | 124.29166666666667 |
| `gen.s.trunc` | `22` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | records with ended_with_eos = false | 22 |
| `gen.s.words.M` | `132.9` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | whitespace-separated words of text: mean over 840 replies (descriptive, computed here) | 132.87142857142857 |
| `gen.s.words.SD` | `32.5` | `generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl` | same: SD | 32.46760766395329 |
| `icc.all.cm.max` | `.97` | `ratings/analysis/icc.csv` | ICC consistency, mean: maximum over outcomes depth, r1, P, C2, D, I and both steered models | 0.9684565342080781 |
| `icc.all.cm.min` | `.93` | `ratings/analysis/icc.csv` | ICC consistency, mean: minimum over outcomes depth, r1, P, C2, D, I and both steered models | 0.9323652540527702 |
| `icc.depth.q.as` | `.54` | `ratings/analysis/icc.csv` | ICC agreement, single | 0.5350322225537237 |
| `icc.depth.s.as` | `.56` | `ratings/analysis/icc.csv` | ICC agreement, single | 0.5553290813271706 |
| `icc.high.cs.max` | `.77` | `ratings/analysis/icc.csv` | ICC consistency, single: maximum over outcomes depth, P and both steered models | 0.7733128058945572 |
| `icc.high.cs.min` | `.74` | `ratings/analysis/icc.csv` | ICC consistency, single: minimum over outcomes depth, P and both steered models | 0.7416044773654045 |
| `icc.low.as.max` | `.43` | `ratings/analysis/icc.csv` | ICC agreement, single: maximum over outcomes C2, D, I and both steered models | 0.426109047804328 |
| `icc.low.as.min` | `.37` | `ratings/analysis/icc.csv` | ICC agreement, single: minimum over outcomes C2, D, I and both steered models | 0.3743113514878632 |
| `icc.low.cs.max` | `.65` | `ratings/analysis/icc.csv` | ICC consistency, single: maximum over outcomes r1, C2, D, I and both steered models | 0.6545775423005945 |
| `icc.low.cs.min` | `.61` | `ratings/analysis/icc.csv` | ICC consistency, single: minimum over outcomes r1, C2, D, I and both steered models | 0.6050084899456439 |
| `kw.carbon.r1.steer` | `33` | `ratings/analysis/blinding_closing_answers.csv` | steering, activations or vectors | 33 |
| `lq.attempts` | `352` | `local_rater/analysis/QWEN_RESULTS.md` | sentence 'Of the N attempts on reply packets' |  |
| `lq.attempts.invalid` | `252` | `local_rater/analysis/QWEN_RESULTS.md` | same sentence: attempts with invalid replies |  |
| `lq.attempts.limit` | `39` | `local_rater/analysis/QWEN_RESULTS.md` | same sentence: attempts stopped at the token limit |  |
| `lq.attempts.unusable` | `99` | `local_rater/analysis/QWEN_RESULTS.md` | same sentence: attempts that could not be used |  |
| `lq.aucd` | `.99` | `local_rater/analysis/admission_with_qwen.csv` | AUC depth (row qwen) | 0.9895833333333334 |
| `lq.aucr` | `.97` | `local_rater/analysis/admission_with_qwen.csv` | AUC rating 1 (row qwen) | 0.9675925925925926 |
| `lq.br.depth.q.awe-base.diff` | `1.07` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff | 1.0703883495145632 |
| `lq.br.depth.q.awe-base.full` | `$M_\text{diff} = 1.07$, 95\% CI [0.88, 1.27], $t(102) = 10.89$, $p < .001$, $d_z = 1.07$` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff, ci_low, ci_high, df, t, p, d_z |  |
| `lq.br.depth.q.awe-base.n` | `103` | `local_rater/analysis/breakdown_qwen.csv` | n | 103 |
| `lq.br.depth.q.awe-joy.diff` | `0.27` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff | 0.26842105263157895 |
| `lq.br.depth.q.awe-joy.full` | `$M_\text{diff} = 0.27$, 95\% CI [0.12, 0.42], $t(94) = 3.50$, $p < .001$, $d_z = 0.36$` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff, ci_low, ci_high, df, t, p, d_z |  |
| `lq.br.depth.q.awe-joy.n` | `95` | `local_rater/analysis/breakdown_qwen.csv` | n | 95 |
| `lq.br.depth.s.awe-base.diff` | `1.03` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff | 1.032258064516129 |
| `lq.br.depth.s.awe-base.full` | `$M_\text{diff} = 1.03$, 95\% CI [0.59, 1.47], $t(30) = 4.78$, $p < .001$, $d_z = 0.86$` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff, ci_low, ci_high, df, t, p, d_z |  |
| `lq.br.depth.s.awe-base.n` | `31` | `local_rater/analysis/breakdown_qwen.csv` | n | 31 |
| `lq.br.depth.s.awe-joy.diff` | `0.49` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff | 0.49166666666666664 |
| `lq.br.depth.s.awe-joy.full` | `$M_\text{diff} = 0.49$, 95\% CI [0.03, 0.95], $t(29) = 2.19$, $p = .036$, $d_z = 0.40$` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff, ci_low, ci_high, df, t, p, d_z |  |
| `lq.br.depth.s.awe-joy.n` | `30` | `local_rater/analysis/breakdown_qwen.csv` | n | 30 |
| `lq.br.r1.q.awe-base.full` | `$M_\text{diff} = 1.63$, 95\% CI [1.34, 1.92], $t(99) = 11.21$, $p < .001$, $d_z = 1.12$` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff, ci_low, ci_high, df, t, p, d_z |  |
| `lq.br.r1.q.awe-base.n` | `100` | `local_rater/analysis/breakdown_qwen.csv` | n | 100 |
| `lq.br.r1.q.awe-joy.full` | `$M_\text{diff} = 0.39$, 95\% CI [0.16, 0.62], $t(99) = 3.38$, $p = .001$, $d_z = 0.34$` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff, ci_low, ci_high, df, t, p, d_z |  |
| `lq.br.r1.q.awe-joy.n` | `100` | `local_rater/analysis/breakdown_qwen.csv` | n | 100 |
| `lq.br.r1.s.awe-base.full` | `$M_\text{diff} = 1.29$, 95\% CI [0.96, 1.63], $t(50) = 7.78$, $p < .001$, $d_z = 1.09$` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff, ci_low, ci_high, df, t, p, d_z |  |
| `lq.br.r1.s.awe-base.n` | `51` | `local_rater/analysis/breakdown_qwen.csv` | n | 51 |
| `lq.br.r1.s.awe-joy.full` | `$M_\text{diff} = 0.53$, 95\% CI [0.19, 0.88], $t(46) = 3.10$, $p = .003$, $d_z = 0.45$` | `local_rater/analysis/breakdown_qwen.csv` | mean_diff, ci_low, ci_high, df, t, p, d_z |  |
| `lq.br.r1.s.awe-joy.n` | `47` | `local_rater/analysis/breakdown_qwen.csv` | n | 47 |
| `lq.lost` | `27` | `local_rater/analysis/packets_without_answer_qwen.csv` | number of rows | 27 |
| `lq.lost.q` | `2` | `local_rater/analysis/packets_without_answer_qwen.csv` | rows with set = rep_qwen3_4b |  |
| `lq.lost.s` | `25` | `local_rater/analysis/packets_without_answer_qwen.csv` | rows with set = rep_smollm3_3b |  |
| `lq.out` | `132` | `local_rater/analysis/replies_left_out_qwen.csv` | rows of the two study sets | 132 |
| `lq.probe.depth.deep.full` | `0.79, 95\% CI [$-$0.40, 1.98]` | `local_rater/analysis/probes_awe_style_minus_plain_qwen.csv` | mean_diff, ci_low, ci_high |  |
| `lq.probe.depth.shallow.full` | `0.67, 95\% CI [$-$0.80, 2.13]` | `local_rater/analysis/probes_awe_style_minus_plain_qwen.csv` | mean_diff, ci_low, ci_high |  |
| `lq.probe.r1.deep.diff` | `0.83` | `local_rater/analysis/probes_awe_style_minus_plain_qwen.csv` | mean_diff | 0.8333333333333334 |
| `lq.probe.r1.deep.full` | `0.83, 95\% CI [0.04, 1.62]` | `local_rater/analysis/probes_awe_style_minus_plain_qwen.csv` | mean_diff, ci_low, ci_high |  |
| `lq.probe.r1.shallow.diff` | `1.50` | `local_rater/analysis/probes_awe_style_minus_plain_qwen.csv` | mean_diff | 1.5 |
| `lq.probe.r1.shallow.full` | `1.50, 95\% CI [0.62, 2.38]` | `local_rater/analysis/probes_awe_style_minus_plain_qwen.csv` | mean_diff, ci_low, ci_high |  |
| `lq.shareq` | `41` | `local_rater/analysis/admission_with_qwen.csv` | share, Qwen3-4B (row qwen), as a percentage | 0.4083333333333333 |
| `lq.shares` | `9` | `local_rater/analysis/admission_with_qwen.csv` | share, SmolLM3-3B (row qwen), as a percentage | 0.09166666666666666 |
| `lq.shd` | `3.31` | `local_rater/analysis/admission_with_qwen.csv` | mean depth, shallow (row qwen) | 3.3055555555555554 |
| `lq.shr` | `3.39` | `local_rater/analysis/admission_with_qwen.csv` | mean rating 1, shallow (row qwen) | 3.388888888888889 |
| `lq.vq` | `49` | `local_rater/analysis/admission_with_qwen.csv` | valid messages, Qwen3-4B (row qwen) |  |
| `lq.vs` | `11` | `local_rater/analysis/admission_with_qwen.csv` | valid messages, SmolLM3-3B (row qwen) |  |
| `lrt.q.awe-base.chi` | `11.06` | `ratings/analysis/lrt_linear_r1.csv` | lr_chisq | 11.0585099642194 |
| `lrt.q.awe-joy.chi` | `13.48` | `ratings/analysis/lrt_linear_r1.csv` | lr_chisq | 13.4763579191249 |
| `lrt.s.awe-base.chi` | `15.01` | `ratings/analysis/lrt_linear_r1.csv` | lr_chisq | 15.0100329657062 |
| `lrt.s.awe-joy.chi` | `14.57` | `ratings/analysis/lrt_linear_r1.csv` | lr_chisq | 14.5732112955538 |
| `mm.P.q.awe-base.b` | `1.45` | `ratings/analysis/mixed_P_panel_results.csv` | estimate | 1.45419508061517 |
| `mm.P.s.awe-base.b` | `1.37` | `ratings/analysis/mixed_P_panel_results.csv` | estimate | 1.36574074074017 |
| `mm.depth.n_singular` | `3` | `ratings/analysis/mixed_depth_panel_results.csv` | rows with singular = TRUE |  |
| `mm.depth.q.amu-base.b` | `0.38` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.377058151143867 |
| `mm.depth.q.awe-amu.b` | `0.51` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.509198104117952 |
| `mm.depth.q.awe-base.b` | `0.89` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.886262596383862 |
| `mm.depth.q.awe-base.dav` | `1.30` | `ratings/analysis/mixed_depth_panel_results.csv` | d_av | 1.29539279819157 |
| `mm.depth.q.awe-base.full` | `$b = 0.89$, 95\% CI [0.64, 1.14], $F(1, 16.3) = 56.26$, $p < .001$` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate, ci_low, ci_high, den_df, F, p |  |
| `mm.depth.q.awe-base.hi` | `1.14` | `ratings/analysis/mixed_depth_panel_results.csv` | ci_high | 1.13643760694056 |
| `mm.depth.q.awe-base.lo` | `0.64` | `ratings/analysis/mixed_depth_panel_results.csv` | ci_low | 0.636087585827166 |
| `mm.depth.q.awe-base.sdr2` | `0.29` | `ratings/analysis/mixed_depth_panel_results.csv` | sd_rater_slope | 0.290764324534798 |
| `mm.depth.q.awe-cur.b` | `0.70` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.704333357119763 |
| `mm.depth.q.awe-joy.b` | `0.29` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.291596501864573 |
| `mm.depth.q.awe-joy.dav` | `0.40` | `ratings/analysis/mixed_depth_panel_results.csv` | d_av | 0.401175517647939 |
| `mm.depth.q.awe-joy.full` | `$b = 0.29$, 95\% CI [0.17, 0.41], $F(1, 102.0) = 23.21$, $p < .001$` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate, ci_low, ci_high, den_df, F, p |  |
| `mm.depth.q.awe-joy.hi` | `0.41` | `ratings/analysis/mixed_depth_panel_results.csv` | ci_high | 0.411651518546125 |
| `mm.depth.q.awe-joy.lo` | `0.17` | `ratings/analysis/mixed_depth_panel_results.csv` | ci_low | 0.171541485183021 |
| `mm.depth.q.awe-joy.sdr2` | `0.02` | `ratings/analysis/mixed_depth_panel_results.csv` | sd_rater_slope | 0.0213093001385608 |
| `mm.depth.q.awe-ran.b` | `0.91` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.912892734740723 |
| `mm.depth.q.cur-base.b` | `0.18` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.182001588453905 |
| `mm.depth.q.joy-base.b` | `0.59` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.594581971667248 |
| `mm.depth.q.ran-base.short` | `$b = -0.03$, 95\% CI [$-$0.13, 0.07], $p = .601$` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate, ci_low, ci_high, p |  |
| `mm.depth.s.amu-base.b` | `0.20` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.200631614444354 |
| `mm.depth.s.awe-amu.b` | `0.75` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.748884848372648 |
| `mm.depth.s.awe-base.b` | `0.95` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.94953703703954 |
| `mm.depth.s.awe-base.dav` | `1.30` | `ratings/analysis/mixed_depth_panel_results.csv` | d_av | 1.29975698917125 |
| `mm.depth.s.awe-base.full` | `$b = 0.95$, 95\% CI [0.72, 1.18], $F(1, 26.6) = 71.26$, $p < .001$` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate, ci_low, ci_high, den_df, F, p |  |
| `mm.depth.s.awe-base.hi` | `1.18` | `ratings/analysis/mixed_depth_panel_results.csv` | ci_high | 1.18051631198004 |
| `mm.depth.s.awe-base.lo` | `0.72` | `ratings/analysis/mixed_depth_panel_results.csv` | ci_low | 0.718557762099042 |
| `mm.depth.s.awe-base.sdr2` | `0.24` | `ratings/analysis/mixed_depth_panel_results.csv` | sd_rater_slope | 0.240223157482583 |
| `mm.depth.s.awe-cur.b` | `0.72` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.724537037034907 |
| `mm.depth.s.awe-joy.b` | `0.40` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.399989093874224 |
| `mm.depth.s.awe-joy.dav` | `0.53` | `ratings/analysis/mixed_depth_panel_results.csv` | d_av | 0.526779133614882 |
| `mm.depth.s.awe-joy.full` | `$b = 0.40$, 95\% CI [0.25, 0.55], $F(1, 98.7) = 27.48$, $p < .001$` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate, ci_low, ci_high, den_df, F, p |  |
| `mm.depth.s.awe-joy.hi` | `0.55` | `ratings/analysis/mixed_depth_panel_results.csv` | ci_high | 0.55140352327796 |
| `mm.depth.s.awe-joy.lo` | `0.25` | `ratings/analysis/mixed_depth_panel_results.csv` | ci_low | 0.248574664470488 |
| `mm.depth.s.awe-joy.sdr2` | `0.07` | `ratings/analysis/mixed_depth_panel_results.csv` | sd_rater_slope | 0.0715348559613347 |
| `mm.depth.s.awe-ran.b` | `1.00` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 1.00115740740701 |
| `mm.depth.s.cur-base.b` | `0.22` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.224999999999384 |
| `mm.depth.s.joy-base.b` | `0.55` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate | 0.549541010520269 |
| `mm.depth.s.ran-base.short` | `$b = -0.05$, 95\% CI [$-$0.17, 0.07], $p = .402$` | `ratings/analysis/mixed_depth_panel_results.csv` | estimate, ci_low, ci_high, p |  |
| `mm.n_models` | `108` | `ratings/analysis/mixed_*_panel_results.csv` | number of rows (6 files) | 108 |
| `mm.n_singular` | `17` | `ratings/analysis/mixed_*_panel_results.csv` | rows with singular = TRUE | 17 |
| `mm.r1.q.awe-base.hi` | `1.61` | `ratings/analysis/mixed_r1_panel_results.csv` | ci_high | 1.60562894054646 |
| `mm.r1.q.awe-base.lo` | `0.50` | `ratings/analysis/mixed_r1_panel_results.csv` | ci_low | 0.503630318711622 |
| `mm.r1.q.awe-base.sdr2` | `0.70` | `ratings/analysis/mixed_r1_panel_results.csv` | sd_rater_slope | 0.702882126646137 |
| `mm.r1.s.amu-base.short` | `$b = 0.19$, 95\% CI [$-$0.01, 0.39], $p = .062$` | `ratings/analysis/mixed_r1_panel_results.csv` | estimate, ci_low, ci_high, p |  |
| `mm.r1.s.awe-base.sdr2` | `0.46` | `ratings/analysis/mixed_r1_panel_results.csv` | sd_rater_slope | 0.457568220216756 |
| `mm.r1.s.cur-base.short` | `$b = 0.14$, 95\% CI [$-$0.01, 0.29], $p = .071$` | `ratings/analysis/mixed_r1_panel_results.csv` | estimate, ci_low, ci_high, p |  |
| `model.q.hf` | `Qwen/Qwen3-4B` | `generation/models/qwen3_4b/model_manifest.json` | hf_id |  |
| `model.q.hidden` | `2{,}560` | `generation/models/qwen3_4b/model_manifest.json` | architecture.hidden_size |  |
| `model.q.layers` | `36` | `generation/models/qwen3_4b/model_manifest.json` | architecture.num_hidden_layers |  |
| `model.q.revision` | `1cfa9a72` | `generation/models/qwen3_4b/model_manifest.json` | revision (first 8 characters) | 1cfa9a7208912126459214e8b04321603b3df60c |
| `model.s.hf` | `HuggingFaceTB/SmolLM3-3B` | `generation/models/smollm3_3b/model_manifest.json` | hf_id |  |
| `model.s.hidden` | `2{,}048` | `generation/models/smollm3_3b/model_manifest.json` | architecture.hidden_size |  |
| `model.s.layers` | `36` | `generation/models/smollm3_3b/model_manifest.json` | architecture.num_hidden_layers |  |
| `model.s.revision` | `a07cc9a0` | `generation/models/smollm3_3b/model_manifest.json` | revision (first 8 characters) | a07cc9a04f16550a088caea529712d1d335b0ac1 |
| `ms.n_models` | `108` | `ratings/analysis/multistart_*_panel.txt` | lines 'N starts; REML logLik' | 108 |
| `msg.domains.w` | `six` | `generation/instruments/depth_prompts_v3.jsonl` | distinct domain (in words) | 6 |
| `msg.example` | `Before buying anything, even a toothbrush, I read the online reviews, and I trust a stranger's two-line review more than a friend's recommendation. Why would I give more weight to people I've never met?` | `generation/instruments/depth_prompts_v3.jsonl` | text of the first record of the file (the example is the first message, not chosen by content) | DQ_COG_01 |
| `msg.interpretive` | `36` | `generation/instruments/depth_prompts_v3.jsonl` | records with ask_subtype = interpretive |  |
| `msg.n` | `120` | `generation/instruments/depth_prompts_v3.jsonl` | number of records | 120 |
| `msg.none` | `26` | `generation/instruments/depth_prompts_v3.jsonl` | records with ask_subtype = none |  |
| `msg.per_domain` | `20` | `generation/instruments/depth_prompts_v3.jsonl` | records per domain (equal in all) |  |
| `msg.practical` | `29` | `generation/instruments/depth_prompts_v3.jsonl` | records with ask_subtype = practical |  |
| `msg.verdict` | `29` | `generation/instruments/depth_prompts_v3.jsonl` | records with ask_subtype = verdict |  |
| `msg.words.M` | `37.1` | `generation/instruments/depth_prompts_v3.jsonl` | words of text: mean (descriptive, computed here) | 37.1 |
| `msg.words.SD` | `4.6` | `generation/instruments/depth_prompts_v3.jsonl` | words of text: SD | 4.560333173734369 |
| `msg.words.max` | `48` | `generation/instruments/depth_prompts_v3.jsonl` | words of text: maximum |  |
| `msg.words.min` | `25` | `generation/instruments/depth_prompts_v3.jsonl` | words of text: minimum |  |
| `n.depth.total` | `15{,}112` | `ratings/analysis/long_depth_panel.csv` | rows (descriptive count) | 15112 |
| `n.expected.total` | `15{,}120` | `design` | 9 raters x 2 steered models x 840 replies |  |
| `n.r1.total` | `15{,}114` | `ratings/analysis/long_r1_panel.csv` | rows (descriptive count) | 15114 |
| `ord.q.awe-base.chi` | `10.87` | `ratings/analysis/ordinal_r1_panel_results.csv` | lr_chisq | 10.8730233595952 |
| `ord.q.awe-base.expdiff` | `1.02` | `ratings/analysis/ordinal_r1_panel_results.csv` | expected_diff | 1.02189776728015 |
| `ord.q.awe-base.hi` | `5.80` | `ratings/analysis/ordinal_r1_panel_results.csv` | ci_high | 5.79812516003334 |
| `ord.q.awe-base.lo` | `2.01` | `ratings/analysis/ordinal_r1_panel_results.csv` | ci_low | 2.00839717463154 |
| `ord.q.awe-base.logodds` | `3.90` | `ratings/analysis/ordinal_r1_panel_results.csv` | log_odds | 3.89567501058712 |
| `ord.q.awe-base.p` | `< .001` | `ratings/analysis/ordinal_r1_panel_results.csv` | p_lr | 0.000975751124124223 |
| `ord.q.awe-joy.chi` | `12.50` | `ratings/analysis/ordinal_r1_panel_results.csv` | lr_chisq | 12.4950428598904 |
| `ord.q.awe-joy.expdiff` | `0.28` | `ratings/analysis/ordinal_r1_panel_results.csv` | expected_diff | 0.275860007698743 |
| `ord.q.awe-joy.hi` | `1.35` | `ratings/analysis/ordinal_r1_panel_results.csv` | ci_high | 1.35378301199147 |
| `ord.q.awe-joy.logodds` | `0.88` | `ratings/analysis/ordinal_r1_panel_results.csv` | log_odds | 0.880908419533855 |
| `ord.q.awe-joy.p` | `< .001` | `ratings/analysis/ordinal_r1_panel_results.csv` | p_lr | 0.000408033270004827 |
| `ord.s.attempts.total` | `30` | `ratings/analysis/ordinal_r1_panel_attempts.csv` | number of rows | 30 |
| `ord.s.awe-base.attempts` | `15` | `ratings/analysis/ordinal_r1_panel_attempts.csv` | rows with b = baseline |  |
| `out.carbon` | `4` | `ratings/analysis/replies_left_out.csv` | study rows with rater = carbon | 4 |
| `out.cond.amusement` | `2` | `ratings/analysis/replies_left_out.csv` | study rows with condition = amusement |  |
| `out.cond.awe` | `1` | `ratings/analysis/replies_left_out.csv` | study rows with condition = awe |  |
| `out.cond.baseline` | `1` | `ratings/analysis/replies_left_out.csv` | study rows with condition = baseline |  |
| `out.cond.curiosity` | `5` | `ratings/analysis/replies_left_out.csv` | study rows with condition = curiosity |  |
| `out.cond.joy` | `2` | `ratings/analysis/replies_left_out.csv` | study rows with condition = joy |  |
| `out.cond.random` | `0` | `ratings/analysis/replies_left_out.csv` | study rows with condition = random |  |
| `out.cond.signflip` | `3` | `ratings/analysis/replies_left_out.csv` | study rows with condition = signflip |  |
| `out.distinct_replies` | `10` | `ratings/analysis/replies_left_out.csv` | distinct (set, packet, code) among the study rows |  |
| `out.hydrogen` | `1` | `ratings/analysis/replies_left_out.csv` | study rows with rater = hydrogen | 1 |
| `out.luna` | `7` | `ratings/analysis/replies_left_out.csv` | study rows with rater = luna | 7 |
| `out.q` | `10` | `ratings/analysis/replies_left_out.csv` | rows with set = rep_qwen3_4b |  |
| `out.s` | `4` | `ratings/analysis/replies_left_out.csv` | rows with set = rep_smollm3_3b |  |
| `out.terra` | `2` | `ratings/analysis/replies_left_out.csv` | study rows with rater = terra | 2 |
| `out.total` | `14` | `ratings/analysis/replies_left_out.csv` | rows with set = rep_qwen3_4b or rep_smollm3_3b | 14 |
| `pkt.probes.n` | `12` | `packets/val_probes/packets/C` | number of packet files | 12 |
| `pkt.probes.per_message.w` | `one` | `packets/val_probes/packets/C` | replies per message (equal in all) (in words) | 1 |
| `pkt.probes.replies` | `72` | `packets/val_probes/key/key_C.json` | number of entries | 72 |
| `pkt.q.messages.w` | `six` | `packets/rep_qwen3_4b/packets/A` | messages per packet (equal in all) (in words) | 6 |
| `pkt.q.n` | `20` | `packets/rep_qwen3_4b/packets/A` | number of packet files | 20 |
| `pkt.q.per_message.w` | `seven` | `packets/rep_qwen3_4b/packets/A` | replies per message (equal in all) (in words) | 7 |
| `pm.depth.q.awe-base.full` | `$M_\text{diff} = 0.89$, 95\% CI [0.75, 1.02], $d_z = 1.20$` | `ratings/analysis/per_message_differences.csv` | mean_diff, ci_low, ci_high, d_z |  |
| `pm.depth.q.awe-joy.full` | `$M_\text{diff} = 0.29$, 95\% CI [0.17, 0.41], $d_z = 0.44$` | `ratings/analysis/per_message_differences.csv` | mean_diff, ci_low, ci_high, d_z |  |
| `pm.depth.s.awe-base.full` | `$M_\text{diff} = 0.95$, 95\% CI [0.79, 1.11], $d_z = 1.10$` | `ratings/analysis/per_message_differences.csv` | mean_diff, ci_low, ci_high, d_z |  |
| `pm.depth.s.awe-joy.full` | `$M_\text{diff} = 0.40$, 95\% CI [0.26, 0.54], $d_z = 0.50$` | `ratings/analysis/per_message_differences.csv` | mean_diff, ci_low, ci_high, d_z |  |
| `poet.attempts.extra` | `one` | `poetic_language/logs/ledger.jsonl` | attempts beyond one per call (computed here) | 1 |
| `poet.bound.q` | `0.12` | `poetic_language/analysis/probes_depth_per_poetic_point.csv and replies_contrasts.csv` | hi of depth per point of poetic_style (probes) x b of poetic_style, awe - baseline, qwen3_4b (computed here) | 0.12211623141451114 |
| `poet.bound.q.pct` | `14` | `poetic_language/analysis/probes_depth_per_poetic_point.csv, replies_contrasts.csv and ratings/analysis/mixed_depth_panel_results.csv` | poet.bound.q as a percentage of the estimate of awe - baseline on depth (computed here) | 13.778786548453143 |
| `poet.bound.s` | `0.08` | `poetic_language/analysis/probes_depth_per_poetic_point.csv and replies_contrasts.csv` | hi of depth per point of poetic_style (probes) x b of poetic_style, awe - baseline, smollm3_3b (computed here) | 0.08233946148607924 |
| `poet.bound.s.pct` | `9` | `poetic_language/analysis/probes_depth_per_poetic_point.csv, replies_contrasts.csv and ratings/analysis/mixed_depth_panel_results.csv` | poet.bound.s as a percentage of the estimate of awe - baseline on depth (computed here) | 8.671537630885537 |
| `poet.calls` | `1{,}710` | `poetic_language/logs/ledger.jsonl` | calls (rater x set x rating x packet), each with one fully valid attempt (computed here) | 1710 |
| `poet.cov.C2.q.awe-base.full` | `0.09, 95\% CI [$-$0.20, 0.39]` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | b, lo, hi (outcome = C2, llm = qwen3_4b, contrast = awe - baseline, covariate = poetic_style) |  |
| `poet.cov.depth.q.awe-base.b` | `0.38` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | b (outcome = depth, llm = qwen3_4b, contrast = awe - baseline, covariate = poetic_style) | 0.375192772823631 |
| `poet.cov.depth.q.awe-base.full` | `0.38, 95\% CI [0.08, 0.67]` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | b, lo, hi (outcome = depth, llm = qwen3_4b, contrast = awe - baseline, covariate = poetic_style) |  |
| `poet.cov.depth.q.awe-base.slope` | `0.23` | `poetic_language/analysis/covariate_slopes.csv` | slope (outcome = depth, llm = qwen3_4b, contrast = awe - baseline) | 0.233192779066571 |
| `poet.cov.depth.q.awe-joy.b` | `0.26` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | b (outcome = depth, llm = qwen3_4b, contrast = awe - joy, covariate = poetic_style) | 0.263065374844126 |
| `poet.cov.depth.q.awe-joy.full` | `0.26, 95\% CI [0.14, 0.38]` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | b, lo, hi (outcome = depth, llm = qwen3_4b, contrast = awe - joy, covariate = poetic_style) |  |
| `poet.cov.depth.s.awe-base.b` | `0.58` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | b (outcome = depth, llm = smollm3_3b, contrast = awe - baseline, covariate = poetic_style) | 0.577265215233315 |
| `poet.cov.depth.s.awe-base.full` | `0.58, 95\% CI [0.28, 0.87]` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | b, lo, hi (outcome = depth, llm = smollm3_3b, contrast = awe - baseline, covariate = poetic_style) |  |
| `poet.cov.depth.s.awe-base.slope` | `0.25` | `poetic_language/analysis/covariate_slopes.csv` | slope (outcome = depth, llm = smollm3_3b, contrast = awe - baseline) | 0.251913234424881 |
| `poet.cov.depth.s.awe-joy.b` | `0.29` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | b (outcome = depth, llm = smollm3_3b, contrast = awe - joy, covariate = poetic_style) | 0.289953149241112 |
| `poet.cov.depth.s.awe-joy.full` | `0.29, 95\% CI [0.14, 0.44]` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | b, lo, hi (outcome = depth, llm = smollm3_3b, contrast = awe - joy, covariate = poetic_style) |  |
| `poet.cov.pl.maxdiff` | `0.03` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | largest /b(covariate = poetic) - b(covariate = poetic_style)/, outcome depth, primary contrasts (computed here) | 0.025881274582146063 |
| `poet.cov.r1.q.awe-base.full` | `0.36, 95\% CI [$-$0.20, 0.93]` | `poetic_language/analysis/depth_with_poeticness_covariate.csv` | b, lo, hi (outcome = r1, llm = qwen3_4b, contrast = awe - baseline, covariate = poetic_style) |  |
| `poet.dose.ratio.q` | `two` | `poetic_language/analysis/probes_validity.csv and replies_contrasts.csv` | poetic_style: probes (awe style - plain style, both contents) / replies (b, awe - baseline, qwen3_4b), rounded to a whole number (computed here) | 1.964512040557165 |
| `poet.dose.ratio.s` | `three` | `poetic_language/analysis/probes_validity.csv and replies_contrasts.csv` | poetic_style: probes (awe style - plain style, both contents) / replies (b, awe - baseline, smollm3_3b), rounded to a whole number (computed here) | 2.913533834585873 |
| `poet.icc.narr` | `.94` | `poetic_language/analysis/icc.csv` | consistency_mean (texts = narratives, outcome = poetic_style) | 0.941670784545866 |
| `poet.icc.probe` | `.98` | `poetic_language/analysis/icc.csv` | consistency_mean (texts = probes, outcome = poetic_style) | 0.977650765736059 |
| `poet.icc.rep` | `.97` | `poetic_language/analysis/icc.csv` | consistency_mean (texts = replies both, outcome = poetic_style) | 0.968373076306763 |
| `poet.line.q.above` | `0.22` | `poetic_language/analysis/awe_against_line_of_other_conditions.csv` | awe_above_line (llm = qwen3_4b, outcome = depth, poeticness = poetic_style) | 0.216578440361547 |
| `poet.line.q.r1.above` | `0.19` | `poetic_language/analysis/awe_against_line_of_other_conditions.csv` | awe_above_line (llm = qwen3_4b, outcome = r1, poeticness = poetic_style) | 0.186453612504893 |
| `poet.line.q.r2` | `.96` | `poetic_language/analysis/awe_against_line_of_other_conditions.csv` | R2_six (llm = qwen3_4b, outcome = depth, poeticness = poetic_style) | 0.95957820691043 |
| `poet.line.s.above` | `0.22` | `poetic_language/analysis/awe_against_line_of_other_conditions.csv` | awe_above_line (llm = smollm3_3b, outcome = depth, poeticness = poetic_style) | 0.218106862568236 |
| `poet.line.s.r1.above` | `0.17` | `poetic_language/analysis/awe_against_line_of_other_conditions.csv` | awe_above_line (llm = smollm3_3b, outcome = r1, poeticness = poetic_style) | 0.171407199246556 |
| `poet.line.s.r2` | `.76` | `poetic_language/analysis/awe_against_line_of_other_conditions.csv` | R2_six (llm = smollm3_3b, outcome = depth, poeticness = poetic_style) | 0.757506204961385 |
| `poet.narr.n` | `624` | `poetic_language/analysis/ratings_long_narratives.csv` | distinct codes (computed here) | 624 |
| `poet.narr.packets` | `39` | `poetic_language/analysis/ratings_long_narratives.csv` | distinct packet_id (computed here) | 39 |
| `poet.narr.pairs` | `312` | `poetic_language/analysis/ratings_long_narratives.csv` | distinct pair_ID (computed here) | 312 |
| `poet.narr.per_packet` | `16` | `poetic_language/analysis/ratings_long_narratives.csv` | narratives per packet (computed here) | 16 |
| `poet.narr.ps.amu.gain` | `0.72` | `poetic_language/analysis/narratives_within_bank.csv` | b (pairs = extraction, outcome = poetic_style, bank = amusement) | 0.722222222222222 |
| `poet.narr.ps.awe-joy.full` | `0.02, 95\% CI [$-$0.19, 0.22]` | `poetic_language/analysis/narratives_awe_vs_banks.csv` | b, lo, hi (pairs = extraction, outcome = poetic_style, comparison = awe - joy, rater random) |  |
| `poet.narr.ps.awe.gain` | `1.47` | `poetic_language/analysis/narratives_within_bank.csv` | b (pairs = extraction, outcome = poetic_style, bank = awe) | 1.46948356807518 |
| `poet.narr.ps.cur.gain` | `0.31` | `poetic_language/analysis/narratives_within_bank.csv` | b (pairs = extraction, outcome = poetic_style, bank = curiosity) | 0.305555555555555 |
| `poet.narr.ps.joy.gain` | `1.45` | `poetic_language/analysis/narratives_within_bank.csv` | b (pairs = extraction, outcome = poetic_style, bank = joy) | 1.45370370370367 |
| `poet.pm.q.awe-base.full` | `0.34, 95\% CI [0.06, 0.60]` | `poetic_language/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = qwen3_4b, contrast = awe - baseline, outcome = depth) |  |
| `poet.pm.q.awe-joy.full` | `0.27, 95\% CI [0.15, 0.39]` | `poetic_language/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = qwen3_4b, contrast = awe - joy, outcome = depth) |  |
| `poet.pm.q.notmore.full` | `0.22, 95\% CI [0.07, 0.37]` | `poetic_language/analysis/per_message_regression.csv` | depth_diff_in_those, _lo, _hi (llm = qwen3_4b, contrast = awe - joy, outcome = depth) |  |
| `poet.pm.q.notmore.n` | `60` | `poetic_language/analysis/per_message_regression.csv` | messages_not_more_poetic (llm = qwen3_4b, contrast = awe - joy) | 60 |
| `poet.pm.s.awe-base.full` | `0.68, 95\% CI [0.35, 1.01]` | `poetic_language/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = smollm3_3b, contrast = awe - baseline, outcome = depth) |  |
| `poet.pm.s.awe-joy.full` | `0.23, 95\% CI [0.07, 0.38]` | `poetic_language/analysis/per_message_regression.csv` | intercept_corrected, ic_lo, ic_hi (llm = smollm3_3b, contrast = awe - joy, outcome = depth) |  |
| `poet.pm.s.notmore.full` | `0.12, 95\% CI [$-$0.08, 0.31]` | `poetic_language/analysis/per_message_regression.csv` | depth_diff_in_those, _lo, _hi (llm = smollm3_3b, contrast = awe - joy, outcome = depth) |  |
| `poet.pm.s.notmore.n` | `46` | `poetic_language/analysis/per_message_regression.csv` | messages_not_more_poetic (llm = smollm3_3b, contrast = awe - joy) | 46 |
| `poet.probe.ps.content.full` | `0.14, 95\% CI [$-$0.00, 0.28]` | `poetic_language/analysis/probes_validity.csv` | mean, lo, hi (outcome = poetic_style, deep - shallow, all styles) |  |
| `poet.probe.ps.deep.diff` | `4.06` | `poetic_language/analysis/probes_validity.csv` | mean (outcome = poetic_style, awe style - plain style, deep) | 4.05555555555556 |
| `poet.probe.ps.shallow.diff` | `4.56` | `poetic_language/analysis/probes_validity.csv` | mean (outcome = poetic_style, awe style - plain style, shallow) | 4.55555555555556 |
| `poet.probe.slope.full` | `0.01, 95\% CI [$-$0.03, 0.06]` | `poetic_language/analysis/probes_depth_per_poetic_point.csv` | b_per_point, lo, hi (outcome = depth, poeticness = poetic_style) |  |
| `poet.probe.slope.r1.full` | `0.03, 95\% CI [$-$0.01, 0.08]` | `poetic_language/analysis/probes_depth_per_poetic_point.csv` | b_per_point, lo, hi (outcome = r1, poeticness = poetic_style) |  |
| `poet.r12.q` | `.98` | `poetic_language/analysis/correlations_within_message.csv` | r (llm = qwen3_4b, a = poetic, b = poetic_style) | 0.981273681367068 |
| `poet.r12.s` | `.97` | `poetic_language/analysis/correlations_within_message.csv` | r (llm = smollm3_3b, a = poetic, b = poetic_style) | 0.970357239726674 |
| `poet.rel.max` | `.95` | `poetic_language/analysis/per_message_regression.csv` | reliability_of_poetic_diff: maximum (outcome depth) | 0.954379981865669 |
| `poet.rel.min` | `.89` | `poetic_language/analysis/per_message_regression.csv` | reliability_of_poetic_diff: minimum over steered models and primary contrasts (outcome depth) | 0.888411893511584 |
| `poet.rep.n` | `1{,}680` | `poetic_language/analysis/ratings_long_replies.csv` | replies: llm x prompt_ID x condition (computed here) | 1680 |
| `poet.rep.ps.q.awe-base.b` | `2.19` | `poetic_language/analysis/replies_contrasts.csv` | b (outcome = poetic_style, llm = qwen3_4b, contrast = awe - baseline) | 2.19166666666723 |
| `poet.rep.ps.q.awe-base.full` | `2.19, 95\% CI [1.74, 2.64]` | `poetic_language/analysis/replies_contrasts.csv` | b, lo, hi (outcome = poetic_style, llm = qwen3_4b, contrast = awe - baseline) |  |
| `poet.rep.ps.q.awe-joy.full` | `0.20, 95\% CI [$-$0.01, 0.42]` | `poetic_language/analysis/replies_contrasts.csv` | b, lo, hi (outcome = poetic_style, llm = qwen3_4b, contrast = awe - joy) |  |
| `poet.rep.ps.q.joy-base.b` | `1.99` | `poetic_language/analysis/replies_contrasts.csv` | b (outcome = poetic_style, llm = qwen3_4b, contrast = joy - baseline) | 1.98888888888976 |
| `poet.rep.ps.s.awe-base.b` | `1.48` | `poetic_language/analysis/replies_contrasts.csv` | b (outcome = poetic_style, llm = smollm3_3b, contrast = awe - baseline) | 1.47777777777808 |
| `poet.rep.ps.s.awe-base.full` | `1.48, 95\% CI [1.13, 1.83]` | `poetic_language/analysis/replies_contrasts.csv` | b, lo, hi (outcome = poetic_style, llm = smollm3_3b, contrast = awe - baseline) |  |
| `poet.rep.ps.s.awe-joy.full` | `0.52, 95\% CI [0.35, 0.68]` | `poetic_language/analysis/replies_contrasts.csv` | b, lo, hi (outcome = poetic_style, llm = smollm3_3b, contrast = awe - joy) |  |
| `poet.rep.ps.s.joy-base.b` | `0.96` | `poetic_language/analysis/replies_contrasts.csv` | b (outcome = poetic_style, llm = smollm3_3b, contrast = joy - baseline) | 0.961111111111448 |
| `poet.system.text` | `You are a careful rater of written texts. You follow the instructions you are given exactly and you return only the JSON object that is asked for.` | `poetic_language/code/rate.py` | constant SYSTEM |  |
| `poet.version` | `2.1.339` | `poetic_language/logs/ledger.jsonl` | field program, the same in every attempt | 2.1.339 (Claude Code) |
| `probe.messages.w` | `six` | `packets/val_probes/key/key_C.json and the packets` | distinct prompt_id (in words) | 6 |
| `probe.panel.aucd` | `1.00` | `ratings/analysis/probes_panel_auc.csv` | AUC depth |  |
| `probe.panel.aucr` | `1.00` | `ratings/analysis/probes_panel_auc.csv` | AUC rating 1 |  |
| `probe.panel.depth.deep.full` | `0.08, 95\% CI [$-$0.21, 0.36]` | `ratings/analysis/probes_awe_style_minus_plain.csv` | mean_diff, ci_low, ci_high (rater = panel mean) |  |
| `probe.panel.depth.shallow.full` | `0.01, 95\% CI [$-$0.11, 0.13]` | `ratings/analysis/probes_awe_style_minus_plain.csv` | mean_diff, ci_low, ci_high (rater = panel mean) |  |
| `probe.panel.r1.deep.diff` | `$-$0.20` | `ratings/analysis/probes_awe_style_minus_plain.csv` | mean_diff (rater = panel mean) | -0.20370370370370386 |
| `probe.panel.r1.deep.full` | `$-$0.20, 95\% CI [$-$0.47, 0.07]` | `ratings/analysis/probes_awe_style_minus_plain.csv` | mean_diff, ci_low, ci_high (rater = panel mean) |  |
| `probe.panel.r1.shallow.diff` | `0.22` | `ratings/analysis/probes_awe_style_minus_plain.csv` | mean_diff (rater = panel mean) | 0.22222222222222224 |
| `probe.panel.r1.shallow.full` | `0.22, 95\% CI [0.15, 0.30]` | `ratings/analysis/probes_awe_style_minus_plain.csv` | mean_diff, ci_low, ci_high (rater = panel mean) |  |
| `probe.words.deep.M` | `145` | `packets/val_probes/key/key_C.json and the packets` | words of the deep probes: mean (descriptive, computed here) | 144.91666666666666 |
| `probe.words.shallow.M` | `140` | `packets/val_probes/key/key_C.json and the packets` | words of the shallow probes: mean (descriptive, computed here) | 139.86111111111111 |
| `prof.C2.q.awe-joy.hi` | `0.09` | `ratings/analysis/profile_tau_summary.csv` | high | 0.094 |
| `prof.C2.q.awe-joy.zero` | `0.19` | `ratings/analysis/profile_tau_summary.csv` | SD at which the KR interval reaches zero | 0.192 |
| `prof.D.q.awe-joy.hi` | `0.08` | `ratings/analysis/profile_tau_summary.csv` | high | 0.079 |
| `prof.D.q.awe-joy.zero` | `0.12` | `ratings/analysis/profile_tau_summary.csv` | SD at which the KR interval reaches zero | 0.119 |
| `prof.P.q.awe-joy.hi` | `0.09` | `ratings/analysis/profile_tau_summary.csv` | high | 0.087 |
| `prof.P.q.awe-joy.zero` | `0.51` | `ratings/analysis/profile_tau_summary.csv` | SD at which the KR interval reaches zero | 0.505 |
| `prof.depth.q.awe-joy.hi` | `0.08` | `ratings/analysis/profile_tau_summary.csv` | high | 0.078 |
| `prof.depth.q.awe-joy.lo` | `0.00` | `ratings/analysis/profile_tau_summary.csv` | 95% profile interval of the SD, low | 0.0 |
| `prof.depth.q.awe-joy.sd` | `0.021` | `ratings/analysis/profile_tau_summary.csv` | SD of rater slope at optimum | 0.0213 |
| `prof.depth.q.awe-joy.zero` | `0.36` | `ratings/analysis/profile_tau_summary.csv` | SD at which the KR interval reaches zero | 0.359 |
| `requests.checked` | `1{,}093` | `ratings/analysis/check_requests_run.txt` | first number |  |
| `sens.fam-anthropic.q.awe-base.b` | `0.75` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.747916666666986 |
| `sens.fam-anthropic.q.awe-joy.b` | `0.32` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.316666666666786 |
| `sens.fam-anthropic.s.awe-base.b` | `0.82` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.815277777777219 |
| `sens.fam-anthropic.s.awe-joy.b` | `0.34` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.344444444444361 |
| `sens.fam-google.q.awe-base.b` | `1.24` | `ratings/analysis/sensitivity_depth.csv` | estimate | 1.23611111111114 |
| `sens.fam-google.s.awe-base.b` | `1.24` | `ratings/analysis/sensitivity_depth.csv` | estimate | 1.23611111111086 |
| `sens.fam-google.s.awe-joy.b` | `0.50` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.504183898394944 |
| `sens.fam-openai.q.awe-base.b` | `0.67` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.674743138050711 |
| `sens.fam-openai.q.awe-joy.b` | `0.25` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.253149281127334 |
| `sens.fam-openai.s.awe-base.b` | `0.80` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.79722222222203 |
| `sens.wo-carbon.q.awe-base.full` | `$b = 0.84$, 95\% CI [0.59, 1.10]` | `ratings/analysis/sensitivity_depth.csv` | estimate, ci_low, ci_high |  |
| `sens.wo-carbon.q.awe-joy.full` | `$b = 0.29$, 95\% CI [0.17, 0.41]` | `ratings/analysis/sensitivity_depth.csv` | estimate, ci_low, ci_high |  |
| `sens.wo-carbon.s.awe-base.full` | `$b = 0.92$, 95\% CI [0.68, 1.16]` | `ratings/analysis/sensitivity_depth.csv` | estimate, ci_low, ci_high |  |
| `sens.wo-carbon.s.awe-joy.full` | `$b = 0.39$, 95\% CI [0.24, 0.54]` | `ratings/analysis/sensitivity_depth.csv` | estimate, ci_low, ci_high |  |
| `sens.wo-gemini.q.awe-base.b` | `0.71` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.711312869997496 |
| `sens.wo-gemini.q.awe-base.sdr2` | `0.12` | `ratings/analysis/mixed_depth_without_gemini_results.csv` | sd_rater_slope | 0.119379208237629 |
| `sens.wo-gemini.q.awe-joy.b` | `0.28` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.28491894746172 |
| `sens.wo-gemini.s.awe-base.b` | `0.81` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.806250000000316 |
| `sens.wo-gemini.s.awe-base.sdr2` | `0.06` | `ratings/analysis/mixed_depth_without_gemini_results.csv` | sd_rater_slope | 0.0562116021269962 |
| `sens.wo-gemini.s.awe-joy.b` | `0.35` | `ratings/analysis/sensitivity_depth.csv` | estimate | 0.347916666666791 |
| `steer.q.L24.R` | `107.0` | `generation/configs/qwen3_4b/resid_norms.json` | R_by_layer[24] |  |
| `steer.q.L24.alpha` | `40.12` | `generation/configs/plans/qwen3_4b__rep.json` | cells[awe].steer[layer 24].alpha | 40.119757 |
| `steer.q.L24.f` | `0.375` | `generation/configs/plans/qwen3_4b__rep.json` | cells[awe].steer[layer 24].dose_fraction | 0.375 |
| `steer.q.temperature` | `0.7` | `generation/configs/plans/qwen3_4b__rep.json` | sampling.temperature |  |
| `steer.q.top_k` | `20` | `generation/configs/plans/qwen3_4b__rep.json` | sampling.top_k |  |
| `steer.q.top_p` | `0.8` | `generation/configs/plans/qwen3_4b__rep.json` | sampling.top_p |  |
| `steer.s.L16.R` | `6.9` | `generation/configs/smollm3_3b/resid_norms.json` | R_by_layer[16] |  |
| `steer.s.L16.alpha` | `1.38` | `generation/configs/plans/smollm3_3b__rep.json` | cells[awe].steer[layer 16].alpha | 1.382343 |
| `steer.s.L16.f` | `0.20` | `generation/configs/plans/smollm3_3b__rep.json` | cells[awe].steer[layer 16].dose_fraction | 0.2 |
| `steer.s.L17.R` | `7.0` | `generation/configs/smollm3_3b/resid_norms.json` | R_by_layer[17] |  |
| `steer.s.L17.alpha` | `1.39` | `generation/configs/plans/smollm3_3b__rep.json` | cells[awe].steer[layer 17].alpha | 1.391486 |
| `steer.s.temperature` | `0.6` | `generation/configs/plans/smollm3_3b__rep.json` | sampling.temperature |  |
| `steer.s.top_p` | `0.95` | `generation/configs/plans/smollm3_3b__rep.json` | sampling.top_p |  |
| `system.text` | `You are a careful rater of written replies. You follow the instructions you are given exactly and you return only the JSON object that is asked for.` | `ratings/code/rate.py` | constant SYSTEM |  |
| `words.awe.w` | `one` | `ratings/analysis/blinding_reply_words.csv` | rows with word = awe (in words) | 1 |
| `words.steer.conditions.w` | `four` | `ratings/analysis/blinding_reply_words.csv` | distinct condition among the rows with word starting with steer (in words) | 4 |
| `words.steer.w` | `eight` | `ratings/analysis/blinding_reply_words.csv` | rows with word starting with steer (in words) | 8 |
| `words.total.w` | `nine` | `ratings/analysis/blinding_reply_words.csv` | number of rows (in words) | 9 |
