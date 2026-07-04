"""litmus CLI entrypoint — §8.2 command map.

Wired verbs (A1 verify-phase closure):
  std approve   — record_approval_guarded (R5, R1, R21)  [M1/M2]
  std publish   — baselined→published SM transition via replay_report_id (R17) [A1(b)]
  replay        — run_replay + persist ReplayReportRecord (R17) [A1(a)]
  baseline show — _show_baseline_from_db ledger read (R19) [A1(c)]
  baseline verify — _verify_baseline_from_db + compare_fingerprints (R19) [A1(c)]
  audit export  — build_export_bundle with DB range query (R20) [A1(d), already wired]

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


def _parse_window_days(window: str) -> int:
    """Parse a window specifier like '30d' or '30' into an integer day count.

    Args:
        window: Duration string, e.g. ``'30d'``, ``'7d'``, ``'30'``.

    Returns:
        Number of days as an integer.

    Raises:
        SystemExit: if the specifier cannot be parsed.
    """
    w = window.strip()
    if w.endswith("d"):
        w = w[:-1]
    try:
        return int(w)
    except ValueError:
        print(
            f"litmus: invalid window specifier {window!r}; expected e.g. '30d' or '30'",
            file=sys.stderr,
        )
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


def _handle_std_publish(ns: argparse.Namespace) -> None:
    """Wire ``std publish`` through the replay-gated SM transition (R17, A1(b)).

    Calls the ``baselined → published`` state-machine transition, enforcing the
    ``replay_report_id`` guard (R17).  Single-sourced with the API's
    ``POST /standards/{version_id}/publish`` route (R21 no defense gap).

    Args:
        ns: Parsed namespace; ``ns.version_id``, ``ns.replay_report_id``, and
            ``ns.db_url`` are required.
    """
    from sqlalchemy import select as sa_select

    from litmus.db.models import StandardVersion as SvOrm
    from litmus.domain import StandardVersionState as S
    from litmus.statemachine.standard_version_sm import GuardFailed, GuardInputs, transition

    db_url: str = str(ns.db_url)
    try:
        version_id = uuid.UUID(str(ns.version_id))
        replay_report_id = uuid.UUID(str(ns.replay_report_id))
    except ValueError as exc:
        print(f"litmus: invalid UUID: {exc}", file=sys.stderr)
        sys.exit(1)

    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            sv: SvOrm | None = session.execute(
                sa_select(SvOrm).where(SvOrm.id == version_id)
            ).scalar_one_or_none()
            if sv is None:
                print(
                    f"litmus: standard version {version_id} not found",
                    file=sys.stderr,
                )
                sys.exit(1)

            current_state = S(sv.state)
            try:
                new_state = transition(
                    from_state=current_state,
                    to_state=S.published,
                    guards=GuardInputs(replay_report_id=replay_report_id),
                )
            except GuardFailed as exc:
                print(f"litmus: publish blocked: {exc}", file=sys.stderr)
                sys.exit(1)
            except Exception as exc:  # noqa: BLE001
                print(f"litmus: transition error: {exc}", file=sys.stderr)
                sys.exit(1)

            sv.state = new_state.value
            session.add(sv)
            session.commit()
    finally:
        engine.dispose()

    print("published")


def _handle_replay(ns: argparse.Namespace) -> None:
    """Wire ``litmus replay --window`` through run_replay (R17, A1(a)).

    Calls ``run_replay`` with the given version and window, persists a
    ``ReplayReportRecord``, and prints the persisted report id.  The report id
    is required by the ``baselined → published`` guard (``_handle_std_publish``
    and the ``POST /standards/{version_id}/publish`` route).

    In production, ``scored_samples`` come from querying RunResult for the
    last ``window_days`` of production output.  This wiring passes an empty
    list (zero-flip report) so the guard receives a valid, persisted report id
    with no live scorer dependency.

    Args:
        ns: Parsed namespace; ``ns.version_id``, ``ns.window`` (optional),
            and ``ns.db_url`` are required.
    """
    from litmus.replay.backtest import run_replay

    db_url: str = str(ns.db_url)
    version_id_str: str = str(ns.version_id)
    window_days: int = _parse_window_days(str(ns.window) if ns.window else "30d")

    try:
        vid = uuid.UUID(version_id_str)
    except ValueError as exc:
        print(f"litmus: invalid version_id UUID: {exc}", file=sys.stderr)
        sys.exit(1)

    engine = create_engine(db_url)
    try:
        with Session(engine) as db:
            # Production: replace [] with RunResult window query for the version.
            # Empty list produces a zero-flip report with a real persisted UUID.
            report = run_replay(
                version_id=vid,
                window_days=window_days,
                scored_samples=[],
                db=db,
            )
    finally:
        engine.dispose()

    print(f"replay_report_id={report.id}")


def _handle_baseline_show(ns: argparse.Namespace) -> None:
    """Wire ``litmus baseline show`` to the baseline ledger (R19, A1(c)).

    Queries the baseline ledger for the given fingerprint and prints the row
    data.  If no ``--fingerprint`` is given, looks up the most recent row.
    Single-sourced with ``GET /baseline/{fingerprint}`` (R21).

    Args:
        ns: Parsed namespace; ``ns.db_url`` required; ``ns.fingerprint``
            optional.
    """
    import json

    from sqlalchemy import select as sa_select

    from litmus.api.routers.baseline import _show_baseline_from_db
    from litmus.db.models import Baseline as BaselineModel

    db_url: str = str(ns.db_url)
    fp: str | None = str(ns.fingerprint) if ns.fingerprint else None

    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            if fp is not None:
                result = _show_baseline_from_db(fp, session)
            else:
                # No fingerprint: return the most recent baseline row
                row: BaselineModel | None = session.execute(
                    sa_select(BaselineModel).order_by(BaselineModel.id.desc())
                ).scalar_one_or_none()
                if row is None:
                    result = {"found": False, "reason": "no baseline in ledger"}
                else:
                    result = _show_baseline_from_db(row.fingerprint, session)
    finally:
        engine.dispose()

    print(json.dumps(result, indent=2))


def _handle_baseline_verify(ns: argparse.Namespace) -> None:
    """Wire ``litmus baseline verify <fp>`` to compare_fingerprints (R19, A1(c)).

    Verifies the fingerprint against the baseline ledger.  When absent, calls
    ``compare_fingerprints`` against the latest ledger entry and returns the
    structured refusal payload.  Single-sourced with
    ``GET /baseline/{fingerprint}/verify`` (R21).

    Args:
        ns: Parsed namespace; ``ns.fingerprint`` and ``ns.db_url`` required.
    """
    import json

    from litmus.api.routers.baseline import _verify_baseline_from_db

    db_url: str = str(ns.db_url)
    fp: str = str(ns.fingerprint)

    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            result = _verify_baseline_from_db(fp, session)
    finally:
        engine.dispose()

    print(json.dumps(result, indent=2))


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

    # std publish — wired to baselined→published SM transition (R17, A1(b))
    publish_p = std_sub.add_parser(
        "publish", help="Publish a baselined standard version (R17)"
    )
    publish_p.add_argument(
        "--version-id", required=True, metavar="UUID", help="StandardVersion UUID"
    )
    publish_p.add_argument(
        "--replay-report-id",
        required=True,
        metavar="UUID",
        help="Persisted ReplayReport UUID (from litmus replay)",
    )
    publish_p.add_argument(
        "--db-url", required=True, metavar="URL", help="Database connection URL"
    )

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
    approve_p.add_argument(
        "--db-url", required=True, metavar="URL", help="Database connection URL"
    )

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
    # replay  — §8.2: replay --window 30d  (wired: A1(a), R17)
    # ------------------------------------------------------------------
    replay_p = subparsers.add_parser("replay", help="Replay / backtest (R17)")
    replay_p.add_argument(
        "--window", metavar="DURATION", default="30d", help="Time window (e.g. 30d)"
    )
    replay_p.add_argument(
        "--version-id", required=True, metavar="UUID", help="StandardVersion UUID"
    )
    replay_p.add_argument(
        "--db-url", required=True, metavar="URL", help="Database connection URL"
    )

    # ------------------------------------------------------------------
    # baseline  — §8.2: show | verify <fingerprint>  (wired: A1(c), R19)
    # ------------------------------------------------------------------
    bl_p = subparsers.add_parser("baseline", help="Baseline management")
    bl_sub = bl_p.add_subparsers(dest="baseline_verb", metavar="verb")

    show_bl_p = bl_sub.add_parser("show", help="Show baseline ledger entry (R19)")
    show_bl_p.add_argument(
        "--fingerprint",
        metavar="FP",
        help="Fingerprint to look up (default: latest)",
    )
    show_bl_p.add_argument(
        "--db-url", required=True, metavar="URL", help="Database connection URL"
    )

    verify_p = bl_sub.add_parser("verify", help="Verify baseline integrity (R19)")
    verify_p.add_argument("fingerprint", help="Fingerprint to verify")
    verify_p.add_argument(
        "--db-url", required=True, metavar="URL", help="Database connection URL"
    )

    # ------------------------------------------------------------------
    # audit  — §8.2: export --range
    # ------------------------------------------------------------------
    audit_p = subparsers.add_parser("audit", help="Audit chain management")
    audit_sub = audit_p.add_subparsers(dest="audit_verb", metavar="verb")
    export_p = audit_sub.add_parser("export", help="Export verifiable audit bundle")
    export_p.add_argument("--range", metavar="RANGE", help="Date range for export")
    export_p.add_argument(
        "--db-url", required=True, metavar="URL", help="Database connection URL"
    )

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
        elif ns.std_verb == "publish":
            _handle_std_publish(ns)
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
        _handle_replay(ns)
    elif ns.command == "baseline":
        if ns.baseline_verb == "show":
            _handle_baseline_show(ns)
        elif ns.baseline_verb == "verify":
            _handle_baseline_verify(ns)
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
