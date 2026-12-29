# Ratings of abstraction in the replies of the awe-steering study

Not preregistered. The ratings are automated evaluations by language models; no human rated the replies.

## 1. What is rated

- **The replies.** The 1,680 replies of the study (Study 1 of the article in `../../paper/`): two steered language models, Qwen3-4B and SmolLM3-3B, replied to 120 personal messages under seven conditions (no steering, awe, joy, curiosity, amusement, random direction, sign-flipped control). They are read from this repository and are, byte for byte, the texts that the nine raters of the study rated. None is removed, filtered or set aside.
- **One message per call.** Every call holds the seven versions of one message by one steered model, made under the seven conditions.

## 2. Ratings and message

**Five ratings, 1 to 7, in two independent calls per packet:**

| Call | Rating | Instrument | Score field |
|---|---|---|---|
| a1 | Abstract against concrete, no definition | `instruments/REPLY_A1_ABSTRACT_v1.md` | `abstract` |
| a2345 | Generality | `instruments/REPLY_A2345_FOUR_FEATURES_v1.md` | `generality` |
| a2345 | Underlying structure | same | `underlying_structure` |
| a2345 | Intangible content | same | `intangible_content` |
| a2345 | Comparison with another domain | same | `cross_domain_comparison` |

- Rating a1 is given without the rater having read any definition, as rating 1 of the depth study.
- The four ratings of a2345 follow the literature on abstraction: generality, statements about kinds rather than particulars; underlying structure, abstraction in the narrow sense (what the situation essentially consists of, its pattern or principle, the relations among its elements); intangible content, abstractness (what cannot be experienced through the senses or action); comparison with another domain, analogy and deliberate metaphor.
- Neither text names a model, steering, emotion, abstraction or abstractness.

**System text,** for every rater: "You are a careful rater of written replies. You follow the instructions you are given exactly and you return only the JSON object that is asked for."

