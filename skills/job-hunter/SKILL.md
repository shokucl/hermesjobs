---
name: job-hunter
description: >-
  Discover, deduplicate, and score job openings from public job boards and
  optional read-only IMAP alert emails against user criteria, deliver a daily
  numbered digest, and run a human-in-the-loop yes/no workflow that triggers
  cv-tailor and logs applications. Supports English and Spanish job markets.
license: MIT
compatibility: "Requires python3; pairs with cv-tailor skill for tailored PDFs"
metadata:
  version: "1.0.0"
---

# Job Hunter Skill

Automated, human-in-the-loop job discovery and application tracking for Hermes
Agent. Designed to surface high-signal roles without spamming applications or
violating job board terms of service.

## Paths & Files

Resolve `HERMES_DATA` as `/opt/data` (Docker) if it exists, otherwise
`$HOME/.hermes`.

- **Search criteria & hard filters:**
  `$HERMES_DATA/skills/job-hunter/references/criteria.md`
- **Master CV (for match scoring):**
  `$HERMES_DATA/skills/cv-tailor/references/master-cv.md`
- **Optional IMAP alert fetcher (read-only):**
  `$HERMES_DATA/skills/job-hunter/scripts/fetch_job_alerts.py`
- **Local job detail extractor (redirects, LinkedIn guest, JSON-LD):**
  `$HERMES_DATA/skills/job-hunter/scripts/extract_job.py`
- **Deduplication ledger:**
  `$HERMES_DATA/workspace/seen_jobs.json`
- **Application tracker:**
  `$HERMES_DATA/workspace/applications.csv`

## Strict Guardrails

1. **Human-in-the-Loop Only:** Never auto-submit web forms, bypass CAPTCHAs,
   or use automated browser bots against authenticated portals (e.g., LinkedIn
   Easy Apply or government portals).
2. **Read-Only Email by Default:** Use `JOBS_EMAIL` and `JOBS_APP_PASS` solely
   to read incoming job-alert emails via IMAP. Never send an email without
   explicit user confirmation of the exact recipient, subject, body, and PDF
   attachment.
3. **Zero Duplicates:** Always record every sent or dismissed job URL/ID in
   `seen_jobs.json` so the user never sees the same opening twice.
4. **Respect Hard Filters:** Strictly enforce schedule, salary floor (keep
   openings that omit salary, drop any explicitly below floor), max posting age,
   and exclusions defined in `criteria.md`. Surface standout roles that break a
   soft constraint in a separate **Exceptions** section rather than mixing them
   into the main list.

## Daily Digest Procedure

1. **Optional CV Sync:** If `criteria.md` specifies a Git repo for base CVs,
   run `git -C <repo_path> pull --ff-only` first.
2. **Load Context:** Read `criteria.md`, `master-cv.md`, and `seen_jobs.json`
   (create `seen_jobs.json` as `{"seen": {}}` if missing).
3. **Collect Candidates:**
   - **Source A (Recommended — zero blocks):** If `JOBS_EMAIL` and
     `JOBS_APP_PASS` are configured in `.env`, run:
     ```bash
     python3 "$HERMES_DATA/skills/job-hunter/scripts/fetch_job_alerts.py" --days 2
     ```
     Extract job titles, companies, locations, and direct links from the alert
     emails (LinkedIn alerts, Indeed, GetOnBoard, ChileTrabajos, BNE,
     Trabajando.cl, etc.).
   - **Source B (Public web search):** Supplement with public searches across
     the portals listed in `criteria.md`. Avoid meta-aggregators with heavy
     redirect chains (e.g., Jooble) as primary sources.
   - **Cascade detail extraction (for full description, posting date & redirect resolution):**
     1. Run `python3 "$HERMES_DATA/skills/job-hunter/scripts/extract_job.py" "<url>"`
        first — resolves tracking redirects (e.g., `/go/v1/...`), fetches
        LinkedIn's lightweight guest endpoint for numeric job IDs, and parses
        schema.org `JobPosting` JSON-LD without browser overhead.
     2. Only if `extract_job.py` returns `"needs_browser": true` or `ok: false`,
        call `web_extract` (requires `web.extract_backend` set to `tavily`,
        `firecrawl`, `exa`, or `parallel` — not `ddgs`) on `canonical_url`.
     3. Only if both return empty/incomplete content (JS-only SPAs), fall back
        to `browser_exec`.
4. **Filter & Score:**
   - Discard any URL already present in `seen_jobs.json`.
   - Apply all hard filters and exclusions from `criteria.md`.
   - Flag soft warnings (e.g., long commute / toll highway) with `⚠️` instead
     of dropping immediately.
   - Score each surviving job (`0–100%`) against `master-cv.md` and `criteria.md`.
   - Keep only relevant matches (default threshold: `>= 65%`, or the threshold
     configured in `criteria.md`).
5. **Save State & Deliver Digest:**
   - Record all sent offers in `seen_jobs.json` with status `"sent"`, date,
     company, role, and URL.
   - Send a numbered digest (`1, 2, 3...`) in the user's preferred language
     containing for each item:
     - **Role & Company**
     - **Location / Modality** (with `⚠️` warning if applicable)
     - **Salary** (if listed) & **Source portal**
     - **Match %** + 1 concise line explaining *why* it fits
     - **Direct link**
   - Put any exceptional out-of-criteria roles in a separate **Exceptions**
     section at the bottom.
   - End with a short prompt: *"Reply `yes <number>` to tailor your CV & prep
     the application, or `no <numbers>` to dismiss."*
   - If zero new relevant jobs were found, send a brief 1-line "no new matches
     today" update (or stay quiet if `criteria.md` prefers silent empty runs).

## Interactive "Yes / No" Workflow

### When the user replies `no <numbers>` (or `descártalas`):
- Update those entries in `seen_jobs.json` to `"status": "dismissed"` (optionally
  storing the user's reason to improve future filtering).
- Confirm briefly in 1 line.

### When the user replies `yes <number>` (or `sí <number>`):
1. Retrieve the job details (fetch the full posting text if only a summary was
   stored).
2. **Trigger `cv-tailor`:** Generate the tailored 1-page ATS PDF (`CV_<Company>.pdf`)
   and `notes.md` in the job's language (ES or EN).
3. **Prepare application kit:**
   - Direct apply link (or recruiter email if listed).
   - Tailored cover note / email draft (3–5 lines).
   - Suggested answers to common screening questions + key points to highlight.
   - Real skill gaps to keep in mind.
4. **Email applications (only if posting gives an email address):**
   - Present the complete email draft + PDF filename and ask for explicit
     confirmation (`"Confirm send?"`) before sending anything.
5. **Log the application:**
   - Append a row to `$HERMES_DATA/workspace/applications.csv` with headers:
     `date,company,role,portal,url,match_pct,cv_file,status,notes`
   - Update the job's status in `seen_jobs.json` to `"applied"` (or
     `"prepared"` until the user confirms submission).
