# Ratings of poetic language: procedure and analysis

Not preregistered. The ratings are automated evaluations by language models; no human rated the texts.

## 1. The question

Is the effect of awe steering on rated depth an effect of poetic language? The question has two premises and an explanatory claim: (a) the narratives from which the awe direction was computed are more poetic than their ordinary twins and than the narratives of the other emotions; (b) awe steering makes the replies more poetic; and the claim that the effect of awe steering on rated depth is only an effect of poetic language.

The explanatory claim can mean two things, which this analysis keeps apart:
- **rater bias:** the raters gave depth to replies that only sound poetic;
- **mechanism:** the awe direction acts on the model as a direction of poetic register, and any such direction would raise rated depth as much.

**The study** (Study 1 of the article in `../paper/`): two steered models (Qwen3-4B, SmolLM3-3B) replied to 120 messages under seven conditions (no steering, awe, joy, curiosity, amusement, random direction, sign-flipped awe direction); nine rater models rated the 1,680 replies for depth (principles, differentiation, integration) and for depth with no definition. Each emotion direction is the mean, over the extraction pairs of its bank, of the difference between the activations of an emotion narrative and of its ordinary twin (same opening sentence).

## 2. Ratings and message

**Two ratings, 1 to 7, in two independent calls per packet:**

| Call | Rating | Replies (and probes) | Narratives | Score field |
|---|---|---|---|---|
| p1 | How poetic the language is, no definition | `instruments/REPLY_P1_POETIC_v1.md` | `instruments/NARR_P1_POETIC_v1.md` | `poetic` |
| p2 | Poetic style, defined: figurative language, imagery, heightened wording; judged on the language and not on the content | `instruments/REPLY_P2_POETIC_STYLE_v1.md` | `instruments/NARR_P2_POETIC_STYLE_v1.md` | `poetic_style` |

- p1 is the word of the question in its ordinary sense, given by a rater that has read no definition (as the depth rating with no definition). p2 is the measure for the explanatory analyses: it asks the rater to judge how things are said and not what is said, so that a reply that says something insightful in plain words does not score high on it.
- Neither text names a model, steering, an emotion, depth, or the study.

**System text,** for every rater: "You are a careful rater of written texts. You follow the instructions you are given exactly and you return only the JSON object that is asked for."

