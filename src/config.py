"""System configuration — CR-RSMA Uplink SVC simulation (updated_setup v2)."""
from dataclasses import dataclass
from typing import Tuple


@dataclass
class SimConfig:
    # ── Topology ──────────────────────────────────────────────────────────
    K: int = 3               # number of Secondary Users (SUs)
    # PU is always 1 additional user (User K); total system = K+1 nodes.

    # ── SU channel geometry ───────────────────────────────────────────────
    d_su_bs: float = 50.0    # mean distance SU → BS  (m)
    d_su_pu: float = 80.0    # mean distance SU → PU  (m), kept for NOMA/OMA legacy

    # ── PU channel geometry ───────────────────────────────────────────────
    d_pu_bs: float = 80.0    # mean distance PU → BS  (m)

    # ── Channel model ─────────────────────────────────────────────────────
    path_loss_exp: float = 3.0   # path-loss exponent α
    ref_loss_dB: float = 30.0    # reference loss L0 at 1 m (dB)
    N0_dBm: float = -90.0        # noise power at BS (dBm, normalised)

    # ── SU power budget ───────────────────────────────────────────────────
    P_max_dBm: float = 25.0      # SU max transmit power (dBm)

    # ── PU parameters ─────────────────────────────────────────────────────
    P_pu_dBm: float = 23.0       # PU transmit power (dBm) — fixed, not optimised
    R_pu_target: float = 2.0     # PU rate guarantee R_K* (bps/Hz)

    # ── Legacy CR constraint (used by NOMA/OMA baselines only) ────────────
    I_th_dBm: float = -70.0

    # ── SVC video layers ──────────────────────────────────────────────────
    L: int = 3                   # #layers: Base + 2 Enhancement
    # Cumulative rate thresholds to decode ℓ = 1,2,3 layers (bps/Hz)
    R_svc: Tuple[float, ...] = (0.2, 0.6, 1.5)
    # PSNR (dB) for 0,1,2,3 decoded layers — calibrated to distinct MOS bins
    PSNR_svc: Tuple[float, ...] = (0.0, 25.0, 30.0, 40.0)
    # MOS for 0,1,2,3 decoded layers (Zinner 2010 table)
    MOS_svc: Tuple[float, ...] = (1, 2, 3, 4)

    # ── Monte-Carlo ───────────────────────────────────────────────────────
    n_realizations: int = 400
    seed: int = 2024


# ── Helpers ───────────────────────────────────────────────────────────────
def dbm_to_watt(dbm: float) -> float:
    return 10.0 ** ((dbm - 30) / 10.0)
