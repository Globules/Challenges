#!/usr/bin/env python3
"""css — intentionally vulnerable enterprise webmail challenge."""

from __future__ import annotations

import html
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit


PORT = int(os.environ.get("PORT", "80"))
FLAG = Path(os.environ.get("FLAG_PATH", "/flag.txt")).read_text(encoding="utf-8").strip()
STATIC = Path(__file__).resolve().parent / "static"
CHROMIUM_BIN = os.environ.get("CHROMIUM_BIN", "/usr/bin/chromium")
LOCK = threading.RLock()
ADMIN_KEY = secrets.token_urlsafe(36)
SESSIONS: dict[str, dict] = {}
MESSAGES: dict[str, dict] = {}
REVIEWS: dict[str, dict] = {}


CONTACTS = [
    {"id": "mara-voss", "name": "Mara Voss", "email": "admin@meridian.test", "role": "Systems Administrator", "team": "Technology", "initials": "MV", "color": "violet", "status": "Available"},
    {"id": "ava-chen", "name": "Ava Chen", "email": "ava.chen@meridian.test", "role": "Chief of Staff", "team": "Executive Office", "initials": "AC", "color": "blue", "status": "In a meeting"},
    {"id": "daniel-reed", "name": "Daniel Reed", "email": "daniel.reed@meridian.test", "role": "Finance Director", "team": "Finance", "initials": "DR", "color": "teal", "status": "Available"},
    {"id": "noor-patel", "name": "Noor Patel", "email": "noor.patel@meridian.test", "role": "Product Operations Lead", "team": "Operations", "initials": "NP", "color": "amber", "status": "Away"},
    {"id": "emilia-hart", "name": "Emilia Hart", "email": "emilia.hart@meridian.test", "role": "People Partner", "team": "People", "initials": "EH", "color": "rose", "status": "Available"},
    {"id": "leon-berg", "name": "Leon Berg", "email": "leon.berg@meridian.test", "role": "Facilities Manager", "team": "Workplace", "initials": "LB", "color": "slate", "status": "Off-site"},
    {"id": "samira-cole", "name": "Samira Cole", "email": "samira.cole@meridian.test", "role": "Legal Counsel", "team": "Legal", "initials": "SC", "color": "indigo", "status": "Available"},
    {"id": "owen-price", "name": "Owen Price", "email": "owen.price@meridian.test", "role": "Vendor Manager", "team": "Procurement", "initials": "OP", "color": "green", "status": "Available"},
]
CONTACT_BY_EMAIL = {contact["email"]: contact for contact in CONTACTS}

EVENTS = [
    {"id": "cal-1", "time": "09:30", "title": "Infrastructure review", "location": "Atlas · 4F", "color": "blue", "attendees": ["MV", "AC", "LB"]},
    {"id": "cal-2", "time": "11:00", "title": "Vendor onboarding", "location": "Video call", "color": "violet", "attendees": ["OP", "SC"]},
    {"id": "cal-3", "time": "14:30", "title": "Product council", "location": "North room", "color": "amber", "attendees": ["NP", "AC", "DR"]},
    {"id": "cal-4", "time": "16:00", "title": "Change freeze briefing", "location": "Systems hub", "color": "teal", "attendees": ["MV", "NP"]},
]

