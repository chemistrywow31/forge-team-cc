"""litmus.web — SSR Jinja/htmx governance UI package (BC3).

Containers owned:
  capability.py   — HMAC-SHA256 signed capability tokens (R24, BC4 no-SSO)
  label_form.py   — SME label form router (R24, M3-T07)
  templates/      — Jinja2 HTML templates

Design constraint: all enforcement lives at the API/DB layer (R21); these
modules only route HTTP requests and render HTML; no guard logic here that
diverges from the API.
"""
