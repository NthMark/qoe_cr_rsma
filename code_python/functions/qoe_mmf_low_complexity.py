"""
qoe_mmf_low_complexity.py
Low-complexity grid-search Max-Min Fair QoE optimizer for Uplink CR-RSMA.

For K_su=2: 2D grid over (alpha_1, alpha_2) in [0,1]^2.
For K_su>2: coordinate-descent over each alpha_k.

No external solver required.
"""
import numpy as np

from .video_svc import compute_frame_psnr, decode_received
from .cr_rsma_rates import cr_rsma_rates
from .psnr_from_rate import psnr_from_rate
from .psnr_to_mos import psnr_to_mos
from config import Config, RDParams, QoEParams

def qoe_mmf_low_complexity(
    H_SU: np.ndarray,
    h_PU: np.ndarray,
    P_SU: np.ndarray,
    P_PU: float,
    R_PU_req: float,
    rd: RDParams,
    qoe_params: QoEParams,
    user_video_paths: list,
    index =0,
    N_alpha: int = 50,
    debug: bool = False,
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

    # Determine if real video paths are provided for all SUs. If the caller
    # passed a longer list (e.g., including a PU video), only consider the
    # first `K_su` entries as SU video paths.
    using_video_frames = user_video_paths is not None and len(user_video_paths) >= K_su
    vp_list = list(user_video_paths)[:K_su] if using_video_frames else None

    # CR tau
    eps = 2.0 ** R_PU_req - 1.0
    tau = max(P_PU * np.linalg.norm(h_PU_flat) ** 2 / eps - 1.0, 0.0)
    #check shape of h_PU_flat and H_SU
    if debug:
        print(f"[qoe_debug] h_PU_flat shape: {h_PU_flat.conj().shape}")
        print(f"[qoe_debug] H_SU shape: {H_SU[:, 0].shape}")
        print(f"[qoe_debug] P_PU: {P_PU}, R_PU_req: {R_PU_req}, tau: {tau:.4f}")
    # Pre-compute cross-channel gains for CR check
    cross_gains = np.array([
        np.abs(h_PU_flat.conj() @ H_SU[:, k]) ** 2
        for k in range(K_su)
    ])

    alpha_grid = np.linspace(0.0, 1.0, N_alpha)
    best_MMF = -np.inf
    alpha_opt = 0.5 * np.ones(K_su)
    if debug:
        # Estimate per-user minimum alpha required by the CR budget (same logic
        # as `cr_rsma_rates`) to help diagnose why alpha often saturates to 1.0.
        tau_per_su = tau / K_su if K_su > 0 else 0.0
        small = 1e-30
        alpha_min_est = np.maximum(
            1.0 - (tau_per_su) / (P_SU * (cross_gains + small)), 0.0
        )
        print(f"[qoe_debug] tau={tau:.4f}, tau_per_su={tau_per_su:.4f}")
        print(f"[qoe_debug] cross_gains={cross_gains}")
        print(f"[qoe_debug] P_SU={P_SU}")
        print(f"[qoe_debug] alpha_min_est={alpha_min_est}")

    def _eval(alpha_try):
        # CR feasibility check
        cr_interf = np.sum((1.0 - alpha_try) * P_SU * cross_gains)
        if cr_interf > tau + 1e-9:
            #print cross gains 
            # print(f"[qoe_debug] cross_gains={cross_gains}")
            # print(f"[qoe_debug] CR infeasible: interf={cr_interf:.4f} > tau={tau:.4f} for alpha={alpha_try}")
            return -np.inf, alpha_try
        R1, R2, R_PU, _, _, alpha_cr = cr_rsma_rates(
            H_SU, h_PU_flat, alpha_try, P_SU, P_PU, R_PU_req
        )
        # If video frames are not available for SUs, fall back to rate->PSNR
        # proxy. Otherwise evaluate per-user PSNR (single frame index) and
        # map to MOS.
        if not using_video_frames:
            psnr_arr = psnr_from_rate(R1 + R2, rd)
            mos_arr = psnr_to_mos(psnr_arr, qoe_params)
            return float(np.min(mos_arr)), alpha_cr

        mos_list = []
        for k in range(len(P_SU)):
            vp = vp_list[k]
            recv_path, layer = decode_received(R1[k] + R2[k], vp)
            psnr_frame = compute_frame_psnr(vp["original"], recv_path, index)
            mos_val = psnr_to_mos(np.array([psnr_frame]), qoe_params)[0]
            mos_list.append(float(mos_val))
        # If a PU video was appended after the SU paths, evaluate it too.
        if user_video_paths is not None and len(user_video_paths) > K_su:
            try:
                vp_pu = list(user_video_paths)[K_su]
                recv_path, layer = decode_received(R_PU, vp_pu)
                psnr_frame = compute_frame_psnr(vp_pu["original"], recv_path, index)
                mos_val = psnr_to_mos(np.array([psnr_frame]), qoe_params)[0]
                mos_list.append(float(mos_val))
            except Exception:
                # Best-effort: skip PU evaluation on error.
                pass
        
        return float(np.min(mos_list)), alpha_cr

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
    # Prefer real-frame PSNR -> MOS if video paths are provided; otherwise fall back
    # to the rate->PSNR proxy.
    if using_video_frames:
        QoE_list = []
        for k in range(K_su):
            try:
                vp = vp_list[k]
            except Exception:
                vp = None

            if vp is None:
                # fallback to rate-based mapping for all users
                psnr_opt = psnr_from_rate(R_SU1_opt + R_SU2_opt, rd)
                QoE_vals = psnr_to_mos(psnr_opt, qoe_params)
                MMF_QoE = float(np.min(QoE_vals))
                break

            recv_path, layer = decode_received(R_SU1_opt[k] + R_SU2_opt[k], vp)
            psnr_frame = compute_frame_psnr(vp["original"], recv_path, index)
            mos_val = psnr_to_mos(np.array([psnr_frame]), qoe_params)[0]
            QoE_list.append(float(mos_val))

        else:
            QoE_vals = np.array(QoE_list)
            MMF_QoE = float(np.min(QoE_vals))
    else:
        psnr_opt = psnr_from_rate(R_SU1_opt + R_SU2_opt, rd)
        QoE_vals = psnr_to_mos(psnr_opt, qoe_params)
        MMF_QoE = float(np.min(QoE_vals))

    return alpha_opt, QoE_vals, MMF_QoE, R_SU1_opt, R_SU2_opt, R_PU_opt
