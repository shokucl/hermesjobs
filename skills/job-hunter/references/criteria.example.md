# Job Search Criteria

> Copy this file to `criteria.md` and customize it for your roles, region,
> salary expectations, and hard filters.

## Output & Digest Preferences
- Digest language: English (or Spanish — e.g., `es-CL`, `es-ES`, `en-US`)
- Minimum match score to include: `65%`
- Silent when no new matches are found: `false`
- Generated CV retention: delete `applied`/`dismissed` CV folders on next cron run; auto-prune unconfirmed `prepared` drafts after `3` days (`cleanup_cvs.py --max-age-days 3`)
- Optional Git CV repo sync before runs: none (or `/opt/data/OnlineResume`)

## Target Roles (0–3 years experience)
1. Quality Coordinator / QA-QC Specialist / Technical Documentation Analyst
   (manufacturing, metalworking, industrial operations).
2. Junior Maintenance Planner / Asset Management / Applications Engineer
   (technical support — no pure commission sales).
3. Junior Operations Analyst / Technical Data & Reporting Automation
   (Python, SQL, advanced Excel, KPIs).
4. Mechanical CAD Designer / 3D Drafter (Autodesk Inventor, AutoCAD, BOMs).

## Target Industries
Manufacturing, metalworking, industrial machinery & equipment, engineering &
projects, energy, and corporate/office support roles for mining or logistics.

## Location & Modality
- **Onsite / Hybrid:** Metro area with reasonable commute from home base.
  - Flag with `⚠️ Long commute / toll` (do **not** auto-drop) for far
    industrial zones listed here: *North Industrial Park, West Airport Zone*.
- **Remote:** Domestic or international (English or Spanish).

## Hard Filters & Exclusions
- **Schedule:** Daytime Monday–Friday only (must be compatible with evening
  university classes). Exclude rotating shifts (7x7, 14x14, 4x4), night shifts,
  and mandatory relocation.
- **Minimum Salary:** `$3,000 USD/month` (or local equivalent, e.g.
  `$1,000,000 CLP net`).
  - **Keep** postings that do not disclose salary.
  - **Drop** postings that explicitly publish a salary below this floor.
- **Posting Age:** Exclude postings older than **14 days**.
- **Other Exclusions:** Unpaid/student internships, 100% B2B commission sales,
  and roles requiring native-level languages you do not speak.

## Exceptions Section
If a role violates a soft/schedule filter (e.g., remote rotational site role)
**but** offers standout compensation (e.g., `>= 1.5x` the minimum floor) or an
exceptional career match, include it at the bottom under a separate
**Exceptions** heading instead of mixing it into the main list.

## Sources & Portals
- **Primary (Read-Only IMAP Job Alerts):** Email alerts forwarded from LinkedIn,
  Indeed, Glassdoor, or local boards (e.g., ChileTrabajos, Trabajando.cl, BNE,
  GetOnBoard) read via `fetch_job_alerts.py`.
- **Secondary (Public Web Search):** Public job board searches matching the
  target roles above.
