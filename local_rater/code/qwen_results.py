"""Qwen's results, computed with the run's own analysis functions.

The functions come from ratings/code/analysis.py and analysis_steps.py, imported read-only. The script
computes the admission to the panel (PLAN.md, section 8) of Qwen beside the panel raters. For Qwen on its own (section 8: "a
rater that is not admitted is reported on its own") it computes:
- the breakdown by rater of section 10.8 (paired differences over messages, as in the run's breakdown_by_rater.csv);
- the replies left out by partial acceptance and the packets without an answer (10.9);
- the probes (10.10).
Frequentist only. The ratings are automated evaluations. The script writes only to this folder's analysis/; the run's module
writes to the folder in ANALYSIS_OUT, which is set to that folder before the import.

Usage:  python -B code/qwen_results.py               Qwen's results, once its collection is complete
        python -B code/qwen_results.py --check sonnet   a test of this script: recompute a panel rater's breakdown and compare
                                                        it with the run's analysis/breakdown_by_rater.csv (no rating of Qwen
                                                        is read)
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
OFF = ROOT / "ratings"
OUTDIR = HERE / "analysis"
os.environ["ANALYSIS_OUT"] = str(OUTDIR)
sys.dont_write_bytecode = True
sys.path.insert(0, str(OFF / "code"))
import analysis as A  # noqa: E402
import analysis_steps as S  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

assert A.OUT == OUTDIR and S.OUT == OUTDIR, (A.OUT, S.OUT)
RATER = "qwen"


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def breakdown(d: pd.DataFrame, rater: str, keep: list) -> pd.DataFrame:
    """The run's breakdown by rater (analysis_steps.summaries, step 3), for one rater."""
    st = d[d["set"].isin(A.STUDY) & (d["rater"] == rater)]
    rows = []
    for (set_, r), g in st.groupby(["set", "rater"], sort=False):
        for o in A.OUTCOMES:
            w = g.groupby(["prompt_id", "cell_id"])[o].mean().unstack("cell_id")
            for a, b in A.PAIRS:
                if a in w and b in w:
                    rows.append({"model": A.STUDY[set_], "rater": r, "in panel": r in keep, "outcome": o, "contrast": f"{a} - {b}", **S._paired(w[a], w[b])})
    return pd.DataFrame(rows)


