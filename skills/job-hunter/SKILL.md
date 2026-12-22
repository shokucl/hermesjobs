---
name: job-hunter
description: >-
  Discover, deduplicate, and score job openings from public job boards and
  optional read-only IMAP alert emails against user criteria, deliver a daily
  or on-demand numbered digest, proactively trigger cv-tailor with direct PDF
  delivery whenever the user shows intent to apply, log applications, and prune
  old generated CV files automatically. Supports English and Spanish job markets.
license: MIT
compatibility: "Requires python3; pairs with cv-tailor skill for tailored PDFs"
metadata:
  version: "1.1.0"
---

# Job Hunter Skill

Automated, human-in-the-loop job discovery and application tracking for Hermes
Agent. Designed to surface high-signal roles without spamming applications or
violating job board terms of service — works both on a 24/7 server with chat
gateways (WhatsApp/Telegram/Discord) and locally on a laptop via `hermes` CLI.

## Paths & Files

Resolve `HERMES_DATA` as `$HERMES_HOME` if set, otherwise `/opt/data` (Docker)
if it exists, otherwise `$HOME/.hermes` (local native).

- **Search criteria & hard filters:**
  `$HERMES_DATA/skills/job-hunter/references/criteria.md`
- **Master CV (for match scoring):**
  `$HERMES_DATA/skills/cv-tailor/references/master-cv.md`
- **Optional IMAP alert fetcher (read-only):**
  `$HERMES_DATA/skills/job-hunter/scripts/fetch_job_alerts.py`
- **Local job detail extractor (redirects, LinkedIn guest, JSON-LD):**
  `$HERMES_DATA/skills/job-hunter/scripts/extract_job.py`
- **Generated CV cleanup script (lifecycle pruning):**
  `$HERMES_DATA/skills/cv-tailor/scripts/cleanup_cvs.py`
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

## Daily (or On-Demand) Digest Procedure

1. **Housekeeping & Optional CV Sync:**
   - Clean up temporary CV folders from previous applications so generated PDFs
     never pile up forever (uses `applications.csv` + `seen_jobs.json` plus a
     default 3-day TTL for unconfirmed drafts; honor any custom `--max-age-days`
     configured in `criteria.md`):
     ```bash
     python3 "$HERMES_DATA/skills/cv-tailor/scripts/cleanup_cvs.py"
     ```
   - If `criteria.md` specifies a Git repo for base CVs, run
     `git -C <repo_path> pull --ff-only`.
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
   - End with a short prompt: *"Reply `yes <number>` (or tell me which one
     you'll apply to) to get your tailored 1-page PDF CV right here, or `no
     <numbers>` to dismiss."*
   - If zero new relevant jobs were found, send a brief 1-line "no new matches
     today" update (or stay quiet if `criteria.md` prefers silent empty runs).

## Interactive Workflow

### When the user dismisses offers (`no <numbers>`, `descártalas`):
- Update those entries in `seen_jobs.json` to `"status": "dismissed"` (optionally
  storing the user's reason to improve future filtering).
- Confirm briefly in 1 line.

### When the user expresses OR implies intent to apply:
Trigger this flow **automatically without waiting for the user to ask for a PDF**
whenever the user:
- Replies `yes <number>` / `sí <number>` / `dale con la <number>`, OR
- Implies they plan to apply to a digest item (e.g., *"voy a postular a la 1"*,
  *"me tinca la 2"*, *"me interesa la de Metalpren"*, *"postularé a esa"*,
  *"I'll apply to #1"*, *"interested in #2"*), OR
- Shares a new job posting URL/text indicating they want to apply (e.g.,
  *"mira esta oferta, voy a postular"*, *"revisa esta para postular"*).

Steps (execute in one turn):
1. Retrieve full job details (using the `extract_job.py` cascade if only a
   summary or URL was provided).
2. **Trigger `cv-tailor` proactively:** Tailor and compile the strict 1-page
   ATS PDF (`CV_<Company>.pdf`) and `notes.md` in the job's language (ES or EN).
3. **Deliver the PDF directly in chat:** Include a standalone bare line with
   the exact absolute path (NO backticks, NO code blocks, NO quotes):

   MEDIA:/absolute/path/to/CV_<Company>.pdf

4. **Prepare concise application kit:**
   - Direct apply link (or recruiter email if listed).
   - Tailored cover note / email draft (3–5 lines).
   - Suggested answers to common screening questions + key points to highlight.
   - Real skill gaps to keep in mind.
5. **Email applications (only if posting gives an email address):**
   - Present the complete email draft + PDF filename and ask for explicit
     confirmation (`"Confirm send?"`) before sending anything.
6. **Log the application automatically:**
   - Append a row to `$HERMES_DATA/workspace/applications.csv` with headers:
     `date,company,role,portal,url,match_pct,cv_file,status,notes`
   - Store the exact `CV_<Company>.pdf` path in `cv_file` and set `status` to
     `prepared` (or `applied` if the user says they already submitted).
   - Update the job's status in `seen_jobs.json` to `"prepared"` (or
     `"applied"`), storing `cv_file`.

### When the user confirms submission (`ya postulé`, `postulado`, `applied`, `enviada`):
- Update the matching row in `$HERMES_DATA/workspace/applications.csv` to
  `status=applied` (or `postulado`) and update `seen_jobs.json` to
  `"status": "applied"`.
- Confirm in 1 line; the temporary CV folder will be pruned automatically on
  the next `cleanup_cvs.py` / cron run.