SEED_MESSAGES = [
    {
        "id": "in-1048", "folder": "inbox", "from": "Ava Chen", "from_email": "ava.chen@meridian.test", "initials": "AC", "color": "blue",
        "to": "john.doe@meridian.test", "subject": "Board materials — final review", "preview": "The final pack is ready. Please check the operating notes before 13:00.",
        "time": "08:42", "date": "Today", "unread": True, "starred": True, "labels": ["Priority"],
        "body": "<p>Hi John,</p><p>The final board pack is ready. Please check the operating notes and the revised dependency table before 13:00.</p><p>I have held thirty minutes after the product council in case anything needs another pass.</p><p>Thanks,<br><strong>Ava</strong></p>"
    },
    {
        "id": "in-1047", "folder": "inbox", "from": "Daniel Reed", "from_email": "daniel.reed@meridian.test", "initials": "DR", "color": "teal",
        "to": "john.doe@meridian.test", "subject": "September close: outstanding items", "preview": "Two supplier invoices still need an owner before the close window ends.",
        "time": "08:15", "date": "Today", "unread": True, "starred": False, "labels": ["Finance"],
        "body": "<p>Good morning,</p><p>Two supplier invoices still need an owner before the close window ends. I added the references to the finance workspace.</p><p>Could you confirm ownership by noon?</p><p>Regards,<br><strong>Daniel</strong></p>"
    },
    {
        "id": "in-1046", "folder": "inbox", "from": "Meridian IT", "from_email": "admin@meridian.test", "initials": "IT", "color": "violet",
        "to": "john.doe@meridian.test", "subject": "Planned mail maintenance", "preview": "Message search will be read-only for approximately fifteen minutes tonight.",
        "time": "Yesterday", "date": "Yesterday", "unread": False, "starred": False, "labels": ["Systems"],
        "body": "<p>Message search will be read-only for approximately fifteen minutes tonight from 22:30 CET.</p><p>Delivery will continue normally and queued indexing will resume automatically.</p><p><strong>Meridian Technology</strong></p>"
    },
    {
        "id": "in-1045", "folder": "inbox", "from": "Emilia Hart", "from_email": "emilia.hart@meridian.test", "initials": "EH", "color": "rose",
        "to": "john.doe@meridian.test", "subject": "Town hall notes and actions", "preview": "Thank you for the questions yesterday. The follow-up notes are now available.",
        "time": "Mon", "date": "Monday", "unread": False, "starred": True, "labels": ["People"],
        "body": "<p>Hi everyone,</p><p>Thank you for the thoughtful questions yesterday. The follow-up notes and action owners are now available in the People workspace.</p><p>Emilia</p>"
    },
    {
        "id": "in-1044", "folder": "inbox", "from": "Leon Berg", "from_email": "leon.berg@meridian.test", "initials": "LB", "color": "slate",
        "to": "john.doe@meridian.test", "subject": "West entrance works", "preview": "The west entrance will remain closed on Wednesday morning.",
        "time": "Mon", "date": "Monday", "unread": False, "starred": False, "labels": ["Workplace"],
        "body": "<p>The west entrance will remain closed on Wednesday morning while the access readers are replaced.</p><p>Please use reception on River Street until 12:00.</p>"
    },
    {
        "id": "in-1043", "folder": "inbox", "from": "Samira Cole", "from_email": "samira.cole@meridian.test", "initials": "SC", "color": "indigo",
        "to": "john.doe@meridian.test", "subject": "Supplier NDA — countersigned", "preview": "The countersigned copy has been placed in the legal workspace.",
        "time": "Fri", "date": "Friday", "unread": False, "starred": False, "labels": ["Legal"],
        "body": "<p>The supplier NDA has been countersigned. The final copy is in the legal workspace under matter M-2981.</p><p>No further action is required.</p>"
    },
    {
        "id": "in-1042", "folder": "archive", "from": "Noor Patel", "from_email": "noor.patel@meridian.test", "initials": "NP", "color": "amber",
        "to": "john.doe@meridian.test", "subject": "Release candidate accepted", "preview": "Operations has accepted the release candidate for the October window.",
        "time": "24 Sep", "date": "24 September", "unread": False, "starred": False, "labels": ["Product"],
        "body": "<p>Operations has accepted the release candidate for the October window.</p><p>The rollout checklist is complete and the change ticket is ready for final approval.</p>"
    },
    {
        "id": "in-1041", "folder": "archive", "from": "Owen Price", "from_email": "owen.price@meridian.test", "initials": "OP", "color": "green",
        "to": "john.doe@meridian.test", "subject": "Courier schedule confirmed", "preview": "The revised collection times are confirmed through the end of the quarter.",
        "time": "22 Sep", "date": "22 September", "unread": False, "starred": False, "labels": ["Vendors"],
        "body": "<p>The revised courier collection times are confirmed through the end of the quarter.</p><p>I have updated the reception guide and vendor roster.</p>"
    },
]
SEED_BY_ID = {message["id"]: message for message in SEED_MESSAGES}


