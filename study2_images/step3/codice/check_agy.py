"""Check every archived request of the Gemini raters (judging_gemini/*/raw) against the rule below.

A request is accepted if it holds only: the system text between <System Prompt> tags; one user message, made of the rating message that codice/rate.py
builds for that packet (byte for byte, between <USER_REQUEST> tags), the local time and the line naming the chosen model; the declaration of one tool,
manage_task, with the same text every time. The model must be the planned one, the answer the one kept, and no name of a person, of the project or of
the study may appear outside the rating message. A try refused for quota or lost to the network has no answer: it is counted apart.
Usage: python3 -B codice/check_agy.py --run | --diag"""
from __future__ import annotations

import collections
import importlib.util
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def load(name):
    s = importlib.util.spec_from_file_location(name, HERE / "codice" / f"{name}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


agy, base = load("rate_agy"), load("check_requests")
TAIL = (r"\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\nThe current local time is: \d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d\.\n</ADDITIONAL_METADATA>\n"
        r"<USER_SETTINGS_CHANGE>\nThe user changed setting `Model Selection` from None to %s\. No need to comment on this change if the user doesn't ask "
        r"about it\. If reporting what model you are, please use a human readable name instead of the exact string\.\n</USER_SETTINGS_CHANGE>")
TOOL = {"name": "manage_task",
        "description": "Manage the background tasks of this conversation: 'list' the running tasks, check a task's 'status' and recent log output, 'send_input' to a running task, or 'kill' one. Refer to tasks by the TaskId that 'list' reports; keep task references human-readable when talking to the user.",
        "schema": '{"$schema":"https://json-schema.org/draft/2020-12/schema","properties":{"Action":{"type":"string","enum":["list","kill","status","send_input"],"description":"\'list\' reports the running tasks; the other actions operate on the task named in TaskId."},"TaskId":{"type":"string","description":"Task to manage, as reported by \'list\'. Required for \'kill\', \'status\' and \'send_input\'."},"Input":{"type":"string","description":"Input to deliver to the task. Required for \'send_input\'."}},"additionalProperties":false,"type":"object","required":["Action"]}'}


def check(reqs: list, stream: dict, msg: str, rater: str) -> list[str]:
    R, errs = agy.RATERS[rater], []
    if len(reqs) != 1:
        return [f"{len(reqs)} generations recorded"]
    q = reqs[0]
    if q["system"] != f"<System Prompt>\n{agy.cli.SYSTEM}\n</System Prompt>":
        errs.append("system text differs")
    if [m["role"] for m in q["messages"]] != ["user", "assistant"]:
        errs.append(f"messages: {[m['role'] for m in q['messages']]}")
    else:
        u, head = q["messages"][0]["text"], f"<USER_REQUEST>\n{msg}"
        rest = u[len(head):]
        if not u.startswith(head) or not re.fullmatch(TAIL % re.escape(R["label"]), rest):
            errs.append("the user message is not the rating message with the declared additions")
        if base.NAMES.search(rest):
            errs.append("a name outside the rating message")
        if q["messages"][1]["text"].strip() != (stream["result"].get("response") or "").strip():
            errs.append("the recorded answer is not the answer kept")
    if q["tools"] != [TOOL]:
        errs.append(f"tools: {[t['name'] for t in q['tools']]}")
    if q["model"] != [R["served"]] or stream["init"].get("model") != R["model"] or stream["init"].get("agent") != "rater":
        errs.append(f"model or agent: {q['model']} {stream['init'].get('model')} {stream['init'].get('agent')}")
    if base.NAMES.search(q["system"] + json.dumps(q["tools"])):
        errs.append("a name in the system text or in the tool")
    return errs


def main():
    diag = sys.argv[1:] == ["--diag"]
    assert diag or sys.argv[1:] == ["--run"], __doc__
    files = sorted((HERE / "internal/diagnostics").glob("*_agy_*/call.try*.request.json") if diag else (HERE / "judging_gemini").glob("*/raw/*/*/*/*.try*.request.json"))
    n, bad, empty, accepted = 0, 0, collections.Counter(), set()
    for f in files:
        if diag:
            m = re.fullmatch(r"\d{8}_\d{6}_(\w+?)_agy_(d[\d.]+)_A_(r1|r234)_(packet_\d{3})", f.parent.name)
            rater, set_, inst, pid = m.groups()
        else:
            set_, _, inst, rater, _ = f.relative_to(HERE / "judging_gemini").parts[:5]
            pid = f.name.split(".")[0]
        stem = f.name.removesuffix(".request.json")
        stream, err = agy.read_stream(base.read_full(f.with_name(f"{stem}.stdout.jsonl"))), base.read_full(f.with_name(f"{stem}.stderr.txt"))
        if [k for _, k in stream["steps"]] != ["user_input", "agent_response"] or not stream["result"].get("response"):
            empty["quota" if agy.QUOTA.search(err + str(stream["result"].get("error"))) else "connection"] += 1
            continue
        n += 1
        errs = check(json.loads(base.read_full(f)), stream, base.message_for(set_, "A", pid, inst), rater)
        if errs:
            bad += 1
            print(f"FAIL {f.relative_to(HERE)}: {errs}")
        else:
            accepted.add((set_, inst, rater, re.sub(r"\.try\d+$", "", stem)))
    if not diag:
        for f in sorted((HERE / "judging_gemini").glob("*/results/*/*/A/*.json")):
            set_, _, inst, rater, _ = f.relative_to(HERE / "judging_gemini").parts[:5]
            if (set_, inst, rater, json.loads(base.read_full(f))["_call"]["raw_tag"]) not in accepted:
                bad += 1
                print(f"FAIL {f.relative_to(HERE)}: kept without an accepted request")
    print(f"{n} requests with an answer checked, {bad} failed; tries without an answer: {dict(empty) or 0}")
    sys.exit(1 if bad or not n else 0)


if __name__ == "__main__":
    main()
