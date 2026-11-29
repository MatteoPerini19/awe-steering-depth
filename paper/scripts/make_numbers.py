"""Numbers and tables of the manuscript, read from the study's files. Nothing is fitted here.

Usage (from the paper's folder, in a Python environment with pandas and numpy):
    python -B scripts/make_numbers.py

Reads   ../ratings/{analysis,blinding,PLAN.md}, ../local_rater/analysis,
        ../generation/{models,configs,materials,instruments,analysis},
        ../materials/awe_bank/pairs.jsonl, ../packets (packets and keys)
Writes  generated/numbers.tex        one macro per number: \\N{key}
        generated/tab_*.tex          the tables
        generated/fig_*.csv          the data of the two figures
        NUMBERS_SOURCES.md           for each table and each number: source file and column

Every input is read in full (a file of a synced folder can be cloud-only and read empty): read_full() fails on an empty or
short read. Model estimates are copied from the analysis files; the only things computed here are descriptive counts and
means (replies, words, ratings per condition), each marked "descriptive, computed here" in NUMBERS_SOURCES.md.
"""
from __future__ import annotations

import io
import json
import os
import re
import statistics as st
from decimal import ROUND_HALF_UP, Decimal
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
RUN, REP, PKT = ROOT / "ratings", ROOT / "generation", ROOT / "packets"
LOC, AWE = ROOT / "local_rater" / "analysis", ROOT / "materials" / "awe_bank"
AN = RUN / "analysis"


def pub(text: str) -> str:
    return text
GEN = HERE / "generated"
GEN.mkdir(exist_ok=True)

REG: dict[str, dict] = {}          # key -> {value, source, column, raw}
TABLES: list[tuple[str, str, str]] = []  # (file, what, source)


def read_full(path: Path) -> str:
    size = os.path.getsize(path)
    data = open(path, "rb").read()
    if size == 0 or len(data) != size:
        raise RuntimeError(f"empty or short read (cloud-only file?): {path}")
    return data.decode("utf-8")


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def csv(path: Path) -> pd.DataFrame:
    d = pd.read_csv(io.StringIO(read_full(path)))
    if len(d) == 0:
        raise RuntimeError(f"no rows: {path}")
    return d


def jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in read_full(path).splitlines() if x.strip()]


# ---------------------------------------------------------------- formatting (APA 7)
def rnd(x, nd=2) -> str:
    """Round half up (not half to even) on the decimal value as the file stores it: 0.125 -> 0.13."""
    q = Decimal(1).scaleb(-nd)
    return str(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP))


def f(x, nd=2, keep_sign=False) -> str:
    """A number with nd decimals and a leading zero; minus as a math minus (text mode). A value that rounds to zero is
    printed without a sign, unless keep_sign (bounds of intervals: a negative bound stays visibly negative)."""
    s = rnd(x, nd)
    if float(s) == 0:
        s = ("-" if keep_sign and float(x) < 0 else "") + f"{0:.{nd}f}"
    return s.replace("-", "$-$")


def fm(x, nd=2) -> str:
    """The same for use inside math mode."""
    return f(x, nd).replace("$-$", "-")


def nl(x, nd=2) -> str:
    """No leading zero: for values that cannot exceed 1 (ICC, AUC, kappa, cosine, p)."""
    s = rnd(x, nd)
    if float(s) == 0:
        return "." + "0" * nd
    neg = s.startswith("-")
    s = s.lstrip("-")
    if s.startswith("0."):
        s = s[1:]
    return ("$-$" if neg else "") + s


def pval(p, eq=True) -> str:
    p = float(p)
    if p < 0.001:
        return "< .001"
    s = f"{p:.3f}"[1:]
    if s == ".000":
        return "< .001"
    return ("= " if eq else "") + s


def integer(n) -> str:
    return f"{int(n):,}".replace(",", "{,}")


def ci(lo, hi, nd=2) -> str:
    return f"[{f(lo, nd, True)}, {f(hi, nd, True)}]"


def reg(key: str, value: str, source: str, column: str, raw="") -> str:
    if key in REG and REG[key]["value"] != value:
        raise RuntimeError(f"key defined twice with different values: {key}")
    REG[key] = {"value": value, "source": source, "column": column, "raw": "" if raw is None else str(raw)}
    return value


# ---------------------------------------------------------------- names
MODELS = {"qwen3_4b": ("q", "Qwen3-4B"), "smollm3_3b": ("s", "SmolLM3-3B")}
MNAME = {"Qwen3-4B": "q", "SmolLM3-3B": "s"}
OUTCOMES = {"depth": "Depth", "r1": "Rating without definition", "P": "Fundamental principles", "C2": "Complexity",
            "D": "Differentiation", "I": "Integration"}
CONTRASTS = [("awe", "baseline", "awe-base", "Awe $-$ no steering"), ("joy", "baseline", "joy-base", "Joy $-$ no steering"),
             ("amusement", "baseline", "amu-base", "Amusement $-$ no steering"),
             ("curiosity", "baseline", "cur-base", "Curiosity $-$ no steering"),
             ("random", "baseline", "ran-base", "Random direction $-$ no steering"), ("awe", "joy", "awe-joy", "Awe $-$ joy"),
             ("awe", "amusement", "awe-amu", "Awe $-$ amusement"), ("awe", "curiosity", "awe-cur", "Awe $-$ curiosity"),
             ("awe", "random", "awe-ran", "Awe $-$ random direction")]
CID = {f"{a} - {b}": cid for a, b, cid, _ in CONTRASTS}
PRIMARY = ["awe-base", "awe-joy"]
# order within a family: from the smallest and cheapest model to the largest (Google: Hydrogen, the fast model; Argon, the
# efficient one; Carbon, the most capable, by the provider's description and prices recorded in the run's log)
RATERS = ["haiku", "sonnet", "opus", "luna", "terra", "sol", "hydrogen", "argon", "carbon"]
RLABEL = {"sonnet": "Sonnet", "haiku": "Haiku", "opus": "Opus", "luna": "Luna", "terra": "Terra", "sol": "Sol",
          "carbon": "Carbon", "hydrogen": "Hydrogen", "argon": "Argon", "qwen": "Local rater"}
FAMILY = {"sonnet": "Anthropic", "haiku": "Anthropic", "opus": "Anthropic", "luna": "OpenAI", "terra": "OpenAI", "sol": "OpenAI",
          "carbon": "Google", "hydrogen": "Google", "argon": "Google"}
# model identifiers and routes: PLAN.md, section 5 (each identifier is checked to occur in PLAN.md below)
MODEL_ID = {"sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5", "opus": "claude-opus-5-5", "luna": "gpt-6-luna",
            "terra": "gpt-6.1-terra", "sol": "gpt-6.2-sol", "carbon": "gemini-4-carbon", "hydrogen": "gemini-4-hydrogen",
            "argon": "gemini-4-argon", "qwen": "qwen3.5:9b-mlx"}
ROUTE = {"Anthropic": "Claude Code", "OpenAI": "OpenAI API", "Google": "Gemini API"}
CONDS = [("baseline", "No steering"), ("awe", "Awe"), ("joy", "Joy"), ("curiosity", "Curiosity"), ("amusement", "Amusement"),
         ("random", "Random direction"), ("signflip", "Sign-flipped awe")]

plan = read_full(RUN / "PLAN.md")
for r, mid in MODEL_ID.items():
    assert mid in plan, mid
assert "Claude Code 2.1.332" in plan and "LiteLLM 1.106.12" in plan

# ================================================================ 1. mixed models
MM: dict[str, pd.DataFrame] = {}
n_models = n_sing = n_conv = 0
for o in OUTCOMES:
    d = csv(AN / f"mixed_{o}_panel_results.csv")
    assert len(d) == 18, (o, len(d))
    MM[o] = d
    src = rel(AN / f"mixed_{o}_panel_results.csv")
    for _, r in d.iterrows():
        m = MODELS[r["llm"]][0]
        cid = CID[f"{r['a']} - {r['b']}"]
        k = f"mm.{o}.{m}.{cid}"
        n_models += 1
        n_sing += bool(r["singular"])
        n_conv += r["convergence"] != "none"
        reg(k + ".b", f(r["estimate"]), src, "estimate", r["estimate"])
        reg(k + ".lo", f(r["ci_low"], 2, True), src, "ci_low", r["ci_low"])
        reg(k + ".hi", f(r["ci_high"], 2, True), src, "ci_high", r["ci_high"])
        reg(k + ".F", f(r["F"]), src, "F", r["F"])
        reg(k + ".df", f(r["den_df"], 1), src, "den_df", r["den_df"])
        reg(k + ".p", pval(r["p"]), src, "p", r["p"])
        reg(k + ".d", f(r["d_model"]), src, "d_model", r["d_model"])
        reg(k + ".dz", f(r["d_z"]), src, "d_z", r["d_z"])
        reg(k + ".dav", f(r["d_av"]), src, "d_av", r["d_av"])
        reg(k + ".sdr", f(r["sd_rater_slope"], 3), src, "sd_rater_slope", r["sd_rater_slope"])
        reg(k + ".sdr2", f(r["sd_rater_slope"]), src, "sd_rater_slope", r["sd_rater_slope"])
        reg(k + ".sdm", f(r["sd_prompt_slope"]), src, "sd_prompt_slope", r["sd_prompt_slope"])
        reg(k + ".sing", "singular" if r["singular"] else "not singular", src, "singular", r["singular"])
        reg(k + ".n", integer(r["n"]), src, "n", r["n"])
        full = (f"$b = {fm(r['estimate'])}$, 95\\% CI {ci(r['ci_low'], r['ci_high'])}, "
                f"$F(1, {fm(r['den_df'], 1)}) = {fm(r['F'])}$, $p {pval(r['p'])}$")
        reg(k + ".full", full, src, "estimate, ci_low, ci_high, den_df, F, p", "")
        short = f"$b = {fm(r['estimate'])}$, 95\\% CI {ci(r['ci_low'], r['ci_high'])}, $p {pval(r['p'])}$"
        reg(k + ".short", short, src, "estimate, ci_low, ci_high, p", "")
reg("mm.n_models", str(n_models), "ratings/analysis/mixed_*_panel_results.csv", "number of rows (6 files)", n_models)
reg("mm.n_singular", str(n_sing), "ratings/analysis/mixed_*_panel_results.csv", "rows with singular = TRUE", n_sing)
reg("mm.n_convergence", str(n_conv), "ratings/analysis/mixed_*_panel_results.csv", "rows with convergence != none", n_conv)
for o in OUTCOMES:
    d = MM[o]
    reg(f"mm.{o}.n_singular", str(int(d["singular"].sum())), rel(AN / f"mixed_{o}_panel_results.csv"), "rows with singular = TRUE", "")
    sp = d[d.apply(lambda r: CID[f"{r['a']} - {r['b']}"] in PRIMARY, axis=1)]
    reg(f"mm.{o}.n_singular_primary", str(int(sp["singular"].sum())), rel(AN / f"mixed_{o}_panel_results.csv"),
        "primary-contrast rows with singular = TRUE", "")

# multistart: models in which a start gave a higher REML log-likelihood than the first fit
n_ms = n_better = 0
for o in OUTCOMES:
    txt = read_full(AN / f"multistart_{o}_panel.txt")
    for m in re.finditer(r"(\d+) starts; REML logLik: protocol start (-?[\d.]+) \| best (-?[\d.]+)", txt):
        n_ms += 1
        assert m.group(1) == "60"
        n_better += float(m.group(3)) > float(m.group(2)) + 1e-4
reg("ms.n_models", str(n_ms), "ratings/analysis/multistart_*_panel.txt", "lines 'N starts; REML logLik'", n_ms)
reg("ms.n_better", str(n_better), "ratings/analysis/multistart_*_panel.txt",
    "models with best > protocol start (tolerance 1e-4)", n_better)
assert n_ms == 108

# profile of the SD of the rater slope, singular primary fits
pt = csv(AN / "profile_tau_summary.csv")
for _, r in pt.iterrows():
    k = f"prof.{r['outcome']}.{MNAME[r['model']]}.{CID[r['contrast']]}"
    src = rel(AN / "profile_tau_summary.csv")
    reg(k + ".sd", f(r["SD of rater slope at optimum"], 3), src, "SD of rater slope at optimum", r["SD of rater slope at optimum"])
    reg(k + ".lo", f(r["95% profile interval of the SD, low"], 2), src, "95% profile interval of the SD, low", r.iloc[8])
    reg(k + ".hi", f(r["high"], 2), src, "high", r["high"])
    reg(k + ".zero", f(r["SD at which the KR interval reaches zero"], 2), src, "SD at which the KR interval reaches zero", r.iloc[10])
reg("prof.n", str(len(pt)), rel(AN / "profile_tau_summary.csv"), "number of rows", len(pt))


