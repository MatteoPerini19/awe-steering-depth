"""Supplementary study on the vocabulary of the directions: numbers, tables and figures.
Reads the results of vocabulary/ (results/in_context_*.json, results/lens_*.json and .npz), where the analysis is made.
Writes generated/numbers_vocabulary.tex and .json (keys voc.*, called in the text as \\N{key}), generated/tab_voc_context.tex, generated/tab_voc_top.tex,
figures/fig_vocabulary.pdf and figures/fig_vocabulary_words.pdf (with PNG previews).
Usage, from the paper's folder:  python -B scripts/06_vocabulary.py
"""
import json
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np

from figure_colors import AWE, AWE_TEXT

HERE = Path(__file__).resolve().parents[1]
RES, GEN, FIG = HERE.parent / "vocabulary/results", HERE / "generated", HERE / "figures"
OTH, CTL, INK, MUT, GRID = "#6f6f6f", "#b3b3b3", "#1c1c1c", "#6a6a6a", "#e3e3e3"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial"], "font.size": 8, "axes.linewidth": .6, "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False})

# cell: (results file, model, strength, [(condition in the file, key, label, kind)])
STORY = [("awe", "awe", "Awe", "awe"), ("joy", "joy", "Joy", "other"), ("amusement", "amusement", "Amusement", "other"), ("curiosity", "curiosity", "Curiosity", "other"), ("signflip", "signflip", "Sign-flipped awe", "control"), ("random", "random", "Random direction", "control")]
IMAGE = [("awe_images", "awe", "Awe (images)", "awe"), ("amusement_images", "amusement", "Amusement (images)", "other"), ("permuted", "permuted", "Permuted direction", "control"), ("awe_text", "story", "Awe (stories)", "ref")]
MUSIC = [("awe_music", "awe", "Awe (music)", "awe"), ("fear_music", "fear", "Fear (music)", "other"), ("joy_music", "joy", "Joy (music)", "other"), ("calm_music", "calm", "Calm (music)", "other"), ("random_clips", "random", "Random clips", "control"), ("awe_text", "story", "Awe (stories)", "ref")]
CELL = {"q": ("qwen3_4b", "Qwen3-4B", "0.375", STORY), "s": ("smollm3_3b", "SmolLM3-3B", "0.20", STORY), "w": ("images_0.125", "Qwen3-VL-4B", "0.125", IMAGE), "v": ("images", "Qwen3-VL-4B", "0.25", IMAGE), "m": ("music", "Qwen2.5-Omni-3B", "0.25", MUSIC), "h": ("music_0.375", "Qwen2.5-Omni-3B", "0.375", MUSIC)}
D = {c: json.load(open(RES / f"in_context_{x[0]}.json")) for c, x in CELL.items()}
REG = {}


def rnd(x, nd=2): return str(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))
def f(x, nd=2): s = rnd(x, nd); return f"{0:.{nd}f}" if float(s) == 0 else s.replace("-", "$-$")
def fb(x, nd=2): s = rnd(x, nd); return (("$-$" if float(x) < 0 else "") + f"{0:.{nd}f}") if float(s) == 0 else s.replace("-", "$-$")
def ci(v): return f"[{fb(v[0])}, {fb(v[1])}]"
def n(x): return f"{x:,}".replace(",", "{,}")
def r0(x): return f(x).replace("0.", ".", 1)
def p(x): return "< .001" if x < .001 else "= " + rnd(x, 3).replace("0.", ".", 1)
def reg(k, v): assert k not in REG, k; REG[k] = str(v)
def ordinal(i): return f"{i:,}".replace(",", "{,}") + ("th" if 10 <= i % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(i % 10, "th"))


def interval(c, cond, q):
    """Change of a set or a word with the interval that covers the materials too, where a direction has materials to resample."""
    d = D[c]
    if cond in d["with materials"]: return d["with materials"][cond][q]
    x = d["conditions"][cond]
    return (x["depth minus the opposite pole"]["sets"] if q == "poles" else x["sets"][q]["shift"] if q in x["sets"] else x["words"][q]["shift"])[:3]


