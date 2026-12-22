#!/usr/bin/env python3
"""Read-only IMAP fetcher for job-alert emails.

Pulls recent job-alert emails (LinkedIn, Indeed, Glassdoor, ChileTrabajos,
Trabajando.cl, BNE, GetOnBoard, etc.) using credentials from environment
variables or Hermes' .env file, and prints clean structured JSON to stdout.

Security note:
- Strictly READ-ONLY (uses IMAP EXAMINE / readonly=True and BODY.PEEK).
- Never modifies mail flags, never deletes messages, never sends emails.
"""

from __future__ import annotations

import argparse
import datetime as dt
import email
from email.header import decode_header
from email.utils import parsedate_to_datetime
import html
import imaplib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

DEFAULT_SENDERS = (
    "linkedin.com",
    "indeed.com",
    "glassdoor.com",
    "getonbrd.com",
    "chiletrabajos.cl",
    "trabajando.cl",
    "bne.cl",
    "laborum.cl",
    "computrabajo.com",
    "firstjob.me",
    "infojobs.net",
    "wellfound.com",
    "greenhouse.io",
    "lever.co",
    "bhp.com",
    "codelco.cl",
    "sqm.com",
    "airavirtual.com",
    "successfactors",
    "myworkdayjobs.com",
)

URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+")
TAG_RE = re.compile(r"<[^>]+>")
SCRIPT_STYLE_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
WS_RE = re.compile(r"\s+")


def load_dotenv_fallback() -> None:
    """Load JOBS_* variables from Hermes .env if not already in environment."""
    candidates: list[Path] = []
    hermes_home = os.environ.get("HERMES_HOME", "").strip()
    if hermes_home:
        candidates.append(Path(hermes_home).expanduser() / ".env")
    candidates.extend(
        [
            Path("/opt/data/.env"),
            Path.home() / ".hermes" / ".env",
            Path(".env"),
        ]
    )
    for env_path in candidates:
        if not env_path.is_file():
            continue
        try:
            for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key.startswith("JOBS_") and key not in os.environ:
                    os.environ[key] = val
        except OSError:
            continue


