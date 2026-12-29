"""Launcher of the Gemini raters, through Antigravity (agy -p), on the subscription. Message, validation, attempts and result files are those of
rate.py, imported; only the call is replaced.

Each call is a new process, started in a neutral folder that holds only the agent file (system text, no tools, no default components).
The request as the program composed it is read from the program's own record of the conversation and archived (<tag>.tryT.request.json).
Quota refusals stop the rater, which waits and resumes; connection failures are tried again (up to 8 times). Neither counts as an attempt.
Results and archives go to judging_gemini/.
Usage: python3 -B codice/rate_agy.py --sets d0 --inst r1 --diag
       python3 -B codice/rate_agy.py --sets d0.25 --inst r1 r234 [--raters carbon neon helium] [--workers 10]"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("rate", HERE / "codice" / "rate.py")
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

NEUTRAL = cli.NEUTRAL
AG = NEUTRAL / "ag"
AGY = Path.home() / ".local" / "bin" / "agy"
AGY_FROZEN = "1.6.4"
APP = Path.home() / ".gemini" / "antigravity-cli"
SLOTS = Path.home() / ".cache" / "agy_call_slots"               # shared by every study that calls agy on this computer
MAX_CALLS = 10
TRIES = 8
RATERS = {
    "carbon": {"kind": "agy", "model": "gemini-4-carbon-medium", "effort": "medium", "served": "gemini-4-carbon", "label": "Gemini Carbon (Medium)"},
    "neon": {"kind": "agy", "model": "gemini-4-neon-medium", "effort": "medium", "served": "gemini-4-neon", "label": "Gemini Neon (Medium)"},
    "helium": {"kind": "agy", "model": "gemini-helium-medium", "effort": "medium", "served": "gemini-4-helium", "label": "Gemini Helium (Medium)"},
}
AGENT = """---
name: rater
description: Careful text rater returning JSON only
mainAgent: true
subagent: false
excludeDefaultComponents: true
inheritMcp: false
commandExecutionPolicy: "off"
tools: []
rules: []
skills: []
---
""" + cli.SYSTEM + "\n"
QUOTA = re.compile(r"RESOURCE_EXHAUSTED|quota reached|quota exceeded", re.I)
cli.RATERS = RATERS
cli.OUT = HERE / "judging_gemini"
cli.LEDGER = HERE / "logs" / "agy_ledger.jsonl"


# --- the program's own record of a conversation (SQLite, protobuf without its schema)

def _varint(b, i):
    x = s = 0
    while True:
        c = b[i]
        i += 1
        x |= (c & 127) << s
        s += 7
        if not c & 128:
            return x, i


def fields(b: bytes) -> list:
    """[(field number, value)] of a protobuf message; a value is an int or bytes."""
    i, out = 0, []
    while i < len(b):
        k, i = _varint(b, i)
        w = k & 7
        if w == 0:
            v, i = _varint(b, i)
        elif w in (1, 5):
            n = 8 if w == 1 else 4
            v, i = b[i:i + n], i + n
        else:
            assert w == 2, f"wire type {w}"
            n, i = _varint(b, i)
            v, i = b[i:i + n], i + n
        out.append((k >> 3, v))
    assert i == len(b)
    return out


def get(fs: list, n: int) -> list:
    return [v for k, v in fs if k == n]


def recorded_requests(conversation: str) -> list[dict]:
    """What the program sent for each generation of the conversation: system text, messages, declared tools, model, tokens by section."""
    src = APP / "conversations" / f"{conversation}.db"
    tmp = NEUTRAL / "o" / uuid.uuid4().hex
    tmp.mkdir(parents=True)
    try:
        for e in ("", "-wal", "-shm"):
            if Path(f"{src}{e}").exists():
                shutil.copyfile(f"{src}{e}", tmp / f"c.db{e}")
        db = sqlite3.connect(tmp / "c.db")
        blobs = [b for (b,) in db.execute("select data from gen_metadata order by idx")]
        steps = db.execute("select idx, step_type, status from steps order by idx").fetchall()
        db.close()
    finally:
        shutil.rmtree(tmp)
    out = []
    for b in blobs:
        top = fields(get(fields(b), 1)[0])
        msgs = []
        for m in get(top, 2):
            f = fields(m)
            role = (get(f, 2) or [None])[0]
            msgs.append({"role": {1: "user", 2: "assistant"}.get(role, role), "text": b"".join(get(f, 3)).decode("utf-8"),
                         **({"thinking_summary": b"".join(get(f, 11)).decode("utf-8")} if get(f, 11) else {})})
        tools = [{n: b"".join(get(fields(t), k)).decode("utf-8") for n, k in (("name", 1), ("description", 2), ("schema", 3))} for t in get(top, 8)]
        sections = {}
        for a in get(top, 9):
            for c in get(fields(a), 10):
                for d in get(fields(c), 3):
                    for e in get(fields(d), 1):
                        g = fields(e)
                        sections[get(g, 1)[0].decode()] = (get(g, 4) or [None])[0]
        out.append({"system": b"".join(get(top, 1)).decode("utf-8"), "messages": msgs, "tools": tools,
                    "model": [m.decode() for m in get(top, 19)], "tokens_by_section": sections,
                    "steps": [list(s) for s in steps], "conversation": conversation, "record_sha256": hashlib.sha256(b).hexdigest()})
    return out


# --- the call

def environment() -> dict:
    """The whole environment of the program."""
    return {"HOME": str(Path.home()), "USER": os.environ["USER"], "LOGNAME": os.environ.get("LOGNAME", os.environ["USER"]), "PATH": cli.SHORT_PATH,
            "PWD": str(AG), "CMUX_ANTIGRAVITY_HOOKS_DISABLED": "1", "AGY_CLI_DISABLE_AUTO_UPDATE": "true"}


def command(R: dict, prompt: str) -> list:
    return [str(AGY), "--no-server", "--agent", "rater", "--model", R["model"], "--effort", R["effort"], "--disable-slash-commands", "--sandbox",
            "--output-format", "stream-json", "-p", prompt]


@contextmanager
def slot():
    SLOTS.mkdir(parents=True, exist_ok=True)
    while True:
        for i in range(MAX_CALLS):
            fd = os.open(SLOTS / f"slot_{i}", os.O_CREAT | os.O_RDWR, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                os.close(fd)
                continue
            try:
                yield
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)
            return
        time.sleep(1)


def read_stream(stdout: str) -> dict:
    """Model and agent named at the start, step types, final answer, tokens."""
    r = {"init": {}, "conversation": None, "steps": [], "result": {}}
    for line in stdout.splitlines():
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if e.get("event") == "init":
            r["init"], r["conversation"] = e["init"], e["conversation_id"]
        elif e.get("event") == "step_update":
            k = (e["step_update"]["step_index"], e["step_update"]["step_type"])
            if k not in r["steps"]:
                r["steps"].append(k)
        elif e.get("event") == "result":
            r["result"] = e["result"]
    return r


def call_agy(R: dict, prompt: str, rawbase: Path):
    """One attempt: (answer, metadata, error). An accepted try has one message, one answer and nothing else."""
    why = None
    for t in range(1, TRIES + 1):
        base = f"{rawbase}.try{t}"
        with slot():
            t0 = time.time()
            p = subprocess.run(command(R, prompt), capture_output=True, text=True, encoding="utf-8", cwd=AG, env=environment(), stdin=subprocess.DEVNULL, timeout=3000)
        secs = round(time.time() - t0, 1)
        Path(f"{base}.stdout.jsonl").write_text(p.stdout, encoding="utf-8")
        Path(f"{base}.stderr.txt").write_text(p.stderr, encoding="utf-8")
        s = read_stream(p.stdout)
        req = recorded_requests(s["conversation"]) if s["conversation"] else []
        Path(f"{base}.request.json").write_text(json.dumps(req, ensure_ascii=False, indent=1), encoding="utf-8")
        text = s["result"].get("response") or ""
        meta = {"seconds": secs, "rc": p.returncode, "tries": t, "conversation": s["conversation"], "usage": s["result"].get("usage"),
                "served_model": req[-1]["model"] if req else None, "status": s["result"].get("status")}
        if QUOTA.search(p.stderr) or QUOTA.search(str(s["result"].get("error"))):
            return "", meta, "limit"
        kinds = [k for _, k in s["steps"]]
        if p.returncode == 0 and text.strip() and kinds == ["user_input", "agent_response"] and s["result"].get("num_turns") == 1:
            return text, meta, None
        why = f"rc {p.returncode}, status {meta['status']}, steps {kinds}, {(p.stderr or '').strip()[:160]}"
        cli.log(f"{Path(rawbase).name} try {t} without a clean answer: {why}")
        time.sleep(min(60, 5 * t))
    return "", meta, f"call error after {TRIES} tries: {why}"


cli.call_claude = call_agy                                      # the only thing changed in rate.py, in memory


def prepare():
    """Neutral folder with the agent file alone (and an empty git repository, where the search for project rules stops); version; no paid credits."""
    f = AG / ".agents" / "agents" / "rater.md"
    if not f.exists():
        f.parent.mkdir(parents=True)
        f.write_text(AGENT, encoding="utf-8")
        subprocess.run(["/usr/bin/git", "init", "-q", str(AG)], check=True)
    assert f.read_text(encoding="utf-8") == AGENT, f"{f} differs from the planned agent"
    seen = {str(p.relative_to(AG)) for p in AG.rglob("*") if p.is_file() and ".git" not in p.relative_to(AG).parts[:1]}
    assert seen == {".agents/agents/rater.md"}, f"unexpected files in {AG}: {seen}"
    v = subprocess.run([str(AGY), "--version"], capture_output=True, text=True, env=environment()).stdout.strip()
    assert v == AGY_FROZEN, f"Antigravity {v} is not the frozen {AGY_FROZEN}"
    settings = json.loads((APP / "settings.json").read_text(encoding="utf-8"))
    assert not settings.get("useG1Credits"), "paid AI credits are switched on in Antigravity's settings"
    assert not [k for k in os.environ if k.endswith("_API_KEY")], "an API key is in the environment"
    cli.CFG.update({"agy_program": str(AGY), "agy_version": v})


def run(jobs, workers, final, wait):
    """Run the jobs; a rater stopped by the quota resumes after `wait` seconds. Returns {job: outcome}."""
    done, todo = {}, list(jobs)
    while todo:
        with cf.ThreadPoolExecutor(workers) as ex:
            for j, r in zip(todo, ex.map(lambda j: cli.run_one(*j, final=final), todo)):
                done[j] = r
        todo = [j for j in todo if done[j] in ("limit", "stopped")]
        if todo:
            cli.log(f"quota: {cli.STOP}; {len(todo)} jobs wait {wait} s and resume")
            time.sleep(wait)
            cli.STOP.clear()
    return done


def diag(a):
    """One test call per rater on the first packet of each set and instrument, with the message and command of a rating call."""
    for s in a.sets:
        for inst in a.inst:
            pf = cli.packets(s)[0]
            prompt = cli.build_prompt(s, inst, json.loads(pf.read_text(encoding="utf-8")))
            for r in a.raters:
                dst = HERE / "internal" / "diagnostics" / f"{time.strftime('%Y%m%d_%H%M%S')}_{r}_agy_{s}_A_{inst}_{pf.stem}"
                dst.mkdir(parents=True)
                (dst / "call.prompt.txt").write_text(prompt, encoding="utf-8")
                text, meta, err = call_agy(RATERS[r], prompt, dst / "call")
                (dst / "call.json").write_text(json.dumps({"rater": r, **RATERS[r], "version": cli.CFG["agy_version"], "error": err, **meta,
                                                           "answer": text, "when": time.strftime("%Y-%m-%d %H:%M:%S")}, ensure_ascii=False, indent=1), encoding="utf-8")
                cli.log(f"diag {r} {s} {inst}: error {err}, {meta['seconds']}s, {meta['usage']} -> {dst.name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raters", nargs="+", default=list(RATERS), choices=list(RATERS))
    ap.add_argument("--sets", nargs="+", required=True)
    ap.add_argument("--inst", nargs="+", default=["r1", "r234"])
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--wait", type=int, default=1800)
    ap.add_argument("--diag", action="store_true")
    a = ap.parse_args()
    prepare()
    cli.log(f"Antigravity {cli.CFG['agy_version']}; {a.raters}; {a.sets}; {a.inst}; {a.workers} workers")
    if a.diag:
        return diag(a)
    jobs = [(r, s, i, p) for s in a.sets for i in a.inst for p in cli.packets(s) for r in a.raters]
    cli.log(f"{len(jobs)} jobs")
    res = run(jobs, a.workers, False, a.wait)
    missing = [j for j in jobs if res[j] == "missing"]
    if missing:
        cli.log(f"final pass for {len(missing)} packet(s)")
        res.update(run(missing, a.workers, True, a.wait))
    cli.log(f"done: { {v: list(res.values()).count(v) for v in sorted(set(res.values()))} }")
    prepare()


if __name__ == "__main__":
    main()
