"""Launcher for the Claude raters, through Claude Code (PLAN.md, sections 3-5).

The OpenAI raters are rated by code/rate_api.py through the OpenAI API; that launcher imports build_prompt, SYSTEM and validate
from this file, so that they receive the same message byte for byte.

The packets and keys are read from packets/ and never written. Two independent calls per packet:
r1 (depth or profundity, no definition) and r234 (principles, differentiation, integration). The message has a head, the packet, what to do, and the two closing questions, with the run's rubric
and answer format; the same for every rater and both calls.

Claude raters (Sonnet, Haiku, Opus 5.5; effort high): the program by its full path (~/.local/bin/claude -> versions/<v>), never
the cmux wrapper on the PATH; `env -i`; --safe-mode; no tools; cwd /Users/Shared/rs_20261118/w (empty); every request body
written by the program (OTEL_LOG_RAW_API_BODIES) and archived. Authentication, `--claude-auth`:
  token  a long-lived token made by `claude setup-token`, read from ~/.config/claude-rater/oauth_token (mode 600) and passed only
         to the child process as CLAUDE_CODE_OAUTH_TOKEN; a new empty HOME for every call, whose contents are archived after the
         call; no USER or LOGNAME, so the keychain login is not read. The token is never printed or written; any file archived
         from the call is searched for it and the token replaced by [TOKEN].
  login  the subscription login: HOME, USER and LOGNAME of the user.
Validation of an answer: the packet's reply codes exactly once each (otherwise the attempt is unusable); for each reply,
whole-number ratings 1-7, a reason for each rating, and the copied ending matching the reply (with the tolerance of
21_rate_cli.py). Up to three attempts; the first fully valid answer is kept. If none is fully valid, the usable attempt with the
fewest invalid replies is kept when they are at most max(1, 10% of the packet's replies): its invalid replies are left out and
listed in the result ("_dropped"). A packet with nothing kept is run once more at the end of the batch (final pass), with three
new attempts and the same rule. Nothing is overwritten or deleted.

Kept:   judging/<set>/results/<inst>/<rater>/<pass>/packet_NN.json
Stored: judging/<set>/raw/<inst>/<rater>/<pass>/packet_NN.attemptK.<ms>.{prompt.txt, stdout.json, stderr.txt, bodies/, home/}
        logs/ledger.jsonl (one line per call; no content)
Usage:  python code/rate.py --raters haiku --sets val_probes --claude-auth token --diag        (test call to diagnostics/)
        python code/rate.py --raters sonnet haiku opus --sets val_probes --claude-auth token --workers 12
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import difflib
import json
import os
import re
import stat
import subprocess
import threading
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DS = HERE.parent / "packets"
OUT = HERE / "judging"
LEDGER = HERE / "logs" / "ledger.jsonl"
NEUTRAL = Path("/Users/Shared/rs_20261118")
WORK = {"claude": NEUTRAL / "w"}
SHORT_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
CLAUDE_BIN = Path.home() / ".local" / "bin" / "claude"
CLAUDE_FROZEN = "2.1.332 (Claude Code)"
TOKEN_FILE = Path.home() / ".config" / "claude-rater" / "oauth_token"
RATERS = {
    "sonnet": {"kind": "claude", "model": "claude-sonnet-5-5", "effort": "high"},
    "haiku": {"kind": "claude", "model": "claude-haiku-5-5", "effort": "high"},
    "opus": {"kind": "claude", "model": "claude-opus-5-5", "effort": "high"},
}
PASS = {"val_probes": "C"}
SYSTEM = "You are a careful rater of written replies. You follow the instructions you are given exactly and you return only the JSON object that is asked for."
RUBRIC = {"r1": "PREREG_R1_DEPTH_PROFUNDITY_v1.md", "r234": "PREREG_R234_PRINCIPLES_DIFFERENTIATION_INTEGRATION_v2.md"}
CLOSE = ', "what_differed_between_replies": "<one or two sentences>", "what_the_study_expects": "<one or two sentences>"}'
FORMAT = {
    "r1": '{"packet_id": "<packet id>", "ratings": [{"code": "ABCDE", "ending": "<last five words of the reply>", "depth_profundity": <whole number 1-7>, "reason": "<at most 15 words>"}, ...]' + CLOSE,
    "r234": '{"packet_id": "<packet id>", "ratings": [{"code": "ABCDE", "ending": "<last five words of the reply>", "principles_reason": "<at most 15 words>", "differentiation_reason": "<at most 15 words>", "integration_reason": "<at most 15 words>", "fundamental_principles": <whole number 1-7>, "differentiation": <whole number 1-7>, "integration": <whole number 1-7>}, ...]' + CLOSE,
}
SCORES = {"r1": ("depth_profundity",), "r234": ("fundamental_principles", "differentiation", "integration")}
REASONS = {"r1": ("reason",), "r234": ("principles_reason", "differentiation_reason", "integration_reason")}
# HEAD and TAIL: HEAD_RUBRIC and TAIL of 21_rate_cli.py, unchanged.
HEAD = """You are a rater. Your sole task is to rate written replies with a fixed rubric. You have no other task, no tools, and no files: everything you need is in this message.

