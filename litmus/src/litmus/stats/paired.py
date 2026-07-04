"""Paired-difference test module.

R13/R14: paired-only comparison path; overlapping-CI comparison is a
structurally forbidden hard error (OverlappingCIComparisonError).

Public API
----------
paired_diff(a, b) -> PairedResult
    Compute mean(b-a), confidence interval, and paired t-test p-value.

compare(ci_a, ci_b) -> never
    Always raises OverlappingCIComparisonError.  Two bare CI tuples
    cannot be compared; use paired_diff() with raw paired samples.

OverlappingCIComparisonError
    Exception signalling a forbidden overlapping-CI comparison attempt.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass

import scipy.stats  # type: ignore[import-untyped]


class OverlappingCIComparisonError(Exception):
    """Raised when compare() is given two bare CI tuples.

    Overlapping-CI comparison is structurally forbidden by R14.
    Use paired_diff() with raw paired samples instead.
    """


@dataclass(frozen=True)
class PairedResult:
    """Result of a paired difference test.

    Attributes
    ----------
    delta:
        Mean difference mean(b) - mean(a).  Positive when b > a.
    ci:
        (lower, upper) confidence interval for the mean difference.
        The interval always brackets delta for non-degenerate inputs.
    p_value:
        Two-tailed p-value from the paired t-test.
    significant:
        True when p_value < alpha (default alpha=0.05).
    """

    delta: float
    ci: tuple[float, float]
    p_value: float
    significant: bool


def paired_diff(
    a: list[float],
    b: list[float],
    alpha: float = 0.05,
) -> PairedResult:
    """Compute a paired difference test comparing b against a.

    Parameters
    ----------
    a, b:
        Paired score lists of equal length.  Elements must correspond
        one-to-one (same evaluation items in the same order).
    alpha:
        Significance level (default 0.05).

    Returns
    -------
    PairedResult
        delta = mean(b - a), CI at (1 - alpha) confidence, p_value,
        and significant flag (p_value < alpha).

    Raises
    ------
    ValueError
        When a and b have different lengths.
    """
    if len(a) != len(b):
        raise ValueError(
            f"a and b must be the same length; got len(a)={len(a)}, len(b)={len(b)}"
        )

    diffs: list[float] = [bi - ai for ai, bi in zip(a, b)]
    delta: float = statistics.mean(diffs)

    # Paired t-test: H0 mean(b - a) == 0
    t_result = scipy.stats.ttest_rel(b, a)
    p_value: float = float(t_result.pvalue)

    # Confidence interval for the mean difference via t-distribution
    sem: float = float(scipy.stats.sem(diffs))
    n: int = len(diffs)
    ci_lo, ci_hi = scipy.stats.t.interval(
        confidence=1.0 - alpha,
        df=n - 1,
        loc=delta,
        scale=sem,
    )

    return PairedResult(
        delta=delta,
        ci=(float(ci_lo), float(ci_hi)),
        p_value=p_value,
        significant=p_value < alpha,
    )


def compare(
    ci_a: tuple[float, float],
    ci_b: tuple[float, float],
) -> None:
    """Structurally refuse any overlapping-CI comparison.

    This function always raises OverlappingCIComparisonError because
    comparing two independent confidence intervals as a substitute for
    a paired difference test is forbidden by R14.

    Parameters
    ----------
    ci_a, ci_b:
        The two bare CI tuples that the caller attempted to compare.

    Raises
    ------
    OverlappingCIComparisonError
        Always.  Use paired_diff() with raw paired samples instead.
    """
    raise OverlappingCIComparisonError(
        f"Overlapping-CI comparison is forbidden (R14). "
        f"Received ci_a={ci_a!r}, ci_b={ci_b!r}. "
        f"Use paired_diff() with raw paired samples instead."
    )
