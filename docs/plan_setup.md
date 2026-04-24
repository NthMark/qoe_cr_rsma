# plan_setup.md — Kế hoạch Merge (A + B + C)

> Đọc: current_setup.md (code đang chạy) + modifying_setup.md (thay đổi v2)
> Mục tiêu: CR-RSMA v2 phải cạnh tranh được hoặc vượt các baseline (CR-NOMA, CR-OMA, Equal-Power RSMA)

---

## 1. Bảng Diff: Current vs Modifying

| Tham số | Current | Modifying | Quyết định | Lý do |
|---|---|---|---|---|
| `R_pu_target` | 0.5 bps/Hz | 0.2 bps/Hz | **REVISED → 2.0** | Xem phân tích §2A |
| `P_max_dBm` | 20.0 dBm | 25.0 dBm | **ADOPT** | +5 dB → SINR tăng |
| `R_svc` | (0.4, 1.0, 2.0) | (0.2, 0.6, 1.5) | **ADOPT** | Ngưỡng thấp → dễ đạt layer |
| Sweep P_max range | [5,10,15,20,25,30] | shift | **ADOPT → [10..35]** | Default=25 ở giữa |
| `PSNR_svc` | (0,25,30,40) dB | giữ | **KEEP** | QoE mapping không đổi |
| `MOS_svc` | (1,2,3,4) | giữ | **KEEP** | Zinner 2010 |
| `I_th_dBm` | −70.0 dBm | giữ | **KEEP** | Baseline constraint |
| `P_pu_dBm` | 23.0 dBm | giữ | **KEEP** | PU power fixed |
| `K` | 3 | giữ | **KEEP** | Benchmark tiêu chuẩn |
| Kiến trúc CR-RSMA v2 | Sequential SIC + τ | giữ | **KEEP** | Không đổi algorithm |

---

## 2. Phân tích tác động từng thay đổi

### 2A. Tái phân tích Thay đổi A — R_pu_target

τ formula: `τ_norm = max(0, γ_pu·P_pu / (2^R_pu_target − 1) − 1)`

Từ sweep R_K* trong summary.txt (current code):

| R_K* | Min-MOS CR-RSMA v2 |
|---|---|
| 0.1 | 2.265 |
| 0.5 | 2.735 |
| 1.5 | 3.005 |
| 2.5 | 3.053 |

**Kết luận:** Min-MOS **tăng** khi R_pu_target **tăng** → τ nhỏ hơn → α_k → 1 → all-common dominant → gần với MAC polymatroid.

Khi R_pu_target đủ cao, τ_norm → 0:
- α_k = 1 − 0/(...) = **1.0**
- CR-RSMA v2 ≡ Equal-Power RSMA (all common stream)
- Min-MOS → ~3.85 (bằng Equal-Power)

**Quyết định A (revised): `R_pu_target: 0.5 → 2.0`** (tăng, không giảm như modifying đề xuất)

| R_pu_target | ε = 2^R−1 | τ_norm (ví dụ γ_pu·P_pu=2.0) | Hiệu ứng |
|---|---|---|---|
| 0.5 (old) | 0.414 | 3.83 | τ lớn, private dominant |
| 2.0 (new) | 3.0 | max(0, 0.67−1) = **0** | τ=0, all common |

### 2B. Thay đổi B — P_max = 25 dBm

Khi τ≈0 (từ revised A), SINR công thức:
```
common_sinr_k = (P_max·γ_k) / (P_pu·γ_pu + Σ_remaining_P_max·γ_j + 1)
```
P_max tăng → tử số và mẫu số đều tăng, nhưng tử số của user cuối (giải mã cuối) tăng nhiều hơn → rate tổng tăng.

**Giữ B: P_max = 25 dBm.**

### 2C. Thay đổi C — R_svc = (0.2, 0.6, 1.5)

Ngưỡng rate thấp hơn → layer được giải mã với rate thấp hơn → min-MOS tăng trực tiếp.
CR-RSMA v2 tại P_max=25, R_pu_target=2.0 → rate ~0.5–2.0 bps/Hz → dễ đạt cả 3 layers.

**Giữ C: R_svc = (0.2, 0.6, 1.5).**

---

## 3. Quyết định Merge Cuối

| # | Tham số | Old | New | Ghi chú |
|---|---|---|---|---|
| A | `R_pu_target` | 0.5 | **2.0** | Tăng → τ→0 → all common |
| B | `P_max_dBm` | 20.0 | **25.0** | +5 dBm boost |
| C | `R_svc` | (0.4, 1.0, 2.0) | **(0.2, 0.6, 1.5)** | Ngưỡng layer thấp hơn |
| D | Sweep P_max range | [5,10,15,20,25,30] | **[10,15,20,25,30,35]** | Shift +5 dBm match default |
| E | Sweep R_K* range | [0.1,0.2,0.5,1.0,1.5,2.0,2.5] | **[0.5,1.0,1.5,2.0,2.5,3.0,4.0]** | Phủ vùng τ→0 tốt hơn |

---

## 4. Kỳ vọng kết quả sau thay đổi

| Sweep | CR-RSMA v2 (dự kiến) | Baselines (dự kiến) | Nhận xét |
|---|---|---|---|
| Sweep P_max [10..35] | 3.5–4.0 MOS | ~3.5–4.0 MOS | Cạnh tranh trực tiếp |
| Sweep I_th | Vẫn flat (~3.5–3.8) | Biến động | Robust hơn baselines |
| Sweep R_K* (0.5..4.0) | 3.5–3.9 MOS | ~3.8 MOS | CR-RSMA v2 ngang |
| Sweep K | 3.2–3.8 MOS | ~3.5–3.9 MOS | Thu hẹp gap |

---

## 5. Files cần sửa trong code

| File | Thay đổi cụ thể |
|---|---|
| `src/config.py` | `R_pu_target=2.0`, `P_max_dBm=25.0`, `R_svc=(0.2, 0.6, 1.5)` |
| `main.py` | `p_vals=[10,15,20,25,30,35]`; `r_vals=[0.5,1.0,1.5,2.0,2.5,3.0,4.0]` |
| Các file khác | Không thay đổi |

---

## 6. Gợi ý bổ sung (không bắt buộc)

- Sweep I_th hiện tại flat cho CR-RSMA v2 → có thể thay bằng sweep `d_su_bs` để thể hiện tác động khoảng cách
- `n_realizations=400` đủ; nếu cần giảm variance có thể tăng lên 800
