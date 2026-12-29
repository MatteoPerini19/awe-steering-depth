"""How well each of the nine raters tells the 36 deep test replies from the 36 shallow ones (area under the curve), on each rating.
Reads the raters' answers in judging/d0 and judging_gemini/d0 and the key in judging/d0/key. Writes controlli/test_replies_auc.json.
Usage: python3 -B step3/codice/test_replies_auc.py"""
import json
from pathlib import Path

H = Path(__file__).resolve().parents[1]
key = {x["code"]: x["content"] for x in json.loads((H / "judging/d0/key/key_A.json").read_text(encoding="utf-8"))}
scores = {}
for folder in ("judging", "judging_gemini"):
    for f in sorted((H / folder / "d0/results").glob("*/*/A/*.json")):
        rater = f.parts[-3]
        for x in json.loads(f.read_text(encoding="utf-8"))["ratings"]:
            for rating, v in x.items():
                if rating != "code":
                    scores.setdefault((rater, rating), {"deep": [], "shallow": []})[key[x["code"]]].append(v)
out = {}
for (rater, rating), v in sorted(scores.items()):
    assert len(v["deep"]) == len(v["shallow"]) == 36, (rater, rating)
    wins = sum((a > b) + 0.5 * (a == b) for a in v["deep"] for b in v["shallow"])
    out.setdefault(rater, {})[rating] = round(wins / 36 ** 2, 3)
(H / "controlli").mkdir(exist_ok=True)
(H / "controlli/test_replies_auc.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
for rater, x in out.items():
    print(rater, x)
print("lowest value:", min(v for x in out.values() for v in x.values()))
