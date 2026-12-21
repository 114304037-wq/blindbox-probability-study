"""Blind-box collection models: exact distributions and Monte Carlo simulation.

Model definitions
-----------------
1) random: each draw independently returns one of k equally likely styles
   (sampling with replacement).
2) exchange: a duplicate creates one coupon. After the third accumulated
   duplicate coupon, one currently missing style is redeemed immediately and
   the coupon counter resets to zero. Coupons persist when a new style is drawn.
   Redemption itself does not count as a paid draw.
3) box: a guaranteed complete box contains exactly one of each k styles, so
   exactly k paid draws are required.

The primary cost is the number of paid draws required to own all k styles.
"""
from __future__ import annotations

import math
from typing import Dict, Iterable, List, Tuple

import numpy as np

RULES = ("random", "exchange", "box")
RULE_LABELS = {
    "random": "純隨機單抽",
    "exchange": "重複兌換制",
    "box": "保證完整端盒",
}


def validate_k(k: int) -> int:
    if isinstance(k, bool) or int(k) != k or int(k) < 1:
        raise ValueError("k 必須是大於或等於 1 的整數。")
    return int(k)


def discrete_quantile_from_pmf(pmf: np.ndarray, probability: float) -> int:
    """Smallest integer n such that P(T <= n) >= probability.

    pmf[0] is P(T=0), pmf[1] is P(T=1), and so on.
    """
    if not 0 < probability < 1:
        raise ValueError("probability 必須介於 0 與 1 之間。")
    cdf = np.cumsum(pmf)
    hits = np.flatnonzero(cdf >= probability)
    if len(hits) == 0:
        raise RuntimeError(
            "目前分布截斷範圍不足以計算此分位數，請提高 max_n 或降低 tail_tol。"
        )
    return int(hits[0])


def exact_random_distribution(k: int, tail_tol: float = 1e-12) -> Tuple[np.ndarray, Dict[str, float]]:
    """Exact PMF for the classical Coupon Collector problem.

    Uses T = G_1 + ... + G_k, where G_j are independent geometric waiting
    times with success probability j/k. The recurrence below convolves these
    geometric distributions in O(k * N) time.
    """
    k = validate_k(k)
    if not 0 < tail_tol < 1:
        raise ValueError("tail_tol 必須介於 0 與 1 之間。")

    if k == 1:
        max_n = 1
    else:
        # Union bound: P(T > n) <= k * (1 - 1/k)^n.
        max_n = max(k, math.ceil(math.log(tail_tol / k) / math.log1p(-1 / k)) + 2)

    previous = np.zeros(max_n + 1, dtype=float)
    previous[0] = 1.0  # Distribution of a zero-stage sum.

    for j in range(1, k + 1):
        success = j / k
        failure = 1.0 - success
        current = np.zeros(max_n + 1, dtype=float)
        for n in range(1, max_n + 1):
            current[n] = failure * current[n - 1] + success * previous[n - 1]
        previous = current

    probabilities = np.arange(1, k + 1, dtype=float) / k
    mean = float(np.sum(1.0 / probabilities))
    variance = float(np.sum((1.0 - probabilities) / (probabilities ** 2)))
    moments = {"mean": mean, "sd": math.sqrt(variance), "tail_mass": max(0.0, 1.0 - float(previous.sum()))}
    return previous, moments


