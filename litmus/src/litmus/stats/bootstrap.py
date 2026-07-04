"""Bootstrap CI and method-selection for small slices.

R14: n<100 auto-routes to bootstrap; n>=100 uses normal approximation.

Public API
----------
choose_method(n) -> str
    Returns 'bootstrap' when n < 100, else 'normal'.

bootstrap_ci(samples, seed) -> tuple[float, float]
    Deterministic percentile-bootstrap confidence interval under a fixed seed.
"""

from __future__ import annotations

import random


def choose_method(n: int) -> str:
    """Return the CI estimation method appropriate for sample size n.

    Parameters
    ----------
    n:
        Number of samples in the slice.

    Returns
    -------
    str
        'bootstrap' when n < 100 (auto-substitution per R14).
        'normal'    when n >= 100.
    """
    return "bootstrap" if n < 100 else "normal"


def bootstrap_ci(
    samples: list[float],
    seed: int,
    n_resamples: int = 2000,
    confidence: float = 0.95,
) -> tuple[float, float]:
    """Compute a percentile-bootstrap confidence interval.

    Deterministic: the same (samples, seed) pair always returns the same
    (lower, upper) tuple.  Different seeds must produce different results.

    Parameters
    ----------
    samples:
        Raw score values for the slice.
    seed:
        Integer seed; drives all randomness so the result is reproducible.
    n_resamples:
        Number of bootstrap resamples (default 2000).
    confidence:
        Confidence level (default 0.95 → 95 % CI).

    Returns
    -------
    tuple[float, float]
        (lower, upper) confidence bounds.
    """
    rng = random.Random(seed)
    n = len(samples)

    boot_means: list[float] = []
    for _ in range(n_resamples):
        resample = [rng.choice(samples) for _ in range(n)]
        boot_means.append(sum(resample) / n)

    boot_means.sort()
    lo_idx = int((1.0 - confidence) / 2.0 * n_resamples)
    hi_idx = int((1.0 + confidence) / 2.0 * n_resamples) - 1
    return (boot_means[lo_idx], boot_means[hi_idx])
