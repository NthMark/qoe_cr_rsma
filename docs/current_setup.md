# updated_setup.md — CR-RSMA Uplink SVC Max-Min Fairness (v3)

> Spec cuối cùng — chỉ định nghĩa công thức và tham số.

---

## 1. Tham số hệ thống

| Tham số | Ký hiệu | Giá trị | Code |
|---|---|---|---|
| Số SU | $K$ | 3 | `cfg.K` |
| Khoảng cách SU-BS (mean) | $\bar{d}_{\text{SU-BS}}$ | 50 m | `cfg.d_su_bs` |
| Khoảng cách SU-PU (mean) | $\bar{d}_{\text{SU-PU}}$ | 80 m | `cfg.d_su_pu` |
| Khoảng cách PU-BS (mean) | $\bar{d}_{\text{PU-BS}}$ | 80 m | `cfg.d_pu_bs` |
| Path-loss exponent | $\alpha$ | 3.0 | `cfg.path_loss_exp` |
| Reference loss (1 m) | $L_0$ | 30 dB | `cfg.ref_loss_dB` |
| Noise power tại BS | $N_0$ | −90 dBm | `cfg.N0_dBm` |
| Max SU transmit power | $P_{\max}$ | **25.0 dBm** | `cfg.P_max_dBm` |
| PU transmit power | $P_{\text{PU}}$ | 23.0 dBm | `cfg.P_pu_dBm` |
| PU rate target | $R_K^*$ | **2.0 bps/Hz** | `cfg.R_pu_target` |
| CR interference threshold | $I_{\text{th}}$ | −70.0 dBm | `cfg.I_th_dBm` |
| Số lớp SVC | $L$ | 3 | `cfg.L` |
| Rate ngưỡng SVC | $R_{\text{SVC}}$ | **(0.2, 0.6, 1.5) bps/Hz** | `cfg.R_svc` |
| PSNR per layer | — | (0.0, 25.0, 30.0, 40.0) dB | `cfg.PSNR_svc` |
| MOS per layer | — | (1, 2, 3, 4) | `cfg.MOS_svc` |
| Số Monte-Carlo | $N$ | 400 | `cfg.n_realizations` |
| Random seed | — | 2024 | `cfg.seed` |

---

## 2. Mô hình kênh

$$h_k = \text{PL}(d_{\text{SU-BS},k}) \cdot f_k, \quad f_k \sim \text{Exp}(1)$$
$$g_k = \text{PL}(d_{\text{SU-PU},k}) \cdot \tilde{f}_k, \quad \tilde{f}_k \sim \text{Exp}(1)$$
$$h_{\text{PU}} = \text{PL}(d_{\text{PU-BS}}) \cdot f_{\text{PU}}, \quad f_{\text{PU}} \sim \text{Exp}(1)$$
$$\text{PL}_{\text{dB}}(d) = L_0 + 10\alpha\log_{10}(d), \quad \gamma_k = h_k / N_0$$

→ `channel.py: sample_channels(), normalized_gains(), normalized_gain_pu()`

---

## 3. CR-RSMA v2 — τ-based Sequential SIC

### 3.1 τ_norm (interference budget)

$$\tau_{\text{norm}} = \max\!\left(0,\; \frac{\gamma_{\text{PU}} P_{\text{PU}}}{2^{R_K^*} - 1} - 1\right)$$

→ `rsma.py: compute_tau_norm()`

### 3.2 Power split per SU

$$\alpha_k = \text{clip}\!\left(1 - \frac{\tau_{\text{norm}}}{(K-1) \cdot P_{\max} \cdot \gamma_k},\; 0,\; 1\right)$$

Common power: $p_k^c = \alpha_k P_{\max} \gamma_k$  
Private power (equal split): $p_k^p = \tau_{\text{norm}} / (K-1)$

### 3.3 SIC decoding order (fixed, sequential)

Order: common $W_{1,1} \to \cdots \to W_{K-1,1}$ → PU $W_K$ → private $W_{1,2} \to \cdots \to W_{K-1,2}$

**Common SINR** for SU $k$ at position $i$ (0-indexed):

$$\gamma_{k,c} = \frac{\alpha_k P_{\max} \gamma_k}{\gamma_{\text{PU}} P_{\text{PU}} + \sum_{j>i} \alpha_j P_{\max} \gamma_j + \tau_{\text{norm}} + 1}$$

**PU SINR** (after all common streams cancelled):

$$\gamma_{\text{PU}} = \frac{\gamma_{\text{PU}} P_{\text{PU}}}{1 + \tau_{\text{norm}}}$$

**Private SINR** for SU $k$ at position $i$:

$$\gamma_{k,p} = \frac{\tau_{\text{norm}}/(K-1)}{(K-2-i)\cdot\tau_{\text{norm}}/(K-1) + 1}$$

### 3.4 Rates

$$R_k = \log_2(1 + \gamma_{k,c}) + \log_2(1 + \gamma_{k,p})$$
$$R_{\text{PU}} = \log_2(1 + \gamma_{\text{PU}})$$

Best decoding order: exhaustive search over $(K-1)!$ permutations, maximising $\min_k R_k$.

→ `rsma.py: crrsma_v2_rates(), _crrsma_v2_rates_ordered()`

---

## 4. Baselines

| Scheme | CR constraint | Power |
|---|---|---|
| CR-NOMA | $\sum g_k P_k \leq I_{\text{th}}$ | Grid search |
| CR-OMA (TDMA) | $g_k P_k \leq I_{\text{th}}$ per slot | Per-user cap |
| Equal-Power RSMA | $\sum g_k P_k \leq I_{\text{th}}$ | $\alpha_{\text{CR}} P_{\max}$ uniform |

→ `solvers.py: solve_noma_maxmin(), solve_oma_maxmin(), solve_equal_power_rsma()`

---

## 5. SVC ánh xạ QoE

Số lớp giải mã: $\ell_k = \max\{\ell : R_k \geq R_{\text{SVC}}[\ell]\}$

| $\ell_k$ | $R_{\text{SVC}}[\ell]$ (bps/Hz) | PSNR (dB) | MOS |
|---|---|---|---|
| 0 | — | 0.0 | 1 |
| 1 | **0.2** | 25.0 | 2 |
| 2 | **0.6** | 30.0 | 3 |
| 3 | **1.5** | 40.0 | 4 |

→ `svc.py`, `metrics.py`

---

## 6. Dải tham số quét

| Sweep | Dải giá trị | Giá trị cố định |
|---|---|---|
| $P_{\max}$ (dBm) | **10, 15, 20, 25, 30, 35** | $K=3$, $I_{\text{th}}=-70$ dBm, $R_K^*=2.0$ |
| $I_{\text{th}}$ (dBm) | −95, −90, −85, −80, −75, −70, −65, −60 | $K=3$, $P_{\max}=25$ dBm |
| $R_K^*$ (bps/Hz) | **0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0** | $K=3$, $P_{\max}=25$ dBm |
| $K$ | 2, 3, 4, 5, 6 | $P_{\max}=25$ dBm, $I_{\text{th}}=-70$ dBm |
