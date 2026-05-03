"""
qoe_analysis.py
QoE-Driven Max-Min Fairness — Analytical Visualisation
No video files. Uses the Rate-Distortion (bitrate-distortion) model directly.

Produces 4 figures:

  Fig 1 — Rate-Distortion curve: PSNR(R) = a - b·exp(-c·R)
           MOS quality bands shaded. BL / EL rate thresholds marked.
           Shows WHY bitrate matters for QoE.

  Fig 2 — Per-user PSNR vs SNR (CR-RSMA vs NOMA, SDMA, OMA)
           Both SU-1 (weaker) and SU-2 (stronger) shown.
           Shows how RSMA lifts the weaker user's quality.

  Fig 3 — Max-Min PSNR vs SNR (the fairness objective)
           min_k PSNR_k — the metric the optimizer maximises.
           CR-RSMA should dominate all baselines.

  Fig 4 — QoE Region: SU-1 PSNR vs SU-2 PSNR (parametric over SNR)
           Shows the operating point of each scheme and the fairness line.
"""

import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))

from config import Config, RDParams, QoEParams
from functions import (
    channel_generate,
    qoe_mmf_low_complexity,
    psnr_from_rate,
)

os.makedirs("results/qoe", exist_ok=True)

# ─────────────────────────────────────────────
# Parameters
# ─────────────────────────────────────────────
cfg = Config()
cfg.K_su      = 2
cfg.N_channel = 200   # MC realisations (reduce for speed)
cfg.sigma_SU  = [1.0, 1.5]  # different channel strengths → fairness problem visible

rng = np.random.default_rng(cfg.seed)
rd  = cfg.RD    # RDParams: alpha=10, beta=35, R_BL=0.5
qoe = cfg.QoE

R_BL = rd.R_BL   # 0.5 bps/Hz — BL threshold
R_EL = 1.5        # bps/Hz — EL threshold

print("=" * 60)
print("  QoE Max-Min Fairness — Analytical Analysis")
print(f"  K_su={cfg.K_su}  N_t={cfg.N_t}  N_ch={cfg.N_channel}")
print(f"  R-D model: PSNR(R) = {rd.alpha}·ln(R) + {rd.beta}")
print(f"  BL threshold: {R_BL} bps/Hz  |  EL threshold: {R_EL} bps/Hz")
print("=" * 60)

# ─────────────────────────────────────────────
# Generate channels
# ─────────────────────────────────────────────
print("\nGenerating channels...")
H_SU_all, h_PU_all = channel_generate(
    cfg.N_t, cfg.K_su, cfg.N_channel,
    cfg.sigma_SU[:cfg.K_su], cfg.sigma_PU, rng
)

# ─────────────────────────────────────────────
# Monte Carlo loop — collect per-user PSNR
# ─────────────────────────────────────────────
n_snr = len(cfg.snrdB_list)

# Shape: [n_snr, K_su]  — average PSNR per user per SNR
psnr_rsma  = np.zeros((n_snr, cfg.K_su))
psnr_rsma_raw = np.zeros((n_snr, cfg.K_su, cfg.N_channel))  # for region plot

print("\nRunning simulation...")
for is_, snrdB in enumerate(cfg.snrdB_list):
    Pt   = 10.0 ** (snrdB / 10.0)
    P_SU = np.full(cfg.K_su, Pt / cfg.K_su)

    acc_r = np.zeros(cfg.K_su)

    for n in range(cfg.N_channel):
        H_SU = H_SU_all[:, :, n]
        h_PU = h_PU_all[:, :, n].ravel()

        # ---- CR-RSMA (max-min fair) ----
        alpha_opt, _, _, R_SU1, R_SU2, _ = qoe_mmf_low_complexity(
            H_SU, h_PU, P_SU, cfg.Pt_PU, cfg.R_PU_req,
            rd, qoe, cfg.N_alpha
        )
        R_rsma = R_SU1 + R_SU2
        p_rsma = psnr_from_rate(R_rsma, rd)
        acc_r += p_rsma
        psnr_rsma_raw[is_, :, n] = p_rsma

        # (Baselines removed) — only evaluate CR-RSMA

    psnr_rsma[is_] = acc_r  / cfg.N_channel

    print(f"  SNR={snrdB:4.0f} dB | RSMA [{psnr_rsma[is_,0]:.1f}, {psnr_rsma[is_,1]:.1f}] dB")