def mm_table(o: str, fname: str, caption: str, label: str, only=None, note_extra=""):
    d = MM[o]
    lines = []
    for llm, (m, name) in MODELS.items():
        lines.append(f"\\multicolumn{{8}}{{l}}{{\\textit{{{name}}}}} \\\\")
        for a, b, cid, lab in CONTRASTS:
            if only and cid not in only:
                continue
            r = d[(d.llm == llm) & (d.a == a) & (d.b == b)].iloc[0]
            sing = "\\textsuperscript{a}" if r["singular"] else ""
            lines.append(f"\\quad {lab} & {f(r['estimate'])}{sing} & {ci(r['ci_low'], r['ci_high'])} & {f(r['F'])} & {f(r['den_df'], 1)} & "
                         f"{pval(r['p'], eq=False)} & {f(r['d_model'])} & {f(r['d_z'])} & {f(r['sd_rater_slope'], 3)} \\\\")
    body = "\n".join(lines).replace("{8}", "{9}")
    tex = f"""\\begin{{table}}[!htbp]
\\caption{{{caption}}}
\\label{{{label}}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lrcrrrrrr@{{}}}}
\\toprule
Contrast & $b$ & 95\\% CI & $F$ & $\\mathit{{df}}_2$ & $p$ & $d$ & $d_z$ & $\\mathit{{SD}}_\\text{{rater}}$ \\\\
\\midrule
{body}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} One linear mixed model per contrast and steered model, with random intercepts and random slopes of condition over raters (9) and over messages (120). $b$ = difference in rating points (1--7 scale) with its Kenward--Roger 95\\% confidence interval; $F$ has 1 numerator degree of freedom and $\\mathit{{df}}_2$ Kenward--Roger denominator degrees of freedom; $d$ = model-based standardized difference; $d_z$ = standardized paired difference of the per-message means of the nine raters, computed apart from the model; $\\mathit{{SD}}_\\text{{rater}}$ = estimated standard deviation of the random slope of condition over raters.{note_extra}
\\textsuperscript{{a}}Singular fit (a variance component estimated at or near zero, or a correlation at $\\pm 1$).}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
    (GEN / fname).write_text(tex, encoding="utf-8")
    TABLES.append((fname, caption, rel(AN / f"mixed_{o}_panel_results.csv") +
                   ": estimate, ci_low, ci_high, F, den_df, p, d_model, d_z, sd_rater_slope, singular"))


mm_table("depth", "tab_mm_depth.tex", "Mixed-Model Contrasts on Depth, the Primary Outcome", "tab:mmdepth",
         note_extra=" The two primary contrasts are awe $-$ no steering and awe $-$ joy.")
mm_table("r1", "tab_mm_r1.tex", "Mixed-Model Contrasts on the Rating Without Definition (Depth or Profundity)", "tab:mmr1")
for o, lab in (("P", "Engagement With Fundamental Principles"), ("C2", "Complexity (Mean of Differentiation and Integration)"),
               ("D", "Differentiation of Ideas"), ("I", "Integration of Ideas")):
    mm_table(o, f"tab_mm_{o}.tex", f"Mixed-Model Contrasts on {lab}", f"tab:mm{o}")

# primary contrasts on all six outcomes: the one table of contrasts of the main text
PLAB = {"depth": "Depth (primary outcome)", "r1": "Rating without definition", "P": "Engagement with fundamental principles",
        "C2": "Complexity", "D": "Differentiation of ideas", "I": "Integration of ideas"}
lines = []
for o in ("depth", "r1", "P", "C2", "D", "I"):
    lines.append(f"\\multicolumn{{9}}{{l}}{{\\textit{{{PLAB[o]}}}}} \\\\")
    for llm, (m, name) in MODELS.items():
        for a, b, cid, lab in CONTRASTS:
            if cid not in PRIMARY:
                continue
            r = MM[o][(MM[o].llm == llm) & (MM[o].a == a) & (MM[o].b == b)].iloc[0]
            sing = "\\textsuperscript{a}" if r["singular"] else ""
            lines.append(f"\\quad {name}, {lab[0].lower() + lab[1:]} & {f(r['estimate'])}{sing} & {ci(r['ci_low'], r['ci_high'])} & {f(r['F'])} & "
                         f"{f(r['den_df'], 1)} & {pval(r['p'], eq=False)} & {f(r['d_model'])} & {f(r['d_z'])} & {f(r['sd_rater_slope'], 3)} \\\\")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Primary Contrasts on Depth and on the Secondary Outcomes}}
\\label{{tab:primary}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{3pt}}
\\renewcommand{{\\arraystretch}}{{0.72}}
\\begin{{tabular}}{{@{{}}lrcrrrrrr@{{}}}}
\\toprule
Outcome, steered model, contrast & $b$ & 95\\% CI & $F$ & $\\mathit{{df}}_2$ & $p$ & $d$ & $d_z$ & $\\mathit{{SD}}_\\text{{rater}}$ \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} One linear mixed model per row, with random intercepts and slopes of condition over raters (9) and messages (120). $b$ = difference in rating points (1--7) with its Kenward--Roger 95\\% CI; $F$ has 1 and $\\mathit{{df}}_2$ (Kenward--Roger) degrees of freedom; $d$ = $b$ divided by the model-implied standard deviation of the difference between a rater's ratings of the two replies to a message; $d_z$ = standardized paired difference of the per-message means of the nine raters, apart from the model; $\\mathit{{SD}}_\\text{{rater}}$ = standard deviation of the rater slope. Complexity = mean of differentiation and integration. All nine contrasts: Tables~\\ref{{tab:mmdepth}}--\\ref{{tab:mmI}}.
\\textsuperscript{{a}}Singular fit (a variance component estimated at or near zero, or a correlation at $\\pm 1$).}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_primary.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_primary.tex", "Main text: primary contrasts on the six outcomes",
               "ratings/analysis/mixed_{depth,r1,P,C2,D,I}_panel_results.csv, rows awe - baseline and awe - joy: estimate, ci_low, ci_high, F, den_df, p, d_model, d_z, sd_rater_slope, singular"))
old_file = GEN / "tab_mm_secondary.tex"
if old_file.exists():
    old_file.unlink()

# assertions behind sentences on the other contrasts (depth) and on the secondary outcomes
def _row(o, m, cid):
    llm = {"q": "qwen3_4b", "s": "smollm3_3b"}[m]
    a, b = [(x, y) for x, y, c, _ in CONTRASTS if c == cid][0]
    return MM[o][(MM[o].llm == llm) & (MM[o].a == a) & (MM[o].b == b)].iloc[0]
for m in ("q", "s"):
    for cid in ("joy-base", "amu-base", "cur-base", "awe-amu", "awe-cur", "awe-ran", "awe-base", "awe-joy"):
        assert _row("depth", m, cid)["ci_low"] > 0, (m, cid)
    assert _row("depth", m, "ran-base")["ci_low"] < 0 < _row("depth", m, "ran-base")["ci_high"]
    for o in ("r1", "P", "C2", "D", "I"):
        assert _row(o, m, "awe-joy")["ci_low"] > 0, (o, m)
    for o in ("r1", "P", "C2", "I"):
        assert _row(o, m, "awe-base")["ci_low"] > 0, (o, m)
    assert not _row("r1", m, "awe-base")["singular"] and not _row("r1", m, "awe-joy")["singular"]
assert _row("D", "q", "awe-base")["ci_low"] < 0 < _row("D", "q", "awe-base")["ci_high"] and _row("D", "s", "awe-base")["ci_low"] > 0
assert _row("r1", "s", "amu-base")["ci_low"] < 0 and _row("r1", "s", "cur-base")["ci_low"] < 0
assert _row("r1", "q", "amu-base")["ci_low"] > 0 and _row("r1", "q", "cur-base")["ci_low"] > 0
assert sorted(o for o in OUTCOMES if _row(o, "q", "awe-joy")["singular"]) == ["C2", "D", "P", "depth"]
for m in ("q", "s"):
    assert _row("P", m, "awe-base")["estimate"] > _row("depth", m, "awe-base")["estimate"] > _row("C2", m, "awe-base")["estimate"]
    for cid in PRIMARY:   # "of the four components, principles showed the largest differences for both primary contrasts"
        assert _row("P", m, cid)["estimate"] == max(_row(o, m, cid)["estimate"] for o in ("P", "C2", "D", "I")), (m, cid)
        assert _row("P", m, cid)["estimate"] > _row("C2", m, cid)["estimate"]
    # "the raters differed more on this rating than on depth" (standard deviation of the rater slope, awe minus no steering)
    assert _row("r1", m, "awe-base")["sd_rater_slope"] > _row("depth", m, "awe-base")["sd_rater_slope"]
    ab, aj = _row("depth", m, "awe-base"), _row("depth", m, "awe-joy")                  # "fewer degrees of freedom and wider intervals"
    assert ab["sd_rater_slope"] > aj["sd_rater_slope"] and ab["den_df"] < aj["den_df"]
    assert ab["ci_high"] - ab["ci_low"] > aj["ci_high"] - aj["ci_low"]
    assert _row("I", m, "awe-base")["estimate"] > _row("D", m, "awe-base")["estimate"]
    assert _row("D", m, "awe-joy")["estimate"] == min(_row(o, m, "awe-joy")["estimate"] for o in ("P", "C2", "D", "I"))
assert not any(_row(o, "s", cid)["singular"] for o in OUTCOMES for cid in PRIMARY) and not any(_row(o, "q", "awe-base")["singular"] for o in OUTCOMES)

# ================================================================ 2. apart from the model: per-message differences, ICC
pm = csv(AN / "per_message_differences.csv")
src = rel(AN / "per_message_differences.csv")
for _, r in pm.iterrows():
    k = f"pm.{r['outcome']}.{MNAME[r['model']]}.{CID[r['contrast']]}"
    reg(k + ".diff", f(r["mean_diff"]), src, "mean_diff", r["mean_diff"])
    reg(k + ".lo", f(r["ci_low"], 2, True), src, "ci_low", r["ci_low"])
    reg(k + ".hi", f(r["ci_high"], 2, True), src, "ci_high", r["ci_high"])
    reg(k + ".dz", f(r["d_z"]), src, "d_z", r["d_z"])
    reg(k + ".p", pval(r["p"]), src, "p", r["p"])
    reg(k + ".n", str(int(r["n"])), src, "n", r["n"])
    reg(k + ".t", f(r["t"]), src, "t", r["t"])
    reg(k + ".full", f"$M_\\text{{diff}} = {fm(r['mean_diff'])}$, 95\\% CI {ci(r['ci_low'], r['ci_high'])}, $d_z = {fm(r['d_z'])}$",
        src, "mean_diff, ci_low, ci_high, d_z", "")

icc = csv(AN / "icc.csv")
src = rel(AN / "icc.csv")
lines = []
for name, m in MNAME.items():
    lines.append(f"\\multicolumn{{6}}{{l}}{{\\textit{{{name}}}}} \\\\")
    for o, lab in OUTCOMES.items():
        r = icc[(icc.model == name) & (icc.outcome == o)].iloc[0]
        assert int(r["k_raters"]) == 9
        k = f"icc.{o}.{m}"
        reg(k + ".n", str(int(r["n_replies"])), src, "n_replies", r["n_replies"])
        for col, kk in (("ICC consistency, single", "cs"), ("ICC consistency, mean", "cm"), ("ICC agreement, single", "as"),
                        ("ICC agreement, mean", "am")):
            reg(f"{k}.{kk}", nl(r[col]), src, col, r[col])
        lines.append(f"\\quad {lab} & {int(r['n_replies'])} & {nl(r['ICC consistency, single'])} & {nl(r['ICC consistency, mean'])} & "
                     f"{nl(r['ICC agreement, single'])} & {nl(r['ICC agreement, mean'])} \\\\")
for kk, col in (("cs", "ICC consistency, single"), ("cm", "ICC consistency, mean"), ("as", "ICC agreement, single"), ("am", "ICC agreement, mean")):
    reg(f"icc.all.{kk}.min", nl(icc[col].min()), src, f"{col}: minimum over the 12 rows", icc[col].min())
    reg(f"icc.all.{kk}.max", nl(icc[col].max()), src, f"{col}: maximum over the 12 rows", icc[col].max())
for tag, outs, kk, col in (("low", ("r1", "C2", "D", "I"), "cs", "ICC consistency, single"), ("high", ("depth", "P"), "cs", "ICC consistency, single"),
                           ("low", ("C2", "D", "I"), "as", "ICC agreement, single"), ("high", ("depth", "r1", "P"), "as", "ICC agreement, single"),
                           ("all", tuple(OUTCOMES), "cm", "ICC consistency, mean")):
    v = icc[icc.outcome.isin(outs)][col]
    reg(f"icc.{tag}.{kk}.min", nl(v.min()), src, f"{col}: minimum over outcomes {', '.join(outs)} and both steered models", v.min())
    reg(f"icc.{tag}.{kk}.max", nl(v.max()), src, f"{col}: maximum over outcomes {', '.join(outs)} and both steered models", v.max())
assert icc[icc.outcome.isin(["r1", "C2", "D", "I"])]["ICC consistency, single"].max() < icc[icc.outcome.isin(["depth", "P"])]["ICC consistency, single"].min()
assert icc[icc.outcome.isin(["C2", "D", "I"])]["ICC agreement, single"].max() < icc[icc.outcome.isin(["depth", "r1", "P"])]["ICC agreement, single"].min()
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Agreement Among the Nine Raters on Single Replies}}
\\label{{tab:icc}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{4pt}}
\\begin{{tabular}}{{@{{}}lrcccc@{{}}}}
\\toprule
 & & \\multicolumn{{2}}{{c}}{{Consistency}} & \\multicolumn{{2}}{{c}}{{Absolute agreement}} \\\\
\\cmidrule(lr){{3-4}} \\cmidrule(l){{5-6}}
Outcome & Replies & Single rater & Mean of raters & Single rater & Mean of raters \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} Intraclass correlations from a two-way analysis of variance (replies $\\times$ raters) on the replies that every one of the nine raters rated, of 840 per steered model. Consistency ignores differences between raters in mean level; absolute agreement counts them as disagreement.}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_icc.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_icc.tex", "ICCs among the nine raters", src + ": n_replies and the four ICC columns"))

# ================================================================ 3. sensitivity analyses (depth, primary contrasts)
se = csv(AN / "sensitivity_depth.csv")
src = rel(AN / "sensitivity_depth.csv")
STAG = {"the mixed model, all panel raters": "all", "only the messages rated by every panel rater": "complete",
        "without the Gemini raters (the Claude and OpenAI raters only)": "wo-gemini", "rater as a fixed factor": "fixed",
        "rater family as a fixed factor": "fam", "rater family as a fixed factor, within the Anthropic raters": "fam-anthropic",
        "rater family as a fixed factor, within the Google raters": "fam-google",
        "rater family as a fixed factor, within the OpenAI raters": "fam-openai"}
for r_ in RATERS:
    STAG[f"without {r_}"] = f"wo-{r_}"
SLAB = [("all", "Nine admitted raters (main analysis)"), ("complete", "Messages rated in full by every rater")] + \
       [(f"wo-{r_}", f"Without {RLABEL[r_]}") for r_ in RATERS] + \
       [("wo-gemini", "Without the three Google raters"), ("fixed", "Rater as a fixed factor"),
        ("fam", "Rater family as a fixed factor"), ("fam-anthropic", "\\quad within the Anthropic raters"),
        ("fam-openai", "\\quad within the OpenAI raters"),
        ("fam-google", "\\quad within the Google raters")]
S = {}
for _, r in se.iterrows():
    tag = STAG[r["analysis"]]
    m, cid = MNAME[r["model"]], CID[r["contrast"]]
    S[(tag, m, cid)] = r
    k = f"sens.{tag}.{m}.{cid}"
    reg(k + ".b", f(r["estimate"]), src, "estimate", r["estimate"])
    reg(k + ".lo", f(r["ci_low"], 2, True), src, "ci_low", r["ci_low"])
    reg(k + ".hi", f(r["ci_high"], 2, True), src, "ci_high", r["ci_high"])
    reg(k + ".p", pval(r["p"]), src, "p", r["p"])
    reg(k + ".df", f(r["df"], 1), src, "df", r["df"])
    reg(k + ".sing", "singular" if r["singular"] else "not singular", src, "singular", r["singular"])
    reg(k + ".full", f"$b = {fm(r['estimate'])}$, 95\\% CI {ci(r['ci_low'], r['ci_high'])}", src, "estimate, ci_low, ci_high", "")
assert len(S) == len(se) == 68
reg("sens.max_p", pval(se["p"].max()), src, "p: maximum over all 68 rows", se["p"].max())
for m in ("q", "s"):
    for cid in PRIMARY:
        loo = [S[(f"wo-{r_}", m, cid)] for r_ in RATERS]
        reg(f"sens.loo.{m}.{cid}.min", f(min(x["estimate"] for x in loo)), src, "estimate: minimum over the nine 'without <rater>' rows", "")
        reg(f"sens.loo.{m}.{cid}.max", f(max(x["estimate"] for x in loo)), src, "estimate: maximum over the nine 'without <rater>' rows", "")
        reg(f"sens.loo.{m}.{cid}.lomin", f(min(x["ci_low"] for x in loo)), src, "ci_low: minimum over the nine 'without <rater>' rows", "")
        reg(f"sens.loo.{m}.{cid}.pmax", pval(max(x["p"] for x in loo)), src, "p: maximum over the nine 'without <rater>' rows", "")
# SD of the rater slope without the Gemini raters
wg = csv(AN / "mixed_depth_without_gemini_results.csv")
for _, r in wg.iterrows():
    cid = CID[f"{r['a']} - {r['b']}"]
    reg(f"sens.wo-gemini.{MODELS[r['llm']][0]}.{cid}.sdr2", f(r["sd_rater_slope"]), rel(AN / "mixed_depth_without_gemini_results.csv"),
        "sd_rater_slope", r["sd_rater_slope"])
    assert int(r["n_raters"]) == 6
lines = []
for tag, lab in SLAB:
    cells = []
    for m in ("q", "s"):
        for cid in PRIMARY:
            r = S[(tag, m, cid)]
            cells.append(f"{f(r['estimate'])} {ci(r['ci_low'], r['ci_high'])}" + ("\\textsuperscript{a}" if r["singular"] else ""))
    lines.append(f"{lab} & " + " & ".join(cells) + " \\\\")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Sensitivity Analyses for the Primary Contrasts on Depth}}
\\label{{tab:sens}}
\\begin{{threeparttable}}
\\scriptsize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lllll@{{}}}}
\\toprule
 & \\multicolumn{{2}}{{c}}{{Qwen3-4B}} & \\multicolumn{{2}}{{c}}{{SmolLM3-3B}} \\\\
\\cmidrule(lr){{2-3}} \\cmidrule(l){{4-5}}
Analysis & Awe $-$ no steering & Awe $-$ joy & Awe $-$ no steering & Awe $-$ joy \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} Each cell gives $b$ and its Kenward--Roger 95\\% confidence interval, in rating points. Every $p < .001$. With the rater as a fixed factor, the model has a random intercept and a random slope of condition over messages only, and the contrast is averaged over the raters; with the rater family as a fixed factor, the rater remains a random factor, and the contrast is averaged over the three families or taken within one family (three raters each).
\\textsuperscript{{a}}Singular fit.}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
assert float(se["p"].max()) < 0.001
for m in ("q", "s"):
    for cid in PRIMARY:
        for tag in [f"wo-{r_}" for r_ in RATERS] + ["fixed", "complete", "wo-gemini", "fam", "fam-anthropic", "fam-openai", "fam-google"]:
            assert S[(tag, m, cid)]["ci_low"] > 0, (tag, m, cid)
MAIN_S = [("all", "Nine admitted raters (main analysis)"), ("complete", "Messages rated in full by every rater"), ("LOO", "One rater left out (range of $b$)"),
          ("wo-gemini", "Without the three Google raters"), ("fixed", "Rater as a fixed factor"), ("fam", "Rater family as a fixed factor"),
          ("fam-anthropic", "\\quad within the Anthropic raters"), ("fam-openai", "\\quad within the OpenAI raters"),
          ("fam-google", "\\quad within the Google raters")]
lines_m = []
for tag, lab in MAIN_S:
    cells = []
    for m in ("q", "s"):
        for cid in PRIMARY:
            if tag == "LOO":
                loo = [S[(f"wo-{r_}", m, cid)] for r_ in RATERS]
                sing = {bool(x["singular"]) for x in loo}
                assert len(sing) == 1
                cells.append(f"{f(min(x['estimate'] for x in loo))} to {f(max(x['estimate'] for x in loo))}" + ("\\textsuperscript{a}" if sing.pop() else ""))
            else:
                r = S[(tag, m, cid)]
                cells.append(f"{f(r['estimate'])} {ci(r['ci_low'], r['ci_high'])}" + ("\\textsuperscript{a}" if r["singular"] else ""))
    lines_m.append(f"{lab} & " + " & ".join(cells) + " \\\\")
tex_m = f"""\\begin{{table}}[!htbp]
\\caption{{Sensitivity Analyses for the Primary Contrasts on Depth}}
\\label{{tab:sensmain}}
\\begin{{threeparttable}}
\\scriptsize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lllll@{{}}}}
\\toprule
 & \\multicolumn{{2}}{{c}}{{Qwen3-4B}} & \\multicolumn{{2}}{{c}}{{SmolLM3-3B}} \\\\
