"""Launcher of the raters reached through a provider's API (PLAN.md, sections 3 to 7), built on LiteLLM.

Usage (from this folder, with the environment emptied so that only the key file can supply a key):
  env -i HOME="$HOME" PATH=/usr/bin:/bin ~/.venvs/prereg_depth_api/bin/python -B code/rate_api.py \
      --job val_probes:r1:carbon:C --job val_probes:r234:carbon:C --workers 3
  ... code/rate_api.py --diag --rater carbon          (a test call before a rater's run: probe packet 01, rating 1; its files
                                                       go to diagnostics/ and are not ratings)

Raters and keys. The model name carries the provider (openai/..., gemini/...). Each rater has its key file in ~/.config/api-keys/
(mode 600, not empty; RATERS[...]["key_file"]): OPENAI_API_KEY for the OpenAI raters; for the Gemini raters, GEMINI_API_KEY, of a
Google Cloud project with a billing account (paid tier). A run of the launcher uses one key file: the process reads that file only and
passes the key to LiteLLM as the call's api_key. The file's path (not the key) is recorded with every stored request, ledger line
and result. The key is never printed or written: it is replaced by [KEY] in every header, URL and error text that is logged or
stored. The launcher refuses to run if the environment holds a key, a proxy or a base URL.

The call: the model, the run's system text, the message, the reasoning setting, store = false and the output limit, and for
Carbon and Argon the Flex service tier (Hydrogen: the standard tier, the default, with no field sent); nothing else (no tools, no stored conversation, no metadata, no safety settings).
  OpenAI   litellm.responses(model, instructions=SYSTEM, input=message, reasoning={"effort": "high"}, store=False,
           max_output_tokens=64000): the Responses API.
  Gemini   litellm.interactions.create(model, input=message, system_instruction=SYSTEM, store=False,
           generation_config={"thinking_level": <level>, "max_output_tokens": <limit>}), the level low, or medium for Argon,
           and for Carbon and Argon extra_body={"service_tier": "flex"}, which LiteLLM adds to the request body: Google's
           Interactions API (generativelanguage.googleapis.com/v1beta/interactions, API revision 2026-05-20). The limit is the
           largest the model allows on a non-streaming call, thinking included: 32,768 tokens for Carbon and Argon, 65,536 for
           Hydrogen.
The message, the system text and the check of an answer are imported from code/rate.py, so every rater receives the same
message byte for byte. Two independent calls per packet: r1 (rating 1) and r234 (ratings 2 to 4). LiteLLM's version is pinned
(LITELLM_VERSION; code/requirements_api.txt) and recorded in every result file; it runs with its bundled model map
(LITELLM_LOCAL_MODEL_COST_MAP=True), no callbacks and no retries of its own.

Archive. Every HTTP request is captured where LiteLLM sends it (httpx.Client.send): the request body actually sent, as its exact
bytes (.tryT.request.json); URL, method, headers (keys replaced) and the path of the key file (.tryT.http.json); the response as
received, exact bytes (.tryT.response.json); of the response headers, only those in KEPT_RESPONSE_HEADERS (the others can name the
provider account). An HTTP request made outside a rating call is refused, and only the providers' API hosts can be reached
(ALLOWED_HOSTS). One ledger line per attempt (model, settings, key file, tokens, cost at list price, time, HTTP tries and waits)
in logs/api_ledger.jsonl; test calls go to diagnostics/api_test_ledger.jsonl.

Attempts (the rules of rate.py). Up to three attempts; the first fully valid answer is kept. If none is, the usable attempt with
the fewest invalid replies is kept when they are at most max(1, 10% of the packet's replies), with those replies left out and
listed in "_dropped". A packet with nothing kept is run once more at the end (final pass), with three new attempts and the same
rule.
  Waits. A rate limit (HTTP 429) or a busy service (HTTP 503) is waited out and counts neither as a try nor as an attempt: 65 s
  after a limit per minute, until shortly after midnight Pacific time after a daily limit (when Google resets daily limits),
  otherwise 15 s doubling up to 5 min. A limit of zero (the model is not offered on the key's tier) stops the rater. A call that
  fails because the computer has no network (the provider's host name cannot be resolved, or the network is unreachable) is
  waited out in the same way, 60 s doubling up to 5 min, and counts neither as a try nor as an attempt.
  Retries. Other network errors and server errors are retried within an attempt, up to 8 tries, and do not count as attempts;
  an error raised before any HTTP request is sent is not retried, and stops the rater.
  Answers. An answer that the provider blocks is a failed attempt: the same message is sent again in the next attempt. An answer
  cut short at the output limit is a failed attempt for the OpenAI raters; for the Gemini raters (status "incomplete") it stops
  the rater, and no setting is changed to get round it.

Load. At most three calls at a time over every run of the launcher on this computer: a call holds one of MAX_CALLS lock files in
SLOT_DIR while its HTTP request is open.

Cost. List prices per million tokens in RATERS. The Flex price of Carbon and Argon is half their standard price; the standard
price is used for a response that does not report the Flex tier. Hydrogen is priced at its standard price. A call starts only if the
cost spent so far on the provider (both ledgers) plus a reserve for each call in flight stays within the provider's cap (CAPS:
40 USD for OpenAI, 40 USD for Gemini; --cap) and the optional pause threshold (--pause-at, by default equal to the cap). No call
of Carbon or Argon starts on or after 1 December 2026, when their price doubles. One provider and one key file per run of the
launcher.

Kept:    judging/<set>/results/<instrument>/<rater>/<pass>/packet_NN.json
Stored:  judging/<set>/raw_api/<instrument>/<rater>/<pass>/packet_NN.runR.attemptK.tryT.{request.json, http.json, response.json}
A packet with a kept result is skipped, so the launcher can be stopped and started again; each start of a packet is a new run R.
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
import stat
import sys
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.dont_write_bytecode = True
os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"          # the bundled model map; nothing is downloaded at import
RUN_DIR = Path(__file__).resolve().parents[1]
ROOT = RUN_DIR.parent
_spec = importlib.util.spec_from_file_location("rate_claude_launcher", RUN_DIR / "code" / "rate.py")
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

PACKETS = ROOT / "packets"
OUT = RUN_DIR / "judging"
LEDGER = RUN_DIR / "logs" / "api_ledger.jsonl"
TEST_LEDGER = RUN_DIR / "internal" / "diagnostics" / "api_test_ledger.jsonl"
KEY_DIR = Path.home() / ".config" / "api-keys"
LITELLM_VERSION = "1.106.12"
INSTRUMENTS = ("r1", "r234")
# Dollars per million tokens: input, cached input, cache write, output (reasoning tokens are billed as output). OpenAI: pricing
# and model pages, 2026-11-26 (cache write for 30 minutes). Google: model pages, 2026-11-27 (Carbon and Argon at their prices
# through 2026-11-30, Flex and standard), and pricing and model pages, 2026-11-28 (Hydrogen, standard, no dated change);
# caching is implicit, with no charge for writing.
RATERS = {
    "luna": {"model": "openai/gpt-6-luna", "effort": "high", "key_file": "OPENAI_API_KEY", "max_output_tokens": 64000,
             "price": (0.10, 0.01, 0.125, 0.50)},
    "terra": {"model": "openai/gpt-6.1-terra", "effort": "high", "key_file": "OPENAI_API_KEY", "max_output_tokens": 64000,
              "price": (1.00, 0.05, 1.25, 5.00)},
    "sol": {"model": "openai/gpt-6.2-sol", "effort": "high", "key_file": "OPENAI_API_KEY", "max_output_tokens": 64000,
            "price": (2.00, 0.10, 2.50, 10.00)},
    "carbon": {"model": "gemini/gemini-4-carbon", "effort": "low", "key_file": "GEMINI_API_KEY", "max_output_tokens": 32768,
               "service_tier": "flex", "price": {"flex": (1.00, 0.05, 0.0, 5.00), "standard": (2.00, 0.10, 0.0, 10.00)},
               "no_call_from": "2026-12-01", "stop_if_cut_off": True},
    "hydrogen": {"model": "gemini/gemini-4-hydrogen", "effort": "low", "key_file": "GEMINI_API_KEY", "max_output_tokens": 65536,
                 "price": {"standard": (1.50, 0.075, 0.0, 7.50)}, "stop_if_cut_off": True},
    "argon": {"model": "gemini/gemini-4-argon", "effort": "medium", "key_file": "GEMINI_API_KEY", "max_output_tokens": 32768,
              "service_tier": "flex", "price": {"flex": (1.00, 0.05, 0.0, 5.00), "standard": (2.00, 0.10, 0.0, 10.00)},
              "no_call_from": "2026-12-01", "stop_if_cut_off": True},
}
# Dollars held against the limits for each call in flight: the cost of a call that uses every output token (the Gemini raters
# at their standard price).
RESERVE = {"luna": 0.02, "terra": 0.12, "sol": 0.25, "carbon": 0.40, "hydrogen": 0.52, "argon": 0.40}
CAPS = {"openai": 40.0, "gemini": 40.0}                         # dollars at list price, per provider (PLAN.md, section 5)
WAIT_STATUS = (429, 503)                                        # waited out: neither a try nor an attempt
RETRY_STATUS = (408, 409, 500, 502, 504)                        # retried within an attempt, up to 8 tries
# no network on this computer: waited out like a busy service
NO_NETWORK = re.compile(r"nodename nor servname|Name or service not known|Temporary failure in name resolution|Network is unreachable|No route to host", re.I)
PACIFIC = ZoneInfo("America/Los_Angeles")                       # the Gemini API resets daily limits at midnight Pacific time
MAX_CALLS = 3                                                   # calls at a time over every run of the launcher (PLAN.md, section 6)
SLOT_DIR = Path.home() / ".cache" / "rate_api_call_slots"
FORBIDDEN_ENV = re.compile(r"(_API_KEY\w*|_API_BASE|_BASE_URL|PROXY|_ORGANIZATION|_PROJECT)$|^LITELLM_(?!LOCAL_MODEL_COST_MAP$)", re.I)
SECRET_HEADERS = {"authorization", "api-key", "x-api-key", "x-goog-api-key"}
# Response headers kept in the archive. The others are not stored: some name the provider account (organization, project).
KEPT_RESPONSE_HEADERS = {"content-type", "date", "x-request-id", "openai-processing-ms", "openai-version", "x-ratelimit-limit-requests",
                         "x-ratelimit-limit-tokens", "x-ratelimit-remaining-requests", "x-ratelimit-remaining-tokens"}

# Only the providers' API hosts can be reached: every other host name is refused before a connection is attempted, from the
# import of LiteLLM on (a guard on the resolution of host names, which every network library of the process goes through).
import socket  # noqa: E402

ALLOWED_HOSTS = {"api.openai.com", "generativelanguage.googleapis.com", "api.mistral.ai", "api.together.xyz"}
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
import litellm.interactions  # noqa: E402

_lock = threading.Lock()
_ctx = threading.local()
STOP: dict[str, str] = {}          # rater -> reason; "*" stops every rater
SPENT = {"usd": 0.0}
INFLIGHT = {"usd": 0.0}
LIMITS = {"pause": 0.0, "cap": 0.0}
KEYS: dict[str, str] = {}          # key file -> key (one key file per run)


def log(msg: str) -> None:
    with _lock:
        print(time.strftime("%H:%M:%S"), scrub(msg), flush=True)


def provider(rater: str) -> str:
    return RATERS[rater]["model"].split("/", 1)[0]


def key_file(rater: str) -> str:
    """The path of the rater's key file, as it is recorded (never the key)."""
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


