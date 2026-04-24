"""
scenario1_vary_K.py
Scenario 1: Vary K_su = 1..3, observe average minimum PSNR drop.
Fix SNR = 20 dB.
"""
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))

from config import Config, RDParams, QoEParams
from functions import channel_generate, qoe_mmf_low_complexity, psnr_from_rate

os.makedirs("results", exist_ok=True)

# Parameters
snrdB = 20.0
Pt = 10.0 ** (snrdB / 10.0)
N_channel = 200
N_t = 2
Pt_PU = 1.0
R_PU_req = 1.0
N_alpha = 50
rd = RDParams()
qoe_params = QoEParams()
rng = np.random.default_rng(42)

K_range = [1, 2, 3]
avg_psnr_rsma = []
avg_psnr_oma  = []

for K in K_range:
    print(f"K_su = {K} ...", end=" ", flush=True)
    sigma_SU = [1.0] * K
    P_SU = np.full(K, Pt / K)

    H_all, h_PU_all = channel_generate(N_t, K, N_channel, sigma_SU, 1.0, rng)

    acc_rsma = 0.0
    acc_oma  = 0.0

    for n in range(N_channel):
        H_SU = H_all[:, :, n]
        h_PU = h_PU_all[:, :, n].ravel()

        # CR-RSMA
        _, _, _, R1, R2, _ = qoe_mmf_low_complexity(
            H_SU, h_PU, P_SU, Pt_PU, R_PU_req, rd, qoe_params, N_alpha
        )
        acc_rsma += float(np.min(psnr_from_rate(R1 + R2, rd)))

        # OMA
        R_oma = np.array([
            (1.0 / K) * np.log2(1.0 + P_SU[k] * np.linalg.norm(H_SU[:, k]) ** 2)
            for k in range(K)
        ])
        acc_oma += float(np.min(psnr_from_rate(R_oma, rd)))

    avg_psnr_rsma.append(acc_rsma / N_channel)
    avg_psnr_oma.append(acc_oma / N_channel)
    print(f"Min PSNR (RSMA) = {avg_psnr_rsma[-1]:.2f} dB")

# Plot
fig, ax = plt.subplots(figsize=(6, 4))
ax.plot(K_range, avg_psnr_rsma, "-o", lw=1.8, ms=8, label="CR-RSMA (Proposed)")
ax.plot(K_range, avg_psnr_oma,  "--^", lw=1.8, ms=8, label="OMA (TDMA)")
ax.set_xlabel("Number of SUs (K)", fontsize=12)
ax.set_ylabel("Average Min PSNR (dB)", fontsize=12)
ax.set_title(f"Scenario 1: Min PSNR vs K  (SNR={snrdB:.0f} dB)", fontsize=12)
ax.set_xticks(K_range)
ax.legend(fontsize=11)
ax.grid(True)
fig.tight_layout()
fig.savefig("results/Scenario1_PSNR_vs_K.png", dpi=150)
print("Saved results/Scenario1_PSNR_vs_K.png")