print()

# ─────────────────────────────────────────────
# Derived quantities
# ─────────────────────────────────────────────
# Min-user PSNR (Max-Min fairness metric)
mmf_rsma = np.min(psnr_rsma, axis=1)

snr = cfg.snrdB_list

# ─────────────────────────────────────────────
# Figure 1 — Rate-Distortion curve
# ─────────────────────────────────────────────
R_range = np.linspace(0, 4, 500)
R_plot = np.maximum(R_range, 1e-15)
psnr_rd = rd.alpha * np.log(R_plot) + rd.beta

fig1, ax1 = plt.subplots(figsize=(8, 5))

# MOS quality bands
mos_bands = [
    (0,    18.6, "#ff4444", "MOS 1 (Bad)"),
    (18.6, 27.3, "#ff9944", "MOS 2 (Poor)"),
    (27.3, 32.9, "#ffee44", "MOS 3 (Fair)"),
    (32.9, 44.9, "#88dd44", "MOS 4 (Good)"),
    (44.9, 60,   "#33cc55", "MOS 5 (Excellent)"),
]
for (p_lo, p_hi, color, label) in mos_bands:
    ax1.axhspan(p_lo, p_hi, alpha=0.18, color=color, label=label)

# R-D curve
ax1.plot(R_range, psnr_rd, "k-", lw=2.5, label=r"$PSNR(R)=48-30e^{-2.5R}$")

# Layer thresholds
ax1.axvline(R_BL, color="navy",   ls="--", lw=1.5, label=f"BL threshold ({R_BL} bps/Hz)")
ax1.axvline(R_EL, color="purple", ls="--", lw=1.5, label=f"EL threshold ({R_EL} bps/Hz)")

# Annotations
ax1.annotate("No reception\n(rate < BL)", xy=(0.25, 5), fontsize=8,
             ha="center", color="darkred")
ax1.annotate("BL received\n(low quality)", xy=(1.0, 5), fontsize=8,
             ha="center", color="darkorange")
ax1.annotate("EL received\n(high quality)", xy=(2.5, 5), fontsize=8,
             ha="center", color="darkgreen")

ax1.set_xlabel("Achievable Rate R (bps/Hz)", fontsize=12)
ax1.set_ylabel("PSNR (dB)", fontsize=12)
ax1.set_title("Rate-Distortion Model for SVC Video", fontsize=12)
ax1.set_xlim(0, 4)
ax1.set_ylim(0, 55)
ax1.legend(fontsize=8, loc="lower right", ncol=2)
ax1.grid(True, alpha=0.4)
fig1.tight_layout()
fig1.savefig("results/qoe/Fig1_RD_curve.png", dpi=150)
print("Saved: results/qoe/Fig1_RD_curve.png")

# ─────────────────────────────────────────────
# Figure 2 — Per-user PSNR vs SNR
# ─────────────────────────────────────────────
fig2, axes2 = plt.subplots(1, 2, figsize=(13, 5), sharey=True)

for ku, (ax, uname) in enumerate(zip(axes2, ["SU-1 (weaker, σ=1.0)", "SU-2 (stronger, σ=1.5)"])):
    ax.plot(snr, psnr_rsma[:, ku], "o-", color="tab:blue",
        lw=2, ms=6, label="CR-RSMA (proposed)")

    # MOS horizontal guides
    for p_th, mos_label in [(18.6, "MOS 2"), (27.3, "MOS 3"),
                             (32.9, "MOS 4"), (44.9, "MOS 5")]:
        ax.axhline(p_th, color="grey", ls=":", lw=0.8)
        ax.text(snr[-1] + 0.3, p_th, mos_label, fontsize=7, va="center", color="grey")

    ax.set_xlabel("SNR (dB)", fontsize=11)
    ax.set_title(f"PSNR at BS — {uname}", fontsize=11)
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.4)
    ax.set_ylim(0, 55)

