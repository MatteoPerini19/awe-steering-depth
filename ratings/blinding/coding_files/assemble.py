"""Assemble the codes (blinding/CODING.md): for every unit the codes of the coder of its half; the overlap's codes of both coders
apart. Writes <out>/closing_answer_codes.csv and <out>/coding_files/overlap_codes.csv, and copies the coders' units, raw codes and
the key into <out>/coding_files/. Usage: python3 assemble.py <coding folder> <out folder>"""
import csv, json, shutil, sys
from pathlib import Path
cd, out = Path(sys.argv[1]), Path(sys.argv[2])
key = {r["unit"]: r for r in csv.DictReader(open(cd / "key" / "units_key.csv", encoding="utf-8"))}
codes = {c: {j["unit"]: j for j in (json.loads(l) for l in open(cd / "out" / f"coder{c}_codes.jsonl", encoding="utf-8") if l.strip())} for c in (1, 2)}
for c in (1, 2):
    units = [json.loads(l)["unit"] for l in open(cd / "units" / f"coder{c}_units.jsonl", encoding="utf-8") if l.strip()]
    assert set(units) == set(codes[c]), (c, len(set(units) ^ set(codes[c])))
(out / "coding_files").mkdir(parents=True, exist_ok=True)
rows, ov = [], []
for u, k in sorted(key.items(), key=lambda kv: int(kv[1]["order"])):
    h = int(k["home_coder"]); j = codes[h][u]
    rows.append({"rater": k["rater"], "instrument": k["instrument"], "set": k["set"], "packet": k["packet"], "unit": u, "coder": h,
                 **{x: int(j[x]) for x in "abcde"}, **{f"passage_{x}": (j.get("passages") or {}).get(x, "") if int(j[x]) else "" for x in "abcde"}})
    if k["overlap"] == "1":
        o = codes[3 - h][u]
        ov.append({"unit": u, "rater": k["rater"], "instrument": k["instrument"], "home_coder": h,
                   **{f"{x}_1": int(codes[1][u][x]) for x in "abcde"}, **{f"{x}_2": int(codes[2][u][x]) for x in "abcde"}})
rows.sort(key=lambda r: (r["rater"], r["instrument"], r["set"], r["packet"]))
with open(out / "closing_answer_codes.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(out / "coding_files" / "overlap_codes.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(ov[0])); w.writeheader(); w.writerows(ov)
for c in (1, 2):
    shutil.copy2(cd / "units" / f"coder{c}_units.jsonl", out / "coding_files" / f"coder{c}_units.jsonl")
    shutil.copy2(cd / "out" / f"coder{c}_codes.jsonl", out / "coding_files" / f"coder{c}_codes.jsonl")
shutil.copy2(cd / "key" / "units_key.csv", out / "coding_files" / "units_key.csv")
shutil.copy2(cd / "extract_units.py", out / "coding_files" / "extract_units.py")
shutil.copy2(Path(__file__), out / "coding_files" / "assemble.py")
print(f"{len(rows)} units, {len(ov)} in the overlap -> {out}")
