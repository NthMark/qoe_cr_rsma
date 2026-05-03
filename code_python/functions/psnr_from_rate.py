"""psnr_from_rate.py  —  Rate → PSNR mapping.

Provides two modes:
 - analytic log model using `RDParams`: PSNR(R) = alpha*ln(R) + beta
 - data-driven piecewise-linear R-D curve (built from `SVCPacketParams`) when
   `Config().use_rd_curve` is True. The RD curve is cached on first use.
"""
import numpy as np
from config import RDParams, Config

from .rd_curve import build_user_rd_curve, psnr_from_rd_curve


# Module-level cache for the data-driven curve
_rd_cache = None
_cfg = Config()


def _ensure_rd_cache():
    global _rd_cache
    if _rd_cache is None:
        svcp = _cfg.SVC
        R_arr, D_arr = build_user_rd_curve(
            n_bl=svcp.n_bl,
            n_el=svcp.n_el,
            R_bl_total=svcp.R_bl_total,
            R_el_total=svcp.R_el_total,
            PSNR_min=svcp.PSNR_min,
            PSNR_bl=svcp.PSNR_bl,
            PSNR_max=svcp.PSNR_max,
            seed=svcp.seed,
        )
        _rd_cache = (R_arr, D_arr)


def psnr_from_rate(R: np.ndarray, rd: RDParams) -> np.ndarray:
    """
    Map rate(s) to PSNR (dB).

    If `Config().use_rd_curve` is True, the data-driven piecewise-linear
    R-D curve (built from `SVCPacketParams`) is used (cached on first call).
    Otherwise the analytic exponential model is used (legacy behavior).
    """
    R = np.asarray(R, dtype=float)

    if _cfg.use_rd_curve:
        _ensure_rd_cache()
        R_arr, D_arr = _rd_cache
        return psnr_from_rd_curve(R, R_arr, D_arr)

    # Analytic log model: PSNR(R) = alpha * ln(R) + beta
    psnr = np.zeros_like(R)
    idx = R >= rd.R_BL
    psnr[idx] = rd.alpha * np.log(np.maximum(R[idx], 1e-15)) + rd.beta
    return psnr
