"""Numbers and tables of the manuscript, read from the study's files. Nothing is fitted here.

Usage (from the paper's folder, in a Python environment with pandas and numpy):
    python -B scripts/make_numbers.py

Reads   ../ratings/{analysis,blinding,PLAN.md}, ../local_rater/analysis,
        ../generation/{models,configs,materials,instruments,analysis},
        ../materials/awe_bank/pairs.jsonl, ../packets (packets and keys),
        ../poetic_language/{analysis,instruments,code/rate.py,logs/ledger.jsonl} (the Supplementary Results (Poetic Language))
        ../abstraction/{ratings/analysis_six_raters,ratings/instruments,ratings/code,ratings/logs,analysis/output} and
        ../abstraction_depth/analysis (the Supplementary Results (Abstraction))
Writes  generated/numbers.tex        one macro per number: \\N{key}
        generated/tab_*.tex          the tables
        generated/fig_*.csv          the data of the figures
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
POET = ROOT / "poetic_language"
ABS, ABD = ROOT / "abstraction", ROOT / "abstraction_depth"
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

# ================================================================ 12. poetic language (Supplementary Results (Poetic Language))
# Blind ratings, by three raters, of the poetic style (defined) and the poetic language (undefined) of the narratives of the four
# banks, of the replies and of the probes (poetic_language/). Every model estimate is copied from the files that
# its code/analysis.R wrote (the slopes of the covariate from analysis/covariate_slopes.csv, which code/covariate_slopes.R wrote at
# full precision from the same models); counts, means of the narratives, and the line through the condition means are computed here.
PA = POET / "analysis"
P3 = ["haiku", "sonnet", "opus"]
POUT = [("poetic_style", "ps", "Poetic style"), ("poetic", "pl", "Poetic language (undefined)")]
BANKS = [("awe", "awe", "Awe"), ("joy", "joy", "Joy"), ("curiosity", "cur", "Curiosity"), ("amusement", "amu", "Amusement")]


def _full(b, lo, hi) -> str:
    return f"{f(b)}, 95\\% CI {ci(lo, hi)}"


def _psrc(name: str) -> str:
    return rel(PA / name)


# --- what was rated, packets, calls, program
p_ln, p_lr, p_lp = (csv(PA / f"ratings_long_{s_}.csv") for s_ in ("narratives", "replies", "probes"))
for d_ in (p_ln, p_lr, p_lp):
    assert sorted(d_.rater_ID.unique()) == sorted(P3) and d_[["poetic", "poetic_style"]].notna().all().all()
nar_n, nar_pairs, nar_pk = p_ln.code.nunique(), p_ln.pair_ID.nunique(), p_ln.packet_id.nunique()
_sz = p_ln.groupby(["rater_ID", "packet_id"]).code.nunique()
_one = p_ln[p_ln.rater_ID == "sonnet"]
assert nar_n == 2 * nar_pairs and len(p_ln) == 3 * nar_n and _sz.min() == _sz.max()
assert _one.groupby("packet_id").bank.nunique().between(3, 4).all() and (_one.groupby("pair_ID").packet_id.nunique() == 1).all()
reg("poet.narr.n", integer(nar_n), _psrc("ratings_long_narratives.csv"), "distinct codes (computed here)", nar_n)
reg("poet.narr.pairs", integer(nar_pairs), _psrc("ratings_long_narratives.csv"), "distinct pair_ID (computed here)", nar_pairs)
reg("poet.narr.packets", integer(nar_pk), _psrc("ratings_long_narratives.csv"), "distinct packet_id (computed here)", nar_pk)
reg("poet.narr.per_packet", integer(_sz.max()), _psrc("ratings_long_narratives.csv"), "narratives per packet (computed here)", _sz.max())
rep_n, rep_pk = p_lr.groupby(["llm", "prompt_ID", "condition"]).ngroups, p_lr.groupby(["llm", "packet_id"]).ngroups
assert rep_n == 1680 and rep_pk == 240 and len(p_lr) == 3 * rep_n
assert (p_lr[p_lr.rater_ID == "sonnet"].groupby(["llm", "packet_id"]).prompt_ID.nunique() == 1).all()
reg("poet.rep.n", integer(rep_n), _psrc("ratings_long_replies.csv"), "replies: llm x prompt_ID x condition (computed here)", rep_n)
pr_pk = p_lp.packet_id.nunique()
assert p_lp.code.nunique() == 72 == int(REG["pkt.probes.replies"]["value"]) and pr_pk == 6
assert (p_lp[p_lp.rater_ID == "sonnet"].groupby("packet_id").prompt_id.nunique() == 1).all()
led = jsonl(POET / "logs" / "ledger.jsonl")
_src_led = rel(POET / "logs" / "ledger.jsonl")
assert {x_["program"] for x_ in led} == {"2.1.339 (Claude Code)"}
_good = Counter((x_["rater"], x_["set"], x_["inst"], x_["packet"]) for x_ in led
                if not x_["fatal"] and not x_["error"] and not x_["n_bad"] and x_["rc"] == 0)
_all = Counter((x_["rater"], x_["set"], x_["inst"], x_["packet"]) for x_ in led)
assert set(_good.values()) == {1} and set(_good) == set(_all) and len(_good) == 3 * 2 * (nar_pk + rep_pk + pr_pk)
reg("poet.calls", integer(len(_good)), _src_led, "calls (rater x set x rating x packet), each with one fully valid attempt (computed here)", len(_good))
reg("poet.attempts.extra", WORDS[len(led) - len(_good)], _src_led, "attempts beyond one per call (computed here)", len(led) - len(_good))
reg("poet.version", "2.1.339", _src_led, "field program, the same in every attempt", "2.1.339 (Claude Code)")
_pc = {}
for node in ast.parse(read_full(POET / "code" / "rate.py")).body:
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("SYSTEM", "RATERS"):
        _pc[node.targets[0].id] = ast.literal_eval(node.value)
assert {r_: v_["model"] for r_, v_ in _pc["RATERS"].items()} == {r_: MODEL_ID[r_] for r_ in P3}
assert {v_["effort"] for v_ in _pc["RATERS"].values()} == {"high"}
reg("poet.system.text", _pc["SYSTEM"], rel(POET / "code" / "rate.py"), "constant SYSTEM", "")

# --- agreement of the three raters; the two ratings within message
_ic = csv(PA / "icc.csv")
for texts_, k_ in (("replies both", "rep"), ("narratives", "narr"), ("probes", "probe")):
    r_ = _ic[(_ic.texts == texts_) & (_ic.outcome == "poetic_style")].iloc[0]
    reg(f"poet.icc.{k_}", nl(r_["consistency_mean"]), _psrc("icc.csv"), f"consistency_mean (texts = {texts_}, outcome = poetic_style)", r_["consistency_mean"])
_cw = csv(PA / "correlations_within_message.csv")
for llm, (m, name) in MODELS.items():
    r_ = _cw[(_cw.llm == llm) & (_cw.a == "poetic") & (_cw.b == "poetic_style")].iloc[0]
    reg(f"poet.r12.{m}", nl(r_["r"]), _psrc("correlations_within_message.csv"), f"r (llm = {llm}, a = poetic, b = poetic_style)", r_["r"])

# --- the narratives that defined the directions (extraction pairs)
_pn = csv(PA / "panel_means_narratives.csv")
_pn = _pn[_pn.split == "extraction"]
_wb = csv(PA / "narratives_within_bank.csv")      # the header holds 'pairs' twice: pandas names the second 'pairs.1'
_wb = _wb[_wb["pairs"] == "extraction"]
_av = csv(PA / "narratives_awe_vs_banks.csv")
_av = _av[(_av["pairs"] == "extraction") & (_av.analysis == "rater random")]
_lv = csv(PA / "narratives_levels.csv")
_lv = _lv[_lv["pairs"] == "extraction"]
lines = []
NAR = {}
for o, ok, olab in POUT:
    lines.append(f"\\multicolumn{{6}}{{l}}{{\\textit{{{olab}}}}} \\\\")
    for bank, bk, blab in BANKS:
        lev = {}
        for half in ("neutral", "emotion"):
            v_ = _pn[(_pn.bank == bank) & (_pn.half == half)][o]
            lev[half] = f"{f(v_.mean())} ({f(v_.std())})"
            assert _lv[(_lv.bank == bank) & (_lv.half == half)].iloc[0][o] == lev[half].replace("$-$", "-"), (bank, half, o)
            reg(f"poet.narr.{ok}.{bk}.{half}.M", f(v_.mean()), _psrc("panel_means_narratives.csv"), f"{o}: mean over the {half} narratives of the extraction pairs of {bank} (computed here)", v_.mean())
        npairs = _pn[_pn.bank == bank].pair_ID.nunique()
        assert npairs == int(REG[f"bank.{bk}.n_ext"]["value"])
        w_ = _wb[(_wb.outcome == o) & (_wb.bank == bank)].iloc[0]
        assert int(w_["pairs.1"]) == npairs
        mark = ("\\textsuperscript{a}" if w_["singular"] else "") + ("\\textsuperscript{b}" if isinstance(w_["convergence"], str) and w_["convergence"] else "")
        reg(f"poet.narr.{ok}.{bk}.gain", f(w_["b"]), _psrc("narratives_within_bank.csv"), f"b (pairs = extraction, outcome = {o}, bank = {bank})", w_["b"])
        reg(f"poet.narr.{ok}.{bk}.gain.full", _full(w_["b"], w_["lo"], w_["hi"]), _psrc("narratives_within_bank.csv"), f"b, lo, hi (pairs = extraction, outcome = {o}, bank = {bank})", "")
        NAR[(o, bank)] = w_
        if bank == "awe":
            cmp_ = "---"
        else:
            a_ = _av[(_av.outcome == o) & (_av.comparison == f"awe - {bank}")].iloc[0]
            cmp_ = f"{f(a_['b'])} {ci(a_['lo'], a_['hi'])}" + ("\\textsuperscript{a}" if a_["singular"] else "")
            reg(f"poet.narr.{ok}.awe-{bk}.b", f(a_["b"]), _psrc("narratives_awe_vs_banks.csv"), f"b (pairs = extraction, outcome = {o}, comparison = awe - {bank}, rater random)", a_["b"])
            reg(f"poet.narr.{ok}.awe-{bk}.full", _full(a_["b"], a_["lo"], a_["hi"]), _psrc("narratives_awe_vs_banks.csv"), f"b, lo, hi (pairs = extraction, outcome = {o}, comparison = awe - {bank}, rater random)", "")
            NAR[(o, f"awe-{bank}")] = a_
        lines.append(f"\\quad {blab} & {npairs} & {lev['neutral']} & {lev['emotion']} & {f(w_['b'])} {ci(w_['lo'], w_['hi'])}{mark} & {cmp_} \\\\")
assert _wb.convergence.fillna("").astype(str).str.len().gt(0).sum() <= 1  # the note names one model with a convergence warning
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Poetic Style and Poetic Language of the Narratives From Which the Directions Were Computed}}
\\label{{tab:poetnarr}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lrllll@{{}}}}
\\toprule
 & & Ordinary & Emotional & Emotional $-$ ordinary & Awe $-$ bank \\\\
Bank & Pairs & $M$ ($\\mathit{{SD}}$) & $M$ ($\\mathit{{SD}}$) & $b$ [95\\% CI] & $b$ [95\\% CI] \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} Ratings from 1 to 7. The rating of a narrative is the mean of the three raters; $M$ and $\\mathit{{SD}}$ are taken over the narratives. Pairs: the pairs from which the direction was computed. Emotional $-$ ordinary: the gain of the emotional narrative over its ordinary counterpart, from a linear mixed model with random intercepts and random slopes of the half of the pair over raters (3) and over pairs. Awe $-$ bank: the gain in the awe bank minus the gain in the bank of the row, from a linear mixed model with the half of the pair, the bank, and their interaction. 95\\% confidence intervals with Satterthwaite degrees of freedom.
\\textsuperscript{{a}}Singular fit (a variance component estimated at or near zero, or a correlation at $\\pm 1$). \\textsuperscript{{b}}The optimizer warned of a Hessian with a negative eigenvalue.}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_poet_narr.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_poet_narr.tex", "Supplementary Results (Poetic Language): poetic style and poetic language of the narratives (extraction pairs)",
               _psrc("panel_means_narratives.csv") + ": poetic_style, poetic (M and SD computed here, checked against narratives_levels.csv); "
               + _psrc("narratives_within_bank.csv") + " and narratives_awe_vs_banks.csv (pairs = extraction; rater random): b, lo, hi, singular, convergence"))

# --- the replies: mixed-model contrasts on the two ratings
_rc = csv(PA / "replies_contrasts.csv")
lines = []
for llm, (m, name) in MODELS.items():
    lines.append(f"\\multicolumn{{5}}{{l}}{{\\textit{{{name}}}}} \\\\")
    for a, b, cid, lab in CONTRASTS:
        cells = []
        for o, ok, _ in POUT:
            r_ = _rc[(_rc.outcome == o) & (_rc.llm == llm) & (_rc.contrast == f"{a} - {b}")].iloc[0]
            assert int(r_["n"]) == 720
            sing = ("\\textsuperscript{a}" if r_["singular"] else "") + ("\\textsuperscript{b}" if isinstance(r_["convergence"], str) and r_["convergence"] else "")
            cells.append(f"{f(r_['b'])}{sing} & {ci(r_['lo'], r_['hi'])}")
            reg(f"poet.rep.{ok}.{m}.{cid}.b", f(r_["b"]), _psrc("replies_contrasts.csv"), f"b (outcome = {o}, llm = {llm}, contrast = {a} - {b})", r_["b"])
            reg(f"poet.rep.{ok}.{m}.{cid}.lo", f(r_["lo"], keep_sign=True), _psrc("replies_contrasts.csv"), f"lo (outcome = {o}, llm = {llm}, contrast = {a} - {b})", r_["lo"])
            reg(f"poet.rep.{ok}.{m}.{cid}.hi", f(r_["hi"], keep_sign=True), _psrc("replies_contrasts.csv"), f"hi (outcome = {o}, llm = {llm}, contrast = {a} - {b})", r_["hi"])
            reg(f"poet.rep.{ok}.{m}.{cid}.full", _full(r_["b"], r_["lo"], r_["hi"]), _psrc("replies_contrasts.csv"), f"b, lo, hi (outcome = {o}, llm = {llm}, contrast = {a} - {b})", "")
        lines.append(f"\\quad {lab} & " + " & ".join(cells) + " \\\\")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Poetic Style and Poetic Language of the Replies: Mixed-Model Contrasts}}
\\label{{tab:poetrep}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{4pt}}
\\begin{{tabular}}{{@{{}}lrcrc@{{}}}}
\\toprule
 & \\multicolumn{{2}}{{c}}{{Poetic style}} & \\multicolumn{{2}}{{c}}{{Poetic language (undefined)}} \\\\
\\cmidrule(lr){{2-3}} \\cmidrule(l){{4-5}}
Contrast & $b$ & 95\\% CI & $b$ & 95\\% CI \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} One linear mixed model per contrast, rating, and steered model, with random intercepts and random slopes of condition over raters (3) and over messages (120). $b$ = difference in rating points (1--7 scale), with its 95\\% confidence interval with Satterthwaite degrees of freedom.
\\textsuperscript{{a}}Singular fit (a variance component estimated at or near zero, or a correlation at $\\pm 1$). \\textsuperscript{{b}}The optimizer warned of a Hessian with a negative eigenvalue.}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
assert _rc.convergence.fillna("").astype(str).str.len().gt(0).sum() >= 1  # the note explains mark b
(GEN / "tab_poet_rep.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_poet_rep.tex", "Supplementary Results (Poetic Language): mixed-model contrasts on poetic style and poetic language of the replies",
               _psrc("replies_contrasts.csv") + ": b, lo, hi, singular"))

# --- the probes: what the ratings measure, and the depth that poetic style alone receives
_pv = csv(PA / "probes_validity.csv")


def _pvr(o, c):
    return _pv[(_pv.outcome == o) & (_pv.contrast == c)].iloc[0]


for cont in ("shallow", "deep"):
    r_ = _pvr("poetic_style", f"awe style - plain style, {cont}")
    assert int(r_["n"]) == 6
    reg(f"poet.probe.ps.{cont}.diff", f(r_["mean"]), _psrc("probes_validity.csv"), f"mean (outcome = poetic_style, awe style - plain style, {cont})", r_["mean"])
    reg(f"poet.probe.ps.{cont}.full", _full(r_["mean"], r_["lo"], r_["hi"]), _psrc("probes_validity.csv"), f"mean, lo, hi (outcome = poetic_style, awe style - plain style, {cont})", "")
    for o in ("depth", "r1"):  # the same differences as the article's, from the same ratings of the nine raters
        r2_ = _pvr(o, f"awe style - plain style, {cont}")
        assert REG[f"probe.panel.{o}.{cont}.full"]["value"] == _full(r2_["mean"], r2_["lo"], r2_["hi"]), (o, cont)
_both = _pvr("poetic_style", "awe style - plain style, both contents")
reg("poet.probe.ps.both.diff", f(_both["mean"]), _psrc("probes_validity.csv"), "mean (outcome = poetic_style, awe style - plain style, both contents)", _both["mean"])
_cont = _pvr("poetic_style", "deep - shallow, all styles")
reg("poet.probe.ps.content.full", _full(_cont["mean"], _cont["lo"], _cont["hi"]), _psrc("probes_validity.csv"), "mean, lo, hi (outcome = poetic_style, deep - shallow, all styles)", "")
_pp = csv(PA / "probes_depth_per_poetic_point.csv")
_slope = _pp[(_pp.outcome == "depth") & (_pp.poeticness == "poetic_style")].iloc[0]
reg("poet.probe.slope.full", _full(_slope["b_per_point"], _slope["lo"], _slope["hi"]), _psrc("probes_depth_per_poetic_point.csv"), "b_per_point, lo, hi (outcome = depth, poeticness = poetic_style)", "")
_slope_r1 = _pp[(_pp.outcome == "r1") & (_pp.poeticness == "poetic_style")].iloc[0]
reg("poet.probe.slope.r1.full", _full(_slope_r1["b_per_point"], _slope_r1["lo"], _slope_r1["hi"]), _psrc("probes_depth_per_poetic_point.csv"), "b_per_point, lo, hi (outcome = r1, poeticness = poetic_style)", "")
# the dose of poetic style: probes against the awe direction; the depth that the upper limit of the probes' slope would give
_mm_depth = MM["depth"]
for llm, (m, name) in MODELS.items():
    dose = float(_rc[(_rc.outcome == "poetic_style") & (_rc.llm == llm) & (_rc.contrast == "awe - baseline")].iloc[0]["b"])
    ratio = float(_both["mean"]) / dose
    reg(f"poet.dose.ratio.{m}", WORDS[int(rnd(ratio, 0))], _psrc("probes_validity.csv") + " and replies_contrasts.csv",
        f"poetic_style: probes (awe style - plain style, both contents) / replies (b, awe - baseline, {llm}), rounded to a whole number (computed here)", ratio)
    bound = float(_slope["hi"]) * dose
    reg(f"poet.bound.{m}", f(bound), _psrc("probes_depth_per_poetic_point.csv") + " and replies_contrasts.csv",
        f"hi of depth per point of poetic_style (probes) x b of poetic_style, awe - baseline, {llm} (computed here)", bound)
    dep = float(_mm_depth[(_mm_depth.llm == llm) & (_mm_depth.a == "awe") & (_mm_depth.b == "baseline")].iloc[0]["estimate"])
    reg(f"poet.bound.{m}.pct", rnd(100 * bound / dep, 0), _psrc("probes_depth_per_poetic_point.csv") + ", replies_contrasts.csv and " + rel(AN / "mixed_depth_panel_results.csv"),
        f"poet.bound.{m} as a percentage of the estimate of awe - baseline on depth (computed here)", 100 * bound / dep)

# --- depth and its components at equal poetic style: covariate models
_cv = csv(PA / "depth_with_poeticness_covariate.csv")
_sl = csv(PA / "covariate_slopes.csv")
COV_O = [("depth", "Depth"), ("r1", "Rating without definition"), ("P", "Principles"), ("C2", "Complexity")]
COV = {}
lines = []
for llm, (m, name) in MODELS.items():
    lines.append(f"\\multicolumn{{5}}{{l}}{{\\textit{{{name}}}}} \\\\")
    for o, olab in COV_O:
        for cid, clab in (("awe-base", "awe $-$ no steering"), ("awe-joy", "awe $-$ joy")):
            con = {"awe-base": "awe - baseline", "awe-joy": "awe - joy"}[cid]
            r0 = _cv[(_cv.outcome == o) & (_cv.llm == llm) & (_cv.contrast == con) & (_cv.covariate == "none")].iloc[0]
            r1_ = _cv[(_cv.outcome == o) & (_cv.llm == llm) & (_cv.contrast == con) & (_cv.covariate == "poetic_style")].iloc[0]
            rp = _cv[(_cv.outcome == o) & (_cv.llm == llm) & (_cv.contrast == con) & (_cv.covariate == "poetic")].iloc[0]
            s_ = _sl[(_sl.outcome == o) & (_sl.llm == llm) & (_sl.contrast == con)].iloc[0]
            assert abs(float(s_["b"]) - float(r1_["b"])) < 1e-6
            # without the covariate, the model is the article's: the same estimate as Tables S2 to S5
            assert f(r0["b"]) == REG[f"mm.{o}.{m}.{cid}.b"]["value"], (o, m, cid, r0["b"])
            COV[(o, m, cid)] = (r0, r1_, rp, s_)
            reg(f"poet.cov.{o}.{m}.{cid}.b", f(r1_["b"]), _psrc("depth_with_poeticness_covariate.csv"), f"b (outcome = {o}, llm = {llm}, contrast = {con}, covariate = poetic_style)", r1_["b"])
            reg(f"poet.cov.{o}.{m}.{cid}.full", _full(r1_["b"], r1_["lo"], r1_["hi"]), _psrc("depth_with_poeticness_covariate.csv"), f"b, lo, hi (outcome = {o}, llm = {llm}, contrast = {con}, covariate = poetic_style)", "")
            reg(f"poet.cov.{o}.{m}.{cid}.slope", f(s_["slope"]), _psrc("covariate_slopes.csv"), f"slope (outcome = {o}, llm = {llm}, contrast = {con})", s_["slope"])
            sing = "\\textsuperscript{a}" if r1_["singular"] else ""
            lines.append(f"\\quad {olab}, {clab} & {REG[f'mm.{o}.{m}.{cid}.b']['value']} & {f(r1_['b'])}{sing} & {ci(r1_['lo'], r1_['hi'])} & "
                         f"{f(s_['slope'])} {ci(s_['slope_lo'], s_['slope_hi'])} \\\\")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Primary Contrasts on Depth and Its Components at Equal Poetic Style}}
\\label{{tab:poetcov}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lrrcl@{{}}}}
\\toprule
 & Without covariate & \\multicolumn{{3}}{{c}}{{With poetic style as covariate}} \\\\
\\cmidrule(l){{3-5}}
Outcome and contrast & $b$ & $b$ & 95\\% CI & Slope [95\\% CI] \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} The mixed models of Tables~\\ref{{tab:mmdepth}}, \\ref{{tab:mmr1}}, \\ref{{tab:mmP}}, and \\ref{{tab:mmC2}} (ratings of the nine admitted raters; random intercepts and random slopes of condition over raters and over messages), with the poetic style of each reply (the mean of the three raters, centered) added as a fixed effect. Without covariate: the estimate of those tables. $b$ = difference in rating points between the two conditions at equal poetic style, with its 95\\% confidence interval with Satterthwaite degrees of freedom. Slope: difference in the outcome per point of poetic style.
\\textsuperscript{{a}}Singular fit (a variance component estimated at or near zero, or a correlation at $\\pm 1$).}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_poet_cov.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_poet_cov.tex", "Supplementary Results (Poetic Language): primary contrasts at equal poetic style (covariate models)",
               _psrc("depth_with_poeticness_covariate.csv") + ": b, lo, hi, singular (covariate = none, checked against the article's estimates; covariate = poetic_style); "
               + _psrc("covariate_slopes.csv") + ": slope, slope_lo, slope_hi"))
# the covariate poetic language (undefined) in the place of poetic style: largest change of an estimate on depth
_chg = max(abs(float(COV[("depth", m, cid)][2]["b"]) - float(COV[("depth", m, cid)][1]["b"])) for m in ("q", "s") for cid in PRIMARY)
reg("poet.cov.pl.maxdiff", f(_chg), _psrc("depth_with_poeticness_covariate.csv"), "largest |b(covariate = poetic) - b(covariate = poetic_style)|, outcome depth, primary contrasts (computed here)", _chg)

# --- per-message differences, slope corrected for the unreliability of the difference in poetic style
_pm = csv(PA / "per_message_regression.csv")
_rel = []
for llm, (m, name) in MODELS.items():
    for cid, con in (("awe-base", "awe - baseline"), ("awe-joy", "awe - joy")):
        r_ = _pm[(_pm.llm == llm) & (_pm.contrast == con) & (_pm.outcome == "depth")].iloc[0]
        assert int(r_["messages"]) == 120 and float(r_["boot_share_reliability_below_.50"]) == 0
        _rel.append(float(r_["reliability_of_poetic_diff"]))
        reg(f"poet.pm.{m}.{cid}.full", _full(r_["intercept_corrected"], r_["ic_lo"], r_["ic_hi"]), _psrc("per_message_regression.csv"),
            f"intercept_corrected, ic_lo, ic_hi (llm = {llm}, contrast = {con}, outcome = depth)", "")
        if cid == "awe-joy":
            reg(f"poet.pm.{m}.notmore.n", integer(r_["messages_not_more_poetic"]), _psrc("per_message_regression.csv"),
                f"messages_not_more_poetic (llm = {llm}, contrast = {con})", r_["messages_not_more_poetic"])
            reg(f"poet.pm.{m}.notmore.full", _full(r_["depth_diff_in_those"], r_["depth_diff_in_those_lo"], r_["depth_diff_in_those_hi"]),
                _psrc("per_message_regression.csv"), f"depth_diff_in_those, _lo, _hi (llm = {llm}, contrast = {con}, outcome = depth)", "")
reg("poet.rel.min", nl(min(_rel)), _psrc("per_message_regression.csv"), "reliability_of_poetic_diff: minimum over steered models and primary contrasts (outcome depth)", min(_rel))
reg("poet.rel.max", nl(max(_rel)), _psrc("per_message_regression.csv"), "reliability_of_poetic_diff: maximum (outcome depth)", max(_rel))

# --- the conditions in one plane: the line through the six conditions other than awe (Figure S1)
import numpy as np

_cm = csv(PA / "condition_means_plane.csv")
_ln = csv(PA / "awe_against_line_of_other_conditions.csv")
_fig_line = []
for llm, (m, name) in MODELS.items():
    for o in ("depth", "r1"):
        r_ = _ln[(_ln.llm == llm) & (_ln.outcome == o) & (_ln.poeticness == "poetic_style")].iloc[0]
        six = _cm[(_cm.llm == llm) & (_cm.condition != "awe")]
        assert len(six) == 6
        sl_, ic_ = np.polyfit(six["poetic_style"], six[o], 1)
        aw = _cm[(_cm.llm == llm) & (_cm.condition == "awe")].iloc[0]
        assert abs(sl_ - r_["slope_six_conditions"]) < 1e-9 and abs(ic_ + sl_ * aw["poetic_style"] - r_["awe_predicted"]) < 1e-9
        key_ = "" if o == "depth" else ".r1"
        reg(f"poet.line.{m}{key_}.above", f(r_["awe_above_line"]), _psrc("awe_against_line_of_other_conditions.csv"), f"awe_above_line (llm = {llm}, outcome = {o}, poeticness = poetic_style)", r_["awe_above_line"])
        reg(f"poet.line.{m}{key_}.r2", nl(r_["R2_six"]), _psrc("awe_against_line_of_other_conditions.csv"), f"R2_six (llm = {llm}, outcome = {o}, poeticness = poetic_style)", r_["R2_six"])
        if o == "depth":
            _fig_line.append({"llm": llm, "slope": sl_, "intercept": ic_, "x_min": six["poetic_style"].min(), "awe_x": aw["poetic_style"],
                              "awe_y": aw["depth"], "awe_predicted": r_["awe_predicted"], "awe_above_line": r_["awe_above_line"]})
    for _, c_ in _cm[_cm.llm == llm].iterrows():  # the condition means of depth are the article's (Table 2)
        assert f(c_["depth"]) == REG[f"desc.depth.{m}.{c_['condition']}.M"]["value"], (llm, c_["condition"])
_cm[["llm", "condition", "poetic_style", "depth"]].to_csv(GEN / "fig_poet_conditions.csv", index=False)
pd.DataFrame(_fig_line).to_csv(GEN / "fig_poet_line.csv", index=False)
csv(PA / "probes_by_style.csv")[["content", "style", "poetic_style", "depth"]].to_csv(GEN / "fig_poet_probes.csv", index=False)

# --- the four rating instructions, verbatim
for fn, out_ in (("REPLY_P2_POETIC_STYLE_v1.md", "instrument_poet_reply_p2.txt"), ("REPLY_P1_POETIC_v1.md", "instrument_poet_reply_p1.txt"),
                 ("NARR_P2_POETIC_STYLE_v1.md", "instrument_poet_narr_p2.txt"), ("NARR_P1_POETIC_v1.md", "instrument_poet_narr_p1.txt")):
    (GEN / out_).write_text(read_full(POET / "instruments" / fn), encoding="utf-8")
    TABLES.append((out_, "Supplementary Results (Poetic Language): rating instructions, verbatim", rel(POET / "instruments" / fn) + ": the whole file, unchanged"))

# ================================================================ 13. abstraction (Supplementary Results (Abstraction))
# Blind ratings, by six raters, of five aspects of the abstraction of the replies, and the concreteness of the words of the replies
# and of the narratives (abstraction/); the article's models with a rating of abstraction of the reply as a
# covariate (abstraction_depth/). Every model estimate is copied from the files that the code of those two folders
# wrote; counts, the share of an estimate that a covariate removed, and the line through the condition means are computed here.
AR, AA, AL, AD = ABS / "ratings", ABS / "ratings" / "analysis_six_raters", ABS / "analysis" / "output", ABD / "analysis"
A6 = ["haiku", "sonnet", "opus", "luna", "terra", "sol"]
AOUT = [("intangible_content", "int", "Intangible content"), ("underlying_structure", "str", "Underlying structure"),
        ("generality", "gen", "Generality"), ("abstract", "ab", "Abstractness (undefined)"),
        ("cross_domain_comparison", "cmp", "Comparison with another domain")]
ACON = [("awe-base", "awe - baseline", "awe $-$ no steering"), ("awe-joy", "awe - joy", "awe $-$ joy"),
        ("joy-base", "joy - baseline", "joy $-$ no steering")]
CVK = [("intangible_content", "int"), ("underlying_structure", "str"), ("conc", "conc")]

# --- what was rated, packets, calls, programs
a_l = csv(AA / "ratings_long.csv")
_src_al = rel(AA / "ratings_long.csv")
assert sorted(a_l.rater_ID.unique()) == sorted(A6) and a_l[[o for o, _, _ in AOUT]].notna().all().all()
abs_n, abs_pk = a_l.groupby(["llm", "prompt_ID", "condition"]).ngroups, a_l.groupby(["llm", "packet_id"]).ngroups
assert abs_n == 1680 and abs_pk == 240 and len(a_l) == 6 * abs_n  # every reply has the five ratings of every rater
_one = a_l[a_l.rater_ID == "sonnet"].groupby(["llm", "packet_id"])
assert (_one.prompt_ID.nunique() == 1).all() and (_one.condition.nunique() == 7).all()
reg("abs.rep.n", integer(abs_n), _src_al, "replies: llm x prompt_ID x condition (computed here)", abs_n)
reg("abs.packets", integer(abs_pk), _src_al, "packets: llm x packet_id (computed here)", abs_pk)
_led = jsonl(AR / "logs" / "ledger.jsonl")
_api = jsonl(AR / "logs" / "api_ledger.jsonl")
_src_aled = rel(AR / "logs" / "ledger.jsonl") + " and api_ledger.jsonl"
assert {x_["program"] for x_ in _led} == {"2.1.333 (Claude Code)"}
assert {x_["litellm"] for x_ in _api} == {"1.106.12"} and {x_["effort"] for x_ in _api} == {"high"}
_g1 = Counter((x_["rater"], x_["set"], x_["inst"], x_["packet"]) for x_ in _led
              if not x_["fatal"] and not x_["error"] and not x_["n_bad"] and x_["rc"] == 0)
_g2 = Counter((x_["rater"], x_["set"], x_["instrument"], x_["packet"]) for x_ in _api
              if x_["status"] == "completed" and not x_["error"] and x_["attempt"] == 1 and not x_["final_pass"])
# one attempt per call and no more: every call was valid at its first attempt
assert len(_led) == len(_g1) == 3 * 2 * abs_pk and len(_api) == len(_g2) == 3 * 2 * abs_pk and set(_g1.values()) | set(_g2.values()) == {1}
assert {k_[0] for k_ in _g1} | {k_[0] for k_ in _g2} == set(A6)
reg("abs.calls", integer(len(_g1) + len(_g2)), _src_aled, "calls (rater x steered model x call x packet), each with one attempt, fully valid (computed here)", len(_g1) + len(_g2))
reg("abs.version", "2.1.333", rel(AR / "logs" / "ledger.jsonl"), "field program, the same in every attempt", "2.1.333 (Claude Code)")
reg("abs.litellm", "1.106.12", rel(AR / "logs" / "api_ledger.jsonl"), "field litellm, the same in every attempt", "1.106.12")
_ac, _aa = {}, {}
for src_, dst_, names_ in ((AR / "code" / "rate.py", _ac, ("SYSTEM", "RATERS")), (AR / "code" / "rate_api.py", _aa, ("RATERS", "LITELLM_VERSION"))):
    for node in ast.parse(read_full(src_)).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in names_:
            dst_[node.targets[0].id] = ast.literal_eval(node.value)
assert ({r_: v_["model"] for r_, v_ in _ac["RATERS"].items()} | {r_: v_["model"].split("/", 1)[1] for r_, v_ in _aa["RATERS"].items()}
        == {r_: MODEL_ID[r_] for r_ in A6})
assert {v_["effort"] for v_ in list(_ac["RATERS"].values()) + list(_aa["RATERS"].values())} == {"high"} and _aa["LITELLM_VERSION"] == "1.106.12"
reg("abs.system.text", _ac["SYSTEM"], rel(AR / "code" / "rate.py"), "constant SYSTEM", "")
assert _ac["SYSTEM"] == REG["system.text"]["value"]  # the text says: the system text of the study

# --- agreement of the six raters and of the two families
_aic = csv(AA / "icc.csv")
_aic = _aic[_aic.llm == "both"]
assert len(_aic) == 5 and (_aic.replies == 1680).all()
for o, ok, _ in AOUT:
    r_ = _aic[_aic.outcome == o].iloc[0]
    reg(f"abs.icc.{ok}", nl(r_["consistency_mean"]), rel(AA / "icc.csv"), f"consistency_mean (llm = both, outcome = {o})", r_["consistency_mean"])
reg("abs.icc.min", nl(_aic.consistency_mean.min()), rel(AA / "icc.csv"), "consistency_mean: minimum over the five ratings (llm = both)", _aic.consistency_mean.min())
reg("abs.icc.max", nl(_aic.consistency_mean.max()), rel(AA / "icc.csv"), "consistency_mean: maximum over the five ratings (llm = both)", _aic.consistency_mean.max())
_afa = csv(AA / "family_agreement.csv")
assert len(_afa) == 10
reg("abs.fam.r.min", nl(_afa.r.min()), rel(AA / "family_agreement.csv"), "r: minimum over the five ratings and the two steered models", _afa.r.min())
reg("abs.fam.r.max", nl(_afa.r.max()), rel(AA / "family_agreement.csv"), "r: maximum over the five ratings and the two steered models", _afa.r.max())
for llm, (m, name) in MODELS.items():
    r_ = _afa[(_afa.llm == llm) & (_afa.outcome == "underlying_structure")].iloc[0]
    assert float(r_["mean_openai"]) - float(r_["mean_anthropic"]) > 1  # the text says: higher scores, agreement on order more than on level
    for fam_ in ("anthropic", "openai"):
        reg(f"abs.fam.str.{m}.{fam_}", f(r_[f"mean_{fam_}"]), rel(AA / "family_agreement.csv"), f"mean_{fam_} (llm = {llm}, outcome = underlying_structure)", r_[f"mean_{fam_}"])

# --- the replies: mixed-model contrasts on the five ratings
_arc = csv(AA / "contrasts.csv")
_arc = _arc[_arc.outcome.isin([o for o, _, _ in AOUT])]
_src_arc = rel(AA / "contrasts.csv")
assert len(_arc) == 90 and (_arc.n == 1440).all() and _arc.convergence.isna().all()
reg("abs.rep.n_models", str(len(_arc)), _src_arc, "rows of the five ratings (computed here)", len(_arc))
reg("abs.rep.n_singular", str(int(_arc.singular.sum())), _src_arc, "rows of the five ratings with singular = TRUE (computed here)", int(_arc.singular.sum()))
ARC = {}
for llm, (m, name) in MODELS.items():
    for a, b, cid, lab in CONTRASTS:
        for o, ok, _ in AOUT:
            r_ = _arc[(_arc.outcome == o) & (_arc.llm == llm) & (_arc.contrast == f"{a} - {b}")].iloc[0]
            ARC[(ok, m, cid)] = r_
            what_ = f"(outcome = {o}, llm = {llm}, contrast = {a} - {b})"
            reg(f"abs.rep.{ok}.{m}.{cid}.b", f(r_["b"]), _src_arc, f"b {what_}", r_["b"])
            reg(f"abs.rep.{ok}.{m}.{cid}.lo", f(r_["lo"], keep_sign=True), _src_arc, f"lo {what_}", r_["lo"])
            reg(f"abs.rep.{ok}.{m}.{cid}.hi", f(r_["hi"], keep_sign=True), _src_arc, f"hi {what_}", r_["hi"])
            reg(f"abs.rep.{ok}.{m}.{cid}.full", _full(r_["b"], r_["lo"], r_["hi"]), _src_arc, f"b, lo, hi {what_}", "")
_gen = [float(ARC[("gen", m, cid)]["b"]) for m in ("q", "s") for cid in ("awe-base", "joy-base", "amu-base", "cur-base", "ran-base")]
reg("abs.rep.gen.base.min", f(min(_gen)), _src_arc, "b: minimum over the five contrasts against no steering and the two steered models (outcome = generality)", min(_gen))
reg("abs.rep.gen.base.max", f(max(_gen)), _src_arc, "b: maximum over the five contrasts against no steering and the two steered models (outcome = generality)", max(_gen))


def _abs_rep_table(outs, caption, label, fname):
    lines_ = []
    for llm_, (m_, name_) in MODELS.items():
        lines_.append(f"\\multicolumn{{{1 + 2 * len(outs)}}}{{l}}{{\\textit{{{name_}}}}} \\\\")
        for _, _, cid_, lab_ in CONTRASTS:
            cells_ = []
            for _, ok_, _ in outs:
                x_ = ARC[(ok_, m_, cid_)]
                sing_ = "\\textsuperscript{a}" if x_["singular"] else ""
                cells_.append(f"{f(x_['b'])}{sing_} & {ci(x_['lo'], x_['hi'])}")
            lines_.append(f"\\quad {lab_} & " + " & ".join(cells_) + " \\\\")
    head_ = " & ".join(f"\\multicolumn{{2}}{{c}}{{{olab_}}}" for _, _, olab_ in outs)
    rules_ = " ".join(f"\\cmidrule({'l' if i_ == len(outs) - 1 else 'lr'}){{{2 + 2 * i_}-{3 + 2 * i_}}}" for i_ in range(len(outs)))
    cols_ = " & ".join(["$b$ & 95\\% CI"] * len(outs))
    tex_ = f"""\\begin{{table}}[!htbp]
