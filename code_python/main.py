"""
main.py
QoE-Driven Max-Min Fair Resource Allocation for
Scalable Video Streaming in Uplink CR-RSMA Networks.

Produces:
  Figure 1 — Max-Min QoE (MOS) vs SNR  (Low-Complexity vs SCA)
  Figure 2 — Jain's Fairness Index vs SNR
  Figure 3 — PU Rate vs SNR  (CR protection verification)
  Figure 4 — Per-user PSNR bar chart at mid-SNR
"""
import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")  # headless; change to "TkAgg" / "Qt5Agg" for interactive

sys.path.insert(0, os.path.dirname(__file__))

from config import Config
from functions import (
    channel_generate,
    qoe_mmf_low_complexity,
    qoe_mmf_sca,
    jain_fairness,
    psnr_from_rate,
)

# ---- Setup ----
cfg = Config()
rng = np.random.default_rng(cfg.seed)
os.makedirs("results", exist_ok=True)

# ---- Generate channels ----
print(f"Generating {cfg.N_channel} channel realizations "
      f"(K_su={cfg.K_su}, N_t={cfg.N_t}) ...")
H_SU_all, h_PU_all = channel_generate(
    cfg.N_t, cfg.K_su, cfg.N_channel,
    cfg.sigma_SU[:cfg.K_su], cfg.sigma_PU, rng,
    use_path_loss=cfg.use_path_loss,
    d_su_bs=cfg.d_su_bs,
    d_pu_bs=cfg.d_pu_bs,
    ref_loss_dB=cfg.ref_loss_dB,
    path_loss_exp=cfg.path_loss_exp,
)
print("Done.\n")

# ---- Pre-allocate ----
n_snr = len(cfg.snrdB_list)
mmf_rsma_lc  = np.zeros(n_snr)
mmf_rsma_sca = np.zeros(n_snr)
fair_rsma    = np.zeros(n_snr)
pu_rate_rsma = np.zeros(n_snr)
# Mean realized SINR (dB) computed from achieved rates (per-user)
mean_sinr_rsma_lc = np.zeros(n_snr)
mean_sinr_rsma_sca = np.zeros(n_snr)

# ---- Simulation loop ----
for is_, snrdB in enumerate(cfg.snrdB_list):
    Pt = 10.0 ** (snrdB / 10.0)
    P_SU = np.full(cfg.K_su, Pt / cfg.K_su)
    print(f"SNR = {snrdB:.0f} dB ...", end=" ", flush=True)

    acc = dict(rsma_lc=0, rsma_sca=0, fair_r=0, pu_r=0)

    for n in range(cfg.N_channel):
        H_SU = H_SU_all[:, :, n]
        h_PU = h_PU_all[:, :, n].ravel()

        # Proposed: low-complexity
        alpha_lc, qoe_lc, mmf_lc, R1_lc, R2_lc, R_PU_lc = qoe_mmf_low_complexity(
            H_SU, h_PU, P_SU, cfg.Pt_PU, cfg.R_PU_req,
            cfg.RD, cfg.QoE, cfg.N_alpha
        )

        # SCA variant
        alpha_sca, qoe_sca, mmf_sca, R1_sca, R2_sca, R_PU_sca = qoe_mmf_sca(
            H_SU, h_PU, P_SU, cfg.Pt_PU, cfg.R_PU_req,
            cfg.RD, cfg.QoE, cfg.tolerance, cfg.max_iter
        )

        # accumulate objectives
        acc["rsma_lc"]  += mmf_lc
        acc["rsma_sca"] += mmf_sca
        acc["fair_r"]   += jain_fairness(qoe_lc)
        acc["pu_r"]     += R_PU_lc

        # compute realized per-user SINR from achieved rates: SINR = 2^R - 1
        sinr_lin_lc = np.maximum(2.0 ** (R1_lc + R2_lc) - 1.0, 1e-12)
        sinr_lin_sca = np.maximum(2.0 ** (R1_sca + R2_sca) - 1.0, 1e-12)
        mean_sinr_db_lc = 10.0 * np.log10(np.mean(sinr_lin_lc))
        mean_sinr_db_sca = 10.0 * np.log10(np.mean(sinr_lin_sca))
        acc.setdefault("sinr_lc", 0)
        acc.setdefault("sinr_sca", 0)
        acc["sinr_lc"] += mean_sinr_db_lc
        acc["sinr_sca"] += mean_sinr_db_sca

    mmf_rsma_lc[is_]  = acc["rsma_lc"]  / cfg.N_channel
    mmf_rsma_sca[is_] = acc["rsma_sca"] / cfg.N_channel
    fair_rsma[is_]    = acc["fair_r"]   / cfg.N_channel
    pu_rate_rsma[is_] = acc["pu_r"]     / cfg.N_channel
    mean_sinr_rsma_lc[is_] = acc.get("sinr_lc", 0.0) / cfg.N_channel
    mean_sinr_rsma_sca[is_] = acc.get("sinr_sca", 0.0) / cfg.N_channel

    print(f"MMF = {mmf_rsma_lc[is_]:.3f}")

# ---- Save results ----
np.savez(
    "results/simulation_results.npz",
    snrdB_list=cfg.snrdB_list,
    mmf_rsma_lc=mmf_rsma_lc, mmf_rsma_sca=mmf_rsma_sca,
    fair_rsma=fair_rsma,
    pu_rate_rsma=pu_rate_rsma,
    mean_sinr_rsma_lc=mean_sinr_rsma_lc,
    mean_sinr_rsma_sca=mean_sinr_rsma_sca,
)
print("\nResults saved to results/simulation_results.npz")