def _exchange_transition(k: int) -> Tuple[List[Tuple[int, int]], np.ndarray, np.ndarray, np.ndarray]:
    """Build transient transition matrix Q and one-step absorption vector a.

    Transient state (i, r): i styles owned, r duplicate coupons (0, 1, 2).
    Row-vector convention: state_probabilities_next = state_probabilities @ Q.
    """
    k = validate_k(k)
    states = [(i, r) for i in range(k) for r in range(3)]
    index = {state: position for position, state in enumerate(states)}
    size = len(states)
    q_matrix = np.zeros((size, size), dtype=float)
    absorb = np.zeros(size, dtype=float)

    for row, (owned, coupons) in enumerate(states):
        p_new = (k - owned) / k
        p_duplicate = owned / k

        # A new style is drawn.
        if owned + 1 == k:
            absorb[row] += p_new
        else:
            q_matrix[row, index[(owned + 1, coupons)]] += p_new

        # A duplicate is drawn.
        if coupons < 2:
            q_matrix[row, index[(owned, coupons + 1)]] += p_duplicate
        else:
            # The third duplicate coupon triggers one free redemption.
            if owned + 1 == k:
                absorb[row] += p_duplicate
            else:
                q_matrix[row, index[(owned + 1, 0)]] += p_duplicate

    row_sums = q_matrix.sum(axis=1) + absorb
    if not np.allclose(row_sums, 1.0, atol=1e-12):
        raise AssertionError("兌換制轉移矩陣的列和加吸收機率必須等於 1。")

    alpha = np.zeros(size, dtype=float)
    alpha[index[(0, 0)]] = 1.0
    return states, q_matrix, absorb, alpha


def exact_exchange_distribution(
    k: int, tail_tol: float = 1e-12, max_n: int = 100_000
) -> Tuple[np.ndarray, Dict[str, float]]:
    """Exact PMF for the duplicate-coupon redemption Markov chain."""
    k = validate_k(k)
    if not 0 < tail_tol < 1:
        raise ValueError("tail_tol 必須介於 0 與 1 之間。")

    _, q_matrix, absorb, alpha = _exchange_transition(k)
    identity_minus_q = np.eye(q_matrix.shape[0]) - q_matrix
    ones = np.ones(q_matrix.shape[0], dtype=float)

    # First and second moments for the absorption time, measured in draws.
    expected_from_state = np.linalg.solve(identity_minus_q, ones)
    second_from_state = np.linalg.solve(
        identity_minus_q, ones + 2.0 * q_matrix @ expected_from_state
    )
    mean = float(alpha @ expected_from_state)
    second_moment = float(alpha @ second_from_state)
    variance = max(0.0, second_moment - mean ** 2)

    # Forward propagation produces the full absorption-time PMF.
    state_probability = alpha.copy()
    pmf_values = [0.0]  # index 0 corresponds to zero draws
    for _draw in range(1, max_n + 1):
        pmf_values.append(float(state_probability @ absorb))
        state_probability = state_probability @ q_matrix
        if float(state_probability.sum()) < tail_tol:
            break
    else:
        raise RuntimeError("兌換制 PMF 超過 max_n 仍未達到尾端容許值。")

    pmf = np.asarray(pmf_values, dtype=float)
    moments = {
        "mean": mean,
        "sd": math.sqrt(variance),
        "tail_mass": max(0.0, float(state_probability.sum())),
    }
    return pmf, moments


def exact_box_distribution(k: int) -> Tuple[np.ndarray, Dict[str, float]]:
    """Exact PMF for a guaranteed complete box: T is identically k."""
    k = validate_k(k)
    pmf = np.zeros(k + 1, dtype=float)
    pmf[k] = 1.0
    return pmf, {"mean": float(k), "sd": 0.0, "tail_mass": 0.0}


def exact_distribution(k: int, rule: str, tail_tol: float = 1e-12):
    if rule == "random":
        return exact_random_distribution(k, tail_tol)
    if rule == "exchange":
        return exact_exchange_distribution(k, tail_tol)
    if rule == "box":
        return exact_box_distribution(k)
    raise ValueError(f"未知規則：{rule}。可用規則：{', '.join(RULES)}")


def exact_summary(k: int, rule: str, tail_tol: float = 1e-12) -> Dict[str, float]:
    pmf, moments = exact_distribution(k, rule, tail_tol)
    return {
        "k": int(k),
        "rule": rule,
        "mean": moments["mean"],
        "sd": moments["sd"],
        "q95": discrete_quantile_from_pmf(pmf, 0.95),
        "q99": discrete_quantile_from_pmf(pmf, 0.99),
        "tail_mass": moments["tail_mass"],
    }


