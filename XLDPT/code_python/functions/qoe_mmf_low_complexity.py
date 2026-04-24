"""
qoe_mmf_low_complexity.py
Low-complexity grid-search Max-Min Fair QoE optimizer for Uplink CR-RSMA.

For K_su=2: 2D grid over (alpha_1, alpha_2) in [0,1]^2.
For K_su>2: coordinate-descent over each alpha_k.

No external solver required.
"""
import numpy as np
from .cr_rsma_rates import cr_rsma_rates
from .psnr_from_rate import psnr_from_rate
from .psnr_to_mos import psnr_to_mos
from config import RDParams, QoEParams


def qoe_mmf_low_complexity(
    H_SU: np.ndarray,
    h_PU: np.ndarray,
    P_SU: np.ndarray,
    P_PU: float,
    R_PU_req: float,
    rd: RDParams,
    qoe_params: QoEParams,
    N_alpha: int = 50,
) -> tuple:
    """
    Returns
    -------
    alpha_opt : ndarray (K_su,)
    QoE_vals  : ndarray (K_su,)   MOS per user
    MMF_QoE   : float             min MOS
    R_SU1_opt : ndarray (K_su,)
    R_SU2_opt : ndarray (K_su,)
    R_PU_opt  : float
    """
    K_su = H_SU.shape[1]
    h_PU_flat = h_PU.ravel()

    # CR tau
    eps = 2.0 ** R_PU_req - 1.0
    tau = max(P_PU * np.linalg.norm(h_PU_flat) ** 2 / eps - 1.0, 0.0)

    # Pre-compute cross-channel gains for CR check
    cross_gains = np.array([
        np.abs(h_PU_flat.conj() @ H_SU[:, k]) ** 2
        for k in range(K_su)
    ])

    alpha_grid = np.linspace(0.0, 1.0, N_alpha)
    best_MMF = -np.inf
    alpha_opt = 0.5 * np.ones(K_su)

    def _eval(alpha_try):
        # CR feasibility check
        cr_interf = np.sum((1.0 - alpha_try) * P_SU * cross_gains)
        if cr_interf > tau + 1e-9:
            return -np.inf, alpha_try
        R1, R2, _, _, _, alpha_cr = cr_rsma_rates(
            H_SU, h_PU_flat, alpha_try, P_SU, P_PU, R_PU_req
        )
        psnr = psnr_from_rate(R1 + R2, rd)
        mos = psnr_to_mos(psnr, qoe_params)
        return float(np.min(mos)), alpha_cr

    if K_su == 2:
        for a0 in alpha_grid:
            for a1 in alpha_grid:
                alpha_try = np.array([a0, a1])
                val, alpha_cr = _eval(alpha_try)
                if val > best_MMF:
                    best_MMF = val
                    alpha_opt = alpha_cr
    else:
        # Coordinate descent
        alpha_try = 0.5 * np.ones(K_su)
        for _ in range(20):
            for k in range(K_su):
                best_ak = alpha_try[k]
                best_obj = -np.inf
                for ak in alpha_grid:
                    alpha_try[k] = ak
                    val, alpha_cr = _eval(alpha_try.copy())
                    if val > best_obj:
                        best_obj = val
                        best_ak = alpha_cr[k]
                alpha_try[k] = best_ak
        alpha_opt = alpha_try

    # Final evaluation
    R_SU1_opt, R_SU2_opt, R_PU_opt, _, _, alpha_opt = cr_rsma_rates(
        H_SU, h_PU_flat, alpha_opt, P_SU, P_PU, R_PU_req
    )
    psnr_opt = psnr_from_rate(R_SU1_opt + R_SU2_opt, rd)
    QoE_vals = psnr_to_mos(psnr_opt, qoe_params)
    MMF_QoE = float(np.min(QoE_vals))

    return alpha_opt, QoE_vals, MMF_QoE, R_SU1_opt, R_SU2_opt, R_PU_opt
