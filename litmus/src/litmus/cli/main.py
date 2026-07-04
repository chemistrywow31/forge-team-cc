"""litmus CLI entrypoint — §8.2 command map (M1 skeleton).

All §8.2 verbs are registered so ``litmus --help`` lists them.  In M1 only
``std approve`` is functionally wired; it routes through the shared
``record_approval`` guard (Seam S1, R21).  Every other handler is a stub
that exits non-zero with a 'not yet implemented' message.

Design note (stack-python): the ``if __name__ == "__main__"`` guard is the
only call-site entry.  The ``main`` function accepts an explicit ``args``
list so it can be exercised in-process by tests (TC-005) without spawning
a subprocess.
"""

from __future__ import annotations

import argparse
import sys
import uuid

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from litmus.api.routers.approvals import record_approval_guarded
from litmus.api.schemas.approvals import ApproveRequest

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _stub(name: str) -> None:
    """Print a 'not yet implemented' message and exit non-zero."""
    print(f"litmus: '{name}' not yet implemented (M2+)", file=sys.stderr)
    sys.exit(1)


def _handle_audit_export(ns: argparse.Namespace) -> None:
    """Wire ``audit export --range`` through ``build_export_bundle`` (R20, R21).

    Queries AuditRecord rows from the DB (optionally filtered by ``--range``),
    builds a self-contained bundle, and prints it as JSON to stdout so the
    caller can pipe it to a file and run the standalone verifier independently
    (DoD 5 / U3).  CLI and Web consume the same ``build_export_bundle`` payload
    (R21 — no defense gap).

    Args:
        ns: Parsed namespace; ``ns.db_url`` is required; ``ns.range`` is an
            optional date-range specifier (reserved for future filtering).
    """
    import json
    from typing import Any

    from sqlalchemy import create_engine
    from sqlalchemy import select as sa_select
    from sqlalchemy.orm import Session

    from litmus.audit.export import build_export_bundle
    from litmus.db.models import AuditRecord

    db_url: str = str(ns.db_url)
    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            rows = session.execute(
                sa_select(AuditRecord).order_by(AuditRecord.seq)
            ).scalars().all()
            records: list[dict[str, Any]] = [
                {
                    "seq": r.seq,
                    "prev_hash": r.prev_hash,
                    "this_hash": r.this_hash,
                    "payload": r.payload,
                    "separation_of_duties": r.separation_of_duties,
                    "sampling_audit": r.sampling_audit,
                    "action-envelope": {},
                }
                for r in rows
            ]
    finally:
        engine.dispose()
    bundle = build_export_bundle(records)
    print(json.dumps(bundle, indent=2))


def _handle_std_approve(ns: argparse.Namespace) -> None:
    """Wire ``std approve`` through the M2 receipt guard (R5, R21).

    Uses ``record_approval_guarded`` from ``litmus.api.routers.approvals`` so
    CLI and Web share identical enforcement (R21 no defense gap).  Raises
    SystemExit on any HTTP-level rejection so CLI semantics mirror the API.
    """
    payload = ApproveRequest(
        id=uuid.UUID(str(ns.id)),
        version_token=str(ns.version_token),
        receipts=list(ns.receipt) if ns.receipt else [],
        attestation=str(ns.attestation) if ns.attestation else "",
    )

    db_url: str = str(ns.db_url)
    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            record_approval_guarded(
                session,
                payload,
                approved_by=str(ns.approved_by),
                produced_by=str(ns.produced_by),
            )
            session.commit()
    except HTTPException as exc:
        print(
            f"litmus: approval rejected (HTTP {exc.status_code}): {exc.detail}",
            file=sys.stderr,
        )
        sys.exit(exc.status_code)
    finally:
        engine.dispose()

    print("approved")


