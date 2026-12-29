"""1c. The 24 test situations of task D, three per domain. None describes scenes to look at or names awe.
The reactions are the four test sentences of each emotion, in rotation. It writes the test part of materiali/situazioni.json; the development part does not change."""
import json, re
from pathlib import Path
F = Path(__file__).resolve().parents[1] / "materiali/situazioni.json"; ALT = ["amusement", "contentment", "surprise", "reflection"]
N = {
"generosity": ["You learn that a bus driver spent most of his salary for years on school books for children he did not know.",
 "A friend tells you that her parents raised eleven foster children after they had lost their only son.",
 "You read that a doctor stayed with her patients through a long siege, although she could have left on the first day."],
"scale": ["You are told that a single grain of salt holds more than a billion billion atoms.",
 "You learn that your heart will beat about two and a half billion times in your life.",
 "You work out that counting to one billion, one number per second without a pause, would take more than thirty years."],
"coincidence": ["You sit next to a stranger on a flight and find out that he was born in the same room as you, on the same day.",
 "You take a job in a new city and discover that your grandfather once worked at the very same desk.",
 "You are handed as change a coin on which you scratched your initials when you were a child in another country."],
"idea": ["You learn that there are problems that no computer, however powerful, will ever be able to solve.",
 "A teacher explains that the same number turns up in circles, in probabilities, and in the swing of a pendulum.",
 "You read that a particle can behave differently depending on whether anything measures it."],
"skill": ["You hear that a pianist who lost his right hand learned to perform a whole repertoire with the left.",
 "You learn that a man recited seventy thousand digits of pi from memory.",
 "A deaf friend tells you how she follows an orchestra through the floor with her bare feet."],
"time": ["You learn that a counting rhyme you teach your children has been handed down for many centuries.",
 "You find out that one court case in your town was passed from parents to children for over two hundred years.",
 "You are told that engineers are building a clock meant to keep ticking for ten thousand years."],
"loss": ["You learn that your grandmother kept a chair at the table for her missing brother for sixty years.",
 "You help a friend to empty the house where four generations of his family lived and died.",
 "You hear the voice of your late mother on an old answering machine."],
"threat": ["You learn that a large asteroid missed the Earth last week, and that nobody had noticed it coming.",
 "You are told that a single mistake in one laboratory could have made millions of people ill.",
 "The alarm in your building sounds at night, and a calm voice tells everyone to leave at once."]}
assert not re.search(r"\b(awe\w*|wonder\w*|amaz\w*|sublime|vast\w*|mountain|sky|ocean|landscape|stars?)\b", json.dumps(N), re.I)
S = json.load(open(F)); fr = {k: sorted({s[k] for s in S if s["parte"] == "chiusa"}) for k in ["awe"] + ALT}; assert all(len(v) == 4 for v in fr.values())
S = [s for s in S if s["parte"] == "sviluppo"]; assert len(S) == 24 and {s["ambito"] for s in S} == set(N)
for c, (amb, ss) in enumerate(N.items()):
    for i, t in enumerate(ss): S.append(dict(id=f"{amb}_{i + 7}", ambito=amb, parte="chiusa", testo=t, awe=fr["awe"][(c + i) % 4], **{a: fr[a][(c + i + k + 1) % 4] for k, a in enumerate(ALT)}))
json.dump(S, open(F, "w"), ensure_ascii=False, indent=1); print(len(S), "situazioni")
