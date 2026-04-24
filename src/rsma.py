"""Rate computations for Uplink RSMA / NOMA / OMA.

CR-RSMA v2 architecture (updated_setup §4-5):
  SIC order (fixed): common W_{1,1}→...→W_{K-1,1} → PU W_K → private W_{1,2}→...→W_{K-1,2}

  τ_norm = max(0, P_K·γ_K / ε_K − 1)   [dimensionless; ε_K = 2^R_K* − 1]
  (1−α_k)·P_k·γ_k = τ_norm/(K−1)       [equal private-power distribution]
  α_k = 1 − τ_norm / ((K−1)·P_k·γ_k)   [clamp to [0,1]]

  Common SINR for SU k decoded at position i (0-indexed, 0=first):
    γ_{k,c} = (P_k γ_k − τ_norm/(K−1)) /
              (P_K γ_K + Σ_{j later} (P_j γ_j − τ_norm/(K−1)) + τ_norm + 1)

  Private SINR for SU k at position i:
    γ_{k,p} = (τ_norm/(K−1)) / ((K−2−i)·τ_norm/(K−1) + 1)
             = τ_norm / ((K−2−i)·τ_norm + (K−1))

Legacy (MAC polymatroid) kept for Equal-Power and NOMA baselines.
"""
from __future__ import annotations
from itertools import permutations, combinations
import numpy as np


# ---------------------------------------------------------------------------
# CR-RSMA v2 — sequential SIC, fixed-order τ-based
# ---------------------------------------------------------------------------
def compute_tau_norm(gamma_pu: float, P_pu: float, R_K_star: float) -> float:
    """τ_norm = max(0, P_K·γ_K / (2^R_K* − 1) − 1).

    τ_norm is the total private-interference budget in SNR units (divided by N₀).
    Equal private distribution: each SU k contributes τ_norm/(K−1) to the budget.
    """
    eps_K = 2.0 ** R_K_star - 1.0
    if eps_K <= 0:
        return 0.0
    return max(0.0, gamma_pu * P_pu / eps_K - 1.0)


def _crrsma_v2_rates_ordered(gamma_su: np.ndarray, P_max: float,
                             gamma_pu: float, P_pu: float,
                             tau_norm: float, order: list):
    """Compute SU rates for one decoding order under CR-RSMA v2.

    order : list of SU indices 0..K-2 in the SIC decoding sequence (first→last).
    """
    K_su = len(gamma_su)                  # number of SUs = K−1 in paper notation

    # Alpha per user (clamp to [0,1])
    if tau_norm > 0:
        alpha = np.array([
            float(np.clip(1.0 - tau_norm / ((K_su) * P_max * gamma_su[k]), 0.0, 1.0))
            for k in range(K_su)
        ])
    else:
        alpha = np.ones(K_su)             # τ=0 → all common

    # Common SNR contribution per user: c_k = α_k·P_max·γ_k
    c = alpha * P_max * gamma_su          # shape (K_su,)
    # Private SNR contribution per user: p_k = τ_norm/(K_su) [equal distribution]
    p_per = tau_norm / K_su               # each user contributes this (clamped indirectly by α)

    # Total private SNR (sum across all SUs)
    total_priv = p_per * K_su            # = τ_norm

    # ---- Common stream SINRs (sequential decoding, order[0] decoded first) ----
    # After position i, users order[0..i-1] already cancelled.
    # Denominator = P_K·γ_K + sum of c[order[j]] for j>i + total_priv + 1
    common_sinr = np.zeros(K_su)
    remaining_common_snr = sum(c[k] for k in order)  # initialised to all

    for pos, k in enumerate(order):
        remaining_common_snr -= c[k]     # remove current user's common SNR
        denom = (gamma_pu * P_pu         # PU (not yet decoded)
                 + remaining_common_snr  # common streams not yet decoded
                 + total_priv            # all private streams (always present)
                 + 1.0)                  # normalised noise
        numerator = c[k]
        common_sinr[k] = numerator / denom if denom > 0 else 0.0

    # PU SINR: decoded after all common streams, before private streams
    # Interference = total private (τ_norm)
    sinr_pu = (gamma_pu * P_pu) / (1.0 + total_priv)
    R_pu = float(np.log2(1.0 + sinr_pu))

    # ---- Private stream SINRs (sequential decoding in same SU order) ----
    # After PU decoded. User at position i has interference from positions i+1..K_su-1.
    private_sinr = np.zeros(K_su)
    remaining_private_snr = total_priv   # initialised to all

    for pos, k in enumerate(order):
        remaining_private_snr -= p_per   # remove current user's private SNR
        denom = remaining_private_snr + 1.0   # remaining private + noise
        private_sinr[k] = p_per / denom if denom > 0 else 0.0

    # ---- Rates ----
    R_common  = np.log2(1.0 + common_sinr)
    R_private = np.log2(1.0 + private_sinr)
    su_rates  = R_common + R_private

    return su_rates, R_pu, alpha, tau_norm


