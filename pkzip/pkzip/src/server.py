#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import mimetypes
import os
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DATA = ROOT / "data"

ARCHIVES = [
    {
        "slug": "flight-telemetry-028",
        "name": "flight-telemetry-028.pkzip",
        "title": "Flight Telemetry 028",
        "description": "Bench telemetry captured during propulsion integration session 028.",
        "created_by": "telemetry-bot",
        "department": "Test Operations",
        "created": "2026-09-19 04:18 UTC",
        "classification": "Internal",
        "type": "Telemetry",
    },
    {
        "slug": "backup",
        "name": "backup.pkzip",
        "title": "Cold Storage Backup",
        "description": "Engineering release recovery set retained by the cold-storage service.",
        "created_by": "admin",
        "department": "Engineering Systems",
        "created": "2026-09-18 23:40 UTC",
        "classification": "Restricted",
        "type": "Backup",
    },
    {
        "slug": "supplier-handover-2025",
        "name": "supplier-handover-2025.pkzip",
        "title": "Supplier Handover 2025",
        "description": "Archived quality and logistics handover records from the 2025 supplier cycle.",
        "created_by": "supplier-sync",
        "department": "Supply Chain",
        "created": "2026-09-11 02:10 UTC",
        "classification": "Internal",
        "type": "Records",
    },
    {
        "slug": "cad-exports-2026-08-14",
        "name": "cad-exports-2026-08-14.pkzip",
        "title": "CAD Exports — 2026-08-14",
        "description": "Supplier exchange bundle produced from the propulsion assembly CAD release.",
        "created_by": "admin",
        "department": "Propulsion Engineering",
        "created": "2026-08-14 09:45 UTC",
        "classification": "Restricted",
        "type": "CAD Export",
    },
    {
        "slug": "materials-lab-batch-19",
        "name": "materials-lab-batch-19.pkzip",
        "title": "Materials Lab — Batch 19",
        "description": "Mechanical coupon results and disposition records for laboratory batch 19.",
        "created_by": "cbernard",
        "department": "Materials Laboratory",
        "created": "2026-08-07 16:22 UTC",
        "classification": "Internal",
        "type": "Lab Data",
    },
    {
        "slug": "thermal-sim-exports",
        "name": "thermal-sim-exports.pkzip",
        "title": "Thermal Simulation Exports",
        "description": "Converged thermal solver outputs retained for engineering reference.",
        "created_by": "jreinhardt",
        "department": "Thermal Analysis",
        "created": "2026-07-29 18:03 UTC",
        "classification": "Internal",
        "type": "Simulation",
    },
    {
        "slug": "legacy-facilities-maps",
        "name": "legacy-facilities-maps.pkzip",
        "title": "Legacy Facilities Maps",
        "description": "Superseded facility drawings preserved for historical maintenance records.",
        "created_by": "facilities-archive",
        "department": "Facilities",
        "created": "2026-06-03 01:30 UTC",
        "classification": "Internal",
        "type": "Drawings",
    },
]

BY_SLUG = {item["slug"]: item for item in ARCHIVES}


def filesize(path: Path) -> str:
    n = path.stat().st_size
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def layout(title: str, body: str, active: str = "archives") -> bytes:
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="color-scheme" content="light">
  <title>{esc(title)} · Helios Cold Storage</title>
  <link rel="stylesheet" href="/static/style.css">
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="/" aria-label="Helios Cold Storage home">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 40 40" role="img"><path d="M20 3 32.8 10.4v14.8L20 32.6 7.2 25.2V10.4L20 3Z"/><path class="cut" d="M20 9.2 27.5 13.5v8.7L20 26.5l-7.5-4.3v-8.7L20 9.2Z"/></svg>
        </span>
        <span><strong>HELIOS</strong><small>Cold Storage</small></span>
      </a>
      <div class="env-pill"><span></span> Internal archive gateway</div>
    </div>
  </header>
  <div class="shell">
    <aside class="sidebar">
      <nav>
        <a class="nav-item {'active' if active == 'archives' else ''}" href="/">
          <span class="nav-icon">▤</span><span>Archives</span>
        </a>
        <div class="nav-item muted"><span class="nav-icon">◫</span><span>Retention</span></div>
        <div class="nav-item muted"><span class="nav-icon">⌁</span><span>Audit log</span></div>
      </nav>
      <div class="sidebar-note">
        <strong>Vault cluster</strong>
        <span>eu-central / vault-03</span>
        <span class="healthy">● Operational</span>
      </div>
    </aside>
    <main class="content">{body}</main>
  </div>
  <footer>Helios Aerospace · Engineering Systems · Archive Gateway 4.8.2</footer>
  <script src="/static/app.js" defer></script>
