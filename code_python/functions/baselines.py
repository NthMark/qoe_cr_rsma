"""
baselines.py
Baseline multi-access schemes for comparison:
  - OMA  (TDMA): each SU gets 1/K time fraction
  - NOMA (ordered SIC from weakest to strongest)
  - SDMA (treat inter-user interference as noise)
"""
import numpy as np
from .psnr_from_rate import psnr_from_rate
from .psnr_to_mos import psnr_to_mos
from config import RDParams, QoEParams


def baselines(
    H_SU: np.ndarray,
    h_PU: np.ndarray,
    P_SU: np.ndarray,
    P_PU: float,
    R_PU_req: float,
    rd: RDParams,
    qoe_params: QoEParams,
) -> tuple:
    """
    Returns
    -------
    oma_mmf, noma_mmf, sdma_mmf : float
    oma_qoe, noma_qoe, sdma_qoe : ndarray (K_su,)
    """
    K_su = H_SU.shape[1]
    h_PU_flat = h_PU.ravel()
    P_SU = np.asarray(P_SU)

    # ---- OMA (TDMA) ----
    R_oma = np.array([
        (1.0 / K_su) * np.log2(1.0 + P_SU[k] * np.linalg.norm(H_SU[:, k]) ** 2)
        for k in range(K_su)
    ])
    oma_qoe = psnr_to_mos(psnr_from_rate(R_oma, rd), qoe_params)
    oma_mmf = float(np.min(oma_qoe))

    # ---- NOMA (ordered SIC: decode weakest first) ----
    gains = np.array([P_SU[k] * np.linalg.norm(H_SU[:, k]) ** 2 for k in range(K_su)])
    order = np.argsort(gains)  # weakest first (decoded first = more interference)

    R_noma = np.zeros(K_su)
    for idx, k in enumerate(order):
        h_k = H_SU[:, k]
        g_k = h_k / (np.linalg.norm(h_k) + 1e-30)
        signal = P_SU[k] * np.linalg.norm(h_k) ** 2
        # Interference: PU + stronger SUs not yet decoded
        interf = P_PU * np.abs(g_k.conj() @ h_PU_flat) ** 2
        for j in order[idx + 1:]:
            interf += P_SU[j] * np.abs(g_k.conj() @ H_SU[:, j]) ** 2
        R_noma[k] = np.log2(1.0 + signal / (interf + 1.0))

    noma_qoe = psnr_to_mos(psnr_from_rate(R_noma, rd), qoe_params)
    noma_mmf = float(np.min(noma_qoe))

    # ---- SDMA (treat all IUI as noise) ----
    R_sdma = np.zeros(K_su)
    for k in range(K_su):
        h_k = H_SU[:, k]
        g_k = h_k / (np.linalg.norm(h_k) + 1e-30)
        signal = P_SU[k] * np.linalg.norm(h_k) ** 2
        interf = P_PU * np.abs(g_k.conj() @ h_PU_flat) ** 2
        for j in range(K_su):
            if j != k:
                interf += P_SU[j] * np.abs(g_k.conj() @ H_SU[:, j]) ** 2
        R_sdma[k] = np.log2(1.0 + signal / (interf + 1.0))

    sdma_qoe = psnr_to_mos(psnr_from_rate(R_sdma, rd), qoe_params)
    sdma_mmf = float(np.min(sdma_qoe))

    return oma_mmf, noma_mmf, sdma_mmf, oma_qoe, noma_qoe, sdma_qoe
