"""E2E: CLI audit export + standalone chain verifier (R20 / DoD 5 / U3).

Exercises the full user journey:
  1. Build a short audit chain using the pure hashchain primitive.
  2. Produce a self-contained export bundle via ``build_export_bundle``.
  3. Persist the bundle to a temp JSON file (simulates `litmus audit export`
     piped to a file).
  4. Invoke the standalone verifier as a subprocess
     (``python -m litmus.audit.export verify <file>``) — proves it runs
     without a live DB or service.
  5. Repeat with a tampered copy and assert the verifier exits non-zero and
     names the tampered seq.

TC-R20-4: clean bundle → verifier exit 0.
TC-R20-5: tampered bundle → verifier exit 1, stderr contains the bad seq.

Requirements: R20 (spec-delta.md §R20), DoD 5.
Milestone: M5 (plan/m5-reports-a11y-acceptance.md M5-T02).
UAT: U3.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from litmus.audit import hashchain
from litmus.audit.export import build_export_bundle

# ---------------------------------------------------------------------------
# Shared chain fixture
# ---------------------------------------------------------------------------

_P0 = {"event": "standard_approved", "actor": "alice", "subject": "sv-001"}
_P1 = {"event": "changeset_opened", "actor": "bob", "subject": "cs-002"}
_P2 = {"event": "export_run", "actor": "carol", "subject": "run-003"}


@pytest.fixture()
def clean_bundle_file(tmp_path: Path) -> Path:
    """Write a clean 3-record audit bundle to a temp JSON file."""
    g = hashchain.genesis(
        payload=_P0,
        separation_of_duties=True,
        sampling_audit="none",
        action_envelope={"kind": "approve"},
    )
    r2 = hashchain.append(
        prev_record=g,
        payload=_P1,
        separation_of_duties=True,
        sampling_audit="none",
        action_envelope={"kind": "changeset_open"},
    )
    r3 = hashchain.append(
        prev_record=r2,
        payload=_P2,
        separation_of_duties=False,
        sampling_audit="sampled",
        action_envelope={"kind": "export"},
    )
    bundle = build_export_bundle([g, r2, r3])
    bundle_path = tmp_path / "audit_bundle.json"
    bundle_path.write_text(json.dumps(bundle))
    return bundle_path


# ---------------------------------------------------------------------------
# TC-R20-4: clean bundle → verifier exits 0
# ---------------------------------------------------------------------------


class TestCleanBundleCLIVerifiesPASS:
    """TC-R20-4: standalone verifier (subprocess) passes a clean bundle."""

    def test_cli_verifier_exits_0_for_clean_bundle(self, clean_bundle_file: Path) -> None:
        """Given a clean exported bundle on disk, When the standalone verifier
        runs as a subprocess (python -m litmus.audit.export verify <file>),
        Then it exits 0 and prints 'chain OK' — no live DB or service needed."""
        result = subprocess.run(
            [sys.executable, "-m", "litmus.audit.export", "verify", str(clean_bundle_file)],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, (
            f"Standalone verifier must exit 0 for a clean bundle; "
            f"got {result.returncode}.\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
        assert "chain OK" in result.stdout

    def test_cli_verifier_runs_without_db(self, clean_bundle_file: Path) -> None:
        """Given the standalone verifier invoked on a clean bundle, When
        PYTHONPATH includes the litmus src (no DB config present), Then it
        exits 0 — the verifier is self-contained (DoD 5 / U3)."""
        result = subprocess.run(
            [sys.executable, "-m", "litmus.audit.export", "verify", str(clean_bundle_file)],
            capture_output=True,
            text=True,
            env={"PYTHONPATH": str(Path(__file__).parent.parent.parent / "src")},
        )
        assert result.returncode == 0


# ---------------------------------------------------------------------------
# TC-R20-5: tampered bundle → verifier exits 1, names the seq
# ---------------------------------------------------------------------------


class TestTamperedBundleCLIVerifierFAIL:
    """TC-R20-5: standalone verifier exits 1 and names the tampered seq."""

    def _tamper_and_write(self, clean_bundle_file: Path, record_idx: int) -> Path:
        bundle = json.loads(clean_bundle_file.read_text())
        tampered = copy.deepcopy(bundle)
        tampered["records"][record_idx]["payload"]["event"] = "TAMPERED"
        out = clean_bundle_file.parent / f"tampered_{record_idx}.json"
        out.write_text(json.dumps(tampered))
        return out

    def test_tamper_genesis_exits_1_and_names_seq_0(self, clean_bundle_file: Path) -> None:
        """Given the genesis record is tampered, When the verifier runs,
        Then it exits 1 and stderr contains 'seq 0'."""
        bad_file = self._tamper_and_write(clean_bundle_file, 0)
        result = subprocess.run(
            [sys.executable, "-m", "litmus.audit.export", "verify", str(bad_file)],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 1, (
            f"Verifier must exit 1 on tampered genesis; got {result.returncode}"
        )
        assert "seq 0" in result.stderr, (
            f"Verifier must name seq 0 in stderr; got: {result.stderr!r}"
        )

    def test_tamper_middle_record_exits_1_and_names_seq_1(
        self, clean_bundle_file: Path
    ) -> None:
        """Given the middle record is tampered, When the verifier runs,
        Then it exits 1 and stderr contains 'seq 1'."""
        bad_file = self._tamper_and_write(clean_bundle_file, 1)
        result = subprocess.run(
            [sys.executable, "-m", "litmus.audit.export", "verify", str(bad_file)],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 1
        assert "seq 1" in result.stderr, (
            f"Verifier must name seq 1 in stderr; got: {result.stderr!r}"
        )

    def test_tamper_last_record_exits_1_and_names_seq_2(
        self, clean_bundle_file: Path
    ) -> None:
        """Given the last record is tampered, When the verifier runs,
        Then it exits 1 and stderr contains 'seq 2'."""
        bad_file = self._tamper_and_write(clean_bundle_file, 2)
        result = subprocess.run(
            [sys.executable, "-m", "litmus.audit.export", "verify", str(bad_file)],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 1
        assert "seq 2" in result.stderr, (
            f"Verifier must name seq 2 in stderr; got: {result.stderr!r}"
        )
