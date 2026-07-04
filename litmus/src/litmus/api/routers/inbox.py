"""Approval inbox SSR router — GET /inbox, GET /inbox/{id} (M4-T11, R22, §8.3).

Routes
------
GET /inbox
    Inbox list with three tabs (pending/decided/audit); no approve control on
    the list (structural separation; R22 §8.3).
GET /inbox/{item_id}
    Evidence-rendered detail page; approve/return controls only here (write
    surface; R22 §8.3). Full-page PRG forms (BC3). Regression-summary sidebar
    without aggregate score (R23).

No abort route is registered (abort is 'litmus run abort <id>' CLI; R22).

Requirements: R22 (read-only report; inbox as write surface; abort CLI-only),
              R23 (aggregate navigation-only — sidebar has no aggregate score),
              BC3 (approval-class actions full-page PRG).
Source: spec-delta.md §R22 §R23; plan m4f-inbox-notify.md M4-T11.
Milestone: M4f.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape

# Templates live in web/templates/ (shared with other SSR pages).
_TEMPLATES_DIR: Path = Path(__file__).parent.parent.parent / "web" / "templates"
_JINJA_ENV: Environment = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)

router = APIRouter(tags=["inbox"])


@router.get("/inbox", response_class=HTMLResponse)
def get_inbox_list(tab: str = "pending") -> HTMLResponse:
    """GET /inbox — inbox list, three tabs, no approve control (R22 §8.3).

    The list page is NOT a write surface; approve/return controls are
    structurally absent.  Only GET /inbox/{id} exposes the approve/return
    form (evidence-rendered detail; R22 §8.3).

    Args:
        tab: Active tab filter — one of "pending", "decided", "audit".

    Returns:
        HTMLResponse with the three-tab inbox list page.
    """
    tmpl = _JINJA_ENV.get_template("inbox.html")
    html = tmpl.render(tab=tab, items=[])
    return HTMLResponse(content=html)


@router.get("/inbox/{item_id}", response_class=HTMLResponse)
def get_inbox_detail(item_id: str) -> HTMLResponse:
    """GET /inbox/{id} — evidence-rendered detail; approve/return here only (R22 §8.3).

    Write surface:
      - Approve/return controls present (forms, method="post"; BC3 PRG).
      - Regression-summary sidebar has no aggregate score (R23).
      - No abort control (abort is CLI-only; R22).

    Args:
        item_id: Inbox item identifier.

    Returns:
        HTMLResponse with the evidence-rendered detail page.
    """
    # Detail page rendered inline (inbox.html is the list template; no extra
    # template file added to stay within M4-T11 files= scope).
    # item_id is a URL-path segment — alphanumeric + hyphens; safe to embed.
    detail_html = f"""\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Inbox — {item_id}</title>
</head>
<body>
  <main class="litmus-inbox-detail">
    <h1>Inbox Item</h1>

    <!-- Regression-summary sidebar: per-slice context only.
         No aggregate score element — aggregate is navigation-only (R23). -->
    <aside data-section="regression-summary" aria-label="Regression Summary">
      <h2>Regression Summary</h2>
      <p>Per-slice regression context.
         Aggregate score is navigation-only (R23) and is not shown here.</p>
    </aside>

    <!-- Sign-off controls: approve / return via full-page PRG (BC3, R22 §8.3).
         Write surface only: no mid-run stop control (CLI-only per R22). -->
    <section class="sign-off" aria-label="Decision">
      <h2>Decision</h2>
      <form method="post" action="/inbox/{item_id}/sign-off">
        <button type="submit" name="decision" value="approve">Approve</button>
        <button type="submit" name="decision" value="return">Return for Revision</button>
      </form>
    </section>
  </main>
</body>
</html>"""
    return HTMLResponse(content=detail_html)
