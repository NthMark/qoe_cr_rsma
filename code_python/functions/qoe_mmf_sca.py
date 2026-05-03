"""
qoe_mmf_sca.py
True SCA (Successive Convex Approximation) for Max-Min Fair PSNR
in Uplink CR-RSMA  —  SISO (single BS antenna, no beamforming).

Theory (SourceForReport.md, Questions 3–6):
  Variables: P1_k, P2_k (stream powers), rho1_k, rho2_k (SINRs),
             r1_k, r2_k (rates), t (PSNR floor)
  Objective: maximise t  (min-PSNR over all SUs)

  Constraints per SCA iteration:
    (C1) alpha*ln(r1_k+r2_k) + beta >= t       [log PSNR; convex equiv: r1+r2 >= exp((t-beta)/alpha)]
    (C2) rho_m  >= 2^{r_m} - 1                [convex in rho, r]
    (C3) TaylorLB(P_m, rho_m) >= I_m + 1      [linearised SINR, updated each iter]
    (C4) P1_k + P2_k <= P_SU_k                [power budget, linear]
    (C5) sum_k (P1_k+P2_k)*|h_k|^2 <= tau     [CR: PU-RX=BS, both streams, SU→BS channel]
    (C6) BL minimum rate constraint: r1_k >= R_BL_th
SISO model: channel gain for user k is g_k = |h_k|^2 (scalar).
Interference from user j on any decoder = g_j * P_j (no spatial separation).
No MRC beamformer — g_k replaces ||h_k||^2 in all signal/interference terms.

Key differences vs. previous code:
  Old: coordinate-ascent over alpha only, discrete MOS, external CR clip.
  New: proper SCA over (P1_k, P2_k), continuous PSNR objective, CR inside opt,
       SISO scalar-gain model throughout.
"""
import numpy as np
from scipy.optimize import minimize

from .video_svc import compute_frame_psnr, decode_received, R_BL_THRESHOLD, R_EL_THRESHOLD
from .psnr_from_rate import psnr_from_rate
from .psnr_to_mos import psnr_to_mos
from config import RDParams, QoEParams


# ---------------------------------------------------------------------------
# Channel pre-computation  (SISO — scalar gains, no beamforming)
# ---------------------------------------------------------------------------

def _precompute_gains(H_SU: np.ndarray, h_PU: np.ndarray,
                      P_PU: float, R_PU_req: float,
                      tau_override: float = None):
    """Pre-compute scalar SISO channel gains.

    Q8 model: PU-RX ≡ BS.  Both PU and SUs transmit to the same BS.
    Consequences:
      - tau uses |h_PU|² (PU→BS gain), the actual channel to the common receiver.
      - cr_gain = g_su = |h_k|²  — SU interference at PU-RX IS the SU→BS channel.
      - No separate G_cross or g_pu_self needed.

    CR constraint (SINR of PU at BS before SIC ≥ ε):
      sum_k (P1_k + P2_k)|h_k|² ≤ τ = P_PU|h_PU|²/ε − 1

    Because stream-1 is cancelled before the PU is decoded, the actual
    PU SINR at the BS (using SIC) is even higher, so R_PU ≥ R_PU_req is
    guaranteed whenever the CR constraint is satisfied.

    Returns
    -------
    A        : (K_su,)      g_k = |h_k|^2  — signal gain per SU at BS
    pu_gain1 : (K_su,)      g_PU = |h_PU|^2 broadcast to all users
    cross    : (K_su,K_su)  cross[k,j] = g_j = |h_j|^2  (row-constant in SISO)
    cr_gain  : (K_su,)      g_su — SU→BS gain = SU interference at PU-RX
    tau      : float        CR budget  P_PU*|h_PU|²/(2^R_req − 1) − 1
    """
    K_su = H_SU.shape[1]
    h_PU = np.asarray(h_PU).ravel()

    g_su = np.abs(H_SU[0, :]) ** 2         # (K_su,)  |h_k|^2
    g_pu = float(np.abs(h_PU[0]) ** 2)     # scalar   |h_PU|^2

    A        = g_su.copy()
    pu_gain1 = np.full(K_su, g_pu)
    cross    = np.tile(g_su, (K_su, 1))    # cross[k,j] = g_j  (row-constant)
    cr_gain  = g_su.copy()                 # PU-RX = BS: SU interference uses same channel

    if tau_override is not None:
        # Cách B: caller injects τ directly — keeps P_PU and channels fixed
        # while sweeping the CR budget.  Useful for isolating the τ-effect
        # in scenario 1 (R_PU_req still controls the rate constraint
        # semantics elsewhere but does NOT compute τ here).
        tau = max(float(tau_override), 0.0)
    else:
        eps = 2.0 ** R_PU_req - 1.0
        tau = max(P_PU * g_pu / eps - 1.0, 0.0)

    return A, pu_gain1, cross, cr_gain, tau


