"""RED tests: seven-element SHA-256 append-only hash-chain (R20).

TC-R20-1: A built genesis record carries exactly the seven §5.4 elements:
           seq, prev_hash, this_hash, payload, separation_of_duties,
           sampling_audit, action-envelope.
TC-R20-2: this_hash = SHA256(prev_hash || canonical(payload)) links seq n→n+1;
           genesis prev_hash is the fixed zero-seed; recomputes deterministically.
TC-R20-3: Mutating any single element of record k causes verify() to return
           (ok=False, first_bad_seq=k) — break is localised to the tampered seq.
"""
from __future__ import annotations

import copy
import hashlib
import json

from litmus.audit.hashchain import ZERO_SEED, append, genesis, verify

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

SEVEN_KEYS = frozenset(
    {
        "seq",
        "prev_hash",
        "this_hash",
        "payload",
        "separation_of_duties",
        "sampling_audit",
        "action-envelope",
    }
)

_SAMPLE_PAYLOAD = {"event": "standard_approved", "actor": "alice", "subject": "sv-001"}
_SAMPLE_PAYLOAD2 = {"event": "changeset_opened", "actor": "bob", "subject": "cs-002"}
_SAMPLE_PAYLOAD3 = {"event": "export_run", "actor": "carol", "subject": "run-003"}