\\caption{{{caption}}}
\\label{{{label}}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{4pt}}
\\begin{{tabular}}{{@{{}}l{'rc' * len(outs)}@{{}}}}
\\toprule
 & {head_} \\\\
{rules_}
Contrast & {cols_} \\\\
\\midrule
{chr(10).join(lines_)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} One linear mixed model per contrast, rating, and steered model, with random intercepts and random slopes of condition over raters (6) and over messages (120). $b$ = difference in rating points (1--7 scale), with its 95\\% confidence interval with Satterthwaite degrees of freedom.
\\textsuperscript{{a}}Singular fit (a variance component estimated at or near zero, or a correlation at $\\pm 1$).}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
    (GEN / fname).write_text(tex_, encoding="utf-8")
    TABLES.append((fname, "Supplementary Results (Abstraction): mixed-model contrasts on " + ", ".join(o_ for o_, _, _ in outs) + " of the replies",
                   _src_arc + ": b, lo, hi, singular"))


_abs_rep_table(AOUT[:3], "Intangible Content, Underlying Structure, and Generality of the Replies: Mixed-Model Contrasts", "tab:absrep", "tab_abs_rep.tex")
_abs_rep_table(AOUT[3:], "Abstractness and Comparison With Another Domain in the Replies: Mixed-Model Contrasts", "tab:absrep2", "tab_abs_rep2.tex")

