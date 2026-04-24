"""
fairness_dynamics.py
Two focused plots:

  Fig 1 — Video quality over time (channel fluctuation)
           Per-user PSNR across T time slots with random channel realisations.
           Shows how RSMA keeps the weaker user above MOS thresholds more
           consistently than NOMA. Marks BL / EL PSNR thresholds.

  Fig 2 — How alpha changes to achieve max-min fairness
           2a: 2D heatmap of min_k PSNR_k over (alpha_1, alpha_2) space.
               The optimizer searches this surface — the peak is the max-min
               fair operating point.
           2b: Optimal alpha_1 and alpha_2 vs SNR — shows how the power
               split adapts as SNR grows.
"""

import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm

sys.path.insert(0, os.path.dirname(__file__))

from config import Config, RDParams, QoEParams
from functions import channel_generate, qoe_mmf_low_complexity, psnr_from_rate, cr_rsma_rates

os.makedirs("results/dynamics", exist_ok=True)

cfg = Config()
cfg.K_su     = 2
cfg.sigma_SU = [1.0, 1.5]   # SU-1 weaker, SU-2 stronger → fairness problem visible
rng = np.random.default_rng(cfg.seed)
rd  = cfg.RD
qoe = cfg.QoE

SNR_DEMO = 15.0          # dB — used for time-series and heatmap
T        = 100           # number of time slots for time-series
N_ALPHA  = 60            # grid resolution for heatmap

print("=" * 60)
print("  Fairness Dynamics — Two Focused Plots")
print(f"  K_su={cfg.K_su}  σ_SU={cfg.sigma_SU}  demo SNR={SNR_DEMO} dB")
print("=" * 60)

Pt   = 10.0 ** (SNR_DEMO / 10.0)
P_SU = np.full(cfg.K_su, Pt / cfg.K_su)

# ═══════════════════════════════════════════════════════════
# Figure 1 — Video quality over time
# ═══════════════════════════════════════════════════════════
print(f"\n[1] Simulating {T} time slots at SNR={SNR_DEMO} dB ...")

H_time, h_PU_time = channel_generate(
    cfg.N_t, cfg.K_su, T, cfg.sigma_SU[:cfg.K_su], cfg.sigma_PU, rng
)

psnr_rsma_t  = np.zeros((T, cfg.K_su))
psnr_noma_t  = np.zeros((T, cfg.K_su))

for t in range(T):
    H  = H_time[:, :, t]
    hP = h_PU_time[:, :, t].ravel()

    # RSMA — max-min fair alpha
    alpha_opt, _, _, R1, R2, _ = qoe_mmf_low_complexity(
        H, hP, P_SU, cfg.Pt_PU, cfg.R_PU_req, rd, qoe, cfg.N_alpha
    )
    psnr_rsma_t[t] = psnr_from_rate(R1 + R2, rd)

    # NOMA — ordered SIC (weakest first)
    gains = np.array([P_SU[k] * np.linalg.norm(H[:, k]) ** 2 for k in range(cfg.K_su)])
    order = np.argsort(gains)
    R_noma = np.zeros(cfg.K_su)
    for idx, k in enumerate(order):
        h_k = H[:, k]
        g_k = h_k / (np.linalg.norm(h_k) + 1e-30)
        sig  = P_SU[k] * np.linalg.norm(h_k) ** 2
        intf = cfg.Pt_PU * np.abs(g_k.conj() @ hP) ** 2
        for j in order[idx + 1:]:
            intf += P_SU[j] * np.abs(g_k.conj() @ H[:, j]) ** 2
        R_noma[k] = np.log2(1.0 + sig / (intf + 1.0))
    psnr_noma_t[t] = psnr_from_rate(R_noma, rd)

print(f"   RSMA  — mean PSNR: SU-1={psnr_rsma_t[:,0].mean():.1f} dB  SU-2={psnr_rsma_t[:,1].mean():.1f} dB")
print(f"   NOMA  — mean PSNR: SU-1={psnr_noma_t[:,0].mean():.1f} dB  SU-2={psnr_noma_t[:,1].mean():.1f} dB")

t_axis = np.arange(1, T + 1)