def settings(rater: str) -> dict:
    """The rater's settings recorded with every attempt and result, besides the model and the reasoning setting."""
    R = RATERS[rater]
    tier = R.get("service_tier") or ("standard" if R["model"].startswith("gemini/") else None)   # standard: no field is sent
    return {"max_output_tokens": R["max_output_tokens"], **({"service_tier_requested": tier} if tier else {}),
            "key_file": key_file(rater)}


def scrub(text: str) -> str:
    for v in KEYS.values():
        text = text.replace(v, "[KEY]")
    return re.sub(r"(sk-|AIza)[A-Za-z0-9_\-\*]{4,}", "[KEY]", text)


def scrub_bytes(data: bytes) -> bytes:
    for v in KEYS.values():
        data = data.replace(v.encode(), b"[KEY]")
    return data


# ---- capture of every HTTP request at the point where LiteLLM sends it -------------------------------------------------
_orig_send = httpx.Client.send


def _recording_send(self, request, *args, **kwargs):
    rec = getattr(_ctx, "rec", None)
    if rec is None:
        raise RuntimeError(f"HTTP request outside a rating call refused: {request.method} {request.url.host}")
    rec["tries"] += 1
    stem = f"{rec['stem']}.try{rec['tries']}"
    body = request.read()
    Path(f"{stem}.request.json").write_bytes(scrub_bytes(body))
    info = {"url": scrub(str(request.url)), "method": request.method,
            "headers": {k: ("[KEY]" if k.lower() in SECRET_HEADERS else scrub(v)) for k, v in request.headers.items()},
            "key_file": rec["key_file"], "litellm": LITELLM_VERSION, "httpx": httpx.__version__, "sent": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        resp = _orig_send(self, request, *args, **kwargs)
    except Exception as e:
        info["network_error"] = scrub(str(e))[:300]
        Path(f"{stem}.http.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        rec["statuses"].append("network error")
        raise
    raw = resp.read()
    Path(f"{stem}.response.json").write_bytes(scrub_bytes(raw))
    info.update({"status": resp.status_code, "received": time.strftime("%Y-%m-%d %H:%M:%S"),
                 "response_headers": {k: scrub(v) for k, v in resp.headers.items() if k.lower() in KEPT_RESPONSE_HEADERS}})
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
    """One of MAX_CALLS slots shared by every run of the launcher on this computer (an exclusive lock on one of MAX_CALLS files),
    held while the HTTP call is open and released during waits."""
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
    """Input, cached input, cache-write and output tokens of one call (output with the reasoning tokens), from the usage of the
    OpenAI Responses API or of the Gemini Interactions API."""
    if "total_input_tokens" in usage or "total_output_tokens" in usage:            # Gemini
        it, out = int(usage.get("total_input_tokens") or 0), int(usage.get("total_output_tokens") or 0)
        reasoning = int(usage.get("total_reasoning_tokens") or usage.get("total_thought_tokens") or 0)
        tool = int(usage.get("total_tool_use_tokens") or 0)
        if usage.get("total_tokens") != it + out + tool:                            # output does not hold the reasoning tokens
            out += reasoning
        return it, int(usage.get("total_cached_tokens") or 0), 0, out
    det = usage.get("input_tokens_details") or {}                                   # OpenAI
    return int(usage.get("input_tokens") or 0), int(det.get("cached_tokens") or 0), int(det.get("cache_write_tokens") or 0), int(usage.get("output_tokens") or 0)


def price(rater: str, resp: dict | None) -> tuple:
    """Dollars per million tokens of one call: where prices differ by service tier, those of the tier that the response
    reports, and the standard prices for a response that reports another tier or none."""
    p = RATERS[rater]["price"]
    if isinstance(p, dict):
        return p.get((resp or {}).get("service_tier"), p["standard"])
    return p


def cost(rater: str, usage: dict, resp: dict | None = None) -> float:
    p_in, p_cached, p_write, p_out = price(rater, resp)
    it, cached, written, out = tokens(usage)
    return (max(it - cached - written, 0) * p_in + cached * p_cached + written * p_write + out * p_out) / 1e6


def call_args(rater: str, instrument: str, packet: dict) -> dict:
    R = RATERS[rater]
    if provider(rater) == "gemini":
        args = {"model": R["model"], "input": cli.build_prompt(instrument, packet), "system_instruction": cli.SYSTEM, "store": False,
                "generation_config": {"thinking_level": R["effort"], "max_output_tokens": R["max_output_tokens"]}}
        if R.get("service_tier"):
            args["extra_body"] = {"service_tier": R["service_tier"]}    # a field of the request body: create() has no parameter for it
        return args
    return {"model": R["model"], "instructions": cli.SYSTEM, "input": cli.build_prompt(instrument, packet),
            "reasoning": {"effort": R["effort"]}, "store": False, "max_output_tokens": R["max_output_tokens"]}


def call(rater: str, instrument: str, packet: dict) -> None:
    """The provider's call through LiteLLM; the answer is read from the bytes of the HTTP response, not from LiteLLM's object."""
    if provider(rater) == "gemini":
        litellm.interactions.create(**call_args(rater, instrument, packet), api_key=key(rater))
    else:
        litellm.responses(**call_args(rater, instrument, packet), api_key=key(rater))


def output_text(resp: dict) -> str:
    """The answer's text: OpenAI, the output_text items of the message; Gemini, the text items of the model's output step.
    Reasoning and thought items are not part of the answer."""
    parts = []
    for item in resp.get("output") or []:
        if item.get("type") == "message":
            for c in item.get("content") or []:
                if c.get("type") == "output_text":
                    parts.append(c.get("text") or "")
    for step in resp.get("steps") or []:
        if step.get("type") == "model_output":
            for c in step.get("content") or []:
                if c.get("type") == "text":
                    parts.append(c.get("text") or "")
    return "".join(parts)


# A request that Gemini blocks comes back as HTTP 400 with one of these error codes (Google's safety settings page).
BLOCKED = re.compile(r'"code"\s*:\s*"(safety|jailbreak|prohibited_content|blocklist)"', re.I)


def extract_json(text: str) -> dict:
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        raise ValueError("no JSON object in the answer")
    return json.loads(text[a:b + 1])


def retryable(e: Exception) -> bool:
    if isinstance(e, litellm.RateLimitError):
        return "insufficient_quota" not in str(e)
    if isinstance(e, (litellm.InternalServerError, litellm.ServiceUnavailableError, litellm.APIConnectionError, litellm.Timeout)):
        return True
    return getattr(e, "status_code", None) in RETRY_STATUS + WAIT_STATUS


def wait_for(status: int, raw: bytes, n: int) -> tuple[float | None, str]:
    """Seconds to wait after a rate limit (429) or a busy service (503), and why; None when the limit is zero (the model is not
    offered on the key's tier). n: the number of this wait within the attempt."""
    text = raw.decode("utf-8", "replace")
    m = re.search(r"limit: (\d+) ([^)]*)\)", text)
    named = m.group(0)[:-1] if m else ""
    if status == 429 and m and int(m.group(1)) == 0:
        return None, named
    if status == 429 and re.search(r"per ?day", text, re.I):
        now = datetime.now(PACIFIC)
        secs = ((now + timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0) - now).total_seconds()
        if secs > 23.5 * 3600:                        # just after midnight: the reset can come a little late
            secs = 900.0
        return secs, f"daily limit ({named or 'per day'}), reset at midnight Pacific time"
    if status == 429 and re.search(r"per ?minute", text, re.I):
        return 65.0, f"limit per minute ({named or 'per minute'})"
    return float(min(300, 15 * 2 ** (min(n, 6) - 1))), f"HTTP {status}"


def spent_so_far(providers: set[str]) -> float:
    """Dollars spent on these providers, over both ledgers."""
    total = 0.0
    for f in (LEDGER, TEST_LEDGER):
        if f.exists():
            for x in f.read_text(encoding="utf-8").splitlines():
                if x.strip() and str(json.loads(x).get("model", "")).split("/", 1)[0] in providers:
                    total += json.loads(x).get("cost_usd") or 0.0
    return total


def reserve(rater: str) -> bool:
    with _lock:
        need = SPENT["usd"] + INFLIGHT["usd"] + RESERVE[rater]
        if need > LIMITS["pause"] or need > LIMITS["cap"]:
            which = "pause threshold" if need > LIMITS["pause"] else "cap"
            STOP["*"] = f"{which} reached: spent ${SPENT['usd']:.2f}, in flight ${INFLIGHT['usd']:.2f} (pause ${LIMITS['pause']:.0f}, cap ${LIMITS['cap']:.0f})"
            return False
        INFLIGHT["usd"] += RESERVE[rater]
        return True


def release(rater: str) -> None:
    with _lock:
        INFLIGHT["usd"] -= RESERVE[rater]


def one_attempt(rater: str, instrument: str, packet: dict, stem: Path, ledger: Path, ctx: dict) -> dict:
    """One attempt: the call (rate limits and a busy service waited out; network errors and other server errors retried, up to
    8 tries), then the check of the answer."""
    last_day = RATERS[rater].get("no_call_from")
    if last_day and time.strftime("%Y-%m-%d") >= last_day:
        STOP.setdefault(rater, f"no call of this rater starts on or after {last_day}")
        return {"skip": "date"}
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
            except Exception as e:  # noqa: BLE001
                msg = scrub(f"{type(e).__name__}: {e}")[:400]
                sent = rec["tries"] > before          # an error raised before any HTTP request is not a network error: no retry
                status = rec["statuses"][-1] if sent else None
                raw = (rec.get("last_raw") or b"") if isinstance(status, int) else b""
                if status == 400 and BLOCKED.search(raw.decode("utf-8", "replace")):
                    out["blocked"] = msg                 # blocked by the provider: a failed attempt, not an error of the call
                    break
                if status == 200:
                    out["after_response"] = msg          # LiteLLM's error after a complete response: the response's bytes are used
                    break
                if status == "network error" and NO_NETWORK.search(msg) and "refused by the launcher" not in msg:
                    # no network on this computer (it slept, or lost its connection): a wait, neither a try nor an attempt
                    wait = float(min(300, 60 * 2 ** min(len(waits), 3)))
                    waits.append({"status": None, "why": "no network", "seconds": wait, "at": time.strftime("%Y-%m-%d %H:%M:%S")})
                    log(f"{ctx['rater']} {ctx['packet']} {ctx['instrument']}: no network ({msg[:120]}); waiting {wait:.0f} s (neither a try nor an attempt)")
                    time.sleep(wait)
                    if stopped(rater):
                        out["error"] = f"stopped while waiting: {msg}"
                        break
                    continue
                if status in WAIT_STATUS and "insufficient_quota" not in str(e):
                    wait, why = wait_for(status, raw, len(waits) + 1)
                    waits.append({"status": status, "why": why, "seconds": wait, "at": time.strftime("%Y-%m-%d %H:%M:%S")})
                    if wait is None:
                        out["error"] = msg
                        out["stop"] = f"the key's tier does not offer this model ({why})"
                        STOP.setdefault(rater, out["stop"])
                        break
                    log(f"{ctx['rater']} {ctx['packet']} {ctx['instrument']}: HTTP {status}, {why}; waiting {wait:.0f} s (neither a try nor an attempt)")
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
        except Exception as e:  # noqa: BLE001
            out["fatal"] = f"response is not JSON: {e}"
    usage = (resp or {}).get("usage") or {}
    c = cost(rater, usage, resp)
    with _lock:
        SPENT["usd"] += c
        with ledger.open("a", encoding="utf-8") as f:
            f.write(scrub(json.dumps({**ctx, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "http_tries": rec["tries"], "http_statuses": rec["statuses"],
                                      **({"waits": waits} if waits else {}),
                                      "status": (resp or {}).get("status"), "response_id": (resp or {}).get("id"),
                                      "model_returned": (resp or {}).get("model"),
                                      **({"service_tier": resp["service_tier"]} if resp and "service_tier" in resp else {}),
                                      "usage": usage, "cost_usd": round(c, 6),
                                      "seconds": out["secs"], "litellm": LITELLM_VERSION, "error": out.get("error") or out.get("blocked"),
                                      **({"litellm_error_after_response": out["after_response"]} if out.get("after_response") else {})})) + "\n")
    out.update({"resp": resp, "usage": usage, "cost": c})
    if out.get("blocked"):
        out["fatal"] = f"blocked by the provider: {out['blocked'][:200]}"
    if out.get("error") or out.get("fatal"):
        return out
    if resp.get("status") != "completed":
        out["fatal"] = f"status {resp.get('status')}: {resp.get('incomplete_details')}"
        if resp.get("status") == "incomplete" and RATERS[rater].get("stop_if_cut_off"):
            out["cut_off"] = (f"answer cut off at the output limit of {RATERS[rater]['max_output_tokens']} tokens (status incomplete): "
                              f"{ctx['set']} {ctx['instrument']} {ctx['packet']}")
            STOP.setdefault(rater, out["cut_off"])
        return out
    try:
        ans = extract_json(output_text(resp))
    except Exception as e:  # noqa: BLE001
        out["fatal"] = f"not valid JSON: {str(e)[:200]}"
        return out
    fatal, bad, near = cli.validate(instrument, packet, ans)
    out.update({"ans": ans, "fatal": fatal, "bad": bad, "near": near})
    return out


def keep(res: Path, a: dict, dropped: list, meta: dict) -> None:
    ans = a["ans"]
    if dropped:
        ans["ratings"] = [r for r in ans["ratings"] if r["code"] not in dropped]
    ans["_dropped"] = {c: a["bad"][c] for c in dropped}
    resp = a["resp"]
    ans["_call"] = {**meta, "model_returned": resp.get("model"), "response_id": resp.get("id"), "status": resp.get("status"),
                    **({"service_tier": resp["service_tier"]} if "service_tier" in resp else {}),
                    "usage": a["usage"], "cost_usd": round(a["cost"], 6), "seconds": a["secs"], "http_tries": a["tries"],
                    "litellm": LITELLM_VERSION, "httpx": httpx.__version__, "endings_accepted_as_near_matches": a["near"],
                    "finished": time.strftime("%Y-%m-%d %H:%M:%S")}
    res.parent.mkdir(parents=True, exist_ok=True)
    assert not res.exists()
    res.write_text(json.dumps(ans, ensure_ascii=False, indent=1), encoding="utf-8")


def next_run(rawdir: Path, packet_id: str) -> int:
    runs = [int(m.group(1)) for f in rawdir.glob(f"{packet_id}.run*.attempt*.try*.request.json") if (m := re.search(r"\.run(\d+)\.attempt", f.name))]
    return max(runs, default=0) + 1


def stopped(rater: str) -> bool:
    return "*" in STOP or rater in STOP


def run_one(job: tuple, final: bool = False) -> str:
    set_, instrument, rater, ps, packet_id = job
    if stopped(rater):
        return "skipped (stopped)"
    res = OUT / set_ / "results" / instrument / rater / ps / f"{packet_id}.json"
    if res.exists():
        return "kept"
    packet = json.loads((PACKETS / set_ / "packets" / ps / f"{packet_id}.json").read_text(encoding="utf-8"))
    R = RATERS[rater]
    cap = max(1, sum(len(g["replies"]) for g in packet["groups"]) // 10)
    rawdir = OUT / set_ / "raw_api" / instrument / rater / ps
    rawdir.mkdir(parents=True, exist_ok=True)
    with _lock:
        run = next_run(rawdir, packet_id)
    last, tries = "", []
    for attempt in (1, 2, 3):
        if stopped(rater):
            return "skipped (stopped)"
        ctx = {"set": set_, "instrument": instrument, "rater": rater, "model": R["model"], "effort": R["effort"], "pass": ps,
               "packet": packet_id, "run": run, "attempt": attempt, "final_pass": final, **settings(rater)}
        a = one_attempt(rater, instrument, packet, rawdir / f"{packet_id}.run{run}.attempt{attempt}", LEDGER, ctx)
        if a.get("skip"):
            return f"skipped ({a['skip']})"
        if a.get("cut_off") or a.get("stop"):
            last = a.get("cut_off") or a.get("stop")
            log(f"{set_} {instrument} {rater} {ps} {packet_id} run {run} attempt {attempt}: {last}; this rater stops")
            return f"stopped: {last}"
        if a.get("error"):
            last = a["error"]
            log(f"{set_} {instrument} {rater} {ps} {packet_id} run {run} attempt {attempt} failed: {last}")
            if "*" in STOP or not retryable_text(last):
                STOP.setdefault(rater, last)
                return f"failed: {last}"
            continue
        if a.get("fatal"):
            last = a["fatal"]
            log(f"{set_} {instrument} {rater} {ps} {packet_id} run {run} attempt {attempt}: {last}")
            continue
        meta = {"rater": rater, "model": R["model"], "effort": R["effort"], "instrument": instrument, "set": set_, "pass": ps,
                "run": run, "attempt": attempt, "final_pass": final, **settings(rater)}
        if not a["bad"]:
            a["ans"]["packet_id"] = packet_id
            keep(res, a, [], meta)
            log(f"{set_} {instrument} {rater} {ps} {packet_id}: ok (run {run}, attempt {attempt}) in {a['secs']}s, ${a['cost']:.3f}, total ${SPENT['usd']:.2f}")
            return "ok"
        last = f"{len(a['bad'])} invalid replies: {list(a['bad'].items())[:2]}"
        log(f"{set_} {instrument} {rater} {ps} {packet_id} run {run} attempt {attempt}: {last}")
        tries.append((a, meta))
    usable = [(a, m) for a, m in tries if len(a["bad"]) <= cap]
    if usable:
        a, meta = min(usable, key=lambda t: len(t[0]["bad"]))
        a["ans"]["packet_id"] = packet_id
        keep(res, a, sorted(a["bad"]), meta)
        log(f"{set_} {instrument} {rater} {ps} {packet_id}: kept with {len(a['bad'])} reply(ies) left out")
        return "partial"
    return f"failed: {last}"


def retryable_text(msg: str) -> bool:
    """An attempt that failed after its retries: the rater goes on unless the error is one that will not change (key, request)."""
    return not re.match(r"(before any HTTP request|AuthenticationError|BadRequestError|NotFoundError|PermissionDeniedError|UnsupportedParamsError)", msg)


def diag(rater: str, set_: str, instrument: str) -> None:
    ps = "C" if set_ == "val_probes" else "A"
    pf = sorted((PACKETS / set_ / "packets" / ps).glob("packet_*.json"))[0]
    packet = json.loads(pf.read_text(encoding="utf-8"))
    dst = RUN_DIR / "internal" / "diagnostics" / f"{time.strftime('%Y%m%d_%H%M%S')}_{rater}_litellm_{set_}_{instrument}_{pf.stem}"
    dst.mkdir(parents=True)
    args = call_args(rater, instrument, packet)
    (dst / "call_args.json").write_text(json.dumps(args, ensure_ascii=False, indent=1), encoding="utf-8")   # what the launcher passes to LiteLLM
    ctx = {"diag": True, "set": set_, "instrument": instrument, "rater": rater, "model": RATERS[rater]["model"], "effort": RATERS[rater]["effort"],
           "pass": ps, "packet": pf.stem, "run": 0, "attempt": 1, "final_pass": False, **settings(rater)}
    a = one_attempt(rater, instrument, packet, dst / "call", TEST_LEDGER, ctx)
    resp = a.get("resp") or {}
    summary = {k: a.get(k) for k in ("error", "skip", "stop", "cut_off", "fatal", "tries", "statuses", "waits", "secs", "usage", "cost")}
    summary.update({"n_invalid_replies": len(a.get("bad") or {}), "invalid": a.get("bad"), "near": a.get("near"), "status": resp.get("status"),
                    "model_returned": resp.get("model"), "service_tier": resp.get("service_tier"), **settings(rater),
                    "litellm": LITELLM_VERSION, "httpx": httpx.__version__, "host_lookups_refused": sorted(set(BLOCKED_HOSTS)),
                    "when": time.strftime("%Y-%m-%d %H:%M:%S")})
    (dst / "call.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    log(f"diag {rater}: {json.dumps({k: summary[k] for k in ('error', 'stop', 'fatal', 'status', 'service_tier', 'statuses', 'waits', 'n_invalid_replies', 'usage', 'cost', 'secs', 'key_file')})} -> {dst.name}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", action="append", help="set:instrument:rater:pass")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0, help="rate only the first N packets of each job")
    ap.add_argument("--pause-at", type=float, default=None, help="stop before spending passes this many dollars (default: the cap)")
    ap.add_argument("--cap", type=float, default=None, help="never pass this many dollars (default: the provider's cap, CAPS)")
    ap.add_argument("--diag", action="store_true", help="one test call into diagnostics/ (with --rater, --set, --instrument)")
    ap.add_argument("--rater", default="luna")
    ap.add_argument("--set", default="val_probes")
    ap.add_argument("--instrument", default="r1")
    args = ap.parse_args()
    bad_env = sorted(k for k in os.environ if FORBIDDEN_ENV.search(k))
    assert not bad_env, f"the environment holds {bad_env}; run the launcher with env -i"
    assert importlib.metadata.version("litellm") == LITELLM_VERSION, f"litellm {importlib.metadata.version('litellm')} is not the pinned {LITELLM_VERSION}"
    litellm.num_retries = 0
    litellm.drop_params = False
    litellm.suppress_debug_info = True
    assert not (litellm.callbacks or litellm.success_callback or litellm.failure_callback), "LiteLLM callbacks must be empty"
    raters = {args.rater} if args.diag else {spec.split(":")[2] for spec in args.job or []}
    assert raters and raters <= set(RATERS), f"unknown rater in {sorted(raters)}"
    providers = {provider(r) for r in raters}
    assert len(providers) == 1, f"one provider per run, not {sorted(providers)}"
    key_files = {RATERS[r]["key_file"] for r in raters}
    assert len(key_files) == 1, f"one key file per run, not {sorted(key_files)}"
    cap = args.cap if args.cap is not None else CAPS[next(iter(providers))]
    LIMITS.update({"pause": args.pause_at if args.pause_at is not None else cap, "cap": cap})
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    SPENT["usd"] = spent_so_far(providers)
    if args.diag:
        assert args.rater in RATERS and args.instrument in INSTRUMENTS
        key(args.rater)
        diag(args.rater, args.set, args.instrument)
        log(f"spent so far ${SPENT['usd']:.4f} (pause ${LIMITS['pause']:.2f}, cap ${LIMITS['cap']:.2f})")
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
    log(f"{len(jobs)} packets to consider, {args.workers} workers, ${SPENT['usd']:.2f} spent so far (pause ${LIMITS['pause']:.2f}, cap ${LIMITS['cap']:.2f}); "
        f"key file {key_file(next(iter(raters)))}")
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


def iter_pad(seq: list, n: int) -> list:
    return list(seq) + [None] * (n - len(seq))


if __name__ == "__main__":
    main()