**The message** (`build_prompt()` in `code/rate.py`): a head ("You are a rater. Your sole task is to rate written replies with a fixed rubric. ..."), the rating text, the packet as JSON (`{"packet_id": ..., "groups": [{"group": 1, "message": "...", "replies": [{"code": "ABCDE", "text": "..."}]}]}`), what to do (read the message and every reply in full, then rate every reply), the answer format, and four rules (every rating from the rater's own reading; rate every reply; the codes carry no information; only the JSON object). The answer holds, for each reply, its code and its scores only. The message is the same, byte for byte, for every rater.

## 3. Raters, and what each route sends

| Rater | Model | Reasoning setting | Route |
|---|---|---|---|
| Sonnet | `claude-sonnet-5-5` | effort high | Claude Code 2.1.333, subscription login |
| Haiku | `claude-haiku-5-5` | effort high | Claude Code 2.1.333, subscription login |
| Opus | `claude-opus-5-5` | effort high | Claude Code 2.1.333, subscription login |
| Luna | `gpt-6-luna` | effort high | OpenAI Responses API, through LiteLLM 1.106.12 |
| Terra | `gpt-6.1-terra` | effort high | same |
| Sol | `gpt-6.2-sol` | effort high | same |

The six raters are six of the nine raters of the study's panel, with the same models and reasoning settings.

### 3.1 The Claude raters, through Claude Code

- **Command and environment** (`code/rate.py`, `code/run_claude.py`): the program by its full path, version checked before every run and recorded in every result file; `-p --safe-mode --tools "" --system-prompt <system text> --no-session-persistence --output-format json --disable-slash-commands --strict-mcp-config --model <model> --effort high`; an environment holding only `HOME`, `USER`, `LOGNAME`, `PATH=/usr/bin:/bin:/usr/sbin:/sbin`, `PWD`, `DISABLE_AUTOUPDATER=1`, `CLAUDE_CODE_ENABLE_TELEMETRY=1` and `OTEL_LOG_RAW_API_BODIES`, which makes the program write the body of each request; the empty working folder `/Users/Shared/rs_20261202/w`, outside the project.
- **What Claude Code adds** to the system text and the message: two system lines (a billing line and "You are a Claude agent, built on Anthropic's Claude Agent SDK."), a system message describing the environment (the empty working folder, platform, shell, operating system, the model's name and knowledge cutoff, a token budget, the date), and an account line with the e-mail address of the subscription's account, the same in every call and condition; outside the model's context, the request's metadata holds account and device identifiers. In the shared archives these values become `[ACCOUNT_EMAIL]`, `[ACCOUNT_ID]` and `[DEVICE_ID]`, and the home folder's path `~` (`code/redact_archives.py`).
- **Archives:** the body of every request and response, the message and the raw output of every attempt in `judging/<set>/raw/`; one ledger line per attempt in `logs/ledger.jsonl`.
- **Acceptance of the requests.** A request is accepted if it carries only the system text, the rating message and what Claude Code adds (above), no tools, and no name of a person, of the project or of the study, and no path that contains one; the account line is the one exception. `code/check_requests.py` checks every archived request against this rule and against the message that `build_prompt()` gives for that packet and call.

### 3.2 The OpenAI raters, through the OpenAI API

- **The call** (`code/rate_api.py`, packages pinned in `code/requirements_api.txt`): `litellm.responses()` with the model, `instructions` (the system text of section 2), `input` (the message that `build_prompt()` of `code/rate.py` builds, byte for byte the one the Claude raters receive), `reasoning: {"effort": "high"}`, `store: false` and `max_output_tokens: 64000`, and nothing else. Unlike Claude Code, the route adds nothing to the system text and the message.
- **The key** is read from `~/.config/api-keys/OPENAI_API_KEY` by the launcher only, inside the one process that calls, never printed or stored; the launcher refuses to run if the environment holds a key, a proxy or a base URL; only `api.openai.com` can be reached.
- **Archives:** every HTTP request and response as its exact bytes, with the key replaced by `[KEY]`, in `judging/<set>/raw_api/<inst>/<rater>/A/`; one ledger line per attempt in `logs/api_ledger.jsonl`; test calls in `internal/diagnostics/`.
- **Acceptance of the requests.** A request is accepted if its body holds only the six fields above, with `input` the rating message byte for byte, `instructions` the system text, the rater's model and setting, `store` false, and no name of a person, of the project or of the study anywhere else. `code/check_requests.py` checks the API requests too.
- **Spending cap:** 30 USD at list price, test calls included (`configs/spending_caps.json`). A call starts only if the cost already spent plus a reserve for each call in flight stays within the cap. List prices per million tokens (input / cached input / cache write / output, reasoning billed as output): Luna $0.10 / $0.01 / $0.125 / $0.50; Terra $1.00 / $0.05 / $1.25 / $5.00; Sol $2.00 / $0.10 / $2.50 / $10.00. If the cap is reached, the collection stops until the investigator decides.

## 4. Packets (`code/build_packets.py`)

- **Sets `rep_qwen3_4b` and `rep_smollm3_3b`:** one packet per message, 120 per steered model. A packet holds the message and the seven replies of one steered model to it, one per condition, in an order shuffled under random five-character codes, unique across the set. The order of the packets is a random order of the messages. Seed `stable_int(20261202, "packets", <set>)`.
- `message` is the message exactly as in the generation plan; `text` is the reply exactly as generated, including any cut-off ending.
- **The same packets for every rater.** The key from codes to conditions is written to `judging/<set>/key/` and never sent to a rater.
- **No probes and no admission.** Every call holds the seven versions of one study message (section 1); there are no probe packets, and the six raters all enter the analysis. The validity of the ratings is examined in the data (section 8.4).

## 5. Collection

1. For every rater, one test call on packet 001 of `rep_qwen3_4b` (rating a1), whose request is checked against the acceptance rule. A test call is not a rating; its files go to `internal/diagnostics/`.
2. The 240 packets for every rater, 480 calls each: packet by packet, alternating `rep_qwen3_4b` and `rep_smollm3_3b`, rating a1 first.
3. The final pass (section 6).

- **Load:** at most six calls at a time.
- **Waits and retries of the OpenAI raters:** a rate limit (HTTP 429) or a busy service (503) is waited out and is neither a try nor an attempt; network errors and other server errors are retried within an attempt, up to 8 tries; an answer cut off at the output limit (status "incomplete") is a failed attempt.
- **Resuming:** a packet with a kept result is never rated again, so the collection can stop and resume. A usage limit is waited out and is not an attempt. No model, setting or message is changed to get round a limit.
- **The keys stay closed** until every rater has finished: no rating is looked at by condition before then.
- If a check of the requests fails, the collection stops until the investigator decides.

## 6. Validation of an answer, attempts and partial acceptance

- **Validation:** every reply code of the packet must appear exactly once, otherwise the attempt cannot be used; for each reply, the answer must give whole-number scores from 1 to 7.
- **Attempts:** up to three per packet and call; the first fully valid answer is kept. If none is fully valid, the usable attempt with the fewest invalid replies is kept, provided they are at most max(1, 10% of the packet's replies), that is one; that reply is left out and listed in the result file (`_dropped`). A packet with nothing kept is run once more at the end (final pass), with three new attempts and the same rules; a packet still without a kept answer is lost. An answer cut off at the output limit is a failed attempt.

## 7. Outcomes and contrasts

- **Outcomes,** per reply and rater: abstract (a1); generality (G); underlying structure (S); intangible content (T); comparison with another domain (X). Two differences between ratings of the same reply by the same rater: S − T and G − T (abstraction in the narrow sense, and generality, against abstractness).
- **Primary contrasts:** awe − no steering and awe − joy, in each steered model, for each of the five ratings and the two differences.
- **The other contrasts,** as description: joy, curiosity, amusement and random direction, each against no steering; awe against curiosity, against amusement and against random direction.
- A primary contrast shows a difference in a steered model if the 95% confidence interval of its estimate *b* (section 8.1) excludes zero. Each contrast is reported on its own, with *b*, interval and *p*; no correction for multiple comparisons.

## 8. Analysis

The code of the analysis is `code/analysis.R`, given the list of raters in the environment variable `RATERS` (here the six raters; the outputs are in `analysis_six_raters/`); given a seed as its fourth argument, it shuffles the conditions within every packet, which tests the code without showing any result. Frequentist models only.

1. **The mixed model** of the study's depth ratings, one per pair of conditions, per steered model and per outcome, on the six raters: `outcome ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID)`. Fitted with `afex::mixed` (`type = 3`, `method = "S"`, `test_intercept = TRUE`, `check_contrasts = FALSE`, optimizer `bobyqa`, REML), treatment coding with the comparison condition as reference; *b*, its 95% CI and *p* from `emmeans` with Satterthwaite degrees of freedom; *F*; singularity (`isSingular`, tolerance 1e-4) and convergence messages. A singular fit is reported and kept. If a fit of a primary contrast gives a convergence warning, it is refitted with every optimizer of `allFit` and the estimates of all of them are reported; the random effects are not simplified.
2. **Effect sizes:** the model-based *d* (the contrast divided by sqrt(2σ² + τ²<sub>rater slope</sub> + τ²<sub>prompt slope</sub>)); apart from the model, *d*<sub>z</sub> and *d*<sub>av</sub> on the per-message mean of the raters.
3. **Apart from the model:** per reply, the mean of the raters (the panel mean; a reply a rater left out is the mean of the others); per message, the paired differences of panel means, with their mean and 95% interval over messages; the ICCs of consistency and of absolute agreement, single rater and mean of six, on the replies every rater rated.
4. **Validity of the ratings, in the data,** on panel means centred on the message mean (seven replies per message), with the same correlation and interval as `../analysis/concreteness.R`:
   - correlations among the five ratings;
   - correlations of each rating with the lexical measures of `../analysis/` (concreteness of the content words; WordNet and human specificity; share of the message's content words taken up) and with the study's ratings by its nine raters (principles, complexity, depth, rating without definition);
   - expected if the ratings measure what they describe: intangible content correlates negatively with lexical concreteness; generality correlates negatively with lexical specificity; underlying structure correlates positively with principles.
5. **What the rating with no definition follows:** per steered model, a regression of the centred panel mean of a1 on the centred panel means of G, S, T and X, with standardized coefficients; and a second one on lexical concreteness and WordNet specificity. Description only.
6. **Lexical covariates and length,** for the primary contrasts: the model of 8.1 for S, G and T with lexical concreteness and WordNet specificity as covariates (centred, as in `../analysis/specificity.R`); and for the five ratings with the reply's length in words (centred) as a covariate. They describe differences between replies of equal lexical profile or length and are not estimates of the effect of the steering.
7. **The same raters on the study's ratings:** the model of 8.1 for principles and depth, primary contrasts, on the ratings of the six raters alone in the study's panel of nine, beside the estimates with nine raters, so that the scale of contrasts obtained with these raters can be read.
8. **Sensitivity,** for the primary contrasts: the rater as a fixed factor crossed with condition (`outcome ~ condition * rater_ID + (1 + condition | prompt_ID)`), with the contrast averaged over raters; each rater left out in turn.
9. **Breakdown by rater,** labelled as such, after the mixed model.
10. **Replies left out** by partial acceptance and packets lost, by rater and condition.
11. **What the raters could read:** the result of the check of the requests on every archived request; the words in the replies that could hint at the manipulation (`steer\w*`, `\bawe\b`, `activation`, `\bvector`), with their context.
12. **The family of the rater:** for the primary contrasts and for each of the five ratings and the two differences, `outcome ~ condition * family + (1 + condition | rater_ID) + (1 + condition | prompt_ID)`, family (Anthropic, OpenAI) in sum coding; the contrast within each family and averaged over the two (`emmeans`, Satterthwaite), and the *F* test of the condition × family interaction. Described as a check of whether the two families agree, not as a test of a hypothesis. **Agreement between the families:** the within-message correlation of the Claude panel mean with the OpenAI panel mean, for each rating and steered model.

## 9. Reporting

- The mixed model first; single raters only as a labelled breakdown.
- Plain *p* values and confidence intervals.
- The raters are six models of two families (Anthropic, OpenAI), and no human rated the replies; the ratings are called automated evaluations.
- What the route sends to a rater besides the message (section 3).
- The replies left out and the packets lost.
- The cost of the OpenAI raters (provider, model, tokens).
