"""
config.py
Configuration parameters for QoE-Driven Max-Min Fair Resource Allocation
for Scalable Video Streaming in Uplink CR-RSMA Networks.
"""
import numpy as np
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class RDParams:
    """Rate-distortion model: PSNR(R) = alpha * ln(R) + beta  (natural log, dB).

    Matches SourceForReport.md Q3 / TECHNIQUE.md (P1) formulation.
    alpha > 0 is the rate-quality slope; beta is PSNR at R = 1 bps/Hz.
    PSNR is treated as 0 for R < R_BL (base layer not decoded).
    """
    alpha: float = 10.0  # Rate-quality slope (dB per nat)
    beta:  float = 35.0  # Base PSNR at R = 1 bps/Hz (dB)
    R_BL:  float = 0.5   # Minimum rate for Base Layer decode (bps/Hz)


@dataclass
class SVCPacketParams:
    """Parameters for the data-driven R-D curve (piecewise linear).

    Packets are split into Base Layer (BL) and Enhancement Layer (EL).
    The discrete R-D curve is built by sorting packets by bang-per-buck
    (|Δd|/Δr) and accumulating cumulatively; a linear interpolation then
    gives the continuous characteristic R-D function.
    """
    n_bl: int = 10             # Number of BL packets
    n_el: int = 20             # Number of EL packets
    R_bl_total: float = 0.5   # Total BL rate budget  (bps/Hz)
    R_el_total: float = 1.5   # Total EL rate budget  (bps/Hz)
    PSNR_min: float = 18.0    # PSNR with zero rate received       (dB)
    PSNR_bl: float = 38.0     # PSNR after all BL packets decoded  (dB)
    PSNR_max: float = 48.0    # PSNR after BL + EL fully decoded   (dB)
    seed: int = 42             # RNG seed (reproducibility)


@dataclass
class QoEParams:
    """Piece-wise MOS mapping from PSNR (Zinner et al. 2010)."""
    psnr_thresholds: List[float] = field(
        default_factory=lambda: [18.6, 27.3, 32.9, 44.9, np.inf]
    )
    mos_values: List[int] = field(
        default_factory=lambda: [1, 2, 3, 4, 5]
    )


@dataclass
class Config:
    # ---- Network ----
    K_su: int = 2          # Number of secondary users
    N_t: int = 1           # BS receive antennas (SISO: 1)

    # ---- Power ----
    snrdB_list: np.ndarray = field(
        default_factory=lambda: np.arange(5, 35, 5, dtype=float)
    )
    Pt_PU: float = 5.0     # PU transmit power (normalized)
    # ---- CR threshold ----
    R_PU_req: float = 1.0  # PU minimum required rate (bps/Hz)

    # ---- SVC / QoE ----
    RD: RDParams = field(default_factory=RDParams)
    SVC: SVCPacketParams = field(default_factory=SVCPacketParams)
    QoE: QoEParams = field(default_factory=QoEParams)
    # Use data-driven piecewise-linear R-D curve instead of analytic model
    use_rd_curve: bool = False
    # If True, enforce Base Layer minimum rate requirement in optimizers
    enforce_base_layer: bool = False

    # ---- Simulation ----
    N_channel: int = 200       # Monte Carlo realizations
    tolerance: float = 1e-3    # SCA convergence tolerance
    max_iter: int = 100        # Max SCA iterations
    N_alpha: int = 50          # Alpha grid resolution

    # ---- Channel ----
    sigma_SU: List[float] = field(default_factory=lambda: [1.0, 1.0])
    sigma_PU: float = 1.0
    # Optional distance-based path-loss (used when `use_path_loss=True`)
    use_path_loss: bool = False
    d_su_bs: Optional[List[float]] = None  # SU -> BS distances (m) or None
    d_pu_bs: Optional[float] = None       # PU -> BS distance (m) or None
    ref_loss_dB: float = 30.0
    path_loss_exp: float = 3.5

    # ---- Random seed (reproducibility) ----
    seed: int = 42

    def __post_init__(self):
        # Ensure sigma_SU length matches K_su
        if len(self.sigma_SU) < self.K_su:
            self.sigma_SU = [1.0] * self.K_su
        # Initialize distance arrays/defaults for optional path-loss model
        if self.d_su_bs is None:
            # default per-user distance = 1.0 (unit distance)
            self.d_su_bs = [1.0] * self.K_su
        elif isinstance(self.d_su_bs, (int, float)):
            self.d_su_bs = [float(self.d_su_bs)] * self.K_su
        elif len(self.d_su_bs) < self.K_su:
            # pad with last value if shorter
            self.d_su_bs = list(self.d_su_bs) + [float(self.d_su_bs[-1])] * (self.K_su - len(self.d_su_bs))

        if self.d_pu_bs is None:
            self.d_pu_bs = 1.0
