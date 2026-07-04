"""HMAC-SHA256 signed capability tokens for SME label form access (R24, BC4).

Public API:
  sign(scope, ttl)  -> token   Issue a signed capability URL token.
  verify(token)     -> scope   Verify token; raise HTTPException(403) on failure.

Token format (URL-safe, tamper-evident):
  base64url(payload).HMAC-SHA256-hex(payload)
  where  payload = "{scope}|{expiry_unix_int}"
         expiry  = int(time.time()) + ttl

Secret: read from LITMUS_CAPABILITY_SECRET env var at call time (monkeypatched
in tests via ``monkeypatch.setenv``). Raises RuntimeError if absent.

No SSO, no external IdP (BC4 — internal-first MVP).
Source: spec-delta.md §R24; design.md §"CLI command map" (dataset label --assign).
Milestone: M3-T07.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time

from fastapi import HTTPException


def _get_secret() -> str:
    """Return LITMUS_CAPABILITY_SECRET from the environment.

    Raises:
        RuntimeError: if the env var is unset or empty (misconfigured deployment).
    """
    secret = os.environ.get("LITMUS_CAPABILITY_SECRET", "")
    if not secret:
        raise RuntimeError(
            "LITMUS_CAPABILITY_SECRET env var is not set; "
            "capability tokens cannot be issued or verified"
        )
    return secret


def sign(scope: str, ttl: int) -> str:
    """Issue a signed HMAC-SHA256 capability token.

    Args:
        scope: Task scope string, e.g. ``"task:{golden_set_id}:{annotator_id}"``.
        ttl:   Token lifetime in seconds from now.  ``ttl=0`` → expires immediately.

    Returns:
        URL-safe token string: ``{base64url(payload)}.{HMAC-SHA256-hex(payload)}``
        where ``payload = "{scope}|{expiry_unix_int}"``.
    """
    expiry = int(time.time()) + ttl
    payload = f"{scope}|{expiry}"
    secret = _get_secret()
    sig = hmac.new(
        key=secret.encode(),
        msg=payload.encode(),
        digestmod=hashlib.sha256,
    ).hexdigest()
    payload_b64 = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")
    return f"{payload_b64}.{sig}"


def verify(token: str) -> str:
    """Verify a signed HMAC capability token and return the scope.

    Args:
        token: Token string as produced by :func:`sign`.

    Returns:
        The ``scope`` string encoded in the token.

    Raises:
        HTTPException(403): if the token is malformed, the signature is invalid,
                            or the token has expired.
    """
    try:
        b64_part, sig_part = token.rsplit(".", 1)
        rem = len(b64_part) % 4
        padded = b64_part + "=" * (4 - rem) if rem else b64_part
        payload = base64.urlsafe_b64decode(padded).decode()
        scope, expiry_str = payload.rsplit("|", 1)
        expiry = int(expiry_str)
    except Exception as exc:
        raise HTTPException(
            status_code=403,
            detail="Invalid capability token",
        ) from exc

    secret = _get_secret()
    expected_sig = hmac.new(
        key=secret.encode(),
        msg=payload.encode(),
        digestmod=hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected_sig, sig_part):
        raise HTTPException(
            status_code=403,
            detail="Invalid capability token signature",
        )

    if time.time() >= expiry:
        raise HTTPException(
            status_code=403,
            detail="Capability token expired",
        )

    return scope