# ------------------------------------------------------------------ numbers
for c, (_, _, _, conds) in CELL.items():
    d = D[c]; assert d["messages"] == 120, c; reg(f"voc.{c}.words", n(d["words"]))
    first = conds[0][0]
    for cond, k, _, kind in conds:
        x = d["conditions"][cond]
        for q in ("depth", "shallow", "poles"):
            v = interval(c, cond, q); reg(f"voc.{c}.{k}.{q}.b", f(v[0])); reg(f"voc.{c}.{k}.{q}", f"{f(v[0])}, 95\\% CI {ci(v[1:])}"); reg(f"voc.{c}.{k}.{q}.short", f"{f(v[0])} {ci(v[1:])}"); reg(f"voc.{c}.{k}.{q}.factor", rnd(np.exp(v[0]), 1))
        for q in ("intensifier", "large"): reg(f"voc.{c}.{k}.{q}.b", f(x["sets"][q]["shift"][0]))
        for w, v in x["words"].items(): reg(f"voc.{c}.{k}.w.{w}", ordinal(v["rank"])); reg(f"voc.{c}.{k}.w.{w}.factor", rnd(np.exp(v["shift"][0]), 0))
        if kind in ("other", "ref"):
            for q, v in d["contrasts with materials"][f"{first} - {cond}"].items(): reg(f"voc.{c}.awe-{k}.{q}", f"{f(v[0])}, 95\\% CI {ci(v[1:])}"); reg(f"voc.{c}.awe-{k}.{q}.short", f"{f(v[0])} {ci(v[1:])}"); reg(f"voc.{c}.awe-{k}.{q}.b", f(v[0]))
    hit = d["control directions that reach the mean change of a direction"][first]["depth"]; reg(f"voc.{c}.awe.reached", sum(h for h, _ in hit.values())); reg(f"voc.{c}.awe.reached.of", sum(t for _, t in hit.values()))
V, Q, S, O = (json.load(open(RES / f"lens_{x}.json")) for x in ("images", "qwen3_4b", "smollm3_3b", "music"))
LENS = {"v.awe": (V, "awe_images"), "v.amusement": (V, "amusement_images"), "v.story": (V, "awe_text"), "q.awe": (Q, "awe"), "q.joy": (Q, "joy"), "q.amusement": (Q, "amusement"), "q.curiosity": (Q, "curiosity"), "s.awe": (S, "awe"), "s.joy": (S, "joy"), "m.awe": (O, "awe_music"), "m.joy": (O, "joy_music"), "m.story": (O, "awe_text")}
for k, (d, e) in LENS.items():
    x = d["directions"][e]
    for s in ("depth", "shallow"): v = x["sets"][s]; reg(f"voc.lens.{k}.{s}", f"{f(v['mean_z'])}, 95\\% CI {ci(v['ci'])}, $p {p(v.get('p_perm', v.get('p_sign')))}$"); reg(f"voc.lens.{k}.{s}.b", f(v["mean_z"])); reg(f"voc.lens.{k}.{s}.ci", ci(v["ci"])); reg(f"voc.lens.{k}.{s}.p", p(v.get("p_perm", v.get("p_sign")))); reg(f"voc.lens.{k}.{s}.short", f"{f(v['mean_z'])} {ci(v['ci'])}")
    for w, v in x["words"].items(): reg(f"voc.lens.{k}.w.{w}", ordinal(v["rank"])); reg(f"voc.lens.{k}.w.{w}.p", p(v.get("p_perm", v.get("p_sign"))))
