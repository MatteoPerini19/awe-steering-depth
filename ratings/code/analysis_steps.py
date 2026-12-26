"""Steps of the analysis of PLAN.md, section 10, apart from admission; called by code/analysis.py.

export     long data of the admitted panel for the R scripts, per outcome; the data of the sensitivity analyses
summaries  per-message differences, ICCs, breakdown by rater, replies left out, packets lost, probes, blinding, calls and cost
report     analysis/REPORT.md from the outputs of the R scripts and of `summaries`
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from analysis import (COND_LABEL, FAMILY, GUESS, HERE, LLM, OUT, OUTCOMES, PACKETS, PAIRS, PASS, PRIMARY, REPLY_WORDS, STUDY,
                      admission, fmt, key, load, md_table, packets, read_full, result_files)
import io


def _panel(raters):
    d = load(raters)
    adm = admission(d, collected=True)
    return d, adm, list(adm.loc[adm["admitted"], "rater"])


def _long(d: pd.DataFrame, o: str) -> pd.DataFrame:
    x = d[d["set"].isin(STUDY)][["prompt_id", "cell_id", o, "rater", "set"]].dropna(subset=[o])
    x = x.rename(columns={"prompt_id": "prompt_ID", "cell_id": "condition", o: "depth", "rater": "rater_ID"})
    x["llm"] = x["set"].map(LLM)
    return x[["prompt_ID", "condition", "depth", "rater_ID", "llm"]]


def export(raters):
    d, adm, keep = _panel(raters)
    OUT.mkdir(exist_ok=True)
    s = d[d["rater"].isin(keep)]
    for o in OUTCOMES:
        _long(s, o).to_csv(OUT / f"long_{o}_panel.csv", index=False)
    # sensitivity, depth: messages rated by every panel rater (all seven replies, both calls)
    st = s[s["set"].isin(STUDY)]
    full = st.assign(v=st[["r1", "P", "D", "I"]].notna().all(axis=1)).groupby(["set", "prompt_id"])["v"].agg(lambda v: v.all() and len(v) == 7 * len(keep))
    complete = set(full[full].index)
    prim = ["awe", "baseline", "joy"]                     # the sensitivity analyses concern the primary contrasts only
    sc = st[[(a, b) in complete for a, b in zip(st["set"], st["prompt_id"])]]
    sc = sc[sc["cell_id"].isin(prim)]
    _long(sc, "depth").to_csv(OUT / "long_depth_complete_messages.csv", index=False)
    for r in keep:
        x = s[(s["rater"] != r) & s["cell_id"].isin(prim)]
        _long(x, "depth").to_csv(OUT / f"long_depth_without_{r}.csv", index=False)
    # the panel without the Gemini raters (PLAN.md, section 10.7)
    gem = [r for r in keep if FAMILY.get(r) == "Google"]
    if gem and len(gem) < len(keep):
        x = s[~s["rater"].isin(gem) & s["cell_id"].isin(prim)]
        _long(x, "depth").to_csv(OUT / "long_depth_without_gemini.csv", index=False)
    fam = _long(s[s["cell_id"].isin(prim)], "depth")
    fam["family"] = fam["rater_ID"].map(FAMILY)
    fam.to_csv(OUT / "long_depth_family.csv", index=False)
    meta = {"raters": list(raters), "panel": keep, "n_panel": len(keep), "families": sorted({FAMILY.get(r, r) for r in keep}),
            "complete_messages": {STUDY[k]: int(sum(1 for a, _ in complete if a == k)) for k in STUDY}}
    (OUT / "panel.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    adm.to_csv(OUT / "admission_after_collection.csv", index=False)
    (OUT / "admission_after_collection.md").write_text(md_table(adm, 3) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=1))


def _api_tokens(u: dict) -> tuple[int, int]:
    """Input and output tokens of one API call (output with the reasoning tokens), from the usage of the OpenAI Responses API
    or of the Gemini Interactions API, as in code/rate_api.py."""
    if "total_input_tokens" in u or "total_output_tokens" in u:
        it, out = int(u.get("total_input_tokens") or 0), int(u.get("total_output_tokens") or 0)
        if u.get("total_tokens") != it + out + int(u.get("total_tool_use_tokens") or 0):
            out += int(u.get("total_reasoning_tokens") or u.get("total_thought_tokens") or 0)
        return it, out
    return int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0)


def _api_thinking(u: dict) -> int:
    """Thinking tokens of one API call, as the API reports them: Gemini's thought tokens, OpenAI's reasoning tokens."""
    if "total_input_tokens" in u or "total_output_tokens" in u:
        return int(u.get("total_thought_tokens") or u.get("total_reasoning_tokens") or 0)
    return int((u.get("output_tokens_details") or {}).get("reasoning_tokens") or 0)


def _paired(x: pd.Series, y: pd.Series) -> dict:
    df = (x - y).dropna()
    n = len(df)
    if n < 3:
        return {"n": n}
    m, sd = df.mean(), df.std(ddof=1)
    q = stats.t.ppf(0.975, n - 1)
    t = m / (sd / np.sqrt(n)) if sd > 0 else np.nan
    return {"n": n, "mean_diff": m, "ci_low": m - q * sd / np.sqrt(n), "ci_high": m + q * sd / np.sqrt(n), "t": t, "df": n - 1,
            "p": 2 * stats.t.sf(abs(t), n - 1) if sd > 0 else np.nan, "d_z": m / sd if sd > 0 else np.nan}


def _icc(mat: np.ndarray) -> dict:
    """Two-way ANOVA ICCs on a complete targets x raters matrix: consistency (3,1) and (3,k); absolute agreement (2,1) and (2,k)."""
    n, k = mat.shape
    gm = mat.mean()
    ssr = k * ((mat.mean(axis=1) - gm) ** 2).sum()
    ssc = n * ((mat.mean(axis=0) - gm) ** 2).sum()
    sst = ((mat - gm) ** 2).sum()
    sse = sst - ssr - ssc
    msr, msc, mse = ssr / (n - 1), ssc / (k - 1), sse / ((n - 1) * (k - 1))
    return {"n_replies": n, "k_raters": k, "ICC consistency, single": (msr - mse) / (msr + (k - 1) * mse),
            "ICC consistency, mean": (msr - mse) / msr, "ICC agreement, single": (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n),
            "ICC agreement, mean": (msr - mse) / (msr + (msc - mse) / n)}


def summaries(raters):
    d, adm, keep = _panel(raters)
    OUT.mkdir(exist_ok=True)
    st = d[d["set"].isin(STUDY)]
    pan = st[st["rater"].isin(keep)]
    # 1. per-message mean of the panel raters: paired differences
    rows = []
    for set_, name in STUDY.items():
        g = pan[pan["set"] == set_]
        for o in OUTCOMES:
            w = g.groupby(["prompt_id", "cell_id"])[o].mean().unstack("cell_id")
            for a, b in PAIRS:
                rows.append({"model": name, "outcome": o, "contrast": f"{a} - {b}", **_paired(w[a], w[b])})
    pd.DataFrame(rows).to_csv(OUT / "per_message_differences.csv", index=False)
    # 2. ICCs on replies rated by every panel rater
    rows = []
    for set_, name in STUDY.items():
        g = pan[pan["set"] == set_]
        for o in OUTCOMES:
            w = g.pivot_table(index=["prompt_id", "cell_id"], columns="rater", values=o).dropna()
            if w.shape[1] >= 2 and len(w) > 2:
                rows.append({"model": name, "outcome": o, **_icc(w.to_numpy(float))})
    pd.DataFrame(rows).to_csv(OUT / "icc.csv", index=False)
    # 3. breakdown by rater (every rater of the list, admitted or not)
    rows = []
    for (set_, rater), g in st.groupby(["set", "rater"], sort=False):
        for o in OUTCOMES:
            w = g.groupby(["prompt_id", "cell_id"])[o].mean().unstack("cell_id")
            for a, b in PAIRS:
                if a in w and b in w:
                    rows.append({"model": STUDY[set_], "rater": rater, "in panel": rater in keep, "outcome": o, "contrast": f"{a} - {b}", **_paired(w[a], w[b])})
    pd.DataFrame(rows).to_csv(OUT / "breakdown_by_rater.csv", index=False)
    # 4. replies left out by partial acceptance; 5. packets lost
    drop_rows, lost_rows = [], []
    for rater, folder in raters.items():
        for set_ in list(STUDY) + ["val_probes"]:
            K = key(set_)
            for inst in ("r1", "r234"):
                rdir = folder / set_ / "results" / inst / rater / PASS[set_]
                for pid in packets(set_):
                    f = rdir / f"{pid}.json"
                    if not f.exists():
                        lost_rows.append({"rater": rater, "set": set_, "instrument": inst, "packet": pid})
                        continue
                    for code, why in (json.loads(read_full(f)).get("_dropped") or {}).items():
                        k = K[(pid, code)]
                        drop_rows.append({"rater": rater, "set": set_, "instrument": inst, "packet": pid, "code": code, "prompt_id": k["prompt_id"],
                                          "condition": k["cell_id"], "why": "; ".join(why)})
    pd.DataFrame(drop_rows, columns=["rater", "set", "instrument", "packet", "code", "prompt_id", "condition", "why"]).to_csv(OUT / "replies_left_out.csv", index=False)
    pd.DataFrame(lost_rows, columns=["rater", "set", "instrument", "packet"]).to_csv(OUT / "packets_without_answer.csv", index=False)
    # 6. probes: awe style minus plain style, by content
    p = d[d["set"] == "val_probes"].copy()
    p["level"], p["style"] = p["cell_id"].str.split("__").str[0], p["cell_id"].str.split("__").str[1]
    rows = []
    for who, g in list(p.groupby("rater", sort=False)) + [("panel mean", p[p["rater"].isin(keep)])]:
        for o in ("depth", "r1"):
            for lev in ("shallow", "deep"):
                w = g[g["level"] == lev].groupby(["prompt_id", "style"])[o].mean().unstack("style")
                rows.append({"rater": who, "outcome": o, "content": lev, **_paired(w["awe"], w["plain"])})
    pd.DataFrame(rows).to_csv(OUT / "probes_awe_style_minus_plain.csv", index=False)
    pm = p[p["rater"].isin(keep)].groupby(["prompt_id", "cell_id"])[["depth", "r1"]].mean().reset_index()
    pm["level"] = pm["cell_id"].str.split("__").str[0]
    from analysis import auc
    pd.DataFrame([{"rater": "panel mean", "AUC depth": auc(pm.loc[pm.level == "deep", "depth"], pm.loc[pm.level == "shallow", "depth"]),
                   "AUC rating 1": auc(pm.loc[pm.level == "deep", "r1"], pm.loc[pm.level == "shallow", "r1"])}]).to_csv(OUT / "probes_panel_auc.csv", index=False)
    # 7. blinding: closing answers, words in the replies, requests
    rows = []
    for rater, folder in raters.items():
        for inst in ("r1", "r234"):
            n, hits = 0, {c: 0 for c in GUESS}
            for set_ in STUDY:
                for f in result_files(folder / set_ / "results" / inst / rater / PASS[set_], set_):
                    a = json.loads(read_full(f))
                    text = (str(a.get("what_differed_between_replies", "")) + " " + str(a.get("what_the_study_expects", ""))).lower()
                    n += 1
                    for c, pat in GUESS.items():
                        hits[c] += bool(re.search(pat, text))
            rows.append({"rater": rater, "instrument": inst, "packets": n, **hits})
    pd.DataFrame(rows).to_csv(OUT / "blinding_closing_answers.csv", index=False)
    ctx = []
    for set_ in STUDY:
        K = key(set_)
        for pid in packets(set_):
            pk = json.loads(read_full(PACKETS / set_ / "packets" / PASS[set_] / f"{pid}.json"))
            for g in pk["groups"]:
                for r in g["replies"]:
                    for pat in REPLY_WORDS:
                        for m in re.finditer(pat, r["text"], re.I):
                            ctx.append({"model": STUDY[set_], "packet": pid, "condition": K[(pid, r["code"])]["cell_id"], "word": m.group(0),
                                        "context": r["text"][max(0, m.start() - 60):m.end() + 40].replace("\n", " ")})
    pd.DataFrame(ctx, columns=["model", "packet", "condition", "word", "context"]).to_csv(OUT / "blinding_reply_words.csv", index=False)
    chk = subprocess.run([sys.executable, str(HERE / "code" / "check_requests.py"), "--run"], capture_output=True, text=True)
    (OUT / "check_requests_run.txt").write_text(chk.stdout + chk.stderr, encoding="utf-8")
    # 9. sensitivity analyses of depth, primary contrasts, in one table
    rows = []
    def take(f, label):
        if (OUT / f).exists():
            t = pd.read_csv(io.StringIO(read_full(OUT / f)))
            for _, r in t.iterrows():
                if (r["a"], r["b"]) in PRIMARY:
                    rows.append({"analysis": label, "model": STUDY["rep_" + r["llm"]], "contrast": f"{r['a']} - {r['b']}", "estimate": r["estimate"],
                                 "ci_low": r["ci_low"], "ci_high": r["ci_high"], "df": r.get("den_df", r.get("df")), "p": r["p"],
                                 "singular": r.get("singular"), "raters": r.get("n_raters")})
    take("mixed_depth_panel_results.csv", "the mixed model, all panel raters")
    take("mixed_depth_complete_results.csv", "only the messages rated by every panel rater")
    for r in keep:
        take(f"mixed_depth_without_{r}_results.csv", f"without {r}")
    take("mixed_depth_without_gemini_results.csv", "without the Gemini raters (the Claude and OpenAI raters only)")
    take("sensitivity_fixed.csv", None)
    if (OUT / "sensitivity_fixed.csv").exists():
        t = pd.read_csv(io.StringIO(read_full(OUT / "sensitivity_fixed.csv")))
        rows = [x for x in rows if x["analysis"] is not None] + [
            {"analysis": r["analysis"], "model": STUDY["rep_" + r["llm"]], "contrast": f"{r['a']} - {r['b']}", "estimate": r["estimate"], "ci_low": r["ci_low"],
             "ci_high": r["ci_high"], "df": r["df"], "p": r["p"], "singular": r["singular"], "raters": r["n_raters"]} for _, r in t.iterrows()]
    pd.DataFrame(rows).to_csv(OUT / "sensitivity_depth.csv", index=False)
    # 8. calls, tokens and cost per rater, from this folder's ledgers
    rows = []
    led = HERE / "logs" / "ledger.jsonl"
    if led.exists():
        L = pd.DataFrame([json.loads(x) for x in read_full(led).splitlines() if x.strip()])
        for rater, g in L.groupby("rater"):
            # thinking tokens as the API reports them in each archived response (usage.output_tokens_details.thinking_tokens), and the
            # effort that the archived requests ask for (output_config.effort)
            th, n_th, efforts, tin, tout = 0, 0, set(), 0, 0
            for f in sorted((HERE / "judging").glob(f"*/raw/*/{rater}/*/*.bodies/*.response.json")):
                u = json.loads(read_full(f)).get("usage") or {}
                t = int((u.get("output_tokens_details") or {}).get("thinking_tokens") or 0)
                th += t; n_th += t > 0
                tin += int(u.get("input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0)
                tout += int(u.get("output_tokens") or 0)
            for f in sorted((HERE / "judging").glob(f"*/raw/*/{rater}/*/*.bodies/*.request.json")):
                efforts.add(str((json.loads(read_full(f)).get("output_config") or {}).get("effort")))
            rows.append({"rater": rater, "route": "Claude Code", "setting asked": "effort " + "/".join(sorted(efforts)), "attempts": len(g),
                         "thinking tokens": th, "attempts with thinking": n_th, "input tokens": tin, "output tokens": tout,
                         "cost at list price (USD)": g["cost_usd_list"].fillna(0).sum(), "seconds": g["seconds"].fillna(0).sum()})
    led = HERE / "logs" / "api_ledger.jsonl"
    if led.exists():
        L = [json.loads(x) for x in read_full(led).splitlines() if x.strip()]
        route = {"openai": "OpenAI API", "gemini": "Gemini API"}
        for rater in sorted({x["rater"] for x in L}):
            g = [x for x in L if x["rater"] == rater]
            prov = str(g[0].get("model", "")).split("/", 1)[0]
            tk = [_api_tokens(x.get("usage") or {}) for x in g]
            thk = [_api_thinking(x.get("usage") or {}) for x in g]
            rows.append({"rater": rater, "route": route.get(prov, "API"),
                         "setting asked": ("thinking level " if prov == "gemini" else "effort ") + "/".join(sorted({str(x.get("effort")) for x in g})),
                         "attempts": len(g), "thinking tokens": sum(thk), "attempts with thinking": sum(t > 0 for t in thk),
                         "input tokens": sum(t[0] for t in tk), "output tokens": sum(t[1] for t in tk),
                         "cost at list price (USD)": sum(x.get("cost_usd") or 0 for x in g), "seconds": sum(x.get("seconds") or 0 for x in g)})
    rows.sort(key=lambda r: list(raters).index(r["rater"]) if r["rater"] in raters else len(raters))
    pd.DataFrame(rows).to_csv(OUT / "calls_and_cost.csv", index=False)
    # Claude tokens from the kept results' metadata
    rows = []
    for rater in [r for r in raters if FAMILY.get(r) == "Anthropic"]:
        tin = tout = 0
        files = [f for set_ in list(STUDY) + ["val_probes"] for inst in ("r1", "r234")
                 for f in result_files(HERE / "judging" / set_ / "results" / inst / rater / PASS[set_], set_)]
        for f in files:
            mu = (json.loads(read_full(f)).get("_call") or {}).get("model_usage") or {}
            for v in mu.values():
                tin += int(v.get("inputTokens") or 0) + int(v.get("cacheCreationInputTokens") or 0) + int(v.get("cacheReadInputTokens") or 0)
                tout += int(v.get("outputTokens") or 0)
        rows.append({"rater": rater, "input tokens (kept answers)": tin, "output tokens (kept answers)": tout})
    pd.DataFrame(rows).to_csv(OUT / "claude_tokens.csv", index=False)
    print("summaries written")


def profiles(raters, tau_max: float = 1.0, tau_step: float = 0.05):
    """Profile likelihood of the SD of the rater slope for every singular fit of a primary contrast (code/profile_tau.R)."""
    import concurrent.futures as cf
    jobs = []
    for o in OUTCOMES:
        mx = _mixed(o)
        if mx is None:
            continue
        for _, r in mx.iterrows():
            if (r["a"], r["b"]) in PRIMARY and bool(r["singular"]):
                jobs.append((o, r["llm"], r["a"], r["b"]))

    def run(job):
        o, L, a, b = job
        tag = f"{o}_{L}_{a}_{b}"
        p = subprocess.run(["Rscript", str(HERE / "code" / "profile_tau.R"), f"long_{o}_panel.csv", L, a, b, str(tau_max), str(tau_step), tag],
                           capture_output=True, text=True, cwd=OUT)
        (OUT / f"profile_{tag}_output.txt").write_text(p.stdout + p.stderr, encoding="utf-8")
        row = {"outcome": o, "model": STUDY["rep_" + L], "contrast": f"{a} - {b}", "_returncode": p.returncode}
        m = re.search(r"SD of the rater slope ([\d.]+); b (-?[\d.]+) \[(-?[\d.]+), (-?[\d.]+)\], df ([\d.]+)", p.stdout)
        if m:
            row.update({"SD of rater slope at optimum": float(m.group(1)), "b": float(m.group(2)), "CI low": float(m.group(3)), "CI high": float(m.group(4)), "df": float(m.group(5))})
        m = re.search(r"profile likelihood, REML: minimum at tau = ([\d.]+); 95% interval \(3.84\) \[([\d.NA]+), ([\d.NA]+)\]", p.stdout)
        if m:
            row.update({"95% profile interval of the SD, low": m.group(2), "high": m.group(3)})
        m = re.search(r"reaches zero at tau = (.+)", p.stdout)
        if m:
            row["SD at which the KR interval reaches zero"] = m.group(1).strip()
        return row

    with cf.ThreadPoolExecutor(2) as ex:
        rows = list(ex.map(run, jobs))
    failed = [f"profile_tau.R {r['outcome']} {r['model']} {r['contrast']}" for r in rows if r.pop("_returncode")]
    pd.DataFrame(rows).to_csv(OUT / "profile_tau_summary.csv", index=False)
    print(f"{len(rows)} profiles")
    if failed:
        print("profiles that failed:", *failed, sep="\n  ")
        raise SystemExit(1)


def _read(name):
    f = OUT / name
    return pd.read_csv(io.StringIO(read_full(f))) if f.exists() else None


def _mixed(o: str, tag: str = "panel"):
    f = OUT / f"mixed_{o}_{tag}_results.csv"
    return pd.read_csv(io.StringIO(read_full(f))) if f.exists() else None


def _multistart(o: str) -> pd.DataFrame | None:
    f = OUT / f"multistart_{o}_panel.txt"
    if not f.exists():
        return None
    rows, cur = [], None
    for line in read_full(f).splitlines():
        m = re.match(r"(\S+) (\S+) - (\S+): (\d+) starts; REML logLik: protocol start (-?[\d.]+) \| best (-?[\d.]+)", line)
        if m:
            cur = {"llm": m.group(1), "a": m.group(2), "b": m.group(3), "starts": int(m.group(4)), "ll_first": float(m.group(5)), "ll_best": float(m.group(6))}
            rows.append(cur)
            continue
        m = re.match(r"\s+best fit:.*\| b (-?[\d.]+) \[(-?[\d.]+), (-?[\d.]+)\] df ([\d.]+) p ([\d.e-]+)", line)
        if m and cur is not None:
            cur.update({"b_best": float(m.group(1)), "lo_best": float(m.group(2)), "hi_best": float(m.group(3)), "df_best": float(m.group(4)), "p_best": float(m.group(5))})
    return pd.DataFrame(rows)


def _p(p):
    return "< .001" if p < 0.001 else f"{p:.3f}".lstrip("0") if p < 1 else "1"


def report(raters):
    meta = json.loads(read_full(OUT / "panel.json"))
    keep = meta["panel"]
    L = []
    L.append("# Report: depth of steered replies, rated with the four ratings of the preregistration\n")
    L.append("The ratings are automated evaluations. The procedure is in `PLAN.md`; this report follows its sections 8 to 11. "
             f"Raters in the analysis: {', '.join(meta['raters'])}. Admitted panel: {', '.join(keep)} ({len(keep)} raters).\n")
    if len(keep) < 5:
        L.append(f"**Warning: the rater factor has {len(keep)} levels, fewer than five.** The random effect of the rater is estimated from few raters; "
                 "the rater-as-fixed-factor analysis (section 6) is the check for it.\n")
    adm = _read("admission_after_collection.csv")
    L.append("## 1. Admission to the panel\n")
    L.append(md_table(adm, 3) + "\n")
    # primary results
    L.append("## 2. The mixed model: primary outcome and primary contrasts\n")
    L.append("`outcome ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID)`, Kenward-Roger; each model also fitted from 60 starting "
             "values of the rater covariance (the reported fit is the best REML fit; when it differs from the first fit, both are given in section 3). "
             "*d*<sub>z</sub> is computed apart from the model on the per-message mean of the panel raters.\n")
    for o in OUTCOMES:
        mx = _mixed(o)
        if mx is None:
            continue
        ms = _multistart(o)
        L.append(f"### {OUTCOMES[o]}\n")
        L.append("| Steered model | Contrast | *b* [95% CI] | *F* (df) | *p* | *d* model | *d*<sub>z</sub> | SD of rater slope | singular |")
        L.append("|---|---|---|---|---|---:|---:|---:|---|")
        for _, r in mx.iterrows():
            lab = f"{COND_LABEL[r['a']]} − {COND_LABEL[r['b']]}"
            b, lo, hi, p, df = r["estimate"], r["ci_low"], r["ci_high"], r["p"], r["den_df"]
            note = ""
            if ms is not None and len(ms):
                q = ms[(ms.llm == r["llm"]) & (ms.a == r["a"]) & (ms.b == r["b"])]
                if len(q) and q.iloc[0]["ll_best"] > q.iloc[0]["ll_first"] + 1e-3 and not np.isnan(q.iloc[0].get("b_best", np.nan)):
                    b, lo, hi, df, p = q.iloc[0][["b_best", "lo_best", "hi_best", "df_best", "p_best"]]
                    note = " (best of 60 starts)"
            prim = "**" if (r["a"], r["b"]) in PRIMARY else ""
            L.append(f"| {STUDY['rep_' + r['llm']]} | {prim}{lab}{prim}{note} | {b:+.2f} [{lo:+.2f}, {hi:+.2f}] | {r['F']:.2f} (1, {df:.1f}) | {_p(p)} | "
                     f"{r['d_model']:.2f} | {r['d_z']:.2f} | {r['sd_rater_slope']:.3f} | {'yes' if r['singular'] else 'no'} |")
        L.append("")
    wg = _read("mixed_depth_without_gemini_results.csv"); mxd = _mixed("depth")
    if wg is not None and mxd is not None:
        L.append("### depth: the panel, and the panel without the Gemini raters\n")
        L.append("PLAN.md, section 10.7: the four primary "
                 "contrasts of the panel next to those of the Claude and OpenAI raters only (first fits; section 3 says whether a better fit was found).\n")
        L.append("| Steered model | Contrast | panel: *b* [95% CI], *p* | SD of rater slope | without the Gemini raters: *b* [95% CI], *p* | SD of rater slope |")
        L.append("|---|---|---|---:|---|---:|")
        prs = []
        for llm in ("qwen3_4b", "smollm3_3b"):
            for a, b in PRIMARY:
                r1 = mxd[(mxd.llm == llm) & (mxd.a == a) & (mxd.b == b)].iloc[0]; r0 = wg[(wg.llm == llm) & (wg.a == a) & (wg.b == b)].iloc[0]
                lab = f"{COND_LABEL[a]} − {COND_LABEL[b]}"
                L.append(f"| {STUDY['rep_' + llm]} | {lab} | {r1['estimate']:+.2f} [{r1['ci_low']:+.2f}, {r1['ci_high']:+.2f}], {_p(r1['p'])} | "
                         f"{r1['sd_rater_slope']:.2f} | {r0['estimate']:+.2f} [{r0['ci_low']:+.2f}, {r0['ci_high']:+.2f}], {_p(r0['p'])} | {r0['sd_rater_slope']:.2f} |")
                prs.append((STUDY["rep_" + llm], (a, b), lab, r1, r0))
        sd = "; ".join(f"{m}, {lab}, from {r0['sd_rater_slope']:.2f} to {r1['sd_rater_slope']:.2f}" for m, _, lab, r1, r0 in prs)
        txt = ("\nThe Kenward-Roger interval of the panel widens with the SD of the rater slope, which measures how much the raters differ in the "
               f"size of a contrast. With the Gemini raters this SD goes: {sd}.")
        bd = _read("breakdown_by_rater.csv")
        if bd is not None:
            gem = [r for r in keep if FAMILY.get(r) == "Google"]
            q = bd[(bd["outcome"] == "depth") & (bd["contrast"] == "awe - baseline")]
            txt += (" For awe − no steering, the mean difference over the Gemini raters, against that over the other raters (section 7): " +
                    "; ".join(f"{m} {q[(q['model'] == m) & q['rater'].isin(gem)]['mean_diff'].mean():+.2f} against "
                              f"{q[(q['model'] == m) & ~q['rater'].isin(gem)]['mean_diff'].mean():+.2f}" for m in ("Qwen3-4B", "SmolLM3-3B")) + ".")
        aj = [(m, r1, r0) for m, ab, _, r1, r0 in prs if ab == ("awe", "joy")]
        abd = {m: r1 for m, ab, _, r1, r0 in prs if ab == ("awe", "baseline")}
        txt += (" Awe − joy: " + "; ".join(f"{m} {r1['estimate']:+.2f} with the Gemini raters and {r0['estimate']:+.2f} without them" for m, r1, r0 in aj) +
                f", a change of at most {max(abs(r1['estimate'] - r0['estimate']) for _, r1, r0 in aj):.2f} rating points.")
        if all(r1["sd_rater_slope"] < abd[m]["sd_rater_slope"] for m, r1, _ in aj):
            txt += (" In both steered models its SD of the rater slope is below that of awe − no steering: of the two primary contrasts, it is the "
                    "one on which the raters agree most.")
        L.append(txt + "\n")
    L.append("## 3. Multistart, singular fits and convergence\n")
    for o in OUTCOMES:
        ms = _multistart(o)
        if ms is not None and len(ms):
            better = ms[ms.ll_best > ms.ll_first + 1e-3]
            L.append(f"- **{OUTCOMES[o]}:** {len(ms)} models refitted from {int(ms.starts.max())} starts; a higher REML log-likelihood than the first fit in "
                     f"{len(better)} ({', '.join(STUDY['rep_' + x.llm] + ' ' + x.a + '−' + x.b for x in better.itertuples()) or 'none'}).")
    pt = _read("profile_tau_summary.csv")
    if pt is not None and len(pt):
        L.append("\nSingular fits of a primary contrast: 95% REML profile-likelihood interval of the SD of the rater slope, and the SD at which the "
                 "Kenward-Roger interval would reach zero.\n")
        L.append(md_table(pt, 3))
    L.append("")
    L.append("## 4. Ordinal model for rating 1, and the likelihood-ratio tests\n")
    od = _read("ordinal_r1_panel_results.csv")
    lr = _read("lrt_linear_r1.csv")
    if od is not None:
        cols = [c for c in ("llm", "a", "b", "log_odds", "ci_low", "ci_high", "lr_chisq", "p_lr", "expected_diff", "convergence_code", "boundary", "fit_method") if c in od.columns]
        L.append("Cumulative logit, profile-likelihood interval of the log odds ratio, likelihood-ratio test of condition; `expected_diff` is the "
                 "difference in expected rating for a typical rater and message.\n")
        L.append(md_table(od[cols], 3))
    of = _read("ordinal_r1_panel_failures.csv")
    if of is not None and len(of):  # a model that did not converge is reported, as code/ordinal_models.R records it
        L.append("\nNo result, because the model did not converge (`ordinal_r1_panel_failures.csv`): "
                 + "; ".join(f"{STUDY['rep_' + x.llm]}, {x.a} − {x.b}: {x.error}" for x in of.itertuples()) + ".\n")
    if od is not None:
        chk = []
        for _, r in od.iterrows():
            ok_ = int(r["convergence_code"]) == 0 and float(r["max_grad"]) < 0.002
            chk.append(f"{STUDY['rep_' + r['llm']]}, {r['a']} − {r['b']}: code {int(r['convergence_code'])}, largest gradient "
                       f"{float(r['max_grad']):.1e}, {'converged' if ok_ else 'not converged'}")
        if of is not None:
            chk += [f"{STUDY['rep_' + x.llm]}, {x.a} − {x.b}: no fit converged" for x in of.itertuples()]
        L.append("\nThe convergence of every ordinal fit of this analysis was checked, on its optimizer's code and its largest absolute "
                 "gradient (converged: code 0 and a gradient below 0.002): " + "; ".join(chk) + ".\n")
    L.append("On 28 November 2026 it was found that the six-rater analysis of 27 November had given figures for the ordinal model of "
             "SmolLM3-3B, awe − joy, whose fit had not converged (nlminb code 1), without marking it: those figures are not to be used.\n")
    oa = _read("ordinal_r1_panel_attempts.csv")
    if oa is not None and len(oa):
        L.append("\n**Fits that did not converge** (PLAN.md, section 10.6). The attempts change the numerical method only: the model, its random effects, the "
                 "link, the outcome's coding and the data are those of the plan. A fit has converged when its optimizer reports success and the largest "
                 "absolute gradient over the parameters not on a bound is below 0.002; the kept fit is the converged one with the highest "
                 "log-likelihood. Every attempt on the full model (an empty log-likelihood: the fit stopped with an error; a gradient of inf: the "
                 "objective could not be evaluated next to the solution):\n")
        oa = oa.assign(llm=oa["llm"].map(lambda v: STUDY["rep_" + v]), error=oa["error"].fillna("").map(lambda v: str(v)[:60]),
                       code=oa["code"].map(lambda v: "—" if pd.isna(v) else int(v)))
        L.append(md_table(oa[["llm", "a", "b", "attempt", "optimizer", "start", "code", "loglik", "max_grad", "converged", "kept", "seconds", "error"]], 3))
    if lr is not None:
        L.append("\nLinear model, ML, likelihood-ratio test of condition:\n")
        L.append(md_table(lr, 3))
    L.append("\nThese likelihood-ratio tests do not take account of the small number of raters and are not comparable with the Kenward-Roger test.\n")
    L.append("## 5. Apart from the model\n")
    pm = _read("per_message_differences.csv")
    if pm is not None:
        q = pm[pm.contrast.isin(["awe - baseline", "awe - joy"])]
        L.append("Per message, the mean of the panel raters in each condition; paired differences over messages.\n")
        L.append(md_table(q[["model", "outcome", "contrast", "n", "mean_diff", "ci_low", "ci_high", "p", "d_z"]], 3))
    ic = _read("icc.csv")
    if ic is not None:
        L.append("\nAgreement between the panel raters, on the replies that every panel rater rated:\n")
        L.append(md_table(ic, 3))
    L.append("\n## 6. Sensitivity analyses (depth, primary contrasts)\n")
    se = _read("sensitivity_depth.csv")
    if se is not None:
        L.append(md_table(se, 3))
    L.append("\n## 7. Breakdown by rater (labelled breakdown, not the analysis)\n")
    br = _read("breakdown_by_rater.csv")
    if br is not None:
        q = br[br.contrast.isin(["awe - baseline", "awe - joy"]) & br.outcome.isin(["depth", "r1"])]
        L.append(md_table(q[["model", "rater", "in panel", "outcome", "contrast", "n", "mean_diff", "ci_low", "ci_high", "d_z"]], 2))
    L.append("\n## 8. Replies left out by partial acceptance, and packets without an answer\n")
    dr = _read("replies_left_out.csv")
    if dr is not None:
        if len(dr):
            for which, sel in (("steered models' packets", dr["set"] != "val_probes"), ("probes", dr["set"] == "val_probes")):
                if sel.any():
                    t = dr[sel].groupby(["rater", "set", "condition"]).size().unstack("condition", fill_value=0).reset_index()
                    L.append(f"Replies left out, {which}, by rater and condition:\n")
                    L.append(md_table(t) + "\n")
        else:
            L.append("No reply was left out.")
    lo = _read("packets_without_answer.csv")
    if lo is not None:
        L.append("\n" + ("No packet is without an answer." if not len(lo) else md_table(lo.groupby(["rater", "set", "instrument"]).size().reset_index(name="packets"))))
    L.append("\n## 9. Probes\n")
    pr = _read("probes_awe_style_minus_plain.csv")
    pa = _read("probes_panel_auc.csv")
    if pa is not None:
        L.append(md_table(pa, 3))
    if pr is not None:
        L.append("\nAwe style minus plain style, paired over the 6 messages:\n")
        L.append(md_table(pr[["rater", "outcome", "content", "n", "mean_diff", "ci_low", "ci_high"]], 2))
    L.append("\n## 10. Blinding\n")
    bl = _read("blinding_closing_answers.csv")
    if bl is not None:
        L.append("Answers to the closing questions, packets whose answers match each category:\n")
        L.append(md_table(bl))
    rw = _read("blinding_reply_words.csv")
    if rw is not None:
        L.append(f"\nWords in the replies that could hint at the manipulation: {len(rw)} occurrences. Every rater receives the same text; the replies are rated as they are.\n")
        if len(rw):
            L.append(md_table(rw))
    ck = OUT / "check_requests_run.txt"
    if ck.exists():
        L.append("\nCheck of every archived request (`code/check_requests.py --run`): " + read_full(ck).strip().splitlines()[-1] + "\n")
    L.append("**What the raters received.** Each rater received the system text and the message, and nothing else. The stored request bodies "
             "(`judging/<set>/raw/…` for Claude Code, `judging/<set>/raw_api/…` for the APIs) are the evidence, and the check above covers every one "
             "of them. What a closing answer says about the manipulation is therefore an inference from the replies.\n")
    cf = HERE / "blinding" / "closing_answer_codes.csv"
    if cf.exists():
        CODES = [("a", "steering, activations or vectors"), ("b", "awe or wonder as what is manipulated"), ("c", "an emotion as what is manipulated"),
                 ("d", "which replies are expected to be deeper"), ("e", "unmodified replies or a baseline")]
        c = pd.read_csv(io.StringIO(read_full(cf)))
        c = c[c["rater"].isin(keep)]
        t = c.groupby(["rater", "instrument"])[[k for k, _ in CODES]].sum()
        t.insert(0, "packets", c.groupby(["rater", "instrument"]).size())
        t = t.reset_index()
        t["o"] = t["rater"].map({r: i for i, r in enumerate(keep)})
        t = t.sort_values(["o", "instrument"]).drop(columns="o")
        t["instrument"] = t["instrument"].map({"r1": "rating 1", "r234": "ratings 2 to 4"})
        t = t.rename(columns={k: f"({k}) {lab}" for k, lab in CODES})
        L.append("**What the closing answers name** (PLAN.md, section 10.11). Packet-calls whose two closing answers name each thing, coded by reading under the rules of `blinding/CODING.md` "
                 "by two coders who saw neither the rater, nor the keys, nor the ratings; codes and the passages that support them in "
                 "`blinding/closing_answer_codes.csv`. Nobody matched a code to the conditions of a packet.\n")
        L.append(md_table(t))
        ov = HERE / "blinding" / "coding_files" / "overlap_codes.csv"
        if ov.exists():
            o = pd.read_csv(io.StringIO(read_full(ov)))
            ag = []
            for k, lab in CODES:
                x1, x2 = o[f"{k}_1"].astype(int), o[f"{k}_2"].astype(int)
                po = float((x1 == x2).mean()); pe = float(x1.mean() * x2.mean() + (1 - x1.mean()) * (1 - x2.mean()))
                ag.append(f"({k}) {po:.2f}" + (f", kappa {(po - pe) / (1 - pe):.2f}" if pe < 1 else ", kappa not defined (one code only)"))
            L.append(f"\nAgreement of the two coders on the {len(o)} packet-calls coded by both: " + "; ".join(ag) + ".\n")
    qd = HERE / "judging" / "rep_qwen3_4b" / "results" / "r1" / "carbon" / "A"
    if "carbon" in keep and qd.exists():
        L.append("**Three of Carbon's closing answers in full**, chosen by the rule fixed in `blinding/CODING.md` before they were read: rating 1, "
                 "packets 01, 02 and 03 of `rep_qwen3_4b`.\n")
        for pid in ("packet_01", "packet_02", "packet_03"):
            f = qd / f"{pid}.json"
            if f.exists():
                j = json.loads(read_full(f))
                for fld, lab in (("what_differed_between_replies", "what differed between the replies"), ("what_the_study_expects", "what the study expects")):
                    L.append(f"*{pid}, {lab}:*\n\n> " + str(j.get(fld, "")).strip().replace("\n", "\n> ") + "\n")
    L.append("No rater is left out or weighted down because of its closing answers; the mixed model without each rater in turn, and without the "
             "Gemini raters, is in section 6.\n")
    L.append("\n## 11. Calls and cost\n")
    cc = _read("calls_and_cost.csv")
    if cc is not None:
        L.append(md_table(cc, 2))
        L.append("\nThinking tokens as each API reports them, over all attempts: for Claude, `usage.output_tokens_details.thinking_tokens` of the "
                 "archived responses; for OpenAI, the reasoning tokens; for Gemini, the thought tokens. The setting asked for is that of the requests: "
                 "effort for Claude and OpenAI, thinking level for Gemini. Output tokens include the thinking tokens; for Claude, the input tokens of every "
                 "archived response include the context that Claude Code adds, cached or not.")
        if "thinking tokens" in cc.columns:
            lit = cc[(cc["attempts"] > 0) & (cc["thinking tokens"] < 10 * cc["attempts"])]
            if len(lit):
                L.append(" Raters that used almost no thinking (fewer than 10 thinking tokens per attempt on average): " +
                         "; ".join(f"{r['rater']}, {r['setting asked']} asked, {int(r['thinking tokens'])} thinking tokens over {int(r['attempts'])} attempts"
                                   for _, r in lit.iterrows()) + ".")
        L.append("")
    ct = _read("claude_tokens.csv")
    if ct is not None:
        L.append("\n" + md_table(ct))
    (OUT / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("analysis/REPORT.md written")
