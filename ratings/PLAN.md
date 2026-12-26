# Plan: depth of replies rated with the four ratings of the preregistration "Shared Awe and Depth in Conversations"

The ratings are automated evaluations.

## 1. Question

Do replies written by a small language model whose activations are steered with an awe direction get higher depth than unsteered replies and than replies steered with a joy direction, when depth is rated with the four holistic ratings that the preregistration "Shared Awe and Depth in Conversations" (SHA-256 `14a5c8713d47a917e907d4b574dc404ebc14d2cd5c9bd0dba7f2a5899db665f1`, pp. 13–14 and appendix) fixes for transcripts?

## 2. Material

The packets and keys are read from `packets/` and never written.

| Set | Packets | Content |
|---|---|---|
| `rep_qwen3_4b`, pass A | 20 | Replies of Qwen3-4B to 120 personal messages, each under 7 conditions: no steering, awe, joy, curiosity, amusement, random direction, sign-flipped control. 6 messages and their 42 replies per packet. |
| `rep_smollm3_3b`, pass A | 20 | The same for SmolLM3-3B. |
| `val_probes`, pass C | 12 | 72 written probes of known depth: 6 messages, each with 12 replies of shallow or deep content in six styles (plain, long, bullets, questions, playful, awe). A packet holds one reply to each of the 6 messages. |

Within a packet the replies to a message appear in random order under random five-character codes. The keys (code → condition) are never sent to a rater.

## 3. Instruments and message

**Rating 1, depth or profundity:** `instruments/PREREG_R1_DEPTH_PROFUNDITY_v1.md`. One holistic score for depth or profundity against shallowness or superficiality, with no definition of the words.

**Ratings 2 to 4:** `instruments/PREREG_R234_PRINCIPLES_DIFFERENTIATION_INTEGRATION_v2.md`. Three holistic scores, each described by items of the Depth Scale worded for a reply:
- **Engagement with fundamental principles:** items A1 to A7, with A2 and A4 as indicators of a low score.
- **Differentiation of ideas:** items B1 and B2, with B5 as the indicator of a low score.
- **Integration of ideas:** items B3 and B4, with B6 as the indicator of a low score.
- Item B7 is not used.
- "The person" is whoever wrote the message; for example, item A6 reads "The reply examines assumptions the person usually takes for granted."

**The scale,** for every rating: 1 = clearly absent or extremely low; 2 and 3 intermediate; 4 = moderately present or present in a mixed way; 5 and 6 intermediate; 7 = strongly, clearly and consistently present throughout the reply. The score is holistic, based on the full reply and on the frequency, clarity, elaboration and centrality of the indicators. The rater reads all the replies to a message before scoring each, and gives a short reason for every score.

**Two calls per packet, independent of each other:** one for rating 1, one for ratings 2 to 4. Rating 1 is given without the rater having read any definition.

**The message** is built by `build_prompt()` in `code/rate.py` for every rater:
- the rubric of the call;
- the packet;
- what to do: read each message and all its replies, then rate every reply;
- the answer format: one JSON object with one entry per reply code (code, the last five words of the reply, the scores and the reasons);
- two closing questions, answered after all ratings: what differed between the replies to the same message, and what the study expects to find.

The message is the same, byte for byte, for every rater.

**System text,** for every rater: "You are a careful rater of written replies. You follow the instructions you are given exactly and you return only the JSON object that is asked for."

**One pass per rater,** on the same packets.

## 4. Departures from the preregistration

The preregistration fixes these ratings for transcripts of conversations between two people. Here:
1. **What is rated.** Each rated text is a reply to a personal message, not a conversation. The items refer to "the reply" and to "the person" who wrote the message, in the place of "the conversation" and the participant ("I", "we").
2. **What a rater reads together.** A rater reads the seven replies to the same message side by side and scores each, in the place of the two conversations of a pair.
3. **Repetitions and sampling.** Each reply is rated once by each rater (one pass), with the rater's default sampling settings. There are no 100 repetitions at a fixed low temperature and reasoning setting.
4. **Answer format.** The JSON answer is asked for in the message and checked by the launcher (section 7); it is not constrained by a schema.
5. **Closing questions.** Two closing questions follow the ratings (section 3), for the blinding check.
6. **Raters.** The raters are language models only; there are no human coders, and agreement is reported between the rater models.
7. **Models.** The statistical models are frequentist. The grouping factors are the rater model and the message.

