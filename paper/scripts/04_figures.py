"""Figures 2–5 and S1, drawn from analysis/*.csv. Figure 1 is typeset by build.sh.
Usage, from the paper's folder, after 03_numbers.py:  python3 -B scripts/04_figures.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from figure_colors import AWE, AWE_TEXT, LOW_DOSE, LOW_DOSE_LABEL

HERE = Path(__file__).resolve().parents[1]
AN, FIG = HERE / "analysis", HERE / "figures"
OTH, CTL, INK, MUT, GRID = "#6f6f6f", "#b3b3b3", "#1c1c1c", "#6a6a6a", "#e3e3e3"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial"], "font.size": 8, "axes.linewidth": .6, "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False})
M = pd.read_csv(AN / "mixed_main.csv", dtype={"study": str})
CELL = {("1", "qwen3_4b", 0.375): "q", ("1", "smollm3_3b", 0.2): "s", ("2", "qwen3vl_4b", 0.25): "v", ("3", "qwen25omni_3b", 0.25): "m", ("3", "qwen25omni_3b", 0.375): "h"}
M["cell"] = [CELL[k] for k in zip(M.study, M.model, M.dose)]
RAT = [("depth", "Depth"), ("principles", "Principles"), ("differentiation", "Differentiation"), ("integration", "Integration")]
get = lambda c, q, a, b="none": M[(M.cell == c) & (M.rating == q) & (M.a == a) & (M.b == b)].iloc[0]
num = lambda v: f"{v:g}".replace("-", "−")


def point(ax, r, y, color, marker="o", face=None, ms=5.2, lw=1.5, z=3):
    ax.plot([r.ci_low, r.ci_high], [y, y], color=color, lw=lw, solid_capstyle="round", zorder=z)
    ax.plot(r.estimate, y, marker, ms=ms, mfc=face or color, mec=color, mew=1.1, zorder=z + 1)


def base(ax, xlim, n, ticks=None):
    ax.axvline(0, color=INK, lw=.7, zorder=1)
    ax.set_xlim(*xlim); ax.set_ylim(n - .45, -.55)
    ax.grid(axis="x", color=GRID, lw=.6); ax.set_axisbelow(True)
    ax.tick_params(length=0, colors=INK)
    if ticks is not None: ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(lambda v, _: num(round(v, 2)))


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf"); fig.savefig(FIG / f"{name}.png", dpi=220); plt.close(fig)


# ------------------------------------------------------------------ 2-4. the three studies
def panels(cells, conds, xlims, height, name, rows=None, legend=None, offs=None):
    """cells: list of rows; each row = list of (cell, marker style); conds: [(condition, label, kind)]."""
    fig, axes = plt.subplots(len(cells), 4, figsize=(7.1, height), squeeze=False, sharey=True)
    for i, row in enumerate(cells):
        for j, (q, lab) in enumerate(RAT):
            ax = axes[i, j]; base(ax, xlims[j] if isinstance(xlims[0], tuple) else xlims, len(conds))
            for k, (c, _, kind) in enumerate(conds):
                for m, (cell, style) in enumerate(row):
                    dy = 0 if len(row) == 1 else (-.17, .17)[m]; r = get(cell, q, c)
                    col = {"awe": AWE, "other": OTH, "control": CTL, "ref": AWE}[kind]
                    if style == "light": col = {"awe": LOW_DOSE, "other": "#b9b9b9", "control": "#d2d2d2", "ref": LOW_DOSE}[kind]
                    if len(row) == 2 and kind == "control": col = "#b9b9b9" if style == "light" else OTH
                    point(ax, r, k + dy, col, marker="D" if kind == "ref" else "o", face="white" if kind in ("control", "ref") else None, ms=4.6 if kind == "ref" else 5.2)
            if i == 0: ax.set_title(lab, fontsize=8.6, fontweight="bold", loc="left", x=0, color=INK)
            if i == len(cells) - 1: ax.set_xlabel("vs. no steering", fontsize=7, color=MUT, labelpad=2)
            ax.set_yticks(range(len(conds)), [l for _, l, _ in conds])
            for t, (_, _, kind) in zip(ax.get_yticklabels(), conds):
                if kind == "awe": t.set_fontweight("bold"); t.set_color(AWE_TEXT)
        if rows: axes[i, 0].annotate(rows[i], xy=(0, 1), xycoords="axes fraction", xytext=(-76, 13), textcoords="offset points", fontsize=8.6, fontweight="bold", color=INK, annotation_clip=False)
    if legend: legend(fig, axes)
    fig.subplots_adjust(left=.155, right=.99, top=1 - .30 / height if len(cells) == 1 else .915, bottom=.36 / height, wspace=.12, hspace=.42)
    save(fig, name)


def fig_study1():
    conds = [("awe", "Awe", "awe"), ("joy", "Joy", "other"), ("amusement", "Amusement", "other"), ("curiosity", "Curiosity", "other"), ("signflip", "Sign-flipped awe", "control"), ("random", "Random direction", "control")]
    panels([[("q", "full")], [("s", "full")]], conds, (-.45, 1.85), 3.95, "fig_study1", rows=["Qwen3-4B", "SmolLM3-3B"])


def fig_study2():
    conds = [("awe", "Awe (images)", "awe"), ("amusement", "Amusement (images)", "other"), ("permuted", "Permuted direction", "control"), ("narrative_awe", "Awe (stories)", "ref")]
    panels([[("v", "full")]], conds, (-.45, .95), 2.05, "fig_study2")


def fig_study3():
    conds = [("awe", "Awe (music)", "awe"), ("fear", "Fear (music)", "other"), ("joy", "Joy (music)", "other"), ("calm", "Calm (music)", "other"), ("random_clips", "Random clips", "control"), ("narrative_awe", "Awe (stories)", "ref")]
    def leg(fig, axes):
        axes[0, 0].text(.34, -.19, "strength 0.25", fontsize=7, color=LOW_DOSE_LABEL, va="center")
        axes[0, 0].text(.42, .17, "strength 0.375", fontsize=7, color=AWE_TEXT, va="center")
    panels([[("m", "light"), ("h", "full")]], conds, (-1.1, 1.45), 2.75, "fig_study3", legend=leg)


# ------------------------------------------------------------------ 5. across the studies
def fig_across():
    fig = plt.figure(figsize=(7.1, 3.15)); axA = fig.add_axes([.165, .13, .40, .74]); axB = fig.add_axes([.70, .13, .285, .74])
    rows = [("Stories", [("Awe", [("q", "awe"), ("s", "awe")]), ("Joy", [("q", "joy"), ("s", "joy")]), ("Amusement", [("q", "amusement"), ("s", "amusement")]), ("Curiosity", [("q", "curiosity"), ("s", "curiosity")])]),
            ("Images", [("Awe", [("v", "awe")]), ("Amusement", [("v", "amusement")])]),
            ("Music", [("Awe", [("m", "awe")]), ("Fear", [("m", "fear")]), ("Joy", [("m", "joy")]), ("Calm", [("m", "calm")])])]
    y, yt, yl, heads = 0, [], [], []
    for src, items in rows:
        heads.append((src, y - .15)); y += .0
        for lab, cells in items:
            for m, (c, e) in enumerate(cells):
                dy = 0 if len(cells) == 1 else (-.17, .17)[m]
                r = get(c, "depth", e); col = AWE if e == "awe" else OTH
                point(axA, r, y + dy, col, marker=dict(q="o", s="s", v="^", m="D")[c], ms=dict(q=5.2, s=4.6, v=5.4, m=4.4)[c])
            yt.append(y); yl.append(lab); y += 1
        y += .55
    axA.axvline(0, color=INK, lw=.7, zorder=1); axA.set_ylim(y - .9, -.6); axA.set_xlim(-.5, 1.75); axA.grid(axis="x", color=GRID, lw=.6); axA.set_axisbelow(True); axA.tick_params(length=0)
    axA.set_yticks(yt, yl); axA.xaxis.set_major_formatter(lambda v, _: num(round(v, 2)))
    for t in axA.get_yticklabels():
        if t.get_text() == "Awe": t.set_fontweight("bold"); t.set_color(AWE_TEXT)
    for s, yy in heads: axA.text(-1.33, yy + .15, s, fontsize=8.6, fontweight="bold", va="center", color=INK, clip_on=False)
    axA.set_title("a  Rated depth, by emotion and source", loc="left", fontsize=8.8, fontweight="bold", x=-.41, y=1.03); axA.set_xlabel("Difference in depth from no steering", fontsize=7.4, color=MUT)
    # panel b
    base(axB, (-.35, 1.85), 4)
    mk = {"q": ("o", "Qwen3-4B (stories)"), "s": ("s", "SmolLM3-3B (stories)"), "v": ("^", "Qwen3-VL-4B (images)"), "m": ("D", "Qwen2.5-Omni-3B (music)")}
    order = ["principles", "depth", "integration", "differentiation"]
    for k, q in enumerate(order):
        for m, (c, (s, _)) in enumerate(mk.items()):
            r = get(c, q, "awe"); col = AWE if q != "differentiation" else CTL
            point(axB, r, k + (m - 1.5) * .19, col, marker=s, ms=4.6, lw=1.2)
    axB.set_yticks(range(4), [q.capitalize() for q in order]); axB.set_xlabel("Awe minus no steering", fontsize=7.4, color=MUT)
    axB.set_title("b  What awe changes", loc="left", fontsize=8.8, fontweight="bold", x=-.36, y=1.03)
    for m, (c, (_, l)) in enumerate(mk.items()):                       # the models are named beside the first group
        r = get(c, "principles", "awe"); left = c in "qs"
        axB.text(r.ci_low - .05 if left else r.ci_high + .06, (m - 1.5) * .19, l, fontsize=6.6, color=INK, ha="right" if left else "left", va="center")
    save(fig, "fig_across")


# ------------------------------------------------------------------ S1. single raters
def fig_raters():
    F = pd.read_csv(AN / "families_and_raters.csv"); F = F[(F.kind == "rater") & (F.a == "awe") & (F.b == "none")]
    order = ["haiku", "sonnet", "opus", "luna", "terra", "sol", "carbon", "hydrogen", "argon", "neon", "helium"]
    cells = [("q", "Qwen3-4B (stories)"), ("s", "SmolLM3-3B (stories)"), ("v", "Qwen3-VL-4B (images)"), ("m", "Qwen2.5-Omni-3B (music)")]
    fig, axes = plt.subplots(4, 4, figsize=(7.1, 7.6), sharex="col", sharey="row")
    for i, (c, lab) in enumerate(cells):
        rs = [r for r in order if len(F[(F.cell == c) & (F.who == r)])]
        for j, (q, ql) in enumerate(RAT):
            ax = axes[i, j]; base(ax, (-.6, 2.5), len(rs))
            for k, r in enumerate(rs):
                x = F[(F.cell == c) & (F.rating == q) & (F.who == r)].iloc[0]
                mk = "o" if r in order[:3] else "s" if r in order[3:6] else "^"
                point(ax, x, k, AWE if x.estimate > 0 else OTH, marker=mk, ms=4.4, lw=1.2)
            ax.set_yticks(range(len(rs)), [r.capitalize() for r in rs], fontsize=8)
            if i == 0: ax.set_title(ql, fontsize=8.6, fontweight="bold", loc="left", x=0)
            if i == 3: ax.set_xlabel("Awe minus no steering", fontsize=7, color=MUT, labelpad=2)
        axes[i, 0].annotate(lab, xy=(0, 1), xycoords="axes fraction", xytext=(-46, 20 if i == 0 else 5), textcoords="offset points", fontsize=7.8, fontweight="bold", color=INK, annotation_clip=False)
    fig.subplots_adjust(left=.095, right=.99, top=.935, bottom=.055, wspace=.1, hspace=.22)
    save(fig, "fig_raters")


for g in (fig_study1, fig_study2, fig_study3, fig_across, fig_raters): g()
print("figures written")
