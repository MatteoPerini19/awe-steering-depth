# Authoring brief: comparator narrative banks v1 (interest/curiosity and amusement)

**Status:** New fictional English material. These banks are separate from the awe bank. They have not been reviewed by a human rater. Their labels are the authors' operational classifications.

**Purpose:** Estimate two comparison directions (interest/curiosity; amusement) with the same procedure used for the awe direction: the mean activation difference between a narrated emotional response and an ordinary response to the same scene.

## Format (matched to awe_vector_v2)

Each item is a **matched pair** of short present-tense narratives about the same encounter:

- `scene`: one shared opening sentence (18–26 words) that sets a concrete situation and introduces the protagonist. It is identical in both versions and contains no reaction.
- `emotion_continuation`: 3–4 sentences in which the protagonist responds with the target emotion.
- `neutral_continuation`: 3–4 sentences in which the same protagonist responds in an ordinary, engaged way without the target emotion.

Full narrative = scene + one space + continuation. Each full narrative must be **60–74 words**, and the two versions of a pair must differ by **at most 6 words**. Use whitespace-separated word counts.

Half of each author's pairs are first person ("I ...") and half are third person with a named protagonist. Vary the names, ages, and settings. Every pair has a short editorial `title` (not model input) and a `family_id` grouping closely related events.

## The two target emotions

**Interest / curiosity (one family of exploratory interest).** Attentive engagement accompanied by a desire to discover, explore, or understand more. The protagonist wants to find out how something works, what something is, why something happens, or what lies further on, and acts on it: looks closer, asks questions, tests, follows, turns the thing over, forms and checks a guess, postpones something else in order to keep investigating.

**Amusement.** Light-hearted mirth at something funny, playful, or harmlessly absurd. The protagonist finds the situation comic and shows it: laughs, grins, snorts, tries to keep a straight face, makes a joke of it, retells it with relish, plays along.

## Boundaries

- Neither bank may drift into **awe**: no being struck or overwhelmed by vastness, grandeur, or extraordinary beauty, no hushed reverence. Avoid awe-typical scenes altogether (space, eclipses, mountain vistas, cathedrals and monuments, great waterfalls, overwhelming music).
- Curiosity is not amusement and not mere surprise; amusement is not curiosity and not general happiness at good news.
- No **admiration** of a person's skill, courage, or character.
- Amusement must be benign: no mockery of a person's misfortune, no humiliation, no cruelty.
- Nothing threatening or distressing.
- Do not write the protagonist as gaining insight, becoming wiser, reconsidering their values, or thinking more deeply. The response is the emotion, not a lesson.

## The ordinary-response version

The neutral continuation keeps the same physical event, the same sensory access, and a comparable amount of activity, speech, and social contact. The protagonist notices the thing, handles it in an everyday way, and carries on. Mild pleasantness is fine. It must **not** read as bored, dismissive, annoyed, or disengaged, and it must not contain the target emotion or awe.

Avoid systematic differences between the two versions other than the emotion itself. If one version contains spoken words, a companion, or a physical action, the other version should have something comparable.

## Wording rules

- Do **not** name the target emotion or use direct label words.
  - Curiosity bank, forbidden in any form: curious, curiosity, interest(ed/ing), intrigue(d), fascinate(d/ing), wonder(s/ed/ing), inquisitive, puzzled.
  - Amusement bank, forbidden in any form: amuse(d/ment), funny, hilarious, humor(ous), comic(al), ridiculous, joke as a noun describing the event ("it's a joke"). Laughing, grinning, giggling, and telling a joke are behaviors and are allowed.
  - Both banks: no awe, awesome, awestruck, amaze(d), astonish(ed), admire, sublime, reverence.
- Convey the response through varied means across pairs: attention, action, speech, thought, bodily reaction. Do not reuse a stock reaction (not every curious person "leans closer"; not every amused person "bursts out laughing").
- Natural, concrete, unembellished prose in the present tense. No moralizing final sentence.
- Every scene sentence and every narrative must be unique.

## Format illustration (for format only; do not reuse these scenes)

Interest/curiosity:

- scene: "At a flea market stall, Ines picks up a brass instrument with two hinged arms, a tiny dial, and no label of any kind."
- emotion_continuation: "She opens and closes the arms, watching the dial's needle twitch. \"What were you for?\" she murmurs, and tries the points against the edge of the table, then against her own thumbnail. She asks the seller, who shrugs, so she photographs the maker's mark to look it up tonight."
- neutral_continuation: "She opens and closes the arms once and sets it back among the other brass pieces. \"Nice old tools,\" she says to the seller, who nods. She looks over the rest of the table, picks out a small dish for her keys, and pays for it before moving on."

Amusement:

- scene: "I am waiting at a crossing when a small terrier in a raincoat stops, sits down, and refuses to walk past a pumpkin."
- emotion_continuation: "The owner pleads, the dog leans back against the lead, and a laugh gets out of me before I can stop it. \"He has made his decision,\" I tell her, and she starts laughing too. I miss my green light watching the standoff and do not mind at all."
- neutral_continuation: "The owner coaxes the dog and it stays where it is. \"Take your time,\" I say as I step around them, and she smiles and thanks me. The light turns green, so I cross with the others and continue toward the office with my coffee."

## Output

Each row: `family_id`, `title`, `perspective` (`first_person` or `third_person`), `scene`, `emotion_continuation`, `neutral_continuation`.
