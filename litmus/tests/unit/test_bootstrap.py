"""RED tests: bootstrap routing discipline — TC-M4-14b (R14).

Confirms observable behaviors:
  (1) choose_method(n) selects 'bootstrap' when n < 100 (auto-substitution).
  (2) choose_method(n) selects 'normal' when n >= 100.
  (3) bootstrap_ci(samples, seed) is deterministic under a fixed seed.
  (4) The boundary n=99 still routes to bootstrap; n=100 routes to normal.

Fails with ModuleNotFoundError until M4-T02 implements
  src/litmus/stats/bootstrap.py

Milestone: M4, plan/m4a-stats-core.md task M4-T02r.
"""

from __future__ import annotations

import random

# RED: litmus.stats.bootstrap does not exist yet.
# Expected failure: ModuleNotFoundError: No module named 'litmus.stats.bootstrap'
from litmus.stats.bootstrap import bootstrap_ci, choose_method

# ---------------------------------------------------------------------------
# Deterministic fixed-seed fixture
# ---------------------------------------------------------------------------


def _small_slice_samples(seed: int = 42, n: int = 80) -> list[float]:
    """Fixed-seed score samples simulating a small slice (n=80 < 100).

    Uses Python random so there is no numpy/scipy dependency in the fixture.
    Same output on every Python run for the same seed.
    """
    rng = random.Random(seed)
    return [rng.gauss(0.75, 0.1) for _ in range(n)]


# ---------------------------------------------------------------------------
# TC-M4-14b happy path: n=80 → bootstrap
# ---------------------------------------------------------------------------


def test_small_slice_n80_uses_bootstrap_path() -> None:
    """choose_method returns 'bootstrap' for a small slice (n=80 < 100).

    Given  a slice with n=80 items (n < 100).
    When   choose_method(80) is called.
    Then   the return value is 'bootstrap', not 'normal'.

    TC-M4-14b | R14 n<100 bootstrap auto-substitution.
    """
    method = choose_method(80)
    assert method == "bootstrap", (
        f"Expected 'bootstrap' for n=80 (n<100); got {method!r}"
    )


def test_bootstrap_ci_reproducible_under_fixed_seed() -> None:
    """bootstrap_ci(samples, seed) produces identical CI on repeated calls.

    Given  a fixed-seed slice of n=80 samples.
    When   bootstrap_ci is called twice with seed=42.
    Then   both calls return identical (lower, upper) tuples (deterministic).

    TC-M4-14b | R14 bootstrap determinism under fixed seed.
    """
    samples = _small_slice_samples()
    ci_first = bootstrap_ci(samples, seed=42)
    ci_second = bootstrap_ci(samples, seed=42)

    assert ci_first == ci_second, (
        f"bootstrap_ci must be deterministic under fixed seed; "
        f"got {ci_first!r} != {ci_second!r}"
    )
    lower, upper = ci_first
    assert lower < upper, f"CI lower must be < upper; got lower={lower!r}, upper={upper!r}"


# ---------------------------------------------------------------------------
# TC-M4-14b edge path: boundary n=99 → bootstrap, n=100 → normal
# ---------------------------------------------------------------------------


def test_boundary_n99_still_uses_bootstrap() -> None:
    """choose_method(99) returns 'bootstrap' (boundary: still below 100).

    Given  n=99 (the last value below the 100-sample threshold).
    When   choose_method(99) is called.
    Then   the return value is 'bootstrap'.

    TC-M4-14b (edge: boundary n=99) | R14 bootstrap threshold is exclusive at 100.
    """
    method = choose_method(99)
    assert method == "bootstrap", (
        f"Expected 'bootstrap' for n=99 (still < 100); got {method!r}"
    )


def test_boundary_n100_uses_normal_path() -> None:
    """choose_method(100) returns 'normal' (first value at or above threshold).

    Given  n=100 (at the bootstrap/normal boundary).
    When   choose_method(100) is called.
    Then   the return value is 'normal'.

    TC-M4-14b (edge: boundary n=100) | R14 bootstrap threshold exclusive upper bound.
    """
    method = choose_method(100)
    assert method == "normal", (
        f"Expected 'normal' for n=100 (n>=100); got {method!r}"
    )


# ---------------------------------------------------------------------------
# TC-M4-14b adversarial: different seed → different CI
# ---------------------------------------------------------------------------


def test_bootstrap_ci_different_seeds_differ() -> None:
    """Different seeds produce different bootstrap CI results (not identical output).

    Given  the same samples but two different seeds.
    When   bootstrap_ci is called with seed=1 and seed=999.
    Then   the two CIs differ (seed actually drives randomness, not a no-op).

    TC-M4-14b (adversarial: seed not ignored) | R14 bootstrap determinism is genuine.
    """
    samples = _small_slice_samples(n=80)
    ci_seed1 = bootstrap_ci(samples, seed=1)
    ci_seed999 = bootstrap_ci(samples, seed=999)

    # Seeds must actually produce different results; if equal the seed is ignored
    assert ci_seed1 != ci_seed999, (
        "bootstrap_ci with seed=1 and seed=999 returned identical CIs; "
        "the seed parameter must genuinely drive randomness"
    )