fig1, axes1 = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
titles = ["SU-1  (weaker channel, σ=1.0)", "SU-2  (stronger channel, σ=1.5)"]
colors = {"RSMA": "tab:blue", "NOMA": "tab:orange"}

MOS_BANDS = [
    (0,    18.6, "#ff4444", "MOS 1"),
    (18.6, 27.3, "#ff9944", "MOS 2"),
    (27.3, 32.9, "#ffee44", "MOS 3"),
    (32.9, 44.9, "#88dd44", "MOS 4"),
    (44.9, 60,   "#33cc55", "MOS 5"),
]

for ku, ax in enumerate(axes1):
    # Quality bands
    for (p_lo, p_hi, col, label) in MOS_BANDS:
        ax.axhspan(p_lo, p_hi, alpha=0.12, color=col)
        ax.text(T + 0.5, (p_lo + p_hi) / 2, label, fontsize=7,
                va="center", color="dimgray")

    # PSNR traces
    ax.plot(t_axis, psnr_rsma_t[:, ku], lw=1.2, color=colors["RSMA"],
            alpha=0.8, label="CR-RSMA (max-min fair)")
    ax.plot(t_axis, psnr_noma_t[:, ku], lw=1.2, color=colors["NOMA"],
            alpha=0.8, label="NOMA", ls="--")

    # Moving average
    window = 10
    ma_rsma = np.convolve(psnr_rsma_t[:, ku], np.ones(window)/window, mode="valid")
    ma_noma = np.convolve(psnr_noma_t[:, ku], np.ones(window)/window, mode="valid")
    t_ma = t_axis[window-1:]
    ax.plot(t_ma, ma_rsma, lw=2.5, color=colors["RSMA"], label=f"RSMA ({window}-slot avg)")
    ax.plot(t_ma, ma_noma, lw=2.5, color=colors["NOMA"], label=f"NOMA ({window}-slot avg)", ls="--")

    ax.set_ylabel("PSNR (dB)", fontsize=11)
    ax.set_title(titles[ku], fontsize=11)
    ax.legend(fontsize=8, loc="lower right")
    ax.set_ylim(0, 55)
    ax.set_xlim(1, T + 6)
    ax.grid(True, alpha=0.3)

axes1[-1].set_xlabel("Time slot", fontsize=11)
fig1.suptitle(f"Video Quality Over Time  (SNR={SNR_DEMO} dB, {T} channel realisations)\n"
              "RSMA adapts α each slot to protect the weaker user", fontsize=11)
fig1.tight_layout()
fig1.savefig("results/dynamics/Fig1_quality_over_time.png", dpi=150)
print("   Saved: results/dynamics/Fig1_quality_over_time.png")


# ═══════════════════════════════════════════════════════════
# Figure 2a — 2D alpha heatmap  (one channel realisation)
# ═══════════════════════════════════════════════════════════
print(f"\n[2] Computing alpha heatmap ({N_ALPHA}×{N_ALPHA} grid) ...")

# Use a single representative channel
H_fix, hP_fix_all = channel_generate(
    cfg.N_t, cfg.K_su, 1, cfg.sigma_SU[:cfg.K_su], cfg.sigma_PU,
    np.random.default_rng(42)
)
H_fix = H_fix[:, :, 0]
hP_fix = hP_fix_all[:, :, 0].ravel()

alpha_vals = np.linspace(0.0, 1.0, N_ALPHA)
mmf_grid   = np.full((N_ALPHA, N_ALPHA), np.nan)
psnr1_grid = np.full((N_ALPHA, N_ALPHA), np.nan)
psnr2_grid = np.full((N_ALPHA, N_ALPHA), np.nan)

eps   = 2.0 ** cfg.R_PU_req - 1.0
tau   = max(cfg.Pt_PU * np.linalg.norm(hP_fix) ** 2 / eps - 1.0, 0.0)
cross = np.array([np.abs(hP_fix.conj() @ H_fix[:, k]) ** 2 for k in range(cfg.K_su)])

for i, a0 in enumerate(alpha_vals):
    for j, a1 in enumerate(alpha_vals):
        alpha_try = np.array([a0, a1])
        # CR feasibility
        if np.sum((1.0 - alpha_try) * P_SU * cross) > tau + 1e-9:
            continue
        R1, R2, _, _, _, _ = cr_rsma_rates(H_fix, hP_fix, alpha_try, P_SU, cfg.Pt_PU, cfg.R_PU_req)
        p = psnr_from_rate(R1 + R2, rd)
        psnr1_grid[j, i] = p[0]
        psnr2_grid[j, i] = p[1]
        mmf_grid[j, i]   = min(p[0], p[1])