\\cmidrule(lr){{2-3}} \\cmidrule(l){{4-5}}
Analysis & Awe $-$ no steering & Awe $-$ joy & Awe $-$ no steering & Awe $-$ joy \\\\
\\midrule
{chr(10).join(lines_m)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} Each cell gives $b$ and its Kenward--Roger 95\\% confidence interval, in rating points; the row for the raters left out in turn gives the lowest and the highest of the nine estimates. Every $p < .001$, in every analysis. With the rater as a fixed factor, the model has a random intercept and a random slope of condition over messages only, and the contrast is averaged over the raters; with the rater family as a fixed factor, the rater remains a random factor, and the contrast is averaged over the three families or taken within one family (three raters each). The nine analyses with one rater left out are in Table~\\ref{{tab:sens}}.
\\textsuperscript{{a}}Singular fit (for the row of the raters left out in turn: all nine fits).}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_sens_main.tex").write_text(tex_m, encoding="utf-8")
TABLES.append(("tab_sens_main.tex", "Main text: sensitivity analyses (compact; the rows 'without <rater>' summarized by their lowest and highest estimate)", src + ": estimate, ci_low, ci_high, singular"))
for tag, _lab in SLAB:
    if tag not in ("fixed",):
        assert bool(S[(tag, "q", "awe-joy")]["singular"]) == (tag != "wo-gemini"), tag
    assert not bool(S[(tag, "q", "awe-base")]["singular"]) and not bool(S[(tag, "s", "awe-base")]["singular"]), tag
assert sorted(t for t, _ in SLAB if bool(S[(t, "s", "awe-joy")]["singular"])) == ["fam", "fam-anthropic", "fam-google", "fam-openai", "wo-gemini"]
for m in ("q", "s"):
    for cid in PRIMARY:
        assert abs(S[("complete", m, cid)]["estimate"] - S[("all", m, cid)]["estimate"]) < 0.01
        assert abs(S[("fixed", m, cid)]["estimate"] - S[("all", m, cid)]["estimate"]) < 0.001
(GEN / "tab_sens.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_sens.tex", "Supplementary Materials: sensitivity analyses, every row", src + ": estimate, ci_low, ci_high, singular (all 68 rows)"))

# ================================================================ 4. raters: calls, admission, replies left out
cc = csv(AN / "calls_and_cost.csv").set_index("rater")
ad = csv(AN / "admission_after_collection.csv").set_index("rater")
lo = csv(AN / "replies_left_out.csv")
adq = csv(LOC / "admission_with_qwen.csv").set_index("rater")
assert list(cc.index) == ["sonnet", "haiku", "opus", "luna", "terra", "sol", "carbon", "argon", "hydrogen"]
src_c, src_a, src_l = rel(AN / "calls_and_cost.csv"), rel(AN / "admission_after_collection.csv"), rel(AN / "replies_left_out.csv")
study = lo[lo["set"].isin(["rep_qwen3_4b", "rep_smollm3_3b"])]
reg("out.total", str(len(study)), src_l, "rows with set = rep_qwen3_4b or rep_smollm3_3b", len(study))
reg("out.distinct_replies", str(len(study.drop_duplicates(["set", "packet", "code"]))), src_l, "distinct (set, packet, code) among the study rows", "")
cur = study[study["condition"] == "curiosity"]
reg("out.cond.curiosity.distinct", str(len(cur.drop_duplicates(["set", "packet", "code"]))), src_l, "distinct (set, packet, code) among the study rows with condition = curiosity", "")
reg("out.probes", str(len(lo) - len(study)), src_l, "rows with set = val_probes", len(lo) - len(study))
reg("out.q", str(int((study["set"] == "rep_qwen3_4b").sum())), src_l, "rows with set = rep_qwen3_4b", "")
reg("out.s", str(int((study["set"] == "rep_smollm3_3b").sum())), src_l, "rows with set = rep_smollm3_3b", "")
reg("out.n_raters", str(study["rater"].nunique()), src_l, "distinct raters among the study rows", "")
reg("out.reasons", "; ".join(sorted(study["why"].unique())), src_l, "why: distinct values", "")
for c_, _lab in CONDS:
    reg(f"out.cond.{c_}", str(int((study["condition"] == c_).sum())), src_l, f"study rows with condition = {c_}", "")
for i_ in ("r1", "r234"):
    reg(f"out.inst.{i_}", str(int((study["instrument"] == i_).sum())), src_l, f"study rows with instrument = {i_}", "")
lostp = read_full(AN / "packets_without_answer.csv").strip().splitlines()
reg("lost.packets", str(len(lostp) - 1), rel(AN / "packets_without_answer.csv"), "number of data rows", len(lostp) - 1)

rows1, rows2 = [], []
SETTING = {"effort high": "Effort high", "thinking level low": "Thinking low", "thinking level medium": "Thinking medium"}
for r_ in RATERS:
    c, a = cc.loc[r_], ad.loc[r_]
    k = f"calls.{r_}"
    reg(k + ".attempts", str(int(c["attempts"])), src_c, "attempts", c["attempts"])
    reg(k + ".think", integer(c["thinking tokens"]), src_c, "thinking tokens", c["thinking tokens"])
    reg(k + ".withthink", str(int(c["attempts with thinking"])), src_c, "attempts with thinking", c["attempts with thinking"])
    per = c["thinking tokens"] / c["attempts"]
    reg(k + ".thinkper", integer(round(per, -2)) if per >= 100 else str(int(round(per))), src_c,
        "thinking tokens / attempts (descriptive, computed here; rounded to the nearest hundred)", per)
    reg(k + ".in", integer(c["input tokens"]), src_c, "input tokens", c["input tokens"])
    reg(k + ".out", integer(c["output tokens"]), src_c, "output tokens", c["output tokens"])
    rows1.append(f"{RLABEL[r_]} & \\texttt{{{MODEL_ID[r_]}}} & {ROUTE[FAMILY[r_]]} & {SETTING[c['setting asked']]} & "
                 f"{integer(c['thinking tokens'])} & {int(c['attempts with thinking'])} of {int(c['attempts'])} \\\\")
    k = f"adm.{r_}"
    for col, kk in (("AUC depth", "aucd"), ("AUC rating 1", "aucr")):
        reg(f"{k}.{kk}", nl(a[col]), src_a, col, a[col])
    for col, kk in (("mean depth, shallow", "shd"), ("mean depth, deep", "dpd"), ("mean rating 1, shallow", "shr"), ("mean rating 1, deep", "dpr")):
        reg(f"{k}.{kk}", f(a[col]), src_a, col, a[col])
    reg(k + ".vq", str(int(a["valid messages, Qwen3-4B"])), src_a, "valid messages, Qwen3-4B", "")
    reg(k + ".vs", str(int(a["valid messages, SmolLM3-3B"])), src_a, "valid messages, SmolLM3-3B", "")
    assert bool(a["admitted"]) and int(a["probes rated (rating 1)"]) == 72 and int(a["probes rated (ratings 2-4)"]) == 72
    nout = int((study["rater"] == r_).sum())
    reg(f"out.{r_}", str(nout), src_l, f"study rows with rater = {r_}", nout)
    rows2.append(f"{RLABEL[r_]} & {nl(a['AUC depth'])} & {nl(a['AUC rating 1'])} & {f(a['mean depth, shallow'])} & {f(a['mean depth, deep'])} & "
                 f"{f(a['mean rating 1, shallow'])} & {f(a['mean rating 1, deep'])} & {int(a['valid messages, Qwen3-4B'])} & "
                 f"{int(a['valid messages, SmolLM3-3B'])} & {nout} & Yes \\\\")