</body>
</html>"""
    return page.encode("utf-8")


def index_page() -> bytes:
    rows = []
    for a in ARCHIVES:
        path = DATA / a["name"]
        search_blob = " ".join([a["title"], a["name"], a["created_by"], a["department"], a["type"]]).lower()
        rows.append(f"""
        <a class="archive-row" href="/archive/{esc(a['slug'])}" data-search="{esc(search_blob)}">
          <div class="file-cell">
            <div class="file-icon">PK</div>
            <div><strong>{esc(a['title'])}</strong><span>{esc(a['name'])}</span></div>
          </div>
          <div class="meta-cell"><span class="mobile-label">Created by</span><strong class="creator">{esc(a['created_by'])}</strong><span>{esc(a['department'])}</span></div>
          <div class="meta-cell"><span class="mobile-label">Created</span><strong>{esc(a['created'].split(' ')[0])}</strong><span>{esc(a['created'].split(' ', 1)[1])}</span></div>
          <div class="meta-cell"><span class="mobile-label">Size</span><strong>{esc(filesize(path))}</strong><span>{esc(a['type'])}</span></div>
          <div class="badge-cell"><span class="badge {'restricted' if a['classification'] == 'Restricted' else ''}">{esc(a['classification'])}</span><span class="chevron">›</span></div>
        </a>""")

    body = f"""
      <section class="page-head">
        <div><p class="eyebrow">Engineering archive</p><h1>Cold Storage</h1><p>Long-term engineering packages retained for recovery, supplier exchange, and compliance.</p></div>
        <div class="stat"><strong>{len(ARCHIVES)}</strong><span>retained packages</span></div>
      </section>
      <section class="panel">
        <div class="toolbar">
          <div class="search-wrap"><span>⌕</span><input id="archive-search" type="search" placeholder="Search archives, creators, or teams" autocomplete="off"></div>
          <span class="toolbar-note">PKZIP packages · immutable</span>
        </div>
        <div class="table-head"><span>Archive</span><span>Created by</span><span>Created</span><span>Package</span><span>Access</span></div>
        <div id="archive-list">{''.join(rows)}</div>
        <div id="empty-state" class="empty-state" hidden>No archives match this search.</div>
      </section>
    """
    return layout("Archives", body)


def detail_page(a: dict) -> bytes:
    path = DATA / a["name"]
    body = f"""
      <a class="back-link" href="/">← Back to archives</a>
      <section class="detail-head">
        <div class="detail-file-icon">PK</div>
        <div class="detail-title"><p class="eyebrow">{esc(a['type'])}</p><h1>{esc(a['title'])}</h1><p>{esc(a['description'])}</p></div>
        <a class="download-btn" href="/download/{esc(a['slug'])}"><span>↓</span> Download PKZIP</a>
      </section>
      <div class="detail-grid">
        <section class="panel detail-panel">
          <div class="panel-title"><h2>Archive details</h2><span class="badge {'restricted' if a['classification'] == 'Restricted' else ''}">{esc(a['classification'])}</span></div>
          <dl class="details">
            <div><dt>Filename</dt><dd>{esc(a['name'])}</dd></div>
            <div><dt>Created by</dt><dd><span class="identity"><span class="avatar">{esc(a['created_by'][:2].upper())}</span>{esc(a['created_by'])}</span></dd></div>
            <div><dt>Department</dt><dd>{esc(a['department'])}</dd></div>
            <div><dt>Created</dt><dd>{esc(a['created'])}</dd></div>
            <div><dt>Package size</dt><dd>{esc(filesize(path))}</dd></div>
            <div><dt>Container</dt><dd>PKZIP archive</dd></div>
          </dl>
        </section>
        <aside class="panel policy-panel">
          <div class="panel-title"><h2>Retention policy</h2></div>
          <div class="policy-item"><span>Storage tier</span><strong>Cold / immutable</strong></div>
          <div class="policy-item"><span>Integrity checks</span><strong>Enabled</strong></div>
          <div class="policy-item"><span>Deletion</span><strong>Policy controlled</strong></div>
          <div class="policy-callout"><strong>Protected package</strong><p>Archive contents are preserved exactly as supplied by the originating engineering workflow.</p></div>
        </aside>
      </div>
    """
    return layout(a["title"], body)


class Handler(BaseHTTPRequestHandler):
    server_version = "HeliosArchive/4.8"

    def log_message(self, fmt: str, *args) -> None:
        print(f"{self.address_string()} - {fmt % args}")

    def send_bytes(self, data: bytes, ctype: str, status: int = 200, extra_headers: dict[str, str] | None = None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store" if status != 200 else "private, max-age=60")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        route = unquote(urlparse(self.path).path)
        if route == "/":
            return self.send_bytes(index_page(), "text/html; charset=utf-8")

        if route == "/health":
            return self.send_bytes(b"ok\n", "text/plain; charset=utf-8")

        if route.startswith("/archive/"):
            slug = route.removeprefix("/archive/").strip("/")
            item = BY_SLUG.get(slug)
            if item:
                return self.send_bytes(detail_page(item), "text/html; charset=utf-8")
            return self.send_bytes(b"Not found\n", "text/plain; charset=utf-8", 404)

        if route.startswith("/download/"):
            slug = route.removeprefix("/download/").strip("/")
            item = BY_SLUG.get(slug)
            if not item:
                return self.send_bytes(b"Not found\n", "text/plain; charset=utf-8", 404)
            path = DATA / item["name"]
            data = path.read_bytes()
            return self.send_bytes(
                data,
                "application/zip",
                extra_headers={
                    "Content-Disposition": f'attachment; filename="{item["name"]}"',
                    "Content-Security-Policy": "default-src 'none'",
                },
            )

        if route.startswith("/static/"):
            rel = route.removeprefix("/static/")
            if "/" in rel or "\\" in rel or rel.startswith("."):
                return self.send_bytes(b"Not found\n", "text/plain; charset=utf-8", 404)
            path = STATIC / rel
            if not path.is_file():
                return self.send_bytes(b"Not found\n", "text/plain; charset=utf-8", 404)
            ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
                ctype += "; charset=utf-8"
            return self.send_bytes(path.read_bytes(), ctype)

        return self.send_bytes(b"Not found\n", "text/plain; charset=utf-8", 404)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "80"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"Helios Cold Storage listening on :{port}")
    server.serve_forever()