# Find optimal point
best_idx = np.unravel_index(np.nanargmax(mmf_grid), mmf_grid.shape)
a_opt_1  = alpha_vals[best_idx[1]]
a_opt_2  = alpha_vals[best_idx[0]]
psnr_opt = mmf_grid[best_idx]

print(f"   Optimal alpha: α₁={a_opt_1:.2f}  α₂={a_opt_2:.2f}  "
      f"max-min PSNR={psnr_opt:.1f} dB")

fig2, axes2 = plt.subplots(1, 3, figsize=(16, 5))

# ---- SU-1 PSNR ----
im0 = axes2[0].contourf(alpha_vals, alpha_vals, psnr1_grid, levels=20, cmap="RdYlGn")
plt.colorbar(im0, ax=axes2[0], label="PSNR (dB)")
axes2[0].set_title("SU-1 PSNR  (weaker user)", fontsize=11)
axes2[0].set_xlabel("α₁  (SU-1 power fraction to stream-1)", fontsize=10)
axes2[0].set_ylabel("α₂  (SU-2 power fraction to stream-1)", fontsize=10)
axes2[0].plot(a_opt_1, a_opt_2, "b*", ms=14, label=f"Max-Min point")
axes2[0].legend(fontsize=9)

# ---- SU-2 PSNR ----
im1 = axes2[1].contourf(alpha_vals, alpha_vals, psnr2_grid, levels=20, cmap="RdYlGn")
plt.colorbar(im1, ax=axes2[1], label="PSNR (dB)")
axes2[1].set_title("SU-2 PSNR  (stronger user)", fontsize=11)
axes2[1].set_xlabel("α₁", fontsize=10)
axes2[1].plot(a_opt_1, a_opt_2, "b*", ms=14, label=f"Max-Min point")
axes2[1].legend(fontsize=9)

# ---- Min PSNR (max-min objective) ----
levels = [0, 18.6, 27.3, 32.9, 44.9, 55]
cmap   = plt.cm.RdYlGn
norm   = BoundaryNorm(levels, cmap.N)
im2    = axes2[2].contourf(alpha_vals, alpha_vals, mmf_grid,
                            levels=levels, cmap=cmap, norm=norm)
cbar2  = plt.colorbar(im2, ax=axes2[2], label="min-user PSNR (dB)")
cbar2.set_ticks([9.3, 23.0, 30.1, 38.9, 50.0])
cbar2.set_ticklabels(["MOS 1", "MOS 2", "MOS 3", "MOS 4", "MOS 5"])

# Draw contours at MOS boundaries
axes2[2].contour(alpha_vals, alpha_vals, mmf_grid,
                 levels=[18.6, 27.3, 32.9, 44.9], colors="white",
                 linewidths=0.8, linestyles="--", alpha=0.6)
axes2[2].plot(a_opt_1, a_opt_2, "b*", ms=16, label=f"Optimal: α₁={a_opt_1:.2f}, α₂={a_opt_2:.2f}\nmax-min={psnr_opt:.1f} dB")
axes2[2].set_title("max$_α$ min$_k$ PSNR$_k$  — the fairness objective", fontsize=11)
axes2[2].set_xlabel("α₁", fontsize=10)
axes2[2].legend(fontsize=9, loc="lower right")

for ax in axes2:
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

fig2.suptitle(f"Alpha Parameter Space  (SNR={SNR_DEMO} dB)\n"
              "Optimizer searches the min-PSNR surface to find the max-min fair α", fontsize=11)
fig2.tight_layout()
fig2.savefig("results/dynamics/Fig2a_alpha_heatmap.png", dpi=150)
print("   Saved: results/dynamics/Fig2a_alpha_heatmap.png")


# ═══════════════════════════════════════════════════════════
# Figure 2b — Optimal alpha vs SNR
# ═══════════════════════════════════════════════════════════
print("\n[3] Computing optimal alpha vs SNR ...")

