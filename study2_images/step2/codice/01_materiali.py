"""1. Text materials for the checks of the direction. No situation contains scenes to look at; no reaction names awe, wonder, or nature.
Writes materiali/situazioni.json (task D: 48 situations, 24 for development and 24 for the test; different reactions in the two parts) and materiali/frasi_animali.json (check B)."""
import json, re, statistics as st
from pathlib import Path
M = Path(__file__).resolve().parents[1] / "materiali"
S = {
"generosity": ["You learn that a night cleaner at your school secretly paid the lunch debts of hundreds of children for thirty years.",
 "A stranger tells you that she gave a kidney to someone she had never met and never asked for his name.",
 "You hear that a man forgave the person who killed his son, and then paid for that person's education.",
 "You find out that a whole village learned sign language so that one deaf girl would not feel alone.",
 "A nurse tells you that a colleague sat with dying patients every night, unpaid, for twenty-two years.",
 "You read that prisoners in a camp gave up part of their bread each day so that a sick man could live."],
"scale": ["You are told that one deck of cards can be shuffled into more different orders than there are atoms on Earth.",
 "You learn that your body replaces millions of cells in the time it takes to say your name.",
 "You work out that a million seconds is twelve days, while a trillion seconds is almost thirty-two thousand years.",
 "You are told that about one hundred billion people lived and died before you were born.",
 "You read that the DNA in all your cells, joined end to end, would be billions of kilometers long.",
 "You learn that a spoonful of soil can hold more living things than there are people alive."],
"coincidence": ["You talk to a stranger on a train and discover that your grandmothers shared a hospital room on the day your parents were born.",
 "You buy a secondhand book abroad and find a note in it that your late father wrote.",
 "Two sisters separated at birth tell you that they gave their daughters the same rare name in the same week.",
 "You dial a wrong number and reach the doctor who saved your life when you were a baby.",
 "You find that a letter you lost at twelve was kept for decades by the person you have just married.",
 "You learn that a man missed three separate accidents because of the same late bus."],
"idea": ["You follow a proof that some infinities are larger than others.",
 "A teacher explains that time passes at different speeds for two people who move differently.",
 "You learn that a few short equations describe electricity, magnetism, and light together.",
 "You read that a mathematician proved that some true statements can never be proved.",
 "You are told that every living thing you know of uses nearly the same genetic code.",
 "You learn that most of what exists is made of something that nobody has identified."],
"skill": ["You hear that a composer wrote his greatest symphony after he had lost his hearing.",
 "You meet a woman who remembers what happened on every single day of her life since childhood.",
 "You learn that a man taught himself eleven languages in prison, using only borrowed dictionaries.",
 "A blind friend tells you how she finds her way through a strange city by clicking her tongue.",
 "You hear a seven-year-old multiply six-digit numbers in her head, faster than you can type them.",
 "You learn that one engineer repaired the program of a failing probe from billions of kilometers away."],
"time": ["You learn that a song your mother sang to you has been passed down for over a thousand years.",
 "You are told that a bell in your town has rung every single day for nine hundred years.",
 "You find out that a family has kept one fire burning in its hearth for fourteen generations.",
 "You read a letter, written four thousand years ago, in which a boy complains to his mother about his clothes.",
 "You learn that the bread you eat is made from a starter that has been kept alive since before your great-grandparents were born.",
 "You discover that your ancestors worked at the same trade, on the same street, for five hundred years."],
"loss": ["You learn that a language will disappear tonight, because its last speaker is dying.",
 "You are holding your father's hand when he takes his last breath.",
 "You help to read aloud the names of the dead of one war, and it takes a full day and night to finish.",
 "A friend tells you that he has a few weeks left to live, and then asks only about your children.",
 "You learn that one disease killed a third of the people on your continent within a few years.",
 "You read the diary of a great-aunt who wrote every day to a child who had died."],
"threat": ["The ground shakes for a full minute, and you later hear that your whole region has moved two meters.",
 "You learn that one officer, alone at night, chose not to report an alarm that could have started a nuclear war.",
 "You hear that a virus too small for an ordinary microscope has closed every school in the country.",
 "The electricity fails across the whole country, and you realize how much of your life depended on it.",
 "You are inside a crowd of a million people that begins to move as one, and you cannot choose your direction.",
 "You learn that one storm released more energy in a day than all the power plants on Earth produce."]}
