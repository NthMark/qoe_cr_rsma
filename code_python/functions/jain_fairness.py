"""jain_fairness.py  —  Jain's Fairness Index."""
import numpy as np


def jain_fairness(qoe: np.ndarray) -> float:
    """J = (sum x_k)^2 / (K * sum x_k^2),  J in [1/K, 1]."""
    qoe = np.asarray(qoe, dtype=float)
    return float(qoe.sum() ** 2 / (len(qoe) * (qoe ** 2).sum() + 1e-30))
