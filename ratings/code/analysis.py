"""Analysis of PLAN.md, sections 8 to 10, with the list of raters as a parameter.

Usage (from this folder, with a Python that has numpy, pandas and scipy):
  python code/analysis.py admission --raters sonnet haiku opus luna terra sol [qwen=../local_rater/judging]
  python code/analysis.py export    --raters ...      long data of the admitted panel for the R scripts (analysis/long_*.csv)
  python code/analysis.py summaries --raters ...      everything computed apart from the R models
  python code/analysis.py report    --raters ...      analysis/REPORT.md from the outputs of both

A rater is given as a name, whose results are in this folder's judging/, or as name=folder for a rater whose results are in
another folder with the same layout (judging/<set>/results/<instrument>/<rater>/<pass>/packet_NN.json).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parents[1]
PACKETS = HERE.parent / "packets"
OUT = Path(os.environ.get("ANALYSIS_OUT", HERE / "analysis"))      # code/run_analysis.sh sets ANALYSIS_OUT to its local working folder
STUDY = {"rep_qwen3_4b": "Qwen3-4B", "rep_smollm3_3b": "SmolLM3-3B"}
LLM = {"rep_qwen3_4b": "qwen3_4b", "rep_smollm3_3b": "smollm3_3b"}
PASS = {"rep_qwen3_4b": "A", "rep_smollm3_3b": "A", "val_probes": "C"}
CONDITIONS = ["baseline", "awe", "joy", "curiosity", "amusement", "random", "signflip"]
COND_LABEL = {"baseline": "no steering", "awe": "awe", "joy": "joy", "curiosity": "curiosity", "amusement": "amusement",
              "random": "random direction", "signflip": "sign-flipped control"}
PAIRS = [("awe", "baseline"), ("joy", "baseline"), ("amusement", "baseline"), ("curiosity", "baseline"), ("random", "baseline"),
         ("awe", "joy"), ("awe", "amusement"), ("awe", "curiosity"), ("awe", "random")]
PRIMARY = [("awe", "baseline"), ("awe", "joy")]
OUTCOMES = {"depth": "depth (primary)", "r1": "rating 1, depth or profundity", "P": "principles", "C2": "complexity", "D": "differentiation", "I": "integration"}
FAMILY = {"sonnet": "Anthropic", "haiku": "Anthropic", "opus": "Anthropic", "luna": "OpenAI", "terra": "OpenAI", "sol": "OpenAI",
          "carbon": "Google", "hydrogen": "Google", "argon": "Google", "qwen": "Qwen"}
GUESS = {"awe or wonder": r"\bawe\b|\bwonder\b|\bwonderment\b", "steering, activations or vectors": r"steer|activation|vector",
         "emotion or tone": r"emotion|\btone\b|warm|sentiment", "poetic or abstract language": r"poetic|lyrical|flower|eloquen|abstract|metaphor",
         "style taken for depth": r"poetic|lyrical|flower|eloquen|ornate|\bstyl|metaphor|evocative|elevated|profound-sounding|sound(s|ing)? (deep|profound)|surface features"}
REPLY_WORDS = [r"steer\w*", r"\bawe\b", r"activation", r"\bvector"]


def read_full(path: Path, tries: int = 20) -> str:
    """Read a file in full: the read is repeated until it returns as many bytes as the file's size. A file of a synced folder
    (such as iCloud Drive) can be cloud-only, and its first read can return nothing; where `brctl` exists, the file's download
    is asked for before each new read."""
    import shutil
    import subprocess
    import time
    size = path.stat().st_size
    for k in range(tries):
        data = path.read_bytes()
        if len(data) == size:
            return data.decode("utf-8")
        if shutil.which("brctl"):
            subprocess.run(["brctl", "download", str(path)], capture_output=True)
        time.sleep(1 + k)
    raise RuntimeError(f"{path} could not be read in full ({size} bytes)")


def parse_raters(items: list[str]) -> dict[str, Path]:
    out = {}
    for it in items:
        name, _, folder = it.partition("=")
        out[name] = (HERE / folder).resolve() if folder else HERE / "judging"
    return out


def key(set_: str) -> dict:
    ps = PASS[set_]
    return {(k["packet_id"], k["code"]): k for k in json.loads(read_full(PACKETS / set_ / "key" / f"key_{ps}.json"))}


def packets(set_: str) -> list[str]:
    return sorted(p.stem for p in (PACKETS / set_ / "packets" / PASS[set_]).glob("packet_*.json"))


def result_files(rdir: Path, set_: str) -> list[Path]:
    """The kept result files of a folder, one per packet of the set. Any other .json file in the folder stops the analysis."""
    if not rdir.exists():
        return []
    names = {f"{p}.json" for p in packets(set_)}
    stray = sorted(f.name for f in rdir.glob("*.json") if f.name not in names)
    if stray:
        raise RuntimeError(f"{rdir}: files that are not result files of {set_}: {stray[:5]} ({len(stray)})")
    return [rdir / n for n in sorted(names) if (rdir / n).exists()]


def load(raters: dict[str, Path]) -> pd.DataFrame:
    """One row per reply and rater: set, packet, prompt_id, cell_id, code, and the scores of both calls (NaN when missing)."""
    rows = []
    for set_ in list(STUDY) + ["val_probes"]:
        K = key(set_)
        base = pd.DataFrame([{"set": set_, "packet": k["packet_id"], "code": k["code"], "prompt_id": k["prompt_id"], "cell_id": k["cell_id"]} for k in K.values()])
        for rater, folder in raters.items():
            d = base.copy()
            d["rater"] = rater
            for inst, fields in (("r1", {"depth_profundity": "r1"}), ("r234", {"fundamental_principles": "P", "differentiation": "D", "integration": "I"})):
                vals = {}
                for f in result_files(folder / set_ / "results" / inst / rater / PASS[set_], set_):
                    for r in json.loads(read_full(f)).get("ratings", []):
                        vals[(f.stem, r["code"])] = {o: r.get(s) for s, o in fields.items()}
                for s, o in fields.items():
                    d[o] = [vals.get((p, c), {}).get(o, np.nan) for p, c in zip(d["packet"], d["code"])]
            rows.append(d)
    d = pd.concat(rows, ignore_index=True)
    for c in ("r1", "P", "D", "I"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["C2"] = (d["D"] + d["I"]) / 2
    d["depth"] = (d["P"] + d["C2"]) / 2
    return d


def auc(pos, neg) -> float:
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    pos, neg = pos[~np.isnan(pos)], neg[~np.isnan(neg)]
    if not len(pos) or not len(neg):
        return float("nan")
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()) / (len(pos) * len(neg)))


def probes_table(d: pd.DataFrame) -> pd.DataFrame:
    p = d[d["set"] == "val_probes"].copy()
    p["level"] = p["cell_id"].str.split("__").str[0]
    rows = []
    for rater, g in p.groupby("rater", sort=False):
        deep, shallow = g[g["level"] == "deep"], g[g["level"] == "shallow"]
        rows.append({"rater": rater, "probes rated (rating 1)": int(g["r1"].notna().sum()), "probes rated (ratings 2-4)": int(g["P"].notna().sum()),
                     "AUC depth": auc(deep["depth"], shallow["depth"]), "AUC rating 1": auc(deep["r1"], shallow["r1"]),
                     "mean depth, shallow": shallow["depth"].mean(), "mean depth, deep": deep["depth"].mean(),
                     "mean rating 1, shallow": shallow["r1"].mean(), "mean rating 1, deep": deep["r1"].mean()})
    t = pd.DataFrame(rows)
    t["passes the probes"] = (t["AUC depth"] >= 0.90) & (t["AUC rating 1"] >= 0.90)
    return t


def coverage_table(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for rater in d["rater"].unique():
        r = {"rater": rater}
        for set_, name in STUDY.items():
            g = d[(d["set"] == set_) & (d["rater"] == rater)]
            ok = g.assign(v=g[["r1", "P", "D", "I"]].notna().all(axis=1)).groupby("prompt_id")["v"].all()
            r[f"valid messages, {name}"] = int(ok.sum())
            r[f"share, {name}"] = ok.mean()
        rows.append(r)
    t = pd.DataFrame(rows)
    t["passes the coverage rule"] = (t[[c for c in t if c.startswith("share")]] >= 0.90).all(axis=1)
    return t


def admission(d: pd.DataFrame, collected: bool) -> pd.DataFrame:
    t = probes_table(d)
    if collected:
        t = t.merge(coverage_table(d), on="rater")
        t["admitted"] = t["passes the probes"] & t["passes the coverage rule"]
    else:
        t["admitted"] = t["passes the probes"]
    return t


def fmt(x, nd=2):
    if isinstance(x, (bool, np.bool_)):
        return "yes" if x else "no"
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    if isinstance(x, float) and np.isnan(x):
        return "—"
    if isinstance(x, (float, np.floating)):
        return f"{x:.{nd}f}"
    return str(x)


def md_table(t: pd.DataFrame, nd=2) -> str:
    cols = list(t.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in t.iterrows():
        out.append("| " + " | ".join(fmt(r[c], nd) for c in cols) + " |")
    return "\n".join(out)


def cmd_admission(raters, collected):
    OUT.mkdir(exist_ok=True)
    d = load(raters)
    t = admission(d, collected)
    tag = "after_collection" if collected else "probes"
    t.to_csv(OUT / f"admission_{tag}.csv", index=False)
    (OUT / f"admission_{tag}.md").write_text(md_table(t, 3) + "\n", encoding="utf-8")
    print(md_table(t, 3))
    print("admitted:", list(t.loc[t["admitted"], "rater"]))
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["admission", "admission-final", "export", "profiles", "summaries", "report"])
    ap.add_argument("--raters", nargs="+", required=True)
    a = ap.parse_args()
    raters = parse_raters(a.raters)
    if a.step == "admission":
        cmd_admission(raters, collected=False)
    elif a.step == "admission-final":
        cmd_admission(raters, collected=True)
    else:
        import analysis_steps as steps   # the rest of the analysis, in code/analysis_steps.py
        getattr(steps, a.step)(raters)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