# --- the concreteness of the words: replies and narratives
_acr = csv(AL / "concreteness_by_reply.csv")
_apn = csv(AA / "panel_means_by_reply.csv")
assert len(_acr) == 1680 == len(_apn)
_mrg = _apn.merge(_acr, on=["llm", "prompt_ID", "condition"], validate="one_to_one")
assert len(_mrg) == 1680 and (_mrg.conc - _mrg.conc_content).abs().max() < 1e-12  # the covariate 'conc' is this measure
_found = 100 * _acr.n_found.sum() / _acr.n_words.sum()
reg("abs.conc.found.pct", rnd(_found, 1), rel(AL / "concreteness_by_reply.csv"), "100 x sum of n_found / sum of n_words (computed here)", _found)
_acc = csv(AL / "concreteness_contrasts.csv")
_acc = _acc[_acc.measure == "conc_content"]
_src_acc = rel(AL / "concreteness_contrasts.csv")
assert len(_acc) == 18 and not _acc.singular.any()
ACC = {}
for llm, (m, name) in MODELS.items():
    v_ = _acr[(_acr.llm == llm) & (_acr.condition == "baseline")].conc_content
    assert len(v_) == 120
    reg(f"abs.conc.{m}.baseline.M", f(v_.mean()), rel(AL / "concreteness_by_reply.csv"), f"conc_content: mean over the 120 unsteered replies of {llm} (descriptive, computed here)", v_.mean())
    for a, b, cid, lab in CONTRASTS:
        r_ = _acc[(_acc.llm == llm) & (_acc.contrast == f"{a} - {b}")].iloc[0]
        ACC[(m, cid)] = r_
        reg(f"abs.conc.{m}.{cid}.b", f(r_["b"]), _src_acc, f"b (measure = conc_content, llm = {llm}, contrast = {a} - {b})", r_["b"])
        reg(f"abs.conc.{m}.{cid}.full", _full(r_["b"], r_["lo"], r_["hi"]), _src_acc, f"b, lo, hi (measure = conc_content, llm = {llm}, contrast = {a} - {b})", "")
