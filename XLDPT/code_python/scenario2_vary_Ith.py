"""
scenario2_vary_Ith.py
Scenario 2: Sweep R_PU_req (CR interference threshold) from 0.1 to 2.0 bps/Hz.
Observe Max-Min QoE and PU rate. Fix SNR = 20 dB, K_su = 2.
"""
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))

from config import RDParams, QoEParams
from functions import channel_generate, qoe_mmf_low_complexity, baselines, jain_fairness

os.makedirs("results", exist_ok=True)

snrdB = 20.0
Pt = 10.0 ** (snrdB / 10.0)
K_su = 2
N_t = 2
N_channel = 200
Pt_PU = 1.0
N_alpha = 50
rd = RDParams()
qoe_params = QoEParams()
rng = np.random.default_rng(42)

R_req_list = np.arange(0.1, 2.05, 0.1)
n_req = len(R_req_list)

sigma_SU = [1.0] * K_su
P_SU = np.full(K_su, Pt / K_su)
H_all, h_PU_all = channel_generate(N_t, K_su, N_channel, sigma_SU, 1.0, rng)

mmf_rsma = np.zeros(n_req)
mmf_oma  = np.zeros(n_req)
mmf_noma = np.zeros(n_req)
pu_rate  = np.zeros(n_req)

for ir, R_req in enumerate(R_req_list):
    print(f"R_PU_req = {R_req:.1f} ...", end=" ", flush=True)
    acc_r = acc_o = acc_no = acc_pu = 0.0

    for n in range(N_channel):
        H_SU = H_all[:, :, n]
        h_PU = h_PU_all[:, :, n].ravel()

        _, _, mmf_r, _, _, R_PU_r = qoe_mmf_low_complexity(
            H_SU, h_PU, P_SU, Pt_PU, R_req, rd, qoe_params, N_alpha
        )
        mmf_o, mmf_no, _, _, _, _ = baselines(
            H_SU, h_PU, P_SU, Pt_PU, R_req, rd, qoe_params
        )
        acc_r  += mmf_r
        acc_o  += mmf_o
        acc_no += mmf_no
        acc_pu += R_PU_r

    mmf_rsma[ir] = acc_r  / N_channel
    mmf_oma[ir]  = acc_o  / N_channel
    mmf_noma[ir] = acc_no / N_channel
    pu_rate[ir]  = acc_pu / N_channel
    print(f"MMF={mmf_rsma[ir]:.3f}  PU_rate={pu_rate[ir]:.3f}")

# Plot
fig, axes = plt.subplots(2, 1, figsize=(7, 7))

ax = axes[0]
ax.plot(R_req_list, mmf_rsma, "-o",  lw=1.8, ms=6, label="CR-RSMA")
ax.plot(R_req_list, mmf_oma,  "--^", lw=1.8, ms=6, label="OMA")
ax.plot(R_req_list, mmf_noma, "--d", lw=1.8, ms=6, label="NOMA")
ax.set_xlabel(r"$R_{PU,req}$ (bps/Hz)", fontsize=12)
ax.set_ylabel("Max-Min QoE (MOS)", fontsize=12)
ax.set_title(f"Scenario 2: QoE vs CR Threshold  (SNR={snrdB:.0f} dB)", fontsize=12)
ax.legend(fontsize=11, loc="upper right")
ax.set_ylim(0, 5.5)
ax.grid(True)

ax = axes[1]
ax.plot(R_req_list, pu_rate,    "-s", lw=1.8, ms=6, color="tab:blue",   label="CR-RSMA PU rate")
ax.plot(R_req_list, R_req_list, "k--", lw=1.2,                          label=r"$R_{PU,req}$")
ax.set_xlabel(r"$R_{PU,req}$ (bps/Hz)", fontsize=12)
ax.set_ylabel("Average PU Rate (bps/Hz)", fontsize=12)
ax.set_title("PU Rate vs CR Threshold", fontsize=12)
ax.legend(fontsize=11)
ax.grid(True)

fig.tight_layout()
fig.savefig("results/Scenario2_QoE_vs_Ith.png", dpi=150)
print("Saved results/Scenario2_QoE_vs_Ith.png")