def crrsma_v2_rates(gamma_su: np.ndarray, P_max: float,
                    gamma_pu: float, P_pu: float, R_K_star: float):
    """Best-order CR-RSMA v2 rates (tries all (K-1)! permutations for max-min).

    Returns
    -------
    su_rates : (K_su,) per-SU rates  [bps/Hz]
    R_pu     : float   PU achieved rate
    alpha    : (K_su,) per-user split ratios
    tau_norm : float   interference budget (SNR-normalised)
    best_order: list   optimal SIC decoding order
    """
    K_su = len(gamma_su)
    gamma_su = np.asarray(gamma_su, dtype=float)
    tau_norm = compute_tau_norm(gamma_pu, P_pu, R_K_star)

    best_min, best_rates, best_R_pu, best_alpha, best_order = (
        -np.inf, None, 0.0, None, list(range(K_su)))

    for order in permutations(range(K_su)):
        rates, R_pu, alpha, _ = _crrsma_v2_rates_ordered(
            gamma_su, P_max, gamma_pu, P_pu, tau_norm, list(order))
        mn = float(rates.min())
        if mn > best_min:
            best_min = mn
            best_rates = rates.copy()
            best_R_pu = R_pu
            best_alpha = alpha.copy()
            best_order = list(order)

    return best_rates, best_R_pu, best_alpha, tau_norm, best_order


# ---------------------------------------------------------------------------
# Legacy MAC polymatroid (kept for Equal-Power RSMA baseline)
# ---------------------------------------------------------------------------
def rsma_max_min_equal_rate(gamma: np.ndarray, P: np.ndarray) -> float:
    """Largest R such that (R,...,R) lies in the MAC capacity region."""
    K = len(gamma)
    snr = np.asarray(gamma, dtype=float) * np.asarray(P, dtype=float)
    best = np.inf
    for s_size in range(1, K + 1):
        for subset in combinations(range(K), s_size):
            s_snr = float(sum(snr[k] for k in subset))
            r = np.log2(1.0 + s_snr) / s_size
            if r < best:
                best = r
    return float(best)


def rsma_per_user_rates(gamma: np.ndarray, P: np.ndarray) -> np.ndarray:
    R_star = rsma_max_min_equal_rate(gamma, P)
    return np.full(len(gamma), R_star)


# ---------------------------------------------------------------------------
# Uplink NOMA  (single message per user, fixed SIC order)
# ---------------------------------------------------------------------------
def noma_rates_given_order(gamma: np.ndarray, P: np.ndarray, order) -> np.ndarray:
    K = len(gamma)
    order = list(order)
    rates = np.zeros(K)
    for i, k in enumerate(order):
        interference = sum(gamma[j] * P[j] for j in order[i + 1:])
        rates[k] = np.log2(1.0 + gamma[k] * P[k] / (1.0 + interference))
    return rates


def noma_best_order_max_min(gamma: np.ndarray, P: np.ndarray):
    """SIC order maximising the minimum NOMA rate."""
    K = len(gamma)
    best_min, best_rates, best_order = -np.inf, None, None
    for order in permutations(range(K)):
        r = noma_rates_given_order(gamma, P, order)
        if r.min() > best_min:
            best_min, best_rates, best_order = r.min(), r, order
    return best_rates, best_order


# ---------------------------------------------------------------------------
# OMA  (TDMA)
# ---------------------------------------------------------------------------
def oma_rates(gamma: np.ndarray, P: np.ndarray) -> np.ndarray:
    K = len(gamma)
    return (1.0 / K) * np.log2(1.0 + gamma * P)
