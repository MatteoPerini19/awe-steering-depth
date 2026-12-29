"""Check of every archived request to the OpenAI Responses API: exactly six fields, system text and message byte for byte, planned model and effort, no names outside the message.
Usage: python3 -B codice/check_api.py --run | --diag"""
import json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).parent)); import check_requests as C
H = C.HERE; MODEL = {"luna": "gpt-6-luna", "terra": "gpt-6.1-terra", "sol": "gpt-6.2-sol"}
if sys.argv[1] == "--run":
    J = [(f, f.parts[-6], f.name.split(".")[0], f.parts[-4], f.parts[-3]) for f in sorted((H / "judging").glob("*/raw_api/*/*/*/*.request.json"))]
else:
    J = []
    for f in sorted((H / "internal/diagnostics").glob("*_litellm_*/call.try*.request.json")):
        m = re.match(r"^\d{8}_\d{6}_(luna|terra|sol)_litellm_(\w+)_A_(r1|r234)_(packet_\d{3})$", f.parent.name); J.append((f, m[2], m[4], m[3], m[1]))
bad = 0
for f, s, p, i, r in J:
    b = json.loads(C.read_full(f)); msg = C.message_for(s, "A", p, i)
    want = {"model": MODEL[r], "input": msg, "instructions": C.cli.SYSTEM, "max_output_tokens": 64000, "reasoning": {"effort": "medium"}, "store": False}
    e = [k for k in sorted(set(want) | set(b)) if k not in want or k not in b or b[k] != want[k]] + sorted({h for t in C.strings(b) if t != msg for h in C.NAMES.findall(t)})
    if e: bad += 1; print("FAIL", f.relative_to(H), e)
print(len(J), "requests checked,", bad, "failed"); sys.exit(1 if bad or not J else 0)
