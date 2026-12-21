#!/usr/bin/env python3
"""Zero-dependency job posting extractor for Hermes Agent.

Solves common rendering & tracking issues before falling back to paid APIs
or headless browsers:
  1. Follows HTTP & meta-refresh redirects (e.g. ChileTrabajos / Trabajando.cl /go/v1/...).
  2. Uses LinkedIn's lightweight public guest endpoint for numeric job IDs.
  3. Parses schema.org JSON-LD (@type: JobPosting) when present (exact date,
     salary, company, location, full description without brittle CSS selectors).
  4. Falls back to cleaned static HTML text, or explicitly flags
     `needs_browser: true` for JS-only SPAs (e.g. BNE, mining portals) or walls.

Stdlib only — zero pip packages, zero extra RAM/containers.
"""

from __future__ import annotations

import argparse
import gzip
import html
from html.parser import HTMLParser
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "fbclid",
    "gclid",
    "trk",
    "trkemail",
    "refid",
    "trackingid",
    "ebp",
    "midtoken",
    "midsig",
    "otpToken",
    "lipi",
    "lici",
}

JSON_LD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
META_REFRESH_RE = re.compile(
    r'<meta[^>]+http-equiv=["\']refresh["\'][^>]+content=["\'][^"\']*url=([^"\'>\s]+)',
    re.IGNORECASE,
)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
OG_TITLE_RE = re.compile(
    r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
META_DESC_RE = re.compile(
    r'<meta[^>]+(?:name=["\']description["\']|property=["\']og:description["\'])[^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
NOISE_BLOCKS_RE = re.compile(
    r"<(script|style|noscript|svg|template|iframe|nav|footer)[^>]*>.*?</\1>",
    re.IGNORECASE | re.DOTALL,
)
BLOCK_TAGS_RE = re.compile(r"</?(?:p|div|br|li|h[1-6]|tr|section|article)[^>]*>", re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
WS_INLINE_RE = re.compile(r"[ \t\r\f\v]+")
WS_LINES_RE = re.compile(r"\n{3,}")

LINKEDIN_ID_PATTERNS = (
    re.compile(r"linkedin\.com/(?:comm/)?jobs/view/(?:[^/?#]*-)?(\d{7,15})"),
    re.compile(r"[?&]currentJobId=(\d{7,15})"),
    re.compile(r"linkedin\.com/jobs-guest/jobs/api/jobPosting/(\d{7,15})"),
)

WALL_SIGNALS = (
    "just a moment",
    "enable javascript",
    "javascript is required",
    "you need to enable javascript",
    "please enable cookies",
    "verify you are human",
    "captcha",
    "access denied",
    "authwall",
    "join linkedin",
    "iniciar sesión para ver",
    "sign in to view",
)


def clean_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    query_pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=False)
    filtered = [(k, v) for k, v in query_pairs if k.lower() not in TRACKING_PARAMS]
    new_query = urllib.parse.urlencode(filtered, doseq=True)
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, new_query, ""))


def html_to_text(raw_html: str) -> str:
    if not raw_html:
        return ""
    cleaned = NOISE_BLOCKS_RE.sub(" ", raw_html)
    cleaned = BLOCK_TAGS_RE.sub("\n", cleaned)
    cleaned = TAG_RE.sub(" ", cleaned)
    cleaned = html.unescape(cleaned)
    lines = [WS_INLINE_RE.sub(" ", line).strip() for line in cleaned.splitlines()]
    text = "\n".join(line for line in lines if line)
    return WS_LINES_RE.sub("\n\n", text).strip()


def extract_linkedin_job_id(url: str) -> str | None:
    for pattern in LINKEDIN_ID_PATTERNS:
        m = pattern.search(url)
        if m:
            return m.group(1)
    return None


