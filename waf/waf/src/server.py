#!/usr/bin/env python3
"""waf — the private origin application."""

from __future__ import annotations

import json
import mimetypes
import os
import secrets
import threading
from datetime import datetime, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit


APP_ROOT = Path(__file__).resolve().parent
STATIC_ROOT = APP_ROOT / "static"
DOCUMENT_ROOT = Path(os.environ.get("DOCUMENT_ROOT", APP_ROOT / "data" / "documents"))
PORT = int(os.environ.get("PORT", "9000"))
SESSION_COOKIE = "session"
MAX_BODY = 16 * 1024


DOCUMENTS = [
    {
        "id": "ops-4812",
        "name": "Launch readiness review",
        "filename": "launch-readiness.txt",
        "kind": "TXT",
        "collection": "Operations",
        "owner": "Nina Brooks",
        "updated": "Today, 09:42",
        "size": "1.8 KB",
        "tone": "blue",
        "summary": "Final workstream status and open actions for the October readiness gate.",
    },
    {
        "id": "sec-2044",
        "name": "Incident response handbook",
        "filename": "incident-handbook.txt",
        "kind": "TXT",
        "collection": "Security",
        "owner": "Marcus Chen",
        "updated": "Yesterday, 16:18",
        "size": "2.4 KB",
        "tone": "violet",
        "summary": "Response ownership, evidence handling and stakeholder communications.",
    },
    {
        "id": "ven-1138",
        "name": "Vendor onboarding standard",
        "filename": "vendor-onboarding.md",
        "kind": "MD",
        "collection": "Procurement",
        "owner": "Avery Foster",
        "updated": "27 Sep, 11:05",
        "size": "3.1 KB",
        "tone": "amber",
        "summary": "Access requirements and evidence standards for external suppliers.",
    },
    {
        "id": "fin-7301",
        "name": "Q4 capacity plan",
        "filename": "q4-capacity.csv",
        "kind": "CSV",
        "collection": "Planning",
        "owner": "John Doe",
        "updated": "25 Sep, 14:31",
        "size": "4.7 KB",
        "tone": "green",
        "summary": "Planned and committed delivery capacity for core operating teams.",
    },
    {
        "id": "gov-9017",
        "name": "Workspace retention policy",
        "filename": "retention-policy.md",
        "kind": "MD",
        "collection": "Governance",
        "owner": "Elena Rossi",
        "updated": "21 Sep, 10:12",
        "size": "2.9 KB",
        "tone": "rose",
        "summary": "Retention periods, version history and recovery windows.",
    },
]
DOCUMENT_BY_ID = {document["id"]: document for document in DOCUMENTS}

ACTIVITY = [
    {
        "actor": "Nina Brooks",
        "action": "updated",
        "target": "Launch readiness review",
        "time": "18 minutes ago",
        "initials": "NB",
        "tone": "blue",
    },
    {
        "actor": "Marcus Chen",
        "action": "published",
        "target": "Incident response handbook",
        "time": "Yesterday at 16:18",
        "initials": "MC",
        "tone": "violet",
    },
    {
        "actor": "Platform Services",
        "action": "scheduled retirement for",
        "target": "Legacy document preview",
        "time": "Yesterday at 08:40",
        "initials": "PS",
        "tone": "slate",
    },
    {
        "actor": "Avery Foster",
        "action": "shared",
        "target": "Vendor onboarding standard",
        "time": "27 Sep at 11:10",
        "initials": "AF",
        "tone": "amber",
    },
]

SESSIONS: dict[str, dict] = {}
SESSIONS_LOCK = threading.Lock()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_session() -> tuple[str, dict]:
    token = secrets.token_urlsafe(32)
    state = {
        "created_at": utc_now(),
        "starred": {"ops-4812", "sec-2044"},
    }
    with SESSIONS_LOCK:
        SESSIONS[token] = state
    return token, state


def get_document(document_id: str):
    return DOCUMENT_BY_ID.get(document_id)


class ChallengeServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    server_version = "waf"
    sys_version = ""

    def log_message(self, fmt, *args):
        print(f"[origin] {self.address_string()} {fmt % args}", flush=True)

    def _session(self):
        token = None
        cookie_header = self.headers.get("Cookie", "")
        if cookie_header:
            cookie = SimpleCookie()
            try:
                cookie.load(cookie_header)
                morsel = cookie.get(SESSION_COOKIE)
                token = morsel.value if morsel else None
            except Exception:
                token = None

        with SESSIONS_LOCK:
            state = SESSIONS.get(token) if token else None
        if state is None:
            token, state = new_session()
            self._new_session_token = token
        return token, state

    def _security_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data: http: https:; connect-src 'self'; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'",
        )

    def _finish_headers(self, *, content_type: str, length: int, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        token = getattr(self, "_new_session_token", None)
        if token:
            self.send_header(
                "Set-Cookie",
                f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax",
            )
        self._security_headers()
        self.end_headers()

    def _bytes(self, body: bytes, content_type="text/plain; charset=utf-8", status=200):
        self._finish_headers(content_type=content_type, length=len(body), status=status)
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, data, status=200):
        body = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode()
        self._bytes(body, "application/json; charset=utf-8", status)

    def _error(self, status, message):
        self._json({"ok": False, "error": message}, status)

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("Invalid content length")
        if length < 0 or length > MAX_BODY:
            raise ValueError("Request body is too large")
        raw = self.rfile.read(length)
        try:
            return json.loads(raw or b"{}")
        except json.JSONDecodeError:
            raise ValueError("Request body must be valid JSON")

    def _static(self, request_path: str):
        relative = "index.html" if request_path == "/" else request_path.removeprefix("/static/")
        if request_path != "/" and not request_path.startswith("/static/"):
            return False
        try:
            candidate = (STATIC_ROOT / unquote(relative)).resolve()
            candidate.relative_to(STATIC_ROOT.resolve())
        except (ValueError, OSError):
            self._error(HTTPStatus.NOT_FOUND, "Resource not found")
            return True
        if not candidate.is_file():
            self._error(HTTPStatus.NOT_FOUND, "Resource not found")
            return True
        content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in {"application/javascript", "application/json"}:
            content_type += "; charset=utf-8"
        self._bytes(candidate.read_bytes(), content_type)
        return True

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        parsed = urlsplit(self.path)
        path = parsed.path

        if self._static(path):
            return

        token, state = self._session()

        if path == "/api/bootstrap":
            documents = []
            for document in DOCUMENTS:
                item = dict(document)
                item["starred"] = document["id"] in state["starred"]
                documents.append(item)
            self._json(
                {
                    "ok": True,
                    "workspace": {
                        "name": "waf",
                        "company": "Arden Systems",
                        "plan": "Enterprise workspace",
                    },
                    "user": {
                        "name": "John Doe",
                        "email": "john.doe@arden.test",
                        "role": "Operations Coordinator",
                        "initials": "JD",
                    },
                    "documents": documents,
                    "activity": ACTIVITY,
                }
            )
            return

        if path == "/api/activity":
            self._json({"ok": True, "activity": ACTIVITY})
            return

        if path == "/api/documents/legacy-preview":
            query = parse_qs(parsed.query, keep_blank_values=True)
            requested = query.get("file", [""])[0]
            if not requested or len(requested) > 240 or "\x00" in requested:
                self._error(HTTPStatus.BAD_REQUEST, "A document path is required")
                return
            if requested.startswith(("/", "\\")):
                self._error(HTTPStatus.BAD_REQUEST, "Absolute paths are not supported")
                return

            # Intentionally vulnerable: the retired compatibility handler joins a
            # player-controlled relative path without verifying the resolved path.
            candidate = DOCUMENT_ROOT / requested
            try:
                content = candidate.read_bytes()
            except (FileNotFoundError, IsADirectoryError, PermissionError, OSError):
                self._error(HTTPStatus.NOT_FOUND, "Document could not be opened")
                return
            content_type = mimetypes.guess_type(candidate.name)[0] or "text/plain"
            if content_type.startswith("text/"):
                content_type += "; charset=utf-8"
            self._bytes(content, content_type)
            return

        parts = [part for part in path.split("/") if part]
        if len(parts) == 3 and parts[:2] == ["api", "documents"]:
            document = get_document(parts[2])
            if not document:
                self._error(HTTPStatus.NOT_FOUND, "Document not found")
                return
            item = dict(document)
            item["starred"] = document["id"] in state["starred"]
            self._json({"ok": True, "document": item})
            return

        if len(parts) == 4 and parts[:2] == ["api", "documents"]:
            document = get_document(parts[2])
            action = parts[3]
            if not document or action not in {"content", "download"}:
                self._error(HTTPStatus.NOT_FOUND, "Document not found")
                return
            candidate = DOCUMENT_ROOT / document["filename"]
            content = candidate.read_bytes()
            content_type = mimetypes.guess_type(candidate.name)[0] or "text/plain"
            if content_type.startswith("text/"):
                content_type += "; charset=utf-8"
            if action == "download":
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(content)))
                self.send_header("Content-Disposition", f'attachment; filename="{document["filename"]}"')
                self.send_header("Cache-Control", "no-store")
                self._security_headers()
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(content)
            else:
                self._bytes(content, content_type)
            return

        self._error(HTTPStatus.NOT_FOUND, "Route not found")

    def do_POST(self):
        parsed = urlsplit(self.path)
        path = parsed.path

        token, state = self._session()

        parts = [part for part in path.split("/") if part]
        if len(parts) == 4 and parts[:2] == ["api", "documents"] and parts[3] == "star":
            document = get_document(parts[2])
            if not document:
                self._error(HTTPStatus.NOT_FOUND, "Document not found")
                return
            try:
                body = self._read_json()
            except ValueError as exc:
                self._error(HTTPStatus.BAD_REQUEST, str(exc))
                return
            starred = body.get("starred")
            if not isinstance(starred, bool):
                self._error(HTTPStatus.BAD_REQUEST, "starred must be a boolean")
                return
            with SESSIONS_LOCK:
                if starred:
                    state["starred"].add(document["id"])
                else:
                    state["starred"].discard(document["id"])
            self._json({"ok": True, "id": document["id"], "starred": starred})
            return

        self._error(HTTPStatus.NOT_FOUND, "Route not found")

    def do_PUT(self):
        self._error(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed")

    def do_DELETE(self):
        self._error(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed")


def serve(port: int):
    server = ChallengeServer(("0.0.0.0", port), Handler)
    print(f"waf origin ready on 0.0.0.0:{port}", flush=True)
    server.serve_forever()


def main():
    serve(PORT)


if __name__ == "__main__":
    main()
