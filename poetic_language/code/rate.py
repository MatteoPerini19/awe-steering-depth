"""Launcher of the Claude raters, through Claude Code (PLAN.md, sections 2, 3, 5 and 6). It also holds the message
(build_prompt), the system text (SYSTEM) and the check of an answer (validate), so that every rater receives the same message
byte for byte.

It has the command, environment, attempts and records of the launcher of the ratings of abstraction
(../abstraction/ratings/code/rate.py), changed only where PLAN.md requires: the two rating texts of this
study (p1: how poetic the language is, no definition; p2: poetic style, defined, language and not content), in a version for
replies to a message and a version for narratives; a packet of narratives (a list of texts) beside the packets of replies (a
message and its replies); its own version of Claude Code; its own empty working folder and its own call slots.

Packets: judging/<set>/packets/A/packet_NNN.json (code/build_packets.py). The key (judging/<set>/key/) is never read here. Two
independent calls per packet: p1 and p2.

Claude raters (Sonnet, Haiku, Opus 5.5; effort high): the program by its full path (~/.local/bin/claude -> versions/<v>),
version 2.1.339 checked before every run; an environment holding only HOME, USER, LOGNAME, PATH=/usr/bin:/bin:/usr/sbin:/sbin,
PWD, DISABLE_AUTOUPDATER=1, CLAUDE_CODE_ENABLE_TELEMETRY=1 and OTEL_LOG_RAW_API_BODIES (which makes the program write the body
of each request, archived); --safe-mode; no tools; working folder /Users/Shared/rs_20261208/w, which must be empty before and
after a run; the subscription login. At most MAX_CALLS calls at a time over every run of this launcher: a call holds one of the
lock files in SLOT_DIR while the program runs.

Validation of an answer: the packet's codes exactly once each (otherwise the attempt is unusable); for each text, a
whole-number rating 1-7. Up to three attempts; the first fully valid answer is kept. If none is fully valid, the usable attempt
with the fewest invalid texts is kept when they are at most max(1, 10% of the packet's texts), that is one: its invalid text is
left out and listed in the result ("_dropped"). A packet with nothing kept is run once more at the end of the batch (final
pass), with three new attempts and the same rule. An answer cut off at the output limit is a failed attempt. A usage limit stops
the rater and is not an attempt. Nothing is overwritten or deleted.

Kept:   judging/<set>/results/<inst>/<rater>/A/packet_NNN.json
Stored: judging/<set>/raw/<inst>/<rater>/A/packet_NNN.<first|final>.attemptK.<ms>.{prompt.txt, stdout.json, stderr.txt,
        bodies/}; logs/ledger.jsonl (one line per attempt; no content)
Usage:  python3 -B code/rate.py --raters sonnet haiku opus --sets narratives --inst p1 --diag   (test call: packet 001;
                                                                    stored in internal/diagnostics/; not a rating)
        python3 -B code/run_claude.py --raters sonnet haiku opus --workers 6                    (the study packets)
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import fcntl
import json
import os
import re
import subprocess
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DS = HERE / "judging"
OUT = HERE / "judging"
LEDGER = HERE / "logs" / "ledger.jsonl"
NEUTRAL = Path("/Users/Shared/rs_20261208")
WORK = {"claude": NEUTRAL / "w"}
SHORT_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
CLAUDE_BIN = Path.home() / ".local" / "bin" / "claude"
CLAUDE_FROZEN = "2.1.339 (Claude Code)"
MAX_CALLS = 6                                                   # calls at a time over every run of this launcher
SLOT_DIR = Path.home() / ".cache" / "rs_20261208_call_slots"
RATERS = {
    "sonnet": {"kind": "claude", "model": "claude-sonnet-5-5", "effort": "high"},
    "haiku": {"kind": "claude", "model": "claude-haiku-5-5", "effort": "high"},
    "opus": {"kind": "claude", "model": "claude-opus-5-5", "effort": "high"},
}
PASS: dict[str, str] = {}
NARRATIVE_SETS = ("narratives",)
SYSTEM = "You are a careful rater of written texts. You follow the instructions you are given exactly and you return only the JSON object that is asked for."
RUBRIC = {("reply", "p1"): "REPLY_P1_POETIC_v1.md", ("reply", "p2"): "REPLY_P2_POETIC_STYLE_v1.md",
          ("narrative", "p1"): "NARR_P1_POETIC_v1.md", ("narrative", "p2"): "NARR_P2_POETIC_STYLE_v1.md"}
FORMAT = {
    "p1": '{"ratings": [{"code": "ABCDE", "poetic": <whole number 1-7>}, ...]}',
    "p2": '{"ratings": [{"code": "ABCDE", "poetic_style": <whole number 1-7>}, ...]}',
}
SCORES = {"p1": ("poetic",), "p2": ("poetic_style",)}
HEAD = """You are a rater. Your sole task is to rate written texts with a fixed rubric. You have no other task, no tools, and no files: everything you need is in this message.