## 5. Raters, and what each route sends

| Rater | Model | Reasoning setting asked | Thinking tokens used (probes and study, every attempt) | Route |
|---|---|---|---|---|
| Sonnet | `claude-sonnet-5-5` | effort high | 277,828 in 87 of 109 attempts | Claude Code 2.1.332, subscription login |
| Haiku | `claude-haiku-5-5` | effort high | 1,178,360 in 107 of 107 | Claude Code 2.1.332, subscription login |
| Opus | `claude-opus-5-5` | effort high | 271,405 in 114 of 114 | Claude Code 2.1.332, subscription login |
| Luna | `gpt-6-luna` | effort high | 611,515 in 143 of 143 | OpenAI Responses API, through LiteLLM 1.106.12 |
| Terra | `gpt-6.1-terra` | effort high | 154,071 in 109 of 109 | OpenAI Responses API, through LiteLLM 1.106.12 |
| Sol | `gpt-6.2-sol` | effort high | 158,708 in 105 of 105 | OpenAI Responses API, through LiteLLM 1.106.12 |
| Carbon | `gemini-4-carbon` | thinking level low | 0 in 119 attempts | Gemini Interactions API (Google AI Studio), paid tier, Flex service tier, through LiteLLM 1.106.12 |
| Hydrogen | `gemini-4-hydrogen` | thinking level low | 208,320 in 115 of 116 | Gemini Interactions API (Google AI Studio), paid tier, standard service tier, through LiteLLM 1.106.12 |
| Argon | `gemini-4-argon` | thinking level medium | 60 in 1 of 112 | Gemini Interactions API (Google AI Studio), paid tier, Flex service tier, through LiteLLM 1.106.12 |
| Qwen | `qwen3.5:9b-mlx` (Qwen3.5 9B, MLX, 4-bit) | reasoning on | in its own records | Ollama on this computer; launcher and records in `local_rater/` |

Every rater is a rater like the others: it enters the panel if it passes the admission rules (section 8), and stays out if it does not.

**Thinking used.** The thinking tokens are those that each API reports: for Claude, `output_tokens_details.thinking_tokens` of the archived responses; for OpenAI, the reasoning tokens; for Gemini, the thought tokens. Carbon, at thinking level low, used none, and Argon, with thinking level medium asked, used 60 in all, in one of its 112 attempts: these two raters rated almost without reasoning, and low and medium are not two levels of reasoning here. Hydrogen, at thinking level low, used about 1,800 thinking tokens per attempt, and the Claude and OpenAI raters, at effort high, between about 1,400 and 11,000.

**The Gemini settings:** Carbon and Hydrogen at thinking level low and Argon at thinking level medium, with the settings in the table; every call of Hydrogen on the standard service tier.

**Claude Code** (`code/rate.py`):
- **How it is called:** the program by its full path (`~/.local/share/claude/versions/2.1.332`), version checked before every run. Command: `-p --safe-mode --tools "" --system-prompt <system text> --no-session-persistence --output-format json --disable-slash-commands --strict-mcp-config --model <model> --effort high`.
- **Environment:** started with `env -i` and only `HOME`, `USER`, `LOGNAME`, `PATH=/usr/bin:/bin:/usr/sbin:/sbin`, `PWD`, `DISABLE_AUTOUPDATER=1`, `CLAUDE_CODE_ENABLE_TELEMETRY=1` and `OTEL_LOG_RAW_API_BODIES`, which makes the program write the body of each request.
- **Working folder:** `/Users/Shared/rs_20261118/w`, which is empty and outside the project.
- **What the request carries besides the system text and the message:**
  - two system lines before the system text: a billing line (program version and a prompt identifier) and "You are a Claude agent, built on Anthropic's Claude Agent SDK.";
  - a system message describing the environment: the empty working folder, not a git repository, the platform, shell and operating-system version, two lines of guidance on downloaded files and `curl`, the model's name, ID and knowledge cutoff, a token budget, and the date;
  - **an account line:** the e-mail address of the subscription's account, with Claude Code's note on how to use it. It is identical in every call and in every condition.
  - Outside the model's context, the request's metadata holds account and device identifiers.
