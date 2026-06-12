"""
Fig. 11 — Two separate graphs
  Graph 1: S1 metrics + Expert S1 correctness
  Graph 2: S2 metrics + Expert S2 appropriateness
Each uses dual y-axis: left = %, right = 0-1 scale (Mean Sim / Macro F1)
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import os

_HERE = os.path.dirname(os.path.abspath(__file__))

INS_COLOR    = "#4E79A7"   # steel blue  — ColorBrewer / Tableau
BANK_COLOR   = "#C0623B"   # rust orange — ColorBrewer / Tableau
EXPERT_COLOR = "#59A14F"   # muted green — ColorBrewer / Tableau
BAR_W = 0.28
CAP   = 4

plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 9,
    "axes.titlesize": 10, "axes.titleweight": "bold",
    "axes.spines.top": False,
})

def label(ax, bar, fmt, color="white", ylim_max=110, threshold_pct=0.07, yerr=0):
    h = bar.get_height()
    inside = h > ylim_max * threshold_pct and yerr <= ylim_max * 0.03
    if inside:
        y, va, col = h - ylim_max * 0.03, "top", color
    else:
        y, va, col = h + yerr + ylim_max * 0.01, "bottom", "black"
    ax.text(bar.get_x() + bar.get_width()/2, y, f"{h:{fmt}}",
            ha="center", va=va, fontsize=7.5, color=col, fontweight="bold")

def make_graph(fname,
               pct_groups, pct_ins, pct_ins_sd, pct_bank, pct_bank_sd,
               unit_label, unit_ins, unit_ins_sd, unit_bank, unit_bank_sd,
               expert_label, expert_val, caption):

    # x positions: pct groups spaced at 0, 1.1, 2.2 ... then unit group, then expert
    n_pct = len(pct_groups)
    x_pct   = np.arange(n_pct) * 1.15          # e.g. 0, 1.15
    x_unit  = x_pct[-1] + 1.25                  # unit group after pct groups
    x_exp   = x_unit + 1.25                     # expert group last

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax2 = ax.twinx()

    # ── % bars (left axis) ────────────────────────────────────────────────────
    for i, (ins, ins_sd, bank, bank_sd) in enumerate(
            zip(pct_ins, pct_ins_sd, pct_bank, pct_bank_sd)):
        b1 = ax.bar(x_pct[i] - BAR_W/2, ins,  BAR_W, color=INS_COLOR,  zorder=3)
        b2 = ax.bar(x_pct[i] + BAR_W/2, bank, BAR_W, color=BANK_COLOR, zorder=3)
        ax.errorbar(x_pct[i] - BAR_W/2, ins,  yerr=ins_sd,  fmt="none",
                    color="black", capsize=CAP, lw=1.2, zorder=4)
        ax.errorbar(x_pct[i] + BAR_W/2, bank, yerr=bank_sd, fmt="none",
                    color="black", capsize=CAP, lw=1.2, zorder=4)
        label(ax, b1[0], ".1f", "white", 110, yerr=ins_sd)
        label(ax, b2[0], ".1f", "white", 110, yerr=bank_sd)

    # ── Expert bar (left axis, single bar) ────────────────────────────────────
    eb = ax.bar(x_exp, expert_val, BAR_W * 1.1, color=EXPERT_COLOR, zorder=3)
    label(ax, eb[0], ".1f", "white", 110)

    # ── 0-1 bars (right axis) ─────────────────────────────────────────────────
    u1 = ax2.bar(x_unit - BAR_W/2, unit_ins,  BAR_W, color=INS_COLOR,
                 alpha=0.75, zorder=3, hatch="//")
    u2 = ax2.bar(x_unit + BAR_W/2, unit_bank, BAR_W, color=BANK_COLOR,
                 alpha=0.75, zorder=3, hatch="//")
    ax2.errorbar(x_unit - BAR_W/2, unit_ins,  yerr=unit_ins_sd,  fmt="none",
                 color="black", capsize=CAP, lw=1.2, zorder=4)
    ax2.errorbar(x_unit + BAR_W/2, unit_bank, yerr=unit_bank_sd, fmt="none",
                 color="black", capsize=CAP, lw=1.2, zorder=4)
    # labels on right-axis bars — placed above error bar cap
    for bar, sd in [(u1, unit_ins_sd), (u2, unit_bank_sd)]:
        for b in bar:
            ax2.text(b.get_x() + b.get_width()/2, b.get_height() + sd + 0.015,
                     f"{b.get_height():.3f}", ha="center", va="bottom",
                     fontsize=7.5, color="black")

    # ── Axes formatting ───────────────────────────────────────────────────────
    all_x = list(x_pct) + [x_unit, x_exp]
    all_labels = pct_groups + [unit_label, expert_label]
    ax.set_xticks(all_x); ax.set_xticklabels(all_labels, fontsize=8.5)
    ax.set_ylabel("Score (%)", fontsize=9); ax.set_ylim(0, 110)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.set_ylabel("Score (0 - 1)  [hatched bars]", fontsize=9); ax2.set_ylim(0, 0.65)
    ax2.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    ax.spines["top"].set_visible(False)
    ax2.spines["top"].set_visible(False)
    ax.yaxis.grid(True, linestyle="--", alpha=0.45, zorder=0)
    ax.set_axisbelow(True)

    # ── Dividers between groups ───────────────────────────────────────────────
    for xd in [(x_pct[-1] + x_unit)/2, (x_unit + x_exp)/2]:
        ax.axvline(xd, color="#cccccc", lw=0.8, ls="--", zorder=1)

    # ── Legend ────────────────────────────────────────────────────────────────
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor=INS_COLOR,    label="Insurance — Synthetic (59 apps)"),
        Patch(facecolor=BANK_COLOR,   label="Banking — BIAN V9.1 (40 apps)"),
        Patch(facecolor=EXPERT_COLOR, label="Expert Evaluation"),
        Patch(facecolor="grey", alpha=0.6, hatch="//", label="0–1 scale (right axis)"),
    ]
    ax.legend(handles=legend_elements, loc="upper right", fontsize=8,
              framealpha=0.9, ncol=2)

    # Caption
    fig.text(0.5, -0.04, caption, ha="center", va="top",
             fontsize=9.5, style="italic", wrap=True)

    plt.tight_layout()
    plt.savefig(fname.replace(".png","") + ".pdf", bbox_inches="tight", dpi=300)
    plt.savefig(fname.replace(".png","") + ".png", bbox_inches="tight", dpi=300)
    plt.close()
    print(f"Saved {fname}")

# ── Graph 1: System 1 ─────────────────────────────────────────────────────────
make_graph(
    fname=os.path.join(_HERE, "fig11a_s1.png"),
    pct_groups=["S1 Task\nCompletion", "S1 Semantic\nMatch (%)"],
    pct_ins=[99.4, 11.9], pct_ins_sd=[0.8, 5.0],
    pct_bank=[98.3, 16.8], pct_bank_sd=[2.4, 6.4],
    unit_label="S1 Mean\nSimilarity*",
    unit_ins=0.371, unit_ins_sd=0.025,
    unit_bank=0.453, unit_bank_sd=0.021,
    expert_label="Expert S1\nCorrectness",
    expert_val=84.3,
    caption=(
        "S1 results across 3 independent runs (mean ± population SD). "
        "Expert correctness = senior author review of capability assignment quality. "
        "* Mean Similarity on 0 - 1 scale (right axis, hatched bars)."
    )
)

# ── Graph 2: System 2 ─────────────────────────────────────────────────────────
make_graph(
    fname=os.path.join(_HERE, "fig11b_s2.png"),
    pct_groups=["S2 Task\nCompletion", "S2 Rec\nAccuracy (%)"],
    pct_ins=[99.4, 50.0], pct_ins_sd=[0.8, 1.8],
    pct_bank=[98.3, 39.0], pct_bank_sd=[2.4, 1.1],
    unit_label="S2 Macro\nF1*",
    unit_ins=0.428, unit_ins_sd=0.016,
    unit_bank=0.186, unit_bank_sd=0.001,
    expert_label="Expert S2\nAppropriateness",
    expert_val=90.0,
    caption=(
        "S2 results across 3 independent runs (mean ± population SD). "
        "Expert appropriateness = senior author review of TIME recommendation quality. "
        "* Macro F1 on 0 - 1 scale (right axis, hatched bars)."
    )
)