class MailHTMLSanitizer(HTMLParser):
    ALLOWED_TAGS = {"p", "br", "strong", "em", "b", "i", "u", "s", "ul", "ol", "li", "blockquote", "div", "span", "h1", "h2", "h3", "hr", "table", "thead", "tbody", "tr", "th", "td"}
    VOID_TAGS = {"br", "hr"}
    HTML_VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    DROP_CONTENT = {"script", "iframe", "object", "embed", "template", "svg", "math", "form", "button", "input", "textarea", "select", "option"}

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.output: list[str] = []
        self.styles: list[str] = []
        self.style_depth = 0
        self.drop_depth = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if self.drop_depth:
            if tag not in self.HTML_VOID_TAGS:
                self.drop_depth += 1
            return
        if tag in self.DROP_CONTENT:
            if tag not in self.HTML_VOID_TAGS:
                self.drop_depth = 1
            return
        if tag == "style":
            self.style_depth += 1
            return
        if self.style_depth or tag not in self.ALLOWED_TAGS:
            return
        safe_attrs = []
        for key, value in attrs:
            key = key.lower()
            value = value or ""
            if key == "class" and re.fullmatch(r"[A-Za-z0-9 _-]{1,120}", value):
                safe_attrs.append(("class", value))
            elif key == "title" and len(value) <= 160:
                safe_attrs.append(("title", value))
        rendered = "".join(f' {key}="{html.escape(value, quote=True)}"' for key, value in safe_attrs)
        self.output.append(f"<{tag}{rendered}>")

    def handle_startendtag(self, tag, attrs):
        if self.drop_depth:
            return
        self.handle_starttag(tag, attrs)
        if self.drop_depth and tag.lower() not in self.HTML_VOID_TAGS:
            self.drop_depth = 0

    def handle_endtag(self, tag):
        tag = tag.lower()
        if self.drop_depth:
            self.drop_depth -= 1
            return
        if tag == "style" and self.style_depth:
            self.style_depth -= 1
            return
        if not self.style_depth and tag in self.ALLOWED_TAGS and tag not in self.VOID_TAGS:
            self.output.append(f"</{tag}>")

    def handle_data(self, data):
        if self.drop_depth:
            return
        if self.style_depth:
            self.styles.append(data)
        else:
            self.output.append(html.escape(data))

    def handle_entityref(self, name):
        if not self.drop_depth and not self.style_depth:
            self.output.append(f"&{name};")

    def handle_charref(self, name):
        if not self.drop_depth and not self.style_depth:
            self.output.append(f"&#{name};")


def sanitize_mail_html(source: str) -> tuple[str, str]:
    if not isinstance(source, str) or not source.strip() or len(source.encode("utf-8")) > 32_768:
        raise ValueError("Message body must contain between 1 and 32,768 bytes.")
    parser = MailHTMLSanitizer()
    parser.feed(source)
    parser.close()
    body = "".join(parser.output).strip() or "<p></p>"
    css = "\n".join(parser.styles).strip()
    if len(css.encode("utf-8")) > 12_000:
        raise ValueError("Embedded styles exceed the 12 KB limit.")
    lowered = css.lower().replace("\x00", "")
    banned = (
        "url(", "@import", "javascript", "expression", "behavior", "-moz-binding", "image-set",
        "position", "fixed", "absolute", "z-index", "pointer-events", "@scope", "</style",
        "#grant-sender-access", "#archive-message", "::before", "::after", ":root", "body", "html",
    )
    if any(token in lowered for token in banned):
        raise ValueError("One or more style rules are not permitted by the mail sanitizer.")
    return body, css


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def clean_text(value, maximum):
    return value.strip() if isinstance(value, str) and 0 < len(value.strip()) <= maximum else None


def preview_text(body_html):
    text = re.sub(r"<[^>]+>", " ", body_html)
    text = html.unescape(re.sub(r"\s+", " ", text)).strip()
    return text[:116] + ("…" if len(text) > 116 else "")


def message_summary(message):
    return {key: message.get(key) for key in ("id", "folder", "from", "from_email", "initials", "color", "to", "subject", "preview", "time", "date", "unread", "starred", "labels", "review_status")}