reg("voc.lens.max.qv", n(max(LENS[k][0]["directions"][LENS[k][1]]["words"]["awe"]["rank"] for k in ("q.awe", "v.awe", "v.story"))))
v = V["contrasts"]["awe_images - amusement_images"]["depth"]; reg("voc.lens.v.awe-amusement.depth", f"{f(v['diff'])}, 95\\% CI {ci(v['ci'])}")
SH = V["shared_with_awe_narratives"]; seven = SH["awe_images"]["top 25 by the lower score"][:7]; it = [f"\\textit{{{w}}}" for w in seven]; reg("voc.shared.seven", ", ".join(it[:-1]) + ", and " + it[-1])
x = SH["awe_images"]; reg("voc.shared.hits", sum(x["null distribution of that number"][x["of the five words, in the first ten"]:])); reg("voc.shared.of", n(sum(x["null distribution of that number"])))
reg("voc.shared.p", p(x["p_perm of that number"]))
for w, r in x["rank by the lower score"].items(): reg(f"voc.shared.w.{w}", ordinal(r))
assert {w for w, r in x["rank by the lower score"].items() if r <= 10} == {"profound", "profoundly", "deeply"} and set(x["rank by the lower score"]) == {"deep", "deeply", "depth", "profound", "profoundly"}
NARR = json.load(open(RES / "words_in_narratives.json"))["narratives"]["awe"]; reg("voc.stories.n", NARR["pairs"]); NARR = NARR["emotional"]; reg("voc.stories.words", n(NARR["words"])); reg("voc.stories.depth", sum(NARR["depth"].values()))

# statements of the text that no key carries
assert D["q"]["messages"] == D["s"]["messages"] == 120 and all(REG[f"voc.{c}.awe.reached"] == "0" and REG[f"voc.{c}.awe.reached.of"] == "240" for c in "qs")  # none of the 240 control directions
assert all(D[c]["contrasts with materials"][f"awe - {e}"]["depth"][1] > 0 for c in "qs" for e in ("curiosity", "amusement"))  # awe above curiosity and amusement
assert all(x["sets"][s]["shift"][0] <= .5 * x["sets"]["depth"]["shift"][0] for c in CELL for e in ("awe", "awe_images", "awe_music") if e in D[c]["conditions"] for x in [D[c]["conditions"][e]] for s in ("intensifier", "large"))  # at most half as much
assert not any(w in NARR["depth"] for w in ("profound", "profoundly")) and all(D[c]["contrasts with materials"][f"awe_music - {e}_music"]["depth"][1] > 0 for c in "mh" for e in ("joy", "calm", "fear"))

with open(GEN / "numbers_vocabulary.tex", "w", encoding="utf-8") as h:  # only the numbers that the text calls
    used = {k for q in HERE.glob("*.tex") for k in re.findall(r"\\N\{(voc\.[^}]*)\}", q.read_text(encoding="utf-8"))}; assert used <= set(REG), sorted(used - set(REG))
    h.write("% Generated by scripts/06_vocabulary.py. Do not edit.\n"); [h.write(f"\\expandafter\\def\\csname num@{k}\\endcsname{{{REG[k]}}}\n") for k in sorted(used)]
json.dump(dict(sorted(REG.items())), open(GEN / "numbers_vocabulary.json", "w"), indent=0, ensure_ascii=False)

# ------------------------------------------------------------------ tables
WD = ("profound", "profoundly", "deep", "deeply", "awe")
out = ["\\begin{table}[!htbp]", "\\caption{Change in the Probability of the Words of Depth and of Their Opposites While the Models Reply}", "\\label{tab:voccontext}", "\\begin{threeparttable}", "\\footnotesize", "\\setlength{\\tabcolsep}{3.4pt}", "\\renewcommand{\\arraystretch}{0.94}", "\\begin{tabular}{@{}lllrrrrr@{}}", "\\toprule",
       " & \\multicolumn{2}{c}{Change in log probability} & \\multicolumn{5}{c}{Rank of the word} \\\\", "\\cmidrule(lr){2-3} \\cmidrule(l){4-8}", "Model and direction & Words of depth & Opposite pole & " + " & ".join(f"\\textit{{{w}}}" for w in WD) + " \\\\", "\\midrule"]
for c, (_, model, dose, conds) in CELL.items():
    out.append(f"\\multicolumn{{8}}{{@{{}}l}}{{\\textit{{{model}, strength {dose}}}}} \\\\")
    for cond, _, lab, kind in conds:
        a, b = interval(c, cond, "depth"), interval(c, cond, "shallow"); w = D[c]["conditions"][cond]["words"]
        out.append(f"\\quad {lab} & {f(a[0])} {ci(a[1:])} & {f(b[0])} {ci(b[1:])} & " + " & ".join("--" if kind == "control" else n(w[x]["rank"]) for x in WD) + " \\\\")
