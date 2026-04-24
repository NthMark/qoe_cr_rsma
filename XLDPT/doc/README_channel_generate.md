# channel_generate — Explanation

## What it does — in plain terms

Imagine you're calling someone on a phone. The signal travels through the air and gets **randomly distorted** before it arrives — walls, reflections, interference. That random distortion is called a **fading channel**. This function simulates that randomness.

---

## The physical setup

```
SU1 ──┐
SU2 ──┼──── (wireless channel) ────► BS (base station, 2 antennas)
PU  ──┘
```

- **K_su = 2** secondary users (SU) transmitting
- **PU = 1** primary user transmitting
- **N_t = 2** antennas at the base station (BS receives)
- **N_channel = 200** independent random scenarios (Monte Carlo trials)

---

## Function signature

```python
H_SU, h_PU = channel_generate(
    N_t       = 2,          # number of BS receive antennas
    K_su      = 2,          # number of secondary users
    N_channel = 200,        # number of Monte Carlo channel realizations
    sigma_SU  = [1.0, 1.0], # path-loss scale per SU (larger = closer to BS)
    sigma_PU  = 1.0,        # path-loss scale for PU
    rng       = None,       # optional random number generator (for reproducibility)
)
```

---

## What the output arrays mean

| Variable | Shape | Meaning |
|---|---|---|
| `H_SU` | `(N_t, K_su, N_channel)` | Channel from each SU to each BS antenna, for N_channel trials |
| `h_PU` | `(N_t, 1, N_channel)` | Channel from PU to each BS antenna, for N_channel trials |

To access **user k=0, trial n=5**:
```python
h_k = H_SU[:, 0, 5]   # shape (2,) — one complex number per BS antenna
```

---

## Why complex numbers?

A wireless signal has two properties — **amplitude** (strength) and **phase** (timing offset).  
A complex number `a + jb` captures both at once:

- `|a + jb|` = signal strength
- `angle(a + jb)` = phase shift

---

## Why `sigma_SU`?

`sigma_SU = [1.0, 1.0]` controls **path loss** — how far each user is from the BS.  
A smaller `sigma` means a weaker average signal (user is farther away).  
Both users have equal distance here, so both have `sigma = 1.0`.

Example: if SU1 is far away you might set `sigma_SU = [0.5, 1.0]`.

---

## Rayleigh fading — the math, simply

```python
H_SU[:, k, :] = sqrt(sigma/2) * (normal() + j * normal())
```

Each channel coefficient is drawn from a **Gaussian distribution** (bell curve) independently  
for real and imaginary parts. This is the standard model for **rich multipath environments**  
(many signal reflections, e.g. urban areas). The result: channel strength follows a  
**Rayleigh distribution** — most likely moderate, occasionally very weak or very strong.

---

## Summary in one sentence

> "Give me 200 random wireless channel samples between 2 SUs + 1 PU and a 2-antenna  
> base station, following the Rayleigh fading model."

---

## How it connects to the rest of the pipeline

```
channel_generate(...)
       │
       │  H_SU[:, k, n]  ← channel vector for user k, trial n
       ▼
cr_rsma_rates(H_SU, h_PU, alpha, Pt, ...)
       │
       │  R_SU1, R_SU2   ← achievable rates (bps/Hz)
       ▼
psnr_from_rd_curve(R, R_arr, D_arr)
       │
       │  PSNR (dB)
       ▼
psnr_to_mos(psnr)
       │
       │  MOS score (1–5)
       ▼
qoe_mmf_low_complexity(...)   ← finds best alpha α*
```
