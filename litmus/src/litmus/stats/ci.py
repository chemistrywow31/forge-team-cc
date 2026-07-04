"""ScoreResult: every reported score must carry a confidence interval.

R14: CI-on-every-score — bare-mean construction is a hard error.
The dataclass requires all four fields; calling ScoreResult(mean=x)
without ci_lower/ci_upper/n raises TypeError at construction time.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScoreResult:
    """A scored evaluation result with a mandatory confidence interval.

    All four parameters are required positional-or-keyword arguments.
    Attempting ``ScoreResult(mean=x)`` without CI fields raises TypeError.

    Attributes
    ----------
    mean:
        Point estimate for the score (0.0–1.0 typically).
    ci_lower:
        Lower bound of the confidence interval (must be < ci_upper).
    ci_upper:
        Upper bound of the confidence interval (must be > ci_lower).
    n:
        Sample size used to compute the CI.
    """

    mean: float
    ci_lower: float
    ci_upper: float
    n: int

    def __post_init__(self) -> None:
        if self.ci_lower >= self.ci_upper:
            raise ValueError(
                f"ci_lower must be strictly less than ci_upper; "
                f"got ci_lower={self.ci_lower!r}, ci_upper={self.ci_upper!r}"
            )