def simulate_random(k: int, n_simulations: int, rng: np.random.Generator) -> np.ndarray:
    """Vectorized Monte Carlo simulation for independent uniform draws."""
    k = validate_k(k)
    if n_simulations < 1:
        raise ValueError("n_simulations 必須至少為 1。")
    seen = np.zeros((n_simulations, k), dtype=bool)
    draws = np.zeros(n_simulations, dtype=np.int32)
    active = np.ones(n_simulations, dtype=bool)

    while np.any(active):
        rows = np.flatnonzero(active)
        styles = rng.integers(0, k, size=len(rows))
        seen[rows, styles] = True
        draws[rows] += 1
        active[rows] = ~seen[rows].all(axis=1)
    return draws


def simulate_exchange(k: int, n_simulations: int, rng: np.random.Generator) -> np.ndarray:
    """Monte Carlo simulation of the 3-duplicate-coupon exchange rule."""
    k = validate_k(k)
    if n_simulations < 1:
        raise ValueError("n_simulations 必須至少為 1。")

    owned = np.zeros((n_simulations, k), dtype=bool)
    coupons = np.zeros(n_simulations, dtype=np.int8)
    draws = np.zeros(n_simulations, dtype=np.int32)
    active = np.ones(n_simulations, dtype=bool)

    while np.any(active):
        rows = np.flatnonzero(active)
        styles = rng.integers(0, k, size=len(rows))
        is_duplicate = owned[rows, styles]
        owned[rows, styles] = True
        draws[rows] += 1

        duplicate_rows = rows[is_duplicate]
        coupons[duplicate_rows] += 1
        redeem_rows = duplicate_rows[coupons[duplicate_rows] == 3]

        # Redeem the first missing style. The identity does not change the
        # number of styles owned, so choosing the first missing one is valid.
        for row in redeem_rows:
            missing = np.flatnonzero(~owned[row])
            if len(missing) > 0:
                owned[row, missing[0]] = True
            coupons[row] = 0

        active[rows] = ~owned[rows].all(axis=1)
    return draws


def simulate_box(k: int, n_simulations: int, rng: np.random.Generator | None = None) -> np.ndarray:
    """Guaranteed complete box: exactly k paid draws for every trial."""
    k = validate_k(k)
    if n_simulations < 1:
        raise ValueError("n_simulations 必須至少為 1。")
    return np.full(n_simulations, k, dtype=np.int32)


def simulate(k: int, rule: str, n_simulations: int, seed: int) -> np.ndarray:
    """Run one reproducible simulation batch."""
    rng = np.random.default_rng(seed)
    if rule == "random":
        return simulate_random(k, n_simulations, rng)
    if rule == "exchange":
        return simulate_exchange(k, n_simulations, rng)
    if rule == "box":
        return simulate_box(k, n_simulations, rng)
    raise ValueError(f"未知規則：{rule}。")


def simulation_summary(values: np.ndarray) -> Dict[str, float]:
    values = np.asarray(values, dtype=float)
    n = len(values)
    if n < 1:
        raise ValueError("模擬結果不可為空。")
    ordered = np.sort(values)

    def q_type1(probability: float) -> int:
        # Empirical inverse-CDF quantile: sorted[ceil(p*n)-1].
        index = max(0, min(n - 1, math.ceil(probability * n) - 1))
        return int(ordered[index])

    mean = float(values.mean())
    sd = float(values.std(ddof=1)) if n > 1 else 0.0
    return {
        "n_simulations": n,
        "mean": mean,
        "sd": sd,
        "mean_se": sd / math.sqrt(n),
        "q95": q_type1(0.95),
        "q99": q_type1(0.99),
    }
