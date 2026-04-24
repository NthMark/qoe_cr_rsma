"""Power-allocation solvers under CR constraints.

Proposed (CR-RSMA v2):
    PU integrated into RSMA; τ-based CR; sequential SIC; best permutation search.
    Uses P_k = P_max (optimal since higher P monotonically improves common SINR).

Legacy baselines:
    CR-NOMA / CR-OMA / Equal-Power RSMA: hard CR constraint Σ g_k P_k ≤ I_th.
"""
from __future__ import annotations
from itertools import combinations
import numpy as np
from scipy.optimize import linprog

from . import rsma


# ---------------------------------------------------------------------------
# Proposed: CR-RSMA v2
# ---------------------------------------------------------------------------
def solve_crrsma_v2(gamma_su, gamma_pu: float, P_max: float, P_pu: float,
                    R_K_star: float):
    """Solve CR-RSMA v2 for one channel realization.

    Each SU transmits at P_max (optimal — higher P always improves common SINR).
    α_k derived closed-form from τ. Best SIC order found by exhaustive search.

    Returns
    -------
    min_rate  : float  min SU rate across K-1 users
    su_rates  : (K,)   per-user SU rates
    P         : (K,)   SU transmit powers (all = P_max)
    R_pu      : float  achieved PU rate
    """
    gamma_su = np.asarray(gamma_su, dtype=float)
    K_su = len(gamma_su)
    P = P_max * np.ones(K_su)

    su_rates, R_pu, alpha, tau_norm, _ = rsma.crrsma_v2_rates(
        gamma_su, P_max, gamma_pu, P_pu, R_K_star)

    return float(su_rates.min()), su_rates, P, float(R_pu)


# ---------------------------------------------------------------------------
# Legacy: CR-RSMA  (bisection + LP, kept for reference / comparison)
# ---------------------------------------------------------------------------
def _feasible_power(R_target: float, gamma, g, P_max, I_th, K):
    A_ub, b_ub = [], []
    for s_size in range(1, K + 1):
        for subset in combinations(range(K), s_size):
            row = np.zeros(K)
            for k in subset:
                row[k] = -gamma[k]
            A_ub.append(row)
            b_ub.append(-(2.0 ** (s_size * R_target) - 1.0))
    A_ub.append(g.astype(float))
    b_ub.append(float(I_th))
    A_ub = np.asarray(A_ub, dtype=float)
    b_ub = np.asarray(b_ub, dtype=float)
    bounds = [(0.0, float(P_max))] * K
    res = linprog(c=np.zeros(K), A_ub=A_ub, b_ub=b_ub,
                  bounds=bounds, method="highs")
    return res.success, (res.x if res.success else None)


def solve_crrsma_maxmin(gamma, g, P_max, I_th,
                        R_upper: float = 15.0, tol: float = 1e-3):
    """Bisection on common rate R with warm-start floors."""
    K = len(gamma)
    gamma = np.asarray(gamma, dtype=float)
    g = np.asarray(g, dtype=float)

    sum_g = float(np.sum(g))
    alpha_cr = min(1.0, I_th / (sum_g * P_max)) if sum_g > 0 else 1.0
    P_eq = alpha_cr * P_max * np.ones(K)
    R_floor = rsma.rsma_max_min_equal_rate(gamma, P_eq)
    best_P = P_eq

    R_noma, _, P_noma, _ = solve_noma_maxmin(gamma, g, P_max, I_th)
    if R_noma > R_floor:
        R_floor, best_P = R_noma, P_noma

    R_low, R_high = max(R_floor, 0.0), R_upper
    while R_high - R_low > tol:
        R_mid = 0.5 * (R_low + R_high)
        feas, P = _feasible_power(R_mid, gamma, g, P_max, I_th, K)
        if feas:
            R_low = R_mid
            best_P = P
        else:
            R_high = R_mid
    return R_low, best_P


# ---------------------------------------------------------------------------
# Baseline: Uplink NOMA
# ---------------------------------------------------------------------------
def solve_noma_maxmin(gamma, g, P_max, I_th, grid: int = 20):
    K = len(gamma)
    candidates = []
    sum_g = float(np.sum(g))
    alpha_cr = min(1.0, I_th / (sum_g * P_max)) if sum_g > 0 else 1.0
    for alpha in np.linspace(0.05, alpha_cr, grid):
        P = alpha * P_max * np.ones(K)
        r, order = rsma.noma_best_order_max_min(gamma, P)
        candidates.append((r.min(), r, P, order))
    P2 = np.minimum(P_max, I_th / (K * g + 1e-18))
    r2, order2 = rsma.noma_best_order_max_min(gamma, P2)
    candidates.append((r2.min(), r2, P2, order2))
    best = max(candidates, key=lambda x: x[0])
    return best[0], best[1], best[2], best[3]


# ---------------------------------------------------------------------------
# Baseline: OMA-TDMA
# ---------------------------------------------------------------------------
def solve_oma_maxmin(gamma, g, P_max, I_th):
    P = np.minimum(P_max, I_th / (g + 1e-18))
    rates = rsma.oma_rates(gamma, P)
    return float(rates.min()), rates, P


# ---------------------------------------------------------------------------
# Baseline: Equal-power RSMA (MAC polymatroid, scaled by I_th)
# ---------------------------------------------------------------------------
def solve_equal_power_rsma(gamma, g, P_max, I_th):
    K = len(gamma)
    sum_g = float(np.sum(g))
    alpha_cr = min(1.0, I_th / (sum_g * P_max)) if sum_g > 0 else 1.0
    P = alpha_cr * P_max * np.ones(K)
    R = rsma.rsma_max_min_equal_rate(gamma, P)
    return R, np.full(K, R), P