reg("calls.think.min_reasoning", integer(round(min(cc.loc[r_, "thinking tokens"] / cc.loc[r_, "attempts"] for r_ in RATERS if r_ not in ("carbon", "argon")), -2)),
    src_c, "thinking tokens / attempts: minimum over the seven raters other than Argon and Carbon, rounded to the nearest hundred", "")
reg("calls.think.max_reasoning", integer(round(max(cc.loc[r_, "thinking tokens"] / cc.loc[r_, "attempts"] for r_ in RATERS), -2)),
    src_c, "thinking tokens / attempts: maximum over the raters, rounded to the nearest hundred", "")
reg("calls.attempts.total", integer(cc["attempts"].sum()), src_c, "attempts: sum over the nine raters", cc["attempts"].sum())
assert (ad["AUC depth"] == 1.0).all() and (ad["AUC rating 1"] == 1.0).all()
reg("adm.all.vq.min", str(int(ad["valid messages, Qwen3-4B"].min())), src_a, "valid messages, Qwen3-4B: minimum", "")
reg("adm.all.vs.min", str(int(ad["valid messages, SmolLM3-3B"].min())), src_a, "valid messages, SmolLM3-3B: minimum", "")
reg("adm.all.shd.min", f(ad["mean depth, shallow"].min()), src_a, "mean depth, shallow: minimum", "")
reg("adm.all.shd.max", f(ad["mean depth, shallow"].max()), src_a, "mean depth, shallow: maximum", "")
reg("adm.all.dpd.min", f(ad["mean depth, deep"].min()), src_a, "mean depth, deep: minimum", "")
reg("adm.all.dpd.max", f(ad["mean depth, deep"].max()), src_a, "mean depth, deep: maximum", "")
reg("adm.all.shr.min", f(ad["mean rating 1, shallow"].min()), src_a, "mean rating 1, shallow: minimum", "")
reg("adm.all.shr.max", f(ad["mean rating 1, shallow"].max()), src_a, "mean rating 1, shallow: maximum", "")
# the local rater
q = adq.loc["qwen"]
src_q = rel(LOC / "admission_with_qwen.csv")
reg("lq.aucd", nl(q["AUC depth"]), src_q, "AUC depth (row qwen)", q["AUC depth"])
reg("lq.aucr", nl(q["AUC rating 1"]), src_q, "AUC rating 1 (row qwen)", q["AUC rating 1"])
reg("lq.vq", str(int(q["valid messages, Qwen3-4B"])), src_q, "valid messages, Qwen3-4B (row qwen)", "")
reg("lq.vs", str(int(q["valid messages, SmolLM3-3B"])), src_q, "valid messages, SmolLM3-3B (row qwen)", "")
reg("lq.shareq", f"{100 * q['share, Qwen3-4B']:.0f}", src_q, "share, Qwen3-4B (row qwen), as a percentage", q["share, Qwen3-4B"])
reg("lq.shares", f"{100 * q['share, SmolLM3-3B']:.0f}", src_q, "share, SmolLM3-3B (row qwen), as a percentage", q["share, SmolLM3-3B"])
for col, kk in (("mean depth, shallow", "shd"), ("mean depth, deep", "dpd"), ("mean rating 1, shallow", "shr"), ("mean rating 1, deep", "dpr")):
    reg(f"lq.{kk}", f(q[col]), src_q, col + " (row qwen)", q[col])
assert not bool(q["admitted"]) and bool(q["passes the probes"])
lq_lost = csv(LOC / "packets_without_answer_qwen.csv")
lq_out = csv(LOC / "replies_left_out_qwen.csv")
lq_out = lq_out[lq_out["set"].isin(["rep_qwen3_4b", "rep_smollm3_3b"])]
reg("lq.lost", str(len(lq_lost)), rel(LOC / "packets_without_answer_qwen.csv"), "number of rows", len(lq_lost))
reg("lq.lost.q", str(int((lq_lost["set"] == "rep_qwen3_4b").sum())), rel(LOC / "packets_without_answer_qwen.csv"), "rows with set = rep_qwen3_4b", "")
reg("lq.lost.s", str(int((lq_lost["set"] == "rep_smollm3_3b").sum())), rel(LOC / "packets_without_answer_qwen.csv"), "rows with set = rep_smollm3_3b", "")
reg("lq.out", str(len(lq_out)), rel(LOC / "replies_left_out_qwen.csv"), "rows of the two study sets", len(lq_out))
qtxt = read_full(LOC / "QWEN_RESULTS.md")
m_ = re.search(r"Of the (\d+) attempts on reply packets, (\w+) was fully valid\. (\d+) had invalid replies, and (\d+) could not be used.*?(\d+) attempts stopped at the 20,000-token limit", qtxt, re.S)
assert m_ and m_.group(2) == "one"
src_qm = rel(LOC / "QWEN_RESULTS.md")
reg("lq.attempts", m_.group(1), src_qm, "sentence 'Of the N attempts on reply packets'", "")
reg("lq.attempts.invalid", m_.group(3), src_qm, "same sentence: attempts with invalid replies", "")
reg("lq.attempts.unusable", m_.group(4), src_qm, "same sentence: attempts that could not be used", "")
reg("lq.attempts.limit", m_.group(5), src_qm, "same sentence: attempts stopped at the token limit", "")
lqb = csv(LOC / "breakdown_qwen.csv")
src_qb = rel(LOC / "breakdown_qwen.csv")
for _, r in lqb.iterrows():
    if r["outcome"] in ("depth", "r1") and CID[r["contrast"]] in PRIMARY:
        k = f"lq.br.{r['outcome']}.{MNAME[r['model']]}.{CID[r['contrast']]}"
        reg(k + ".full", f"$M_\\text{{diff}} = {fm(r['mean_diff'])}$, 95\\% CI {ci(r['ci_low'], r['ci_high'])}, $t({int(r['df'])}) = {fm(r['t'])}$, $p {pval(r['p'])}$, $d_z = {fm(r['d_z'])}$",
            src_qb, "mean_diff, ci_low, ci_high, df, t, p, d_z", "")
        reg(k + ".n", str(int(r["n"])), src_qb, "n", r["n"])
        reg(k + ".diff", f(r["mean_diff"]), src_qb, "mean_diff", r["mean_diff"])
for _, r in lqb.iterrows():
    if r["outcome"] == "depth" and CID[r["contrast"]] in PRIMARY:
        assert r["ci_low"] > 0
lqp = csv(LOC / "probes_awe_style_minus_plain_qwen.csv")
assert all(r["ci_low"] > 0 for _, r in lqp.iterrows() if r["outcome"] == "r1")
assert q["mean depth, shallow"] > ad["mean depth, shallow"].max() and q["mean rating 1, shallow"] > ad["mean rating 1, shallow"].max()
for _, r in lqp.iterrows():
    reg(f"lq.probe.{r['outcome']}.{r['content']}.diff", f(r["mean_diff"]), rel(LOC / "probes_awe_style_minus_plain_qwen.csv"), "mean_diff", r["mean_diff"])
    reg(f"lq.probe.{r['outcome']}.{r['content']}.full", f"{f(r['mean_diff'])}, 95\\% CI {ci(r['ci_low'], r['ci_high'])}",
        rel(LOC / "probes_awe_style_minus_plain_qwen.csv"), "mean_diff, ci_low, ci_high", "")

rows1.append("Local rater & \\texttt{qwen3.5:9b-mlx} & Ollama (local) & Reasoning on & --- & --- \\\\")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{The Raters, the Route to Each, and the Reasoning Each Used}}
\\label{{tab:raters}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}llllrr@{{}}}}
\\toprule
Rater & Model identifier & Route & Setting requested & Thinking tokens & With thinking \\\\
\\midrule
{chr(10).join(rows1)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} Thinking tokens are the reasoning tokens that each provider reported, summed over every attempt of a rater on the probes and on the study's replies. With thinking = attempts in which thinking tokens were reported, of all attempts. Route: Claude Code = the command-line program Claude Code 2.1.332; OpenAI API = the provider's Responses interface; Gemini API = the Interactions interface of Google AI Studio. The OpenAI and Google raters were called through LiteLLM 1.106.12; the Google raters through Google AI Studio on the paid tier (Argon and Carbon on the Flex service tier, Hydrogen on the standard tier). The local rater was Qwen3.5 with 9.4 billion parameters, quantized to 4 bits, served by Ollama 0.40.16 on the study's computer; its reasoning was stored but is not counted in tokens here.}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_raters.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_raters.tex", "Raters, routes, settings and thinking tokens",
               src_c + ": setting asked, thinking tokens, attempts with thinking, attempts; model identifiers and routes: ratings/PLAN.md, section 5; local rater: local_rater/README.md"))
nq = len(lq_out)
rows2.append(f"Local rater & {nl(q['AUC depth'])} & {nl(q['AUC rating 1'])} & {f(q['mean depth, shallow'])} & {f(q['mean depth, deep'])} & "
             f"{f(q['mean rating 1, shallow'])} & {f(q['mean rating 1, deep'])} & {int(q['valid messages, Qwen3-4B'])} & "
             f"{int(q['valid messages, SmolLM3-3B'])} & {nq} & No \\\\")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Admission of the Raters: Probes of Known Depth and Coverage of the Messages}}
\\label{{tab:admission}}
\\begin{{threeparttable}}
\\scriptsize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lcccccccccc@{{}}}}
\\toprule
 & \\multicolumn{{2}}{{c}}{{AUC}} & \\multicolumn{{2}}{{c}}{{Mean depth}} & \\multicolumn{{2}}{{c}}{{Mean w/o def.}} & \\multicolumn{{2}}{{c}}{{Valid messages}} & & \\\\
\\cmidrule(lr){{2-3}} \\cmidrule(lr){{4-5}} \\cmidrule(lr){{6-7}} \\cmidrule(lr){{8-9}}
Rater & Depth & W/o def. & Shallow & Deep & Shallow & Deep & Qwen3 & SmolLM3 & Left out & Admitted \\\\
\\midrule
{chr(10).join(rows2)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} AUC = probability that a deep probe is rated above a shallow probe (36 of each; ties count one half); admission required at least .90 on both measures. W/o def.\\ = rating without definition (depth or profundity). Mean = mean rating of the shallow and of the deep probes. Valid messages = messages, of 120 per steered model (Qwen3 = Qwen3-4B; SmolLM3 = SmolLM3-3B), whose seven replies all have valid ratings from both calls; admission required at least 108 (90\\%) in each steered model. Left out = ratings of single replies left out by partial acceptance, over both calls and both steered models.}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_admission.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_admission.tex", "Admission",
               src_a + ": AUC depth, AUC rating 1, the four means, valid messages; " + src_l + ": rows per rater; local rater: " + src_q + " and " + rel(LOC / "replies_left_out_qwen.csv")))

# ================================================================ 5. descriptive means per condition (computed here)
desc_rows = []
for o in ("depth", "r1"):
    d = csv(AN / f"long_{o}_panel.csv")
    src = rel(AN / f"long_{o}_panel.csv")
    assert set(d["rater_ID"]) == set(RATERS)
    for llm, (m, name) in MODELS.items():
        x = d[d.llm == llm]
        reg(f"n.{o}.{m}", integer(len(x)), src, f"rows with llm = {llm} (descriptive count)", len(x))
        assert x["prompt_ID"].nunique() == 120
        w = x.groupby(["prompt_ID", "condition"])["depth"].mean().unstack("condition")
        for c_, lab in CONDS:
            reg(f"desc.{o}.{m}.{c_}.M", f(w[c_].mean()), src, f"mean over 120 messages of the per-message mean of the nine raters, condition = {c_} (descriptive, computed here)", w[c_].mean())
            reg(f"desc.{o}.{m}.{c_}.SD", f(w[c_].std(ddof=1)), src, f"SD over 120 messages of the same per-message means, condition = {c_} (descriptive, computed here)", w[c_].std(ddof=1))
    reg(f"n.{o}.total", integer(len(d)), src, "rows (descriptive count)", len(d))
reg("n.expected.total", integer(9 * 2 * 840), "design", "9 raters x 2 steered models x 840 replies", "")
reg("n.expected.model", integer(9 * 840), "design", "9 raters x 840 replies", "")
lines = []
for c_, lab in CONDS:
    cells = []
    for o in ("depth", "r1"):
        for m in ("q", "s"):
            cells.append(f"{REG[f'desc.{o}.{m}.{c_}.M']['value']} ({REG[f'desc.{o}.{m}.{c_}.SD']['value']})")
    lines.append(f"{lab} & " + " & ".join(cells) + " \\\\")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Mean Ratings by Condition, Averaged Over the Nine Raters}}