_base = _acc[_acc.contrast.str.endswith("- baseline")]
_mx = _base.loc[_base.b.abs().idxmax()]
assert _mx["llm"] == "smollm3_3b" and _mx["contrast"] == "curiosity - baseline"  # named in the text
reg("abs.conc.maxabs", f(_mx["b"]), _src_acc, "b of largest absolute size among the contrasts against no steering, both steered models (measure = conc_content)", _mx["b"])
_and = csv(AL / "narratives_differences.csv")
_and = _and[(_and["pairs"] == "extraction") & (_and.measure == "conc")]
ANC = {}
for bank, bk, blab in BANKS:
    r_ = _and[_and.bank == bank].iloc[0]
    assert int(r_["n"]) == int(REG[f"bank.{bk}.n_ext"]["value"])
    ANC[bk] = r_
    reg(f"abs.narr.conc.{bk}.diff", f(r_["diff"]), rel(AL / "narratives_differences.csv"), f"diff (bank = {bank}, pairs = extraction, measure = conc)", r_["diff"])
    reg(f"abs.narr.conc.{bk}.full", _full(r_["diff"], r_["lo"], r_["hi"]), rel(AL / "narratives_differences.csv"), f"diff, lo, hi (bank = {bank}, pairs = extraction, measure = conc)", "")

