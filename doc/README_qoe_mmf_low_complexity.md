# qoe_mmf_low_complexity — Explanation

## What problem it solves

Each user has a parameter **α ∈ [0,1]** — the fraction of power put into the Base Layer (BL).  
The goal is:

$$\max_{\alpha_1, \alpha_2} \min_k \text{ MOS}_k(\alpha_1, \alpha_2)$$

*"Find the α values that make the worst-off user as happy as possible."*  
This is **Max-Min Fairness**.

---

## The key variable: α

```
α = 1.0  → all power to BL  → low quality, very reliable
α = 0.0  → all power to EL  → high quality, but PU gets interfered
α = 0.6  → 60% BL, 40% EL  → balanced
```

The CR constraint limits how small α can be — too much EL power disturbs the Primary User.

---

## Function signature

```python
alpha_opt, QoE_vals, MMF_QoE, R_SU1_opt, R_SU2_opt, R_PU_opt = qoe_mmf_low_complexity(
    H_SU,       # (N_t, K_su) SU channel matrix
    h_PU,       # (N_t,) PU channel vector
    P_SU,       # (K_su,) transmit power per SU
    P_PU,       # float — PU transmit power
    R_PU_req,   # float — minimum PU rate required (CR constraint)
    rd,         # RDParams — R-D model parameters
    qoe_params, # QoEParams — MOS mapping thresholds
    N_alpha,    # int — grid resolution (default 50)
)
```

---

## Step-by-step walkthrough

### Step 1 — Compute CR threshold τ

```python
eps = 2^R_PU_req - 1
tau = P_PU * ||h_PU||² / eps - 1
```

Maximum total interference the SUs are allowed to cause to the PU.  
Any α combination that exceeds τ is immediately rejected as infeasible.

---

### Step 2 — Inner evaluation function `_eval(alpha)`

```python
cr_interf = sum((1 - alpha_k) * P_SU_k * cross_gain_k)
if cr_interf > tau:  return -inf   # infeasible, skip
```

If this α violates the CR constraint → reject immediately. Otherwise:

```
cr_rsma_rates(α) → R_SU1, R_SU2        (achievable rates)
psnr_from_rate(R1 + R2) → PSNR          (video quality in dB)
psnr_to_mos(PSNR) → MOS per user        (quality score 1–5)
return min(MOS)                          (weakest user's score)
```

---

### Step 3 — Grid search (K = 2 users)

```python
for a0 in [0.0, 0.02, 0.04, ..., 1.0]:   # 50 values
    for a1 in [0.0, 0.02, 0.04, ..., 1.0]:
        val = _eval([a0, a1])
        if val > best → save it
```

Tries all 50 × 50 = **2500 combinations**, keeps the one with the highest min-MOS.

---

### Step 4 — Coordinate descent (K > 2 users)

A full grid over K users would be 50^K combinations — too expensive.  
Instead, fix all others and optimize one α at a time, cycling 20 times:

```
repeat 20 times:
    for each user k:
        try all 50 values of α_k, keep the best
        fix it, move to next user
```

This converges quickly without exploding in cost.

---

### Step 5 — Final evaluation

Once the best α is found, re-run `cr_rsma_rates` one last time to get  
the exact rates and return everything.

---

## What it returns

| Output | Shape | Meaning |
|---|---|---|
| `alpha_opt` | `(K_su,)` | Best power split found, e.g. `[0.62, 0.58]` |
| `QoE_vals` | `(K_su,)` | MOS per user, e.g. `[4.2, 4.1]` |
| `MMF_QoE` | float | Min MOS = `4.1` (the bottleneck user) |
| `R_SU1_opt` | `(K_su,)` | BL rate per user (bps/Hz) |
| `R_SU2_opt` | `(K_su,)` | EL rate per user (bps/Hz) |
| `R_PU_opt` | float | PU rate — must be ≥ `R_PU_req = 1.0` |

---

## Visual intuition

```
MOS landscape over (α1, α2):

α2
1.0 │  ░░░░▒▒▒▒▓▓▓▓████▓▓░░
    │  ░░░▒▒▒▒▓▓████████▓▒░
0.5 │  ░░▒▒▒▓▓███▓▓▓▓▓▒▒░░
    │  ░░▒▒▒▓▓▓▓▒▒▒░░░░░░░  ← CR constraint cuts off bottom-right
0.0 └──────────────────────
    0.0      0.5      1.0  α1
         ▲ find the ████ peak = best min-MOS
```

---

## How it connects to the pipeline

```
channel_generate → H_SU, h_PU
                        │
         qoe_mmf_low_complexity(H_SU, h_PU, P_SU, ...)
                        │
              internally calls:
                cr_rsma_rates   → rates
                psnr_from_rate  → PSNR
                psnr_to_mos     → MOS
                        │
              returns alpha_opt, MMF_QoE
                        │
                   main.py accumulates over 200 trials → average MMF
```
