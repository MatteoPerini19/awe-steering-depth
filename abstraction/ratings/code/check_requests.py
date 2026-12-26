"""Check archived request bodies against the acceptance rule of PLAN.md (section 3).

A request of a Claude rater is accepted if it carries only the system text, the rating message and what Claude Code adds (its
two system lines, the environment block and the account line), no tools, and no name of a person, of the project or of the study,
and no path that contains one. A request of an OpenAI rater (PLAN.md, section 3.2) is accepted if its body holds
only model, instructions, input, reasoning, store and max_output_tokens: the rater's model and setting, the system text, the
rating message, store false and the output limit 64000, and no such name or path anywhere else. The rating message must be byte for byte the message that code/rate.py builds for that packet and
instrument. In the shared archives the account line holds the placeholder [ACCOUNT_EMAIL] in the place of the address
(code/redact_archives.py); the check accepts either.

Usage:  python3 -B code/check_requests.py <request.json> <set> <pass> <packet_id> <instrument> [...]   (one check)
        python3 -B code/check_requests.py --run                   (every archived request of the run)
        python3 -B code/check_requests.py --diag                  (every request of the test calls in internal/diagnostics/)
Prints one line per request; exits 1 if any request fails.
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("rate_claude_launcher", HERE / "code" / "rate.py")
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)
PACKETS = HERE / "judging"
NAMES = re.compile(r"matteo|perini|awe[_ ]chamber|shared[_ ]awe|preregist|radboud|obsidian|codex_base|/users/(?!shared/rs_)|"
                   r"library/mobile|prereg_depth|depth_ratings|fable|dialogue[_ ]study|steer|signflip|qwen3[_-]4b|smollm3|"
                   r"abstraction_20|poster|ilievski|bolognesi", re.I)
ACCOUNT_LINE = re.compile(r"^<system-reminder>\nAs you answer the user's questions, you can use the following context:\n# userEmail\n"
                          r"The user's email address is (?:[^\s]+@[^\s]+|\[ACCOUNT_EMAIL\])\. Use this email address only to identify the user")
CLAUDE_SYSTEM_LINES = (re.compile(r"^x-anthropic-billing-header: cc_version=[\d.]+\.\w+; cc_entrypoint=sdk-cli; cch=\w+; cc_prompt_id=[0-9a-f-]+; "
                                  r"cc_turn_origin=sdk; cc_prompt_index=\d+; cc_turn_index=\d+;$"),
                       re.compile(r"^You are a Claude agent, built on Anthropic's Claude Agent SDK\.$"))
ENV_BLOCK = re.compile(r"^# Environment\nYou have been invoked in the following environment: \n - Primary working directory: /Users/Shared/rs_20261202/w\n")


def read_full(path: Path, tries: int = 20) -> str:
    """The file's text, read again until it has as many bytes as the file's size (a file of a synced folder can be cloud-only,
    and its first read can return nothing; where `brctl` exists, the download is asked for before each new read)."""
    size = path.stat().st_size
    for k in range(tries):
        data = path.read_bytes()
        if len(data) == size:
            return data.decode("utf-8")
        if shutil.which("brctl"):
            subprocess.run(["brctl", "download", str(path)], capture_output=True)
        time.sleep(1 + k)
    raise RuntimeError(f"{path} could not be read in full ({size} bytes)")


def message_for(set_: str, ps: str, packet_id: str, inst: str) -> str:
    packet = json.loads(read_full(PACKETS / set_ / "packets" / ps / f"{packet_id}.json"))
    return cli.build_prompt(inst, packet)


def texts(content) -> list[str]:
    if isinstance(content, str):
        return [content]
    return [c.get("text", "") for c in content if isinstance(c, dict)]


def check_claude(body: dict, msg: str) -> list[str]:
    errs = []
    sys_blocks = [b.get("text", "") for b in body.get("system", [])]
    if len(sys_blocks) != 3 or sys_blocks[-1] != cli.SYSTEM or not all(p.match(t) for p, t in zip(CLAUDE_SYSTEM_LINES, sys_blocks[:2])):
        errs.append(f"system blocks are not [billing line, Agent SDK line, the run's system text]: {[t[:60] for t in sys_blocks]}")
    found_msg = False
    for m in body.get("messages", []):
        for t in texts(m.get("content", [])):
            if t == msg:
                found_msg = True
            elif m["role"] == "user" and ACCOUNT_LINE.match(t):
                continue
            elif m["role"] == "system" and ENV_BLOCK.match(t):
                rest = NAMES.findall(t)
                if rest:
                    errs.append(f"environment block holds {rest}")
            else:
                errs.append(f"unexpected {m['role']} block: {t[:80]!r}")
    if not found_msg:
        errs.append("the rating message is not in the request, byte for byte")
    if body.get("tools"):
        errs.append("tools are declared")
    return errs


API_MODEL = {"luna": "gpt-6-luna", "terra": "gpt-6.1-terra", "sol": "gpt-6.2-sol"}


def check_api(body: dict, msg: str, rater: str) -> list[str]:
    """A request of an OpenAI rater through the Responses API (code/rate_api.py)."""
    errs = []
    allowed = {"model", "input", "instructions", "max_output_tokens", "reasoning", "store"}
    if set(body) != allowed:
        errs.append(f"fields are not {sorted(allowed)}: {sorted(body)}")
    if body.get("model") != API_MODEL.get(rater):
        errs.append(f"model {body.get('model')!r} is not the rater's {API_MODEL.get(rater)!r}")
    if body.get("input") != msg:
        errs.append("input is not the rating message, byte for byte")
    if body.get("instructions") != cli.SYSTEM:
        errs.append("instructions are not the run's system text")
    if body.get("reasoning") != {"effort": "high"} or body.get("store") is not False or body.get("max_output_tokens") != 64000:
        errs.append(f"reasoning, store or output limit differ from the plan: {body.get('reasoning')}, {body.get('store')}, {body.get('max_output_tokens')}")
    return errs


def strings(obj):
    """Every key and string value of a JSON object."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)
    elif isinstance(obj, str):
        yield obj