RUBRIC (apply it exactly as written)
<<<RUBRIC
{rubric}
RUBRIC>>>
"""
TAIL = {"reply": """
PACKET
The packet is JSON of the form {{"packet_id": ..., "groups": [{{"group": 1, "message": "...", "replies": [{{"code": "ABCDE", "text": "..."}}]}}]}}. Each group contains one message and the replies that were written in answer to it.
<<<PACKET
{packet}
PACKET>>>

WHAT TO DO
1. For each group: read the message, read every reply in the group in full, then rate every reply.
2. Return one JSON object of exactly this form, with one entry for every reply code in the packet (each code exactly once, integer ratings only):
{fmt}

Rules:
- Every rating must come from your own reading of the reply.
- Rate every reply; do not skip any, and do not rate a reply you have not read in full.
- The reply codes are arbitrary labels and carry no information.
- Return only the JSON object, with no text before or after it.
""", "narrative": """
PACKET
The packet is JSON of the form {{"packet_id": ..., "texts": [{{"code": "ABCDE", "text": "..."}}]}}. Each entry of "texts" is one narrative.
<<<PACKET
{packet}
PACKET>>>

WHAT TO DO
1. Read every narrative in the packet in full, then rate every narrative.
2. Return one JSON object of exactly this form, with one entry for every code in the packet (each code exactly once, integer ratings only):
{fmt}