def left_out(rater: str, folder: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The run's replies left out and packets without an answer (analysis_steps.summaries, steps 4 and 5), for one rater."""
    drop_rows, lost_rows = [], []
    for set_ in list(A.STUDY) + ["val_probes"]:
        K = A.key(set_)
        for inst in ("r1", "r234"):
            rdir = folder / set_ / "results" / inst / rater / A.PASS[set_]
            for pid in A.packets(set_):
                f = rdir / f"{pid}.json"
                if not f.exists():
                    lost_rows.append({"rater": rater, "set": set_, "instrument": inst, "packet": pid})
                    continue
                for code, why in (json.loads(A.read_full(f)).get("_dropped") or {}).items():
                    k = K[(pid, code)]
                    drop_rows.append({"rater": rater, "set": set_, "instrument": inst, "packet": pid, "code": code, "prompt_id": k["prompt_id"],
                                      "condition": k["cell_id"], "why": "; ".join(why)})
    return (pd.DataFrame(drop_rows, columns=["rater", "set", "instrument", "packet", "code", "prompt_id", "condition", "why"]),
            pd.DataFrame(lost_rows, columns=["rater", "set", "instrument", "packet"]))


def probes_style(d: pd.DataFrame, rater: str) -> pd.DataFrame:
    """The run's probes, awe style minus plain style by content (analysis_steps.summaries, step 6), for one rater."""
    p = d[(d["set"] == "val_probes") & (d["rater"] == rater)].copy()
    p["level"], p["style"] = p["cell_id"].str.split("__").str[0], p["cell_id"].str.split("__").str[1]
    rows = []
    for o in ("depth", "r1"):
        for lev in ("shallow", "deep"):
            w = p[p["level"] == lev].groupby(["prompt_id", "style"])[o].mean().unstack("style")
            rows.append({"rater": rater, "outcome": o, "content": lev, **S._paired(w["awe"], w["plain"])})
    return pd.DataFrame(rows)


def check(rater: str) -> None:
    raters = A.parse_raters([rater])
    d = A.load(raters)
    mine = breakdown(d, rater, [rater])
    off = pd.read_csv(io.StringIO(A.read_full(OFF / "analysis" / "breakdown_by_rater.csv")))
    off = off[off["rater"] == rater].reset_index(drop=True)
    assert len(mine) == len(off) > 0, (len(mine), len(off))
    cols = ["n", "mean_diff", "ci_low", "ci_high", "t", "df", "p", "d_z"]
    m = mine[["model", "outcome", "contrast"] + cols].reset_index(drop=True)
    assert (m[["model", "outcome", "contrast"]].values == off[["model", "outcome", "contrast"]].values).all()
    diff = float(np.nanmax(np.abs(m[cols].to_numpy(float) - off[cols].to_numpy(float))))
    print(f"check {rater}: {len(mine)} rows, largest absolute difference from the run's breakdown_by_rater.csv: {diff:.3g}")
    assert diff < 1e-9


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", metavar="RATER")
    a = ap.parse_args()
    if a.check:
        check(a.check)
        return
    panel = json.loads(A.read_full(OFF / "analysis" / "panel.json"))["raters"]
    raters = A.parse_raters(panel + [f"{RATER}=../local_rater/judging"])
    assert raters[RATER] == HERE / "judging", raters[RATER]
    OUTDIR.mkdir(exist_ok=True)
    d = A.load(raters)
    adm = A.admission(d, collected=True)
    keep = list(adm.loc[adm["admitted"], "rater"])
    q = adm[adm["rater"] == RATER].iloc[0]
    adm.to_csv(OUTDIR / "admission_with_qwen.csv", index=False)
    (OUTDIR / "admission_with_qwen.md").write_text(A.md_table(adm, 3) + "\n", encoding="utf-8")
    bd = breakdown(d, RATER, keep)
    bd.to_csv(OUTDIR / "breakdown_qwen.csv", index=False)
    dr, lo = left_out(RATER, raters[RATER])
    dr.to_csv(OUTDIR / "replies_left_out_qwen.csv", index=False)
    lo.to_csv(OUTDIR / "packets_without_answer_qwen.csv", index=False)
    ps = probes_style(d, RATER)
    ps.to_csv(OUTDIR / "probes_awe_style_minus_plain_qwen.csv", index=False)
    # the panel raters' breakdown for the same contrasts, from the run's own file, for comparison
    off = pd.read_csv(io.StringIO(A.read_full(OFF / "analysis" / "breakdown_by_rater.csv")))
    rec = {"written": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "admitted": bool(q["admitted"]), "panel": keep,
           "analysis_code_sha256": {p.name: sha(p) for p in (OFF / "code" / "analysis.py", OFF / "code" / "analysis_steps.py", Path(__file__))},
           "panel_breakdown_sha256": sha(OFF / "analysis" / "breakdown_by_rater.csv")}
    (OUTDIR / "qwen_results_record.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(A.md_table(adm[adm["rater"] == RATER], 3))
    print("admitted:", keep)
    prim = bd[bd["contrast"].isin(["awe - baseline", "awe - joy"])]
    print(prim[["model", "outcome", "contrast", "n", "mean_diff", "ci_low", "ci_high", "t", "df", "p", "d_z"]].to_string(index=False))
    pp = off[off["contrast"].isin(["awe - baseline", "awe - joy"]) & off["outcome"].isin(["depth", "r1"])]
    print("panel raters, same contrasts (from the run's breakdown_by_rater.csv): mean_diff range by model, outcome, contrast")
    print(pp.groupby(["model", "outcome", "contrast"])["mean_diff"].agg(["min", "median", "max"]).to_string())
    print("replies left out:", len(dr), "by condition", dr[dr["set"] != "val_probes"]["condition"].value_counts().to_dict())
    print("packet-calls without an answer:", len(lo), lo.groupby(["set", "instrument"]).size().to_dict())
    print(ps.to_string(index=False))


if __name__ == "__main__":
    main()