alpha_snr   = np.zeros((len(cfg.snrdB_list), cfg.K_su))
mmf_psnr_snr = np.zeros(len(cfg.snrdB_list))

# Average over several channel realisations for stable alpha estimates
N_avg = 50
H_avg, hP_avg = channel_generate(
    cfg.N_t, cfg.K_su, N_avg, cfg.sigma_SU[:cfg.K_su], cfg.sigma_PU,
    np.random.default_rng(99)
)

for is_, snrdB in enumerate(cfg.snrdB_list):
    Pt_s   = 10.0 ** (snrdB / 10.0)
    P_SU_s = np.full(cfg.K_su, Pt_s / cfg.K_su)

    acc_alpha = np.zeros(cfg.K_su)
    acc_mmf   = 0.0
    for n in range(N_avg):
        H_n  = H_avg[:, :, n]
        hP_n = hP_avg[:, :, n].ravel()
        a_opt_n, _, _, R1_n, R2_n, _ = qoe_mmf_low_complexity(
            H_n, hP_n, P_SU_s, cfg.Pt_PU, cfg.R_PU_req, rd, qoe, cfg.N_alpha
        )
        psnr_n = psnr_from_rate(R1_n + R2_n, rd)
        acc_alpha += a_opt_n
        acc_mmf   += float(np.min(psnr_n))
    alpha_snr[is_]    = acc_alpha / N_avg
    mmf_psnr_snr[is_] = acc_mmf   / N_avg

fig3, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(12, 5))

# Left: alpha vs SNR
ax_a.plot(cfg.snrdB_list, alpha_snr[:, 0], "o-", color="tab:blue",
          lw=2, ms=7, label="α₁  (SU-1, weaker)")
ax_a.plot(cfg.snrdB_list, alpha_snr[:, 1], "s--", color="tab:orange",
          lw=2, ms=7, label="α₂  (SU-2, stronger)")
ax_a.axhline(1.0, color="grey", ls=":", lw=1, alpha=0.7)
ax_a.axhline(0.5, color="grey", ls=":", lw=1, alpha=0.7)
ax_a.set_xlabel("SNR (dB)", fontsize=12)
ax_a.set_ylabel("Optimal α  (power fraction to stream-1 / BL)", fontsize=11)
ax_a.set_title("How α Adapts to Achieve Max-Min Fairness", fontsize=11)
ax_a.legend(fontsize=10)
ax_a.set_ylim(0, 1.05)
ax_a.grid(True, alpha=0.4)

# Annotate α=1 meaning
ax_a.annotate("α=1: all power to\nstream-1 (BL only)", xy=(cfg.snrdB_list[-1], 1.0),
              xytext=(cfg.snrdB_list[-2] - 5, 0.88),
              fontsize=8, color="grey",
              arrowprops=dict(arrowstyle="->", color="grey", lw=0.8))

# Right: max-min PSNR achieved vs SNR
ax_b.plot(cfg.snrdB_list, mmf_psnr_snr, "o-", color="tab:green",
          lw=2.5, ms=7, label="CR-RSMA max-min PSNR")

for p_th, mos_label in [(18.6, "MOS 2"), (27.3, "MOS 3"), (32.9, "MOS 4"), (44.9, "MOS 5")]:
    ax_b.axhline(p_th, color="grey", ls=":", lw=0.8)
    ax_b.text(cfg.snrdB_list[-1] + 0.3, p_th, mos_label, fontsize=8,
              va="center", color="grey")

ax_b.set_xlabel("SNR (dB)", fontsize=12)
ax_b.set_ylabel("Max-Min PSNR (dB)", fontsize=11)
ax_b.set_title("Resulting Worst-User Quality at Optimal α", fontsize=11)
ax_b.legend(fontsize=10)
ax_b.set_ylim(0, 55)
ax_b.grid(True, alpha=0.4)

fig3.suptitle("Parameter Adaptation for Max-Min Fair QoE  (averaged over 50 channel realisations)",
              fontsize=11)
fig3.tight_layout()
fig3.savefig("results/dynamics/Fig2b_alpha_vs_snr.png", dpi=150)
print("   Saved: results/dynamics/Fig2b_alpha_vs_snr.png")

print(f"\nDone. All figures in results/dynamics/")
