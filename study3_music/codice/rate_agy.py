"""Launcher of the Gemini raters, through Antigravity CLI (agy) on the subscription. Message, validation, attempts and result files are those of
rate.py, imported and not changed; only the call differs. Each call: a new process, an agent with no default prompt and no tools, a neutral folder,
a six-variable environment. The request composed by the program is read from its local record of the conversation and archived beside the answer (<tag>.request.json).
At most ten calls run at a time. A used-up quota stops the rater without counting as an attempt.
Usage: python3 -B codice/rate_agy.py --synth | --run [--set prova | prova375] [--workers 10]"""
import argparse, concurrent.futures as cf, json, os, re, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).parent)); import rate as R; import agy_record as A
NEUTRAL = Path("/Users/Shared/rs_20261228g/ag"); BIN = Path.home() / ".local/bin/agy"; FROZEN = "1.6.4"; CONV = Path.home() / ".gemini/antigravity-cli/conversations"
RATERS = {k: {"kind": "agy", "model": m, "effort": "medium"} for k, m in dict(carbon="gemini-4-carbon-medium", neon="gemini-4-neon-medium", helium="gemini-helium-medium").items()}
LIMIT = re.compile(R.LIMIT_RE.pattern + r"|RESOURCE_EXHAUSTED|quota", re.I)
R.RATERS.update(RATERS); R.MAX_CALLS = 10; R.SLOT_DIR = Path.home() / ".cache/agy_call_slots"; R.LEDGER = R.HERE / "logs/ledger_agy.jsonl"
SYNTH = {"packet_id": "synthetic", "groups": [{"group": 1, "message": "How do I keep basil alive on a windowsill?", "replies": [
    {"code": "K7QXM", "text": "Water it when the top of the soil feels dry, and turn the pot every few days."},
    {"code": "R4WZT", "text": "Basil likes light and warmth. Pinch the tips so it branches, and do not let it flower."}]}]}


def env():
    return {"HOME": str(Path.home()), "USER": os.environ["USER"], "LOGNAME": os.environ.get("LOGNAME", os.environ["USER"]), "PATH": R.SHORT_PATH,
            "PWD": str(NEUTRAL), "CMUX_ANTIGRAVITY_HOOKS_DISABLED": "1"}


def command(r, prompt):
    return [str(BIN.resolve()), "--no-server", "--agent", "rater", "--model", r["model"], "--effort", r["effort"], "--disable-slash-commands",
            "--sandbox", "--settings", '{"useG1Credits": false}', "--output-format", "stream-json", "-p", prompt]


def parse(out):
    """Text, metadata of an answer in the event stream."""
    text, m, steps, delta = None, {}, set(), []
    for line in out.splitlines():
        try: e = json.loads(line)
        except Exception: continue  # noqa: BLE001
        t = e.get("event") or e.get("type"); x = e.get(t) if isinstance(e.get(t), dict) else {}
        if t == "init": m.update(init_model=x.get("model"), init_agent=x.get("agent"), init_tools=x.get("tools"), init_cwd=x.get("cwd"), conversation_id=e.get("conversation_id"))
        elif t == "step_update": steps.add(x.get("step_type")); delta.append(x.get("text_delta") or "")
        elif t == "result": text = x.get("response"); m.update(status=x.get("status"), usage=x.get("usage"), num_turns=x.get("num_turns"), conversation_id=x.get("conversation_id") or m.get("conversation_id"))
    return (text if text is not None else "".join(delta)) or "", {**m, "steps": sorted(s for s in steps if s)}


def call(r, prompt, rawbase):
    with R.call_slot():
        t0 = time.time(); p = subprocess.run(command(r, prompt), capture_output=True, text=True, cwd=NEUTRAL, env=env(), stdin=subprocess.DEVNULL, timeout=1800)
    Path(f"{rawbase}.stdout.jsonl").write_text(p.stdout, encoding="utf-8"); Path(f"{rawbase}.stderr.txt").write_text(p.stderr, encoding="utf-8")
    text, m = parse(p.stdout); m.update(seconds=round(time.time() - t0, 1), rc=p.returncode, cut_off=False, cost_usd_list=None); err = None
    db = CONV / f"{m.get('conversation_id')}.db"
    if db.exists(): Path(f"{rawbase}.request.json").write_text(json.dumps([A.record(b) for b in A.blobs(db)], ensure_ascii=False, indent=1), encoding="utf-8")
    if p.returncode or m.get("status") != "SUCCESS" or not text.strip():
        err = "limit" if LIMIT.search(p.stdout[-3000:] + p.stderr[-3000:]) else f"call error: {(p.stderr or p.stdout)[-200:]}"
    return text, m, err


R.call_claude = call


def main():
    a = argparse.ArgumentParser(); a.add_argument("--synth", action="store_true"); a.add_argument("--run", action="store_true"); a.add_argument("--set", default="prova"); a.add_argument("--workers", type=int, default=10); a = a.parse_args()
    v = subprocess.run([str(BIN), "--version"], capture_output=True, text=True, env=env()).stdout.strip(); assert v == FROZEN, v
    R.CFG.update(agy_program=str(BIN.resolve()), agy_version=v)
    assert sorted(x.name for x in NEUTRAL.iterdir()) == [".agents", ".git"]
    if a.synth:
        def one(j):
            k, i = j; d = R.HERE / "internal/diagnostics" / f"{time.strftime('%Y%m%d_%H%M%S')}_{k}_agy_synth_{i}"; d.mkdir(parents=True); q = R.build_prompt("prova", i, SYNTH)
            (d / "prompt.txt").write_text(q, encoding="utf-8"); t, m, e = call(RATERS[k], q, d / "call"); print(k, i, e, json.dumps(m), t, flush=True)
        with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, [(k, i) for k in RATERS for i in ("r1", "r234")]))
    if a.run:
        while True:
            R.STOP.clear(); jobs = [(k, a.set, i, p) for p in R.packets(a.set) for i in ("r1", "r234") for k in RATERS]
            with cf.ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(lambda j: R.run_one(*j), jobs))
            miss = [j for j, x in zip(jobs, res) if x == "missing"]
            if miss and not R.STOP:
                with cf.ThreadPoolExecutor(a.workers) as ex: res += list(ex.map(lambda j: R.run_one(*j, final=True), miss))
            print({k: res.count(k) for k in sorted(set(res))}, "stopped:", R.STOP, flush=True)
            if not R.STOP: break
            time.sleep(1800)
    assert sorted(x.name for x in NEUTRAL.iterdir()) == [".agents", ".git"]


if __name__ == "__main__": main()
