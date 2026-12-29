"""05c. The words of depth, their opposites and the names of the emotions in the narratives from which the directions were computed, and the phrases in which the words
of depth occur in the replies. Writes results/words_in_narratives.json. Usage: python -B code/05c_words_in_narratives.py"""
import json, re
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parents[1]; ROOT = H.parent; REP = ROOT / "generation"
BANK = {"awe": "awe_v2", "joy": "joy", "amusement": "amusement", "curiosity": "interest_curiosity"}; tok = lambda t: re.findall(r"[A-Za-z][A-Za-z'’-]*", t)
deep, opp = re.compile(r"\b(deep(?:er|est|ly|en|ens|ened|ening|ness)?|depths?|profound(?:ly|er|est|ness)?|profundity)\b", re.I), re.compile(r"\b(shallow\w*|superficial\w*)\b", re.I)
name = {"awe": r"\baw(?:e|ed|estruck|e-struck|esome|e-inspiring)\b", "joy": r"\bjoy\w*", "amusement": r"\bamus\w*", "curiosity": r"\bcurio\w*"}; out = {"narratives": {}, "phrases": {}}
for e, b in BANK.items():
    src = ROOT / "materials/awe_bank/pairs.jsonl" if e == "awe" else next((REP / "materials").glob(f"*/{b}.jsonl")); T = [json.loads(l) for l in open(src)]
    part = json.load(open(REP / "configs/partitions_awe_v2.json"))["pair_partition"] if e == "awe" else {r["pair_id"]: r["split"] for r in T}; X = [r for r in T if part[r["pair_id"]] == "extraction"]
    out["narratives"][e] = {"pairs": len(X)} | {side: {"words": sum(len(tok(r[k])) for r in X), "depth": dict(Counter(x.lower() for r in X for x in deep.findall(r[k]))), "opposite": dict(Counter(x.lower() for r in X for x in opp.findall(r[k]))), "name": dict(Counter(x.lower() for r in X for x in re.findall(name[e], r[k], re.I)))} for side, k in (("emotional", "awe_text" if e == "awe" else "emotion_text"), ("ordinary", "neutral_text"))}
for m in ("qwen3_4b", "smollm3_3b"):
    R = [json.loads(l) for l in open(REP / f"models/{m}/generations/{m}__rep.jsonl")]
    for c in ("awe", "joy", "baseline"):
        C = Counter()
        for r in R:
            if r["cell_id"] != c: continue
            C.update(x.lower() for x in re.findall(r"\b(?:deep|deeper|deeply|profound|profoundly|depths?)[ -][A-Za-z]+", r["text"], re.I))
        out["phrases"][f"{m} {c}"] = C.most_common(16)
json.dump(out, open(H / "results/words_in_narratives.json", "w"), indent=1); print(json.dumps(out, indent=0)[:6000])
