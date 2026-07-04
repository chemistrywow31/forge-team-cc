"""Audit export: self-contained bundle + standalone SHA-256 chain verifier (R20 / DoD 5).

``build_export_bundle`` produces a JSON-serialisable dict that carries all data a
third party needs to verify the hash chain without a live DB or service.

``standalone_verify`` recomputes the chain using only the Python standard library
(hashlib + json) so the function can be extracted to a plain .py file and run
independently without the litmus package.

Runnable as a standalone verifier:
    python -m litmus.audit.export verify <bundle.json>
    Exit 0 = chain intact; exit 1 = tampered (seq printed to stderr); exit 2 = usage.
"""

from __future__ import annotations

import hashlib
import json
import sys
from typing import Any

# Fixed genesis seed — mirrors hashchain.ZERO_SEED (64 hex zero chars, 256 bits).
_ZERO_SEED: str = "0" * 64


# ---------------------------------------------------------------------------
# Internal hash primitives (stdlib-only, no litmus imports — intentional)
# ---------------------------------------------------------------------------


def _canonical(payload: dict[str, Any]) -> bytes:
    """Deterministic UTF-8 JSON serialisation — same formula as hashchain.py."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def _recompute_hash(prev_hash: str, payload: dict[str, Any]) -> str:
    """Return hex SHA-256 of (prev_hash bytes || canonical(payload))."""
    return hashlib.sha256(prev_hash.encode() + _canonical(payload)).hexdigest()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def build_export_bundle(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Build a self-contained, JSON-serialisable audit export bundle.

    The bundle carries:
    - ``records``: ordered list of seven-element audit records (R20 schema).
    - ``genesis_seed``: the fixed zero-seed used as the genesis ``prev_hash``
      so a third party can replay the chain from first principles.
    - ``verifier_metadata``: schema version + hash algorithm for future-proofing.

    Args:
        records: Ordered list of seven-element audit records produced by
                 ``hashchain.genesis`` / ``hashchain.append``.

    Returns:
        A dict that is JSON-serialisable and self-contained (no live DB needed).
    """
    return {
        "records": list(records),
        "genesis_seed": _ZERO_SEED,
        "verifier_metadata": {
            "schema_version": "1",
            "hash_algorithm": "sha256",
            "chain_formula": "sha256(prev_hash_bytes || canonical_json(payload))",
        },
    }


def standalone_verify(bundle: dict[str, Any]) -> tuple[bool, int | None]:
    """Verify the SHA-256 chain in *bundle* without any live DB or service.

    Iterates over ``bundle["records"]`` and recomputes each record's
    ``this_hash`` from its stored ``prev_hash`` and ``payload`` using the same
    SHA-256 formula defined in ``hashchain.py``.  The implementation uses only
    the Python standard library so it is independently executable.

    Args:
        bundle: A dict produced by ``build_export_bundle`` (or a JSON round-trip
                thereof).  Must carry a ``"records"`` key with the ordered list.

    Returns:
        ``(True, None)`` when the entire chain is intact.
        ``(False, seq)`` at the first record whose ``this_hash`` does not match
        the recomputed value, localising the tamper to that ``seq`` number.
    """
    for record in bundle["records"]:
        expected = _recompute_hash(record["prev_hash"], record["payload"])
        if expected != record["this_hash"]:
            return False, int(record["seq"])
    return True, None


# ---------------------------------------------------------------------------
# CLI entry point — independently runnable verifier
# ---------------------------------------------------------------------------


def _main_cli(argv: list[str] | None = None) -> None:  # pragma: no cover
    """Standalone verifier entry: ``python -m litmus.audit.export verify <bundle.json>``."""
    args = argv if argv is not None else sys.argv[1:]
    if len(args) < 2 or args[0] != "verify":
        print(
            "usage: python -m litmus.audit.export verify <bundle.json>",
            file=sys.stderr,
        )
        sys.exit(2)
    bundle_path = args[1]
    with open(bundle_path) as fh:
        bundle = json.load(fh)
    ok, bad_seq = standalone_verify(bundle)
    if ok:
        print("chain OK")
        sys.exit(0)
    else:
        print(f"chain FAIL at seq {bad_seq}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    _main_cli()