def _canonical(payload: dict) -> bytes:  # type: ignore[type-arg]
    """Same canonicalisation expected by hashchain.append."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


# ---------------------------------------------------------------------------
# TC-R20-1: genesis record has exactly the seven §5.4 keys
# ---------------------------------------------------------------------------


class TestSevenElementShape:
    """TC-R20-1 — seven-element record shape."""

    def test_genesis_record_has_exactly_seven_keys(self) -> None:
        rec = genesis(
            payload=_SAMPLE_PAYLOAD,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={"kind": "approve"},
        )
        assert set(rec.keys()) == SEVEN_KEYS, (
            f"Expected keys {SEVEN_KEYS}, got {set(rec.keys())}"
        )

    def test_appended_record_also_has_exactly_seven_keys(self) -> None:
        g = genesis(
            payload=_SAMPLE_PAYLOAD,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={"kind": "approve"},
        )
        r2 = append(
            prev_record=g,
            payload=_SAMPLE_PAYLOAD2,
            separation_of_duties=False,
            sampling_audit="sampled",
            action_envelope={"kind": "changeset_open"},
        )
        assert set(r2.keys()) == SEVEN_KEYS, (
            f"Expected keys {SEVEN_KEYS}, got {set(r2.keys())}"
        )


# ---------------------------------------------------------------------------
# TC-R20-2: hash linkage — this_hash = SHA256(prev_hash || canonical(payload))
# ---------------------------------------------------------------------------


class TestHashLinkage:
    """TC-R20-2 — SHA-256 chain linkage + deterministic recomputation."""

    def test_genesis_prev_hash_is_zero_seed(self) -> None:
        rec = genesis(
            payload=_SAMPLE_PAYLOAD,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={},
        )
        assert rec["prev_hash"] == ZERO_SEED, (
            f"Genesis prev_hash must be ZERO_SEED={ZERO_SEED!r}, got {rec['prev_hash']!r}"
        )

    def test_genesis_this_hash_recomputes_deterministically(self) -> None:
        rec = genesis(
            payload=_SAMPLE_PAYLOAD,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={},
        )
        expected = hashlib.sha256(
            ZERO_SEED.encode() + _canonical(_SAMPLE_PAYLOAD)
        ).hexdigest()
        assert rec["this_hash"] == expected, (
            f"this_hash mismatch: expected {expected}, got {rec['this_hash']}"
        )

    def test_appended_record_prev_hash_equals_prior_this_hash(self) -> None:
        g = genesis(
            payload=_SAMPLE_PAYLOAD,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={},
        )
        r2 = append(
            prev_record=g,
            payload=_SAMPLE_PAYLOAD2,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={},
        )
        assert r2["prev_hash"] == g["this_hash"], (
            "r2.prev_hash must equal g.this_hash (chain linkage)"
        )

    def test_chain_of_three_links_correctly(self) -> None:
        g = genesis(
            payload=_SAMPLE_PAYLOAD,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={},
        )
        r2 = append(
            prev_record=g,
            payload=_SAMPLE_PAYLOAD2,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={},
        )
        r3 = append(
            prev_record=r2,
            payload=_SAMPLE_PAYLOAD3,
            separation_of_duties=False,
            sampling_audit="sampled",
            action_envelope={},
        )
        assert r2["prev_hash"] == g["this_hash"]
        assert r3["prev_hash"] == r2["this_hash"]

    def test_seq_increments_per_append(self) -> None:
        g = genesis(
            payload=_SAMPLE_PAYLOAD,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={},
        )
        r2 = append(
            prev_record=g,
            payload=_SAMPLE_PAYLOAD2,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={},
        )
        r3 = append(
            prev_record=r2,
            payload=_SAMPLE_PAYLOAD3,
            separation_of_duties=False,
            sampling_audit="sampled",
            action_envelope={},
        )
        assert r2["seq"] == g["seq"] + 1
        assert r3["seq"] == r2["seq"] + 1

    def test_this_hash_is_deterministic_across_calls(self) -> None:
        """Calling genesis twice with identical args yields identical this_hash."""
        a = genesis(
            payload=_SAMPLE_PAYLOAD,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={},
        )
        b = genesis(
            payload=_SAMPLE_PAYLOAD,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={},
        )
        assert a["this_hash"] == b["this_hash"]


# ---------------------------------------------------------------------------
# TC-R20-3: tamper detection — verify() localises break to tampered seq
# ---------------------------------------------------------------------------


class TestTamperDetection:
    """TC-R20-3 — verify() returns failure naming the tampered seq."""

    def _build_chain(self) -> list[dict]:  # type: ignore[type-arg]
        g = genesis(
            payload=_SAMPLE_PAYLOAD,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={"kind": "approve"},
        )
        r2 = append(
            prev_record=g,
            payload=_SAMPLE_PAYLOAD2,
            separation_of_duties=True,
            sampling_audit="none",
            action_envelope={"kind": "changeset_open"},
        )
        r3 = append(
            prev_record=r2,
            payload=_SAMPLE_PAYLOAD3,
            separation_of_duties=False,
            sampling_audit="sampled",
            action_envelope={"kind": "export"},
        )
        return [g, r2, r3]

    def test_clean_chain_verifies_ok(self) -> None:
        chain = self._build_chain()
        ok, first_bad = verify(chain)
        assert ok is True, f"Clean chain must verify ok; got ok={ok}, first_bad={first_bad}"
        assert first_bad is None

    def test_tamper_payload_first_record_detected_at_seq_0(self) -> None:
        chain = self._build_chain()
        tampered = copy.deepcopy(chain)
        tampered[0]["payload"] = {"event": "TAMPERED"}
        ok, first_bad = verify(tampered)
        assert ok is False
        assert first_bad == tampered[0]["seq"], (
            f"Tamper at index 0 must be localised to seq={tampered[0]['seq']}, got {first_bad}"
        )

    def test_tamper_payload_middle_record_detected_at_that_seq(self) -> None:
        chain = self._build_chain()
        tampered = copy.deepcopy(chain)
        tampered[1]["payload"] = {"event": "TAMPERED_MIDDLE"}
        ok, first_bad = verify(tampered)
        assert ok is False
        assert first_bad == tampered[1]["seq"], (
            f"Tamper at index 1 must be localised to seq={tampered[1]['seq']}, got {first_bad}"
        )

    def test_tamper_this_hash_directly_detected(self) -> None:
        """Directly altering this_hash of record k is caught at seq k."""
        chain = self._build_chain()
        tampered = copy.deepcopy(chain)
        tampered[1]["this_hash"] = "a" * 64
        ok, first_bad = verify(tampered)
        assert ok is False
        assert first_bad == tampered[1]["seq"]

    def test_tamper_last_record_detected_at_last_seq(self) -> None:
        chain = self._build_chain()
        tampered = copy.deepcopy(chain)
        tampered[2]["payload"] = {"event": "TAMPERED_LAST"}
        ok, first_bad = verify(tampered)
        assert ok is False
        assert first_bad == tampered[2]["seq"]

    def test_empty_chain_verifies_ok(self) -> None:
        ok, first_bad = verify([])
        assert ok is True
        assert first_bad is None
