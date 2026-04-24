"""Plotting helpers."""
from __future__ import annotations
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .simulate import SCHEMES

_MARKERS = {"CR-RSMA v2 (proposed)": "o", "CR-NOMA": "s",
            "CR-OMA": "^", "Equal-Power RSMA": "D"}
_COLORS  = {"CR-RSMA v2 (proposed)": "#D62728", "CR-NOMA": "#1F77B4",
            "CR-OMA": "#2CA02C", "Equal-Power RSMA": "#9467BD"}


def _style(ax, title, xlabel, ylabel):
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, alpha=0.3, linestyle="--")
    ax.legend(fontsize=9, loc="best")


def plot_sweep(x_values, x_label, results, metric_key, y_label, title, save_path):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for s in SCHEMES:
        ax.plot(x_values, results[s][metric_key],
                marker=_MARKERS[s], color=_COLORS[s],
                linewidth=2, markersize=7, label=s)
    _style(ax, title, x_label, y_label)
    fig.tight_layout()
    fig.savefig(save_path, dpi=140)
    plt.close(fig)
    print(f"  -> saved {save_path}")


def plot_pu_guarantee(x_values, x_label, results, title, save_path):
    """Dual-axis: min SU MOS (proposed) + PU rate guarantee (proposed)."""
    fig, ax1 = plt.subplots(figsize=(7, 4.5))
    color_mos = _COLORS["CR-RSMA v2 (proposed)"]
    color_pu  = "#FF7F0E"

    ax1.plot(x_values, results["CR-RSMA v2 (proposed)"]["min_mos"],
             marker="o", color=color_mos, linewidth=2, markersize=7,
             label="Min SU MOS (proposed)")
    ax1.set_xlabel(x_label)
    ax1.set_ylabel("Min SU MOS", color=color_mos)
    ax1.tick_params(axis="y", labelcolor=color_mos)
    ax1.set_ylim(0, 5)

    ax2 = ax1.twinx()
    ax2.plot(x_values, results["_pu_guarantee"],
             marker="D", color=color_pu, linewidth=2, markersize=7,
             linestyle="--", label="PU rate guarantee")
    ax2.set_ylabel("PU guarantee  Pr(R_PU ≥ R*)", color=color_pu)
    ax2.tick_params(axis="y", labelcolor=color_pu)
    ax2.set_ylim(0, 1.05)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=9, loc="center right")
    ax1.set_title(title, fontsize=12, fontweight="bold")
    ax1.grid(True, alpha=0.3, linestyle="--")
    fig.tight_layout()
    fig.savefig(save_path, dpi=140)
    plt.close(fig)
    print(f"  -> saved {save_path}")


def plot_outage_per_layer(x_values, x_label, results, title, save_path):
    """Three outage curves for the proposed scheme: l<1, l<2, l<3 (=all outage)."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    s = "CR-RSMA v2 (proposed)"
    ax.plot(x_values, results[s]["outage"],    marker="o", linewidth=2,
            markersize=7, color="#D62728", label="Pr(layers=0)  full outage")
    ax.plot(x_values, results[s]["outage_l1"], marker="s", linewidth=2,
            markersize=7, color="#FF7F0E", label="Pr(layers<1)  no BL")
    ax.plot(x_values, results[s]["outage_l2"], marker="^", linewidth=2,
            markersize=7, color="#9467BD", label="Pr(layers<2)  no EL1")
    _style(ax, title, x_label, "Outage probability")
    ax.set_ylim(-0.02, 1.05)
    fig.tight_layout()
    fig.savefig(save_path, dpi=140)
    plt.close(fig)
    print(f"  -> saved {save_path}")


def plot_per_user_bar(layers_dict, cfg, save_path):
    """Grouped bar-chart: decoded SVC layers per user for every scheme."""
    schemes = list(layers_dict.keys())
    K = cfg.K
    users = np.arange(K)
    width = 0.8 / len(schemes)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for i, s in enumerate(schemes):
        offset = (i - (len(schemes) - 1) / 2) * width
        bars = ax.bar(users + offset, layers_dict[s], width,
                      label=s, color=_COLORS[s], edgecolor="black")
        for b, l in zip(bars, layers_dict[s]):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.05,
                    str(int(l)), ha="center", va="bottom", fontsize=8)
    ax.set_xticks(users)
    ax.set_xticklabels([f"User {k+1}" for k in users])
    ax.set_yticks(range(cfg.L + 1))
    _style(ax, "Decoded SVC layers per user (single realization)",
           "", "# decoded layers  (0 = outage)")
    fig.tight_layout()
    fig.savefig(save_path, dpi=140)
    plt.close(fig)
    print(f"  -> saved {save_path}")


def plot_rate_region_2d(gamma, save_path, P=None):
    """Illustrative 2-user MAC rate region."""
    assert len(gamma) == 2
    if P is None:
        P = np.array([1.0, 1.0])
    R1_alone = np.log2(1 + gamma[0] * P[0] / (1 + gamma[1] * P[1]))
    R2_alone = np.log2(1 + gamma[1] * P[1] / (1 + gamma[0] * P[0]))
    R1_max   = np.log2(1 + gamma[0] * P[0])
    R2_max   = np.log2(1 + gamma[1] * P[1])

    fig, ax = plt.subplots(figsize=(6, 5))
    ax.fill([0, R1_alone, R1_max, R1_max, 0],
            [R2_max, R2_max, R2_alone, 0, 0],
            color="#FFD580", alpha=0.4, label="MAC / RSMA region")
    ax.scatter([R1_alone, R1_max], [R2_max, R2_alone],
               color="#1F77B4", s=60, zorder=3, label="NOMA corners")
    line_len = min(R1_max, R2_max)
    ax.plot([0, line_len], [0, line_len], "k--", alpha=0.6, label="R1 = R2")
    R_sum = np.log2(1 + gamma[0] * P[0] + gamma[1] * P[1])
    R_eq  = min(R_sum / 2, R1_max, R2_max)
    ax.scatter([R_eq], [R_eq], marker="*", color="#D62728",
               s=180, zorder=4, label=f"RSMA max-min ({R_eq:.2f} bps/Hz)")
    _style(ax, "2-user Uplink MAC rate region (RSMA vs NOMA)",
           "R1 (bps/Hz)", "R2 (bps/Hz)")
    fig.tight_layout()
    fig.savefig(save_path, dpi=140)
    plt.close(fig)
    print(f"  -> saved {save_path}")
