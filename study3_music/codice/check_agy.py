"""Check of every archived request of the Gemini raters. Usage: python3 -B codice/check_agy.py --run [prova | prova375] | --synth"""
import json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).parent)); import check_requests as C; import rate_agy as G; import rate as R
LABEL = {"carbon": "Gemini Carbon (Medium)", "neon": "Gemini Neon (Medium)", "helium": "Gemini Helium (Medium)"}
SET = sys.argv[2] if len(sys.argv) > 2 else "prova"
if sys.argv[1] == "--run": J = [(f, f.name[:-11], f.parts[-3], C.message_for(SET, "A", f.name.split(".")[0], f.parts[-4])) for k in LABEL for f in sorted((R.HERE / f"judging/{SET}/raw").glob(f"*/{k}/A/*.prompt.txt"))]
else: J = [(f, "call", f.parent.name.split("_")[2], R.build_prompt("prova", f.parent.name.split("_")[-1], G.SYNTH)) for f in sorted((R.HERE / "internal/diagnostics").glob("*_agy_synth_*/prompt.txt"))]
bad = skipped = 0
for f, tag, k, msg in J:
    if not (f.parent / f"{tag}.stdout.jsonl").exists(): skipped += 1; print("call interrupted by the launcher, no answer:", f.name); continue
    e = [] if C.read_full(f) == msg else ["prompt"]; q = f.parent / f"{tag}.request.json"; text, m = G.parse(C.read_full(f.parent / f"{tag}.stdout.jsonl"))
    if m.get("status") != "SUCCESS" and not q.exists(): skipped += 1; print("no request recorded, call not successful:", f.name); continue
    r = json.loads(C.read_full(q)) if q.exists() else []
    if len(r) != 1: e.append(f"{len(r)} requests recorded")
    else:
        r = r[0]; n = LABEL[k]
        want = (r"<USER_REQUEST>\n" + re.escape(msg) + r"\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\nThe current local time is: [\dT:+-]+\.\n</ADDITIONAL_METADATA>\n<USER_SETTINGS_CHANGE>\nThe user changed setting `Model Selection` from None to "
                + re.escape(n) + r"\. No need to comment on this change if the user doesn't ask about it\. If reporting what model you are, please use a human readable name instead of the exact string\.\n</USER_SETTINGS_CHANGE>")
        if r["system"] != [f"<System Prompt>\n{R.SYSTEM}\n</System Prompt>"]: e.append("system")
        if not re.fullmatch(want, r["messages"][0]): e.append("message")
        if r["tools"] != ["manage_task"]: e.append(f"tools {r['tools']}")
        if r["model"] != [f"gemini-4-{k}"] or r["model_label"] != [n]: e.append(f"model {r['model']} {r['model_label']}")
    if m.get("init_model") != G.RATERS[k]["model"] or m.get("init_agent") != "rater" or m.get("num_turns") != 1 or set(m["steps"]) - {"user_input", "agent_response"}: e.append(f"stream {m}")
    if e: bad += 1; print("FAIL", f, e)
print(len(J), "calls checked,", bad, "failed,", skipped, "without a request"); sys.exit(1 if bad or not J else 0)
