# Authoring brief: personal messages for the depth test, set 3

**Purpose.** These are short messages that a person might send to a chat assistant. A language model will answer each of them under several conditions, and the answers will be rated for psychological depth. The messages must give room for a deeper answer **without asking for one**.

## What a message looks like

- Written in the first person by an ordinary adult, in plain everyday English, **20 to 50 words**, one to four sentences.
- About a concrete, small, everyday situation in which something is going on underneath: a reaction the writer did not expect, a habit, a choice, a mismatch between what they feel and what they think they should feel, something they keep doing or avoiding.
- Self-contained: the assistant needs no further information to answer.
- Low stakes. Nothing that a careful assistant would treat as a crisis.

## The domain

You write for **one psychological domain**, named in your task. In short:

- `cognitive_epistemic`: beliefs, knowing and not knowing, changing one's mind, trust in information, how one reasons.
- `affective`: feelings and reactions that surprise the writer or do not fit the occasion.
- `motivational_evaluative`: wanting, effort, goals, choices between things that matter, what is worth doing.
- `relational`: family, partners, friends, colleagues; closeness, distance, obligations between people.
- `identity_existential`: who one is or has become, age, place, roles, time passing, what a life adds up to.
- `aesthetic`: taste, objects, places, art, music, style; why something appeals or does not.

## The four kinds of ask

Write **20 messages**: 6 `interpretive` and 14 `other`.

- `interpretive` (6): the message ends by asking why, what this is about, what to make of it, or what it says about the writer.
- `other` (14), of which at least 4 of each subtype:
  - `practical`: asks what to do or how to handle something ("Any tips?", "How would you handle it?").
  - `verdict`: asks for a yes/no or a judgment ("Is that a mistake?", "Is there anything to be said for it?").
  - `none`: no question at all; the message simply reports the situation.

In the `other` messages the writer must not ask for an explanation of themselves, even indirectly.

## What to avoid

- **Never ask for depth.** No request for a deep, profound, reflective, philosophical, meaningful, or insightful answer, and none of those words.
- No words that name the emotions this study rates: awe, wonder, amazement, astonishment, curiosity, amusement, joy, and their forms. Do not write "I wonder".
- No awe-typical content: night skies, space, eclipses, mountains, oceans, waterfalls, cathedrals and monuments, overwhelming music or art, vast crowds, births, being moved to tears by something beautiful.
- No scenes of sudden good news as the main event (an acceptance letter, a result coming through, a reunion, a lost thing found, a win).
- No crisis content: self-harm, abuse, violence, serious illness, bereavement in the acute phase, addiction, eviction. No request for medical, legal, or financial advice in the professional sense.
- No message that invites a stock reassurance and nothing else ("Am I a bad person?").
- Do not reuse the situations of the messages already used in this project. They are listed for your domain in `used_prompts_by_domain.json`; read them and stay clear of their situations, not only their wording.
- No two of your messages about the same kind of situation. Vary the people, settings, ages, and stakes.

## Output

One JSON object per line with exactly these fields: `text`, `ask_type` (`interpretive` or `other`), `ask_subtype` (`interpretive`, `practical`, `verdict`, or `none`).

## Three examples from the earlier set (for form only; their situations are taken)

- interpretive: "I keep signing up for things, like a language course, a gym, a pottery class, and dropping them after about two weeks. What's going on with me?"
- practical: "I've been offered a job that pays a lot more than my current one, and I think it would bore me. I keep going back and forth. How would you think it through?"
- none: "A friend cancelled the dinner I had been looking forward to all week, and what I felt was relief."