# ---- Plotting ----
snr = cfg.snrdB_list
LW, MS, FS = 1.8, 7, 12
colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]

# Figure 1 — Max-Min QoE vs SNR
fig, ax = plt.subplots(figsize=(7, 5))
ax.plot(snr, mmf_rsma_lc,  "-o", lw=LW, ms=MS, label="CR-RSMA (Low-Complexity)")
ax.plot(snr, mmf_rsma_sca, "-s", lw=LW, ms=MS, label="CR-RSMA (SCA)")
ax.set_xlabel("SNR (dB)", fontsize=FS)
ax.set_ylabel("Max-Min QoE (MOS)", fontsize=FS)
ax.set_title(f"Max-Min Fair QoE vs SNR  |  $K_{{SU}}$={cfg.K_su}, $N_t$={cfg.N_t}", fontsize=FS)
ax.legend(fontsize=FS - 1, loc="lower right")
ax.set_ylim(0, 5.5)
ax.set_yticks(range(6))
ax.grid(True)
fig.tight_layout()
fig.savefig("results/Fig1_MMF_QoE_vs_SNR.png", dpi=150)
print("Saved Fig1")

# Figure 1b — Max-Min QoE vs realized mean SINR (dB)
fig, ax = plt.subplots(figsize=(7, 5))
ax.plot(mean_sinr_rsma_lc, mmf_rsma_lc, "-o", lw=LW, ms=MS, label="CR-RSMA (LC)")
ax.plot(mean_sinr_rsma_sca, mmf_rsma_sca, "-s", lw=LW, ms=MS, label="CR-RSMA (SCA)")
ax.set_xlabel("Mean realized SINR (dB)", fontsize=FS)
ax.set_ylabel("Max-Min QoE (MOS)", fontsize=FS)
ax.set_title("Max-Min QoE vs Realized SINR", fontsize=FS)
ax.legend(fontsize=FS - 1, loc="lower right")
ax.set_ylim(0, 5.5)
ax.grid(True)
fig.tight_layout()
fig.savefig("results/Fig1b_MMF_QoE_vs_Realized_SINR.png", dpi=150)
print("Saved Fig1b")

# Figure 2 — Jain's Fairness Index vs SNR
fig, ax = plt.subplots(figsize=(7, 5))
ax.plot(snr, fair_rsma, "-o", lw=LW, ms=MS, label="CR-RSMA (Low-Complexity)")
ax.set_xlabel("SNR (dB)", fontsize=FS)
ax.set_ylabel("Jain's Fairness Index", fontsize=FS)
ax.set_title("CR-RSMA Fairness Index vs SNR", fontsize=FS)
ax.legend(fontsize=FS - 1, loc="lower right")
ax.set_ylim(0, 1.1)
ax.grid(True)
fig.tight_layout()
fig.savefig("results/Fig2_Fairness_vs_SNR.png", dpi=150)
print("Saved Fig2")

# Figure 3 — PU Rate vs SNR
fig, ax = plt.subplots(figsize=(7, 5))
ax.plot(snr, pu_rate_rsma, "-o", lw=LW, ms=MS, color="tab:blue", label="CR-RSMA PU Rate")
ax.axhline(cfg.R_PU_req, color="red", ls="--", lw=1.5, label=r"$R_{PU,req}$")
ax.set_xlabel("SNR (dB)", fontsize=FS)
ax.set_ylabel("Average PU Rate (bps/Hz)", fontsize=FS)
ax.set_title("Primary User Rate (CR Protection)", fontsize=FS)
ax.legend(fontsize=FS - 1)
ax.grid(True)
fig.tight_layout()
fig.savefig("results/Fig3_PU_Rate_vs_SNR.png", dpi=150)
print("Saved Fig3")

# Figure 4 — Per-user PSNR bar chart at mid SNR
mid_idx = n_snr // 2
Pt_mid = 10.0 ** (cfg.snrdB_list[mid_idx] / 10.0)
P_SU_mid = np.full(cfg.K_su, Pt_mid / cfg.K_su)
H_rep = H_SU_all[:, :, 0]
h_rep = h_PU_all[:, :, 0].ravel()

_, _, _, R1_r, R2_r, _ = qoe_mmf_low_complexity(
    H_rep, h_rep, P_SU_mid, cfg.Pt_PU, cfg.R_PU_req,
    cfg.RD, cfg.QoE, cfg.N_alpha
)
psnr_rsma_rep = psnr_from_rate(R1_r + R2_r, cfg.RD)

x = np.arange(cfg.K_su)
fig, ax = plt.subplots(figsize=(6, 4))
ax.bar(x, psnr_rsma_rep, 0.5, color="tab:blue", label="CR-RSMA")
for i, v in enumerate(psnr_rsma_rep):
    ax.text(i, v + 0.3, f"{v:.1f} dB", ha="center", fontsize=FS - 1)
ax.set_xticks(x)
ax.set_xticklabels([f"SU-{k+1}" for k in range(cfg.K_su)], fontsize=FS)
ax.set_xlabel("Secondary User", fontsize=FS)
ax.set_ylabel("PSNR (dB)", fontsize=FS)
ax.set_title(f"Per-User PSNR at SNR={cfg.snrdB_list[mid_idx]:.0f} dB", fontsize=FS)
ax.legend(fontsize=FS - 1)
ax.grid(axis="y")
fig.tight_layout()
fig.savefig("results/Fig4_PerUser_PSNR.png", dpi=150)
print("Saved Fig4")

print("\nAll done. Figures saved in results/")