def http_get(url: str, timeout: int = 15) -> tuple[int, str, str, str]:
    """Fetch URL following HTTP redirects. Returns (status, final_url, content_type, body)."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-CL,es;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            final_url = resp.geturl()
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read()
            if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                raw = gzip.decompress(raw)
            charset = resp.headers.get_content_charset() or "utf-8"
            try:
                body = raw.decode(charset, errors="replace")
            except LookupError:
                body = raw.decode("utf-8", errors="replace")
            return status, final_url, content_type, body
    except urllib.error.HTTPError as exc:
        final_url = exc.geturl() if hasattr(exc, "geturl") else url
        try:
            raw = exc.read()
            if exc.headers and exc.headers.get("Content-Encoding", "").lower() == "gzip":
                raw = gzip.decompress(raw)
            body = raw.decode("utf-8", errors="replace")
        except Exception:
            body = ""
        return exc.code, final_url, "", body


def follow_meta_refresh(url: str, body: str, timeout: int) -> tuple[int, str, str, str] | None:
    m = META_REFRESH_RE.search(body[:4000])
    if not m:
        return None
    target = html.unescape(m.group(1)).strip().strip("'\"")
    next_url = urllib.parse.urljoin(url, target)
    if next_url == url:
        return None
    return http_get(next_url, timeout=timeout)


def _iter_jsonld_objects(data: Any):
    if isinstance(data, dict):
        yield data
        if "@graph" in data and isinstance(data["@graph"], list):
            for item in data["@graph"]:
                yield from _iter_jsonld_objects(item)
    elif isinstance(data, list):
        for item in data:
            yield from _iter_jsonld_objects(item)


def _format_location(loc: Any) -> str:
    if isinstance(loc, str):
        return loc.strip()
    if isinstance(loc, list):
        parts = [_format_location(x) for x in loc]
        return "; ".join(p for p in parts if p)
    if isinstance(loc, dict):
        addr = loc.get("address", loc)
        if isinstance(addr, str):
            return addr.strip()
        if isinstance(addr, dict):
            fields = [
                addr.get("addressLocality", ""),
                addr.get("addressRegion", ""),
                addr.get("addressCountry", ""),
            ]
            out = []
            for f in fields:
                if isinstance(f, dict):
                    f = f.get("name", "")
                if f and str(f).strip():
                    out.append(str(f).strip())
            return ", ".join(out)
    return ""


def _format_salary(sal: Any) -> str:
    if not sal:
        return ""
    if isinstance(sal, str):
        return sal.strip()
    if isinstance(sal, dict):
        currency = sal.get("currency", "")
        val = sal.get("value", sal)
        if isinstance(val, dict):
            min_v = val.get("minValue")
            max_v = val.get("maxValue")
            exact = val.get("value")
            unit = val.get("unitText", "")
            if min_v is not None and max_v is not None:
                return f"{currency} {min_v}-{max_v} {unit}".strip()
            if exact is not None:
                return f"{currency} {exact} {unit}".strip()
        elif val is not None:
            return f"{currency} {val}".strip()
    return ""


def parse_jsonld_job(body: str, max_chars: int) -> dict[str, Any] | None:
    for match in JSON_LD_RE.findall(body):
        raw = match.strip()
        if not raw:
            continue
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        for obj in _iter_jsonld_objects(parsed):
            jtype = obj.get("@type")
            is_job = jtype == "JobPosting" or (isinstance(jtype, list) and "JobPosting" in jtype)
            if not is_job:
                continue
            org = obj.get("hiringOrganization")
            company = org.get("name", "") if isinstance(org, dict) else str(org or "")
            loc = _format_location(obj.get("jobLocation"))
            if obj.get("jobLocationType") == "TELECOMMUTE":
                loc = f"{loc} (Remoto)".strip() if loc else "Remoto"
            desc = html_to_text(str(obj.get("description", "")))
            emp = obj.get("employmentType", "")
            if isinstance(emp, list):
                emp = ", ".join(str(x) for x in emp)
            return {
                "method": "json-ld",
                "title": html.unescape(str(obj.get("title", ""))).strip(),
                "company": html.unescape(company).strip(),
                "location": html.unescape(loc).strip(),
                "date_posted": str(obj.get("datePosted", "")).strip(),
                "valid_through": str(obj.get("validThrough", "")).strip(),
                "employment_type": str(emp).strip(),
                "salary": _format_salary(obj.get("baseSalary")),
                "description": desc[:max_chars],
            }
    return None


class _ClassTextExtractor(HTMLParser):
    """Extract full inner text of the first element whose class contains target,
    safely handling arbitrarily nested tags."""

    def __init__(self, class_fragment: str) -> None:
        super().__init__(convert_charrefs=True)
        self.target = class_fragment.lower()
        self.depth = 0
        self.done = False
        self.chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.done:
            return
        if self.depth > 0:
            if tag.lower() in ("p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr"):
                self.chunks.append("\n")
            if tag.lower() not in ("br", "hr", "img", "input", "meta", "link"):
                self.depth += 1
            return
        for k, v in attrs:
            if k.lower() == "class" and v and self.target in v.lower():
                self.depth = 1
                break

    def handle_endtag(self, tag: str) -> None:
        if self.done or self.depth == 0:
            return
        if tag.lower() not in ("br", "hr", "img", "input", "meta", "link"):
            self.depth -= 1
            if self.depth == 0:
                self.done = True

    def handle_data(self, data: str) -> None:
        if self.depth > 0:
            self.chunks.append(data)


def _extract_by_class(body: str, class_fragment: str) -> str:
    parser = _ClassTextExtractor(class_fragment)
    parser.feed(body)
    raw = "".join(parser.chunks)
    lines = [WS_INLINE_RE.sub(" ", line).strip() for line in raw.splitlines()]
    text = "\n".join(line for line in lines if line)
    return WS_LINES_RE.sub("\n\n", text).strip()


def fetch_linkedin_guest(job_id: str, timeout: int, max_chars: int) -> dict[str, Any] | None:
    guest_url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
    status, _, _, body = http_get(guest_url, timeout=timeout)
    if status != 200 or not body.strip():
        return None
    title = _extract_by_class(body, "top-card-layout__title") or _extract_by_class(body, "topcard__title")
    company = _extract_by_class(body, "topcard__org-name-link")
    location = _extract_by_class(body, "topcard__flavor--bullet")
    posted = _extract_by_class(body, "posted-time-ago__text")
    desc = (
        _extract_by_class(body, "show-more-less-html__markup")
        or _extract_by_class(body, "description__text")
        or html_to_text(body)
    )
    if not title and len(desc) < 120:
        return None
    return {
        "ok": True,
        "method": "linkedin-guest",
        "needs_browser": False,
        "job_id": job_id,
        "canonical_url": f"https://www.linkedin.com/jobs/view/{job_id}/",
        "title": title,
        "company": company,
        "location": location,
        "date_posted": posted,
        "description": desc[:max_chars],
    }


def looks_blocked_or_spa(status: int, text: str) -> tuple[bool, str]:
    if status in (401, 403, 429, 999):
        return True, f"HTTP {status}"
    if status >= 400:
        return True, f"HTTP {status}"
    lower = text.lower()
    for sig in WALL_SIGNALS:
        if sig in lower and len(text) < 1200:
            return True, f"Detected wall/JS gate ('{sig}')"
    if len(text) < 250:
        return True, "Insufficient static text (likely JS-rendered SPA)"
    return False, ""


def extract_job(url: str, timeout: int = 15, max_chars: int = 5000) -> dict[str, Any]:
    # 1. Fast path for direct LinkedIn URLs with job ID
    li_id = extract_linkedin_job_id(url)
    if li_id:
        li_result = fetch_linkedin_guest(li_id, timeout=timeout, max_chars=max_chars)
        if li_result:
            li_result["input_url"] = url
            return li_result

    # 2. Fetch page (resolves HTTP redirects like /go/v1/...)
    try:
        status, final_url, _, body = http_get(url, timeout=timeout)
    except Exception as exc:
        return {
            "ok": False,
            "input_url": url,
            "canonical_url": clean_url(url),
            "needs_browser": True,
            "reason": f"Network error: {exc}",
            "fallback_hint": "Try web_extract (Tavily) first; if empty, use browser_exec.",
        }

    # Follow meta-refresh redirect if present
    refreshed = follow_meta_refresh(final_url, body, timeout=timeout)
    if refreshed:
        status, final_url, _, body = refreshed

    canonical = clean_url(final_url)

    # Check if redirect landed on LinkedIn
    li_id_after = extract_linkedin_job_id(final_url)
    if li_id_after and li_id_after != li_id:
        li_result = fetch_linkedin_guest(li_id_after, timeout=timeout, max_chars=max_chars)
        if li_result:
            li_result["input_url"] = url
            return li_result

    # 3. Try schema.org JSON-LD JobPosting
    if status == 200 and body:
        jld = parse_jsonld_job(body, max_chars=max_chars)
        if jld and (jld.get("title") or len(jld.get("description", "")) >= 100):
            return {
                "ok": True,
                "input_url": url,
                "canonical_url": canonical,
                "needs_browser": False,
                **jld,
            }

    # 4. Fallback to cleaned static HTML
    text = html_to_text(body)
    blocked, reason = looks_blocked_or_spa(status, text)

    title = ""
    m_og = OG_TITLE_RE.search(body[:8000])
    m_t = TITLE_RE.search(body[:8000])
    if m_og:
        title = html.unescape(m_og.group(1)).strip()
    elif m_t:
        title = html_to_text(m_t.group(1))

    meta_desc = ""
    m_d = META_DESC_RE.search(body[:8000])
    if m_d:
        meta_desc = html.unescape(m_d.group(1)).strip()

    if blocked:
        return {
            "ok": False,
            "method": "static-html",
            "input_url": url,
            "canonical_url": canonical,
            "http_status": status,
            "needs_browser": True,
            "reason": reason,
            "title": title,
            "meta_description": meta_desc,
            "fallback_hint": "Try web_extract (Tavily) on canonical_url first; if still empty/JS-gated, use browser_exec.",
        }

    return {
        "ok": True,
        "method": "static-html",
        "input_url": url,
        "canonical_url": canonical,
        "needs_browser": False,
        "title": title,
        "meta_description": meta_desc,
        "description": text[:max_chars],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Zero-dependency job posting extractor")
    parser.add_argument("url", help="Job posting URL (supports redirects & LinkedIn IDs)")
    parser.add_argument("--timeout", type=int, default=15, help="HTTP timeout in seconds (default: 15)")
    parser.add_argument("--max-chars", type=int, default=5000, help="Max description characters (default: 5000)")
    args = parser.parse_args()

    result = extract_job(args.url, timeout=args.timeout, max_chars=args.max_chars)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
