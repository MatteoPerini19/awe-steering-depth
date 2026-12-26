"""The figures of the manuscript and of the Supplementary Materials, drawn from generated/fig_*.csv (written by make_numbers.py
from the analysis files).

Usage (from the paper's folder, after make_numbers.py):  python -B scripts/make_figures.py
Writes figures/fig_contrasts.pdf and figures/fig_by_rater.pdf (the article), figures/fig_poetic.pdf and figures/fig_abstraction.pdf
(Supplementary Materials), and .png copies for a quick look.
Identity is carried by marker shape and fill, not by colour, so the figures read in greyscale.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
GEN, FIG = HERE / "generated", HERE / "figures"
FIG.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"], "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "pdf.fonttype": 42})
INK, GRID = "#1a1a1a", "#d9d9d9"
MINUS = "−"
CONTRASTS = [("awe-base", f"Awe {MINUS} no steering"), ("awe-joy", f"Awe {MINUS} joy"), ("awe-amu", f"Awe {MINUS} amusement"),
             ("awe-cur", f"Awe {MINUS} curiosity"), ("awe-ran", f"Awe {MINUS} random direction"), ("joy-base", f"Joy {MINUS} no steering"),
             ("amu-base", f"Amusement {MINUS} no steering"), ("cur-base", f"Curiosity {MINUS} no steering"),
             ("ran-base", f"Random direction {MINUS} no steering")]
MODELS = [("qwen3_4b", "Qwen3-4B"), ("smollm3_3b", "SmolLM3-3B")]


def fig_contrasts():
    d = pd.read_csv(GEN / "fig_contrasts.csv")
    assert len(d) == 36
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3.6), sharey=True, sharex=True)
    for ax, (llm, name) in zip(axes, MODELS):
        ax.axvline(0, color=INK, lw=0.6)
        for i, (cid, lab) in enumerate(CONTRASTS):
            y = len(CONTRASTS) - 1 - i
            for o, dy, mk, fc, lab_o in (("depth", 0.17, "o", INK, "Depth (primary outcome)"), ("r1", -0.17, "s", "white", "Rating without definition")):
                r = d[(d.llm == llm) & (d.outcome == o) & (d.contrast == cid)].iloc[0]
                ax.plot([r.ci_low, r.ci_high], [y + dy, y + dy], color=INK, lw=1.0, solid_capstyle="butt", zorder=2)
                ax.plot(r.estimate, y + dy, marker=mk, ms=5, mfc=fc, mec=INK, mew=0.9, ls="none", zorder=3, label=lab_o if i == 0 else None)
        ax.axhline(len(CONTRASTS) - 2.5, color=GRID, lw=0.6, ls=(0, (3, 3)))
        ax.set_title(name, fontsize=9, loc="left")
        ax.set_xlabel("Difference in rating points (1–7 scale)")
        ax.set_yticks(range(len(CONTRASTS)))
        ax.set_yticklabels([lab for _, lab in CONTRASTS][::-1])
        ax.tick_params(axis="y", length=0)
        ax.xaxis.grid(True, color=GRID, lw=0.5)
        ax.set_axisbelow(True)
        ax.set_xlim(-0.4, 1.8)
    for t in axes[0].get_yticklabels()[-2:]:
        t.set_fontweight("bold")
    axes[1].legend(loc="lower right", frameon=False, fontsize=8, handletextpad=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "fig_contrasts.pdf")
    fig.savefig(FIG / "fig_contrasts.png", dpi=200)
    plt.close(fig)


def fig_by_rater():
    d = pd.read_csv(GEN / "fig_by_rater.csv")
    d = d[d.outcome == "depth"]
    p = pd.read_csv(GEN / "fig_panel.csv")
    assert len(d) == 36 and len(p) == 4
    # within a family, from the smallest and cheapest model to the largest
    raters = [("haiku", "Haiku"), ("sonnet", "Sonnet"), ("opus", "Opus"), ("luna", "Luna"), ("terra", "Terra"), ("sol", "Sol"),
              ("hydrogen", "Hydrogen"), ("argon", "Argon"), ("carbon", "Carbon")]
    mk = {"Anthropic": ("o", INK), "OpenAI": ("s", "white"), "Google": ("^", "#8c8c8c")}
    fig, axes = plt.subplots(2, 2, figsize=(6.5, 5.4), sharey=True, sharex="col")
    for i, (name, m) in enumerate((("Qwen3-4B", "q"), ("SmolLM3-3B", "s"))):
        for j, (cid, clab) in enumerate((("awe-base", f"Awe {MINUS} no steering"), ("awe-joy", f"Awe {MINUS} joy"))):
            ax = axes[i, j]
            pr = p[(p.m == m) & (p.contrast == cid)].iloc[0]
            ax.axvspan(pr.ci_low, pr.ci_high, color="#e6e6e6", lw=0, zorder=0)
            ax.axvline(pr.estimate, color="#666666", lw=0.9, ls=(0, (4, 2)), zorder=1)
            ax.axvline(0, color=INK, lw=0.6)
            seen = set()
            for k, (rid, rlab) in enumerate(raters):
                y = len(raters) - 1 - k - (k // 3) * 0.6
                r = d[(d.model == name) & (d.rater == rid) & (d.contrast == cid)].iloc[0]
                m_, fc = mk[r.family]
                ax.plot([r.ci_low, r.ci_high], [y, y], color=INK, lw=1.0, solid_capstyle="butt", zorder=2)
                ax.plot(r.mean_diff, y, marker=m_, ms=5.5, mfc=fc, mec=INK, mew=0.9, ls="none", zorder=3,
                        label=f"{r.family} raters" if r.family not in seen else None)
                seen.add(r.family)
            ax.set_yticks([len(raters) - 1 - k - (k // 3) * 0.6 for k in range(len(raters))])
            ax.set_yticklabels([lab for _, lab in raters])
            ax.tick_params(axis="y", length=0)
            ax.xaxis.grid(True, color=GRID, lw=0.5)
            ax.set_axisbelow(True)
            ax.set_title(f"{name}: {clab.lower() if False else clab}", fontsize=9, loc="left")
            ax.set_xlim((-0.1, 1.75) if cid == "awe-base" else (-0.1, 0.9))
            if i == 1:
                ax.set_xlabel("Mean paired difference in depth (rating points)")
    axes[0, 1].legend(loc="best", frameon=False, fontsize=8, handletextpad=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "fig_by_rater.pdf")
    fig.savefig(FIG / "fig_by_rater.png", dpi=200)
    plt.close(fig)


def fig_poetic():
    """Figure S1: the seven conditions in the plane of poetic style and depth, with the line through the six conditions other than
    awe, and the probes of known depth (each content in six styles; arrows from the plain to the awe style)."""
    c = pd.read_csv(GEN / "fig_poet_conditions.csv")
    ln = pd.read_csv(GEN / "fig_poet_line.csv")
    pr = pd.read_csv(GEN / "fig_poet_probes.csv")
    assert len(c) == 14 and len(ln) == 2 and len(pr) == 12
    GRAY = "#8c8c8c"
    # labels placed by hand: (x, y, horizontal alignment); the three conditions close to no steering share one label
    LAB = {"qwen3_4b": {"awe": (3.40, 3.98, "right"), "joy": (3.40, 3.47, "left"), "amusement": (2.58, 3.22, "left"),
                        "curiosity": (1.56, 3.27, "center"), "cluster": (1.62, 2.80, "left")},
           "smollm3_3b": {"awe": (2.52, 3.95, "right"), "joy": (2.20, 3.33, "left"), "amusement": (1.86, 2.95, "left"),
                          "curiosity": (1.24, 3.22, "left"), "cluster": (1.27, 2.62, "left")}}
    NAME = {"awe": "Awe", "joy": "Joy", "amusement": "Amusement", "curiosity": "Curiosity",
            "cluster": "No steering, random, sign-flipped"}
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3.6), sharey=True, sharex=True)
    for ax, (llm, name) in zip(axes, MODELS):
        for cont, ty in (("deep", 5.62), ("shallow", 1.76)):
            p = pr[pr.content == cont]
            ax.plot(p.poetic_style, p.depth, ls="none", marker="s", ms=3.2, mfc="white", mec=GRAY, mew=0.7, zorder=2)
            a = p[p["style"] == "plain"].iloc[0]
            b = p[p["style"] == "awe"].iloc[0]
            ax.annotate("", xy=(b.poetic_style, b.depth), xytext=(a.poetic_style, a.depth), zorder=2,
                        arrowprops=dict(arrowstyle="-|>", color=GRAY, lw=0.8, shrinkA=3, shrinkB=3, mutation_scale=7))
            ax.text(3.35, ty, f"Probes, {cont} content: plain to awe style", fontsize=7, color="#4d4d4d", ha="center",
                    va="bottom" if cont == "deep" else "top")
        l = ln[ln.llm == llm].iloc[0]
        ax.plot([l.x_min, l.awe_x], [l.intercept + l.slope * l.x_min, l.awe_predicted], color=INK, lw=0.8, ls=(0, (4, 2)), zorder=3)
        ax.plot([l.awe_x, l.awe_x], [l.awe_predicted, l.awe_y], color=INK, lw=0.9, zorder=3)
        ax.text(l.awe_x + 0.10, (l.awe_predicted + l.awe_y) / 2, f"+{l.awe_above_line:.2f}", fontsize=7.5, color=INK, va="center")
        for _, r in c[c.llm == llm].iterrows():
            fc = INK if r.condition == "awe" else (GRAY if r.condition == "joy" else "white")
            ax.plot(r.poetic_style, r.depth, marker="o", ms=5.5, mfc=fc, mec=INK, mew=0.9, ls="none", zorder=4)
        for k, (x, y, ha) in LAB[llm].items():
            ax.text(x, y, NAME[k], fontsize=7.5, color=INK, ha=ha, va="center")
        ax.set_title(name, fontsize=9, loc="left")
        ax.set_xlabel("Poetic style (1–7 scale)")
        ax.set_xlim(0.8, 6.0)
        ax.set_ylim(1.5, 5.9)
        ax.set_xticks(range(1, 7))
        ax.set_yticks(range(2, 6))
        ax.grid(True, color=GRID, lw=0.5)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Depth (1–7 scale)")
    fig.tight_layout()
    fig.savefig(FIG / "fig_poetic.pdf")
    fig.savefig(FIG / "fig_poetic.png", dpi=200)
    plt.close(fig)


def fig_abstraction():
    """Figure S2: the seven conditions in the plane of intangible content and depth, with the line through the six conditions other
    than awe."""
    c = pd.read_csv(GEN / "fig_abs_conditions.csv")
    ln = pd.read_csv(GEN / "fig_abs_line.csv")
    assert len(c) == 14 and len(ln) == 2
    GRAY = "#8c8c8c"
    # labels placed by hand: (x, y, horizontal alignment); the three conditions close to no steering share one label
    LAB = {"qwen3_4b": {"awe": (5.82, 3.87, "right"), "joy": (5.96, 3.53, "left"), "amusement": (5.25, 3.30, "left"),
                        "curiosity": (4.84, 3.20, "right"), "cluster": (4.80, 2.86, "left")},
           "smollm3_3b": {"awe": (5.52, 3.84, "right"), "joy": (5.33, 3.38, "left"), "amusement": (4.82, 3.13, "right"),
                          "curiosity": (5.05, 3.05, "left"), "cluster": (4.52, 2.76, "left")}}
    NAME = {"awe": "Awe", "joy": "Joy", "amusement": "Amusement", "curiosity": "Curiosity",
            "cluster": "No steering, random,\nsign-flipped"}
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3.4), sharey=True, sharex=True)
    for ax, (llm, name) in zip(axes, MODELS):
        l = ln[ln.llm == llm].iloc[0]
        ax.plot([l.x_min, l.x_max], [l.intercept + l.slope * l.x_min, l.intercept + l.slope * l.x_max], color=INK, lw=0.8, ls=(0, (4, 2)), zorder=3)
        ax.plot([l.awe_x, l.awe_x], [l.awe_predicted, l.awe_y], color=INK, lw=0.9, zorder=3)
        ax.text(l.awe_x + 0.05, (l.awe_predicted + l.awe_y) / 2 + 0.03, f"+{l.awe_above_line:.2f}", fontsize=7.5, color=INK, va="center")
        for _, r in c[c.llm == llm].iterrows():
            fc = INK if r.condition == "awe" else (GRAY if r.condition == "joy" else "white")
            ax.plot(r.intangible_content, r.depth, marker="o", ms=5.5, mfc=fc, mec=INK, mew=0.9, ls="none", zorder=4)
        for k, (x, y, ha) in LAB[llm].items():
            ax.text(x, y, NAME[k], fontsize=7.5, color=INK, ha=ha, va="center")
        ax.set_title(name, fontsize=9, loc="left")
        ax.set_xlabel("Intangible content (1–7 scale)")
        ax.set_xlim(4.2, 6.3)
        ax.set_ylim(2.6, 4.05)
        ax.set_xticks([4.5, 5.0, 5.5, 6.0])
        ax.set_yticks([3.0, 3.5, 4.0])
        ax.grid(True, color=GRID, lw=0.5)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Depth (1–7 scale)")
    fig.tight_layout()
    fig.savefig(FIG / "fig_abstraction.pdf")
    fig.savefig(FIG / "fig_abstraction.png", dpi=200)
    plt.close(fig)


fig_contrasts()
fig_by_rater()
fig_poetic()
fig_abstraction()
print("figures written")