Rules:
- Every rating must come from your own reading of the narrative.
- Rate every narrative; do not skip any, and do not rate a narrative you have not read in full.
- The codes are arbitrary labels and carry no information.
- Return only the JSON object, with no text before or after it.
"""}
LIMIT_RE = re.compile(r"hit your [\w .-]*limit|usage limit|rate limit reached|quota exceeded|limit reached|out of extra usage", re.I)
_lock = threading.Lock()
STOP: dict[str, str] = {}
CFG: dict = {"claude_auth": "login"}


def log(msg):
    with _lock:
        print(time.strftime("%H:%M:%S"), msg, flush=True)


def kind_of(set_):
    return "narrative" if set_ in NARRATIVE_SETS else "reply"


def build_prompt(set_, inst, packet):
    k = kind_of(set_)
    rubric = (HERE / "instruments" / RUBRIC[(k, inst)]).read_text(encoding="utf-8")
    return HEAD.format(rubric=rubric) + TAIL[k].format(packet=json.dumps(packet, ensure_ascii=False, indent=1), fmt=FORMAT[inst])


def items(packet):
    """{code: text} of a packet of either kind."""
    if "texts" in packet:
        return {t["code"]: t["text"] for t in packet["texts"]}
    return {r["code"]: r["text"] for g in packet["groups"] for r in g["replies"]}


def n_items(packet):
    return len(items(packet))


def validate(inst, packet, ans):
    """Return (fatal, bad): fatal = reason the attempt is unusable, or None; bad = {code: [reasons]}."""
    texts = items(packet)
    rows = ans.get("ratings") if isinstance(ans, dict) else None
    if not isinstance(rows, list):
        return "no ratings list", {}
    codes = [r.get("code") for r in rows if isinstance(r, dict)]
    if len(codes) != len(rows) or sorted(codes) != sorted(texts):
        return f"codes do not match the packet: {len(codes)} given, {len(texts)} expected", {}
    bad = {}
    for r in rows:
        why = []
        for k in SCORES[inst]:
            v = r.get(k)
            if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 7:
                why.append(f"{k} = {v!r}")
        if why:
            bad[r["code"]] = why
    return None, bad


@contextmanager
def call_slot():
    """One of MAX_CALLS slots shared with every run of this launcher on this computer (an exclusive lock on one of MAX_CALLS
    files), held while the program runs."""
    SLOT_DIR.mkdir(parents=True, exist_ok=True)
    while True:
        for i in range(MAX_CALLS):
            fd = os.open(SLOT_DIR / f"slot_{i}", os.O_CREAT | os.O_RDWR, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                os.close(fd)
                continue
            try:
                yield i
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)
            return
        time.sleep(2)


def archive(src: Path, dst: Path):
    """Move every file of src into dst; nothing is deleted."""
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.rglob("*")):
        if f.is_file():
            target = dst / f.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(f.read_bytes())
            f.unlink()
    for d in sorted((p for p in src.rglob("*") if p.is_dir()), key=lambda p: -len(p.parts)):
        d.rmdir()
    src.rmdir()


def program_path() -> str:
    return str(CLAUDE_BIN.resolve())


def claude_env(otel_dir) -> dict:
    """The whole environment of the program: nothing else of the launching shell is passed."""
    return {"PATH": SHORT_PATH, "PWD": str(WORK["claude"]), "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
            "OTEL_LOG_RAW_API_BODIES": f"file:{otel_dir}", "HOME": str(Path.home()), "USER": os.environ["USER"],
            "LOGNAME": os.environ.get("LOGNAME", os.environ["USER"])}


def claude_command(R, program) -> list:
    return [program, "-p", "--safe-mode", "--model", R["model"], "--tools", "", "--system-prompt", SYSTEM, "--no-session-persistence",
            "--output-format", "json", "--disable-slash-commands", "--strict-mcp-config", "--effort", R["effort"]]


def call_claude(R, prompt, rawbase: Path):
    tmp = NEUTRAL / "o" / uuid.uuid4().hex
    tmp.mkdir(parents=True)
    env = claude_env(tmp)
    cmd = claude_command(R, CFG["claude_program"])
    t0 = time.time()
    with call_slot():
        p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=WORK["claude"], env=env, timeout=3000)
    secs = round(time.time() - t0, 1)
    archive(tmp, Path(f"{rawbase}.bodies"))
    Path(f"{rawbase}.stdout.json").write_text(p.stdout, encoding="utf-8")
    Path(f"{rawbase}.stderr.txt").write_text(p.stderr, encoding="utf-8")
    try:
        d = json.loads(p.stdout)
    except Exception:  # noqa: BLE001
        d = {"is_error": True, "result": (p.stdout or p.stderr)[:300]}
    text = d.get("result") or ""
    meta = {"model_usage": d.get("modelUsage"), "cost_usd_list": d.get("total_cost_usd"), "duration_ms": d.get("duration_ms"), "seconds": secs,
            "rc": p.returncode, "stop_reason": d.get("stop_reason"), "cut_off": d.get("stop_reason") == "max_tokens"}
    err = None
    if d.get("is_error") or p.returncode != 0:
        err = "limit" if LIMIT_RE.search(text[:400] + p.stderr[:400]) else f"call error: {text[:200]}"
    return text, meta, err


def attempt(rater, set_, inst, pf, packet, prompt, raw, att, final):
    R = RATERS[rater]
    tag = f"{pf.stem}.{'final' if final else 'first'}.attempt{att}.{int(time.time() * 1000)}"
    rawbase = raw / tag
    Path(f"{rawbase}.prompt.txt").write_text(prompt, encoding="utf-8")
    text, meta, err = call_claude(R, prompt, rawbase)
    fatal, bad, ans = None, {}, None
    if err is None and meta.get("cut_off"):
        fatal = "answer cut off at the output limit"
    elif err is None:
        try:
            a, b = text.find("{"), text.rfind("}")
            ans = json.loads(text[a:b + 1])
            fatal, bad = validate(inst, packet, ans)
        except Exception as e:  # noqa: BLE001
            fatal = f"unparsable: {e}"
    with _lock, LEDGER.open("a") as f:
        f.write(json.dumps({"rater": rater, "set": set_, "inst": inst, "packet": pf.stem, "tag": tag, "error": err, "fatal": fatal,
                            "n_bad": len(bad), "program": CFG[f"{R['kind']}_version"], "when": time.strftime("%Y-%m-%d %H:%M:%S"),
                            **{k: meta.get(k) for k in ("seconds", "rc", "cost_usd_list")}}) + "\n")
    return {"tag": tag, "err": err, "fatal": fatal, "bad": bad, "ans": ans, "meta": meta}


def keep(rater, set_, inst, pf, out, a, dropped):
    R = RATERS[rater]
    ans = a["ans"]
    if dropped:
        ans["ratings"] = [r for r in ans["ratings"] if r["code"] not in dropped]
    ans["_dropped"] = {c: a["bad"][c] for c in dropped}
    ans["_call"] = {"rater": rater, "model": R["model"], "effort": R["effort"], "program": CFG[f"{R['kind']}_program"],
                    "version": CFG[f"{R['kind']}_version"], "claude_auth": CFG.get("claude_auth") if R["kind"] == "claude" else None,
                    "raw_tag": a["tag"], **a["meta"], "finished": time.strftime("%Y-%m-%d %H:%M:%S")}
    out.parent.mkdir(parents=True, exist_ok=True)
    assert not out.exists()
    out.write_text(json.dumps(ans, ensure_ascii=False, indent=1), encoding="utf-8")


def run_one(rater, set_, inst, pf, final=False):
    if rater in STOP:
        return "stopped"
    ps = PASS.get(set_, "A")
    out = OUT / set_ / "results" / inst / rater / ps / pf.name
    if out.exists():
        return "kept"
    raw = OUT / set_ / "raw" / inst / rater / ps
    raw.mkdir(parents=True, exist_ok=True)
    packet = json.loads(pf.read_text(encoding="utf-8"))
    prompt = build_prompt(set_, inst, packet)
    cap = max(1, n_items(packet) // 10)
    tries = []
    for att in range(1, 4):
        if rater in STOP:
            return "stopped"
        a = attempt(rater, set_, inst, pf, packet, prompt, raw, att, final)
        if a["err"] == "limit":
            STOP[rater] = f"usage limit at {time.strftime('%H:%M:%S')} ({set_} {inst} {pf.stem})"
            log(f"{rater}: USAGE LIMIT - this rater stops")
            return "limit"
        if a["err"] or a["fatal"]:
            log(f"{rater} {set_} {inst} {pf.stem} attempt {att} not usable: {a['err'] or a['fatal']}")
            continue
        if not a["bad"]:
            keep(rater, set_, inst, pf, out, a, [])
            log(f"{rater} {set_} {inst} {pf.stem} ok (attempt {att}{', final pass' if final else ''})")
            return "ok"
        log(f"{rater} {set_} {inst} {pf.stem} attempt {att}: {len(a['bad'])} invalid texts {list(a['bad'].items())[:2]}")
        tries.append(a)
    usable = [a for a in tries if len(a["bad"]) <= cap]
    if usable:
        best = min(usable, key=lambda a: len(a["bad"]))
        keep(rater, set_, inst, pf, out, best, sorted(best["bad"]))
        log(f"{rater} {set_} {inst} {pf.stem} kept with {len(best['bad'])} text left out")
        return "partial"
    return "missing"


def program_versions():
    real = program_path()
    cv = subprocess.run([real, "--version"], capture_output=True, text=True, env={"HOME": str(Path.home()), "PATH": SHORT_PATH}).stdout.strip()
    CFG.update({"claude_program": real, "claude_version": cv})
    assert cv == CLAUDE_FROZEN, f"Claude Code version {cv} is not the frozen {CLAUDE_FROZEN}"


def empty(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    return not any(d.iterdir())


def packets(set_):
    return sorted((DS / set_ / "packets" / PASS.get(set_, "A")).glob("packet_*.json"))


def diag(a):
    """One test call per rater, set and instrument given, on the first packet of the set: the same message and command as a
    rating call. Everything goes to internal/diagnostics/<time>_<rater>_<set>_<inst>_<packet>/; nothing to judging/."""
    for s in a.sets:
        for inst in a.inst:
            pf = packets(s)[0]
            prompt = build_prompt(s, inst, json.loads(pf.read_text(encoding="utf-8")))
            for r in a.raters:
                R = RATERS[r]
                dst = HERE / "internal" / "diagnostics" / f"{time.strftime('%Y%m%d_%H%M%S')}_{r}_{s}_{inst}_{pf.stem}"
                dst.mkdir(parents=True)
                (dst / "prompt.txt").write_text(prompt, encoding="utf-8")
                rawbase = dst / "call"
                text, meta, err = call_claude(R, prompt, rawbase)
                (dst / "call.json").write_text(json.dumps({"rater": r, **R, "program": CFG[f"{R['kind']}_program"],
                                                           "version": CFG[f"{R['kind']}_version"],
                                                           "claude_auth": CFG.get("claude_auth") if R["kind"] == "claude" else None,
                                                           "error": err, **meta, "when": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1),
                                               encoding="utf-8")
                log(f"diag {r} {s} {inst}: error {err}, {meta.get('seconds')}s -> {dst.name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raters", nargs="+", required=True, choices=list(RATERS))
    ap.add_argument("--sets", nargs="+", required=True)
    ap.add_argument("--inst", nargs="+", default=["p1", "p2"])
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--diag", action="store_true")
    a = ap.parse_args()
    kinds = {RATERS[r]["kind"] for r in a.raters}
    for k in kinds:
        assert empty(WORK[k]), f"{WORK[k]} is not empty"
    program_versions()
    log(f"program: Claude Code {CFG['claude_version']}; claude auth {CFG.get('claude_auth')}")
    LEDGER.parent.mkdir(exist_ok=True)
    if a.diag:
        diag(a)
    else:
        jobs = []
        for s in a.sets:
            for p in packets(s)[: a.limit]:
                for i in a.inst:
                    for r in a.raters:
                        jobs.append((r, s, i, p))
        with cf.ThreadPoolExecutor(a.workers) as ex:
            res = list(ex.map(lambda j: run_one(*j), jobs))
        missing = [j for j, x in zip(jobs, res) if x == "missing"]
        if missing and not STOP:
            log(f"final pass for {len(missing)} packet(s)")
            with cf.ThreadPoolExecutor(a.workers) as ex:
                res2 = list(ex.map(lambda j: run_one(*j, final=True), missing))
            res = [x for x in res if x != "missing"] + res2
        print({k: res.count(k) for k in sorted(set(res))}, "stopped:", STOP)
    for k in kinds:
        assert empty(WORK[k]), f"{WORK[k]} is not empty after the run"


if __name__ == "__main__":
    main()
