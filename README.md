# HermesJobs

A **human-in-the-loop job search & ATS CV-tailoring skill pack** for [Hermes Agent](https://github.com/NousResearch/hermes-agent).

It combines two modular Agent Skills (`job-hunter` and `cv-tailor`) plus a zero-dependency **Typst** PDF build pipeline so your Hermes Agent can:

1. **Discover & filter job openings** daily (or on-demand locally) via read-only IMAP job alerts (LinkedIn, Indeed, local job boards — no brittle scraping blocks) and public web search.
2. **Deduplicate & score** every opening against your real Master CV and hard filters (schedule, salary floor, commute warnings, exclusions, and an *Exceptions* tier).
3. **Deliver a clean numbered digest** to WhatsApp, Telegram, Discord, or your local terminal CLI with a natural `"yes N" / "I'll apply to #N" / "no N"` workflow.
4. **Proactively tailor, compile & attach a strict 1-page ATS PDF resume** in English or Spanish using Typst — **without inventing a single skill or metric** — delivering the PDF file directly in chat (`MEDIA:`) whenever you show intent to apply, and automatically pruning old temporary CV folders on the next cron run.

---

## Why Human-in-the-Loop?

Auto-apply bots get accounts banned, break on CAPTCHAs, and spam recruiters with hallucinated resumes. **HermesJobs** automates the tedious 90% (filtering, deduplicating, keyword alignment, PDF typesetting, application tracking, artifact cleanup) while keeping **you** in control of every submission:

- **Zero fabrication:** `cv-tailor` selects and reframes *only* facts documented in your `master-cv.md` and explicitly lists missing requirements as **honest gaps**.
- **Proactive in-chat PDF delivery:** Whenever you imply you plan to apply (e.g., *"voy a postular a la 1"*, *"I'll apply to #2"*, or pasting a job link to apply), Hermes compiles the 1-page PDF and delivers it directly as a chat attachment via a bare `MEDIA:` directive — no need to ask twice or fetch files off a server.
- **Automatic artifact cleanup:** `cleanup_cvs.py` runs at the start of every `job-hunter` cron cycle to delete temporary generated CV folders once marked `applied`/`postulado`/`dismissed` (and auto-prunes unconfirmed drafts after 3 days), keeping `applications.csv` intact as permanent history.
- **Strict 1-page enforcement:** `build_cv.sh` compiles with Typst and validates the exact page count via lightweight 36-PPI rasterization (no `pdfinfo` or TeX Live required). If a draft overflows to 2 pages, it exits with code `2` (`WARNING_OVERFLOW`) so Hermes trims and recompiles automatically.
- **Works locally OR on a 24/7 server:** Run on-demand right on your laptop (Linux, macOS, Windows/WSL2, or Docker Desktop) with zero server required — or deploy 24/7 with WhatsApp/Telegram/Discord crons.
- **Read-only email alerts:** `fetch_job_alerts.py` connects with `IMAP readonly=True` + `BODY.PEEK[]` using dedicated `JOBS_*` env vars — it never alters your inbox and avoids enabling Hermes' auto-reply Email Gateway on personal mail.
- **Bilingual (EN / ES):** Matches the language of each job posting and enforces strict UTF-8 Spanish orthography (accents & `ñ`).

---

## Architecture

```mermaid
flowchart LR
    A["Job Board Email Alerts<br/>(LinkedIn, Indeed, local boards)"] -->|"Read-only IMAP<br/>(fetch_job_alerts.py)"| B["Hermes Agent<br/>(job-hunter skill)"]
    C["Public Job Searches"] --> B
    D["criteria.md + master-cv.md"] --> B
    B -->|"Deduplicate<br/>(seen_jobs.json)"| E["Digest<br/>(WhatsApp / Telegram / Discord / Local CLI)"]
    E -->|"Reply: no 3"| F["Mark dismissed<br/>(seen_jobs.json)"]
    E -->|"Reply: yes 1 / I'll apply to #1"| G["cv-tailor skill"]
    G -->|"cv.typ + build_cv.sh<br/>(Typst 1-page check)"| H["CV_Company.pdf attached in chat<br/>(MEDIA:) + Recruiter Note"]
    H --> I["applications.csv"]
    I -->|"Next cron / cleanup_cvs.py<br/>(applied or >3d TTL)"| J["Prune temp CV folder<br/>(keep CSV history)"]
```

---

## Repository Structure

```text
hermesjobs/
├── skills/
│   ├── job-hunter/
│   │   ├── SKILL.md                        # Digest, scoring, proactive intent & cleanup trigger
│   │   ├── references/
│   │   │   └── criteria.example.md         # Copy to criteria.md (gitignored)
│   │   └── scripts/
│   │       ├── fetch_job_alerts.py         # Stdlib-only, read-only IMAP alert fetcher
│   │       └── extract_job.py              # Stdlib-only redirect, LinkedIn guest & JSON-LD extractor
│   └── cv-tailor/
│       ├── SKILL.md                        # Zero-fabrication, 1-page tailoring & MEDIA: PDF delivery
│       ├── assets/
│       │   └── template.typ                # Clean Harvard/ATS Typst template (EN/ES)
│       ├── references/
│       │   └── master-cv.example.md        # Copy to master-cv.md (gitignored)
│       └── scripts/
│           ├── build_cv.sh                 # Typst compiler + 1-page overflow validator
│           └── cleanup_cvs.py              # Auto-prunes applied/dismissed & expired CV folders
├── scripts/
│   ├── install_skills.sh                   # Installs both skills (local native or Docker)
│   └── install_typst.sh                    # Installs static Typst binary (Linux & macOS, x86_64/arm64)
├── docker/
│   ├── docker-compose.example.yml          # 24/7 personal server setup (incl. Fedora SELinux)
│   └── docker-compose.local.yml            # Local laptop/desktop Docker setup (no server needed)
├── prompts/
│   └── setup-cron.md                       # Ready-to-paste EN/ES chat & local CLI prompts
├── examples/
│   ├── sample-digest.md                    # Sample digest + proactive PDF delivery flow
│   └── sample-notes.md                     # Sample honest gap analysis & recruiter note
├── setup.sh                                # One-command interactive installer (Server or Local)
├── .env.example                            # Read-only IMAP env vars template
├── .gitignore                              # Protects personal CVs, criteria, logs & PDFs
└── LICENSE
```

---

## Quickstart

### Choose Your Mode: Local Laptop vs. 24/7 Personal Server

| Mode | Best For | Requirements |
|---|---|---|
| **Local Native CLI** (`./setup.sh` -> Option 2) | Running on your own laptop/desktop on demand (no server or WhatsApp needed) | Linux, macOS, or Windows (WSL2) + `hermes` CLI + `python3` + `curl` |
| **Local Docker** (`./setup.sh` -> Option 3) | Zero local dependency install on macOS, Windows, or Linux (no server needed) | Docker Desktop / Colima / Docker Engine + `docker/docker-compose.local.yml` |
| **24/7 Personal Server / VPS** (`./setup.sh` -> Option 1) | Automated weekday morning digests & in-chat PDFs on WhatsApp / Telegram / Discord | Existing Hermes Agent container (`docker/docker-compose.example.yml`) |

### Fast Path — 1-Command Interactive Setup

```bash
git clone https://github.com/shokucl/hermesjobs.git
cd hermesjobs
./setup.sh
```

`setup.sh` lets you choose between **existing server Docker container**, **local native CLI (Linux/macOS/WSL2)**, or **local Docker Desktop (no server)** — installing both skills (`job-hunter` + `cv-tailor`), Typst, verifying 1-page PDF compilation, and optionally writing `JOBS_EMAIL` / `JOBS_APP_PASS` with `chmod 600`.

### Option A: Local Mode (No Personal Server Required)

If you do not have a 24/7 server, you can run HermesJobs directly on your laptop whenever you want to review job openings or tailor a CV:

**1. With Local Docker (macOS / Windows / Linux):**
```bash
./setup.sh   # Choose option 3 (Local Docker)

# First time only — configure your LLM provider & API key:
docker compose -f docker/docker-compose.local.yml run --rm hermes-cli setup

# Run an interactive local session anytime:
docker compose -f docker/docker-compose.local.yml run --rm hermes-cli
```
Your generated 1-page PDFs are saved locally in `docker/data/workspace/generated-cvs/`.
*(Optional: if you also want WhatsApp/Telegram/Discord while your laptop is awake, start the gateway profile with `docker compose -f docker/docker-compose.local.yml --profile gateway up -d`.)*

**2. Native Local Install (Linux / macOS / WSL2):**
```bash
./setup.sh   # Choose option 2 (Local Native)
hermes       # Launch Hermes CLI and paste an on-demand prompt from prompts/setup-cron.md
```

### Option B: Manual Setup (24/7 Docker Server or Native)

<details>
<summary>Show manual step-by-step commands</summary>

**Docker (container named `hermes`, persistent `/opt/data`):**
```bash
./scripts/install_skills.sh --docker hermes
docker exec -i hermes bash < scripts/install_typst.sh
docker exec hermes /opt/data/skills/cv-tailor/scripts/build_cv.sh \
  /opt/data/skills/cv-tailor/assets/template.typ /tmp/test-cv.pdf
docker exec hermes rm -f /tmp/test-cv.pdf
```

**Native Local (`~/.hermes` or `$HERMES_HOME`):**
```bash
./scripts/install_skills.sh --local
./scripts/install_typst.sh
~/.hermes/skills/cv-tailor/scripts/build_cv.sh \
  ~/.hermes/skills/cv-tailor/assets/template.typ /tmp/test-cv.pdf
rm -f /tmp/test-cv.pdf
```

</details>

---

## Configuration

### 1. Fill in Your Master CV & Search Criteria
Edit the two starter files created by `install_skills.sh`:
- `skills/cv-tailor/references/master-cv.md` — Put **everything** you've done (all roles, metrics, projects, tools, languages) even if it spans 2–3 pages. This is the single source of truth Hermes selects from.
- `skills/job-hunter/references/criteria.md` — Set your target roles, salary floor, commute warnings (`⚠️`), schedule constraints, exceptions, and preferred digest language.

> **Tip:** Both `master-cv.md` and `criteria.md` are listed in `.gitignore` so your personal data never accidentally lands in Git.

### 2. Optional: Connect Read-Only IMAP Job Alerts
Job boards like LinkedIn frequently throttle direct scraping. The most reliable workaround is to create email job alerts on your target portals (ideally pointing to a dedicated Gmail inbox or label) and let `fetch_job_alerts.py` read them via IMAP:

1. Generate a 16-character Gmail **App Password** (no spaces).
2. Add `JOBS_EMAIL` and `JOBS_APP_PASS` to your Hermes `.env` (`/opt/data/.env` in Docker, or `~/.hermes/.env` natively — see [`.env.example`](.env.example)).
3. Restart Hermes and test read-only fetching:
   ```bash
   docker exec hermes python3 /opt/data/skills/job-hunter/scripts/fetch_job_alerts.py --days 2
   ```

> **Security Warning:** Do **not** configure `EMAIL_ADDRESS` / `EMAIL_PASSWORD` in Hermes' interactive Email Gateway for a personal inbox — that adapter treats inbound emails as chat messages and sends automated SMTP replies. Keep job-alert reading isolated to `JOBS_EMAIL` / `JOBS_APP_PASS`.

### 3. Run On-Demand (Local) or Register the Cron Job (Server)
Open [`prompts/setup-cron.md`](prompts/setup-cron.md) and paste:
- **Section 1** into WhatsApp / Telegram / Discord to schedule a weekday morning cron job, OR
- **Section 2** into your local `hermes` CLI session to run on demand without a server.

---

## Operational Notes (Docker, Fedora, Chat Gateways & LLMs)

### Recommended LLM Providers for Hermes
Hermes Agent sends **11k–18k tokens** of system prompts and tool schemas on every turn, so not every free-tier API works cleanly:

| Provider | Works well with HermesJobs? | Notes |
|---|---|---|
| **NVIDIA NIM** (`build.nvidia.com`) | **Yes (Free, no card)** | Native in `hermes model`. `nvidia/nemotron-3.5-super-vl-120b-a12b` supports tool calling, images/PDFs, and 1M context (~40 RPM free tier). |
| **DeepSeek** (`platform.deepseek.com`) | **Yes (Best low-cost stability)** | ~$2 USD prepaid lasts months for personal use, great tool calling, no tight free-tier caps. |
| **OpenRouter (`$0` balance)** | Limited | Capped at 50 free-model requests/day — multi-step agent turns exhaust it quickly unless you load $10 USD (unlocks 1,000/day on `:free`). |
| **Groq (Free tier)** | **Not recommended** | Free tier caps at ~8,000 TPM, causing immediate `HTTP 413 Request too large` errors on Hermes' base tool payload. |

### Docker, Fedora & Gateway Tips
- **Native PDF attachments in WhatsApp / Telegram / Discord:** `cv-tailor` emits a bare `MEDIA:/abs/path/CV_Company.pdf` line (outside backticks/code fences) so Hermes' gateway uploads the PDF as a native chat attachment. Keep your `nousresearch/hermes-agent:latest` image updated (`docker compose pull && docker compose up -d`) so WhatsApp's Baileys `/send-media` document handler is active.
- **Automatic CV cleanup:** `job-hunter` runs `cleanup_cvs.py` before each digest to delete temporary folders for applications marked `applied`/`postulado`/`dismissed` (and unconfirmed drafts older than 3 days). You can preview or tune it anytime:
  ```bash
  python3 skills/cv-tailor/scripts/cleanup_cvs.py --dry-run --max-age-days 3
  ```
- **Fedora / SELinux & container UID permissions:** Hermes Docker images restrict `/opt/data` bind mounts to an internal UID (e.g., `10000:10000`, `drwx------`). Use `setup.sh` / `docker exec` rather than editing files directly on the host, and keep `:Z` on the volume mount in Compose (`docker-compose.example.yml`). For macOS/Windows Docker Desktop, use `docker-compose.local.yml` (which omits `:Z`).
- **Persistent Typst binary:** Installing Typst to `/opt/data/.local/bin/typst` ensures it survives `docker compose pull` image upgrades without a custom `Dockerfile`.
- **WhatsApp over SSH:** Always configure an **allowlist** restricted to your own phone number (and self-chat mode if using your personal WhatsApp) so nobody else can run terminal tools on your container. If the terminal QR code wraps on SSH, zoom out briefly (`Ctrl + -`) before scanning.
- **Optional Git CV Sync:** If you maintain your base CVs in a Git repo (e.g., `OnlineResume`), clone it inside `/opt/data/` via `docker exec` (with `chown -R hermes:hermes /opt/data/OnlineResume` so `git pull` can write `.git/FETCH_HEAD`) and set its path in `criteria.md` so `job-hunter` runs `git pull --ff-only` automatically before each digest.
- **Web Extraction & Provider Fallbacks:** DuckDuckGo (`ddgs`) is search-only and cannot power `web_extract`. Split your backends in `/opt/data/config.yaml` (`web.search_backend: ddgs` + `web.extract_backend: tavily` or `firecrawl`), keep `extract_job.py` as the fast zero-credit first step for job URLs, and configure a backup LLM chain (`hermes fallback add`) so transient provider 503/overload errors never stall daily digests.

---

## Examples

- Daily digest & `"yes/no"` chat flow: [`examples/sample-digest.md`](examples/sample-digest.md)
- Honest gap analysis & recruiter note: [`examples/sample-notes.md`](examples/sample-notes.md)

---

## License

MIT — see [`LICENSE`](LICENSE).