# --- depth and the ratings of abstraction across the replies to the same message
_acw = csv(AA / "correlations_within_message.csv")
_alw = csv(AL / "within_message_correlations.csv")
SNAME = [("depth", "depth", "Depth"), ("r1", "rating without definition", "Rating without definition"), ("P", "principles", "Principles"),
         ("C2", "complexity", "Complexity")]
ACOR = {}
lines = []
for llm, (m, name) in MODELS.items():
    lines.append(f"\\multicolumn{{5}}{{l}}{{\\textit{{{name}}}}} \\\\")
    for o, ok, olab in AOUT:
        for s_, _, _ in SNAME:
            r_ = _acw[(_acw.llm == llm) & (_acw.a == o) & (_acw.b == s_)].iloc[0]
            assert int(r_["df"]) == 719
            ACOR[(ok, s_, m)] = float(r_["r"])
            reg(f"abs.r.{s_}.{ok}.{m}", nl(r_["r"]), rel(AA / "correlations_within_message.csv"), f"r (llm = {llm}, a = {o}, b = {s_})", r_["r"])
        lines.append(f"\\quad {olab} & " + " & ".join(nl(ACOR[(ok, s_, m)]) for s_, _, _ in SNAME) + " \\\\")
    for s_, sn, _ in SNAME:
        r_ = _alw[(_alw.llm == llm) & (_alw.outcome == sn)].iloc[0]
        assert int(r_["df"]) == 719 and int(r_["replies"]) == 840
        ACOR[("conc", s_, m)] = float(r_["r"])
        reg(f"abs.r.{s_}.conc.{m}", nl(r_["r"]), rel(AL / "within_message_correlations.csv"), f"r (llm = {llm}, outcome = {sn})", r_["r"])
    lines.append("\\quad Concreteness of the words & " + " & ".join(nl(ACOR[("conc", s_, m)]) for s_, _, _ in SNAME) + " \\\\")
    for a_, b_, k_ in (("abstract", "intangible_content", "ab-int"), ("underlying_structure", "intangible_content", "str-int"),
                       ("intangible_content", "conc", "int-conc")):
        r_ = _acw[(_acw.llm == llm) & (_acw.a == a_) & (_acw.b == b_)].iloc[0]
        ACOR[(k_, m)] = float(r_["r"])
        reg(f"abs.r.{k_}.{m}", nl(r_["r"]), rel(AA / "correlations_within_message.csv"), f"r (llm = {llm}, a = {a_}, b = {b_})", r_["r"])
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Correlations of Depth and Its Components With the Ratings of Abstraction, Across the Replies to the Same Message}}
\\label{{tab:abscor}}
\\begin{{threeparttable}}
\\footnotesize
\\begin{{tabular}}{{@{{}}lcccc@{{}}}}
\\toprule
 & Depth & Rating without definition & Principles & Complexity \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} Pearson correlations over the 840 replies of a steered model, with each variable centered on its mean over the seven replies to the same message ($\\mathit{{df}} = 719$). Ratings of abstraction: mean of the six raters. Depth, the rating without definition, principles, and complexity: mean of the nine admitted raters. Concreteness of the words: mean concreteness of the content words of the reply (1 = abstract, 5 = concrete).}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_abs_cor.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_abs_cor.tex", "Supplementary Results (Abstraction): within-message correlations of depth and its components with the ratings of abstraction and the concreteness of the words",
               rel(AA / "correlations_within_message.csv") + ": r (a = rating of abstraction, b = depth, r1, P, C2); "
               + rel(AL / "within_message_correlations.csv") + ": r (concreteness of the words)"))

