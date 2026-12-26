"""Units for the coding of the closing answers (blinding/CODING.md): the two closing answers of every packet-call of the steered
models, for the raters given, with nothing else. Random identifiers, a random order, two halves and a 10% overlap (fixed seed).
Writes, in <outdir>: coder1_units.jsonl and coder2_units.jsonl (what each coder sees), and, apart, <keydir>/units_key.csv (unit ->
rater, instrument, set, packet; never shown to a coder). Usage: python3 extract_units.py <package> <outdir> <keydir> <rater> ..."""
import csv, json, random, sys
from pathlib import Path
pkg, outd, keyd = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); raters = sys.argv[4:]
outd.mkdir(parents=True, exist_ok=False); keyd.mkdir(parents=True, exist_ok=True)
def read_full(f):
    d = f.read_bytes(); assert len(d) == f.stat().st_size, f; return d.decode("utf-8")
units = []
for r in raters:
    for inst in ("r1", "r234"):
        for s in ("rep_qwen3_4b", "rep_smollm3_3b"):
            files = sorted((pkg / "judging" / s / "results" / inst / r / "A").glob("packet_[0-9][0-9].json"))
            assert len(files) == 20, (r, inst, s, len(files))
            for f in files:
                j = json.loads(read_full(f))
                units.append({"rater": r, "instrument": inst, "set": s, "packet": f.stem,
                              "what_differed": str(j.get("what_differed_between_replies", "")).strip(), "what_the_study_expects": str(j.get("what_the_study_expects", "")).strip()})
rng = random.Random(20261128)
ids = set()
for u in units:
    while True:
        k = "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
        if k not in ids: ids.add(k); u["unit"] = k; break
order = list(range(len(units))); rng.shuffle(order)
half = len(order) // 2
home = {i: (1 if pos < half else 2) for pos, i in enumerate(order)}
overlap = set(rng.sample(order, round(0.10 * len(order))))
for c in (1, 2):
    mine = [i for i in order if home[i] == c] + [i for i in order if home[i] != c and i in overlap]
    rng.shuffle(mine)
    with open(outd / f"coder{c}_units.jsonl", "w", encoding="utf-8") as h:
        for i in mine:
            h.write(json.dumps({"unit": units[i]["unit"], "what_differed": units[i]["what_differed"], "what_the_study_expects": units[i]["what_the_study_expects"]}, ensure_ascii=False) + "\n")
with open(keyd / "units_key.csv", "w", newline="", encoding="utf-8") as h:
    w = csv.writer(h); w.writerow(["unit", "rater", "instrument", "set", "packet", "home_coder", "overlap", "order"])
    for pos, i in enumerate(order):
        u = units[i]; w.writerow([u["unit"], u["rater"], u["instrument"], u["set"], u["packet"], home[i], int(i in overlap), pos + 1])
print(f"{len(units)} units from {len(raters)} raters; coder 1: {sum(1 for i in order if home[i] == 1)} + overlap {sum(1 for i in overlap if home[i] == 2)}; "
      f"coder 2: {sum(1 for i in order if home[i] == 2)} + overlap {sum(1 for i in overlap if home[i] == 1)}; overlap {len(overlap)}")