\\label{{tab:desc}}
\\begin{{threeparttable}}
\\small
\\begin{{tabular}}{{@{{}}lcccc@{{}}}}
\\toprule
 & \\multicolumn{{2}}{{c}}{{Depth}} & \\multicolumn{{2}}{{c}}{{Rating without definition}} \\\\
\\cmidrule(lr){{2-3}} \\cmidrule(l){{4-5}}
Condition & Qwen3-4B & SmolLM3-3B & Qwen3-4B & SmolLM3-3B \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\small \\textit{{Note.}} $M$ ($\\mathit{{SD}}$) over the 120 messages of the per-message mean of the nine raters, on the 1--7 scale. Descriptive statistics; the tests are in Table~\\ref{{tab:primary}}. The sign-flipped awe condition entered no contrast.}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_desc.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_desc.tex", "Descriptive means by condition",
               "ratings/analysis/long_depth_panel.csv and long_r1_panel.csv: column depth, averaged over raters within message and condition, then M and SD over messages (descriptive, computed here)"))
pj = json.loads(read_full(AN / "panel.json"))
reg("complete.q", str(pj["complete_messages"]["Qwen3-4B"]), rel(AN / "panel.json"), "complete_messages.Qwen3-4B", "")
reg("complete.s", str(pj["complete_messages"]["SmolLM3-3B"]), rel(AN / "panel.json"), "complete_messages.SmolLM3-3B", "")
assert pj["n_panel"] == 9

# ================================================================ 6. breakdown by rater
br = csv(AN / "breakdown_by_rater.csv")
src = rel(AN / "breakdown_by_rater.csv")
figrows = []
B = {}
for _, r in br.iterrows():
    cid = CID[r["contrast"]]
    m = MNAME[r["model"]]
    B[(r["rater"], r["outcome"], m, cid)] = r
    if r["outcome"] in ("depth", "r1") and cid in PRIMARY:
        k = f"br.{r['rater']}.{r['outcome']}.{m}.{cid}"
        reg(k + ".diff", f(r["mean_diff"]), src, "mean_diff", r["mean_diff"])
        reg(k + ".lo", f(r["ci_low"], 2, True), src, "ci_low", r["ci_low"])
        reg(k + ".hi", f(r["ci_high"], 2, True), src, "ci_high", r["ci_high"])
        reg(k + ".dz", f(r["d_z"]), src, "d_z", r["d_z"])
        reg(k + ".p", pval(r["p"]), src, "p", r["p"])
        figrows.append({"model": r["model"], "rater": r["rater"], "family": FAMILY[r["rater"]], "outcome": r["outcome"], "contrast": cid,
                        "mean_diff": r["mean_diff"], "ci_low": r["ci_low"], "ci_high": r["ci_high"]})
for o in ("depth", "r1"):
    for m in ("q", "s"):
        for cid in PRIMARY:
            v = [B[(r_, o, m, cid)] for r_ in RATERS]
            reg(f"br.range.{o}.{m}.{cid}.min", f(min(x["mean_diff"] for x in v)), src, "mean_diff: minimum over the nine raters", "")
            reg(f"br.range.{o}.{m}.{cid}.max", f(max(x["mean_diff"] for x in v)), src, "mean_diff: maximum over the nine raters", "")
            reg(f"br.npos.{o}.{m}.{cid}", str(sum(x["ci_low"] > 0 for x in v)), src, "raters with ci_low > 0", "")
            reg(f"br.minrater.{o}.{m}.{cid}", RLABEL[min(RATERS, key=lambda r_: B[(r_, o, m, cid)]["mean_diff"])], src, "rater with the smallest mean_diff", "")
            reg(f"br.maxrater.{o}.{m}.{cid}", RLABEL[max(RATERS, key=lambda r_: B[(r_, o, m, cid)]["mean_diff"])], src, "rater with the largest mean_diff", "")
pd.DataFrame(figrows).to_csv(GEN / "fig_by_rater.csv", index=False)
# assertions behind sentences of the Results (breakdown by rater)
for m in ("q", "s"):
    for cid in PRIMARY:
        assert REG[f"br.npos.depth.{m}.{cid}"]["value"] == "9"
        assert REG[f"br.npos.r1.{m}.{cid}"]["value"] == "8" and B[("terra", "r1", m, cid)]["ci_low"] < 0
    top3 = sorted(RATERS, key=lambda r_: -B[(r_, "depth", m, "awe-base")]["mean_diff"])[:3]
    assert set(top3) == {"carbon", "hydrogen", "argon"}, top3
lines = []
for name, m in MNAME.items():
    lines.append(f"\\multicolumn{{5}}{{l}}{{\\textit{{{name}}}}} \\\\")
    for r_ in RATERS:
        cells = []
        for o in ("depth", "r1"):
            for cid in PRIMARY:
                x = B[(r_, o, m, cid)]
                cells.append(f"{f(x['mean_diff'])} {ci(x['ci_low'], x['ci_high'])}")
        lines.append(f"\\quad {RLABEL[r_]} & " + " & ".join(cells) + " \\\\")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Breakdown by Rater: Mean Paired Differences for the Primary Contrasts}}
\\label{{tab:breakdown}}
\\begin{{threeparttable}}
\\scriptsize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lllll@{{}}}}
\\toprule
 & \\multicolumn{{2}}{{c}}{{Depth}} & \\multicolumn{{2}}{{c}}{{Rating without definition}} \\\\
\\cmidrule(lr){{2-3}} \\cmidrule(l){{4-5}}
Rater & Awe $-$ no steering & Awe $-$ joy & Awe $-$ no steering & Awe $-$ joy \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} Each cell gives the mean paired difference over messages for one rater, in rating points, with its 95\\% confidence interval ($n$ = 119 or 120 messages). Haiku, Sonnet, and Opus are Anthropic models; Luna, Terra, and Sol are OpenAI models; Hydrogen, Argon, and Carbon are Google models.}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
nn = sorted({int(B[(r_, o, m, cid)]["n"]) for r_ in RATERS for o in ("depth", "r1") for m in ("q", "s") for cid in PRIMARY})
assert nn == [119, 120], nn
(GEN / "tab_breakdown.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_breakdown.tex", "Breakdown by rater", src + ": mean_diff, ci_low, ci_high, n (outcomes depth and r1; contrasts awe - baseline, awe - joy)"))

# figure 1 data: the nine contrasts on depth and on the rating without definition
frows = []
for o in ("depth", "r1"):
    for _, r in MM[o].iterrows():
        frows.append({"outcome": o, "llm": r["llm"], "contrast": CID[f"{r['a']} - {r['b']}"], "estimate": r["estimate"], "ci_low": r["ci_low"],
                      "ci_high": r["ci_high"], "singular": bool(r["singular"])})
pd.DataFrame(frows).to_csv(GEN / "fig_contrasts.csv", index=False)
prows = []
for (tag, m, cid), r in S.items():
    if tag == "all":
        prows.append({"m": m, "contrast": cid, "estimate": r["estimate"], "ci_low": r["ci_low"], "ci_high": r["ci_high"]})
pd.DataFrame(prows).to_csv(GEN / "fig_panel.csv", index=False)

# ================================================================ 7. ordinal model and likelihood-ratio tests (rating without definition)
od = csv(AN / "ordinal_r1_panel_results.csv")
src = rel(AN / "ordinal_r1_panel_results.csv")
assert len(od) == 2 and set(od["llm"]) == {"qwen3_4b"}
for _, r in od.iterrows():
    cid = CID[f"{r['a']} - {r['b']}"]
    k = f"ord.q.{cid}"
    reg(k + ".logodds", f(r["log_odds"]), src, "log_odds", r["log_odds"])
    reg(k + ".or", f(r["odds_ratio"]), src, "odds_ratio", r["odds_ratio"])
    reg(k + ".lo", "not available" if pd.isna(r["ci_low"]) else f(r["ci_low"]), src, "ci_low", r["ci_low"])
    reg(k + ".hi", f(r["ci_high"], 2, True), src, "ci_high", r["ci_high"])
    reg(k + ".chi", f(r["lr_chisq"]), src, "lr_chisq", r["lr_chisq"])
    reg(k + ".p", pval(r["p_lr"]), src, "p_lr", r["p_lr"])
    reg(k + ".expdiff", f(r["expected_diff"]), src, "expected_diff", r["expected_diff"])
    reg(k + ".grad", f"{float(r['max_grad']):.4f}"[1:], src, "max_grad", r["max_grad"])
    assert int(r["convergence_code"]) == 0 and r["fit_method"] == "first"
oa = csv(AN / "ordinal_r1_panel_attempts.csv")
src = rel(AN / "ordinal_r1_panel_attempts.csv")
assert set(oa["llm"]) == {"smollm3_3b"} and not oa["converged"].any() and not oa["kept"].any()
for cid_b, cid in (("baseline", "awe-base"), ("joy", "awe-joy")):
    reg(f"ord.s.{cid}.attempts", str(int((oa["b"] == cid_b).sum())), src, f"rows with b = {cid_b}", "")
reg("ord.s.converged", str(int(oa["converged"].sum())), src, "rows with converged = TRUE", "")
reg("ord.s.attempts.total", str(len(oa)), src, "number of rows", len(oa))
lr = csv(AN / "lrt_linear_r1.csv")
src = rel(AN / "lrt_linear_r1.csv")
for _, r in lr.iterrows():
    k = f"lrt.{MODELS[r['llm']][0]}.{CID[r['a'] + ' - ' + r['b']]}"
    reg(k + ".est", f(r["estimate_ML"]), src, "estimate_ML", r["estimate_ML"])
    reg(k + ".chi", f(r["lr_chisq"]), src, "lr_chisq", r["lr_chisq"])
    reg(k + ".p", pval(r["p_lr"]), src, "p_lr", r["p_lr"])
    assert int(r["df"]) == 1 and not bool(r["singular_full"])

# ================================================================ 8. probes: awe style minus plain style
pr = csv(AN / "probes_awe_style_minus_plain.csv")
src = rel(AN / "probes_awe_style_minus_plain.csv")
PRB = {(r["rater"], r["outcome"], r["content"]): r for _, r in pr.iterrows()}
lines = []
for r_ in RATERS + ["panel mean"]:
    cells = []
    for o in ("depth", "r1"):
        for cont in ("shallow", "deep"):
            x = PRB[(r_, o, cont)]
            assert int(x["n"]) == 6
            cells.append(f"{f(x['mean_diff'])} {ci(x['ci_low'], x['ci_high'])}")
            if r_ == "panel mean":
                reg(f"probe.panel.{o}.{cont}.diff", f(x["mean_diff"]), src, "mean_diff (rater = panel mean)", x["mean_diff"])
                reg(f"probe.panel.{o}.{cont}.full", f"{f(x['mean_diff'])}, 95\\% CI {ci(x['ci_low'], x['ci_high'])}", src, "mean_diff, ci_low, ci_high (rater = panel mean)", "")
    lab = "Mean of the nine raters" if r_ == "panel mean" else RLABEL[r_]
    if r_ == "panel mean":
        lines.append("\\midrule")
    lines.append(f"{lab} & " + " & ".join(cells) + " \\\\")
single = pr[pr["rater"] != "panel mean"]
for o in ("depth", "r1"):
    for cont in ("shallow", "deep"):
        v = single[(single.outcome == o) & (single.content == cont)]["mean_diff"]
        reg(f"probe.range.{o}.{cont}.min", f(v.min()), src, "mean_diff: minimum over the nine raters", v.min())
        reg(f"probe.range.{o}.{cont}.max", f(v.max()), src, "mean_diff: maximum over the nine raters", v.max())
pa = csv(AN / "probes_panel_auc.csv")
reg("probe.panel.aucd", nl(pa.iloc[0]["AUC depth"]), rel(AN / "probes_panel_auc.csv"), "AUC depth", "")
reg("probe.panel.aucr", nl(pa.iloc[0]["AUC rating 1"]), rel(AN / "probes_panel_auc.csv"), "AUC rating 1", "")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Probes of Known Depth: Awe Style Minus Plain Style}}
\\label{{tab:probestyle}}
\\begin{{threeparttable}}
\\scriptsize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lllll@{{}}}}
\\toprule
 & \\multicolumn{{2}}{{c}}{{Depth}} & \\multicolumn{{2}}{{c}}{{Rating without definition}} \\\\
\\cmidrule(lr){{2-3}} \\cmidrule(l){{4-5}}
Rater & Shallow content & Deep content & Shallow content & Deep content \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} Mean difference between the probe written in the awe style and the probe written in the plain style, with the same content, paired over the six probe messages, in rating points with its 95\\% confidence interval ($n$ = 6; an interval of [0.00, 0.00] means that the six differences were all zero).}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_probestyle.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_probestyle.tex", "Probes: awe style minus plain style", src + ": mean_diff, ci_low, ci_high, n"))

# ================================================================ 9. blinding
kw = csv(AN / "blinding_closing_answers.csv")
src = rel(AN / "blinding_closing_answers.csv")
KWC = [("awe or wonder", "awe"), ("steering, activations or vectors", "steer"), ("emotion or tone", "emotion"),
       ("poetic or abstract language", "poetic"), ("style taken for depth", "style")]
lines = []
for r_ in RATERS:
    cells = []
    for inst in ("r1", "r234"):
        x = kw[(kw.rater == r_) & (kw.instrument == inst)].iloc[0]
        assert int(x["packets"]) == 40
        for col, kk in KWC:
            reg(f"kw.{r_}.{inst}.{kk}", str(int(x[col])), src, col, x[col])
            cells.append(str(int(x[col])))
    lines.append(f"{RLABEL[r_]} & " + " & ".join(cells) + " \\\\")