axes2[0].set_ylabel("Average PSNR (dB)", fontsize=11)
fig2.suptitle("Per-User Video Quality at BS (Bitrate-Distortion Model)", fontsize=12)
fig2.tight_layout()
fig2.savefig("results/qoe/Fig2_peruser_PSNR.png", dpi=150)
print("Saved: results/qoe/Fig2_peruser_PSNR.png")

# ─────────────────────────────────────────────
# Figure 3 — Max-Min PSNR vs SNR (fairness objective)
# ─────────────────────────────────────────────
fig3, ax3 = plt.subplots(figsize=(8, 5))

ax3.plot(snr, mmf_rsma, "o-",  color="tab:blue",   lw=2.5, ms=7, label="CR-RSMA (proposed)")

for p_th, mos_label in [(18.6, "MOS 2"), (27.3, "MOS 3"), (32.9, "MOS 4"), (44.9, "MOS 5")]:
    ax3.axhline(p_th, color="grey", ls=":", lw=0.8)
    ax3.text(snr[-1] + 0.3, p_th, mos_label, fontsize=8, va="center", color="grey")

ax3.set_xlabel("SNR (dB)", fontsize=12)
ax3.set_ylabel("Min-User PSNR  —  max$_α$ min$_k$ PSNR$_k$ (dB)", fontsize=11)
ax3.set_title("Max-Min Fairness: Worst-User Video Quality vs SNR", fontsize=12)
ax3.legend(fontsize=10)
ax3.grid(True, alpha=0.4)
ax3.set_ylim(0, 55)
fig3.tight_layout()
fig3.savefig("results/qoe/Fig3_maxmin_PSNR.png", dpi=150)
print("Saved: results/qoe/Fig3_maxmin_PSNR.png")

# ─────────────────────────────────────────────
# Figure 4 — QoE Region: SU-1 PSNR vs SU-2 PSNR
# ─────────────────────────────────────────────
fig4, ax4 = plt.subplots(figsize=(7, 6))

# Fairness line (equal quality)
p_range = np.linspace(0, 55, 100)
ax4.plot(p_range, p_range, "k--", lw=1, alpha=0.5, label="Fairness line (equal quality)")

# Only plot CR-RSMA region
ax4.plot(psnr_rsma[:, 0], psnr_rsma[:, 1], "o-", color="tab:blue",
         lw=2, ms=9, label="CR-RSMA (proposed)")
ax4.annotate(f"{snr[0]:.0f}dB",
             (psnr_rsma[0, 0], psnr_rsma[0, 1]),
             textcoords="offset points", xytext=(4, -10), fontsize=7, color="tab:blue")
ax4.annotate(f"{snr[-1]:.0f}dB",
             (psnr_rsma[-1, 0], psnr_rsma[-1, 1]),
             textcoords="offset points", xytext=(4, 4), fontsize=7, color="tab:blue")

# MOS grid lines
for p_th in [18.6, 27.3, 32.9, 44.9]:
    ax4.axhline(p_th, color="grey", ls=":", lw=0.6, alpha=0.6)
    ax4.axvline(p_th, color="grey", ls=":", lw=0.6, alpha=0.6)

ax4.set_xlabel("SU-1 PSNR (dB)  [weaker user]", fontsize=11)
ax4.set_ylabel("SU-2 PSNR (dB)  [stronger user]", fontsize=11)
ax4.set_title("QoE Region: User 1 vs User 2 Quality\n"
              "(CR-RSMA maximises the minimum — closest to fairness line)", fontsize=11)
ax4.legend(fontsize=9, loc="lower right")
ax4.grid(True, alpha=0.3)
ax4.set_xlim(0, 55)
ax4.set_ylim(0, 55)
fig4.tight_layout()
fig4.savefig("results/qoe/Fig4_QoE_region.png", dpi=150)
print("Saved: results/qoe/Fig4_QoE_region.png")

# ─────────────────────────────────────────────
# Summary table
# ─────────────────────────────────────────────
print("\nSUMMARY — Max-Min PSNR (dB) for CR-RSMA")
print("-----------------------------------------------------")
print(f"  {'SNR (dB)':<10} {'CR-RSMA (dB)':>15}")
for i, s in enumerate(snr):
    print(f"  {s:<10.0f} {mmf_rsma[i]:>15.2f}")
print(f"\nResults saved in results/qoe/")
