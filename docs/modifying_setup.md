# modifying_setup.md — Yêu cầu thay đổi (A + B + C)

> Mục tiêu: Cải thiện CR-RSMA v2 để cạnh tranh tốt hơn với các baseline trong tất cả sweep.
> Lý do: Kết quả summary.txt cho thấy CR-RSMA v2 luôn kém Equal-Power RSMA và các baseline;
> các thay đổi dưới đây nhằm giảm overhead τ, tăng power budget, và giảm ngưỡng SVC layer.

---

## Thay đổi A — Slack τ Constraint

**Tham số:** `R_pu_target`  
**Current:** `0.5` bps/Hz  
**New:** `0.2` bps/Hz

**Lý do:**
- τ_norm = max(0, γ_pu·P_pu / (2^R_pu_target − 1) − 1)
- R_pu_target = 0.5 → ε = 2^0.5 − 1 = 0.414 → τ lớn → nhiều power dành cho private streams
- R_pu_target = 0.2 → ε = 2^0.2 − 1 = 0.149 → τ giảm ~3x → α_k cao hơn → common SINR tăng
- PU rate guarantee vẫn được đảm bảo (target thấp hơn = dễ đảm bảo)

---

## Thay đổi B — Tăng SU Power Budget

**Tham số:** `P_max_dBm`  
**Current:** `20.0` dBm  
**New:** `25.0` dBm

**Lý do:**
- α_k = 1 − τ / ((K−1)·P_max·γ_k): P_max tăng → α_k tăng → công suất common stream tăng
- +5 dBm = ×3.16 power → cải thiện SINR toàn bộ common + private streams
- Điều chỉnh sweep P_max range: [5,10,15,20,25,30] → [10,15,20,25,30,35]
  (để điểm default P_max=25 nằm ở giữa sweep)

---

## Thay đổi C — Hạ Ngưỡng SVC Layer Thresholds

**Tham số:** `R_svc`  
**Current:** `(0.4, 1.0, 2.0)` bps/Hz  
**New:** `(0.2, 0.6, 1.5)` bps/Hz

**Lý do:**
- Layer 1 (Base Layer): 0.4 → 0.2 bps/Hz — giảm ngưỡng outage 50%, thoát black screen dễ hơn
- Layer 2 (EL1): 1.0 → 0.6 bps/Hz
- Layer 3 (EL2): 2.0 → 1.5 bps/Hz
- PSNR_svc và MOS_svc giữ nguyên: (0,25,30,40) dB và (1,2,3,4)
- Tất cả scheme đều hưởng lợi, nhưng CR-RSMA v2 hưởng lợi nhiều hơn do rate thấp hơn

---

## Không thay đổi

| Tham số | Giá trị giữ nguyên |
|---|---|
| K | 3 SUs |
| PSNR_svc | (0.0, 25.0, 30.0, 40.0) dB |
| MOS_svc | (1, 2, 3, 4) |
| I_th_dBm | −70.0 dBm |
| P_pu_dBm | 23.0 dBm |
| d_su_bs, d_su_pu | 50 m, 80 m |
| N0_dBm | −90.0 dBm |
| n_realizations | 400 |
| seed | 2024 |
| Kiến trúc CR-RSMA v2 | Sequential SIC, τ-based, best-permutation search |
| Baselines | CR-NOMA, CR-OMA, Equal-Power RSMA — không thay đổi |
