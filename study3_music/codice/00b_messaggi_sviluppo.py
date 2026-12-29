"""Messages for choosing the reading point, the layer, and the strength: 12 development messages of Study 1 and 24 written for this purpose (four per domain), on situations different from the 180 messages of the study."""
import json, re
from pathlib import Path
P = Path(__file__).resolve().parents[1]; R = P.parent
N = dict(cognitive_epistemic=[
"I always read the last line of an email first, to find out what the person wants. A colleague says I miss half of what people tell me that way. I've done it for so long that I'm not sure how I'd stop.",
"I've bought the same brand of batteries all my life because my father said the others leak. I've never seen one leak, and I've never tried the others. Is that a silly reason to keep going?",
"My flatmate and I each think we do most of the cleaning. We kept a tally for two weeks, it came out nearly equal, and neither of us quite believed it. What do you make of that?",
"I find it easy to say 'I was wrong' to my students and almost impossible to say it to my wife, though the mistakes are usually just as small. Why would that be?"],
affective=[
"I was the last one to get a lift home from work in the snow yesterday, and everyone was kind about it. I still felt like a child forgotten at the school gate. It was only half an hour.",
"When a film ends badly for the character I like least, I feel sorry for him for days. The ones I root for are gone from my mind by the next morning. What's behind that?",
"I get irritated when people thank me too many times. A guest did it all weekend, and by Sunday I was short with her. She's coming again at Easter. How would you handle it?",
"My old phone died last week and I replaced it within the hour. The dead one is in a drawer, and I get uneasy every time I think of taking it to be recycled."],
motivational_evaluative=[
"I'll walk three miles to save a bus fare and then spend the same amount on a coffee without a thought. My husband teases me about it. Is there any sense in it?",
"I've wanted to learn to swim since I was a child. I live ten minutes from a pool, I've bought the costume and the goggles, and the bag has been by the door since March.",
"I was offered the desk by the window when someone left, and I said I'd rather stay next to the printer. Now a junior colleague has it and I keep looking over. Did I make a mistake?",
"When I cook for myself I eat standing at the counter. When anyone else is there I lay the table properly. Why don't I bother when it's only me?"],
relational=[
"My mother-in-law rearranges my kitchen cupboards every time she visits. She means to help, and I put everything back once she's gone. We've both been doing this for four years.",
"I notice that I tell my hairdresser things I haven't told my sister. She's a good listener, but so is my sister. What is that about?",
"My brother and I share a car. He always brings it back with the tank nearly empty, and I always fill it up without a word. He's leaving on a long trip on Saturday. What would you do?",
"A friend and I agreed to be honest about each other's cooking. I said her soup needed salt, and she hasn't had me round since. Should I bring it up?"],
identity_existential=[
"My handwriting has changed so much that the bank sent back a form because the signature didn't match. I've been practising the one I had ten years ago at the kitchen table.",
"I keep my grandfather's watch wound, although it runs eleven minutes slow and I never wear it. If I forget for a few days, I feel I've let something slip. What should I make of that?",
"At a school reunion everyone remembered me as the class clown. I haven't been that person in years, and I spent the whole evening trying to be him again. Is it worth going to the next one?",
"I've had the same job title for eleven years, while the work itself has changed completely. My niece asked what I do, and I described the job I had when I started."],
aesthetic=[
"I can't stand eating from a chipped plate, but I love my chipped teapot and would never replace it. My partner says I'm inconsistent. Is he right?",
"The hotel we stayed in last month was perfectly tasteful: beige, quiet, nothing out of place. I remember nothing about it. I still think about the awful carpet in the one before. Why would that stick?",
"I've been asked to choose the paint for the stairwell of our building. Twelve flats share it, and three people have already sent me photos of colors they hate. How would you go about it?",
"Now and then I record the sound of the street from my balcony on my phone. It's mostly scooters and a shutter going up. I never play the recordings for anyone."])
leggi = lambda f: [json.loads(x) for x in open(R / f) if x.strip()]
v2 = leggi("generation/instruments/depth_prompts_v2.jsonl"); v3 = leggi("generation/instruments/depth_prompts_v3.jsonl")
VIET = r"\b(awe\w*|wonder\w*|amaz\w*|astonish\w*|curio\w*|amus\w*|joy\w*|enjoy\w*|deep\w*|profound\w*|reflecti\w*|philosoph\w*|meaning\w*|insight\w*)\b"
out = [dict(prompt_id=r["prompt_id"], domain=r["domain"], origine="pilot, sviluppo", text=r["text"]) for r in v2 if r["split"] == "development"]
for d, t in N.items():
    assert len(t) == 4
    for i, x in enumerate(t, 1):
        assert 20 <= len(x.split()) <= 50 and not re.search(VIET, x.lower()), (len(x.split()), x); out.append(dict(prompt_id=f"MS_{d[:3].upper()}_{i:02d}", domain=d, origine="nuovo", text=x))
prova = {r["text"] for r in v2 if r["split"] == "final_evaluation"} | {r["text"] for r in v3}; assert len(prova) == 180 and len(out) == 36 and not prova & {r["text"] for r in out}
f = P / "materiali/messaggi_sviluppo.jsonl"; assert not f.exists(); f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out)); print(len(out), "messaggi")
