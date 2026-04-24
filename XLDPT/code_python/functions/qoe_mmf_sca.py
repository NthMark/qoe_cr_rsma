"""
qoe_mmf_sca.py
Coordinate-ascent (SCA-inspired) Max-Min Fair QoE optimizer.
Uses adaptive step size and per-coordinate improvement.
"""
import numpy as np
from .cr_rsma_rates import cr_rsma_rates
from .psnr_from_rate import psnr_from_rate
from .psnr_to_mos import psnr_to_mos
from config import RDParams, QoEParams


def qoe_mmf_sca(
    H_SU: np.ndarray,
    h_PU: np.ndarray,
    P_SU: np.ndarray,
    P_PU: float,
    R_PU_req: float,
    rd: RDParams,
    qoe_params: QoEParams,
    tolerance: float = 1e-3,
    max_iter: int = 100,
) -> tuple:
    """
    Returns
    -------
    alpha_opt : ndarray (K_su,)
    QoE_vals  : ndarray (K_su,)
    MMF_QoE   : float
    R_SU1_opt : ndarray (K_su,)
    R_SU2_opt : ndarray (K_su,)
    R_PU_opt  : float
    """
    K_su = H_SU.shape[1]
    h_PU_flat = h_PU.ravel()
    N_cands = 40

    def _mmf(alpha):
        R1, R2, _, _, _, alpha_cr = cr_rsma_rates(
            H_SU, h_PU_flat, alpha, P_SU, P_PU, R_PU_req
        )
        mos = psnr_to_mos(psnr_from_rate(R1 + R2, rd), qoe_params)
        return float(np.min(mos)), alpha_cr

    # Initialise
    alpha = 0.5 * np.ones(K_su)
    mmf_prev, alpha = _mmf(alpha)

    delta = 0.05  # step size

    for _ in range(max_iter):
        alpha_new = alpha.copy()
        for k in range(K_su):
            best_ak = alpha[k]
            best_obj = -np.inf
            for da in np.linspace(-delta, delta, N_cands):
                ak_try = np.clip(alpha[k] + da, 0.0, 1.0)
                alpha_try = alpha.copy()
                alpha_try[k] = ak_try
                val, alpha_cr = _mmf(alpha_try)
                if val > best_obj:
                    best_obj = val
                    best_ak = alpha_cr[k]
            alpha_new[k] = best_ak

        mmf_curr, alpha_new = _mmf(alpha_new)

        if abs(mmf_curr - mmf_prev) <= tolerance:
            if mmf_curr >= mmf_prev:
                alpha = alpha_new
            break

        if mmf_curr >= mmf_prev:
            alpha = alpha_new
            mmf_prev = mmf_curr

        delta *= 0.95

    # Final evaluation
    R_SU1_opt, R_SU2_opt, R_PU_opt, _, _, alpha_opt = cr_rsma_rates(
        H_SU, h_PU_flat, alpha, P_SU, P_PU, R_PU_req
    )
    psnr_opt = psnr_from_rate(R_SU1_opt + R_SU2_opt, rd)
    QoE_vals = psnr_to_mos(psnr_opt, qoe_params)
    MMF_QoE = float(np.min(QoE_vals))

    return alpha_opt, QoE_vals, MMF_QoE, R_SU1_opt, R_SU2_opt, R_PU_opt