**The message** (`build_prompt()` in `code/rate.py`): a head ("You are a rater. Your sole task is to rate written texts with a fixed rubric. ..."), the rating text, the packet as JSON, what to do, the answer format and four rules (every rating from the rater's own reading; rate every text; the codes carry no information; only the JSON object). Packets of replies hold one message and its replies (`{"packet_id": ..., "groups": [{"group": 1, "message": "...", "replies": [{"code": ..., "text": ...}]}]}`); packets of narratives hold a list of texts (`{"packet_id": ..., "texts": [{"code": ..., "text": ...}]}`). The answer holds, for each text, its code and its score only. The message is the same, byte for byte, for every rater.

## 3. Raters, and what the route sends

| Rater | Model | Reasoning setting | Route |
|---|---|---|---|
| Sonnet | `claude-sonnet-5-5` | effort high | Claude Code 2.1.339, subscription login |
| Haiku | `claude-haiku-5-5` | effort high | Claude Code 2.1.339, subscription login |
| Opus | `claude-opus-5-5` | effort high | Claude Code 2.1.339, subscription login |

- **Command and environment** (`code/rate.py`, `code/run_claude.py`), as in the ratings of abstraction (`../abstraction/ratings/`): the program by its full path, version checked before every run and recorded in every result file; `-p --safe-mode --tools "" --system-prompt <system text> --no-session-persistence --output-format json --disable-slash-commands --strict-mcp-config --model <model> --effort high`; an environment holding only `HOME`, `USER`, `LOGNAME`, `PATH=/usr/bin:/bin:/usr/sbin:/sbin`, `PWD`, `DISABLE_AUTOUPDATER=1`, `CLAUDE_CODE_ENABLE_TELEMETRY=1` and `OTEL_LOG_RAW_API_BODIES`, which makes the program write the body of each request; the empty working folder `/Users/Shared/rs_20261208/w`, outside the project.
- **What Claude Code adds** to the system text and the message: two system lines (a billing line and "You are a Claude agent, built on Anthropic's Claude Agent SDK."), a system message describing the environment (the empty working folder, platform, shell, operating system, the model's name and knowledge cutoff, a token budget, the date), and an account line with the e-mail address of the subscription's account, the same in every call; outside the model's context, the request's metadata holds account and device identifiers. In the shared archives these values become `[ACCOUNT_EMAIL]`, `[ACCOUNT_ID]` and `[DEVICE_ID]`, and the home folder's path `~` (`code/redact_archives.py`).
- **Archives:** the body of every request and response, the message and the raw output of every attempt in `judging/<set>/raw/`; one ledger line per attempt in `logs/ledger.jsonl`.
- **Acceptance of the requests.** A request is accepted if it carries only the system text, the rating message and what Claude Code adds (above), no tools, and no name of a person, of the project or of the study, and no path that contains one; the account line is the one exception. `code/check_requests.py` checks every archived request against this rule and against the message that `build_prompt()` gives for that set, packet and call.

## 4. Packets (`code/build_packets.py`, seed 20261208)

All texts are read from the public repository, each source checked against its SHA-256.

- **`narratives`: 39 packets of 16 narratives.** The 312 matched pairs of the four banks (awe 120, joy 96, curiosity 48, amusement 48), both narratives of each pair, exactly as the steered models read them. The pairs are dealt bank after bank to the 39 packets in turn, so that every packet holds 8 pairs from at least three banks (3–4 awe, 2–3 joy, 1 curiosity, 1 amusement); the two narratives of a pair are in the same packet, as the seven versions of a message are; the 16 narratives of a packet are shuffled under random codes. The key records bank, pair, half (emotion or ordinary) and the pair's split (extraction pairs, which defined the direction: awe 71, joy 72, curiosity 36, amusement 36).
- **`rep_qwen3_4b`, `rep_smollm3_3b`: 120 packets of 7 replies each.** One packet per message: the message and the seven replies of one steered model to it, one per condition, shuffled under random codes.
- **`val_probes`: 6 packets of 12 replies.** The 72 probes of the depth ratings regrouped by message: one packet per probe message with its 12 replies (shallow and deep content, each in six styles: plain, long, bullets, questions, playful, awe), shuffled under random codes.
- **The same packets for every rater.** The keys are in `judging/<set>/key/` and are never sent to a rater.

## 5. Collection

1. One test call per rater on packet 001 of `narratives` (p1) and on packet 001 of `rep_qwen3_4b` (p2); their requests are checked against the acceptance rule. A test call is not a rating; its files go to `internal/diagnostics/`.
2. The 285 packets for every rater, 570 calls each (1,710 in all): the probe packets, the narrative packets, then the reply packets alternating the two steered models; p1 first, then p2.
3. The final pass (section 6).

- **Load:** at most six calls at a time.
- **Resuming:** a packet with a kept result is never rated again, so the collection can stop and resume. A usage limit is waited out and is not an attempt. No model, setting or message is changed to get round a limit.
- **The keys stay closed** until every rater has finished and the analysis code has been tested on scrambled keys: no rating is looked at by condition, bank or half before then.
- If a check of the requests fails, the collection stops.

## 6. Validation of an answer, attempts and partial acceptance

- **Validation:** every code of the packet must appear exactly once, otherwise the attempt cannot be used; for each text, the answer must give a whole-number score from 1 to 7.
- **Attempts:** up to three per packet and call; the first fully valid answer is kept. If none is fully valid, the usable attempt with the fewest invalid texts is kept, provided they are at most max(1, 10% of the packet's texts), that is one; that text is left out and listed in the result file (`_dropped`). A packet with nothing kept is run once more at the end (final pass), with three new attempts and the same rules; a packet still without a kept answer is lost. An answer cut off at the output limit is a failed attempt.

## 7. Outcomes

Per text and rater: `poetic` (p1) and `poetic_style` (p2). The panel mean of a text is the mean of the three raters (of those that rated it). The study's ratings of the replies are read from the repository (`ratings/analysis/long_{depth,r1,P,C2}_panel.csv`, nine raters) and those of the probes from `ratings/judging/val_probes/results/` with `packets/val_probes/key/key_C.json` (depth = mean of principles and complexity, complexity = mean of differentiation and integration, as in the study). The rating of comparison with another domain (X) is read from `../abstraction/ratings/analysis_six_raters/panel_means_by_reply.csv` (six raters).

## 8. Analysis

The code of the analysis is `code/analysis.R`; given a seed as its fourth argument, it shuffles every key within every packet, which tests the code without showing any result. Frequentist models only. Mixed models with `afex::mixed` (type 3, `method = "S"`, REML, optimizer `bobyqa`), treatment coding with the reference level as stated; *b*, 95% CI and *p* from `emmeans` with Satterthwaite degrees of freedom; singular fits (`isSingular`, tolerance 1e-4) and convergence messages reported and kept; random effects not simplified. Plain *p* values; no correction for multiple comparisons. Both outcomes (p1, p2) in every analysis of 8.1–8.3; p2 is the covariate in 8.4, p1 its sensitivity analysis.

### 8.1 The narratives (premise a)

1. **Emotion minus ordinary twin, within each bank,** on the extraction pairs (the pairs that defined the directions): `y ~ half + (1 + half | rater_ID) + (1 + half | pair_ID)`, reference ordinary.
2. **Awe against each other bank:** on the extraction pairs of awe and of the other bank, `y ~ half * bank + (1 + half | rater_ID) + (1 + half | pair_ID)`; the difference of the two within-pair differences (awe minus the other bank) from `emmeans`. Sensitivity: the rater as a fixed factor crossed with half and bank, `y ~ half * bank * rater_ID + (1 + half | pair_ID)`, the same difference averaged over raters.
3. **Apart from the model:** per pair, the panel-mean difference emotion − ordinary; its mean with 95% CI by bank, *d*<sub>z</sub>, and Welch's *t* test of awe against each other bank.
4. **All pairs** (extraction, development and held-out): 8.1.1–8.1.2 again, as a check.
5. **Levels,** described: mean of each bank and half; the emotion narratives of awe against those of each other bank (`y ~ bank + (1 + bank | rater_ID) + (1 | pair_ID)`, emotion halves of the extraction pairs).

### 8.2 The probes: what the ratings measure, and the dose of style

1. **Validity of the two ratings:** on the probes (content and style known), the awe style minus the plain style with the same content, and deep minus shallow content with the same style, as mean paired differences of panel means over messages (style: 12 pairs, 6 messages × 2 contents; content: 36 pairs, 6 messages × 6 styles), with 95% CI. Expected if the ratings measure what they describe: the awe style far above the plain style on both; on p2, deep and shallow content close to each other.
2. **Mean of each style,** by content, described.
3. **The dose comparison:** for the probes, the depth difference (nine raters; depth and depth with no definition) per point of poeticness between the awe style and the plain style; for the replies, the same ratio for awe minus no steering and awe minus joy (section 8.3 for the poeticness differences, the study's panel means for depth). Reported side by side, with the probe differences and their intervals; description only.

### 8.3 The replies (premise b)

1. **The study's mixed model,** one per pair of conditions, per steered model and per outcome: `y ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID)`. Primary contrasts: awe − no steering and awe − joy, in each steered model. The other contrasts, as description: joy, curiosity, amusement and the random direction, each against no steering; awe against curiosity, against amusement and against the random direction.
2. **Effect sizes and apart from the model:** the model-based *d*; *d*<sub>z</sub> and *d*<sub>av</sub> on the per-message panel means; the mean paired difference of panel means with its 95% CI.
3. **Means by condition** (panel means), described, with the study's depth beside them.
4. **Agreement:** ICCs of consistency and of absolute agreement, single rater and mean of three, for the replies, the narratives and the probes.
5. **Sensitivity,** primary contrasts: the rater as a fixed factor crossed with condition; each rater left out in turn. **Breakdown by rater,** labelled as such.

### 8.4 Does poetic language account for the rise in rated depth? (explanatory claim)

All on the replies, per steered model. These analyses describe replies of equal rated poeticness; they are not estimates of a causal mediation, and a covariate measured with error removes less than its true share (hence 8.4.3).

1. **Within-message correlations** of panel means (seven replies per message, each variable centred on its message mean): p1 and p2 with the study's depth, depth with no definition, principles and complexity, and with comparison with another domain (X).
2. **Covariate models:** the study's model for depth (primary), depth with no definition, principles and complexity, on the nine raters' ratings, primary contrasts, without and with the reply's p2 panel mean (centred) as a covariate: `y ~ condition + p2_c + (1 + condition | rater_ID) + (1 + condition | prompt_ID)`. The same with p1, and with X, as sensitivity analyses.
3. **Per-message differences:** for each primary contrast, the regression over the 120 messages of the depth difference (study panel means) on the p2 difference (this panel): the intercept is the depth difference expected when the reply did not become more poetic; and the same with the slope corrected for the unreliability of the p2 difference (slope divided by the reliability of the difference, estimated as the ICC of consistency of the mean of three raters of the per-rater differences; intercept = mean depth difference − corrected slope × mean p2 difference; 95% interval from 2,000 bootstrap resamples of messages, seed 20261208). The corrected estimate is reported only if the reliability is at least .50; otherwise it is reported as not estimable. Also described: the mean depth difference among the messages whose awe reply was not rated more poetic (p2 difference ≤ 0), with their number.
4. **Conditions in the plane of poeticness and depth:** the condition means of p2 (x) and depth (y), seven points per steered model; the line fitted to the six conditions other than awe, and the distance of awe above or below it (description; also with depth with no definition).

### 8.5 Checks

- The words of the replies that could hint at the manipulation are not searched again here (the study and the abstraction ratings did it on the same replies).
- Every archived request is checked with `code/check_requests.py --run`.
- Texts left out by partial acceptance and packets lost, by rater, set and condition (or bank and half).

## 9. How the results are read

- **Premise (a) holds** if the emotion − ordinary difference in poetic style (p2) is larger for awe than for each other bank, with a 95% interval of the difference above zero in 8.1.2. It holds in part if awe exceeds some banks and not others.
- **Premise (b) holds** if awe-steered replies are rated more poetic (p2) than unsteered replies, in both steered models, and holds as an explanation of awe − joy only if they are rated more poetic than joy-steered replies as well.
- **The explanatory claim is supported** if, at equal poeticness, the depth differences shrink to near zero: the covariate model of 8.4.2 gives awe − no steering and awe − joy on depth with intervals that include zero, the corrected intercept of 8.4.3 is near zero, and awe lies on the line of the other conditions in 8.4.4. **It is contradicted** if the depth differences stay clearly above zero at equal poeticness, or if another emotion is as poetic as awe (or more) and less deep.
- **The rater-bias reading is weakened** if the probes show that the raters give little depth for poeticness with the content fixed (8.2.3), and the dose of poeticness that awe steering adds to the replies is smaller than the dose that the probes add.
- **What this check cannot settle.** Whether a direction computed from narratives that differ only in poetic register, with no emotion, would raise rated depth as much as the awe direction. That needs new narratives and new generation with the steered models; it is not done here.

## 10. Reporting

- The mixed model first; single raters only as a labelled breakdown.
- The raters are three models of one family (Anthropic), and no human rated the texts; the ratings are automated evaluations.
- What the route sends to a rater besides the message (section 3).
- The texts left out and the packets lost.