# ---------------------------------------------------------------------------
# Parser factory
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    """Build the §8.2 argparse tree."""
    parser = argparse.ArgumentParser(
        prog="litmus",
        description="Litmus evaluation governance CLI (§8.2 command map).",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="command")

    # ------------------------------------------------------------------
    # std  (standard version management) — §8.2: new|submit|publish|approve
    # ------------------------------------------------------------------
    std_p = subparsers.add_parser("std", help="Standard version management")
    std_sub = std_p.add_subparsers(dest="std_verb", metavar="verb")

    std_sub.add_parser("new", help="Create a new standard version")
    std_sub.add_parser("submit", help="Submit a standard version for review")
    std_sub.add_parser("publish", help="Publish an approved standard version")

    approve_p = std_sub.add_parser("approve", help="Approve a standard version (R21)")
    approve_p.add_argument("--id", required=True, metavar="UUID", help="Subject UUID")
    approve_p.add_argument("--version-token", required=True, help="Version token")
    approve_p.add_argument(
        "--receipt",
        action="append",
        default=[],
        metavar="HASH",
        help="Evidence receipt hash (repeatable)",
    )
    approve_p.add_argument("--fingerprint", help="Component fingerprint (M2)")
    approve_p.add_argument("--approved-by", required=True, help="Approver identity")
    approve_p.add_argument("--produced-by", required=True, help="Producer identity")
    approve_p.add_argument("--attestation", default="", help="Attestation text")
    approve_p.add_argument("--db-url", required=True, metavar="URL", help="Database connection URL")

    # ------------------------------------------------------------------
    # dataset  — §8.2: label --assign | kappa | promote
    # ------------------------------------------------------------------
    ds_p = subparsers.add_parser("dataset", help="Dataset management")
    ds_sub = ds_p.add_subparsers(dest="dataset_verb", metavar="verb")

    label_p = ds_sub.add_parser("label", help="Label dataset items")
    label_p.add_argument("--assign", help="Assign labeller")
    ds_sub.add_parser("kappa", help="Compute inter-rater agreement (κ)")
    ds_sub.add_parser("promote", help="Promote dataset to golden set")

    # ------------------------------------------------------------------
    # judge  — §8.2: calibrate
    # ------------------------------------------------------------------
    judge_p = subparsers.add_parser("judge", help="Judge management")
    judge_sub = judge_p.add_subparsers(dest="judge_verb", metavar="verb")
    judge_sub.add_parser("calibrate", help="Calibrate judge (P/R report)")

    # ------------------------------------------------------------------
    # run  — §8.2: run --target | run abort <id>
    # ------------------------------------------------------------------
    run_p = subparsers.add_parser("run", help="Evaluation run management")
    run_p.add_argument("--target", metavar="CONFIG", help="Target configuration")
    run_sub = run_p.add_subparsers(dest="run_verb", metavar="verb")
    abort_p = run_sub.add_parser("abort", help="Abort a run")
    abort_p.add_argument("run_id", metavar="ID", help="Run ID to abort")

    # ------------------------------------------------------------------
    # change  — §8.2: open | status | show <id> --evidence
    # ------------------------------------------------------------------
    change_p = subparsers.add_parser("change", help="Changeset management")
    change_sub = change_p.add_subparsers(dest="change_verb", metavar="verb")
    change_sub.add_parser("open", help="Open a new changeset")
    change_sub.add_parser("status", help="Show changeset status")
    show_p = change_sub.add_parser("show", help="Show changeset details")
    show_p.add_argument("changeset_id", metavar="ID", help="Changeset ID")
    show_p.add_argument("--evidence", action="store_true", help="Include evidence")

    # ------------------------------------------------------------------
    # replay  — §8.2: replay --window 30d
    # ------------------------------------------------------------------
    replay_p = subparsers.add_parser("replay", help="Replay / backtest")
    replay_p.add_argument("--window", metavar="DURATION", help="Time window (e.g. 30d)")

    # ------------------------------------------------------------------
    # baseline  — §8.2: show | verify <fingerprint>
    # ------------------------------------------------------------------
    bl_p = subparsers.add_parser("baseline", help="Baseline management")
    bl_sub = bl_p.add_subparsers(dest="baseline_verb", metavar="verb")
    bl_sub.add_parser("show", help="Show baseline summary")
    verify_p = bl_sub.add_parser("verify", help="Verify baseline integrity")
    verify_p.add_argument("fingerprint", help="Fingerprint to verify")

    # ------------------------------------------------------------------
    # audit  — §8.2: export --range
    # ------------------------------------------------------------------
    audit_p = subparsers.add_parser("audit", help="Audit chain management")
    audit_sub = audit_p.add_subparsers(dest="audit_verb", metavar="verb")
    export_p = audit_sub.add_parser("export", help="Export verifiable audit bundle")
    export_p.add_argument("--range", metavar="RANGE", help="Date range for export")
    export_p.add_argument("--db-url", required=True, metavar="URL", help="Database connection URL")

    return parser


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main(args: list[str] | None = None) -> None:
    """litmus CLI entry point.

    Args:
        args: Argument list (defaults to ``sys.argv[1:]`` when ``None``).
              Pass an explicit list for in-process test invocation (TC-005).
    """
    parser = _build_parser()
    ns = parser.parse_args(args)

    if ns.command == "std":
        if ns.std_verb == "approve":
            _handle_std_approve(ns)
        else:
            _stub(f"std {ns.std_verb or '(no verb)'}")
    elif ns.command == "dataset":
        _stub(f"dataset {ns.dataset_verb or '(no verb)'}")
    elif ns.command == "judge":
        _stub(f"judge {ns.judge_verb or '(no verb)'}")
    elif ns.command == "run":
        _stub(f"run {ns.run_verb or '(no target)'}")
    elif ns.command == "change":
        _stub(f"change {ns.change_verb or '(no verb)'}")
    elif ns.command == "replay":
        _stub("replay")
    elif ns.command == "baseline":
        if ns.baseline_verb == "show":
            from litmus.api.routers.baseline import show_baseline

            result = show_baseline(fingerprint="(CLI — no fingerprint arg for show)")
            print(result)
        elif ns.baseline_verb == "verify" and hasattr(ns, "fingerprint"):
            from litmus.api.routers.baseline import verify_baseline

            result = verify_baseline(fingerprint=ns.fingerprint)
            print(result)
        else:
            _stub(f"baseline {ns.baseline_verb or '(no verb)'}")
    elif ns.command == "audit":
        if ns.audit_verb == "export":
            _handle_audit_export(ns)
        else:
            _stub(f"audit {ns.audit_verb or '(no verb)'}")
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
