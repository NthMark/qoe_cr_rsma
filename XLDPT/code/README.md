# QoE-Driven Max-Min Fair Resource Allocation for Scalable Video Streaming in Uplink CR-RSMA Networks

## Overview

This code implements the resource allocation algorithm for the project:

> **QoE-Driven Max-Min Fair Resource Allocation for Scalable Video Streaming in Uplink CR-RSMA Networks**

### System Model

- **Network**: K Secondary Users (SUs) + 1 Primary User (PU) transmit uplink to a Base Station (BS) with N_t receive antennas.
- **Multiple Access**: CR-RSMA (Cognitive Radio + Rate-Splitting Multiple Access).
  - Each SU splits its message into two streams:
    - **Stream-1** (fraction α): Low-rate stream, maps to SVC **Base Layer (BL)**
    - **Stream-2** (fraction 1−α): High-rate stream, maps to SVC **Enhancement Layer (EL)**
  - PU transmits without splitting.
- **Decoding Order at BS** (SIC):
  1. Decode stream-1 of all SUs (treating stream-2 as noise)
  2. Decode PU message (stream-1s cancelled)
  3. Decode stream-2 of all SUs (stream-1s and PU cancelled)
- **CR Constraint**: Interference from SU stream-2 on PU must not exceed threshold τ, ensuring PU rate ≥ R_PU_req.

### QoE Model

- **Rate-Distortion**: PSNR(R) = a − b·exp(−c·R) [dB]
- **MOS Mapping** (Zinner et al. 2010):

| PSNR (dB)  | MOS |
|-----------|-----|
| > 45.0    | 5   |
| 33.0–44.9 | 4   |
| 27.4–32.9 | 3   |
| 18.7–27.3 | 2   |
| 0–18.6    | 1   |
| 0 (no BL) | 0   |

### Optimization Problem

```
max_{α}  min_k  QoE_k(α_k)
s.t.    sum_k (1-α_k)·P_k·|h_PU^H h_k|² ≤ τ   (CR interference constraint)
        0 ≤ α_k ≤ 1,   ∀k                       (power split bound)
        R_PU ≥ R_PU_req                          (PU rate protection)
```

## File Structure

```
code/
├── initialize.m            % Clear workspace and add paths
├── config.m                % System parameters configuration
├── main.m                  % Main simulation (Figure 1-4)
├── plot_results.m          % Plotting (called by main.m)
├── scenario1_vary_K.m      % Scenario 1: Vary number of SUs
├── scenario2_vary_Ith.m    % Scenario 2: Vary CR threshold
├── functions/
│   ├── channel_generate.m      % Rayleigh fading channel generation
│   ├── cr_rsma_rates.m         % Compute SU/PU achievable rates for UL CR-RSMA
│   ├── psnr_from_rate.m        % Rate → PSNR via R-D model
│   ├── psnr_to_mos.m           % PSNR → MOS via lookup table
│   ├── qoe_mmf_low_complexity.m % Proposed: low-complexity alpha optimization
│   ├── qoe_mmf_sca.m           % Proposed: SCA-based alpha optimization
│   ├── baselines.m             % Baseline methods (OMA, NOMA, SDMA)
│   └── jain_fairness.m         % Jain's Fairness Index computation
├── data/                   % Generated channel data (auto-created)
└── results/                % Output figures and .mat files (auto-created)
```

## Running the Code

### Requirements
- MATLAB R2019b or newer

### Quick Start

1. Open MATLAB and navigate to the `code/` directory.
2. Run the main simulation:
   ```matlab
   main
   ```
3. Run individual scenarios:
   ```matlab
   scenario1_vary_K       % PSNR vs number of SUs
   scenario2_vary_Ith     % QoE vs CR threshold
   ```

### Key Configuration Parameters (config.m)

| Parameter    | Default | Description                          |
|-------------|---------|--------------------------------------|
| K_su         | 2       | Number of secondary users            |
| N_t          | 2       | BS receive antennas                  |
| snrdB_list   | 5:5:30  | SNR sweep range (dB)                 |
| Pt_PU        | 1.0     | PU transmit power (normalized)       |
| R_PU_req     | 1.0     | PU min required rate (bps/Hz)        |
| N_channel    | 200     | Monte Carlo realizations             |
| RD.a/b/c     | 48/30/2.5 | Rate-distortion parameters         |
| N_alpha      | 50      | Alpha grid resolution                |

## Algorithms

### Low-Complexity Algorithm (`qoe_mmf_low_complexity.m`)
- 2D grid search over (α₁, α₂) ∈ [0,1]²
- Complexity: O(N_alpha²) per channel realization
- No CVX required

### SCA-Based Algorithm (`qoe_mmf_sca.m`)
- Coordinate ascent with adaptive step size
- Iterative improvement of min QoE
- Complexity: O(max_iter × K_su × N_alpha)

## References

1. B. Clerckx et al., "A Primer on Rate-Splitting Multiple Access," IEEE JSAC, 2023.
2. H. Liu et al., "Cognitive Radio-Inspired Rate-Splitting Multiple Access," 2022.
3. F. Luo & Y. Mao, "An Efficient Max-Min Fair Resource Optimization Algorithm for RSMA," IEEE TWC, 2026.
4. T. Zinner et al., "Towards QoE Management for Scalable Video Streaming," ITC, 2010.
5. K. D. Singh et al., "Quality of Experience Measurement Tool for SVC Video Coding," ICC, 2011.
6. B. Rimoldi & R. Urbanke, "A Rate-Splitting Approach to the Gaussian MAC," IEEE TIT, 1996.