# --- depth and its components at equal intangible content and at equal underlying structure: covariate models
_av = csv(AD / "depth_with_abstraction_covariate.csv")
_src_av = rel(AD / "depth_with_abstraction_covariate.csv")
assert len(_av) == 96 and _av.convergence.isna().all()
ACV = {}
lines = []
for llm, (m, name) in MODELS.items():
    lines.append(f"\\multicolumn{{6}}{{l}}{{\\textit{{{name}}}}} \\\\")
    for o, olab in COV_O:
        for cid, con, clab in ACON:
            sel = _av[(_av.outcome == o) & (_av.llm == llm) & (_av.contrast == con)]
            assert len(sel) == 4
            r0 = sel[sel.covariate == "none"].iloc[0]
            # without the covariate, the model is the article's: the same estimate as Tables S2 to S5
            assert f(r0["b"]) == REG[f"mm.{o}.{m}.{cid}.b"]["value"], (o, m, cid, r0["b"])
            ACV[(o, m, cid, "none")] = r0
            cells = []
            for cv, ck in CVK:
                r1_ = sel[sel.covariate == cv].iloc[0]
                ACV[(o, m, cid, ck)] = r1_
                what_ = f"(outcome = {o}, llm = {llm}, contrast = {con}, covariate = {cv})"
                reg(f"abs.cov.{o}.{m}.{cid}.{ck}.b", f(r1_["b"]), _src_av, f"b {what_}", r1_["b"])
                reg(f"abs.cov.{o}.{m}.{cid}.{ck}.full", _full(r1_["b"], r1_["lo"], r1_["hi"]), _src_av, f"b, lo, hi {what_}", "")
                reg(f"abs.cov.{o}.{m}.{cid}.{ck}.slope", f(r1_["slope"]), _src_av, f"slope {what_}", r1_["slope"])
                if o == "depth" and ck != "conc":
                    share = 100 * (float(r0["b"]) - float(r1_["b"])) / float(r0["b"])
                    reg(f"abs.cov.depth.{m}.{cid}.{ck}.share", rnd(share, 0), _src_av,
                        f"100 x (b with covariate = none - b with covariate = {cv}) / b with covariate = none, outcome = depth, llm = {llm}, contrast = {con} (computed here)", share)
                if ck != "conc":
                    sing = "\\textsuperscript{a}" if r1_["singular"] else ""
                    cells.append(f"{f(r1_['b'])}{sing} & {ci(r1_['lo'], r1_['hi'])}")
            sing0 = "\\textsuperscript{a}" if r0["singular"] else ""
            lines.append(f"\\quad {olab}, {clab} & {REG[f'mm.{o}.{m}.{cid}.b']['value']}{sing0} & " + " & ".join(cells) + " \\\\")
tex = f"""\\begin{{table}}[!htbp]
\\caption{{Contrasts on Depth and Its Components at Equal Intangible Content and at Equal Underlying Structure}}
\\label{{tab:abscov}}
\\begin{{threeparttable}}
\\footnotesize
\\setlength{{\\tabcolsep}}{{3pt}}
\\begin{{tabular}}{{@{{}}lrrcrc@{{}}}}
\\toprule
 & \\multicolumn{{5}}{{c}}{{Covariate}} \\\\
\\cmidrule(l){{2-6}}
 & None & \\multicolumn{{2}}{{c}}{{Intangible content}} & \\multicolumn{{2}}{{c}}{{Underlying structure}} \\\\
\\cmidrule(lr){{3-4}} \\cmidrule(l){{5-6}}
Outcome and contrast & $b$ & $b$ & 95\\% CI & $b$ & 95\\% CI \\\\
\\midrule
{chr(10).join(lines)}
\\bottomrule
\\end{{tabular}}
\\begin{{tablenotes}}[para,flushleft]
{{\\footnotesize \\textit{{Note.}} The mixed models of Tables~\\ref{{tab:mmdepth}}, \\ref{{tab:mmr1}}, \\ref{{tab:mmP}}, and \\ref{{tab:mmC2}} (ratings of the nine admitted raters; random intercepts and random slopes of condition over raters and over messages), with the intangible content or the underlying structure of each reply (the mean of the six raters, centered on its mean over the replies of the two conditions) added as a fixed effect. None: the estimate of those tables, without a covariate. $b$ = difference in rating points between the two conditions, at equal values of the covariate where there is one, with its 95\\% confidence interval with Satterthwaite degrees of freedom.
\\textsuperscript{{a}}Singular fit (a variance component estimated at or near zero, or a correlation at $\\pm 1$).}}
\\end{{tablenotes}}
\\end{{threeparttable}}
\\end{{table}}
"""
(GEN / "tab_abs_cov.tex").write_text(tex, encoding="utf-8")
TABLES.append(("tab_abs_cov.tex", "Supplementary Results (Abstraction): contrasts at equal intangible content and at equal underlying structure (covariate models)",
               _src_av + ": b, lo, hi, singular (covariate = none, checked against the article's estimates; covariate = intangible_content; covariate = underlying_structure)"))
# the concreteness of the words as the covariate: largest change of an estimate on depth
_chg = max(abs(float(ACV[("depth", m, cid, "conc")]["b"]) - float(ACV[("depth", m, cid, "none")]["b"])) for m in ("q", "s") for cid, _, _ in ACON)
reg("abs.cov.conc.maxdiff", f(_chg), _src_av, "largest |b(covariate = conc) - b(covariate = none)|, outcome depth, three contrasts, both steered models (computed here)", _chg)

# --- per-message differences, slope corrected for the unreliability of the difference in the rating of abstraction
_apm = csv(AD / "per_message_regression.csv")
_src_apm = rel(AD / "per_message_regression.csv")
_arel = []
for llm, (m, name) in MODELS.items():
    for cid, con, _ in ACON:
        for cv, ck in CVK[:2]:
            r_ = _apm[(_apm.llm == llm) & (_apm.contrast == con) & (_apm.outcome == "depth") & (_apm.covariate == cv)].iloc[0]
            assert int(r_["messages"]) == 120 and float(r_["boot_share_reliability_below_.50"]) == 0
            _arel.append(float(r_["reliability_of_covariate_diff"]))
            what_ = f"(llm = {llm}, contrast = {con}, outcome = depth, covariate = {cv})"
            reg(f"abs.pm.{ck}.{m}.{cid}.full", _full(r_["intercept_corrected"], r_["ic_lo"], r_["ic_hi"]), _src_apm, f"intercept_corrected, ic_lo, ic_hi {what_}", "")
            if cid == "awe-joy":
                assert float(r_["covariate_diff_in_those"]) < 0
                reg(f"abs.pm.{ck}.{m}.notmore.n", integer(r_["messages_covariate_not_higher"]), _src_apm, f"messages_covariate_not_higher {what_}", r_["messages_covariate_not_higher"])
                reg(f"abs.pm.{ck}.{m}.notmore.covdiff", f(-float(r_["covariate_diff_in_those"])), _src_apm, f"covariate_diff_in_those, sign reversed {what_}", r_["covariate_diff_in_those"])
                reg(f"abs.pm.{ck}.{m}.notmore.full", _full(r_["outcome_diff_in_those"], r_["outcome_diff_in_those_lo"], r_["outcome_diff_in_those_hi"]),
                    _src_apm, f"outcome_diff_in_those, _lo, _hi {what_}", "")
reg("abs.rel.min", nl(min(_arel)), _src_apm, "reliability_of_covariate_diff: minimum over steered models, three contrasts and two covariates (outcome depth)", min(_arel))
reg("abs.rel.max", nl(max(_arel)), _src_apm, "reliability_of_covariate_diff: maximum (outcome depth)", max(_arel))

