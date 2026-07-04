"""Append-only seven-element SHA-256 hash chain (R20).

Every governance action and eval Run appends a record that is prev-linked via
SHA-256.  The module is intentionally pure (no DB I/O) so the Stop-gate
re-run is idempotent.  DB persistence is wired in M5-T02.

Hash formula: this_hash = SHA-256(prev_hash_bytes || canonical(payload))
where canonical(payload) = json.dumps(payload, sort_keys=True,
separators=(",", ":")).encode().
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

# Fixed zero-seed for the genesis record — 64 hex zero chars (256 bits of zeros).
ZERO_SEED: str = "0" * 64


def _canonical(payload: dict[str, Any]) -> bytes:
    """Deterministic UTF-8 JSON serialisation used for hashing."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def _compute_hash(prev_hash: str, payload: dict[str, Any]) -> str:
    """Return hex SHA-256 of (prev_hash bytes || canonical(payload))."""
    return hashlib.sha256(prev_hash.encode() + _canonical(payload)).hexdigest()


def genesis(
    *,
    payload: dict[str, Any],
    separation_of_duties: bool,
    sampling_audit: str,
    action_envelope: dict[str, Any],
) -> dict[str, Any]:
    """Return the first (genesis) record in a new chain.

    The genesis record has seq=0 and prev_hash=ZERO_SEED.
    """
    this_hash = _compute_hash(ZERO_SEED, payload)
    return {
        "seq": 0,
        "prev_hash": ZERO_SEED,
        "this_hash": this_hash,
        "payload": payload,
        "separation_of_duties": separation_of_duties,
        "sampling_audit": sampling_audit,
        "action-envelope": action_envelope,
    }


def append(
    *,
    prev_record: dict[str, Any],
    payload: dict[str, Any],
    separation_of_duties: bool,
    sampling_audit: str,
    action_envelope: dict[str, Any],
) -> dict[str, Any]:
    """Return the next record, linked to *prev_record* via its this_hash."""
    prev_hash = prev_record["this_hash"]
    this_hash = _compute_hash(prev_hash, payload)
    return {
        "seq": prev_record["seq"] + 1,
        "prev_hash": prev_hash,
        "this_hash": this_hash,
        "payload": payload,
        "separation_of_duties": separation_of_duties,
        "sampling_audit": sampling_audit,
        "action-envelope": action_envelope,
    }


def verify(records: list[dict[str, Any]]) -> tuple[bool, int | None]:
    """Verify the hash chain and return (ok, first_bad_seq).

    For each record the function recomputes
        SHA-256(record["prev_hash"] || canonical(record["payload"]))
    and checks it equals the stored record["this_hash"].  The first record
    whose recomputed hash diverges localises the tamper; the function returns
    (False, seq) at that point.  An empty chain is trivially valid.
    """
    for record in records:
        expected = _compute_hash(record["prev_hash"], record["payload"])
        if expected != record["this_hash"]:
            return False, record["seq"]
    return True, None
