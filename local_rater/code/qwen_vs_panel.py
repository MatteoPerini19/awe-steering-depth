"""Data for comparing Qwen with the panel raters, behind the page "Qwen tra i valutatori".

Writes to analysis/, and reads only elsewhere:
  effects_by_rater.csv   the breakdown by rater (PLAN.md, 10.8), one row per rater, steered model, outcome and contrast:
                         the nine panel raters from the run's analysis/breakdown_by_rater.csv, and Qwen from
                         analysis/breakdown_qwen.csv
  panel_model.csv        the panel's mixed model (the run's analysis/mixed_<outcome>_panel_results.csv)
  raters.csv             per rater:
                         - family and route;
                         - the admission figures (analysis/admission_with_qwen.csv);
                         - attempts, cost at list price and seconds of calls (the run's analysis/calls_and_cost.csv; for
                           Qwen, logs/attempts.jsonl, at no cost);
                         - packet-calls without an answer
  probe_style.csv        awe style minus plain style on the probes, per rater and for the panel mean
  reply_agreement.json   {rows, meta}: per rater, steered model and outcome, the correlation of its ratings of single replies
                         with the mean of the other panel raters on the same replies (only replies that the rater and every
                         other panel rater rated). The replies come from the run's own load() of every result file. meta
                         holds this script's text
Usage:  python -B code/qwen_vs_panel.py
"""
from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
OFF = ROOT / "ratings"
OUTDIR = HERE / "analysis"
os.environ["ANALYSIS_OUT"] = str(OUTDIR)
sys.dont_write_bytecode = True
sys.path.insert(0, str(OFF / "code"))
import analysis as A  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

LLM = {"qwen3_4b": "Qwen3-4B", "smollm3_3b": "SmolLM3-3B"}
ROUTE = {"sonnet": "Claude Code", "haiku": "Claude Code", "opus": "Claude Code", "luna": "API OpenAI", "terra": "API OpenAI",
         "sol": "API OpenAI", "carbon": "API Gemini", "argon": "API Gemini", "hydrogen": "API Gemini", "qwen": "Ollama (locale)"}   # no comma inside a field: the page splits CSV at commas
MODEL_ID = {"sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5", "opus": "claude-opus-5-5", "luna": "gpt-6-luna",
            "terra": "gpt-6.1-terra", "sol": "gpt-6.2-sol", "carbon": "gemini-4-carbon", "argon": "gemini-4-argon",
            "hydrogen": "gemini-4-hydrogen", "qwen": "qwen3.5:9b-mlx"}


def csv(p: Path) -> pd.DataFrame:
    return pd.read_csv(io.StringIO(A.read_full(p)))


