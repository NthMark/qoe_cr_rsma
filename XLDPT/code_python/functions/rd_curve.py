"""rd_curve.py — Data-driven characteristic R-D function (piecewise linear).

Implements the two-step procedure:

  1. Discrete construction from sorted packet list:
       D_k[m] = D_k[m-1] - |Δd_{I_k^{-1}(m), k}|
       R_k[m] = R_k[m-1] + Δr_{I_k^{-1}(m), k}

  2. Continuous interpolation:
       D_k(γ_k) = (D_k[i+1] - D_k[i]) / (R_k[i+1] - R_k[i]) * (γ_k - R_k[i]) + D_k[i]
       for  R_k[i] ≤ γ_k ≤ R_k[i+1]

Packet ordering: sorted by bang-per-buck (|Δd| / Δr) descending → optimal
operational R-D curve (convex hull lower bound).
"""
import numpy as np


# ---------------------------------------------------------------------------
# Utility conversions
# ---------------------------------------------------------------------------

def mse_from_psnr(psnr_db: float, peak: float = 255.0) -> float:
    """PSNR (dB) → MSE."""
    return peak ** 2 / (10 ** (psnr_db / 10))


def psnr_from_mse(mse, peak: float = 255.0) -> np.ndarray:
    """MSE → PSNR (dB). Safe against zero/negative MSE."""
    mse = np.maximum(np.asarray(mse, dtype=float), 1e-12)
    return 10.0 * np.log10(peak ** 2 / mse)


# ---------------------------------------------------------------------------
# Step 1 — generate synthetic SVC packet data
# ---------------------------------------------------------------------------

def generate_svc_packets(
    n_bl: int = 10,
    n_el: int = 20,
    R_bl_total: float = 0.5,
    R_el_total: float = 1.5,
    PSNR_min: float = 18.0,
    PSNR_bl: float = 38.0,
    PSNR_max: float = 48.0,
    seed: int = 42,
):
    """Generate a synthetic SVC packet list (Δr, Δd) for one user.

    BL packets cover the coarse quality layer; EL packets refine it.
    Each layer is split randomly (Dirichlet) then sorted by |Δd|/Δr
    so that the most valuable packets come first.

    Parameters
    ----------
    n_bl, n_el      : number of packets per layer
    R_bl_total      : total BL rate budget  (bps/Hz)
    R_el_total      : total EL rate budget  (bps/Hz)
    PSNR_min        : PSNR with no data received        (dB)
    PSNR_bl         : PSNR after all BL packets decoded (dB)
    PSNR_max        : PSNR after BL + EL fully decoded  (dB)
    seed            : RNG seed for reproducibility

    Returns
    -------
    delta_r : (n_bl+n_el,) rate increment per packet  [bps/Hz]
    delta_d : (n_bl+n_el,) |distortion reduction| per packet [MSE units]
    D0      : float — initial distortion  (MSE, no packets received)
    """
    rng = np.random.default_rng(seed)

    D0   = mse_from_psnr(PSNR_min)   # distortion with zero rate
    D_bl = mse_from_psnr(PSNR_bl)    # distortion after full BL
    D_el = mse_from_psnr(PSNR_max)   # distortion after full BL + EL

    # --- BL layer (high-priority) ---
    bl_r_w = rng.dirichlet(np.ones(n_bl))
    bl_d_w = rng.dirichlet(np.ones(n_bl))
    bl_dr  = bl_r_w * R_bl_total
    bl_dd  = bl_d_w * (D0 - D_bl)      # all positive reductions

    # --- EL layer (low-priority) ---
    el_r_w = rng.dirichlet(np.ones(n_el))
    el_d_w = rng.dirichlet(np.ones(n_el))
    el_dr  = el_r_w * R_el_total
    el_dd  = el_d_w * (D_bl - D_el)

    # Sort each layer by bang-per-buck descending
    bl_ord = np.argsort(-(bl_dd / bl_dr))
    el_ord = np.argsort(-(el_dd / el_dr))

    delta_r = np.concatenate([bl_dr[bl_ord], el_dr[el_ord]])
    delta_d = np.concatenate([bl_dd[bl_ord], el_dd[el_ord]])

    return delta_r, delta_d, D0