# --- the conditions in one plane: the line through the six conditions other than awe (Figure S2)
_acm = csv(AD / "condition_means_plane.csv")
_aln = csv(AD / "awe_against_line_of_other_conditions.csv")
_src_aln = rel(AD / "awe_against_line_of_other_conditions.csv")
_afig_line = []
for llm, (m, name) in MODELS.items():
    six = _acm[(_acm.llm == llm) & (_acm.condition != "awe")]
    aw = _acm[(_acm.llm == llm) & (_acm.condition == "awe")].iloc[0]
    assert len(six) == 6
    for o in ("depth", "r1"):
        for cv, ck in CVK[:2]:
            r_ = _aln[(_aln.llm == llm) & (_aln.outcome == o) & (_aln.covariate == cv)].iloc[0]
            sl_, ic_ = np.polyfit(six[cv], six[o], 1)
            assert abs(sl_ - r_["slope_six_conditions"]) < 1e-9 and abs(ic_ + sl_ * aw[cv] - r_["awe_predicted"]) < 1e-9
            key_ = f"abs.line.{ck}.{m}" + ("" if o == "depth" else ".r1")
            what_ = f"(llm = {llm}, outcome = {o}, covariate = {cv})"
            reg(key_ + ".above", f(r_["awe_above_line"]), _src_aln, f"awe_above_line {what_}", r_["awe_above_line"])
            reg(key_ + ".below", f(-float(r_["awe_above_line"])), _src_aln, f"awe_above_line, sign reversed {what_}", r_["awe_above_line"])
            reg(key_ + ".r2", nl(r_["R2_six"]), _src_aln, f"R2_six {what_}", r_["R2_six"])
            if o == "depth" and ck == "int":
                _afig_line.append({"llm": llm, "slope": sl_, "intercept": ic_, "x_min": six[cv].min(), "x_max": max(six[cv].max(), aw[cv]),
                                   "awe_x": aw[cv], "awe_y": aw["depth"],
                                   "awe_predicted": r_["awe_predicted"], "awe_above_line": r_["awe_above_line"]})
    for _, c_ in _acm[_acm.llm == llm].iterrows():  # the condition means of depth are the article's (Table 2)
        assert f(c_["depth"]) == REG[f"desc.depth.{m}.{c_['condition']}.M"]["value"], (llm, c_["condition"])
_acm[["llm", "condition", "intangible_content", "depth"]].to_csv(GEN / "fig_abs_conditions.csv", index=False)
pd.DataFrame(_afig_line).to_csv(GEN / "fig_abs_line.csv", index=False)

# --- the two rating instructions, verbatim
for fn, out_ in (("REPLY_A1_ABSTRACT_v1.md", "instrument_abs_a1.txt"), ("REPLY_A2345_FOUR_FEATURES_v1.md", "instrument_abs_a2345.txt")):
    (GEN / out_).write_text(read_full(AR / "instruments" / fn), encoding="utf-8")
    TABLES.append((out_, "Supplementary Results (Abstraction): rating instructions, verbatim", rel(AR / "instruments" / fn) + ": the whole file, unchanged"))

# ================================================================ claims made in words in the Discussion
def _num(key: str) -> float:
    return float(REG[key]["value"].replace("$-$", "-").replace("{,}", ""))


def _ci_of(key: str):
    m = re.search(r"\[([^,\]]+), ([^\]]+)\]", REG[key]["value"].replace("$-$", "-"))
    return float(m.group(1)), float(m.group(2))


# --- claims made in words in the Supplementary Results (Poetic Language)
def _raw(key: str) -> float:
    return float(REG[key]["raw"])


_lo = lambda x_: float(x_["lo"])
_hi = lambda x_: float(x_["hi"])
for o, ok, _ in POUT:
    # every bank: the emotional narratives were more poetic than their ordinary counterparts
    assert all(_lo(NAR[(o, bank)]) > 0 for bank, _, _ in BANKS)
    # awe and joy gained alike; awe gained more than curiosity and amusement
    assert _lo(NAR[(o, "awe-joy")]) < 0 < _hi(NAR[(o, "awe-joy")])
    assert _lo(NAR[(o, "awe-curiosity")]) > 0 and _lo(NAR[(o, "awe-amusement")]) > 0
# both narratives of the awe pairs were more poetic than those of the other banks (poetic style)
for half in ("neutral", "emotion"):
    assert all(_raw(f"poet.narr.ps.awe.{half}.M") > _raw(f"poet.narr.ps.{bk}.{half}.M") for bk in ("joy", "cur", "amu"))
for m in ("q", "s"):
    # amusement raised poetic style less than joy, curiosity little, the random direction not at all
    assert _raw(f"poet.rep.ps.{m}.amu-base.b") < _raw(f"poet.rep.ps.{m}.joy-base.b")
    assert _raw(f"poet.rep.ps.{m}.cur-base.b") < 0.30
    assert _raw(f"poet.rep.ps.{m}.ran-base.lo") < 0 < _raw(f"poet.rep.ps.{m}.ran-base.hi")
    # depth at equal poetic style: above zero for both primary contrasts; principles too
    for cid in PRIMARY:
        assert float(COV[("depth", m, cid)][1]["lo"]) > 0 and float(COV[("P", m, cid)][1]["lo"]) > 0
    # the covariate reduced awe minus joy less than awe minus no steering
    red = {cid: float(COV[("depth", m, cid)][0]["b"]) - float(COV[("depth", m, cid)][1]["b"]) for cid in PRIMARY}
    assert 0 < red["awe-joy"] < red["awe-base"]
    # within condition, a point of poetic style went with more depth in the replies than in the probes (upper limit)
    assert float(COV[("depth", m, "awe-base")][3]["slope_lo"]) > float(_slope["hi"])
    # awe lies above the line of the other six conditions
    assert _raw(f"poet.line.{m}.above") > 0 and _raw(f"poet.line.{m}.r1.above") > 0
# in Qwen3-4B joy made the replies almost as poetic as awe: the interval of awe minus joy includes zero
assert _raw("poet.rep.ps.q.awe-joy.lo") < 0 < _raw("poet.rep.ps.q.awe-joy.hi")
# on the rating without definition and on complexity, awe minus no steering in Qwen3-4B includes zero at equal poetic style;
# every other estimate of these two outcomes is above zero
for (o, m, cid), v_ in COV.items():
    if o in ("r1", "C2"):
        assert (float(v_[1]["lo"]) < 0) == (m == "q" and cid == "awe-base"), (o, m, cid)
# per message: the corrected intercepts above zero; in Qwen3-4B the messages with the awe reply not more poetic than the joy reply
assert all(_ci_of(f"poet.pm.{m}.{cid}.full")[0] > 0 for m in ("q", "s") for cid in PRIMARY)
assert _ci_of("poet.pm.q.notmore.full")[0] > 0
# the probes: the awe style far above the plain style on poetic style; content almost alike; depth unchanged
assert float(_cont["hi"]) < 0.5 and _raw("poet.probe.ps.both.diff") > 4
assert _ci_of("probe.panel.depth.shallow.full")[0] < 0 < _ci_of("probe.panel.depth.shallow.full")[1]
assert _ci_of("probe.panel.depth.deep.full")[0] < 0 < _ci_of("probe.panel.depth.deep.full")[1]