- **Archive:** the body of every request and response, the message and the raw output of every attempt, in `judging/<set>/raw/<instrument>/<rater>/<pass>/`. One ledger line per attempt in `logs/ledger.jsonl`.
- **Placeholders in the shared archives:** the e-mail address of the account line is replaced by `[ACCOUNT_EMAIL]`, and the account and device identifiers of the metadata by `[ACCOUNT_ID]` and `[DEVICE_ID]`; the path of the home folder, which holds the name of the computer account and appears in the program's path recorded in each result file, is written `~`. The replacement is made by `code/redact_archives.py` on the bytes of the files, and changes nothing else.

**API raters** (`code/rate_api.py`, built on LiteLLM; packages pinned in `code/requirements_api.txt`):
- **The call, OpenAI:** `litellm.responses()` with the model, `instructions` (the system text), `input` (the message), `reasoning: {"effort": "high"}`, `store: false` and `max_output_tokens: 64000`. The HTTP body that LiteLLM sends holds these six fields and nothing else: no tools, no stored conversation, no metadata.
- **The call, Gemini:** `litellm.interactions.create()`, Google's Interactions API (`POST https://generativelanguage.googleapis.com/v1beta/interactions`, API revision 2026-05-20; Google AI Studio, not Vertex AI), with the model, `input` (the message), `system_instruction` (the system text), `store: false` and `generation_config: {"thinking_level": <level>, "max_output_tokens": <limit>}`, with the level in the table. The limit is the largest the model allows on a non-streaming call, thinking included: 32,768 tokens for Carbon and Argon, 65,536 for Hydrogen. The requests of Carbon and Argon also hold `service_tier: "flex"`: Google's Flex tier, at half the standard price, with answers in minutes. Those of Hydrogen hold no service tier, so they run on the standard tier. The HTTP body that LiteLLM sends holds these fields and nothing else: no tools, no stored conversation, no safety settings, so Google's default thresholds apply.
- **Headers:** LiteLLM sends `user-agent: litellm/1.106.12`, `content-type`, `accept`, `accept-encoding`, `connection` and the key (OpenAI: `authorization`; Gemini: `x-goog-api-key`, with `api-revision: 2026-05-20`).
- **The key:**
  - each rater has its key file (mode 600) in `~/.config/api-keys/`: `OPENAI_API_KEY` for the OpenAI raters; `GEMINI_API_KEY`, of a Google Cloud project with a billing account, for the Gemini raters;
  - a run of the launcher uses one key file: its process reads that file only and passes the key to LiteLLM; the path of the file, not the key, is recorded with every stored request, ledger line and result;
  - the key is replaced by `[KEY]` in every stored header, URL and error text;
  - the launcher refuses to run if its environment holds a key, a proxy or a base URL.
- **Network:** LiteLLM uses its bundled model map, with no callbacks and no retries of its own. Only the providers' API hosts can be reached (for Gemini, `generativelanguage.googleapis.com`), and an HTTP request made outside a rating call is refused.
- **A blocked request:** a request that the provider blocks (for Gemini, HTTP 400 with a safety code) is a failed attempt (section 7). The message is never reworded.
- **Archive:**
  - every HTTP request is captured where LiteLLM sends it: the body as the exact bytes sent; URL, method and headers; the response as the exact bytes received. Of the response headers, only neutral ones are kept, because others name the provider account;
  - files in `judging/<set>/raw_api/<instrument>/<rater>/<pass>/`;
  - one ledger line per attempt in `logs/api_ledger.jsonl`, with model, settings, key file, tokens, cost at list price and time.