out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]",
        f"{{\\footnotesize \\textit{{Note.}} Change: change in the log probability of the words of a set when the direction is added, relative to the average word, averaged over the positions of the unsteered reply and over the 120 messages, with its 95\\% confidence interval; a change of 1 multiplies the probability by 2.7. Words of depth: \\textit{{deep}}, \\textit{{deeply}}, \\textit{{depth}}, \\textit{{profound}}, \\textit{{profoundly}}. Opposite pole: \\textit{{shallow}}, \\textit{{superficial}}. Rank: position of the word among the {n(D['q']['words'])} words ({n(D['s']['words'])} for SmolLM3-3B) in order of their change; no rank is given for the control directions, which changed from message to message. The directions of Qwen3-4B and SmolLM3-3B come from stories.}}",
        "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
(GEN / "tab_voc_context.tex").write_text("\n".join(out), encoding="utf-8")

out = ["\\begin{table}[!htbp]", "\\caption{The Ten Words Whose Probability Each Emotion Direction Raised Most}", "\\label{tab:voctop}", "\\begin{threeparttable}", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}", "\\begin{tabular}{@{}>{\\raggedright\\arraybackslash}p{.225\\textwidth}>{\\raggedright\\arraybackslash}p{.745\\textwidth}@{}}", "\\toprule", "Model and direction & First ten words \\\\", "\\midrule"]
for c in ("q", "s", "v", "m"):
    _, model, dose, conds = CELL[c]; out.append(f"\\multicolumn{{2}}{{@{{}}l}}{{\\textit{{{model}, strength {dose}}}}} \\\\")
    out += [f"\\quad {lab} & {', '.join(D[c]['conditions'][cond]['top40'][:10])} \\\\" for cond, _, lab, kind in conds if kind != "control"]
out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]", "{\\footnotesize \\textit{Note.} Words in order of the change in their probability when the direction is added while the model replies. The word lists are complete and unedited.}", "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
(GEN / "tab_voc_top.tex").write_text("\n".join(out), encoding="utf-8")


# ------------------------------------------------------------------ figures
num = lambda v: f"{v:g}".replace("-", "−")


def save(fig, name): fig.savefig(FIG / f"{name}.pdf", dpi=400); fig.savefig(FIG / f"{name}.png", dpi=220); plt.close(fig)


def fig_context():
    """Words of depth and opposite pole for every direction of the four models."""
    fig, axes = plt.subplots(2, 2, figsize=(7.1, 4.3), sharex=True)
    lo = min(interval(c, x[0], q)[1] for c in "qsvm" for x in CELL[c][3] for q in ("depth", "shallow")); hi = max(interval(c, x[0], "depth")[2] for c in "qsvm" for x in CELL[c][3])
    for ax, c in zip(axes.flat, "qsvm"):
        _, model, dose, conds = CELL[c]; ax.axvline(0, color=INK, lw=.7, zorder=1)
        for i, (cond, _, lab, kind) in enumerate(conds):
            col = {"awe": AWE, "ref": AWE, "other": OTH, "control": CTL}[kind]
            for q, mk, dy, ms in (("shallow", "s", .17, 4.2), ("depth", "o", -.17, 5.2)):
                v = interval(c, cond, q); ax.plot(v[1:], [i + dy] * 2, color=col, lw=1.4, solid_capstyle="round", zorder=3); ax.plot(v[0], i + dy, mk, ms=ms, mfc=col if q == "depth" else "white", mec=col, mew=1.1, zorder=4)
        ax.set_yticks(range(len(conds)), [x[2] for x in conds]); ax.set_ylim(5.55, -.6); ax.set_xlim(lo - .15, hi + .15); ax.spines["left"].set_visible(False); ax.grid(axis="x", color=GRID, lw=.6); ax.set_axisbelow(True); ax.tick_params(length=0, colors=INK)
        ax.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(1)); ax.xaxis.set_major_formatter(lambda v, _: num(round(v, 2))); ax.set_title(f"{model}", fontsize=8.6, fontweight="bold", loc="left", color=INK)
        for t, x in zip(ax.get_yticklabels(), conds):
            if x[3] == "awe": t.set_fontweight("bold"); t.set_color(AWE_TEXT)
    v = interval("q", "awe", "depth"); axes[0, 0].text(v[1] - .10, -.17, "words of depth", fontsize=7, color=AWE_TEXT, va="center", ha="right")
    v = interval("q", "awe", "shallow"); axes[0, 0].text(v[2] + .10, .19, "opposite pole", fontsize=7, color=AWE_TEXT, va="center")
    for ax in axes[1]: ax.set_xlabel("Change in log probability, relative to the average word", fontsize=7, color=MUT, labelpad=3)
    fig.subplots_adjust(left=.165, right=.99, top=.945, bottom=.095, wspace=.38, hspace=.24); save(fig, "fig_vocabulary")