def safe_decode(raw: bytes, charset: str | None) -> str:
    enc = (charset or "utf-8").strip().lower()
    if not enc or enc in ("unknown-8bit", "x-unknown", "default"):
        enc = "utf-8"
    try:
        return raw.decode(enc, errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


def decode_mime_header(value: str | None) -> str:
    if not value:
        return ""
    parts = []
    for chunk, charset in decode_header(value):
        if isinstance(chunk, bytes):
            parts.append(safe_decode(chunk, charset))
        else:
            parts.append(chunk)
    return "".join(parts).strip()


def html_to_text(raw_html: str) -> str:
    cleaned = SCRIPT_STYLE_RE.sub(" ", raw_html)
    cleaned = TAG_RE.sub(" ", cleaned)
    cleaned = html.unescape(cleaned)
    return WS_RE.sub(" ", cleaned).strip()


def extract_body_and_links(msg: email.message.Message) -> tuple[str, list[str]]:
    text_chunks: list[str] = []
    html_chunks: list[str] = []

    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_disposition() == "attachment":
                continue
            ctype = part.get_content_type()
            payload = part.get_payload(decode=True)
            if not payload:
                continue
            charset = part.get_content_charset() or "utf-8"
            decoded = safe_decode(payload, charset)
            if ctype == "text/plain":
                text_chunks.append(decoded)
            elif ctype == "text/html":
                html_chunks.append(decoded)
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            decoded = safe_decode(payload, charset)
            if msg.get_content_type() == "text/html":
                html_chunks.append(decoded)
            else:
                text_chunks.append(decoded)

    raw_for_links = "\n".join(html_chunks + text_chunks)
    seen_links: set[str] = set()
    links: list[str] = []
    for url in URL_RE.findall(raw_for_links):
        clean_url = html.unescape(url).rstrip(".,;:")
        lower = clean_url.lower()
        if any(skip in lower for skip in ("unsubscribe", "privacy", "help.", "logo", ".png", ".jpg", ".gif", ".css")):
            continue
        if clean_url not in seen_links:
            seen_links.add(clean_url)
            links.append(clean_url)

    if text_chunks:
        body = WS_RE.sub(" ", "\n".join(text_chunks)).strip()
    elif html_chunks:
        body = html_to_text("\n".join(html_chunks))
    else:
        body = ""

    return body, links[:25]


def fetch_alerts(
    days: int,
    max_messages: int,
    mailbox: str,
    sender_filters: tuple[str, ...],
    max_chars: int,
) -> list[dict[str, Any]]:
    load_dotenv_fallback()

    email_addr = os.environ.get("JOBS_EMAIL", "").strip()
    app_pass = os.environ.get("JOBS_APP_PASS", "").strip()
    imap_host = os.environ.get("JOBS_IMAP_HOST", "imap.gmail.com").strip()
    imap_port = int(os.environ.get("JOBS_IMAP_PORT", "993"))

    if not email_addr or not app_pass:
        raise RuntimeError(
            "Missing JOBS_EMAIL or JOBS_APP_PASS. Set them in your environment or Hermes .env."
        )

    since_date = dt.date.today() - dt.timedelta(days=days)
    # RFC 3501 IMAP SINCE requires English month abbreviations regardless of system locale
    imap_months = (
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    )
    since_str = f"{since_date.day:02d}-{imap_months[since_date.month - 1]}-{since_date.year}"
    results: list[dict[str, Any]] = []

    with imaplib.IMAP4_SSL(imap_host, imap_port) as conn:
        conn.login(email_addr, app_pass)
        # readonly=True guarantees we never mark emails as seen or mutate the inbox
        status, _ = conn.select(mailbox, readonly=True)
        if status != "OK":
            raise RuntimeError(f"Could not open mailbox '{mailbox}' in read-only mode.")

        status, data = conn.search(None, "SINCE", since_str)
        if status != "OK" or not data or not data[0]:
            return []

        msg_ids = data[0].split()[::-1]  # newest first
        for msg_id in msg_ids:
            if len(results) >= max_messages:
                break

            status, msg_data = conn.fetch(msg_id, "(BODY.PEEK[])")
            if status != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                continue

            msg = email.message_from_bytes(msg_data[0][1])
            sender = decode_mime_header(msg.get("From"))
            subject = decode_mime_header(msg.get("Subject"))

            if sender_filters:
                haystack = f"{sender} {subject}".lower()
                if not any(f in haystack for f in sender_filters):
                    continue

            date_raw = msg.get("Date", "")
            try:
                date_iso = parsedate_to_datetime(date_raw).isoformat()
            except (TypeError, ValueError):
                date_iso = date_raw

            body, links = extract_body_and_links(msg)
            results.append(
                {
                    "id": msg_id.decode("ascii", errors="ignore"),
                    "date": date_iso,
                    "from": sender,
                    "subject": subject,
                    "snippet": body[:max_chars],
                    "links": links,
                }
            )

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only IMAP job alert fetcher")
    parser.add_argument("--days", type=int, default=2, help="Look back N days (default: 2)")
    parser.add_argument("--max", type=int, default=25, dest="max_messages", help="Max alert emails (default: 25)")
    parser.add_argument("--mailbox", default="INBOX", help="IMAP mailbox/label (default: INBOX)")
    parser.add_argument(
        "--all-senders",
        action="store_true",
        help="Do not filter by known job-board domains (useful with a dedicated Jobs label)",
    )
    parser.add_argument("--max-chars", type=int, default=2500, help="Max body characters per email")
    args = parser.parse_args()

    filters: tuple[str, ...] = () if args.all_senders else DEFAULT_SENDERS
    try:
        alerts = fetch_alerts(
            days=args.days,
            max_messages=args.max_messages,
            mailbox=args.mailbox,
            sender_filters=filters,
            max_chars=args.max_chars,
        )
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1

    print(json.dumps({"ok": True, "count": len(alerts), "alerts": alerts}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