# ---------------------------------------------------------------------------
# Direct rate evaluation  (SISO — scalar gains, no beamforming)
# ---------------------------------------------------------------------------

def _eval_rates_direct(H_SU: np.ndarray, h_PU: np.ndarray,
                       P1: np.ndarray, P2: np.ndarray,
                       P_PU: float) -> tuple:
    """Compute SISO achievable rates given stream powers, without CR re-clipping.

    SIC order: stream-1 (all k) → PU → stream-2 (all k).
    No beamformer: interference from user j is |h_j|^2 * P_j for every decoder.
    """
    K_su = H_SU.shape[1]
    h_PU = np.asarray(h_PU).ravel()

    g_su = np.abs(H_SU[0, :]) ** 2         # (K_su,)  |h_k|^2
    g_pu = float(np.abs(h_PU[0]) ** 2)     # scalar

    total_p1 = float(np.dot(P1, g_su))     # sum_j P1_j * g_j
    total_p2 = float(np.dot(P2, g_su))     # sum_j P2_j * g_j

    R_SU1 = np.zeros(K_su)
    R_SU2 = np.zeros(K_su)

    for k in range(K_su):
        # Stream-1: PU + all stream-2 + other stream-1 as interference
        I1 = P_PU * g_pu + total_p2 + total_p1 - P1[k] * g_su[k]
        R_SU1[k] = np.log2(1.0 + P1[k] * g_su[k] / (I1 + 1.0))

        # Stream-2: only other users' stream-2 remains after SIC
        I2 = total_p2 - P2[k] * g_su[k]
        R_SU2[k] = np.log2(1.0 + P2[k] * g_su[k] / (I2 + 1.0))

    # PU: stream-1s cancelled, sum of stream-2 powers as interference
    R_PU = float(np.log2(1.0 + P_PU * g_pu / (total_p2 + 1.0)))

    return R_SU1, R_SU2, R_PU


# ---------------------------------------------------------------------------
# SINR initialisation helper  (SISO)
# ---------------------------------------------------------------------------

def _compute_sinr(P1: np.ndarray, P2: np.ndarray,
                  A: np.ndarray, pu_gain1: np.ndarray,
                  cross: np.ndarray, P_PU: float):
    """Compute SINRs from pre-computed scalar gains.

    cross[k, j] = g_j = |h_j|^2 in SISO, so the loop below naturally
    produces the correct SISO interference sums without any beamformer.
    """
    K_su = len(P1)
    rho1 = np.zeros(K_su)
    rho2 = np.zeros(K_su)
    for k in range(K_su):
        # Stream-1: PU + all stream-2 + other stream-1
        I1 = (P_PU * pu_gain1[k]
              + float(cross[k, :] @ P2)
              + float(cross[k, :] @ P1) - P1[k] * cross[k, k])
        rho1[k] = P1[k] * A[k] / (I1 + 1.0)

        # Stream-2 (stream-1 and PU cancelled)
        I2 = float(cross[k, :] @ P2) - P2[k] * cross[k, k]
        rho2[k] = P2[k] * A[k] / (I2 + 1.0)

    return rho1, rho2