# ---------------------------------------------------------------------------
# Step 1 — build discrete R-D curve
# ---------------------------------------------------------------------------

def build_rd_discrete(delta_r, delta_d, D0: float):
    """Build the discrete R-D curve from a sorted packet list.

    Implements:
        D_k[m] = D_k[m-1] - |Δd_m|
        R_k[m] = R_k[m-1] + Δr_m

    Parameters
    ----------
    delta_r : (M,) rate increment per packet (sorted by priority)
    delta_d : (M,) |distortion reduction| per packet
    D0      : float — distortion before receiving any packet

    Returns
    -------
    R_arr : (M+1,) cumulative rate points
    D_arr : (M+1,) distortion at each operating point
    """
    delta_r = np.asarray(delta_r, dtype=float)
    delta_d = np.abs(np.asarray(delta_d, dtype=float))
    M = len(delta_r)

    R_arr = np.empty(M + 1)
    D_arr = np.empty(M + 1)
    R_arr[0] = 0.0
    D_arr[0] = D0

    for m in range(M):
        R_arr[m + 1] = R_arr[m] + delta_r[m]
        D_arr[m + 1] = D_arr[m] - delta_d[m]

    return R_arr, D_arr


# ---------------------------------------------------------------------------
# Step 2 — continuous R-D interpolation
# ---------------------------------------------------------------------------

def rd_interpolate(gamma_k, R_arr, D_arr) -> np.ndarray:
    """Piecewise-linear interpolation of the R-D curve.

    Implements:
        D_k(γ_k) = (D_k[i+1] - D_k[i]) / (R_k[i+1] - R_k[i])
                   * (γ_k - R_k[i])  +  D_k[i]
        for  R_k[i] ≤ γ_k ≤ R_k[i+1]

    Uses np.interp which clamps γ outside [R_arr[0], R_arr[-1]].
    """
    return np.interp(gamma_k, R_arr, D_arr)


# ---------------------------------------------------------------------------
# Combined convenience function: rate → PSNR via data-driven curve
# ---------------------------------------------------------------------------

def psnr_from_rd_curve(R, R_arr, D_arr, peak: float = 255.0) -> np.ndarray:
    """Compute PSNR(R) using the pre-built piecewise-linear R-D curve.

    Parameters
    ----------
    R      : float or ndarray — rate (bps/Hz)
    R_arr  : (M+1,) rate operating points  (from build_rd_discrete)
    D_arr  : (M+1,) distortion points      (from build_rd_discrete)
    peak   : pixel peak value (255 for 8-bit)

    Returns
    -------
    psnr : ndarray — PSNR in dB
    """
    D = rd_interpolate(np.asarray(R, dtype=float), R_arr, D_arr)
    return psnr_from_mse(D, peak)


# ---------------------------------------------------------------------------
# Build a ready-to-use curve from SVCPacketParams (convenience wrapper)
# ---------------------------------------------------------------------------

def build_user_rd_curve(
    n_bl: int = 10,
    n_el: int = 20,
    R_bl_total: float = 0.5,
    R_el_total: float = 1.5,
    PSNR_min: float = 18.0,
    PSNR_bl: float = 38.0,
    PSNR_max: float = 48.0,
    seed: int = 42,
):
    """One-shot: generate packets → build discrete curve → return arrays.

    Returns
    -------
    R_arr : (M+1,) cumulative rate points
    D_arr : (M+1,) distortion points
    """
    delta_r, delta_d, D0 = generate_svc_packets(
        n_bl=n_bl, n_el=n_el,
        R_bl_total=R_bl_total, R_el_total=R_el_total,
        PSNR_min=PSNR_min, PSNR_bl=PSNR_bl, PSNR_max=PSNR_max,
        seed=seed,
    )
    return build_rd_discrete(delta_r, delta_d, D0)
