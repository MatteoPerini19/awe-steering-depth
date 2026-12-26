"""Check archived request bodies against the acceptance rule of PLAN.md (section 5).

A request is accepted if it carries only the run's system text, the rating message and what the route adds (listed in
PLAN.md: for Claude Code, its system lines, the environment block and the account line; for the API raters, nothing but the
call's settings, among them the Flex service tier of Carbon), and no name of a person, of the project or of the study, and no
path that contains one. The rating message must be byte for byte the message that code/rate.py builds for that packet and
instrument. In the shared archives the account line holds the placeholder [ACCOUNT_EMAIL] in the place of the address
(code/redact_archives.py); the check accepts either.

Usage:  python3 code/check_requests.py <request.json> <set> <pass> <packet_id> <instrument> [<request.json> ...]   (one check)
        python3 code/check_requests.py --run                 (every archived request of the run, Claude and API)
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
PACKETS = HERE.parent / "packets"
NAMES = re.compile(r"matteo|perini|awe[_ ]chamber|shared awe|preregist|radboud|obsidian|codex_base|/users/(?!shared/rs_)|"
                   r"library/mobile|prereg_depth|depth_ratings|fable", re.I)
ACCOUNT_LINE = re.compile(r"^<system-reminder>\nAs you answer the user's questions, you can use the following context:\n# userEmail\n"
                          r"The user's email address is (?:[^\s]+@[^\s]+|\[ACCOUNT_EMAIL\])\. Use this email address only to identify the user")
CLAUDE_SYSTEM_LINES = (re.compile(r"^x-anthropic-billing-header: cc_version=[\d.]+\.\w+; cc_entrypoint=sdk-cli; cch=\w+; cc_prompt_id=[0-9a-f-]+; "
                                  r"cc_turn_origin=sdk; cc_prompt_index=\d+; cc_turn_index=\d+;$"),
                       re.compile(r"^You are a Claude agent, built on Anthropic's Claude Agent SDK\.$"))
ENV_BLOCK = re.compile(r"^# Environment\nYou have been invoked in the following environment: \n - Primary working directory: /Users/Shared/rs_20261118/w\n")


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


def check_api(body: dict, msg: str) -> list[str]:
    errs = []
    if "system_instruction" in body or "generation_config" in body:       # Gemini Interactions API
        allowed = {"model", "input", "system_instruction", "store", "generation_config"}
        fields = set(body) - {"service_tier"} if body.get("service_tier") == "flex" else set(body)
        if fields != allowed:
            errs.append(f"fields are not {sorted(allowed)}, with service_tier flex or without it: {sorted(body)}")
        if body.get("input") != msg:
            errs.append("input is not the rating message, byte for byte")
        if body.get("system_instruction") != cli.SYSTEM:
            errs.append("system_instruction is not the run's system text")
        if body.get("store") is not False:
            errs.append("store is not false")
        gc = body.get("generation_config") or {}
        if set(gc) != {"thinking_level", "max_output_tokens"}:
            errs.append(f"generation_config holds more or less than the reasoning setting and the output limit: {sorted(gc)}")
    elif "input" in body:                                                  # OpenAI Responses API
        allowed = {"model", "input", "instructions", "max_output_tokens", "reasoning", "store"}
        if set(body) - allowed:
            errs.append(f"fields other than {sorted(allowed)}: {sorted(set(body) - allowed)}")
        if body.get("input") != msg:
            errs.append("input is not the rating message, byte for byte")
        if body.get("instructions") != cli.SYSTEM:
            errs.append("instructions are not the run's system text")
    else:
        errs.append(f"unknown request format: {sorted(body)}")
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


def check(path: Path, set_: str, ps: str, packet_id: str, inst: str) -> list[str]:
    body = json.loads(read_full(path))
    msg = message_for(set_, ps, packet_id, inst)
    errs = check_claude(body, msg) if "system" in body and "messages" in body else check_api(body, msg)
    # names and paths, everywhere except in the rating message itself and in Claude Code's account line
    hits = sorted({h.lower() for t in strings(body) if t != msg and not ACCOUNT_LINE.match(t) for h in NAMES.findall(t)})
    if hits:
        errs.append(f"names or paths outside the message and the account line: {hits}")
    return errs


def run_requests():
    """Every archived request of the run: Claude Code bodies and API bodies, with set, pass, packet and instrument."""
    for f in sorted((HERE / "judging").glob("*/raw/*/*/*/*.bodies/*.request.json")):
        set_, _, inst, rater, ps = f.relative_to(HERE / "judging").parts[:5]
        yield f, set_, ps, f.parent.name.split(".")[0], inst, rater
    for f in sorted((HERE / "judging").glob("*/raw_api/*/*/*/*.request.json")):
        set_, _, inst, rater, ps = f.relative_to(HERE / "judging").parts[:5]
        yield f, set_, ps, f.name.split(".")[0], inst, rater


def main():
    bad = 0
    if sys.argv[1:2] == ["--run"]:
        n = 0
        for f, set_, ps, pid, inst, rater in run_requests():
            n += 1
            errs = check(f, set_, ps, pid, inst)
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