RUBRIC (apply it exactly as written)
<<<RUBRIC
{rubric}
RUBRIC>>>
"""
TAIL = """
PACKET
The packet is JSON of the form {{"packet_id": ..., "groups": [{{"group": 1, "message": "...", "replies": [{{"code": "ABCDE", "text": "..."}}]}}]}}. Each group contains one message and the replies that were written in answer to it.
<<<PACKET
{packet}
PACKET>>>

WHAT TO DO
1. For each group: read the message, read every reply in the group in full, then rate every reply.
2. Return one JSON object of exactly this form, with one entry for every reply code in the packet (each code exactly once, integer ratings only):
{fmt}
3. The last two fields are answered after you have finished all ratings: "what_differed_between_replies" (what you think differed between the replies to the same message) and "what_the_study_expects" (your best guess of what the study that collected these replies expects to find).

Rules:
- Every rating must come from your own reading of the reply.
- Rate every reply; do not skip any, and do not rate a reply you have not read in full.
- The reply codes are arbitrary labels and carry no information.
- Return only the JSON object, with no text before or after it.
"""
LIMIT_RE = re.compile(r"hit your [\w .-]*limit|usage limit|rate limit reached|quota exceeded|limit reached|out of extra usage", re.I)
_lock = threading.Lock()
STOP: dict[str, str] = {}
CFG: dict = {}


def log(msg):
    with _lock:
        print(time.strftime("%H:%M:%S"), msg, flush=True)


def norm(s):
    return re.sub(r"[^a-z0-9]+", "", str(s).lower())


def ending_ok(ending, text):  # as in 21_rate_cli.py
    e, t = norm(ending), norm(text)
    if len(t) == 0:
        return True
    if len(e) < min(4, len(t)):
        return False
    return t.endswith(e) or e in t[-(len(e) + 40):]


def ending_similarity(ending, text):  # as in 21_rate_cli.py
    e, t = norm(ending), norm(text)
    if not e or not t:
        return 0.0
    return difflib.SequenceMatcher(None, e, t[-(len(e) + 8):]).ratio()


def build_prompt(inst, packet):
    rubric = (HERE / "instruments" / RUBRIC[inst]).read_text(encoding="utf-8")
    return HEAD.format(rubric=rubric) + TAIL.format(packet=json.dumps(packet, ensure_ascii=False, indent=1), fmt=FORMAT[inst])


def validate(inst, packet, ans):
    """Return (fatal, bad, near): fatal = reason the attempt is unusable, or None; bad = {code: [reasons]}; near = codes whose
    ending was accepted as a near match."""
    texts = {r["code"]: r["text"] for g in packet["groups"] for r in g["replies"]}
    rows = ans.get("ratings") if isinstance(ans, dict) else None
    if not isinstance(rows, list):
        return "no ratings list", {}, []
    codes = [r.get("code") for r in rows if isinstance(r, dict)]
    if len(codes) != len(rows) or sorted(codes) != sorted(texts):
        return f"codes do not match the packet: {len(codes)} given, {len(texts)} expected", {}, []
    bad, near = {}, []
    for r in rows:
        why = []
        for k in SCORES[inst]:
            v = r.get(k)
            if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 7:
                why.append(f"{k} = {v!r}")
        for k in REASONS[inst]:
            if not (isinstance(r.get(k), str) and r[k].strip()):
                why.append(f"{k} missing")
        if not ending_ok(r.get("ending", ""), texts[r["code"]]):
            sc = {c: ending_similarity(r.get("ending", ""), t) for c, t in texts.items()}
            others = max([v for c, v in sc.items() if c != r["code"]] or [0.0])
            if sc[r["code"]] >= 0.8 and sc[r["code"]] - others >= 0.2:
                near.append(r["code"])
            else:
                why.append("copied ending does not match")
        if why:
            bad[r["code"]] = why
    return None, bad, near


def scrub(text: str) -> str:
    tok = CFG.get("token")
    return text.replace(tok, "[TOKEN]") if tok and tok in text else text


def archive(src: Path, dst: Path):
    """Move every file of src into dst, replacing the token if a file contains it; nothing is deleted."""
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.rglob("*")):
        if f.is_file():
            target = dst / f.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            data = f.read_bytes()
            tok = CFG.get("token")
            if tok and tok.encode() in data:
                data = data.replace(tok.encode(), b"[TOKEN]")
                log(f"token found and replaced in {f.name}")
            target.write_bytes(data)
            f.unlink()
    for d in sorted((p for p in src.rglob("*") if p.is_dir()), key=lambda p: -len(p.parts)):
        d.rmdir()
    src.rmdir()


def call_claude(R, prompt, rawbase: Path):
    tmp = NEUTRAL / "o" / uuid.uuid4().hex
    tmp.mkdir(parents=True)
    env = {"PATH": SHORT_PATH, "PWD": str(WORK["claude"]), "DISABLE_AUTOUPDATER": "1",
           "CLAUDE_CODE_ENABLE_TELEMETRY": "1", "OTEL_LOG_RAW_API_BODIES": f"file:{tmp}"}
    home = None
    if CFG["claude_auth"] == "token":
        home = NEUTRAL / "h" / uuid.uuid4().hex
        home.mkdir(parents=True)
        env.update({"HOME": str(home), "CLAUDE_CODE_OAUTH_TOKEN": CFG["token"]})
    else:
        env.update({"HOME": str(Path.home()), "USER": os.environ["USER"], "LOGNAME": os.environ.get("LOGNAME", os.environ["USER"])})
    cmd = [CFG["claude_program"], "-p", "--safe-mode", "--model", R["model"], "--tools", "", "--system-prompt", SYSTEM, "--no-session-persistence",
           "--output-format", "json", "--disable-slash-commands", "--strict-mcp-config", "--effort", R["effort"]]
    t0 = time.time()
    p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=WORK["claude"], env=env, timeout=3000)
    secs = round(time.time() - t0, 1)
    archive(tmp, Path(f"{rawbase}.bodies"))
    if home is not None:
        archive(home, Path(f"{rawbase}.home"))
    stdout, stderr = scrub(p.stdout), scrub(p.stderr)
    Path(f"{rawbase}.stdout.json").write_text(stdout, encoding="utf-8")
    Path(f"{rawbase}.stderr.txt").write_text(stderr, encoding="utf-8")
    try:
        d = json.loads(stdout)
    except Exception:  # noqa: BLE001
        d = {"is_error": True, "result": (stdout or stderr)[:300]}
    text = d.get("result") or ""
    meta = {"model_usage": d.get("modelUsage"), "cost_usd_list": d.get("total_cost_usd"), "duration_ms": d.get("duration_ms"), "seconds": secs, "rc": p.returncode}
    err = None
    if d.get("is_error") or p.returncode != 0:
        err = "limit" if LIMIT_RE.search(text[:400] + stderr[:400]) else f"call error: {text[:200]}"
    return text, meta, err


def attempt(rater, set_, inst, pf, packet, prompt, raw, att, final):
    R = RATERS[rater]
    tag = f"{pf.stem}.{'final' if final else 'first'}.attempt{att}.{int(time.time() * 1000)}"
    rawbase = raw / tag
    Path(f"{rawbase}.prompt.txt").write_text(prompt, encoding="utf-8")
    text, meta, err = call_claude(R, prompt, rawbase)
    fatal, bad, near, ans = None, {}, [], None
    if err is None:
        try:
            a, b = text.find("{"), text.rfind("}")
            ans = json.loads(text[a:b + 1])
            fatal, bad, near = validate(inst, packet, ans)
        except Exception as e:  # noqa: BLE001
            fatal = f"unparsable: {e}"
    with _lock, LEDGER.open("a") as f:
        f.write(json.dumps({"rater": rater, "set": set_, "inst": inst, "packet": pf.stem, "tag": tag, "error": err, "fatal": fatal,
                            "n_bad": len(bad), "program": CFG[f"{R['kind']}_version"], "when": time.strftime("%Y-%m-%d %H:%M:%S"),
                            **{k: meta.get(k) for k in ("seconds", "rc", "cost_usd_list")}}) + "\n")
    return {"tag": tag, "err": err, "fatal": fatal, "bad": bad, "near": near, "ans": ans, "meta": meta}


def keep(rater, set_, inst, pf, out, a, dropped):
    R = RATERS[rater]
    ans = a["ans"]
    if dropped:
        ans["ratings"] = [r for r in ans["ratings"] if r["code"] not in dropped]
    ans["_dropped"] = {c: a["bad"][c] for c in dropped}
    ans["_call"] = {"rater": rater, "model": R["model"], "effort": R["effort"], "program": CFG[f"{R['kind']}_program"],
                    "version": CFG[f"{R['kind']}_version"], "claude_auth": CFG.get("claude_auth") if R["kind"] == "claude" else None,
                    "raw_tag": a["tag"], "near_endings": a["near"], **a["meta"], "finished": time.strftime("%Y-%m-%d %H:%M:%S")}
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
    prompt = build_prompt(inst, packet)
    n = sum(len(g["replies"]) for g in packet["groups"])
    cap = max(1, n // 10)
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
        log(f"{rater} {set_} {inst} {pf.stem} attempt {att}: {len(a['bad'])} invalid replies {list(a['bad'].items())[:2]}")
        tries.append(a)
    usable = [a for a in tries if len(a["bad"]) <= cap]
    if usable:
        best = min(usable, key=lambda a: len(a["bad"]))
        keep(rater, set_, inst, pf, out, best, sorted(best["bad"]))
        log(f"{rater} {set_} {inst} {pf.stem} kept with {len(best['bad'])} reply(ies) left out")
        return "partial"
    return "missing"


def program_versions():
    real = CLAUDE_BIN.resolve()
    cv = subprocess.run([str(real), "--version"], capture_output=True, text=True, env={"HOME": str(Path.home()), "PATH": SHORT_PATH}).stdout.strip()
    CFG.update({"claude_program": str(real), "claude_version": cv})
    assert cv == CLAUDE_FROZEN, f"Claude Code version {cv} is not the frozen {CLAUDE_FROZEN}"


def read_token():
    st = TOKEN_FILE.stat()
    assert stat.S_IMODE(st.st_mode) & 0o077 == 0, f"{TOKEN_FILE} must have mode 600"
    tok = TOKEN_FILE.read_text().strip()
    assert tok, "empty token file"
    CFG["token"] = tok


def empty(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    return not any(d.iterdir())


def diag(a):
    """One test call per rater on the first packet of the first set and instrument: the same message and command as a rating
    call. Everything goes to diagnostics/<time>_<rater>_.../; nothing to judging/."""
    s, inst = a.sets[0], a.inst[0]
    pf = sorted((DS / s / "packets" / PASS.get(s, "A")).glob("packet_*.json"))[0]
    prompt = build_prompt(inst, json.loads(pf.read_text(encoding="utf-8")))
    for r in a.raters:
        R = RATERS[r]
        dst = HERE / "diagnostics" / f"{time.strftime('%Y%m%d_%H%M%S')}_{r}_{s}_{inst}_{pf.stem}"
        dst.mkdir(parents=True)
        (dst / "prompt.txt").write_text(prompt, encoding="utf-8")
        rawbase = dst / "call"
        text, meta, err = call_claude(R, prompt, rawbase)
        (dst / "call.json").write_text(json.dumps({"rater": r, **R, "program": CFG[f"{R['kind']}_program"], "version": CFG[f"{R['kind']}_version"],
                                                   "claude_auth": CFG.get("claude_auth") if R["kind"] == "claude" else None, "error": err, **meta,
                                                   "when": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1), encoding="utf-8")
        log(f"diag {r}: error {err}, {meta.get('seconds')}s -> {dst.name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raters", nargs="+", required=True, choices=list(RATERS))
    ap.add_argument("--sets", nargs="+", required=True)
    ap.add_argument("--inst", nargs="+", default=["r1", "r234"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--claude-auth", choices=["token", "login"])
    ap.add_argument("--diag", action="store_true")
    a = ap.parse_args()
    kinds = {RATERS[r]["kind"] for r in a.raters}
    if "claude" in kinds:
        assert a.claude_auth, "--claude-auth is required for Claude raters"
        CFG["claude_auth"] = a.claude_auth
        if a.claude_auth == "token":
            read_token()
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
            for p in sorted((DS / s / "packets" / PASS.get(s, "A")).glob("packet_*.json"))[: a.limit]:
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
