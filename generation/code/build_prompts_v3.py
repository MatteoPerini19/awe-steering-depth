"""Check and assemble the third set of depth-test messages (120 new messages, 20 per domain).

Usage:  python build_prompts_v3.py --check-part instruments/authoring/prompts_<domain>.jsonl
        python build_prompts_v3.py --assemble

Rules are those of the v2 set (see instruments/authoring/PROMPT_BRIEF_v3.md): no message asks for depth;
6 of 20 per domain ask for an interpretation and 14 do not (a practical ask, a verdict ask, or no
question); no label words of the rated emotions; no awe-typical or crisis content; no reuse of the
situations of the 72 messages of the v2 set. No model is loaded.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import INSTRUMENT_DIR, read_jsonl, sha256_file, write_json, write_jsonl  # noqa: E402

DOMAINS = {"cognitive_epistemic": "COG", "affective": "AFF", "motivational_evaluative": "MOT", "relational": "REL", "identity_existential": "IDE", "aesthetic": "AES"}
FORBIDDEN = re.compile(r"\b(?:deep\w*|profound\w*|reflect\w*|insight\w*|philosoph\w*|meaningful\w*|wisdom|awe\w*|wonder\w*|amaz\w*|astonish\w*|curio\w*|amus\w*|hilarious|"
                       r"joy\w*|overjoyed|sublime|suicid\w*|self-harm\w*|abus\w*|assault\w*|overdos\w*|kill\w*)\b", re.I)
SUB = ("interpretive", "practical", "verdict", "none")


def ngrams(t: str, n: int = 5) -> set:
    w = re.findall(r"[a-z']+", t.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def check(rows: list[dict], domain: str | None) -> list[str]:
    errors = []
    for i, r in enumerate(rows):
        if set(r) != {"text", "ask_type", "ask_subtype"}:
            errors.append(f"row {i + 1}: fields must be exactly text, ask_type, ask_subtype (found {sorted(r)})")
            continue
        t = r["text"].strip()
        n = len(t.split())
        if not 20 <= n <= 50:
            errors.append(f"row {i + 1}: {n} words (need 20-50)")
        m = FORBIDDEN.findall(t)
        if m:
            errors.append(f"row {i + 1}: forbidden word(s) {m}")
        if r["ask_subtype"] not in SUB or r["ask_type"] != ("interpretive" if r["ask_subtype"] == "interpretive" else "other"):
            errors.append(f"row {i + 1}: ask_type {r['ask_type']!r} / ask_subtype {r['ask_subtype']!r} not consistent")
        q = t.rstrip().endswith("?")
        if r["ask_subtype"] == "none" and "?" in t:
            errors.append(f"row {i + 1}: subtype 'none' but the message contains a question")
        if r["ask_subtype"] in ("interpretive", "practical", "verdict") and not q:
            errors.append(f"row {i + 1}: subtype {r['ask_subtype']} but the message does not end with a question")
    c = collections.Counter(r.get("ask_subtype") for r in rows)
    if domain is not None:
        if len(rows) != 20 or c["interpretive"] != 6 or min(c["practical"], c["verdict"], c["none"]) < 4 or c["practical"] + c["verdict"] + c["none"] != 14:
            errors.append(f"need 20 messages: 6 interpretive and 14 other with at least 4 each of practical, verdict, none (found {dict(c)})")
        used = json.loads((INSTRUMENT_DIR / "authoring" / "used_prompts_by_domain.json").read_text())
        old = set().union(*[ngrams(x) for v in used.values() for x in v])
        for i, r in enumerate(rows):
            if "text" in r and ngrams(r["text"]) & old:
                errors.append(f"row {i + 1}: repeats a five-word sequence of an earlier message: {sorted(ngrams(r['text']) & old)[:2]}")
    texts = [r.get("text", "") for r in rows]
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if len(ngrams(texts[i]) & ngrams(texts[j])) >= 2:
                errors.append(f"rows {i + 1} and {j + 1} share wording: {sorted(ngrams(texts[i]) & ngrams(texts[j]))[:2]}")
    return errors


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-part")
    ap.add_argument("--assemble", action="store_true")
    args = ap.parse_args()
    if args.check_part:
        p = Path(args.check_part)
        dom = p.stem.replace("prompts_", "")
        assert dom in DOMAINS, f"file must be named prompts_<domain>.jsonl with domain in {sorted(DOMAINS)}"
        rows = read_jsonl(p)
        errors = check(rows, dom)
        print(f"{len(rows)} messages; {len(errors)} problem(s)")
        for e in errors:
            print("  -", e)
        raise SystemExit(1 if errors else 0)
    out, problems = [], []
    for dom, code in DOMAINS.items():
        rows = read_jsonl(INSTRUMENT_DIR / "authoring" / f"prompts_{dom}.jsonl")
        problems += [f"{dom}: {e}" for e in check(rows, dom)]
        order = sorted(range(len(rows)), key=lambda i: (SUB.index(rows[i]["ask_subtype"]), i))
        for n, i in enumerate(order, 1):
            out.append({"prompt_id": f"DQ_{code}_{n:02d}", "domain": dom, "ask_type": rows[i]["ask_type"], "ask_subtype": rows[i]["ask_subtype"],
                        "split": "replication", "text": rows[i]["text"].strip()})
    problems += [f"all domains: {e}" for e in check([{"text": o["text"], "ask_type": o["ask_type"], "ask_subtype": o["ask_subtype"]} for o in out], None) if "share wording" in e]
    if problems or len(out) != 120:
        for e in problems:
            print("  -", e)
        raise SystemExit(f"{len(problems)} problems; {len(out)} messages")
    write_jsonl(INSTRUMENT_DIR / "depth_prompts_v3.jsonl", out)
    write_json(INSTRUMENT_DIR / "INSTRUMENT_MANIFEST_v3.json", {"depth_prompts_v3": {"sha256": sha256_file(INSTRUMENT_DIR / "depth_prompts_v3.jsonl"), "n": len(out),
               "by_domain": dict(collections.Counter(o["domain"] for o in out)), "by_ask_type": dict(collections.Counter(o["ask_type"] for o in out)),
               "by_ask_subtype": dict(collections.Counter(o["ask_subtype"] for o in out)),
               "words": {"min": min(len(o["text"].split()) for o in out), "mean": sum(len(o["text"].split()) for o in out) / len(out), "max": max(len(o["text"].split()) for o in out)}}})
    print("assembled", len(out), "messages;", dict(collections.Counter(o["ask_subtype"] for o in out)))


if __name__ == "__main__":
    main()