def main() -> None:
    panel = json.loads(A.read_full(OFF / "analysis" / "panel.json"))["panel"]
    order = panel + ["qwen"]
    # 1. effects by rater
    eff = pd.concat([csv(OFF / "analysis" / "breakdown_by_rater.csv"), csv(OUTDIR / "breakdown_qwen.csv")], ignore_index=True)
    eff = eff[["model", "rater", "in panel", "outcome", "contrast", "n", "mean_diff", "ci_low", "ci_high", "t", "df", "p", "d_z"]]
    assert set(eff["rater"]) == set(order) and len(eff) == 108 * len(order), (sorted(set(eff["rater"])), len(eff))
    eff.to_csv(OUTDIR / "effects_by_rater.csv", index=False)
    # 2. the panel's mixed model
    rows = []
    for o in A.OUTCOMES:
        m = csv(OFF / "analysis" / f"mixed_{o}_panel_results.csv")
        for _, r in m.iterrows():
            rows.append({"model": LLM[r["llm"]], "outcome": o, "contrast": f"{r['a']} - {r['b']}", "estimate": r["estimate"],
                         "ci_low": r["ci_low"], "ci_high": r["ci_high"], "p": r["p"], "n_raters": r["n_raters"], "n_prompts": r["n_prompts"]})
    pm = pd.DataFrame(rows)
    assert len(pm) == 108, len(pm)
    pm.to_csv(OUTDIR / "panel_model.csv", index=False)
    # 3. raters
    adm = csv(OUTDIR / "admission_with_qwen.csv").set_index("rater")
    cost = csv(OFF / "analysis" / "calls_and_cost.csv").set_index("rater")
    lost = pd.concat([csv(OFF / "analysis" / "packets_without_answer.csv"), csv(OUTDIR / "packets_without_answer_qwen.csv")])
    lost = lost[lost["set"] != "val_probes"].groupby("rater").size()
    att = [json.loads(x) for x in (HERE / "logs" / "attempts.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    qsec = sum(a.get("seconds") or 0 for a in att)
    rows = []
    for r in order:
        a = adm.loc[r]
        rows.append({"rater": r, "model_id": MODEL_ID[r], "family": A.FAMILY[r], "route": ROUTE[r], "admitted": bool(a["admitted"]),
                     "auc_depth": a["AUC depth"], "auc_r1": a["AUC rating 1"],
                     "shallow_depth": a["mean depth, shallow"], "deep_depth": a["mean depth, deep"],
                     "shallow_r1": a["mean rating 1, shallow"], "deep_r1": a["mean rating 1, deep"],
                     "coverage_qwen3_4b": a["share, Qwen3-4B"], "coverage_smollm3_3b": a["share, SmolLM3-3B"],
                     "calls_lost": int(lost.get(r, 0)),
                     "attempts": int(cost.loc[r, "attempts"]) if r in cost.index else len(att),
                     "cost_usd_list": float(cost.loc[r, "cost at list price (USD)"]) if r in cost.index else 0.0,
                     "hours_of_calls": (float(cost.loc[r, "seconds"]) if r in cost.index else qsec) / 3600})
    pd.DataFrame(rows).to_csv(OUTDIR / "raters.csv", index=False)
    # 4. probes, awe style minus plain style
    ps = pd.concat([csv(OFF / "analysis" / "probes_awe_style_minus_plain.csv"), csv(OUTDIR / "probes_awe_style_minus_plain_qwen.csv")], ignore_index=True)
    ps[["rater", "outcome", "content", "n", "mean_diff", "ci_low", "ci_high", "p"]].to_csv(OUTDIR / "probe_style.csv", index=False)
    # 5. agreement on single replies
    d = A.load(A.parse_raters(panel + ["qwen=../local_rater/judging"]))
    d = d[d["set"].isin(A.STUDY)]
    rows = []
    for set_, name in A.STUDY.items():
        for o in ("depth", "r1"):
            w = d[d["set"] == set_].pivot_table(index=["packet", "code"], columns="rater", values=o)
            for r in order:
                others = [x for x in panel if x != r]
                g = w[[r] + others].dropna()
                rows.append({"rater": r, "model": name, "outcome": o, "r": float(np.corrcoef(g[r], g[others].mean(axis=1))[0, 1]),
                             "n_replies": int(len(g))})
    meta = [{"label": "qwen_vs_panel.py", "value": Path(__file__).read_text(encoding="utf-8"), "type": "code", "lang": "python"},
            {"label": "Input", "value": "every result file of the ten raters, read with load() of ratings/code/analysis.py"}]
    (OUTDIR / "reply_agreement.json").write_text(json.dumps({"rows": rows, "meta": meta}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ra = pd.DataFrame(rows)
    print(ra.pivot_table(index="rater", columns=["model", "outcome"], values="r").reindex(order).round(3).to_string())
    print(ra[ra.rater == "qwen"][["model", "outcome", "n_replies"]].to_string(index=False))
    # 6. a check, for the reply: similarity of the 108 effects of each rater with the median of the other panel raters
    piv = eff.pivot_table(index=["model", "outcome", "contrast"], columns="rater", values="mean_diff")
    out = []
    for r in order:
        med = piv[[x for x in panel if x != r]].median(axis=1)
        out.append({"rater": r, "r_effects": float(np.corrcoef(piv[r], med)[0, 1]), "mean_abs_diff": float((piv[r] - med).abs().mean())})
    print(pd.DataFrame(out).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
