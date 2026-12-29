"""Claude raters on one set, in the plan's order; waits for usage limits; final pass.
Usage: python3 -B codice/run_claude.py --set sviluppo|prova|prova375 --workers 6"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import importlib.util
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("rate", HERE / "codice" / "rate.py")
rate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rate)
def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def jobs_in_order(set_):
    """prova: r1 and r234 by the three raters, packet by packet; then eq (Sonnet). prova375: r1 and r234. sviluppo: r1 only."""
    pk = rate.packets(set_)
    if set_ == "sviluppo":
        return [(r, set_, "r1", p) for p in pk for r in ("haiku", "sonnet", "opus")]
    out = [(r, set_, i, p) for i in ("r1", "r234") for p in pk for r in ("haiku", "sonnet", "opus")]
    out += [("sonnet", set_, "eq", p) for p in pk if set_ == "prova"]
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
    ap.add_argument("--set", required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--wait", type=int, default=1800)
    a = ap.parse_args()
    rate.CFG["claude_auth"] = "login"
    assert rate.empty(rate.WORK["claude"]), f"{rate.WORK['claude']} is not empty"
    rate.program_versions()
    log(f"program: Claude Code {rate.CFG['claude_version']}; claude auth login; set {a.set}; {a.workers} workers")
    rate.LEDGER.parent.mkdir(exist_ok=True)
    jobs = jobs_in_order(a.set)
    log(f"{len(jobs)} jobs")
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