def check(path: Path, set_: str, ps: str, packet_id: str, inst: str, rater: str = "") -> list[str]:
    body = json.loads(read_full(path))
    msg = message_for(set_, ps, packet_id, inst)
    if "system" in body and "messages" in body:
        errs = check_claude(body, msg)
    elif rater in API_MODEL and "input" in body:
        errs = check_api(body, msg, rater)
    else:
        errs = [f"unknown request format: {sorted(body)}"]
    # names and paths, everywhere except in the rating message itself and in Claude Code's account line
    hits = sorted({h.lower() for t in strings(body) if t != msg and not ACCOUNT_LINE.match(t) for h in NAMES.findall(t)})
    if hits:
        errs.append(f"names or paths outside the message and the account line: {hits}")
    return errs


def run_requests():
    """Every archived request of the run, with set, pass, packet and instrument."""
    for f in sorted((HERE / "judging").glob("*/raw/*/*/*/*.bodies/*.request.json")):
        set_, _, inst, rater, ps = f.relative_to(HERE / "judging").parts[:5]
        yield f, set_, ps, f.parent.name.split(".")[0], inst, rater
    for f in sorted((HERE / "judging").glob("*/raw_api/*/*/*/*.request.json")):
        set_, _, inst, rater, ps = f.relative_to(HERE / "judging").parts[:5]
        yield f, set_, ps, f.name.split(".")[0], inst, rater


def diag_requests():
    """Every request of the test calls: internal/diagnostics/<time>_<rater>_<set>_<inst>_<packet>/call.bodies/."""
    for f in sorted((HERE / "internal" / "diagnostics").glob("*/call.bodies/*.request.json")):
        m = re.match(r"^\d{8}_\d{6}_(\w+?)_(rep_\w+?)_(a1|a2345)_(packet_\d{3})$", f.parent.parent.name)
        yield f, m.group(2), "A", m.group(4), m.group(3), m.group(1)
    for f in sorted((HERE / "internal" / "diagnostics").glob("*_litellm_*/call.try*.request.json")):
        m = re.match(r"^\d{8}_\d{6}_(\w+?)_litellm_(rep_\w+?)_(a1|a2345)_(packet_\d{3})$", f.parent.name)
        yield f, m.group(2), "A", m.group(4), m.group(3), m.group(1)


def main():
    bad = 0
    if sys.argv[1:2] in (["--run"], ["--diag"]):
        n = 0
        for f, set_, ps, pid, inst, rater in (run_requests() if sys.argv[1] == "--run" else diag_requests()):
            n += 1
            errs = check(f, set_, ps, pid, inst, rater)
            if errs:
                bad += 1
                print(f"FAIL {f.relative_to(HERE)}: {errs}")
        print(f"{n} requests checked, {bad} failed")
    else:
        args = sys.argv[1:]
        for i in range(0, len(args), 5):
            f, set_, ps, pid, inst = args[i:i + 5]
            errs = check(Path(f), set_, ps, pid, inst)
            bad += bool(errs)
            print(("PASS " if not errs else "FAIL ") + f + ("" if not errs else f": {errs}"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