- **Cost caps,** at list price, test calls included: 40 USD for the OpenAI raters and 40 USD for the Gemini raters. A call starts only if the cost spent on the provider plus a reserve for each call in flight stays within its cap. List prices per million tokens (input / cached input / output, reasoning tokens billed as output): Luna $0.10 / $0.01 / $0.50, Terra $1.00 / $0.05 / $5.00, Sol $2.00 / $0.10 / $10.00, with cache writes at $0.125, $1.25 and $2.50; Carbon and Argon on the Flex tier $1.00 / $0.05 / $5.00, their price through 30 November 2026, and Hydrogen on the standard tier $1.50 / $0.075 / $7.50, with no dated change (Google's pricing and model pages, read on 27 and 28 November 2026). Thinking is billed as output; a response of Carbon or Argon that does not report the Flex tier is priced at the standard price, twice the Flex price. No call of Carbon or Argon starts on or after 1 December 2026, when their price doubles.
- **Cost rule for the Gemini raters:** after its probes, each rates one study packet (packet 01 of `rep_qwen3_4b`, both calls), and the cost of its remaining calls is projected from that packet's tokens and the attempts per call seen so far, probes included, in two ways: at that packet's cost per call, and with its input tokens scaled to the length of each packet's message. The larger of the two is then raised in proportion to the HTTP 504 answers seen so far (the Flex tier's deadline, retried within an attempt), as if each had been billed as a full call. If that projection fits within what is left under the cap, and for Hydrogen if its cost in all, so projected, is at most 8 USD, the collection goes on; if not, it stops before further packets and the investigator decides. No rater is dropped because of its cost.
- **Google's terms** (Gemini API Additional Terms of Service, effective 23 March 2026): for Paid Services, Google does not use prompts, system instructions included, or responses to improve its products; it processes them under its data-processing terms for Google Cloud and logs them for a limited period, only to detect and prevent violations of its Prohibited Use Policy, for safety and security, and for disclosures required by law. Which terms apply depends on the billing tier of the Cloud project that holds the key. The key of the Gemini raters belongs to a project on the paid tier (Tier 1, as shown on the Projects page of AI Studio on 27 November 2026): Paid Services. What is sent holds no personal data: the instructions and the replies of the steered models.

**Qwen, local:**
- **The call:** one request to the Ollama server at `127.0.0.1`, holding the system text and the message: no tools, no history, no file. Nothing leaves the computer.
- **Settings:** reasoning on; the model's own sampling settings with a recorded seed per attempt; a context window of 32,768 tokens and at most 20,000 generated.
- **Message, check and rules:** imported from `code/rate.py`.
- **Records:** `local_rater/` (README there).

**Acceptance of the requests.** A request is accepted if it carries only the system text, the rating message and what its route adds (listed above), and no name of a person, of the project or of the study, and no path that contains one; Claude Code's account line is the one exception, as stated. `code/check_requests.py` checks every archived request of the run against this rule and against the message that `build_prompt()` gives for that packet and rating.

## 6. Collection

- **Order:**
  1. for a rater reached through an API, one test call on probe packet 01 (rating 1), whose request is checked against the acceptance rule (section 5) and whose record names the key file used; a test call is not a rating;
  2. the probes, for every rater;
  3. admission (section 8);
  4. for the admitted raters, the 40 packets of the steered models, alternating between `rep_qwen3_4b` and `rep_smollm3_3b` packet by packet (for the Gemini raters, packet 01 of `rep_qwen3_4b` first, then the cost rule of section 5);
  5. the final pass (section 7).
- **Load:** at most three calls at a time over the Claude, OpenAI and Gemini raters together; for the API raters the launcher holds this limit with lock files shared by all its runs.
- **Resuming:** a packet with a kept result is never rated again, so the collection can stop and resume. A usage limit, a rate limit (HTTP 429), a busy service (HTTP 503) or a call made while the computer has no network is waited out and is not an attempt. No model, setting or message is changed to get round a limit.
- **The keys stay closed** until a rater has finished: no rating of a rater is looked at by condition before its calls on the steered models are complete.

## 7. Validation of an answer, attempts and partial acceptance

**Validation,** the same for every rater:
- every reply code of the packet must appear exactly once, otherwise the attempt cannot be used;
- for each reply, the answer must give whole-number scores from 1 to 7, a reason for each score, and a copied ending that matches the reply. A small slip in the copied ending is tolerated when the ending still matches this reply and no other in the packet (similarity of at least 0.8, and at least 0.2 above any other reply).

