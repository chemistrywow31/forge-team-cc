"""Integration: audit export + standalone verifier (R20 / DoD 5 / U3).

RED state — authored before litmus.audit.export exists.
All tests in this file fail at collection with:
    ModuleNotFoundError: No module named 'litmus.audit.export'

TC-R20-4: clean exported bundle verifies PASS via standalone_verify with no live
    DB/service — the bundle is self-contained.
TC-R20-5: mutating one exported record payload → standalone_verify returns
    (False, <tampered_seq>) naming exactly the tampered link.

Requirements: R20 (spec-delta.md §R20), DoD 5
Milestone: M5 (plan/m5-reports-a11y-acceptance.md M5-T02r)
UAT: U3
"""

from __future__ import annotations

import copy
import json

# litmus.audit.export is absent until M5-T02; this import drives the RED failure.
from litmus.audit.export import build_export_bundle, standalone_verify

from litmus.audit import hashchain

# ---------------------------------------------------------------------------
# Shared in-memory chain (pure hashchain, no DB required for RED fixture)
# ---------------------------------------------------------------------------

_P0 = {"event": "standard_approved", "actor": "alice", "subject": "sv-001"}
_P1 = {"event": "changeset_opened", "actor": "bob", "subject": "cs-002"}
_P2 = {"event": "export_run", "actor": "carol", "subject": "run-003"}


def _build_chain() -> list[dict]:  # type: ignore[type-arg]
    """Return a 3-record in-memory chain built via the pure hashchain primitive."""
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
    return [g, r2, r3]


# ---------------------------------------------------------------------------
# TC-R20-4: exported bundle verifies clean via standalone verifier (no live DB)
# ---------------------------------------------------------------------------


class TestCleanBundleVerifiesPASS:
    """TC-R20-4: export bundle + standalone verifier passes clean."""

    def test_export_bundle_verifies_clean(self) -> None:
        """Given a short 3-record chain, When build_export_bundle is called and
        standalone_verify runs on the result, Then standalone_verify returns
        (True, None) — the chain is intact."""
        records = _build_chain()
        bundle = build_export_bundle(records)
        ok, bad_seq = standalone_verify(bundle)
        assert ok is True
        assert bad_seq is None

    def test_bundle_is_json_serialisable_and_self_contained(self) -> None:
        """Given an exported bundle, When it is JSON-serialised and re-parsed (all
        in-process, no DB), Then standalone_verify on the round-tripped bundle still
        returns (True, None) — the bundle carries all data needed for independent
        verification without a live system."""
        records = _build_chain()
        bundle = build_export_bundle(records)
        # Round-trip proves no hidden object references / live DB handles.
        bundle_rt = json.loads(json.dumps(bundle))
        ok, bad_seq = standalone_verify(bundle_rt)
        assert ok is True, (
            "standalone_verify must pass on a JSON-round-tripped bundle"
            " — no live DB or service should be needed"
        )
        assert bad_seq is None

    def test_bundle_structure_contains_records_and_genesis_seed(self) -> None:
        """Given build_export_bundle returns a bundle, When its keys are inspected,
        Then 'records' (ordered list of seven-element records) and 'genesis_seed'
        are present so a third party can verify the chain from first principles."""
        records = _build_chain()
        bundle = build_export_bundle(records)
        assert "records" in bundle, "bundle must carry an ordered 'records' list"
        assert "genesis_seed" in bundle, "bundle must carry 'genesis_seed' for independent replay"
        assert len(bundle["records"]) == len(records), (
            "bundle['records'] length must equal the number of records passed in"
        )


# ---------------------------------------------------------------------------
# TC-R20-5: tamper → standalone verifier fails at exactly that link
# ---------------------------------------------------------------------------


class TestTamperedBundleFailsAtLink:
    """TC-R20-5: altering one exported record → verifier fails at that link."""

    def test_tamper_genesis_record_payload_fails_at_seq_0(self) -> None:
        """Given a clean 3-record bundle, When the genesis record payload is mutated,
        Then standalone_verify returns (False, 0) — failure pinned to seq 0."""
        bundle = build_export_bundle(_build_chain())
        tampered = copy.deepcopy(bundle)
        tampered["records"][0]["payload"]["event"] = "GENESIS_TAMPERED"
        ok, bad_seq = standalone_verify(tampered)
        assert ok is False
        assert bad_seq == 0, f"Tamper at genesis must localise to seq 0; got {bad_seq}"

    def test_tamper_middle_record_payload_fails_at_seq_1(self) -> None:
        """Given a clean 3-record bundle, When the middle record payload is mutated,
        Then standalone_verify returns (False, 1) — failure pinned to seq 1."""
        bundle = build_export_bundle(_build_chain())
        tampered = copy.deepcopy(bundle)
        tampered["records"][1]["payload"]["event"] = "MID_TAMPERED"
        ok, bad_seq = standalone_verify(tampered)
        assert ok is False
        assert bad_seq == 1, f"Tamper at seq 1 must localise to seq 1; got {bad_seq}"

    def test_tamper_last_record_payload_fails_at_seq_2(self) -> None:
        """Given a clean 3-record bundle, When the last record payload is mutated,
        Then standalone_verify returns (False, 2) — failure pinned to seq 2."""
        bundle = build_export_bundle(_build_chain())
        tampered = copy.deepcopy(bundle)
        tampered["records"][2]["payload"]["event"] = "LAST_TAMPERED"
        ok, bad_seq = standalone_verify(tampered)
        assert ok is False
        assert bad_seq == 2, f"Tamper at seq 2 must localise to seq 2; got {bad_seq}"
