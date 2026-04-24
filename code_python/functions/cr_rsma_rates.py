"""
cr_rsma_rates.py
Compute achievable rates for Uplink CR-RSMA.

System model (K_su SUs + 1 PU, N_t BS antennas):
  y = h_PU * sqrt(P_PU) * s_PU
    + sum_k h_SU_k * (sqrt(alpha_k * P_k) * s_{k,1}
                     + sqrt((1-alpha_k)*P_k) * s_{k,2})
    + n,   n ~ CN(0, I)

Decoding order at BS (SIC):
  1. Stream-1 of each SU  (treat stream-2 and other stream-1s as noise)
  2. PU message           (stream-1s cancelled)
  3. Stream-2 of each SU  (stream-1s and PU cancelled)

CR constraint: total interference from stream-2 on PU <= tau.
  tau = P_PU * ||h_PU||^2 / (2^R_PU_req - 1) - 1

Parameters
----------
H_SU    : ndarray (N_t, K_su)
h_PU    : ndarray (N_t,)
alpha   : ndarray (K_su,)  power-split fractions [0,1]
P_SU    : ndarray (K_su,)  SU transmit powers
P_PU    : float            PU transmit power
R_PU_req: float            PU minimum required rate

Returns
-------
R_SU1    : ndarray (K_su,)  stream-1 (BL) rates
R_SU2    : ndarray (K_su,)  stream-2 (EL) rates
R_PU     : float            PU achievable rate
R_total  : ndarray (K_su,)  R_SU1 + R_SU2
tau      : float            CR interference budget
alpha_cr : ndarray (K_su,)  alpha after CR clipping
"""
import numpy as np


def cr_rsma_rates(
    H_SU: np.ndarray,
    h_PU: np.ndarray,
    alpha: np.ndarray,
    P_SU: np.ndarray,
    P_PU: float,
    R_PU_req: float,
) -> tuple:

    N_t, K_su = H_SU.shape
    alpha = np.asarray(alpha, dtype=float).copy()
    P_SU = np.asarray(P_SU, dtype=float)
    h_PU = h_PU.ravel()  # ensure 1-D

    # ---- CR interference budget ----
    epsilon_PU = 2.0 ** R_PU_req - 1.0
    tau = max(P_PU * np.linalg.norm(h_PU) ** 2 / epsilon_PU - 1.0, 0.0)

    # ---- Enforce CR constraint ----
    # Distribute tau equally; clip alpha from below per user
    tau_per_su = tau / K_su
    alpha_cr = alpha.copy()
    for k in range(K_su):
        cross_gain = np.abs(h_PU.conj() @ H_SU[:, k]) ** 2
        if cross_gain > 1e-15:
            alpha_min_k = 1.0 - tau_per_su / (P_SU[k] * cross_gain)
            alpha_min_k = max(alpha_min_k, 0.0)
            alpha_cr[k] = max(alpha_cr[k], alpha_min_k)
    alpha_cr = np.clip(alpha_cr, 0.0, 1.0)

    # ---- SINR for stream-1 and stream-2 ----
    # MRC direction for SU-k: g_k = h_SU_k / ||h_SU_k||
    h_norms = np.linalg.norm(H_SU, axis=0)  # (K_su,)

    R_SU1 = np.zeros(K_su)
    R_SU2 = np.zeros(K_su)

    for k in range(K_su):
        h_k = H_SU[:, k]
        g_k = h_k / (h_norms[k] + 1e-30)

        # -- Stream-1 SINR --
        signal1 = alpha_cr[k] * P_SU[k] * h_norms[k] ** 2
        # Interference: PU + all stream-2s + stream-1s of other SUs
        interf1 = P_PU * np.abs(g_k.conj() @ h_PU) ** 2
        for j in range(K_su):
            interf1 += (1.0 - alpha_cr[j]) * P_SU[j] * np.abs(g_k.conj() @ H_SU[:, j]) ** 2
        for j in range(K_su):
            if j != k:
                interf1 += alpha_cr[j] * P_SU[j] * np.abs(g_k.conj() @ H_SU[:, j]) ** 2
        SINR1 = signal1 / (interf1 + 1.0)
        R_SU1[k] = np.log2(1.0 + SINR1)

        # -- Stream-2 SINR (after SIC: stream-1s and PU cancelled) --
        signal2 = (1.0 - alpha_cr[k]) * P_SU[k] * h_norms[k] ** 2
        interf2 = 0.0
        for j in range(K_su):
            if j != k:
                interf2 += (1.0 - alpha_cr[j]) * P_SU[j] * np.abs(g_k.conj() @ H_SU[:, j]) ** 2
        SINR2 = signal2 / (interf2 + 1.0)
        R_SU2[k] = np.log2(1.0 + SINR2)

    # ---- PU rate (stream-1s cancelled, stream-2s still present) ----
    g_PU = h_PU / (np.linalg.norm(h_PU) + 1e-30)
    signal_PU = P_PU * np.linalg.norm(h_PU) ** 2
    interf_PU = sum(
        (1.0 - alpha_cr[k]) * P_SU[k] * np.abs(g_PU.conj() @ H_SU[:, k]) ** 2
        for k in range(K_su)
    )
    SINR_PU = signal_PU / (interf_PU + 1.0)
    R_PU = np.log2(1.0 + SINR_PU)

    R_total = R_SU1 + R_SU2
    return R_SU1, R_SU2, R_PU, R_total, tau, alpha_cr