# --- claims made in words in the Supplementary Results (Abstraction), and in the article where it summarizes them
_in = lambda x_: float(x_["lo"]) < 0 < float(x_["hi"])   # the interval includes zero
for m in ("q", "s"):
    # awe and joy both raised intangible content; awe raised underlying structure, and more than every other direction
    assert _lo(ARC[("int", m, "awe-base")]) > 0 and _lo(ARC[("int", m, "joy-base")]) > 0 and _lo(ARC[("str", m, "awe-base")]) > 0
    assert all(_lo(ARC[("str", m, cid)]) > 0 for cid in ("awe-joy", "awe-amu", "awe-cur", "awe-ran"))
    # amusement and curiosity raised intangible content less than awe and joy; the random direction changed no rating
    assert max(float(ARC[("int", m, c_)]["b"]) for c_ in ("amu-base", "cur-base")) < min(float(ARC[("int", m, c_)]["b"]) for c_ in ("awe-base", "joy-base"))
    assert all(_in(ARC[(ok, m, "ran-base")]) for _, ok, _ in AOUT)
    # no direction changed generality against no steering
    assert all(_in(ARC[("gen", m, cid)]) for cid in ("awe-base", "joy-base", "amu-base", "cur-base", "ran-base"))
    # abstractness with no definition and comparison with another domain rose with awe and with joy
    assert all(_lo(ARC[(ok, m, cid)]) > 0 for ok in ("ab", "cmp") for cid in ("awe-base", "joy-base"))
    # the concreteness of the words: every contrast against no steering below a tenth of a point
    assert all(abs(float(ACC[(m, cid)]["b"])) < 0.10 for _, _, cid, _ in CONTRASTS)
    # depth went with intangible content and with underlying structure, and hardly with generality or with the words
    assert min(ACOR[(ok, "depth", m)] for ok in ("int", "str")) > 0.60 and abs(ACOR[("gen", "depth", m)]) < 0.25 and abs(ACOR[("conc", "depth", m)]) < 0.25
    assert ACOR[("int", "P", m)] > ACOR[("str", "P", m)] and ACOR[("ab-int", m)] > 0.85 and 0.45 < ACOR[("str-int", m)] < 0.75
    # at equal intangible content: awe above no steering and above joy; about half of awe minus no steering and about two
    # thirds of joy minus no steering went with it
    assert _lo(ACV[("depth", m, "awe-base", "int")]) > 0 and _lo(ACV[("depth", m, "awe-joy", "int")]) > 0
    assert 40 <= _raw(f"abs.cov.depth.{m}.awe-base.int.share") <= 60 and 60 <= _raw(f"abs.cov.depth.{m}.joy-base.int.share") <= 72
    # at equal underlying structure: awe minus joy close to zero (depth and the rating without definition); awe and joy still above
    # no steering; the covariate removed more of awe minus joy than of the two contrasts against no steering
    assert _in(ACV[("depth", m, "awe-joy", "str")]) and _in(ACV[("r1", m, "awe-joy", "str")]) and abs(float(ACV[("depth", m, "awe-joy", "str")]["b"])) < 0.10
    assert _lo(ACV[("depth", m, "awe-base", "str")]) > 0 and _lo(ACV[("depth", m, "joy-base", "str")]) > 0
    assert _raw(f"abs.cov.depth.{m}.awe-joy.str.share") > 70 > 45 > max(_raw(f"abs.cov.depth.{m}.{c_}.str.share") for c_ in ("awe-base", "joy-base"))
    # intangible content removed more of joy minus no steering than underlying structure did, and the reverse for awe minus joy
    assert _raw(f"abs.cov.depth.{m}.joy-base.int.share") > _raw(f"abs.cov.depth.{m}.joy-base.str.share")
    assert _raw(f"abs.cov.depth.{m}.awe-joy.str.share") > _raw(f"abs.cov.depth.{m}.awe-joy.int.share")
    # principles at equal intangible content: every contrast above zero
    assert all(_lo(ACV[("P", m, cid, "int")]) > 0 for cid, _, _ in ACON)
    # per message: at equal intangible content awe above no steering and above joy; at equal underlying structure awe minus joy at zero
    assert _ci_of(f"abs.pm.int.{m}.awe-base.full")[0] > 0 and _ci_of(f"abs.pm.int.{m}.awe-joy.full")[0] > 0
    assert _ci_of(f"abs.pm.str.{m}.awe-joy.full")[0] < 0 < _ci_of(f"abs.pm.str.{m}.awe-joy.full")[1]
    assert _ci_of(f"abs.pm.str.{m}.awe-base.full")[0] > 0 and _ci_of(f"abs.pm.str.{m}.joy-base.full")[0] > 0
    # the messages in which the awe-steered reply was rated no higher than the joy-steered reply: in underlying structure, it was
    # rated less deep; in intangible content, the interval includes zero
    assert _ci_of(f"abs.pm.str.{m}.notmore.full")[1] < 0
    assert _ci_of(f"abs.pm.int.{m}.notmore.full")[0] < 0 < _ci_of(f"abs.pm.int.{m}.notmore.full")[1]
    # the plane of intangible content and depth: the six conditions near a line, awe above it
    assert _raw(f"abs.line.int.{m}.r2") > 0.90 and _raw(f"abs.line.int.{m}.above") > 0.20 and _raw(f"abs.line.int.{m}.r1.above") > 0.20
    # on the rating without definition, awe above no steering and above joy at equal intangible content; on complexity, awe minus
    # no steering includes zero and awe minus joy does not
    assert _lo(ACV[("r1", m, "awe-base", "int")]) > 0 and _lo(ACV[("r1", m, "awe-joy", "int")]) > 0
    assert _in(ACV[("C2", m, "awe-base", "int")]) and _lo(ACV[("C2", m, "awe-joy", "int")]) > 0
    # underlying structure removed about a quarter of joy minus no steering
    assert 20 <= _raw(f"abs.cov.depth.{m}.joy-base.str.share") <= 30
    # joy raised underlying structure
    assert _lo(ARC[("str", m, "joy-base")]) > 0
    # the awe direction did not make the words less concrete than the joy direction did
    assert float(ACC[(m, "awe-joy")]["b"]) >= 0
    # by underlying structure the six conditions lie less close to a line than by intangible content
    assert _raw(f"abs.line.str.{m}.r2") < 0.75 < _raw(f"abs.line.int.{m}.r2")
    # the plane: awe within the 95% prediction interval of the line through the six other conditions
    _pl = _aln[(_aln.llm == {"q": "qwen3_4b", "s": "smollm3_3b"}[m]) & (_aln.outcome == "depth") & (_aln.covariate == "intangible_content")].iloc[0]
    assert float(_pl["prediction_lo"]) < float(_pl["awe_observed"]) < float(_pl["prediction_hi"])
# in SmolLM3-3B, and not in Qwen3-4B, awe was higher in intangible content than any of the six other conditions
_x = {llm: (_acm[(_acm.llm == llm) & (_acm.condition == "awe")].intangible_content.iloc[0], _acm[(_acm.llm == llm) & (_acm.condition != "awe")].intangible_content.max()) for llm in MODELS}
assert _x["smollm3_3b"][0] > _x["smollm3_3b"][1] and _x["qwen3_4b"][0] < _x["qwen3_4b"][1]
# the rating without definition at equal intangible content, joy minus no steering: above zero in SmolLM3-3B only
assert _in(ACV[("r1", "q", "joy-base", "int")]) and _lo(ACV[("r1", "s", "joy-base", "int")]) > 0
# the narratives: the interval of the amusement bank includes zero, those of the other banks are below zero
assert all(float(ANC[bk]["hi"]) < 0 for bk in ("awe", "joy", "cur")) and float(ANC["amu"]["lo"]) < 0 < float(ANC["amu"]["hi"])
# abstractness with no definition and comparison with another domain: awe above joy in SmolLM3-3B only, as for intangible content
assert all(_in(ARC[(ok, "q", "awe-joy")]) and _lo(ARC[(ok, "s", "awe-joy")]) > 0 for ok in ("ab", "cmp"))
# the two steered models differed: awe above joy in intangible content in SmolLM3-3B only, and opposite signs on generality
assert _in(ARC[("int", "q", "awe-joy")]) and _lo(ARC[("int", "s", "awe-joy")]) > 0
assert _hi(ARC[("gen", "q", "awe-joy")]) < 0 < _lo(ARC[("gen", "s", "awe-joy")])
# at equal intangible content awe minus joy did not fall in Qwen3-4B and fell in SmolLM3-3B
assert float(ACV[("depth", "q", "awe-joy", "int")]["b"]) >= float(ACV[("depth", "q", "awe-joy", "none")]["b"])
assert float(ACV[("depth", "s", "awe-joy", "int")]["b"]) < float(ACV[("depth", "s", "awe-joy", "none")]["b"])
# joy minus no steering at equal intangible content: interval includes zero in Qwen3-4B (covariate model) and in SmolLM3-3B (per message)
assert _in(ACV[("depth", "q", "joy-base", "int")]) and _lo(ACV[("depth", "s", "joy-base", "int")]) > 0
assert _ci_of("abs.pm.int.q.joy-base.full")[0] > 0 and _ci_of("abs.pm.int.s.joy-base.full")[0] < 0 < _ci_of("abs.pm.int.s.joy-base.full")[1]
# principles at equal underlying structure, awe minus joy: includes zero in Qwen3-4B, above zero in SmolLM3-3B
assert _in(ACV[("P", "q", "awe-joy", "str")]) and _lo(ACV[("P", "s", "awe-joy", "str")]) > 0
# the plane of underlying structure and depth: awe above the line in Qwen3-4B and below it in SmolLM3-3B
assert _raw("abs.line.str.q.above") > 0 > _raw("abs.line.str.s.above")
# the concreteness of the words as covariate changed the estimates on depth by less than 0.05
assert _raw("abs.cov.conc.maxdiff") < 0.05
# agreement: the mean of the six raters and the two families
assert _raw("abs.icc.min") > 0.93 and _raw("abs.fam.r.min") > 0.80
# the narratives: the awe bank has the largest difference in concreteness between the emotional and the ordinary narrative
assert all(float(ANC["awe"]["hi"]) < float(ANC[bk]["lo"]) for bk in ("joy", "cur", "amu"))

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
       "| `figures/fig_poetic.pdf` | Figure S1 | `generated/fig_poet_conditions.csv`, from `poetic_language/analysis/condition_means_plane.csv`: poetic_style, depth; `generated/fig_poet_line.csv`: the least-squares line through the six condition means other than awe, computed here and checked against `awe_against_line_of_other_conditions.csv` (outcome = depth, poeticness = poetic_style: slope_six_conditions, awe_predicted), with awe_above_line from that file; `generated/fig_poet_probes.csv`, from `probes_by_style.csv`: poetic_style, depth |",
       "| `figures/fig_abstraction.pdf` | Figure S2 | `generated/fig_abs_conditions.csv`, from `abstraction_depth/analysis/condition_means_plane.csv`: intangible_content, depth; `generated/fig_abs_line.csv`: the least-squares line through the six condition means other than awe, computed here and checked against `awe_against_line_of_other_conditions.csv` (outcome = depth, covariate = intangible_content: slope_six_conditions, awe_predicted), with awe_above_line from that file |",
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
       "| Supplementary Results (Poetic Language): ratings and analysis settings (1 to 7; three attempts; 12 probes per packet, six styles; three or four banks per packet of narratives; 2,000 bootstrap resamples; lmerTest 3.2-1) | `poetic_language/PLAN.md`, sections 2, 4, 6 and 8; `code/rate.py`; lmerTest: the version installed with the R of `code/analysis.R` |",
       "| Supplementary Results (Abstraction): ratings and analysis settings (five ratings from 1 to 7 in two calls; one message and its seven replies per packet; three attempts; concreteness norms from 1 to 5; 2,000 bootstrap resamples; every archived request passed the check) | `abstraction/ratings/PLAN.md`, sections 2, 3, 4 and 6, and `abstraction/README.md`; `abstraction/analysis/concreteness.R` and `narratives.R` (header comments); `abstraction_depth/code/analysis.R` (constant B) |",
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
