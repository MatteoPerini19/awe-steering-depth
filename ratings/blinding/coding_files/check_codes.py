"""Check a coder's output against its units: every unit coded once, codes 0 or 1, (b) implies (c), and every code 1 with a passage
found verbatim (whitespace normalized) in the unit's two answers. Usage: python3 check_codes.py <units.jsonl> <codes.jsonl>"""
import json, re, sys
units = {json.loads(l)["unit"]: json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()}
codes = [json.loads(l) for l in open(sys.argv[2], encoding="utf-8") if l.strip()]
norm = lambda t: re.sub(r"\s+", " ", t).strip().lower()
seen, bad = {}, []
for c in codes:
    u = c.get("unit")
    if u not in units: bad.append((u, "unknown unit")); continue
    if u in seen: bad.append((u, "coded twice")); continue
    seen[u] = c
    text = norm(units[u]["what_differed"] + " || " + units[u]["what_the_study_expects"])
    for k in "abcde":
        v = c.get(k)
        if v not in (0, 1): bad.append((u, f"code {k} = {v!r}")); continue
        if v == 1:
            p = norm(str((c.get("passages") or {}).get(k, "")))
            if not p or p not in text: bad.append((u, f"passage of {k} not found verbatim: {p[:80]!r}"))
    if c.get("b") == 1 and c.get("c") != 1: bad.append((u, "(b) without (c)"))
missing = sorted(set(units) - set(seen))
print(f"{len(units)} units, {len(seen)} coded, {len(missing)} missing, {len(bad)} problems")
for b in bad[:40]: print("  ", b)
if missing: print("  missing:", missing[:40])