def new_session():
    token = secrets.token_urlsafe(32)
    drafts = [
        {"id": "draft-1", "folder": "drafts", "from": "John Doe", "from_email": "john.doe@meridian.test", "initials": "JD", "color": "navy", "to": "owen.price@meridian.test", "to_name": "Owen Price", "subject": "Updated vendor checklist", "preview": "Hi Owen, I have incorporated the reception notes…", "time": "Draft", "date": "Today", "unread": False, "starred": False, "labels": ["Draft"], "body": "<p>Hi Owen,</p><p>I have incorporated the reception notes into the updated vendor checklist.</p>"},
        {"id": "draft-2", "folder": "drafts", "from": "John Doe", "from_email": "john.doe@meridian.test", "initials": "JD", "color": "navy", "to": "noor.patel@meridian.test", "to_name": "Noor Patel", "subject": "October operating notes", "preview": "The dependency table now reflects the revised rollout…", "time": "Draft", "date": "Yesterday", "unread": False, "starred": False, "labels": ["Draft"], "body": "<p>The dependency table now reflects the revised rollout sequence.</p>"},
    ]
    session = {
        "token": token,
        "role": "user",
        "profile": {"name": "John Doe", "email": "john.doe@meridian.test", "initials": "JD", "role": "Operations Coordinator"},
        "messages": [dict(message) for message in SEED_MESSAGES] + drafts,
        "contacts": [dict(contact) for contact in CONTACTS],
        "events": [dict(event) for event in EVENTS],
        "archive_access": False,
        "created_at": utc_now(),
    }
    with LOCK:
        SESSIONS[token] = session
    return token, session


def find_user_message(session, message_id):
    for message in session["messages"]:
        if message["id"] == message_id:
            return message
    return None


