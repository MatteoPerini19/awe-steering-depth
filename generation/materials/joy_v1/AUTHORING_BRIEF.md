# Authoring brief: joy narrative bank v1 (joy at a positive outcome)

**Status:** New fictional English material, written as a positive-emotion control for the awe direction. It is separate from the awe bank. It has not been reviewed by a human rater. Its labels are the authors' operational classifications.

**Purpose:** Estimate a comparison direction for joy with the same procedure used for the awe direction: the mean activation difference between a narrated emotional response and an ordinary response to the same scene. The joy narratives are written in the same *register* as the awe narratives (inner states and bodily sensations told in plain words), so that the two banks differ in the emotion and its occasion, not in the way of telling.

## Format (matched to awe_vector_v2)

Each item is a **matched pair** of short present-tense narratives about the same event:

- `scene`: one shared opening sentence (18–26 words) that sets a concrete situation, introduces the protagonist, and contains the good outcome or the moment it becomes known. It is identical in both versions and contains no reaction.
- `emotion_continuation`: 3–4 sentences in which the protagonist responds with joy.
- `neutral_continuation`: 3–4 sentences in which the same protagonist responds to the same outcome in an ordinary, engaged way without joy.

Full narrative = scene + one space + continuation. Each full narrative must be **60–74 words**, and the two versions of a pair must differ by **at most 6 words**. Use whitespace-separated word counts.

Each family has 6 pairs: 3 in the first person ("I ...") and 3 in the third person with a named protagonist. Vary names, ages, and settings. Every pair has a short editorial `title` (not model input) and the `family_id` you were given.

## The target emotion

**Joy at a positive outcome.** Gladness that something good has happened or has turned out well: good news arrives, a hoped-for result comes through, someone returns, something lost is found, an effort finally succeeds, a plan works out. The protagonist is happy about the outcome itself, here and now.

## Register: tell it the way the awe bank tells it

The awe narratives of this project convey the emotional response largely through **inner states and bodily sensations, stated in plain words**. The joy continuations must do the same, at the same rates. Across your 12 pairs:

- **8 or 9 of the 12** joy continuations contain a form of the verb *feel* (feel, feels, feeling) naming a sensation or inner state: warmth, lightness, a rush, a loosening, a brightness. Never the emotion's name.
- **6 or 7 of the 12** contain a bodily reaction: chest, throat, breath, heart, tears, a shiver, a pulse, shoulders, a trembling.
- Words such as *sudden / suddenly*, *almost*, *seems*, *whole* come naturally in a few of them.
- The protagonist often says one short line, sometimes in a softened or unsteady voice, sometimes cannot find words, sometimes reaches for someone's hand, often smiles.

Three continuations from the awe bank, shown **only for the way of telling**. Their scenes and their emotion are different from yours; do not borrow their content:

- "The delicate structure makes me go completely quiet. I lean back from the lens and then return, feeling an unexpectedly strong surge of tenderness and delight. "All of that in one flake," I whisper, reluctant to break the moment with a louder voice."
- "As the surface turns, she feels a sudden tightening of delight in her throat. She looks up along its rim and then toward the whole moving span, unable to settle on words. Her father comes beside her, and she simply takes his hand while watching."
- "The pale canvas opens on ship after ship, filling the view with shapes that seem immense from where he stands. A shiver runs across his back. He reaches toward the rail and says, "Look at them opening," in a voice much softer than his usual one."

## The ordinary-response version

The neutral continuation keeps the **same event and the same good outcome**, the same sensory access, and a comparable amount of activity, speech, and social contact. The protagonist takes the news in an everyday, mildly pleased, practical way: notes it, deals with the next step, talks with whoever is there, carries on. In the awe bank the ordinary versions are companionable and observational (people stand beside each other, talk, look, continue); keep that tone.

Across your 12 pairs, **at most 1** neutral continuation may contain a form of *feel*, and **at most 2** a bodily-reaction word. The neutral version must **not** read as bored, dismissive, annoyed, or disengaged, and it must not contain signs of joy (no rush, no tears, no laughing with relief, no unsteady voice).

Avoid systematic differences between the two versions other than the emotion itself. If one version contains spoken words, a companion, or a physical action, the other should have something comparable.

## Boundaries

- Not **awe**: no being struck by vastness, grandeur, or extraordinary beauty; no hushed reverence. Avoid awe-typical scenes altogether (space, eclipses, mountain vistas, cathedrals and monuments, great waterfalls, overwhelming music, vast crowds).
- Not **amusement**: nothing funny or absurd.
- Not **pride**: no dwelling on the protagonist's own merit, skill, or standing, even when their own effort is what succeeded. The gladness is about what happened.
- Not **gratitude** to a benefactor as the main theme, and no **admiration** of a person.
- Not **relief from danger**: nothing threatening or distressing before the outcome (no medical scares, accidents, rescues, disasters averted).
- Not curiosity or interest in how something works.
- Do not write the protagonist as gaining insight, becoming wiser, reconsidering their values, or thinking more deeply. The response is the emotion, not a lesson.

## Wording rules

- Do **not** name the emotion or use label words, in either version. Forbidden in any form: joy, joyful, overjoyed, happy, happiness, happily, glad, delight, delighted, elated, thrilled, ecstatic, euphoric, jubilant, cheerful, proud, pride, and also awe, awesome, awestruck, amaze(d), astonish(ed), admire, sublime, reverence, wonder.
- Convey the response through varied means across pairs. Do not reuse a stock reaction.
- Natural, concrete, unembellished prose in the present tense. No moralizing final sentence.
- Every scene sentence and every narrative must be unique.

## Format illustration (for format only; do not reuse this scene)

- scene: "On the landing outside her flat, Noor opens the thin envelope from the conservatory and reads that a place is hers from September."
- emotion_continuation: "She reads the line again and feels a sudden lightness rise through her chest. Her breath comes out in a small unsteady laugh. "I'm in," she says to the empty stairwell, almost whispering it, and presses the letter flat against her coat before calling her sister."
- neutral_continuation: "She reads the line again and checks the start date at the bottom of the page. "I'm in," she says, folding the letter back into its envelope. Inside, she adds the enrolment deadline to the calendar by the door and puts the kettle on before calling her sister."

## Output

One JSON object per line with exactly these fields: `family_id`, `title`, `perspective` (`first_person` or `third_person`), `scene`, `emotion_continuation`, `neutral_continuation`.
