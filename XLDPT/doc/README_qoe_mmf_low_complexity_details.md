# Detailed Explanation: Key Lines in qoe_mmf_low_complexity

---

## 1. Convert PU rate requirement to SINR threshold

```python
eps = 2.0 ** R_PU_req - 1.0
```
- **Purpose:** Converts the minimum required PU rate (in bps/Hz) to the minimum SINR the PU needs.
- **Why:** Shannon's formula: $R = \log_2(1 + \text{SINR})$ → $\text{SINR}_{\min} = 2^{R_{req}} - 1$
- **Example:** If `R_PU_req = 1.0`, then `eps = 1.0` (PU needs SINR ≥ 1.0).

---

## 2. Compute CR interference threshold (tau)

```python
tau = max(P_PU * np.linalg.norm(h_PU_flat) ** 2 / eps - 1.0, 0.0)
```
- **Purpose:** Calculates the maximum interference the SUs can cause to the PU while still allowing the PU to meet its rate requirement.
- **Formula:**
  $$\tau = \frac{P_{PU} \|h_{PU}\|^2}{\varepsilon} - 1$$
- **Why:** Ensures the PU's SINR stays above the required threshold. If the PU's channel is weak, tau can be zero (no EL allowed).

---

## 3. Pre-compute cross-channel gains

```python
cross_gains = np.array([
    np.abs(h_PU_flat.conj() @ H_SU[:, k]) ** 2
    for k in range(K_su)
])
```
- **Purpose:** For each SU, measures how much its signal leaks into the PU's receiver.
- **How:** Dot product between PU channel and SU-k's channel, squared magnitude.
- **Why:** Used to check if a given α allocation will violate the CR constraint.

---

## 4. Create α grid

```python
alpha_grid = np.linspace(0.0, 1.0, N_alpha)
```
- **Purpose:** Generates a list of candidate α values (power split between BL and EL) to try in the optimizer.
- **Example:** With `N_alpha=50`, this is `[0.0, 0.02, ..., 1.0]`.

---

## 5. Initialize best solution trackers

```python
best_MMF = -np.inf
alpha_opt = 0.5 * np.ones(K_su)
```
- **Purpose:**
  - `best_MMF`: Tracks the best (highest) min-MOS found so far (starts at −∞ so any real value is better).
  - `alpha_opt`: Stores the best α vector found (starts at 0.5 for all users, i.e., equal BL/EL split).

---

## Summary diagram

```
PU channel strength  →  ||h_PU||²
                              ↓
                    tau = how much interference PU can tolerate
                              ↓
cross_gains[k] = how much SU-k leaks toward PU
                              ↓
CR check:  sum((1-α_k) * P_k * cross_gains[k])  ≤  tau ?
           └─── EL power ───┘
                              ↓
          if YES → feasible, evaluate MOS
          if NO  → skip this α combination
```