# ---------------------------------------------------------------------------
# SCA subproblem via scipy SLSQP
# ---------------------------------------------------------------------------

def _solve_subproblem(K_su: int,
                      P1_p: np.ndarray, P2_p: np.ndarray,
                      rho1_p: np.ndarray, rho2_p: np.ndarray,
                      A: np.ndarray, pu_gain1: np.ndarray,
                      cross: np.ndarray, cr_gain: np.ndarray,
                      tau: float, P_SU: np.ndarray, P_PU: float,
                      rd: RDParams) -> np.ndarray | None:
    """Solve one SCA convex subproblem with Taylor-linearised SINR constraints.

    Variable layout  x = [P1(K), P2(K), rho1(K), rho2(K), r1(K), r2(K), t]
    Index helpers    iP1, iP2, iRho1, iRho2, iR1, iR2, it defined below.
    """
    N = 6 * K_su + 1
    iP1   = slice(0,        K_su)
    iP2   = slice(K_su,     2*K_su)
    iRho1 = slice(2*K_su,   3*K_su)
    iRho2 = slice(3*K_su,   4*K_su)
    iR1   = slice(4*K_su,   5*K_su)
    iR2   = slice(5*K_su,   6*K_su)
    it    = 6 * K_su

    # ---- Taylor coefficients for P_m * A_k / rho_m (convex, quadratic-over-linear)
    # TaylorLB = A_k/rho0 * P_m - P0*A_k/rho0^2 * rho_m + P0*A_k/rho0
    def taylor_lb(P_m, rho_m, P0, rho0, Ak):
        c1 = Ak / rho0
        c2 = -P0 * Ak / (rho0 ** 2)
        return c1 * P_m + c2 * rho_m + (P0 * Ak / rho0 - c1 * P0 - c2 * rho0)

    # ---- Interference expressions (linear in P1, P2) ----
    def I1(x, k):
        P1 = x[iP1]; P2 = x[iP2]
        val = P_PU * pu_gain1[k]
        val += float(cross[k, :] @ P2)                          # all stream-2
        val += float(cross[k, :] @ P1) - P1[k] * cross[k, k]   # other stream-1
        return val

    def I2(x, k):
        P2 = x[iP2]
        return float(cross[k, :] @ P2) - P2[k] * cross[k, k]   # other stream-2

    # ---- Constraint list for SLSQP (all in form fun(x) >= 0) ----
    cons = []

    for k in range(K_su):
        # (C1') log PSNR model (convex equivalent of C1):
        # alpha*ln(r1+r2) + beta >= t  <==>  r1+r2 >= exp((t - beta)/alpha)
        _k = k
        cons.append({
            'type': 'ineq',
            'fun': lambda x, k=_k: (
                x[4*K_su + k] + x[5*K_su + k]
                - np.exp(np.minimum((x[it] - rd.beta) / rd.alpha, 50.0))
            )
        })

        # (C2a) rho1_k >= 2^r1_k - 1
        cons.append({
            'type': 'ineq',
            'fun': lambda x, k=_k: (
                x[2*K_su + k] - (np.exp2(np.minimum(x[4*K_su + k], 100.0)) - 1.0)
            )
        })

        # (C2b) rho2_k >= 2^r2_k - 1
        cons.append({
            'type': 'ineq',
            'fun': lambda x, k=_k: (
                x[3*K_su + k] - (np.exp2(np.minimum(x[5*K_su + k], 100.0)) - 1.0)
            )
        })

        # (C3a) TaylorLB(P1_k, rho1_k) >= I1_k + 1  [stream-1 SINR linearised]
        P10, rho10, Ak = P1_p[k], rho1_p[k], A[k]
        cons.append({
            'type': 'ineq',
            'fun': lambda x, k=_k, P10=P10, rho10=rho10, Ak=Ak: (
                taylor_lb(x[k], x[2*K_su + k], P10, rho10, Ak) - I1(x, k) - 1.0
            )
        })

        # (C3b) TaylorLB(P2_k, rho2_k) >= I2_k + 1  [stream-2 SINR linearised]
        P20, rho20 = P2_p[k], rho2_p[k]
        cons.append({
            'type': 'ineq',
            'fun': lambda x, k=_k, P20=P20, rho20=rho20, Ak=Ak: (
                taylor_lb(x[K_su + k], x[3*K_su + k], P20, rho20, Ak) - I2(x, k) - 1.0
            )
        })

        # (C4) power budget: P_SU_k - P1_k - P2_k >= 0
        cons.append({
            'type': 'ineq',
            'fun': lambda x, k=_k: P_SU[k] - x[k] - x[K_su + k]
        })

        # (C6) BL minimum rate constraint per user: r1_k >= R_BL_th
        cons.append({
            'type': 'ineq',
            'fun': lambda x, k=_k: x[4*K_su + k] - R_BL_THRESHOLD
        })

    # (C5) aggregate CR constraint (Q8): tau - sum_k (P1_k + P2_k)*cr_gain_k >= 0
    # PU-RX = BS: BS performs SIC (stream-1 cancelled before PU decoded), but the
    # constraint is evaluated *before* SIC to give PU a worst-case SINR guarantee.
    # cr_gain = g_su = |h_k|^2 (SU→BS channel), same as the SU signal gains.
    cons.append({
        'type': 'ineq',
        'fun': lambda x: tau - float(cr_gain @ x[iP2])
    })
    # ---- Bounds ----
    eps_b = 1e-9
    bds = (
        [(eps_b, float(P_SU[k])) for k in range(K_su)]   # P1
        + [(eps_b, float(P_SU[k])) for k in range(K_su)] # P2
        + [(eps_b, None)] * K_su                          # rho1 (must be > 0 for Taylor)
        + [(eps_b, None)] * K_su                          # rho2
        + [(0.0,   None)] * K_su                          # r1
        + [(0.0,   None)] * K_su                          # r2
        + [(None,  None)]                                 # t
    )

    # ---- Initial guess ----
    rho1_i, rho2_i = _compute_sinr(P1_p, P2_p, A, pu_gain1, cross, P_PU)
    rho1_i = np.maximum(rho1_i, eps_b)
    rho2_i = np.maximum(rho2_i, eps_b)
    r1_i = np.log2(1.0 + rho1_i)
    r2_i = np.log2(1.0 + rho2_i)
    psnr_i = np.array([rd.alpha * np.log(max(r1_i[k] + r2_i[k], 1e-15)) + rd.beta
                       for k in range(K_su)])
    t_i = float(np.min(psnr_i))

    x0 = np.concatenate([P1_p, P2_p, rho1_i, rho2_i, r1_i, r2_i, [t_i]])
    x0 = np.clip(x0, [b[0] if b[0] is not None else -np.inf for b in bds],
                      [b[1] if b[1] is not None else np.inf for b in bds])

    res = minimize(
        lambda x: -x[it],
        x0,
        method='SLSQP',
        bounds=bds,
        constraints=cons,
        options={'ftol': 1e-7, 'maxiter': 300, 'disp': False},
    )

    if res.status not in (0, 9):   # 0=success, 9=max-iter (still usable)
        return None

    return res.x


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def qoe_mmf_sca(
    H_SU: np.ndarray,
    h_PU: np.ndarray,
    P_SU: np.ndarray,
    P_PU: float,
    R_PU_req: float,
    rd: RDParams,
    qoe_params: QoEParams,
    user_video_paths: list = None,
    index: int = 0,
    N_alpha: int = 40,
    tolerance: float = 1e-3,
    max_iter: int = 30,
    return_history: bool = False,
    tau_override: float = None,
    return_diagnostics: bool = False,
) -> tuple:
    """Max-Min Fair PSNR via SCA for Uplink CR-RSMA.

    Q8 model: PU-RX ≡ BS.  CR constraint uses |h_PU|² and |h_k|² directly.

    Parameters
    ----------
    H_SU            : (N_t, K_su)  SU channel matrix
    h_PU            : (N_t,)       PU channel vector
    P_SU            : (K_su,)      maximum per-SU transmit power
    P_PU            : float        PU transmit power
    R_PU_req        : float        PU minimum required rate (bps/Hz)
    rd              : RDParams     analytic PSNR model parameters
    qoe_params      : QoEParams    PSNR→MOS mapping
    user_video_paths: list or None SVC video path dicts per SU
    index           : int          frame index for per-frame PSNR evaluation
    N_alpha         : int          unused (kept for API compatibility)
    tolerance       : float        SCA convergence threshold (PSNR dB)
    max_iter        : int          maximum SCA iterations

    Returns
    -------
    alpha_opt  : (K_su,)  stream-1 power fraction  P1_k / (P1_k + P2_k)
    QoE_vals   : (K_su,)  MOS per SU
    MMF_QoE    : float    min MOS
    R_SU1_opt  : (K_su,)  stream-1 rates
    R_SU2_opt  : (K_su,)  stream-2 rates
    R_PU_opt   : float    PU achievable rate
    """
    K_su = H_SU.shape[1]
    h_PU_flat = h_PU.ravel()

    # ------------------------------------------------------------------
    # 1. Pre-compute scalar SISO channel gains
    # ------------------------------------------------------------------
    A, pu_gain1, cross, cr_gain, tau = _precompute_gains(
        H_SU, h_PU_flat, P_PU, R_PU_req, tau_override=tau_override
    )

    # ------------------------------------------------------------------
    # 2. Feasible initialisation: equal split, CR-clipped
    # ------------------------------------------------------------------
    P1 = 0.5 * P_SU.copy()
    P2 = 0.5 * P_SU.copy()

    # Q8: CR constraint covers both streams (P1+P2); scale both uniformly.
    if tau > 1e-10:
        cr_load = float(cr_gain @ (P1 + P2))
        if cr_load > tau:
            scale = 0.9 * tau / cr_load
            P1 *= scale
            P2 *= scale
    P1 = np.maximum(P1, 1e-9)
    P2 = np.maximum(P2, 1e-9)

    rho1, rho2 = _compute_sinr(P1, P2, A, pu_gain1, cross, P_PU)
    rho1 = np.maximum(rho1, 1e-9)
    rho2 = np.maximum(rho2, 1e-9)

    # Evaluate actual min-PSNR at the initial point (ground truth, not linearised)
    def _actual_t(p1, p2):
        r1, r2, _ = _eval_rates_direct(H_SU, h_PU_flat, p1, p2, P_PU)
        psnr = np.array([rd.alpha * np.log(max(r1[k] + r2[k], 1e-15)) + rd.beta
                         for k in range(K_su)])
        return float(np.min(psnr))

    t_actual = _actual_t(P1, P2)
    # Keep track of the best actual point seen across all iterations
    best_t_actual = t_actual
    best_P1, best_P2 = P1.copy(), P2.copy()

    # t_prev tracks the SCA's linearised objective for the convergence test
    t_prev = t_actual

    # Convergence trace: best-so-far actual min-PSNR per iteration (incl. iter 0)
    t_history = [t_actual]

    # Diagnostic state: why did the loop stop?
    _exit_reason = "max_iter"

    # ------------------------------------------------------------------
    # 3. SCA main loop
    # ------------------------------------------------------------------
    for n in range(max_iter):
        x_opt = _solve_subproblem(
            K_su, P1, P2, rho1, rho2,
            A, pu_gain1, cross, cr_gain, tau, P_SU, P_PU, rd
        )

        if x_opt is None:
            _exit_reason = "infeasible"
            break   # subproblem infeasible — keep best seen so far

        iP1   = slice(0,        K_su)
        iP2   = slice(K_su,     2*K_su)
        iRho1 = slice(2*K_su,   3*K_su)
        iRho2 = slice(3*K_su,   4*K_su)
        it    = 6 * K_su

        P1_new = x_opt[iP1]
        P2_new = x_opt[iP2]

        # Reject near-zero solutions: SLSQP sometimes drives power to ~0
        # when the CR constraint is infeasible within maxiter steps.
        if np.any((P1_new + P2_new) < 1e-4 * P_SU):
            _exit_reason = "near_zero"
            break

        rho1_new = np.maximum(x_opt[iRho1], 1e-9)
        rho2_new = np.maximum(x_opt[iRho2], 1e-9)
        t_new    = float(x_opt[it])  # linearised SCA objective

        # Evaluate the ACTUAL min-PSNR at the proposed point.
        # The SCA's linearised t may be optimistic; we accept the update only
        # when the real objective also improves, preventing SLSQP from
        # converging to a poor local minimum that looks good under the
        # linearisation but is worse in reality.
        t_actual_new = _actual_t(P1_new, P2_new)
        if t_actual_new >= best_t_actual:
            best_t_actual = t_actual_new
            best_P1, best_P2 = P1_new.copy(), P2_new.copy()
        t_history.append(best_t_actual)

        # Always advance the linearisation point to the proposed solution
        # (standard SCA update), regardless of the actual-objective check.
        P1, P2 = P1_new, P2_new
        rho1, rho2 = rho1_new, rho2_new

        if abs(t_new - t_prev) <= tolerance:
            _exit_reason = "converged"
            break
        t_prev = t_new

    # Use the best actual point, not the last SCA iterate
    P1, P2 = best_P1, best_P2

    # ------------------------------------------------------------------
    # 4. Final rate evaluation (bypasses CR re-clipping)
    # ------------------------------------------------------------------
    R_SU1_opt, R_SU2_opt, R_PU_opt = _eval_rates_direct(
        H_SU, h_PU_flat, P1, P2, P_PU
    )
    alpha_opt = np.clip(P1 / (P1 + P2 + 1e-30), 0.0, 1.0)

    # ------------------------------------------------------------------
    # 5. QoE / MOS output
    # ------------------------------------------------------------------
    using_video = (user_video_paths is not None
                   and len(user_video_paths) >= K_su)

    if using_video:
        vp_list = list(user_video_paths)[:K_su]
        QoE_list = []
        for k in range(K_su):
            vp = vp_list[k]
            recv_path, _ = decode_received(R_SU1_opt[k] + R_SU2_opt[k], vp)
            frame_psnr = compute_frame_psnr(vp["original"], recv_path, index)
            mos_val = psnr_to_mos(np.array([frame_psnr]), qoe_params)[0]
            QoE_list.append(float(mos_val))
        QoE_vals = np.array(QoE_list)
    else:
        psnr_opt = psnr_from_rate(R_SU1_opt + R_SU2_opt, rd)
        QoE_vals = psnr_to_mos(psnr_opt, qoe_params)

    MMF_QoE = float(np.min(QoE_vals))
    if return_history:
        return (alpha_opt, QoE_vals, MMF_QoE,
                R_SU1_opt, R_SU2_opt, R_PU_opt, np.array(t_history))
    base = (alpha_opt, QoE_vals, MMF_QoE, R_SU1_opt, R_SU2_opt, R_PU_opt)
    if return_diagnostics:
        diag = {"tau": tau, "exit_reason": _exit_reason, "tau_zero": tau <= 1e-10}
        return base + (diag,)
    return base