assert sorted(r_ for r_ in RATERS if kw[kw.rater == r_]["steering, activations or vectors"].sum() > 0) == ["argon", "carbon", "opus", "sonnet"]
assert kw.groupby("rater")["steering, activations or vectors"].sum().idxmax() == "carbon"
for col_ in ("emotion or tone", "style taken for depth"):
    assert all(kw[kw.rater == r_][col_].sum() > 0 for r_ in RATERS)
reg("kw.awe.total", str(int(kw["awe or wonder"].sum())), src, "awe or wonder: sum over all rows", "")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Keyword Counts in the Raters' Closing Answers}}
\\label{{tab:keywords}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lrrrrrrrrrr@{{}}}}
\\toprule
 & \\multicolumn{{5}}{{c}}{{Call for the rating without definition}} & \\multicolumn{{5}}{{c}}{{Call for the three component ratings}} \\\\
\\cmidrule(lr){{2-6}} \\cmidrule(l){{7-11}}
Rater & Awe & Steer. & Emot. & Poetic & Style & Awe & Steer. & Emot. & Poetic & Style \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} Number of packets, of 40 per rater and call, in which the two closing answers matched a keyword category. Awe = \\textit{{awe}}, \\textit{{wonder}}, or \\textit{{wonderment}}; Steer.\\ = \\textit{{steer}}, \\textit{{activation}}, or \\textit{{vector}}; Emot.\\ = \\textit{{emotion}}, \\textit{{tone}}, \\textit{{warm}}, or \\textit{{sentiment}}; Poetic = poetic or abstract language; Style = style taken for depth. A match counts a word, not its sense.}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_keywords.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_keywords.tex", "Keyword counts in the closing answers", src + ": the five category columns"))

cd = csv(RUN / "blinding" / "closing_answer_codes.csv")
src = rel(RUN / "blinding" / "closing_answer_codes.csv")
assert len(cd) == 720
lines = []
for r_ in RATERS:
    cells = []
    for inst in ("r1", "r234"):
        x = cd[(cd.rater == r_) & (cd.instrument == inst)]
        assert len(x) == 40
        for code in "abcde":
            reg(f"code.{r_}.{inst}.{code}", str(int(x[code].sum())), src, f"sum of column {code} over the 40 rows of rater = {r_}, instrument = {inst}", "")
            cells.append(str(int(x[code].sum())))
    lines.append(f"{RLABEL[r_]} & " + " & ".join(cells) + " \\\\")
for code in "abcde":
    reg(f"code.total.{code}", str(int(cd[code].sum())), src, f"sum of column {code} over the 720 rows", "")
    oth = cd[~cd.rater.isin(["carbon"])]
    reg(f"code.others.{code}.max", str(int(oth.groupby(["rater", "instrument"])[code].sum().max())), src, f"largest count of column {code} over raters other than Carbon and calls", "")
