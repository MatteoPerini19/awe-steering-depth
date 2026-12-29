"""01. Word universe and word sets, fixed by external rules. Writes data/words.csv and data/word_sets.json. No model is read except the two tokenizers.

Universe: the single English words of Brysbaert et al. (2014) that the tokenizer of a model writes as one token (with the space before the word).
Sets (each word with all the forms that WordNet 3.0 derives from it and that keep its root):
  depth       the words by which the rating instrument names the construct: depth, profundity, deep, profound
  shallow     the words by which it names the opposite pole: shallowness, superficiality, shallow, superficial
  awe, joy, amusement, curiosity    the name of each emotion
  intensifier adverbs in -ly whose WordNet gloss calls them intensifiers or says "to a great/high/extreme degree or extent"
  large       WordNet adjectives similar to "large" (first sense)
Usage: python -B 01_words.py"""
import csv, json, re, sys
from pathlib import Path
from transformers import AutoTokenizer
H = Path(__file__).resolve().parents[1]; ROOT = H.parent; WN = H / "data/wordnet_3.0"
POS = {"n": "noun", "v": "verb", "a": "adj", "r": "adv"}

def synsets(pos):
    out = {}
    for l in open(WN / f"data.{POS[pos]}", encoding="utf-8"):
        if l.startswith("  "): continue
        a, gloss = l.split("|", 1); f = a.split(); n = int(f[3], 16)
        words = [re.sub(r"\(.*\)$", "", f[4 + 2 * i]).replace("_", " ").lower() for i in range(n)]; p = 4 + 2 * n; m = int(f[p])
        ptr = [tuple(f[p + 1 + 4 * i: p + 5 + 4 * i]) for i in range(m)]          # symbol, offset, pos, source/target
        out[int(f[0])] = {"words": words, "ptr": ptr, "gloss": gloss.strip()}
    return out
SYN = {p: synsets(p) for p in POS}

def family(seeds, root):
    """Forms linked to the seeds by the derivational relation, or adverbs formed on them, that keep the root."""
    fam, new = set(seeds), set(seeds)
    while new:
        add = set()
        for p, S in SYN.items():
            for s in S.values():
                for sym, off, q, st in s["ptr"]:
                    if sym not in ("+", "\\") or st == "0000": continue
                    q = "a" if q == "s" else q; a, b = s["words"][int(st[:2], 16) - 1], SYN[q][int(off)]["words"][int(st[2:], 16) - 1]
                    for x, y in ((a, b), (b, a)):
                        if x in new and y not in fam and re.match(root, y) and " " not in y and "-" not in y: add.add(y)
        fam |= add; new = add
    return sorted(fam)

SETS = {"depth": family(["depth", "profundity", "deep", "profound"], r"deep|dept|profou?nd"),
        "shallow": family(["shallowness", "superficiality", "shallow", "superficial"], r"shallow|superficial"),
        "awe": family(["awe"], r"awe"), "joy": family(["joy"], r"joy"), "amusement": family(["amusement"], r"amus"), "curiosity": family(["curiosity", "curious"], r"curio")}
deg = re.compile(r"intensif|to an? (?:\w+ )?(?:great|high|extreme|exceptional|remarkable|surprising|extraordinary|unusual|immoderate)\w*(?: \w+)? (?:degree|extent)", re.I)
SETS["intensifier"] = sorted({w for s in SYN["r"].values() if deg.search(s["gloss"]) for w in s["words"] if " " not in w and "-" not in w and w.endswith("ly")} - set(SETS["depth"]))
head = next(o for o, s in SYN["a"].items() if s["words"][0] == "large" and "above average in size or number" in s["gloss"])
SETS["large"] = sorted(({w for sym, off, q, st in SYN["a"][head]["ptr"] if sym == "&" for w in SYN["a"][int(off)]["words"] if " " not in w and "-" not in w} | {"large", "big"}) - set(SETS["depth"]))

if __name__ == "__main__":
    B = {r["Word"].lower(): r for r in csv.DictReader(open(H / "data/norms/Concreteness_ratings_Brysbaert_et_al_BRM.txt", encoding="utf-8"), delimiter="\t") if r["Bigram"] == "0" and re.fullmatch(r"[a-z]+", r["Word"].lower())}
    TOK = {"qwen": json.load(open(ROOT / "generation/models/qwen3_4b/model_manifest.json"))["local_path"], "smol": json.load(open(ROOT / "generation/models/smollm3_3b/model_manifest.json"))["local_path"]}
    ID = {}
    for m, p in TOK.items():
        t = AutoTokenizer.from_pretrained(p); enc = t([" " + w for w in B], add_special_tokens=False)["input_ids"]; ID[m] = {w: e[0] for w, e in zip(B, enc) if len(e) == 1}
    of = {}
    for s, ws in SETS.items():
        for w in ws: of.setdefault(w, []).append(s)
    with open(H / "data/words.csv", "w", newline="") as f:
        o = csv.writer(f); o.writerow(["word", "qwen_id", "smol_id", "sets", "concreteness", "subtlex", "pos"])
        for w, r in sorted(B.items()):
            if w in ID["qwen"] or w in ID["smol"]: o.writerow([w, ID["qwen"].get(w, ""), ID["smol"].get(w, ""), "|".join(of.get(w, [])), r["Conc.M"], r["SUBTLEX"], r["Dom_Pos"]])
    json.dump({s: {"rule": ws, "in_universe": {m: [w for w in ws if w in ID[m]] for m in ID}} for s, ws in SETS.items()}, open(H / "data/word_sets.json", "w"), indent=1)
    print({m: len(v) for m, v in ID.items()}, "of", len(B))
    for s, ws in SETS.items(): print(f"\n{s} ({len(ws)}):", ws); [print("  ", m, len([w for w in ws if w in ID[m]]), [w for w in ws if w in ID[m]]) for m in ID]