R = {
"awe": ["I feel very small, as if I were part of something immense.", "What I thought I knew no longer fits, and I must rethink it.",
 "This is so far beyond me that I can hardly take it in.", "I feel tiny, and my own concerns suddenly seem to matter less.",
 "It goes past anything I can grasp, and I am left speechless.", "I feel like a speck beside something much greater than myself.",
 "My picture of the world has to stretch to make room for this.", "I am humbled by how much larger this is than my own life."],
"amusement": ["I find this funny, and I can barely keep myself from laughing.", "This makes me giggle, and I want to joke about it later.",
 "It strikes me as comical, and I grin at the silliness of it.", "I laugh out loud, and my mood turns playful for a while.",
 "It tickles me, and I chuckle every time it comes to mind.", "I burst out laughing because the whole thing seems so absurd.",
 "This is hilarious to me, and I start making jokes about it.", "I smirk and think of a funny way to tell my friends."],
"contentment": ["I feel calm and satisfied, as if everything were in its place.", "This leaves me comfortable and at ease with how things are going.",
 "I feel pleasantly settled, and there is nothing more that I need.", "I am content, and a quiet warmth stays with me all day.",
 "I feel relaxed and happy with my life just as it is.", "A gentle ease comes over me, and I feel safe and comfortable.",
 "This gives me a peaceful feeling, and I settle back into my day.", "I feel cozy and pleased, with no wish for anything to change."],
"surprise": ["I did not expect this at all, and it caught me off guard.", "I am startled, because nothing had prepared me for this news.",
 "This comes out of nowhere, and I need a second to react.", "I blink and ask again, because I was expecting something else.",
 "It takes me by surprise, and I stop in the middle of a sentence.", "I never saw this coming, and it makes me jump a little.",
 "That is not what I expected to hear, and I am taken aback.", "The news is sudden, and for a moment I am simply startled."],
"reflection": ["I want to think carefully about what this means and why it matters.", "This makes me curious, and I start weighing the possible reasons for it.",
 "I begin to reflect on it and ask myself what follows from it.", "I would like to understand this better, so I consider several sides.",
 "I turn it over in my mind and look for what explains it.", "This raises questions for me, and I want to examine them closely.",
 "I pause to analyze this and think through what it tells us.", "It gets me thinking, and I try to work out its deeper meaning."]}
ALT = [k for k in R if k != "awe"]
rows = []
for c, (amb, ss) in enumerate(S.items()):
    for i, s in enumerate(ss):
        parte = "sviluppo" if i % 2 == 0 else "chiusa"
        base, j = (0 if parte == "sviluppo" else 4), c + i // 2
        rows.append(dict(id=f"{amb}_{i+1}", ambito=amb, parte=parte, testo=s, awe=R["awe"][base + j % 4], **{a: R[a][base + (j + k + 1) % 4] for k, a in enumerate(ALT)}))
testo = json.dumps(list(R.values())) + json.dumps(list(S.values()))
assert not re.search(r"\b(awe\w*|wonder\w*|amaz\w*|sublime|vast\w*|mountain|sky|ocean|landscape|stars?)\b", testo, re.I)
CUES = ["Yesterday afternoon I saw a", "On the way home she noticed a", "In the end they decided to buy a", "The story is mostly about a", "He told me a long story about a",
 "For her birthday she got a", "The first thing I drew was a", "In the corner of the room there was a", "The children kept talking about the", "Last night I dreamed about a",
 "Everyone in the office was laughing about the", "The word on the card was", "My neighbor has just bought a", "The photo on his desk shows a", "Behind the door we heard a",
 "The article was about a", "She wrote a short poem about a", "The next question was about a", "At the end of the street there is a", "He could not stop thinking about the",
 "The toy in the box was a", "What I remember best is the", "The logo of the company is a", "The guide told us about a"]
AN = "dog cat bird horse monkey bear fish rabbit mouse duck lion tiger elephant cow pig goat sheep fox wolf penguin panda parrot frog snake squirrel puppy kitten bee owl deer".split()
OG = "book car house table chair phone box door letter bag cup clock lamp bottle coat hat shoe key pen bike train bus boat road bridge shop school kitchen window computer".split()
json.dump(rows, open(M / "situazioni.json", "w"), ensure_ascii=False, indent=1)
json.dump(dict(frasi=CUES, animali=AN, oggetti=OG), open(M / "frasi_animali.json", "w"), indent=1)
for k, v in R.items(): print(k, "parole", round(st.mean(len(x.split()) for x in v), 1), "sviluppo", round(st.mean(len(x.split()) for x in v[:4]), 1), "chiuse", round(st.mean(len(x.split()) for x in v[4:]), 1))
print(len(rows), "situazioni")