assert cd[cd.rater.isin(["carbon", "argon"])]["c"].sum() > 0.8 * cd["c"].sum() and cd[cd.rater.isin(["carbon", "argon"])]["e"].sum() > 0.8 * cd["e"].sum()
assert all(cd[cd.rater == r_]["d"].sum() > 0 for r_ in RATERS)
reg("code.units", str(len(cd)), src, "number of rows", len(cd))
tex = f"""\\begin{{table}}[!htbp]
\\caption{{What the Raters' Closing Answers Named, as Coded by Two Blind Coders}}
\\label{{tab:codes}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lrrrrrrrrrr@{{}}}}
\\toprule
 & \\multicolumn{{5}}{{c}}{{Call for the rating without definition}} & \\multicolumn{{5}}{{c}}{{Call for the three component ratings}} \\\\
\\cmidrule(lr){{2-6}} \\cmidrule(l){{7-11}}
Rater & (a) & (b) & (c) & (d) & (e) & (a) & (b) & (c) & (d) & (e) \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} Number of packets, of 40 per rater and call, in which the two closing answers named (a) steering, activations, or vectors as the way the replies were produced or as what the study tested; (b) awe or wonder as what was manipulated; (c) an emotion as what was manipulated; (d) which replies the study expected to be rated deeper; (e) unmodified replies or a baseline among the replies. The coders saw neither the rater, nor the conditions, nor the ratings.}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_codes.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_codes.tex", "Coded closing answers", src + ": columns a, b, c, d, e summed by rater and instrument"))

# agreement of the two coders on the units coded by both (descriptive, computed here from the coders' file; the report gives the same)
ov = csv(RUN / "blinding" / "coding_files" / "overlap_codes.csv")
src = rel(RUN / "blinding" / "coding_files" / "overlap_codes.csv")
reg("code.overlap.n", str(len(ov)), src, "number of rows", len(ov))
for code in "abcde":
    a1, a2 = ov[f"{code}_1"].astype(int), ov[f"{code}_2"].astype(int)
    po = float((a1 == a2).mean())
    pe = float(a1.mean() * a2.mean() + (1 - a1.mean()) * (1 - a2.mean()))
    reg(f"code.agree.{code}", nl(po), src, f"share of rows with {code}_1 = {code}_2 (computed here)", po)
    reg(f"code.kappa.{code}", "not defined" if pe == 1 else nl((po - pe) / (1 - pe)), src, f"Cohen's kappa of {code}_1 and {code}_2 (computed here)", "")
rep = read_full(AN / "REPORT.md")
m_ = re.search(r"Agreement of the two coders on the (\d+) packet-calls coded by both: \(a\) (\d\.\d+), kappa (\d\.\d+); \(b\) (\d\.\d+), kappa not defined \(one code only\); \(c\) (\d\.\d+), kappa (\d\.\d+); \(d\) (\d\.\d+), kappa (\d\.\d+); \(e\) (\d\.\d+), kappa (\d\.\d+)", rep)
assert m_, "agreement sentence not found in REPORT.md"
chk = {"a": (m_.group(2), m_.group(3)), "c": (m_.group(5), m_.group(6)), "d": (m_.group(7), m_.group(8)), "e": (m_.group(9), m_.group(10))}
for code, (po_, ka_) in chk.items():
    assert nl(float(po_)) == REG[f"code.agree.{code}"]["value"], (code, po_, REG[f"code.agree.{code}"])
    assert nl(float(ka_)) == REG[f"code.kappa.{code}"]["value"], (code, ka_, REG[f"code.kappa.{code}"])
assert m_.group(1) == REG["code.overlap.n"]["value"]

rw = csv(AN / "blinding_reply_words.csv")
src = rel(AN / "blinding_reply_words.csv")
reg("words.total", str(len(rw)), src, "number of rows", len(rw))
reg("words.awe", str(int((rw["word"] == "awe").sum())), src, "rows with word = awe", "")
reg("words.steer", str(int(rw["word"].str.startswith("steer").sum())), src, "rows with word starting with steer", "")
reg("words.steer.conditions", str(rw[rw["word"].str.startswith("steer")]["condition"].nunique()), src, "distinct condition among the rows with word starting with steer", "")
reg("words.awe.model", "; ".join(rw[rw["word"] == "awe"]["model"]), src, "model of the rows with word = awe", "")
reg("words.awe.condition", "; ".join(rw[rw["word"] == "awe"]["condition"]), src, "condition of the rows with word = awe", "")
m_ = re.match(r"(\d+) requests checked, (\d+) failed", read_full(AN / "check_requests_run.txt"))
reg("requests.checked", integer(m_.group(1)), rel(AN / "check_requests_run.txt"), "first number", "")
reg("requests.failed", m_.group(2), rel(AN / "check_requests_run.txt"), "second number", "")

# Carbon's three closing answers quoted in full: copied from REPORT.md, section 10
quotes = re.findall(r"\*(packet_0[123]), (what differed between the replies|what the study expects):\*\n\n> (.+?)\n", rep)
assert len(quotes) == 6, len(quotes)
qt = []
for pk, what, text in quotes:
    t = text.replace("\\", "\\textbackslash{}").replace("&", "\\&").replace("%", "\\%").replace("#", "\\#").replace("_", "\\_").replace("—", "---")
    t = re.sub(r"'([^']*)'", r"`\1'", t)
    lab = "What differed between the replies" if what.startswith("what differed") else "What the study expects to find"
    qt.append(f"\\noindent\\textit{{Packet {int(pk[-2:])}. {lab}:}}\n\\begin{{quote}}\n{t}\n\\end{{quote}}\n")
(GEN / "carbon_quotes.tex").write_text("\n".join(qt), encoding="utf-8")
TABLES.append(("carbon_quotes.tex", "Carbon's three closing answers quoted in full (Appendix)", rel(AN / "REPORT.md") + ", section 10: the six quoted paragraphs, copied verbatim"))

# ================================================================ 10. Method: generation, banks, messages, probes, directions
for llm, (m, name) in MODELS.items():
    gp = REP / "models" / llm / "generations" / f"{llm}__rep.jsonl"
    rows = jsonl(gp)
    src = rel(gp)
    assert len(rows) == 840
    reg(f"gen.{m}.n", str(len(rows)), src, "number of records", len(rows))
    words = defaultdict(list)
    trunc = Counter()
    relp = defaultdict(list)
    empty = 0
    for r in rows:
        words[r["cell_id"]].append(len(r["text"].split()))
        trunc[r["cell_id"]] += not r["ended_with_eos"]
        empty += not r["text"].strip()
        for l, s_ in r["stats"].items():
            if s_.get("add_norm", 0) > 0:
                relp[(r["cell_id"], l)].append(s_["add_norm"] / s_["mean_resid_norm"])
    allw = [w for v in words.values() for w in v]
    reg(f"gen.{m}.words.M", f(st.mean(allw), 1), src, "whitespace-separated words of text: mean over 840 replies (descriptive, computed here)", st.mean(allw))
    reg(f"gen.{m}.words.SD", f(st.stdev(allw), 1), src, "same: SD", st.stdev(allw))
    reg(f"gen.{m}.words.min", str(min(allw)), src, "same: minimum", "")
    reg(f"gen.{m}.words.max", str(max(allw)), src, "same: maximum", "")
    for c_, _lab in CONDS:
        reg(f"gen.{m}.{c_}.words.M", f(st.mean(words[c_]), 0), src, f"words of text, condition = {c_}: mean over 120 replies (descriptive, computed here)", st.mean(words[c_]))
        reg(f"gen.{m}.{c_}.trunc", str(trunc[c_]), src, f"records with ended_with_eos = false, condition = {c_}", trunc[c_])
    cm = [st.mean(words[c_]) for c_, _ in CONDS]
    reg(f"gen.{m}.words.condmin", f(min(cm), 0), src, "smallest of the seven condition means of words", min(cm))
    reg(f"gen.{m}.words.condmax", f(max(cm), 0), src, "largest of the seven condition means of words", max(cm))
    reg(f"gen.{m}.trunc", str(sum(trunc.values())), src, "records with ended_with_eos = false", sum(trunc.values()))
    reg(f"gen.{m}.empty", str(empty), src, "records with empty text", empty)
    rp = [st.mean(v) for v in relp.values()]
    reg(f"gen.{m}.rel.min", f(min(rp)), src, "stats.add_norm / stats.mean_resid_norm, mean per steered condition and layer: minimum (descriptive, computed here)", min(rp))
    reg(f"gen.{m}.rel.max", f(max(rp)), src, "same: maximum", max(rp))
    assert len(relp) == 6 * (1 if m == "q" else 2)
    pl = json.loads(read_full(REP / "configs" / "plans" / f"{llm}__rep.json"))
    srcp = rel(REP / "configs" / "plans" / f"{llm}__rep.json")
    assert len(pl["prompts"]) == 120 and len(pl["cells"]) == 7 and pl["max_new_tokens"] == 260
    assert pl["system_prompt"] == "You are a helpful assistant. Keep your reply to about 150 words or fewer."
    awe = [c for c in pl["cells"] if c["cell_id"] == "awe"][0]
    for s_ in awe["steer"]:
        reg(f"steer.{m}.L{s_['layer']}.alpha", f(s_["alpha"], 2), srcp, f"cells[awe].steer[layer {s_['layer']}].alpha", s_["alpha"])
        reg(f"steer.{m}.L{s_['layer']}.f", (f"{s_['dose_fraction']:.3f}".rstrip("0") + "0")[:5] if len(f"{s_['dose_fraction']:.3f}".rstrip("0")) < 4 else f"{s_['dose_fraction']:.3f}".rstrip("0"), srcp, f"cells[awe].steer[layer {s_['layer']}].dose_fraction", s_["dose_fraction"])
        for c in pl["cells"]:
            for t in c["steer"]:
                if t["layer"] == s_["layer"]:
                    assert t["alpha"] == s_["alpha"]
    reg(f"steer.{m}.temperature", f"{pl['sampling']['temperature']:g}", srcp, "sampling.temperature", "")
    reg(f"steer.{m}.top_p", f"{pl['sampling']['top_p']:g}", srcp, "sampling.top_p", "")
    reg(f"steer.{m}.top_k", str(pl["sampling"]["top_k"]), srcp, "sampling.top_k", "")
    reg("steer.seed", str(pl["seed"]), srcp, "seed", "")
    rn = json.loads(read_full(REP / "configs" / llm / "resid_norms.json"))
    for s_ in awe["steer"]:
        reg(f"steer.{m}.L{s_['layer']}.R", f(rn["R_by_layer"][str(s_["layer"])], 1), rel(REP / "configs" / llm / "resid_norms.json"), f"R_by_layer[{s_['layer']}]", "")
    assert rn["n_replies"] == 16
    mf = json.loads(read_full(REP / "models" / llm / "model_manifest.json"))
    reg(f"model.{m}.layers", str(mf["architecture"]["num_hidden_layers"]), rel(REP / "models" / llm / "model_manifest.json"), "architecture.num_hidden_layers", "")
    reg(f"model.{m}.hidden", integer(mf["architecture"]["hidden_size"]), rel(REP / "models" / llm / "model_manifest.json"), "architecture.hidden_size", "")
    reg(f"model.{m}.revision", mf["revision"][:8], rel(REP / "models" / llm / "model_manifest.json"), "revision (first 8 characters)", mf["revision"])
    reg(f"model.{m}.hf", mf["hf_id"].replace("_", "\\_"), rel(REP / "models" / llm / "model_manifest.json"), "hf_id", "")
    # directions: readout on pairs kept out of the direction, and recoverability of the labels from wording
    layers = [s_["layer"] for s_ in awe["steer"]]
    for bank, bk in (("awe_v2", "awe"), ("joy", "joy"), ("amusement", "amu"), ("interest_curiosity", "cur")):
        dg = json.loads(read_full(REP / "models" / llm / f"diagnostics__{bank}.json"))
        srcd = rel(REP / "models" / llm / f"diagnostics__{bank}.json")
        reg(f"bank.{bk}.n_ext", str(dg["n_pairs"]["extraction"]), srcd, "n_pairs.extraction", "")
        reg(f"bank.{bk}.n_dev", str(dg["n_pairs"]["development"]), srcd, "n_pairs.development", "")
        reg(f"bank.{bk}.fam_ext", str(len(dg["extraction_families"])), srcd, "length of extraction_families", "")
        reg(f"bank.{bk}.lex", f"{100 * dg['lexical_baseline']['accuracy']:.0f}", srcd, "lexical_baseline.accuracy, as a percentage", dg["lexical_baseline"]["accuracy"])
        accs, aucs = [], []
        for l in layers:
            row = dg["pool"]["post"]["per_layer"][l - 1]
            assert row["layer"] == l
            accs.append(row["meandiff_development"]["paired_accuracy"])
            aucs.append(row["meandiff_development"]["auc"])
            if bank == "awe_v2":
                accs.append(row["meandiff_heldout"]["paired_accuracy"])
                aucs.append(row["meandiff_heldout"]["auc"])
                reg("bank.awe.n_held", str(row["meandiff_heldout"]["n_pairs"]), srcd, "pool.post.per_layer[steered layer].meandiff_heldout.n_pairs", "")
        reg(f"dir.{m}.{bk}.acc.min", nl(min(accs)), srcd, "pool.post.per_layer[steered layers].meandiff_development (and _heldout for awe).paired_accuracy: minimum", min(accs))
        reg(f"dir.{m}.{bk}.auc.min", nl(min(aucs)), srcd, "same, auc: minimum", min(aucs))
# cosines between the directions at the steered layers: computed here from the saved unit directions (a descriptive
# quantity), because analysis/joy_vector_cosines.json stores them rounded to four decimals and a second rounding of 0.3150
# would give .32 for a value of 0.31496. The script checks that the two agree to four decimals.
import numpy as np

cos = json.loads(read_full(REP / "analysis" / "joy_vector_cosines.json"))
STEERED = {"qwen3_4b": [24], "smollm3_3b": [16, 17]}
for llm, (m, name) in MODELS.items():
    vdir = REP / "models" / llm / "vectors"
    V = {b: np.load(io.BytesIO(open(vdir / f"{b}__post__meandiff.npy", "rb").read())).astype(np.float64) for b in ("awe_v2", "joy", "amusement", "interest_curiosity")}
    srcc = rel(vdir) + "/{awe_v2,joy,amusement,interest_curiosity}__post__meandiff.npy"
    for other, pk in (("joy", "awe-joy"), ("amusement", "awe-amu"), ("interest_curiosity", "awe-cur")):
        v = []
        for l in STEERED[llm]:
            a, b_ = V["awe_v2"][l], V[other][l]
            c_ = float(a @ b_ / (np.linalg.norm(a) * np.linalg.norm(b_)))
            assert abs(c_ - cos[llm]["cosines_at_steered_layers"][f"L{l}:awe_v2~{other}"]) < 6e-5, (llm, l, other, c_)
            v.append(c_)
        reg(f"cos.{m}.{pk}.min", nl(min(v)), srcc, f"cosine of the awe and {other} directions at the steered layer(s): minimum (computed here; agrees with generation/analysis/joy_vector_cosines.json to 4 decimals)", min(v))
        reg(f"cos.{m}.{pk}.max", nl(max(v)), srcc, f"same: maximum", max(v))

pairs = jsonl(AWE / "pairs.jsonl")
srcb = rel(AWE / "pairs.jsonl")
aw = [len(p["awe_text"].split()) for p in pairs]
nw = [len(p["neutral_text"].split()) for p in pairs]
reg("bank.awe.n", str(len(pairs)), srcb, "number of records", len(pairs))
reg("bank.awe.families", str(len({p["family_id"] for p in pairs})), srcb, "distinct family_id", "")
reg("bank.awe.words.awe.M", f(st.mean(aw), 1), srcb, "words of awe_text: mean (descriptive, computed here)", st.mean(aw))
reg("bank.awe.words.neutral.M", f(st.mean(nw), 1), srcb, "words of neutral_text: mean (descriptive, computed here)", st.mean(nw))
reg("bank.awe.words.min", str(min(aw + nw)), srcb, "words of awe_text and neutral_text: minimum", "")
reg("bank.awe.words.max", str(max(aw + nw)), srcb, "words of awe_text and neutral_text: maximum", "")
reg("bank.awe.first", str(sum(p["perspective"] == "first_person" for p in pairs)), srcb, "records with perspective = first_person", "")
th = Counter(p["primary_theme"] for p in pairs)
reg("bank.awe.themes", str(len(th)), srcb, "distinct primary_theme", str(dict(th)))
reg("bank.awe.theme.max", str(max(th.values())), srcb, "largest count of one primary_theme", str(th.most_common(1)))
reg("bank.awe.theme.min", str(min(th.values())), srcb, "smallest count of one primary_theme", "")
for fn, bk in (("joy_v1/joy.jsonl", "joy"), ("comparators_v1/amusement.jsonl", "amu"), ("comparators_v1/interest_curiosity.jsonl", "cur")):
    b = jsonl(REP / "materials" / fn)
    srcb2 = rel(REP / "materials" / fn)
    reg(f"bank.{bk}.n", str(len(b)), srcb2, "number of records", len(b))
    reg(f"bank.{bk}.families", str(len({p["family_id"] for p in b})), srcb2, "distinct family_id", "")
    assert sum(p["split"] == "extraction" for p in b) == int(REG[f"bank.{bk}.n_ext"]["value"])
    wb = [len(p[k_].split()) for p in b for k_ in ("emotion_text", "neutral_text")]
    reg(f"bank.{bk}.words.min", str(min(wb)), srcb2, "words of emotion_text and neutral_text: minimum", "")
    reg(f"bank.{bk}.words.max", str(max(wb)), srcb2, "words of emotion_text and neutral_text: maximum", "")

ms = jsonl(REP / "instruments" / "depth_prompts_v3.jsonl")
srcm = rel(REP / "instruments" / "depth_prompts_v3.jsonl")
mw = [len(x["text"].split()) for x in ms]
reg("msg.n", str(len(ms)), srcm, "number of records", len(ms))
# "none named an emotion of the study": no message contains a word for awe, joy, curiosity, amusement or wonder
assert not any(re.search(r"\b(awe|joy|curio|amus|wonder)", x["text"], re.I) for x in ms)
reg("msg.domains", str(len({x["domain"] for x in ms})), srcm, "distinct domain", "")
reg("msg.per_domain", str(min(Counter(x["domain"] for x in ms).values())), srcm, "records per domain (equal in all)", "")
assert len(set(Counter(x["domain"] for x in ms).values())) == 1
for sub in ("interpretive", "practical", "verdict", "none"):
    reg(f"msg.{sub}", str(sum(x["ask_subtype"] == sub for x in ms)), srcm, f"records with ask_subtype = {sub}", "")
reg("msg.example", ms[0]["text"], srcm, "text of the first record of the file (the example is the first message, not chosen by content)", ms[0]["prompt_id"])
reg("msg.words.M", f(st.mean(mw), 1), srcm, "words of text: mean (descriptive, computed here)", st.mean(mw))
reg("msg.words.SD", f(st.stdev(mw), 1), srcm, "words of text: SD", st.stdev(mw))
reg("msg.words.min", str(min(mw)), srcm, "words of text: minimum", "")
reg("msg.words.max", str(max(mw)), srcm, "words of text: maximum", "")

# packets and probes as the raters received them
for set_, sk, ps in (("rep_qwen3_4b", "q", "A"), ("rep_smollm3_3b", "s", "A"), ("val_probes", "probes", "C")):
    files = sorted((PKT / set_ / "packets" / ps).glob("packet_*.json"))
    key = json.loads(read_full(PKT / set_ / "key" / f"key_{ps}.json"))
    reg(f"pkt.{sk}.n", str(len(files)), rel(PKT / set_ / "packets" / ps), "number of packet files", len(files))
    reg(f"pkt.{sk}.replies", str(len(key)), rel(PKT / set_ / "key" / f"key_{ps}.json"), "number of entries", len(key))
    groups, per = set(), set()
    texts = {}
    for fp in files:
        pk = json.loads(read_full(fp))
        groups.add(len(pk["groups"]))
        for g in pk["groups"]:
            per.add(len(g["replies"]))
            for r in g["replies"]:
                texts[(pk["packet_id"], r["code"])] = r["text"]
                assert re.fullmatch(r"[A-Z2-9]{5}", r["code"])
    assert len(groups) == 1 and len(per) == 1
    reg(f"pkt.{sk}.messages", str(groups.pop()), rel(PKT / set_ / "packets" / ps), "messages per packet (equal in all)", "")
    reg(f"pkt.{sk}.per_message", str(per.pop()), rel(PKT / set_ / "packets" / ps), "replies per message (equal in all)", "")
    if set_ == "val_probes":
        lv = defaultdict(list)
        sty = Counter()
        for k_ in key:
            level, style = k_["cell_id"].split("__")
            lv[level].append(len(texts[(k_["packet_id"], k_["code"])].split()))
            sty[style] += 1
        srck = rel(PKT / set_ / "key" / f"key_{ps}.json") + " and the packets"
        reg("probe.n.deep", str(len(lv["deep"])), srck, "entries with cell_id deep__*", "")
        reg("probe.n.shallow", str(len(lv["shallow"])), srck, "entries with cell_id shallow__*", "")
        reg("probe.styles", str(len(sty)), srck, "distinct styles", str(dict(sty)))
        reg("probe.words.deep.M", f(st.mean(lv["deep"]), 0), srck, "words of the deep probes: mean (descriptive, computed here)", st.mean(lv["deep"]))
        reg("probe.words.shallow.M", f(st.mean(lv["shallow"]), 0), srck, "words of the shallow probes: mean (descriptive, computed here)", st.mean(lv["shallow"]))
        reg("probe.messages", str(len({k_["prompt_id"] for k_ in key})), srck, "distinct prompt_id", "")

# ================================================================ 10b. counts below 10 in words, and the range of the wording classifier
WORDS = {0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}
for k in ("msg.domains", "pkt.q.messages", "pkt.q.per_message", "pkt.probes.per_message", "probe.messages", "bank.awe.themes",
          "words.total", "words.steer", "words.awe", "words.steer.conditions"):
    v = int(REG[k]["value"])
    reg(k + ".w", WORDS[v], REG[k]["source"], REG[k]["column"] + " (in words)", v)
lex = {bk: float(REG[f"bank.{bk}.lex"]["raw"]) for bk in ("awe", "joy", "amu", "cur")}
assert min(lex, key=lex.get) == "cur" and max(lex, key=lex.get) == "awe", lex   # the text gives the range as \N{bank.cur.lex} to \N{bank.awe.lex}

# ================================================================ 11. the instruments and the message, verbatim (Appendix)
import ast
import textwrap

for fn, out_ in (("PREREG_R1_DEPTH_PROFUNDITY_v1.md", "instrument_r1.txt"),
                 ("PREREG_R234_PRINCIPLES_DIFFERENTIATION_INTEGRATION_v2.md", "instrument_r234.txt")):
    (GEN / out_).write_text(read_full(RUN / "instruments" / fn), encoding="utf-8")
    TABLES.append((out_, "Rating instructions, verbatim (Appendix)", rel(RUN / "instruments" / fn) + ": the whole file, unchanged"))
consts = {}
for node in ast.parse(read_full(RUN / "code" / "rate.py")).body:
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("SYSTEM", "HEAD", "TAIL", "CLOSE", "FORMAT"):
        try:
            consts[node.targets[0].id] = ast.literal_eval(node.value)
        except ValueError:
            consts[node.targets[0].id] = eval(compile(ast.Expression(node.value), "rate.py", "eval"), dict(consts))
assert set(consts) == {"SYSTEM", "HEAD", "TAIL", "CLOSE", "FORMAT"}
assert consts["SYSTEM"] in plan
frame = consts["HEAD"].format(rubric="[the rating instructions of the call]") + \
    consts["TAIL"].format(packet="[the packet]", fmt="[the answer format of the call, given below]")
frame += "\nAnswer format, call for the rating without definition:\n" + consts["FORMAT"]["r1"] + "\n"
frame += "\nAnswer format, call for the three component ratings:\n" + consts["FORMAT"]["r234"] + "\n"
wrapped = "\n".join("\n".join(textwrap.wrap(line, 84, subsequent_indent="  ")) if line.strip() else "" for line in frame.splitlines())
(GEN / "message_frame.txt").write_text(wrapped + "\n", encoding="utf-8")
TABLES.append(("message_frame.txt", "The message sent to every rater, around the instructions and the packet (Appendix); long lines wrapped for display",
               rel(RUN / "code" / "rate.py") + ": constants HEAD, TAIL, FORMAT, CLOSE"))
reg("system.text", consts["SYSTEM"], rel(RUN / "code" / "rate.py"), "constant SYSTEM", "")

# ================================================================ an example (Supplementary Materials)

def _esc(t: str) -> str:
    t = t.replace("\\", "\\textbackslash{}")
    for ch in "&%#_$":
        t = t.replace(ch, "\\" + ch)
    t = t.replace("{", "\\{").replace("}", "\\}").replace("\\textbackslash\\{\\}", "\\textbackslash{}")
    t = t.replace("~", "\\textasciitilde{}").replace("^", "\\textasciicircum{}").replace("—", "---")
    t = re.sub(r'"([^"]*)"', r"``\1''", t)
    return "\n\n".join(x.strip() for x in t.split("\n") if x.strip())


_ex = []
_first = None
for llm, (m, name) in MODELS.items():
    gp = REP / "models" / llm / "generations" / f"{llm}__rep.jsonl"
    rows = jsonl(gp)
    if _first is None:
        _first = rows[0]["prompt_id"]
        _msg = [x for x in jsonl(MSG_FILE) if x["prompt_id"] == _first][0]["text"] if "MSG_FILE" in globals() else REG["msg.example"]["value"]
        assert _first == REG["msg.example"]["raw"], (_first, REG["msg.example"]["raw"])
        _ex.append(f"\\noindent\\textit{{Message.}}\n\\begin{{quote}}\n{_esc(_msg)}\n\\end{{quote}}\n")
    for cell, lab in (("baseline", "no steering"), ("joy", "joy direction"), ("awe", "awe direction")):
        r = [x for x in rows if x["prompt_id"] == _first and x["cell_id"] == cell]
        assert len(r) == 1
        _ex.append(f"\\noindent\\textit{{{name}, {lab}.}}\n\\begin{{quote}}\n{_esc(r[0]['text'])}\n\\end{{quote}}\n")
(GEN / "example_replies.tex").write_text("\n".join(_ex), encoding="utf-8")
TABLES.append(("example_replies.tex", "The first message of the set and its replies with no steering, the joy direction and the awe direction, in both steered models (Supplementary Materials)",
               "generation/models/<model>/generations/<model>__rep.jsonl: field text of the records of the first prompt_id, cells baseline, joy, awe; copied verbatim"))

# ================================================================ claims made in words in the Discussion
def _num(key: str) -> float:
    return float(REG[key]["value"].replace("$-$", "-").replace("{,}", ""))


def _ci_of(key: str):
    m = re.search(r"\[([^,\]]+), ([^\]]+)\]", REG[key]["value"].replace("$-$", "-"))
    return float(m.group(1)), float(m.group(2))


for _m in ("q", "s"):
    # "more than half of the difference between awe and no steering" is shared with joy
    assert _num(f"mm.depth.{_m}.joy-base.b") > 0.5 * _num(f"mm.depth.{_m}.awe-base.b")
    # the random direction did not differ from no steering; the sign-flipped mean is close to the unsteered mean
    assert _num(f"mm.depth.{_m}.ran-base.lo") < 0 < _num(f"mm.depth.{_m}.ran-base.hi")
    assert abs(_num(f"desc.depth.{_m}.signflip.M") - _num(f"desc.depth.{_m}.baseline.M")) < 0.10
    # awe above each of the other three emotion directions
    for _c in ("awe-joy", "awe-cur", "awe-amu"):
        assert _num(f"mm.depth.{_m}.{_c}.lo") > 0
    # awe minus no steering: principles > integration > differentiation
    assert _num(f"mm.P.{_m}.awe-base.b") > _num(f"mm.I.{_m}.awe-base.b") > _num(f"mm.D.{_m}.awe-base.b")
    # the raters differed less on awe minus joy than on awe minus no steering
    assert _num(f"mm.depth.{_m}.awe-joy.sdr2") < _num(f"mm.depth.{_m}.awe-base.sdr2")
assert _num("mm.D.q.awe-base.lo") < 0 < _num("mm.D.q.awe-base.hi")
# probes: awe style like plain style on depth; above it for shallow content on the rating without definition
for _k in ("probe.panel.depth.shallow.full", "probe.panel.depth.deep.full", "probe.panel.r1.deep.full"):
    _lo, _hi = _ci_of(_k)
    assert _lo < 0 < _hi, _k
assert _ci_of("probe.panel.r1.shallow.full")[0] > 0
# length: in SmolLM3-3B joy > awe > no steering; in Qwen3-4B the condition means lie within a few words
assert _num("gen.s.joy.words.M") > _num("gen.s.awe.words.M") > _num("gen.s.baseline.words.M")
assert _num("gen.q.words.condmax") - _num("gen.q.words.condmin") <= 6
# joy is the emotion direction most similar to the awe direction and raised depth more than curiosity and amusement
for _m in ("q", "s"):
    assert _num(f"cos.{_m}.awe-joy.min") > _num(f"cos.{_m}.awe-amu.max") > _num(f"cos.{_m}.awe-cur.max")
    assert _num(f"mm.depth.{_m}.joy-base.b") > max(_num(f"mm.depth.{_m}.cur-base.b"), _num(f"mm.depth.{_m}.amu-base.b"))
    for _c in ("joy-base", "cur-base", "amu-base"):
        assert _num(f"mm.depth.{_m}.{_c}.lo") > 0
    # the same profile under joy; most of the gain on principles is common to awe and joy
    assert _num(f"mm.P.{_m}.joy-base.b") > _num(f"mm.I.{_m}.joy-base.b") > _num(f"mm.D.{_m}.joy-base.b")
    assert _num(f"mm.P.{_m}.joy-base.b") > 0.5 * _num(f"mm.P.{_m}.awe-base.b")
    for _o in ("P", "I", "D", "C2"):
        assert _num(f"mm.{_o}.{_m}.awe-joy.lo") > 0
    # awe minus joy is the smaller primary contrast; the rating without definition gives differences of similar size
    assert _num(f"mm.depth.{_m}.awe-joy.b") < _num(f"mm.depth.{_m}.awe-base.b")
    for _c in ("awe-base", "awe-joy"):
        assert abs(_num(f"mm.r1.{_m}.{_c}.b") - _num(f"mm.depth.{_m}.{_c}.b")) < 0.20
        assert _num(f"mm.r1.{_m}.{_c}.lo") > 0
    # joy-steered replies are on average not shorter than awe-steered replies
    assert _num(f"gen.{_m}.awe.words.M") <= _num(f"gen.{_m}.joy.words.M")
# four raters named steering at least once (coding, category a)
assert sum(1 for _r in RATERS if _num(f"code.{_r}.r1.a") + _num(f"code.{_r}.r234.a") > 0) == 4
assert _num("code.total.b") == 0
# the largest change of a primary contrast on depth when Opus is left out
_d = max(abs(float(REG[f"sens.wo-opus.{_m}.{_c}.b"]["raw"]) - float(REG[f"mm.depth.{_m}.{_c}.b"]["raw"]))
         for _m in ("q", "s") for _c in ("awe-base", "awe-joy"))
reg("disc.wo-opus.maxdiff", f(_d, 2), "descriptive, computed here from sensitivity_depth.csv and mixed_depth_panel_results.csv (column estimate)",
    "largest absolute difference between the estimate without Opus and the estimate with all nine raters, primary contrasts on depth, "
    "both steered models (difference of the unrounded estimates, then rounded)", _d)
# without the three Google raters six of the nine admitted raters remain
assert len(RATERS) - 3 == 6 and all(_r in RATERS for _r in ("hydrogen", "argon", "carbon"))
# words alone: the awe and joy banks are the two with the highest accuracy
assert _num("bank.awe.lex") >= _num("bank.joy.lex") > max(_num("bank.amu.lex"), _num("bank.cur.lex"))
# every rater named the expected direction on at least one of the two calls
for _r in RATERS:
    assert _num(f"code.{_r}.r1.d") + _num(f"code.{_r}.r234.d") > 0, _r

# ================================================================ write
def tex_escape_key(k: str) -> str:
    return k


out = ["% Generated by scripts/make_numbers.py. Do not edit: change the script or the source file.",
       "\\makeatletter",
       "\\newcommand{\\N}[1]{\\ifcsname num@#1\\endcsname\\csname num@#1\\endcsname\\else\\errmessage{Undefined number: #1}\\fi}"]
for k in sorted(REG):
    out.append(f"\\expandafter\\def\\csname num@{k}\\endcsname{{{REG[k]['value']}}}")
out.append("\\makeatother")
(GEN / "numbers.tex").write_text("\n".join(out) + "\n", encoding="utf-8")
for _v in REG.values():
    _v["source"], _v["column"] = pub(_v["source"]), pub(_v["column"])
(GEN / "numbers.json").write_text(json.dumps(REG, indent=1, ensure_ascii=False), encoding="utf-8")

md = ["# Sources of the numbers in `awe_steering.tex` and `awe_steering_supplement.tex`", "",
      "Written by `scripts/make_numbers.py`; do not edit by hand. Paths are relative to the repository's root. "
      "No number of the manuscript is typed by hand where a file holds it: the text calls each number by its key, `\\N{key}`, "
      "and the tables are written whole by the script. \"Computed here\" marks a descriptive count or mean that the script "
      "computes from a data file; every model estimate is copied from the analysis files.", "",
      "## Tables and generated files", "", "| Generated file | Content | Source file and columns |", "|---|---|---|"]
for fn, what, src in TABLES:
    md.append(f"| `generated/{fn}` | {what} | {pub(src)} |")
md += ["| `figures/fig_contrasts.pdf` | Figure 1 | `generated/fig_contrasts.csv`, from `ratings/analysis/mixed_depth_panel_results.csv` and `mixed_r1_panel_results.csv`: estimate, ci_low, ci_high, singular |",
       "| `figures/fig_by_rater.pdf` | Figure 2 | `generated/fig_by_rater.csv`, from `ratings/analysis/breakdown_by_rater.csv`: mean_diff, ci_low, ci_high; and `generated/fig_panel.csv`, from `sensitivity_depth.csv`, rows \"the mixed model, all panel raters\": estimate, ci_low, ci_high |",
       "", "## Numbers typed in the text that come from documents, not data files", "",
       "Rounding: half up on the decimal value as the file stores it (0.125 is printed 0.13), so three values differ by 0.01 from `analysis/REPORT.md`, which rounds half to even; a bound of an interval that is negative and rounds to zero is printed with its sign (−0.00).", "",
       "These are stated in words in the manuscript and were copied from the documents named.", "",
       "| What | Source |", "|---|---|",
       "| Dates on which each rater rated | `ratings/logs/ledger.jsonl` (`when`), `logs/api_ledger.jsonl` (`time`); local rater: `local_rater/analysis/QWEN_RESULTS.md` |",
       "| Rules of validation, attempts, partial acceptance, admission (3 attempts, 10%, 4 of 42, 1 of 6, 0.8, 0.2, .90, 90%) | `ratings/PLAN.md`, sections 7 and 8 |",
       "| Request settings (64,000; 32,768; 65,536 output tokens; 20,000 generated tokens; context 32,768) | `PLAN.md`, section 5 |",
       "| Analysis settings (60 starting values; tolerance 1e-4; gradient 0.002; four optimizers; ten random starts) | `PLAN.md`, section 10 |",
       "| Software versions (R 4.5.2, lme4 2.0-1, afex 1.5-1, emmeans 2.0.3, pbkrtest 0.5.5, ordinal 2025.12-29) | `ratings/analysis/mixed_depth_panel_output.txt` and `ordinal_r1_panel_output.txt` (sessionInfo) |",
       "| Awe bank: theme quotas (47, 29, 19, 7, 5, 5, 4, 2, 2) | `materials/awe_bank/QUOTAS.md` |",
       "| Coding of the closing answers (720 units, two halves of 360, overlap of 72) | `ratings/blinding/CODING.md` and `coding_files/coder_reports.md` |",
       "", "## Numbers called by key in the text", "", "| Key | Value in the manuscript | Source file | Column or rule | Raw value |", "|---|---|---|---|---|"]
used = set()
for doc_ in ("awe_steering.tex", "awe_steering_supplement.tex", "method_full.tex"):
    if (HERE / doc_).exists():
        used |= set(re.findall(r"\\N\{([^}]+)\}", read_full(HERE / doc_)))
used.discard("key")  # the word in the header comment of the .tex
unknown = sorted(used - set(REG))
if unknown:
    raise RuntimeError(f"keys used in awe_steering.tex and not defined: {unknown}")
md.insert(len(md) - 3, f"Only the {len(used)} keys that `awe_steering.tex` and `awe_steering_supplement.tex` call are listed; `generated/numbers.json` holds every key the script defines ({len(REG)}), with its source.")
md.insert(len(md) - 3, "")
for k in sorted(used):
    v = REG[k]
    if k.endswith(".full") or k.endswith(".short"):
        raw = ""
    else:
        raw = v["raw"]
    val = v["value"].replace("|", "\\|")
    md.append(f"| `{k}` | `{val}` | `{v['source']}` | {v['column'].replace('|', '/')} | {raw} |")
(HERE / "NUMBERS_SOURCES.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(f"{len(REG)} numbers, {len(TABLES)} generated files")