def fig_words():
    """Every word on the two awe directions of Qwen3-VL-4B, in the direct reading."""
    Z = np.load(RES / "lens_images.npz"); w = Z["words"].tolist(); at = {x: i for i, x in enumerate(w)}; X, Y = Z["awe_text"], Z["awe_images"]; halo = [pe.withStroke(linewidth=2.2, foreground="white")]
    KEY = {"awe": (4.75, 4.20, "left"), "profoundly": (4.75, 3.70, "left"), "profound": (4.75, 2.45, "left"), "deeply": (4.75, 1.95, "left"), "deep": (1.45, 3.18, "right"), "depth": (.20, 2.30, "right"), "shallow": (-.85, 1.62, "right"), "superficial": (2.75, .80, "left")}
    CTX = {"breathtaking": "right", "crater": "right", "vast": "right", "immense": "left", "truly": "left", "instinct": "left", "emotion": "left", "adjacent": "right", "nicely": "right"}
    fig, ax = plt.subplots(figsize=(5.0, 3.9)); ax.axhline(0, color=GRID, lw=.6, zorder=0); ax.axvline(0, color=GRID, lw=.6, zorder=0); ax.scatter(X, Y, s=1.7, c="#c9c9c9", lw=0, zorder=1, rasterized=True)
    for x, ha in CTX.items(): i = at[x]; ax.plot(X[i], Y[i], "o", ms=2.6, color=MUT, zorder=3); ax.text(X[i] + (.16 if ha == "left" else -.16), Y[i], x, fontsize=7.2, color=MUT, ha=ha, va="center", fontstyle="italic", zorder=4, path_effects=halo)
    for x, (lx, ly, ha) in KEY.items():
        i = at[x]; opp = x in ("shallow", "superficial"); col = INK if opp else AWE; ax.plot([X[i], lx + (-.10 if ha == "left" else .10)], [Y[i], ly], color=col, lw=.6, zorder=3)
        ax.plot(X[i], Y[i], "s" if opp else "o", ms=4.0 if opp else 4.6, mfc="white" if opp else AWE, mec=INK if opp else "white", mew=.9 if opp else .5, zorder=5); ax.text(lx, ly, x, fontsize=8.2, color=INK if opp else AWE_TEXT, ha=ha, va="center", fontstyle="italic", fontweight="normal" if opp else "bold", zorder=6, path_effects=halo)
    ax.set_xlabel("Score on the awe direction from stories (SD)", fontsize=7.6, color=MUT); ax.set_ylabel("Score on the awe direction from images (SD)", fontsize=7.6, color=MUT); ax.set_xlim(-6, 7.7); ax.set_ylim(-4.4, 6.1); ax.set_xticks(range(-4, 7, 2)); ax.set_yticks(range(-4, 7, 2)); ax.tick_params(length=0)
    for a in (ax.xaxis, ax.yaxis): a.set_major_formatter(lambda v, _: num(round(v)))
    fig.subplots_adjust(left=.10, right=.99, top=.985, bottom=.115); save(fig, "fig_vocabulary_words")


fig_context(); fig_words(); print(len(REG), "numbers; tables and figures written")
