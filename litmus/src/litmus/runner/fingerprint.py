"""§3 configuration fingerprint: canonical SHA-256 over the 7 named components.

Public API
----------
fingerprint(components) -> str
    Deterministic hex digest of the canonical JSON of *components*.
    Same mapping (any insertion order) → same digest.

components(cfg) -> dict[str, Any]
    Extract the ordered 7-component mapping from a config object (dict-like
    or attribute-style).  Used by M2-T02 to compute the per-component diff
    for the cross-fingerprint refusal payload.

Requirements: R6 (fingerprint-change void), R19 (cross-fingerprint refusal).
Source spec §3: hash(prompt + model_id + model_version + params +
                      rubric_version + dataset_version + judge_fingerprint).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

# Ordered tuple of the 7 §3 component keys (canonical order — never reorder).
_COMPONENT_KEYS: tuple[str, ...] = (
    "prompt",
    "model_id",
    "model_version",
    "params",
    "rubric_version",
    "dataset_version",
    "judge_fingerprint",
)


def fingerprint(components: Mapping[str, Any]) -> str:
    """Return the SHA-256 hex digest of the canonical JSON of *components*.

    The canonical form serialises with ``sort_keys=True`` at every nesting
    level so that two mappings with the same key-value pairs but different
    insertion orders always produce the same digest (TC-FP-1).  Changing any
    one component changes the digest (TC-FP-2).

    Args:
        components: A mapping containing the 7 §3 named keys.  Extra keys are
            included verbatim; missing keys hash as ``null``.

    Returns:
        64-character lowercase hex string (SHA-256 digest).
    """
    canonical = json.dumps(components, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


def components(cfg: Any) -> dict[str, Any]:
    """Extract the ordered 7-component mapping from *cfg*.

    Accepts either a dict-like mapping or an attribute-style object (ORM
    model, dataclass).  Returns a ``dict`` keyed by the 7 §3 component names
    in canonical order.

    Args:
        cfg: A config object or mapping.

    Returns:
        ``dict`` with exactly the 7 §3 component keys.
    """
    if isinstance(cfg, Mapping):
        return {k: cfg.get(k) for k in _COMPONENT_KEYS}
    return {k: getattr(cfg, k, None) for k in _COMPONENT_KEYS}