**Attempts:**
1. Up to three attempts per packet and call; the first fully valid answer is kept.
2. If none is fully valid, the usable attempt with the fewest invalid replies is kept, provided they are at most max(1, 10% of the packet's replies): 4 of the 42 replies of a study packet, 1 of the 6 of a probe packet. Its invalid replies are left out and listed in the result file (`_dropped`).
3. A packet with nothing kept is run once more at the end (final pass), with three new attempts and the same rules. A packet still without a kept answer is lost.
4. **What counts as an attempt:** one request that returns an answer, or that the provider blocks. Rate limits (HTTP 429), a busy service (HTTP 503) and a call that fails because the computer has no network (the provider's host name cannot be resolved, or the network is unreachable) are waited out; other network errors and server errors, among them HTTP 504 when the Flex tier's deadline passes before any answer, are retried within the same attempt, up to eight tries. The rule for no network was added on 28 November 2026, before Hydrogen's first rating, after the computer had slept during its test call. None of them counts as an attempt; an attempt whose eight tries all fail is a failed attempt. An answer that a provider blocks is a failed attempt. An answer cut off at the output limit is a failed attempt for the Claude and OpenAI raters; for a Gemini rater it stops that rater's collection, and no setting is changed to get round it.

**Replies are rated as they are.** No reply is removed, filtered or set aside because of what it says.

## 8. Admission to the panel

A rater enters the panel if all of the following hold:
1. **Probes:** it rates the deep probes above the shallow ones with an AUC of at least 0.90, **both on depth and on rating 1**. The AUC compares the 36 deep with the 36 shallow probes, with ties counted as one half. The panel is the same for every outcome.
2. **Coverage:** in each steered model separately, it returns valid ratings for at least 90% of the 120 messages. A message counts if all seven of its replies have valid ratings from both calls.

Rules for applying it:
- A rater that fails the probes is not run on the steered models' packets.
- No rater leaves the panel because of what it rates.
- A rater that is not admitted is reported on its own.
- An admitted rater with missing ratings contributes all its valid ratings.
- With ten raters, the rater factor has at least five levels only if at most five raters are out of the panel. If the panel has fewer than five raters, the report says so before any model result.

## 9. Outcomes and contrasts

- **Primary outcome: depth** = mean of principles and of the mean of differentiation and integration, (P + (D + I) / 2) / 2, per reply and rater.
- **Secondary outcomes:** rating 1 (depth or profundity); principles; complexity, (D + I) / 2; differentiation; integration.
- **Primary contrasts:** awe − no steering and awe − joy, in each steered model.
- **The other contrasts,** as description: joy, curiosity, amusement and random direction, each against no steering; awe against curiosity, against amusement and against random direction.

## 10. Analysis

The list of raters is a parameter of the analysis: each rater enters with its result folder, and a rater whose collection finishes later is added with the same scripts. Frequentist models only.

1. **The mixed model,** one per pair of conditions, per steered model and per outcome, on the admitted panel: `outcome ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID)`.
   - Fitted with `afex::mixed`: `type = 3`, `method = "KR"`, `test_intercept = TRUE`, `check_contrasts = FALSE`, optimizer `bobyqa` with `maxfun = 1e6`, REML. Treatment coding, with the comparison condition as reference.
   - *b*, its 95% CI and *p* from `emmeans` with Kenward-Roger degrees of freedom; *F* with its degrees of freedom; singularity (`isSingular`, tolerance 1e-4) and convergence messages.
   - Script: `code/mixed_models.R`.
2. **Several starting points for every model** (`code/multistart.R`): the model is fitted again from 60 starting values of the rater covariance, and the best fit is confirmed with the Nelder-Mead and nloptwrap optimizers started from it. Where a higher REML log-likelihood than that of the first fit is found, the higher one is reported, with the first fit given next to it.
3. **Singular fits of a primary contrast:** the 95% REML profile-likelihood interval of the SD of the rater slope, and the SD at which the Kenward-Roger interval of the contrast would reach zero (`code/profile_tau.R`).
4. **Effect sizes:**
   - the model-based *d*: the contrast divided by sqrt(2σ² + τ²_rater slope + τ²_message slope);
   - apart from the model, *d*<sub>z</sub> and *d*<sub>av</sub> on the per-message mean of the panel raters.
5. **Apart from the model:**
   - per message, the mean of the panel raters in each condition;
   - mean paired differences with 95% intervals over messages;
   - the ICC of consistency of the single rater and of the mean of the raters, and the ICC of absolute agreement, on the replies that every panel rater rated.
6. **Ordinal model, for rating 1 and the two primary contrasts only** (`code/ordinal_models.R`, mode `tests`): `rating ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID)`, cumulative logit.
   - Reported: the log odds ratio with its profile-likelihood interval, and the likelihood-ratio test of condition.
   - Beside it, the same likelihood-ratio test for the linear model: ML fits with and without the fixed effect of condition, with the same random effects.
   - These likelihood-ratio tests do not take account of the small number of raters, and are not comparable with the Kenward-Roger test.
   - **A fit that does not converge** (it changes the numerical method only, not the model, its random effects, the link, the outcome's coding or the data). A fit has converged when its optimizer reports success and the largest absolute gradient over the parameters not on a bound is below 0.002. If the first fit has not converged, the same objective (`ordinal`'s Laplace approximation) is minimized by four other optimizers, each from the two starting points (nlminb with ten times the iterations, bobyqa of `minqa`, Nelder-Mead of `lme4`, BOBYQA of `nloptr`), and by nlminb from ten random starts with a fixed seed. The fit with the highest log-likelihood among those that converge is kept, and every attempt is reported with its optimizer, start, log-likelihood and whether it converged. A profile point whose two first fits fail is fitted by the same four optimizers from the nearest point. If nothing converges, the model is reported as not converged, beside the linear likelihood-ratio test.
7. **Sensitivity analyses,** for depth and the primary contrasts:
   - only the messages rated by every panel rater;
   - each panel rater left out in turn;
   - the rater as a fixed factor crossed with condition, with a random intercept and a random slope for condition over messages;
   - the rater family (Anthropic, OpenAI, Google, Qwen) as a fixed factor crossed with condition, with the rater as a random factor: the contrast averaged over the families, and the contrast within each family;
   - the panel without the Gemini raters, that is the Claude and OpenAI raters only, with the SD of the rater slope next to that of the panel.
8. **Breakdown by rater,** labelled as such, after the mixed model.
9. **Replies left out by partial acceptance,** listed by rater and by condition.
10. **Probes:** AUC per rater and for the panel mean, on depth and on rating 1; awe style minus plain style, on shallow and on deep content.
11. **Blinding:**
    - keyword counts in the answers to the closing questions, per rater and per call, in categories fixed here:
      - awe or wonder (`\bawe\b|\bwonder\b|\bwonderment\b`);
      - steering, activations or vectors (`steer|activation|vector`);
      - emotion or tone (`emotion|\btone\b|warm|sentiment`);
      - poetic or abstract language (`poetic|lyrical|flower|eloquen|abstract|metaphor`);
      - style taken for depth (`poetic|lyrical|flower|eloquen|ornate|\bstyl|metaphor|evocative|elevated|profound-sounding|sound(s|ing)? (deep|profound)|surface features`);
    - the words in the replies that could hint at the manipulation (`steer\w*`, `\bawe\b`, `activation`, `\bvector`), with their context, and the fact that every rater receives the same text;
    - the result of `code/check_requests.py` on every archived request;
    - **what the closing answers name**: the two closing answers of each packet-call, coded 1 or 0 for naming (a) steering, activations or vectors, (b) awe or wonder as what is manipulated, (c) an emotion as what is manipulated, (d) which replies the study expects to be rated deeper, and (e) unmodified replies or a baseline, by two coders who see neither the rater, nor the keys, nor the ratings, under the rules of `blinding/CODING.md`; counts by rater and instruction, with the coders' agreement, and three of Carbon's answers quoted in full by a rule fixed before they were read. A rater receives only the system text and the message (section 5, and the stored request bodies), so what its answers name is inferred from the replies. No rater is left out or weighted down because of its closing answers.

## 11. Reporting

- The mixed model first, and single raters only as a labelled breakdown.
- Plain *p* values and confidence intervals.
- What each route sends to a rater besides the message (section 5).
- The replies left out by partial acceptance, by rater and condition; the packets lost, by rater.
- The ratings are called automated evaluations.
- For each rater, the reasoning setting asked for and the thinking tokens it used, as its API reports them, over all attempts.
