"""Claude raters on the steered models' packets, in the order of PLAN.md, section 6: packet by packet, alternating rep_qwen3_4b
and rep_smollm3_3b; then the final pass. It runs the functions of code/rate.py (run_one, the checks of the working folder and
of the program's version), with at most --workers calls at a time. A usage limit is waited out: the rater
stops, the run waits --wait seconds and resumes it, with nothing changed.

Usage:  python3 code/run_claude.py --raters sonnet haiku opus --workers 2
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import importlib.util
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("rate", HERE / "code" / "rate.py")
rate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rate)
SETS = ("rep_qwen3_4b", "rep_smollm3_3b")


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def jobs_in_order(raters):
    pk = {s: sorted((rate.DS / s / "packets" / rate.PASS.get(s, "A")).glob("packet_*.json")) for s in SETS}
    out = []
    for k in range(max(len(v) for v in pk.values())):
        for s in SETS:
            if k < len(pk[s]):
                for inst in ("r1", "r234"):
                    for r in raters:
                        out.append((r, s, inst, pk[s][k]))
    return out


def run(jobs, workers, final, wait):
    """Run the jobs; a rater stopped by a usage limit is resumed after `wait` seconds. Returns {job: outcome}."""
    done = {}
    todo = list(jobs)
    while todo:
        with cf.ThreadPoolExecutor(workers) as ex:
            for j, res in zip(todo, ex.map(lambda j: rate.run_one(*j, final=final), todo)):
                done[j] = res
        stopped = dict(rate.STOP)
        todo = [j for j in todo if done[j] in ("limit", "stopped")]
        if not todo:
            break
        log(f"usage limit for {sorted(stopped)}: {stopped}; {len(todo)} jobs wait {wait} s and resume")
        time.sleep(wait)
        rate.STOP.clear()
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raters", nargs="+", required=True)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--wait", type=int, default=1800)
    a = ap.parse_args()
    assert all(rate.RATERS[r]["kind"] == "claude" for r in a.raters)
    rate.CFG["claude_auth"] = "login"
    assert rate.empty(rate.WORK["claude"]), f"{rate.WORK['claude']} is not empty"
    rate.program_versions()
    log(f"program: Claude Code {rate.CFG['claude_version']}; claude auth login; raters {a.raters}; {a.workers} workers")
    rate.LEDGER.parent.mkdir(exist_ok=True)
    jobs = jobs_in_order(a.raters)
    res = run(jobs, a.workers, False, a.wait)
    missing = [j for j in jobs if res[j] == "missing"]
    if missing:
        log(f"final pass for {len(missing)} packet(s)")
        res.update(run(missing, a.workers, True, a.wait))
    counts = {}
    for v in res.values():
        counts[v] = counts.get(v, 0) + 1
    log(f"done: {counts}")
    assert rate.empty(rate.WORK["claude"]), f"{rate.WORK['claude']} is not empty after the run"


if __name__ == "__main__":
    main()
