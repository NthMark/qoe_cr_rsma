# QoE-Driven Max-Min Fair Resource Allocation for Scalable Video Streaming in Uplink CR-RSMA Networks

## Overview

This project simulates a **Cognitive Radio Rate-Splitting Multiple Access (CR-RSMA)** uplink system where secondary users (SUs) transmit SVC-encoded video to a base station (BS), subject to a primary user (PU) interference constraint. The goal is to find the optimal power-split parameter **α** that maximises the **minimum QoE (MOS)** across all users — i.e., max-min fairness.

---

## System Model

```
SU-1  ──stream-1 (α·P, BL)──┐
      ──stream-2 ((1-α)·P, EL)──┤
                               ├──► BS (N_t antennas, SIC decoder)
SU-2  ──stream-1──────────────┤
      ──stream-2──────────────┤
                               │
PU    ──────────────────────────┘
```

- **K_su** secondary users + 1 primary user transmit uplink to BS with **N_t** receive antennas
- Each SU splits its message via RSMA:
  - **Stream-1** (fraction α of power) → Base Layer (BL) video
  - **Stream-2** (fraction 1−α of power) → Enhancement Layer (EL) video
- BS decodes using **SIC**: stream-1s first → PU → stream-2s
- **CR constraint**: stream-2 interference on PU ≤ τ = P_PU·‖h_PU‖² / (2^R_PU_req − 1) − 1

### QoE Model

| Step | Formula / Table |
|------|----------------|
| Rate → PSNR | PSNR(R) = 48 − 30·exp(−2.5·R) dB |
| PSNR → MOS | Zinner 2010: MOS 1–5 |
| Objective | max_α min_k MOS_k(α) |

---

## Project Structure

```
code_python/
├── config.py                        # All simulation parameters
├── main.py                          # Main Monte Carlo simulation
├── qoe_analysis.py                  # Analytical R-D / QoE plots (no video)
├── fairness_dynamics.py             # Quality-over-time & alpha dynamics plots
├── video_demo.py                    # Real video transmission demo (ffmpeg)
├── scenario1_vary_K.py              # Vary number of SUs
├── scenario2_vary_Ith.py            # Vary PU interference threshold
├── requirements.txt
└── functions/
    ├── channel_generate.py          # Rayleigh fading channel generation
    ├── cr_rsma_rates.py             # Core CR-RSMA SINR/rate computation
    ├── qoe_mmf_low_complexity.py    # Max-Min QoE optimiser (grid search)
    ├── qoe_mmf_sca.py               # Max-Min QoE optimiser (SCA)
    ├── baselines.py                 # OMA (TDMA), NOMA, SDMA baselines
    ├── psnr_from_rate.py            # R-D model: rate → PSNR
    ├── psnr_to_mos.py               # PSNR → MOS (Zinner 2010)
    ├── jain_fairness.py             # Jain's Fairness Index
    └── video_svc.py                 # SVC encode/decode with ffmpeg + PSNR
```

---

## Installation

```bash
pip install numpy scipy matplotlib opencv-python scikit-image
# ffmpeg must be installed separately:
sudo apt install ffmpeg        # Ubuntu/Debian
```

---

## Usage

### 1. Analytical QoE fairness plots (recommended starting point)
No video files needed. Uses the R-D model directly.
```bash
python3 qoe_analysis.py
```
Outputs to `results/qoe/`:
| File | Description |
|------|-------------|
| `Fig1_RD_curve.png` | Rate-distortion curve with MOS bands and BL/EL thresholds |
| `Fig2_peruser_PSNR.png` | Per-user PSNR vs SNR (all schemes) |
| `Fig3_maxmin_PSNR.png` | Max-Min PSNR vs SNR — the fairness objective |
| `Fig4_QoE_region.png` | QoE region: SU-1 vs SU-2 PSNR parametric over SNR |

### 2. Full Monte Carlo simulation
```bash
python3 main.py
```
Outputs to `results/`:  MOS vs SNR, Jain's Fairness Index, PU rate, per-user PSNR bar chart.

### 3. Fairness dynamics
```bash
python3 fairness_dynamics.py
```
Outputs to `results/dynamics/`:
| File | Description |
|------|-------------|
| `Fig1_quality_over_time.png` | Per-user PSNR across 100 time slots |
| `Fig2a_alpha_heatmap.png` | 2D α search space with min-PSNR objective surface |
| `Fig2b_alpha_vs_snr.png` | Optimal α and worst-user PSNR vs SNR |

### 4. Real video transmission demo
Place source videos at `results/video/blackbox_0.mp4` and `results/video/blackbox_1.mp4`.
```bash
python3 video_demo.py --snr 20
python3 video_demo.py --snr 30
```
Outputs to `results/video/`: per-frame PSNR timeline, frame-by-frame quality comparison.

---

## Key Parameters (`config.py`)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `K_su` | 2 | Number of secondary users |
| `N_t` | 2 | BS receive antennas |
| `snrdB_list` | 5:5:30 | SNR sweep range (dB) |
| `R_PU_req` | 1.0 | PU minimum required rate (bps/Hz) |
| `N_channel` | 200 | Monte Carlo realisations |
| `N_alpha` | 50 | Grid resolution for α search |
| `RD.a/b/c` | 48/30/2.5 | R-D model coefficients |

---

## Pipeline Flow

```
config.py
   │
   ▼
channel_generate.py  ──►  H_SU (N_t × K_su),  h_PU (N_t)
   │
   ▼
qoe_mmf_low_complexity.py
   ├── cr_rsma_rates.py   ──  α → R_SU1, R_SU2, R_PU  (with CR clipping)
   ├── psnr_from_rate.py  ──  R → PSNR = 48 - 30·exp(-2.5·R)
   └── psnr_to_mos.py     ──  PSNR → MOS 1-5
   │
   ▼  α_opt,  min MOS
   │
   ├──► baselines.py   (OMA / NOMA / SDMA for comparison)
   └──► video_svc.py   (optional: real PSNR from decoded video frames)
   │
   ▼
Figures (results/)
```

---

## References

- Mao, Y., Clerckx, B., & Li, V. O. (2018). Rate-splitting multiple access for downlink communication systems. *IEEE JSAC*.
- Luo, Z., & Mao, Y. (2023). Low-complexity max-min fair RSMA. *IEEE Trans. Commun.*
- Zinner, C. et al. (2010). An approach to quality of experience for video. *IEEE INFOCOM Workshops*.

## Note
Info in code 
- Mo hinh SIC duoc simplified
- Cong suat toi da la cong suat cua moi nguoi dung.

Cac bieu do can ve
- Biểu đồ QoE theo thời gian (Frame-by-Frame PSNR/MOS) -> Interpret : Ve plot bieu do chat luong cua cac user tu frame 1 - N 
- Ve bieu diem max-min fairness vs max-sum
- Biểu đồ đánh đổi giữa Công bằng và Hiệu quả
- Biểu đồ phân bố tích lũy (CDF của QoE)
- Biểu đồ Chất lượng người dùng tệ nhất
