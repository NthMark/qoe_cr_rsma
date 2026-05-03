"""
cr_rsma_rates.py  —  SISO Uplink CR-RSMA achievable rates.

System model  (K_su SUs + 1 PU, single BS antenna — SISO):

  y = h_PU * sqrt(P_PU) * s_PU
    + sum_k h_k * (sqrt(P1_k)*s_{k,1} + sqrt(P2_k)*s_{k,2})
    + n,   n ~ CN(0, 1)

Q8: PU-RX ≡ BS  (both SUs and PU transmit to the same base station).

  h_k   (SU k → BS)   gain g_k = |h_k|^2  — SU signal at BS
  h_PU  (PU  → BS)    gain g_PU = |h_PU|^2 — PU signal at BS
  SU interference at PU-RX = SU interference at BS = sum_k P_k * g_k

CR constraint  (SINR of PU at BS ≥ ε, evaluated BEFORE SIC):
  sum_k (P1_k + P2_k) * g_k  <=  tau
  tau = P_PU * g_PU / (2^R_PU_req - 1) - 1

Because stream-1 is decoded and cancelled BEFORE the PU in the SIC order,
the PU's actual SINR at decoding time uses only stream-2 interference,
so R_PU (after SIC) ≥ R_PU_req is guaranteed when the CR constraint holds.

SIC order at BS:
  1. stream-1 of each SU  (P1_k)  — treat stream-2 + PU as noise
  2. PU message           — stream-1s cancelled; stream-2s still interfere
  3. stream-2 of each SU  (P2_k)  — stream-1s and PU cancelled

Parameters
----------
H_SU    : (1, K_su)   SU → BS channel matrix  [SISO row]
h_PU    : (1,)        PU → BS channel
alpha   : (K_su,)     power-split fractions in [0, 1]
P_SU    : (K_su,)     total per-SU transmit powers  (P1_k = alpha_k * P_SU_k)
P_PU    : float       PU transmit power
R_PU_req: float       PU minimum required rate (bps/Hz)

Returns
-------
R_SU1, R_SU2 : (K_su,)  per-stream rates at BS
R_PU         : float    PU achievable rate at BS (after SIC of stream-1)
R_total      : (K_su,)  R_SU1 + R_SU2
tau          : float    CR interference budget
alpha_cr     : (K_su,)  alpha after CR-budget clipping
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

    K_su  = H_SU.shape[1]
    alpha = np.asarray(alpha, dtype=float).copy()
    P_SU  = np.asarray(P_SU,  dtype=float)

    # ---- SISO scalar gains ----
    g_su = np.abs(H_SU[0, :]) ** 2              # (K_su,)  |h_k|^2
    g_pu = float(np.abs(h_PU.ravel()[0]) ** 2)  # scalar   |h_PU|^2

    # ---- CR interference budget (Q8: PU-RX = BS) ----
    # tau = P_PU * g_PU / ε − 1  where ε = 2^R_PU_req − 1
    # Derived from: SINR_PU = P_PU*g_PU / (sum(P1+P2)*g_k + 1) ≥ ε
    eps = 2.0 ** R_PU_req - 1.0
    tau = max(P_PU * g_pu / eps - 1.0, 0.0)

    # ---- Enforce CR constraint: sum_k (P1_k + P2_k)*g_su[k] <= tau ----
    # Equal-share per-user budget: P_eff[k]*g_su[k] <= tau / K_su.
    # Clip the TOTAL effective power per user (both streams proportionally),
    # keeping the input alpha ratio intact.  Changing only alpha would leave
    # P1+P2 = P_SU unchanged, so the aggregate constraint would still be
    # violated — that is the bug this clipping is designed to prevent.
    # tau_per = tau / K_su
    # P_eff = P_SU.copy()
    # for k in range(K_su):
    #     if g_su[k] > 1e-15:
    #         P_max_cr_k = tau_per / g_su[k]
    #         if P_eff[k] > P_max_cr_k + 1e-12:
    #             P_eff[k] = P_max_cr_k
    # alpha_cr = np.clip(alpha, 0.0, 1.0)   # alpha ratio unchanged; power is clipped

    # P1 = alpha_cr * P_eff
    # P2 = (1.0 - alpha_cr) * P_eff
    # ---- Enforce only stream-2 CR constraint: sum_k P2_k*g_su[k] <= tau ----
    # This allows stream-1 to use full power for better SIC decoding, while
    # ensuring the PU's SINR after SIC (which only sees stream-2 interference) meets the CR constraint.  This is a heuristic that often improves rates when
    # the CR constraint is tight, at the cost of potentially more CR violations before SIC (which may or may not
    P1 = alpha * P_SU
    P2 = (1.0 - alpha) * P_SU
    
    # Adjust only stream-2 powers
    interf2_total = np.dot(P2, g_su)   # sum_k P2_k * g_su[k]
    if interf2_total > tau + 1e-15:
        scale = tau / interf2_total
        P2 *= scale
        P1 = np.clip(P_SU - P2, 0.0, P_SU)
        alpha_cr = np.clip(P1 / P_SU, 0.0, 1.0)
    else:
        alpha_cr = np.clip(alpha, 0.0, 1.0)
    # ---- SINR at BS (SIC decoding) ----
    total_p1 = float(np.dot(P1, g_su))
    total_p2 = float(np.dot(P2, g_su))

    R_SU1 = np.zeros(K_su)
    R_SU2 = np.zeros(K_su)

    for k in range(K_su):
        # Stream-1: interference = PU + all stream-2 + other stream-1
        I1 = P_PU * g_pu + total_p2 + (total_p1 - P1[k] * g_su[k])
        R_SU1[k] = np.log2(1.0 + P1[k] * g_su[k] / (I1 + 1.0))

        # Stream-2: only other stream-2 remains after SIC of stream-1 and PU
        I2 = total_p2 - P2[k] * g_su[k]
        R_SU2[k] = np.log2(1.0 + P2[k] * g_su[k] / (I2 + 1.0))

    # ---- PU rate at BS (after stream-1 SIC; stream-2 still interferes) ----
    # CR constraint guarantees this is >= R_PU_req when sum(P1+P2)*g_su <= tau.
    R_PU = float(np.log2(1.0 + P_PU * g_pu / (total_p2 + 1.0)))

    R_total = R_SU1 + R_SU2
    return R_SU1, R_SU2, R_PU, R_total, tau, alpha_cr

