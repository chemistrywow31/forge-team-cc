"""E2E: acceptance-env bootstrap + BC6 email deep-link precondition (M5-T10).

TC-M5-ENV-1: acceptance-env bootstrap smoke passes; config refuses to start
without the BC6 email deep-link env.

Scenarios tested (idempotent — no docker compose mutations):
  1. scripts/acceptance-env.sh exists and is valid bash.
  2. --check mode exits 0 when LITMUS_EMAIL_DEEP_LINK_BASE_URL is set.
  3. --check mode reports the BC6 required env var in its output.
  4. config.py raises a clear error when LITMUS_EMAIL_DEEP_LINK_BASE_URL is absent.
  5. config.py loads cleanly when LITMUS_EMAIL_DEEP_LINK_BASE_URL is present.

BC6: email deep-link is the minimum notification channel and a deployment
precondition (spec §8.3, §12 D-4); the config must refuse to start without it.

Requirements: BC6; spec §8.3 + §12 D-4; R26.
Test case: TC-M5-ENV-1 (machine oracle, this file).
Milestone: M5 (m5e-acceptance.md M5-T10).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_LITMUS_ROOT: Path = Path(__file__).parent.parent.parent
_SCRIPTS_DIR: Path = _LITMUS_ROOT / "scripts"
_ACCEPTANCE_SCRIPT: Path = _SCRIPTS_DIR / "acceptance-env.sh"


# ---------------------------------------------------------------------------
# TC-M5-ENV-1a: acceptance-env.sh --check (idempotent, no compose)
# ---------------------------------------------------------------------------


class TestAcceptanceEnvScript:
    """TC-M5-ENV-1a: acceptance-env.sh exists and --check mode works."""

    def test_script_exists(self) -> None:
        """scripts/acceptance-env.sh must exist (M5-T10 NEW file)."""
        assert _ACCEPTANCE_SCRIPT.exists(), (
            f"scripts/acceptance-env.sh not found at {_ACCEPTANCE_SCRIPT}"
        )

    def test_script_is_valid_bash(self) -> None:
        """acceptance-env.sh must pass bash syntax check (bash -n)."""
        result = subprocess.run(
            ["bash", "-n", str(_ACCEPTANCE_SCRIPT)],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, (
            f"bash -n failed on acceptance-env.sh: {result.stderr}"
        )

    def test_check_mode_exits_0_with_bc6_env(self) -> None:
        """acceptance-env.sh --check exits 0 when LITMUS_EMAIL_DEEP_LINK_BASE_URL is set.

        --check is idempotent (no docker compose or DB mutations).
        BC6: the script acknowledges the precondition as satisfied.
        """
        env = {k: v for k, v in os.environ.items()}
        env["LITMUS_EMAIL_DEEP_LINK_BASE_URL"] = "https://litmus.example.com"
        result = subprocess.run(
            ["bash", str(_ACCEPTANCE_SCRIPT), "--check"],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(_LITMUS_ROOT),
        )
        assert result.returncode == 0, (
            f"acceptance-env.sh --check must exit 0 when BC6 env is set; "
            f"got {result.returncode}.\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )

    def test_check_mode_reports_email_deep_link_var(self) -> None:
        """acceptance-env.sh --check must report LITMUS_EMAIL_DEEP_LINK_BASE_URL in output.

        BC6 precondition must be visible in the reported env schema so operators
        know which var to set before deployment.
        """
        env = {k: v for k, v in os.environ.items()}
        env["LITMUS_EMAIL_DEEP_LINK_BASE_URL"] = "https://litmus.example.com"
        result = subprocess.run(
            ["bash", str(_ACCEPTANCE_SCRIPT), "--check"],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(_LITMUS_ROOT),
        )
        combined = (result.stdout + result.stderr).lower()
        assert "email" in combined or "litmus_email_deep_link_base_url" in combined.upper(), (
            f"--check must report the email deep-link env var; "
            f"combined output: {result.stdout + result.stderr!r}"
        )

    def test_check_mode_exits_nonzero_without_bc6_env(self) -> None:
        """acceptance-env.sh --check exits non-zero when BC6 env is absent.

        BC6 is a deployment precondition; the check mode enforces it.
        """
        env = {k: v for k, v in os.environ.items()}
        env.pop("LITMUS_EMAIL_DEEP_LINK_BASE_URL", None)
        result = subprocess.run(
            ["bash", str(_ACCEPTANCE_SCRIPT), "--check"],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(_LITMUS_ROOT),
        )
        assert result.returncode != 0, (
            f"acceptance-env.sh --check must exit non-zero when BC6 env is absent; "
            f"got {result.returncode}.\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )


# ---------------------------------------------------------------------------
# TC-M5-ENV-1b: config.py BC6 startup precondition (monkeypatch env)
# ---------------------------------------------------------------------------


class TestBC6ConfigPrecondition:
    """TC-M5-ENV-1b: config.py raises on missing BC6 env; loads cleanly with it."""

    def test_raises_without_email_deep_link_env(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Given LITMUS_EMAIL_DEEP_LINK_BASE_URL is unset,
        When check_bc6_startup_config() is called,
        Then it raises ValueError naming the missing BC6 precondition.

        BC6: 'email deep-link is a deployment precondition, not optional' (spec §12 D-4).
        """
        monkeypatch.delenv("LITMUS_EMAIL_DEEP_LINK_BASE_URL", raising=False)
        from litmus.config import Settings, check_bc6_startup_config

        s = Settings()
        with pytest.raises(ValueError, match=r"(?i)email|bc6|deep.link") as exc_info:
            check_bc6_startup_config(s)
        # Ensure the error message is informative
        assert exc_info.value.args[0], "ValueError must carry an explanatory message"

    def test_loads_cleanly_with_email_deep_link_env(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Given LITMUS_EMAIL_DEEP_LINK_BASE_URL is set,
        When check_bc6_startup_config() is called,
        Then it succeeds without raising and the value is accessible.

        BC6 precondition is satisfied; normal startup proceeds.
        """
        monkeypatch.setenv(
            "LITMUS_EMAIL_DEEP_LINK_BASE_URL", "https://litmus.example.com"
        )
        from litmus.config import Settings, check_bc6_startup_config

        s = Settings()
        check_bc6_startup_config(s)  # must not raise
        assert s.email_deep_link_base_url == "https://litmus.example.com"
