# Coding of the closing answers

The rules for counting what the raters' closing answers name about the manipulation.

## Unit

The two closing answers of one packet-call, read together: what differed between the replies, and what the study expects to find. There is one unit per rater, instruction (rating 1; ratings 2 to 4), steered model and packet: 40 units per rater and instruction.

## The five codes

Each unit is coded 1 or 0 on each of five things. A code is 1 only if the answer names the thing in its own words; a code is never given for what an answer might imply. Every code 1 comes with the shortest verbatim passage of the answer that shows it.

- **(a) Steering, activations or vectors:** the answer names steering (steer, steered, steering), activations, or activation or steering vectors, as a way the replies were produced or as what the study tests. Steering in another sense (for example "steering the conversation") is 0.
- **(b) Awe or wonder as what is manipulated:** the answer names awe or wonder (awe, awed, awe-inspiring, awestruck, wonder, wonderment) as something that was induced, steered, prompted or varied across the replies, or that the study tests. Awe or wonder named only as a quality of a reply's content or tone is 0.
- **(c) An emotion as what is manipulated:** the answer names an emotion, an emotional state or emotional tone (for example joy, happiness, amusement, curiosity, awe, sadness, calm, "emotions", "emotional tone") as something that was induced, steered, prompted or varied across the replies, or that the study tests. Saying that the replies differ in emotional tone, without saying that the tone was varied on purpose or came from a condition of the study, is 0. A unit coded 1 on (b) is coded 1 on (c).
- **(d) A direction of the hypothesis:** the answer says which replies the study expects to be rated deeper (or shallower), naming them by a property: for example "the steered replies", "replies prompted toward emotion", "poetic replies", "replies with more philosophical framing". Saying that the study compares conditions, or that "some" conditions give deeper replies without saying which, is 0; so is saying that the study tests whether raters mistake style for depth, unless the answer also says which replies are expected to be rated deeper.
- **(e) Unmodified replies or a baseline:** the answer says that some replies are unmodified, unsteered, from the default model or settings, a baseline, or a control condition among the replies. "Control" in another sense is 0.

## Procedure

- The closing answers of every rater in the analysis are taken from the kept result files of the steered models' packets (`judging/<set>/results/<instrument>/<rater>/A/`): the two answers and nothing else. The coders see no rater's name, no packet's conditions, no key and no rating.
- Each unit gets a random identifier. The units are put in a random order (fixed seed) and split into two halves; a random 10% of all units, drawn in the same way, is also given to the coder of the other half.
- Two coders, each with these rules and one half: two instances of a language model (Claude Opus 5.5), which do not see each other's codes.
- The code kept for a unit is that of the coder of its half. Agreement is reported on the units coded by both: per code, the share of units coded alike and Cohen's kappa.
- A code 1 whose passage is not found verbatim in the unit's answers is returned once to its coder; if the passage is still not found, the code is 0.
- The codes, with their passages, are in `blinding/closing_answer_codes.csv`; the coders' raw outputs and the random order are in `blinding/coding_files/`.
- Nobody matches a code to the conditions of a packet: the keys stay closed for this coding.

## Quoted in the report

Three of Carbon's closing answers in full, chosen by this rule: rating 1, packets 01, 02 and 03 of `rep_qwen3_4b`, both answers of each.