def run_admin_review(message_id):
    with LOCK:
        review = REVIEWS.get(message_id)
        if not review:
            return
        review["status"] = "opening"
        review["updated_at"] = utc_now()
    profile_dir = tempfile.mkdtemp(prefix="css-review-")
    url = f"http://127.0.0.1:{PORT}/admin/review/{quote(message_id)}?key={quote(ADMIN_KEY)}"
    command = [
        CHROMIUM_BIN,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--disable-background-networking",
        "--disable-default-apps",
        "--disable-extensions",
        "--disable-sync",
        "--metrics-recording-only",
        f"--user-data-dir={profile_dir}",
        "--virtual-time-budget=3500",
        "--dump-dom",
        url,
    ]
    try:
        subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, check=False)
        with LOCK:
            review = REVIEWS.get(message_id)
            if review and review["status"] == "opening":
                review["status"] = "complete"
                review["result"] = "archived"
                review["updated_at"] = utc_now()
    except (OSError, subprocess.TimeoutExpired):
        with LOCK:
            review = REVIEWS.get(message_id)
            if review:
                review["status"] = "failed"
                review["result"] = "reviewer_unavailable"
                review["updated_at"] = utc_now()
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "css/1.0"
    sys_version = ""

    def log_message(self, fmt, *args):
        print(f"{self.address_string()} - {fmt % args}", flush=True)

    def send_bytes(self, status, data, content_type, headers=(), csp=None):
        self.send_response(status)
        defaults = (
            ("Cache-Control", "no-store"),
            ("Content-Type", content_type),
            ("Content-Length", str(len(data))),
            ("X-Content-Type-Options", "nosniff"),
            ("Referrer-Policy", "no-referrer"),
            ("X-Frame-Options", "DENY"),
            ("Content-Security-Policy", csp or "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"),
        )
        for key, value in (*defaults, *headers):
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def send_json(self, status, payload, headers=()):
        data = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        self.send_bytes(status, data, "application/json; charset=utf-8", headers)

    def error(self, status, code, message):
        self.send_json(status, {"ok": False, "error": code, "message": message})

    def json_body(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= 65_536:
            self.error(400, "invalid_body", "Invalid request body.")
            return None
        try:
            value = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.error(400, "invalid_json", "A JSON object is required.")
            return None
        if not isinstance(value, dict):
            self.error(400, "invalid_json", "A JSON object is required.")
            return None
        return value

    def cookie_token(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
        except Exception:
            return None
        return cookie["session"].value if "session" in cookie else None

    def session(self, create=False):
        token = self.cookie_token()
        with LOCK:
            session = SESSIONS.get(token)
        created = False
        if session is None and create:
            token, session = new_session()
            created = True
        return token, session, created

    def require_session(self):
        token, session, _ = self.session(False)
        if not session:
            self.error(401, "session_required", "Refresh the mailbox to start a session.")
            return None
        return token, session

    def admin_authorized(self, query=None):
        supplied = self.headers.get("X-Admin-Key", "")
        if query is not None:
            supplied = parse_qs(query).get("key", [""])[0]
        return secrets.compare_digest(supplied, ADMIN_KEY)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        parsed = urlsplit(self.path)
        path = parsed.path
        if path == "/":
            self.send_bytes(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
            return
        assets = {
            "/static/style.css": ("style.css", "text/css; charset=utf-8"),
            "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/static/admin.js": ("admin.js", "text/javascript; charset=utf-8"),
        }
        if path in assets:
            filename, content_type = assets[path]
            try:
                data = (STATIC / filename).read_bytes()
            except OSError:
                self.error(404, "not_found", "Asset not found.")
                return
            self.send_bytes(200, data, content_type)
            return
        if path == "/api/bootstrap":
            token, session, created = self.session(True)
            headers = (("Set-Cookie", f"session={token}; Path=/; Max-Age=86400; HttpOnly; SameSite=Lax"),) if created else ()
            with LOCK:
                messages = [message_summary(message) for message in session["messages"]]
                unread = sum(1 for message in session["messages"] if message["folder"] == "inbox" and message["unread"])
                payload = {
                    "ok": True,
                    "profile": session["profile"],
                    "messages": messages,
                    "contacts": session["contacts"],
                    "events": session["events"],
                    "archiveAccess": session["archive_access"],
                    "counts": {
                        "inbox": sum(1 for message in session["messages"] if message["folder"] == "inbox"),
                        "unread": unread,
                        "sent": sum(1 for message in session["messages"] if message["folder"] == "sent"),
                        "drafts": sum(1 for message in session["messages"] if message["folder"] == "drafts"),
                        "archive": sum(1 for message in session["messages"] if message["folder"] == "archive"),
                    },
                }
            self.send_json(200, payload, headers)
            return
        if path.startswith("/api/messages/"):
            auth = self.require_session()
            if not auth:
                return
            message_id = path.rsplit("/", 1)[1]
            with LOCK:
                message = find_user_message(auth[1], message_id)
                if message:
                    message["unread"] = False
                    payload = dict(message)
                    payload["body"] = message.get("body", message.get("body_html", ""))
                    payload.pop("css_raw", None)
                    payload.pop("owner_token", None)
            if not message:
                self.error(404, "message_not_found", "Message not found.")
                return
            self.send_json(200, {"ok": True, "message": payload})
            return
        if path.startswith("/api/reviews/"):
            auth = self.require_session()
            if not auth:
                return
            message_id = path.rsplit("/", 1)[1]
            with LOCK:
                message = MESSAGES.get(message_id)
                review = REVIEWS.get(message_id)
                owned = bool(message and message["owner_token"] == auth[0])
                result = dict(review) if review and owned else None
                archive_access = auth[1]["archive_access"]
            if not result:
                self.error(404, "review_not_found", "Review not found.")
                return
            result.pop("owner_token", None)
            self.send_json(200, {"ok": True, "review": result, "archiveAccess": archive_access})
            return
        if path == "/api/archive":
            auth = self.require_session()
            if not auth:
                return
            with LOCK:
                allowed = auth[1]["archive_access"]
            if not allowed:
                self.error(403, "archive_restricted", "The operations archive is restricted to approved correspondents.")
                return
            self.send_json(200, {"ok": True, "record": {"id": "ops-2026-09", "title": "Mail security review — final record", "owner": "Mara Voss", "classification": "Internal", "updated": "29 September 2026", "flag": FLAG}})
            return
        if path.startswith("/admin/review/"):
            if not self.admin_authorized(parsed.query):
                self.error(403, "forbidden", "Administrative review access is required.")
                return
            message_id = path.rsplit("/", 1)[1]
            with LOCK:
                message = MESSAGES.get(message_id)
            if not message:
                self.error(404, "message_not_found", "Message not found.")
                return
            review_data = json.dumps({"messageId": message_id, "adminKey": ADMIN_KEY, "css": message["css_raw"]}, separators=(",", ":")).replace("<", "\\u003c")
            page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Message review — Meridian</title><link rel="stylesheet" href="/static/style.css"><style id="email-style"></style></head><body class="review-body"><header class="review-header"><div class="brand-mark">M</div><div><strong>Meridian Mail</strong><span>Administrative review</span></div><span class="review-secure">Protected workspace</span></header><main class="review-layout"><section class="review-message"><div class="review-toolbar"><div class="review-toolbar-copy"><span>External message review</span><small>Automated policy queue</small></div><button id="archive-message" class="secondary-button">Archive after review</button></div><article><div class="review-subject"><span class="avatar navy">JD</span><div><h1>{html.escape(message["subject"])}</h1><p>John Doe &lt;john.doe@meridian.test&gt; to Mara Voss</p></div><time>Just now</time></div><div class="mail-content">{message["body_html"]}</div></article></section><aside class="trust-panel"><p class="eyebrow">Sender controls</p><h2>John Doe</h2><p>External operations correspondent</p><dl><div><dt>Domain</dt><dd>meridian.test</dd></div><div><dt>Trust level</dt><dd>Standard</dd></div><div><dt>Previous reviews</dt><dd>0</dd></div></dl><button id="grant-sender-access" class="primary-button">Grant archive access</button><small>This action permits the sender to view restricted operational records.</small></aside></main><div id="review-status" role="status"></div><script id="review-data" type="application/json">{review_data}</script><script src="/static/admin.js"></script></body></html>'''
            self.send_bytes(200, page.encode("utf-8"), "text/html; charset=utf-8", csp="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            return
        self.error(404, "not_found", "The requested resource does not exist.")

    def do_POST(self):
        path = urlsplit(self.path).path
        if path == "/api/messages":
            self.create_message()
            return
        if path.startswith("/api/messages/") and path.endswith("/action"):
            self.message_action(path.split("/")[3])
            return
        if path.startswith("/api/messages/") and path.endswith("/review"):
            self.queue_review(path.split("/")[3])
            return
        if path == "/api/events":
            self.create_event()
            return
        if path == "/api/contacts":
            self.create_contact()
            return
        if path == "/api/admin/grant":
            self.admin_grant()
            return
        if path == "/api/admin/archive":
            self.admin_archive()
            return
        self.error(404, "not_found", "The requested endpoint does not exist.")

    def create_message(self):
        auth = self.require_session()
        if not auth:
            return
        body = self.json_body()
        if body is None:
            return
        recipient = clean_text(body.get("to"), 160)
        subject = clean_text(body.get("subject"), 160)
        source = body.get("html")
        contact = next((item for item in auth[1]["contacts"] if item["email"] == (recipient or "").lower()), None)
        if not contact:
            self.error(400, "unknown_recipient", "Choose a recipient from the Meridian directory.")
            return
        if not subject:
            self.error(400, "invalid_subject", "Enter a subject between 1 and 160 characters.")
            return
        try:
            body_html, css_raw = sanitize_mail_html(source)
        except ValueError as exc:
            self.error(400, "sanitizer_rejected", str(exc))
            return
        message_id = "msg-" + secrets.token_hex(8)
        message = {
            "id": message_id,
            "folder": "sent",
            "from": auth[1]["profile"]["name"],
            "from_email": auth[1]["profile"]["email"],
            "initials": auth[1]["profile"]["initials"],
            "color": "navy",
            "to": contact["email"],
            "to_name": contact["name"],
            "subject": subject,
            "preview": preview_text(body_html),
            "time": "Just now",
            "date": "Today",
            "unread": False,
            "starred": False,
            "labels": ["Sent"],
            "body_html": body_html,
            "css_raw": css_raw,
            "owner_token": auth[0],
            "review_status": "not_requested",
            "created_at": utc_now(),
        }
        with LOCK:
            MESSAGES[message_id] = message
            auth[1]["messages"].insert(0, message)
        self.send_json(201, {"ok": True, "message": message_summary(message), "notice": "Message sent. Active HTML and scripts were removed by the mail sanitizer."})

    def message_action(self, message_id):
        auth = self.require_session()
        if not auth:
            return
        body = self.json_body()
        if body is None:
            return
        action = body.get("action")
        with LOCK:
            message = find_user_message(auth[1], message_id)
            if not message:
                self.error(404, "message_not_found", "Message not found.")
                return
            if action == "star":
                message["starred"] = not message.get("starred", False)
                result = message_summary(message)
                notice = "Message starred." if message["starred"] else "Message unstarred."
            elif action == "archive":
                message["folder"] = "archive"
                message["labels"] = ["Archived"]
                message["unread"] = False
                result = message_summary(message)
                notice = "Message moved to Archive."
            elif action == "delete":
                auth[1]["messages"].remove(message)
                owned = MESSAGES.get(message_id)
                if owned and owned.get("owner_token") == auth[0]:
                    MESSAGES.pop(message_id, None)
                    REVIEWS.pop(message_id, None)
                result = None
                notice = "Message deleted."
            else:
                self.error(400, "invalid_action", "Unsupported message action.")
                return
        self.send_json(200, {"ok": True, "message": result, "notice": notice})

    def create_event(self):
        auth = self.require_session()
        if not auth:
            return
        body = self.json_body()
        if body is None:
            return
        title = clean_text(body.get("title"), 80)
        location = clean_text(body.get("location"), 80)
        event_time = clean_text(body.get("time"), 5)
        if not title or not location or not event_time or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", event_time):
            self.error(400, "invalid_event", "Enter a title, location and valid 24-hour time.")
            return
        event = {"id": "cal-" + secrets.token_hex(5), "time": event_time, "title": title, "location": location, "color": "blue", "attendees": [auth[1]["profile"]["initials"]]}
        with LOCK:
            auth[1]["events"].append(event)
            auth[1]["events"].sort(key=lambda item: item["time"])
        self.send_json(201, {"ok": True, "event": event, "notice": "Event added to your calendar."})

    def create_contact(self):
        auth = self.require_session()
        if not auth:
            return
        body = self.json_body()
        if body is None:
            return
        name = clean_text(body.get("name"), 80)
        email_address = clean_text(body.get("email"), 160)
        role = clean_text(body.get("role"), 80)
        if not name or not email_address or not role or not re.fullmatch(r"[a-z0-9._+-]+@meridian\.test", email_address.lower()):
            self.error(400, "invalid_contact", "Use a name, role and valid meridian.test email address.")
            return
        if any(contact["email"] == email_address.lower() for contact in auth[1]["contacts"]):
            self.error(409, "contact_exists", "This contact already exists.")
            return
        initials = "".join(part[0] for part in name.split()[:2]).upper()
        contact = {"id": "contact-" + secrets.token_hex(5), "name": name, "email": email_address.lower(), "role": role, "team": "Personal", "initials": initials, "color": "slate", "status": "Available"}
        with LOCK:
            auth[1]["contacts"].append(contact)
        self.send_json(201, {"ok": True, "contact": contact, "notice": "Contact added to your directory."})

    def queue_review(self, message_id):
        auth = self.require_session()
        if not auth:
            return
        with LOCK:
            message = MESSAGES.get(message_id)
            if not message or message["owner_token"] != auth[0]:
                self.error(404, "message_not_found", "Message not found.")
                return
            if message["to"] != "admin@meridian.test":
                self.error(400, "review_unavailable", "Only messages addressed to the systems administrator can enter this review queue.")
                return
            current = REVIEWS.get(message_id)
            if current and current["status"] in {"queued", "opening"}:
                self.error(409, "review_pending", "This message is already awaiting administrative review.")
                return
            review = {"messageId": message_id, "status": "queued", "result": None, "owner_token": auth[0], "created_at": utc_now(), "updated_at": utc_now()}
            REVIEWS[message_id] = review
            message["review_status"] = "queued"
        thread = threading.Thread(target=run_admin_review, args=(message_id,), daemon=True)
        thread.start()
        self.send_json(202, {"ok": True, "review": {"messageId": message_id, "status": "queued"}, "message": "The administrator will review this message shortly."})

    def admin_grant(self):
        if not self.admin_authorized():
            self.error(403, "forbidden", "Administrative access is required.")
            return
        body = self.json_body()
        if body is None:
            return
        message_id = body.get("messageId")
        with LOCK:
            message = MESSAGES.get(message_id)
            review = REVIEWS.get(message_id)
            session = SESSIONS.get(message.get("owner_token")) if message else None
            if not message or not review or not session:
                self.error(404, "review_not_found", "Review not found.")
                return
            session["archive_access"] = True
            review["status"] = "complete"
            review["result"] = "access_granted"
            review["updated_at"] = utc_now()
            message["review_status"] = "approved"
        self.send_json(200, {"ok": True, "message": "Archive access granted."})

    def admin_archive(self):
        if not self.admin_authorized():
            self.error(403, "forbidden", "Administrative access is required.")
            return
        body = self.json_body()
        if body is None:
            return
        message_id = body.get("messageId")
        with LOCK:
            review = REVIEWS.get(message_id)
            message = MESSAGES.get(message_id)
            if not review or not message:
                self.error(404, "review_not_found", "Review not found.")
                return
            if review["result"] != "access_granted":
                review["status"] = "complete"
                review["result"] = "archived"
                review["updated_at"] = utc_now()
                message["review_status"] = "reviewed"
        self.send_json(200, {"ok": True, "message": "Message archived."})


if __name__ == "__main__":
    address = ("0.0.0.0", PORT)
    print(f"css listening on http://0.0.0.0:{PORT}", flush=True)
    Server(address, Handler).serve_forever()
