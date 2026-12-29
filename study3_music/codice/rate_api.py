"""Launcher of the OpenAI raters (Luna, Terra, Sol) through the OpenAI Responses API via LiteLLM 1.106.12.

The message is the one that codice/rate.py builds for the Claude raters.
Key read exclusively from ~/.config/api-keys/OPENAI_API_KEY (mode 600); run under `env -i HOME="$HOME" PATH=/usr/bin:/bin`.
Every HTTP request and response is archived byte-for-byte with keys scrubbed to [KEY].
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import fcntl
import importlib.metadata
import importlib.util
import json
import os
import re
import socket
import stat
import sys
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.dont_write_bytecode = True
os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
RUN_DIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("rate_defs", RUN_DIR / "codice" / "rate.py")
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

PACKETS = RUN_DIR / "judging"
OUT = RUN_DIR / "judging"
LEDGER = RUN_DIR / "logs" / "api_ledger.jsonl"
TEST_LEDGER = RUN_DIR / "internal" / "diagnostics" / "api_test_ledger.jsonl"
CAPS_FILE = RUN_DIR / "configs" / "spending_caps.json"
KEY_DIR = Path.home() / ".config" / "api-keys"
LITELLM_VERSION = "1.106.12"
INSTRUMENTS = ("r1", "r234")

RATERS = {
    "luna": {
        "model": "openai/gpt-6-luna",
        "effort": "medium",
        "key_file": "OPENAI_API_KEY",
        "max_output_tokens": 64000,
        "price": (0.10, 0.01, 0.125, 0.50),
    },
    "terra": {
        "model": "openai/gpt-6.1-terra",
        "effort": "medium",
        "key_file": "OPENAI_API_KEY",
        "max_output_tokens": 64000,
        "price": (1.00, 0.05, 1.25, 5.00),
    },
    "sol": {
        "model": "openai/gpt-6.2-sol",
        "effort": "medium",
        "key_file": "OPENAI_API_KEY",
        "max_output_tokens": 64000,
        "price": (2.00, 0.10, 2.50, 10.00),
    },
}
RESERVE = {"luna": 0.02, "terra": 0.12, "sol": 0.25}
CAP_ENTRY = {"openai": "openai"}
WAIT_STATUS = (429, 503)
RETRY_STATUS = (408, 409, 500, 502, 504)
PACIFIC = ZoneInfo("America/Los_Angeles")
MAX_CALLS = cli.MAX_CALLS
SLOT_DIR = cli.SLOT_DIR
FORBIDDEN_ENV = re.compile(
    r"(_API_KEY\w*|_API_BASE|_BASE_URL|PROXY|_ORGANIZATION|_PROJECT)$|^LITELLM_(?!LOCAL_MODEL_COST_MAP$)",
    re.I,
)
SECRET_HEADERS = {"authorization", "api-key", "x-api-key", "x-goog-api-key"}
KEPT_RESPONSE_HEADERS = {
    "content-type",
    "date",
    "x-request-id",
    "openai-processing-ms",
    "openai-version",
    "x-ratelimit-limit-requests",
    "x-ratelimit-limit-tokens",
    "x-ratelimit-remaining-requests",
    "x-ratelimit-remaining-tokens",
}

ALLOWED_HOSTS = {"api.openai.com"}
BLOCKED_HOSTS: list[str] = []
_orig_getaddrinfo = socket.getaddrinfo


def _guarded_getaddrinfo(host, *args, **kwargs):
    h = host.decode() if isinstance(host, bytes) else str(host)
    if h not in ALLOWED_HOSTS:
        BLOCKED_HOSTS.append(h)
        raise OSError(f"connection to {h} refused by the launcher")
    return _orig_getaddrinfo(host, *args, **kwargs)


socket.getaddrinfo = _guarded_getaddrinfo

import httpx  # noqa: E402
import litellm  # noqa: E402

_lock = threading.Lock()
_ctx = threading.local()
STOP: dict[str, str] = {}
SPENT = {"usd": 0.0}
INFLIGHT = {"usd": 0.0}
LIMITS = {"pause": 0.0, "cap": 0.0}
KEYS: dict[str, str] = {}


def log(msg: str) -> None:
    with _lock:
        print(time.strftime("%H:%M:%S"), scrub(msg), flush=True)


def provider(rater: str) -> str:
    return RATERS[rater]["model"].split("/", 1)[0]


def key_file(rater: str) -> str:
    return f"~/.config/api-keys/{RATERS[rater]['key_file']}"


def key(rater: str) -> str:
    name = RATERS[rater]["key_file"]
    if name not in KEYS:
        f = KEY_DIR / name
        mode = stat.S_IMODE(f.stat().st_mode)
        assert mode == 0o600, f"{f.name} must have mode 600, not {oct(mode)}"
        value = f.read_text(encoding="utf-8").strip()
        assert value, f"{f.name} is empty"
        KEYS[name] = value
    return KEYS[name]


def recorded_cap(prov: str) -> float:
    c = json.loads(CAPS_FILE.read_text(encoding="utf-8"))["caps"].get(CAP_ENTRY.get(prov, prov)) or {}
    assert isinstance(c.get("usd"), (int, float)) and c["usd"] > 0, (
        f"no spending cap is set for {prov} in {CAPS_FILE.relative_to(RUN_DIR)}"
    )
    return float(c["usd"])


def settings(rater: str) -> dict:
    R = RATERS[rater]
    return {"max_output_tokens": R["max_output_tokens"], "key_file": key_file(rater)}


def scrub(text: str) -> str:
    for v in KEYS.values():
        text = text.replace(v, "[KEY]")
    return re.sub(r"(sk-|AIza)[A-Za-z0-9_\-\*]{4,}", "[KEY]", text)


def scrub_bytes(data: bytes) -> bytes:
    for v in KEYS.values():
        data = data.replace(v.encode(), b"[KEY]")
    return data


_orig_send = httpx.Client.send


def _recording_send(self, request, *args, **kwargs):
    rec = getattr(_ctx, "rec", None)
    if rec is None:
        raise RuntimeError(f"HTTP request outside a rating call refused: {request.method} {request.url.host}")
    rec["tries"] += 1
    stem = f"{rec['stem']}.try{rec['tries']}"
    body = request.read()
    Path(f"{stem}.request.json").write_bytes(scrub_bytes(body))
    info = {
        "url": scrub(str(request.url)),
        "method": request.method,
        "headers": {k: ("[KEY]" if k.lower() in SECRET_HEADERS else scrub(v)) for k, v in request.headers.items()},
        "key_file": rec["key_file"],
        "litellm": LITELLM_VERSION,
        "httpx": httpx.__version__,
        "sent": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    try:
        resp = _orig_send(self, request, *args, **kwargs)
    except Exception as e:
        info["network_error"] = scrub(str(e))[:300]
        Path(f"{stem}.http.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        rec["statuses"].append("network error")
        raise
    raw = resp.read()
    Path(f"{stem}.response.json").write_bytes(scrub_bytes(raw))
    info.update({
        "status": resp.status_code,
        "received": time.strftime("%Y-%m-%d %H:%M:%S"),
        "response_headers": {k: scrub(v) for k, v in resp.headers.items() if k.lower() in KEPT_RESPONSE_HEADERS},
    })
    Path(f"{stem}.http.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    rec["statuses"].append(resp.status_code)
    rec["last_body"], rec["last_raw"] = body, raw
    return resp


def _refuse_async(self, request, *args, **kwargs):
    raise RuntimeError("asynchronous HTTP requests are not used by this launcher")


httpx.Client.send = _recording_send
httpx.AsyncClient.send = _refuse_async


@contextmanager
def call_slot():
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


def tokens(usage: dict) -> tuple[int, int, int, int]:
    det = usage.get("input_tokens_details") or {}
    return (
        int(usage.get("input_tokens") or 0),
        int(det.get("cached_tokens") or 0),
        int(det.get("cache_write_tokens") or 0),
        int(usage.get("output_tokens") or 0),
    )


def cost(rater: str, usage: dict) -> float:
    p_in, p_cached, p_write, p_out = RATERS[rater]["price"]
    it, cached, written, out = tokens(usage)
    return (max(it - cached - written, 0) * p_in + cached * p_cached + written * p_write + out * p_out) / 1e6


def call_args(rater: str, instrument: str, packet: dict) -> dict:
    R = RATERS[rater]
    return {
        "model": R["model"],
        "instructions": cli.SYSTEM,
        "input": cli.build_prompt("", instrument, packet),
        "reasoning": {"effort": R["effort"]},
        "store": False,
        "max_output_tokens": R["max_output_tokens"],
    }


def call(rater: str, instrument: str, packet: dict) -> None:
    litellm.responses(**call_args(rater, instrument, packet), api_key=key(rater))


def output_text(resp: dict) -> str:
    parts = []
    for item in resp.get("output") or []:
        if item.get("type") == "message":
            for c in item.get("content") or []:
                if c.get("type") == "output_text":
                    parts.append(c.get("text") or "")
    return "".join(parts)


BLOCKED = re.compile(r'"code"\s*:\s*"(safety|jailbreak|prohibited_content|blocklist)"', re.I)


def extract_json(text: str) -> dict:
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        raise ValueError("no JSON object in the answer")
    return json.loads(text[a : b + 1])


def retryable(e: Exception) -> bool:
    if isinstance(e, litellm.RateLimitError):
        return "insufficient_quota" not in str(e)
    if isinstance(e, (litellm.InternalServerError, litellm.ServiceUnavailableError, litellm.APIConnectionError, litellm.Timeout)):
        return True
    return getattr(e, "status_code", None) in RETRY_STATUS + WAIT_STATUS


def wait_for(status: int, raw: bytes, n: int) -> tuple[float | None, str]:
    text = raw.decode("utf-8", "replace")
    m = re.search(r"limit: (\d+) ([^)]*)\)", text)
    named = m.group(0)[:-1] if m else ""
    if status == 429 and m and int(m.group(1)) == 0:
        return None, named
    if status == 429 and re.search(r"per ?day", text, re.I):
        now = datetime.now(PACIFIC)
        secs = ((now + timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0) - now).total_seconds()
        if secs > 23.5 * 3600:
            secs = 900.0
        return secs, f"daily limit ({named or 'per day'})"
    if status == 429 and re.search(r"per ?minute", text, re.I):
        return 65.0, f"limit per minute ({named or 'per minute'})"
    return float(min(300, 15 * 2 ** (min(n, 6) - 1))), f"HTTP {status}"


def spent_so_far(providers: set[str]) -> float:
    total = 0.0
    for f in (LEDGER, TEST_LEDGER):
        if f.exists():
            for x in f.read_text(encoding="utf-8").splitlines():
                if x.strip():
                    obj = json.loads(x)
                    if str(obj.get("model", "")).split("/", 1)[0] in providers:
                        total += obj.get("cost_usd") or 0.0
    return total


def reserve(rater: str) -> bool:
    with _lock:
        need = SPENT["usd"] + INFLIGHT["usd"] + RESERVE[rater]
        if need > LIMITS["pause"] or need > LIMITS["cap"]:
            which = "pause threshold" if need > LIMITS["pause"] else "cap"
            STOP["*"] = f"{which} reached: spent ${SPENT['usd']:.2f}, in flight ${INFLIGHT['usd']:.2f} (cap ${LIMITS['cap']:.2f})"
            return False
        INFLIGHT["usd"] += RESERVE[rater]
        return True


def release(rater: str) -> None:
    with _lock:
        INFLIGHT["usd"] -= RESERVE[rater]


def stopped(rater: str) -> bool:
    return "*" in STOP or rater in STOP


def retryable_text(msg: str) -> bool:
    return not re.match(
        r"(before any HTTP request|AuthenticationError|BadRequestError|NotFoundError|PermissionDeniedError|UnsupportedParamsError)",
        msg,
    )


def one_attempt(rater: str, instrument: str, packet: dict, stem: Path, ledger: Path, ctx: dict) -> dict:
    if not reserve(rater):
        return {"skip": "limit"}
    rec = {"stem": str(stem), "tries": 0, "statuses": [], "key_file": key_file(rater)}
    _ctx.rec = rec
    t0 = time.time()
    out: dict = {}
    waits: list[dict] = []
    n_err = 0
    try:
        while True:
            before = rec["tries"]
            try:
                with call_slot():
                    call(rater, instrument, packet)
                break
            except Exception as e:
                msg = scrub(f"{type(e).__name__}: {e}")[:400]
                sent = rec["tries"] > before
                status = rec["statuses"][-1] if sent else None
                raw = (rec.get("last_raw") or b"") if isinstance(status, int) else b""
                if status == 400 and BLOCKED.search(raw.decode("utf-8", "replace")):
                    out["blocked"] = msg
                    break
                if status == 200:
                    out["after_response"] = msg
                    break
                if status in WAIT_STATUS and "insufficient_quota" not in str(e):
                    wait, why = wait_for(status, raw, len(waits) + 1)
                    waits.append({"status": status, "why": why, "seconds": wait, "at": time.strftime("%Y-%m-%d %H:%M:%S")})
                    if wait is None:
                        out["error"] = msg
                        out["stop"] = f"the key's tier does not offer this model ({why})"
                        STOP.setdefault(rater, out["stop"])
                        break
                    log(f"{ctx['rater']} {ctx['packet']} {ctx['instrument']}: HTTP {status}, {why}; waiting {wait:.0f}s")
                    time.sleep(wait)
                    if stopped(rater):
                        out["error"] = f"stopped while waiting: {msg}"
                        break
                    continue
                n_err += 1
                if n_err == 8 or not sent or not retryable(e):
                    out["error"] = msg if sent else f"before any HTTP request: {msg}"
                    if isinstance(e, litellm.RateLimitError) and "insufficient_quota" in str(e):
                        STOP["*"] = "insufficient quota"
                    break
                wait = min(300, 15 * 2 ** (n_err - 1))
                log(f"{ctx['rater']} {ctx['packet']} {ctx['instrument']}: {msg[:160]}; retry in {wait}s")
                time.sleep(wait)
    finally:
        _ctx.rec = None
        release(rater)
    out.update({"tries": rec["tries"], "statuses": rec["statuses"], "waits": len(waits), "secs": round(time.time() - t0, 1)})
    resp = None
    if "error" not in out and "blocked" not in out and rec.get("last_raw") is not None:
        try:
            resp = json.loads(rec["last_raw"].decode("utf-8"))
        except Exception as e:
            out["fatal"] = f"response is not JSON: {e}"
    usage = (resp or {}).get("usage") or {}
    c = cost(rater, usage)
    with _lock:
        SPENT["usd"] += c
        with ledger.open("a", encoding="utf-8") as f:
            f.write(
                scrub(
                    json.dumps({
                        **ctx,
                        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "http_tries": rec["tries"],
                        "http_statuses": rec["statuses"],
                        **({"waits": waits} if waits else {}),
                        "status": (resp or {}).get("status"),
                        "response_id": (resp or {}).get("id"),
                        "model_returned": (resp or {}).get("model"),
                        **({"service_tier": resp["service_tier"]} if resp and "service_tier" in resp else {}),
                        "usage": usage,
                        "cost_usd": round(c, 6),
                        "seconds": out["secs"],
                        "litellm": LITELLM_VERSION,
                        "error": out.get("error") or out.get("blocked"),
                        **({"litellm_error_after_response": out["after_response"]} if out.get("after_response") else {}),
                    })
                )
                + "\n"
            )
    out.update({"resp": resp, "usage": usage, "cost": c})
    if out.get("blocked"):
        out["fatal"] = f"blocked by the provider: {out['blocked'][:200]}"
    if out.get("error") or out.get("fatal"):
        return out
    if resp.get("status") != "completed":
        out["fatal"] = f"status {resp.get('status')}: {resp.get('incomplete_details')}"
        return out
    try:
        ans = extract_json(output_text(resp))
    except Exception as e:
        out["fatal"] = f"not valid JSON: {str(e)[:200]}"
        return out
    fatal, bad = cli.validate(instrument, packet, ans)
    out.update({"ans": ans, "fatal": fatal, "bad": bad})
    return out


def keep(res: Path, a: dict, dropped: list, meta: dict) -> None:
    ans = a["ans"]
    if dropped:
        ans["ratings"] = [r for r in ans["ratings"] if r["code"] not in dropped]
    ans["_dropped"] = {c: a["bad"][c] for c in dropped}
    resp = a["resp"]
    ans["_call"] = {
        **meta,
        "model_returned": resp.get("model"),
        "response_id": resp.get("id"),
        "status": resp.get("status"),
        **({"service_tier": resp["service_tier"]} if "service_tier" in resp else {}),
        "usage": a["usage"],
        "cost_usd": round(a["cost"], 6),
        "seconds": a["secs"],
        "http_tries": a["tries"],
        "litellm": LITELLM_VERSION,
        "httpx": httpx.__version__,
        "finished": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    res.parent.mkdir(parents=True, exist_ok=True)
    assert not res.exists()
    res.write_text(json.dumps(ans, ensure_ascii=False, indent=1), encoding="utf-8")


def next_run(rawdir: Path, packet_id: str) -> int:
    runs = [
        int(m.group(1))
        for f in rawdir.glob(f"{packet_id}.run*.attempt*.try*.request.json")
        if (m := re.search(r"\.run(\d+)\.attempt", f.name))
    ]
    return max(runs, default=0) + 1


def run_one(job: tuple, final: bool = False) -> str:
    set_, instrument, rater, ps, packet_id = job
    if stopped(rater):
        return "skipped (stopped)"
    res = OUT / set_ / "results" / instrument / rater / ps / f"{packet_id}.json"
    if res.exists():
        return "kept"
    packet = json.loads((PACKETS / set_ / "packets" / ps / f"{packet_id}.json").read_text(encoding="utf-8"))
    R = RATERS[rater]
    cap = max(1, cli.n_items(packet) // 10)
    rawdir = OUT / set_ / "raw_api" / instrument / rater / ps
    rawdir.mkdir(parents=True, exist_ok=True)
    with _lock:
        run = next_run(rawdir, packet_id)
    last, tries = "", []
    for attempt in (1, 2, 3):
        if stopped(rater):
            return "skipped (stopped)"
        ctx = {
            "set": set_,
            "instrument": instrument,
            "rater": rater,
            "model": R["model"],
            "effort": R["effort"],
            "pass": ps,
            "packet": packet_id,
            "run": run,
            "attempt": attempt,
            "final_pass": final,
            **settings(rater),
        }
        a = one_attempt(rater, instrument, packet, rawdir / f"{packet_id}.run{run}.attempt{attempt}", LEDGER, ctx)
        if a.get("skip"):
            return f"skipped ({a['skip']})"
        if a.get("stop"):
            last = a["stop"]
            log(f"{set_} {instrument} {rater} {ps} {packet_id} run {run} att {attempt}: {last}; rater stops")
            return f"stopped: {last}"
        if a.get("error"):
            last = a["error"]
            log(f"{set_} {instrument} {rater} {ps} {packet_id} run {run} att {attempt} failed: {last}")
            if "*" in STOP or not retryable_text(last):
                STOP.setdefault(rater, last)
                return f"failed: {last}"
            continue
        if a.get("fatal"):
            last = a["fatal"]
            log(f"{set_} {instrument} {rater} {ps} {packet_id} run {run} att {attempt}: {last}")
            continue
        meta = {
            "rater": rater,
            "model": R["model"],
            "effort": R["effort"],
            "instrument": instrument,
            "set": set_,
            "pass": ps,
            "run": run,
            "attempt": attempt,
            "final_pass": final,
            **settings(rater),
        }
        if not a["bad"]:
            a["ans"]["packet_id"] = packet_id
            keep(res, a, [], meta)
            log(f"{set_} {instrument} {rater} {ps} {packet_id}: ok (run {run}, att {attempt}) in {a['secs']}s, ${a['cost']:.4f}, total ${SPENT['usd']:.2f}")
            return "ok"
        last = f"{len(a['bad'])} invalid replies: {list(a['bad'].items())[:2]}"
        log(f"{set_} {instrument} {rater} {ps} {packet_id} run {run} att {attempt}: {last}")
        tries.append((a, meta))
    usable = [(a, m) for a, m in tries if len(a["bad"]) <= cap]
    if usable:
        a, meta = min(usable, key=lambda t: len(t[0]["bad"]))
        a["ans"]["packet_id"] = packet_id
        keep(res, a, sorted(a["bad"]), meta)
        log(f"{set_} {instrument} {rater} {ps} {packet_id}: kept with {len(a['bad'])} reply(ies) left out")
        return "partial"
    return f"failed: {last}"


def diag(rater: str, set_: str, instrument: str, ps: str) -> None:
    pf = sorted((PACKETS / set_ / "packets" / ps).glob("packet_*.json"))[0]
    packet = json.loads(pf.read_text(encoding="utf-8"))
    dst = RUN_DIR / "internal" / "diagnostics" / f"{time.strftime('%Y%m%d_%H%M%S')}_{rater}_litellm_{set_}_{ps}_{instrument}_{pf.stem}"
    dst.mkdir(parents=True)
    args = call_args(rater, instrument, packet)
    (dst / "call_args.json").write_text(json.dumps(args, ensure_ascii=False, indent=1), encoding="utf-8")
    ctx = {
        "diag": True,
        "set": set_,
        "instrument": instrument,
        "rater": rater,
        "model": RATERS[rater]["model"],
        "effort": RATERS[rater]["effort"],
        "pass": ps,
        "packet": pf.stem,
        "run": 0,
        "attempt": 1,
        "final_pass": False,
        **settings(rater),
    }
    a = one_attempt(rater, instrument, packet, dst / "call", TEST_LEDGER, ctx)
    resp = a.get("resp") or {}
    summary = {k: a.get(k) for k in ("error", "skip", "stop", "fatal", "tries", "statuses", "waits", "secs", "usage", "cost")}
    summary.update({
        "n_invalid_replies": len(a.get("bad") or {}),
        "invalid": a.get("bad"),
        "status": resp.get("status"),
        "model_returned": resp.get("model"),
        "service_tier": resp.get("service_tier"),
        **settings(rater),
        "litellm": LITELLM_VERSION,
        "httpx": httpx.__version__,
        "host_lookups_refused": sorted(set(BLOCKED_HOSTS)),
        "when": time.strftime("%Y-%m-%d %H:%M:%S"),
    })
    (dst / "call.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    log(
        f"diag {rater}: {json.dumps({k: summary[k] for k in ('error', 'stop', 'fatal', 'status', 'statuses', 'waits', 'n_invalid_replies', 'usage', 'cost', 'secs', 'key_file')})} -> {dst.name}"
    )


def iter_pad(seq: list, n: int) -> list:
    return list(seq) + [None] * (n - len(seq))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", action="append", help="set:instrument:rater:pass")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pause-at", type=float, default=None)
    ap.add_argument("--cap", type=float, default=None)
    ap.add_argument("--diag", action="store_true")
    ap.add_argument("--rater", default="luna")
    ap.add_argument("--set", default="val_probes")
    ap.add_argument("--pass", dest="ps", default="C")
    ap.add_argument("--instrument", default="r1")
    args = ap.parse_args()

    bad_env = sorted(k for k in os.environ if FORBIDDEN_ENV.search(k))
    assert not bad_env, f"the environment holds {bad_env}; run with env -i"
    assert importlib.metadata.version("litellm") == LITELLM_VERSION, (
        f"litellm {importlib.metadata.version('litellm')} != pinned {LITELLM_VERSION}"
    )
    litellm.num_retries = 0
    litellm.drop_params = False
    litellm.suppress_debug_info = True
    assert not (litellm.callbacks or litellm.success_callback or litellm.failure_callback), "LiteLLM callbacks must be empty"

    raters = {args.rater} if args.diag else {spec.split(":")[2] for spec in args.job or []}
    assert raters and raters <= set(RATERS), f"unknown rater in {sorted(raters)}"
    providers = {provider(r) for r in raters}
    assert len(providers) == 1
    cap = recorded_cap(next(iter(providers)))
    if args.cap is not None:
        assert args.cap <= cap
        cap = args.cap
    LIMITS.update({"pause": args.pause_at if args.pause_at is not None else cap, "cap": cap})
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    TEST_LEDGER.parent.mkdir(parents=True, exist_ok=True)
    SPENT["usd"] = spent_so_far(providers)

    if args.diag:
        assert args.rater in RATERS and args.instrument in INSTRUMENTS
        key(args.rater)
        diag(args.rater, args.set, args.instrument, args.ps)
        log(f"spent so far ${SPENT['usd']:.4f} (cap ${LIMITS['cap']:.2f})")
        return

    assert args.job, "give --job or --diag"
    per_spec = []
    for spec in args.job:
        set_, instrument, rater, ps = spec.split(":")
        assert rater in RATERS and instrument in INSTRUMENTS, spec
        key(rater)
        pk = sorted(p.stem for p in (PACKETS / set_ / "packets" / ps).glob("packet_*.json"))
        per_spec.append([(set_, instrument, rater, ps, x) for x in (pk[: args.limit] if args.limit else pk)])
    jobs = [j for group in zip(*[iter_pad(g, max(map(len, per_spec))) for g in per_spec]) for j in group if j]
    log(
        f"{len(jobs)} packets to consider, {args.workers} workers, ${SPENT['usd']:.2f} spent so far "
        f"(pause ${LIMITS['pause']:.2f}, cap ${LIMITS['cap']:.2f}); key file {key_file(next(iter(raters)))}"
    )
    outcomes: dict[tuple, str] = {}
    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for j, out in zip(jobs, ex.map(run_one, jobs)):
            outcomes[j] = out
    failed = [j for j, o in outcomes.items() if o.startswith("failed") and not stopped(j[2])]
    if failed:
        log(f"{len(failed)} packets with nothing kept; final pass")
        with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
            for j, out in zip(failed, ex.map(lambda j: run_one(j, final=True), failed)):
                outcomes[j] = out
    counts: dict[str, int] = {}
    for o in outcomes.values():
        counts[o.split(":")[0]] = counts.get(o.split(":")[0], 0) + 1
    log(f"done: {counts}; spent ${SPENT['usd']:.2f}; stopped: {STOP}; host lookups refused: {sorted(set(BLOCKED_HOSTS)) or 'none'}")
    if STOP or any(k.startswith("failed") for k in counts):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
