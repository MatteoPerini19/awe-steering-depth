"""Launcher of the local rater (Qwen3.5 9B through Ollama on this computer) for the run of ratings.

The procedure is that of the run's launcher, ratings/code/rate.py, which is imported when this script
starts, unchanged: from the run's folder, or from a verbatim copy (run_inputs/code/rate.py, environment variable RATE_PY):
  - the message (build_prompt), the system text (SYSTEM) and the check of each answer (validate) are rate.py's;
  - so are the attempts and the acceptance rule: rate.py's own run_one() and keep() decide what is kept. That means up to
    three attempts, and the first fully valid answer is kept. Otherwise, the usable attempt with the fewest invalid replies is
    kept if they are at most max(1, 10% of the packet's replies); they are left out and listed in "_dropped". A packet with
    nothing kept is run once more at the end of the batch (final pass);
  - the result files have rate.py's layout and fields: judging/<set>/results/<inst>/<rater>/<pass>/packet_NN.json.
Only the transport differs. rate.py's call_claude() is replaced, in memory, by call_ollama() below, which sends the same
system text and message to the Ollama server on this computer and returns the answer text. Everything is written under --out,
never in the run's folder.

Each call:
  - one request to http://127.0.0.1:11434/api/chat, with no proxy, holding the system text and the message only: no tools, no
    history, no file;
  - "keep_alive": 0, so the model is loaded afresh for every call;
  - "think": true (the model reasons before answering);
  - the model's own sampling settings; one seed per attempt, recorded (unique within a set, call and packet; the same
    seeds recur across the two calls and across sets);
  - a context window of 32,768 tokens and at most 20,000 generated tokens. "truncate": false and "shift": false, so that the
    server refuses a prompt longer than the window rather than cutting it, and stops when the window is full;
  - the answer passed to rate.py's check is the model's answer text (message.content); the reasoning comes apart
    (message.thinking) and is stored and measured, not checked;
  - before each call, the model's digest and the SHA-256 of rate.py are compared with those at the start; the run stops if
    either has changed.
Stored for every attempt, under judging/<set>/raw/<inst>/<rater>/<pass>/:
  <tag>.prompt.txt (written by rate.py), <tag>.request.json (the bytes sent), <tag>.response.json (the bytes received).
Ledger: logs/ledger.jsonl (written by rate.py). Model record: logs/model_record.json.

Usage:  python -B code/rate_local.py --out <folder> --sets val_probes --limit 2
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
RATE_PY = Path(os.environ.get("RATE_PY") or ROOT / "ratings" / "code" / "rate.py")   # RATE_PY: a verbatim snapshot
PACKETS = ROOT / "packets"   # read only


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


RATE_SHA = sha256(RATE_PY)
_spec = importlib.util.spec_from_file_location("rate_official", RATE_PY)
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)
R.DS = PACKETS   # rate.py names the packets' folder from its own place; a snapshot elsewhere must still read the real packets

HOST = "http://127.0.0.1:11434"
RATER = "qwen"
MODEL = "qwen3.5:9b-mlx"
NUM_CTX, NUM_PREDICT, THINK = 32768, 20000, True
CALL_TIMEOUT = 45 * 60          # seconds: a longer call is interrupted and counts as a failed attempt
HOOKS: dict = {}                # set by a supervising program: "server_down"(error) -> True once the server answers again (after
                                # restarts), False if the run must stop; "after_timeout"(error); "stop"(reason) writes the event
SEED_BASE = 20261126
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # never through a proxy
STATE: dict = {}


def api(path: str, body: dict | None = None, timeout: float = 3600) -> tuple[bytes, bytes]:
    """(bytes sent, bytes received)."""
    assert HOST.startswith("http://127.0.0.1:")
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(HOST + path, data=data, method="GET" if body is None else "POST", headers={"Content-Type": "application/json"})
    with OPENER.open(req, timeout=timeout) as r:
        return data or b"", r.read()


def digest_now() -> str:
    tags = json.loads(api("/api/tags", timeout=60)[1])
    return next(m["digest"] for m in tags["models"] if m["name"] == MODEL)


def model_record() -> dict:
    """Name, exact version (digest), weights hashes, quantization, program and version, sampling settings."""
    show = json.loads(api("/api/show", {"model": MODEL})[1])
    name, t = MODEL.split(":")
    raw = (Path.home() / ".ollama" / "models" / "manifests" / "registry.ollama.ai" / "library" / name / t).read_bytes()
    man = json.loads(raw)
    tensors = [l for l in man["layers"] if l["mediaType"].endswith("tensor") or l["mediaType"].endswith(".model")]
    digest = digest_now()
    assert hashlib.sha256(raw).hexdigest() == digest, "the manifest on disk differs from the model's digest"
    ps = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True).stdout
    server = next((l.split(" serve")[0] for l in ps.splitlines() if l.rstrip().endswith("ollama serve")), None)
    return {"rater": RATER, "model": MODEL, "model_digest": digest,
            "weights": {"files": len(tensors), "bytes": sum(l["size"] for l in tensors),
                        "sha256_of_the_sorted_file_hashes": hashlib.sha256("\n".join(sorted(l["digest"] for l in tensors)).encode()).hexdigest(),
                        "note": "the weights are many tensor files, each named by its SHA-256 in the manifest, whose own SHA-256 is model_digest"},
            "format": show["details"].get("format"), "parameter_size": show["details"].get("parameter_size"),
            "quantization": show["details"].get("quantization_level"), "family": show["details"].get("family"),
            "program": server, "program_version": json.loads(api("/api/version")[1])["version"],
            "program_sha256": sha256(Path(server)) if server else None,
            "renderer": show.get("renderer"), "parser": show.get("parser"),
            "sampling": dict(re.findall(r"^(\S+)\s+(.+)$", show.get("parameters") or "", re.M)),
            "num_ctx": NUM_CTX, "num_predict": NUM_PREDICT, "think": THINK,
            "launcher": "ratings/code/rate.py", "launcher_sha256": RATE_SHA}


def next_seed(rawbase: Path) -> int:
    """One seed per attempt, unique within a set, call and packet: one more than the number of attempts already stored for it.
    The same seeds recur across the two calls and across sets (the formula is a parameter of the run and is not changed)."""
    stem = rawbase.name.split(".")[0]
    return SEED_BASE + 100 * int(stem.split("_")[1]) + len(list(rawbase.parent.glob(f"{stem}.*.request.json"))) + 1


def call_ollama(Rr, prompt, rawbase: Path):
    """Takes the place of rate.py's call_claude(Rr, prompt, rawbase); returns (answer text, meta, error) as it does."""
    rec = STATE["record"]
    err = None
    current = version = None
    for _ in range(6):   # the server must answer before the call; if not, it is restarted (supervisor's rules)
        try:
            current = digest_now()
            version = json.loads(api("/api/version", timeout=30)[1])["version"]
            break
        except Exception as e:  # noqa: BLE001
            current = version = None
            if not (HOOKS.get("server_down") and HOOKS["server_down"](f"call error: no answer before the call: {type(e).__name__}")):
                break
    if sha256(RATE_PY) != RATE_SHA:
        err = "call error: rate.py changed during the run"
    elif current is None:
        err = "call error: the server does not answer"
    elif current != rec["model_digest"]:
        err = "call error: the model changed during the run"
    elif version != rec["program_version"]:
        err = f"call error: Ollama is now version {version}, not {rec['program_version']}"
    elif rec.get("program") and sha256(Path(rec["program"])) != rec.get("program_sha256"):
        err = "call error: the Ollama program file changed during the run"
    if err:
        R.STOP.setdefault(RATER, err)
        if HOOKS.get("stop"):
            HOOKS["stop"](err)
        return "", {"seconds": 0, "rc": None, "cost_usd_list": 0.0}, err
    seed = next_seed(rawbase)
    body = {"model": MODEL, "messages": [{"role": "system", "content": R.SYSTEM}, {"role": "user", "content": prompt}],
            "stream": False, "think": THINK, "keep_alive": 0, "truncate": False, "shift": False,
            "options": {"num_ctx": NUM_CTX, "num_predict": NUM_PREDICT, "seed": seed}}
    t0 = time.time()
    while True:
        try:
            sent, got = api("/api/chat", body, timeout=CALL_TIMEOUT)
            break
        except urllib.error.HTTPError as e:
            sent, got = json.dumps(body, ensure_ascii=False).encode("utf-8"), e.read()
            err = f"call error: HTTP {e.code} {got[:200]!r}"
            if e.code >= 500 and HOOKS.get("server_down") and HOOKS["server_down"](err):
                err = None
                continue   # the server failed and was restarted: the same attempt is made again, not counted
            break
        except (TimeoutError, socket.timeout) as e:
            sent, got = json.dumps(body, ensure_ascii=False).encode("utf-8"), f"{type(e).__name__}: {e}".encode()
            err = f"call error: interrupted after {CALL_TIMEOUT // 60} minutes"
            if HOOKS.get("after_timeout"):
                HOOKS["after_timeout"](err)
            break
        except Exception as e:  # noqa: BLE001  (connection refused: the server is down)
            sent, got = json.dumps(body, ensure_ascii=False).encode("utf-8"), f"{type(e).__name__}: {e}".encode()
            err = f"call error: {type(e).__name__}: {str(e)[:120]}"
            if HOOKS.get("server_down") and HOOKS["server_down"](err):
                err = None
                continue
            break
    secs = round(time.time() - t0, 1)
    Path(f"{rawbase}.request.json").write_bytes(sent)
    Path(f"{rawbase}.response.json").write_bytes(got)
    try:
        resp = json.loads(got) if err is None else {}
    except Exception:  # noqa: BLE001
        resp, err = {}, "call error: response is not JSON"
    msg = resp.get("message") or {}
    text, thinking = msg.get("content") or "", msg.get("thinking") or ""
    meta = {"model_usage": {"prompt_eval_count": resp.get("prompt_eval_count"), "eval_count": resp.get("eval_count")},
            "cost_usd_list": 0.0, "duration_ms": int(secs * 1000), "seconds": secs, "rc": 0 if err is None else None,
            "model_digest": rec["model_digest"], "weights": rec["weights"], "format": rec["format"], "quantization": rec["quantization"],
            "parameter_size": rec["parameter_size"], "renderer": rec["renderer"], "sampling": rec["sampling"], "seed": seed,
            "num_ctx": NUM_CTX, "num_predict": NUM_PREDICT, "think": THINK, "reasoned_before_answering": bool(thinking.strip()),
            "thinking_chars": len(thinking), "done_reason": resp.get("done_reason"), "load_s": (resp.get("load_duration") or 0) / 1e9,
            "launcher": rec["launcher"], "launcher_sha256": RATE_SHA}
    return text, meta, err


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="folder for judging/ and logs/ (never the run's folder)")
    ap.add_argument("--sets", nargs="+", required=True)
    ap.add_argument("--inst", nargs="+", default=["r1", "r234"])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--stop-if-lost", action="store_true", help="stop at the first packet with nothing kept after the final pass")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    assert R.HERE not in out.parents and out != R.HERE, "never write in the run's folder"
    # rate.py's globals that name places and the program: pointed to this launcher's folder and to Ollama
    R.OUT, R.LEDGER = out / "judging", out / "logs" / "ledger.jsonl"
    R.LEDGER.parent.mkdir(parents=True, exist_ok=True)
    R.RATERS[RATER] = {"kind": "ollama", "model": MODEL, "effort": None}
    R.call_claude = call_ollama
    STATE["record"] = rec = model_record()
    R.CFG.update({"ollama_program": rec["program"], "ollama_version": f"Ollama {rec['program_version']}"})
    (out / "logs" / "model_record.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    R.log(f"{MODEL} digest {rec['model_digest'][:12]}, {rec['quantization']}, Ollama {rec['program_version']}; rate.py {RATE_SHA[:12]}")
    jobs = [(RATER, s, i, p) for s in a.sets for p in sorted((R.DS / s / "packets" / R.PASS.get(s, "A")).glob("packet_*.json"))[: a.limit] for i in a.inst]
    res = [R.run_one(*j) for j in jobs]                         # one call at a time: one model in memory
    missing = [j for j, x in zip(jobs, res) if x == "missing"]
    if missing and not R.STOP:                                  # rate.py's final pass
        R.log(f"final pass for {len(missing)} packet(s)")
        res2 = [R.run_one(*j, final=True) for j in missing]
        res = [x for x in res if x != "missing"] + res2
    lost = res.count("missing")
    print({k: res.count(k) for k in sorted(set(res))}, "stopped:", R.STOP, "lost:", lost)
    if lost and a.stop_if_lost:
        raise SystemExit(3)


if __name__ == "__main__":
    main()
