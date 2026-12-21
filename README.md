# HermesJobs

A **human-in-the-loop job search & ATS CV-tailoring skill pack** for [Hermes Agent](https://github.com/NousResearch/hermes-agent).

It combines two modular Agent Skills (`job-hunter` and `cv-tailor`) plus a zero-dependency **Typst** PDF build pipeline so your Hermes Agent can:

1. **Discover & filter job openings** daily via read-only IMAP job alerts (LinkedIn, Indeed, local job boards — no brittle scraping blocks) and public web search.
2. **Deduplicate & score** every opening against your real Master CV and hard filters (schedule, salary floor, commute warnings, exclusions, and an *Exceptions* tier).
3. **Deliver a clean numbered digest** to WhatsApp, Telegram, or Discord with a simple `"yes N" / "no N"` workflow.
4. **Tailor and compile a strict 1-page ATS PDF resume** in English or Spanish using Typst — **without inventing a single skill or metric** — along with an honest gap analysis and recruiter note.

---

## Why Human-in-the-Loop?

Auto-apply bots get accounts banned, break on CAPTCHAs, and spam recruiters with hallucinated resumes. **HermesJobs** automates the tedious 90% (filtering, deduplicating, keyword alignment, PDF typesetting, application tracking) while keeping **you** in control of every submission:

- **Zero fabrication:** `cv-tailor` selects and reframes *only* facts documented in your `master-cv.md` and explicitly lists missing requirements as **honest gaps**.
- **Strict 1-page enforcement:** `build_cv.sh` compiles with Typst and validates the exact page count via lightweight 36-PPI rasterization (no `pdfinfo` or TeX Live required). If a draft overflows to 2 pages, it exits with code `2` (`WARNING_OVERFLOW`) so Hermes trims and recompiles automatically.
- **Read-only email alerts:** `fetch_job_alerts.py` connects with `IMAP readonly=True` + `BODY.PEEK[]` using dedicated `JOBS_*` env vars — it never alters your inbox and avoids enabling Hermes' auto-reply Email Gateway on personal mail.
- **Bilingual (EN / ES):** Matches the language of each job posting and enforces strict UTF-8 Spanish orthography (accents & `ñ`).

---

## Architecture

```mermaid
flowchart LR
    A["Job Board Email Alerts<br/>(LinkedIn, Indeed, local boards)"] -->|"Read-only IMAP<br/>(fetch_job_alerts.py)"| B["Hermes Agent<br/>(job-hunter skill)"]
    C["Public Job Searches"] --> B
    D["criteria.md + master-cv.md"] --> B
    B -->|"Deduplicate<br/>(seen_jobs.json)"| E["Morning Digest<br/>(WhatsApp / Telegram / Discord)"]
    E -->|"Reply: no 3"| F["Mark dismissed<br/>(seen_jobs.json)"]
    E -->|"Reply: yes 1"| G["cv-tailor skill"]
    G -->|"cv.typ + build_cv.sh<br/>(Typst 1-page check)"| H["CV_Company.pdf<br/>+ notes.md<br/>+ Recruiter Note"]
    H --> I["applications.csv"]
```

---

## Repository Structure

```text
hermesjobs/
├── skills/
│   ├── job-hunter/
│   │   ├── SKILL.md                        # Daily digest, scoring & yes/no workflow
│   │   ├── references/
│   │   │   └── criteria.example.md         # Copy to criteria.md (gitignored)
│   │   └── scripts/
│   │       ├── fetch_job_alerts.py         # Stdlib-only, read-only IMAP alert fetcher
│   │       └── extract_job.py              # Stdlib-only redirect, LinkedIn guest & JSON-LD extractor
│   └── cv-tailor/
│       ├── SKILL.md                        # Zero-fabrication & 1-page tailoring rules
│       ├── assets/
│       │   └── template.typ                # Clean Harvard/ATS Typst template (EN/ES)
│       ├── references/
│       │   └── master-cv.example.md        # Copy to master-cv.md (gitignored)
│       └── scripts/
│           └── build_cv.sh                 # Typst compiler + 1-page overflow validator
├── scripts/
│   ├── install_skills.sh                   # Installs both skills (Docker or native)
│   └── install_typst.sh                    # Installs static Typst binary (x86_64/arm64)
├── docker/
│   └── docker-compose.example.yml          # Persistent /opt/data setup (incl. Fedora SELinux)
├── prompts/
│   └── setup-cron.md                       # Ready-to-paste EN/ES chat prompts for Hermes
├── examples/
│   ├── sample-digest.md                    # Sample daily digest + "yes/no" interaction
│   └── sample-notes.md                     # Sample honest gap analysis & recruiter note
├── setup.sh                                # One-command interactive installer
├── .env.example                            # Read-only IMAP env vars template
├── .gitignore                              # Protects personal CVs, criteria, logs & PDFs
└── LICENSE
```

---

## Quickstart

### Prerequisites
- A running [Hermes Agent](https://github.com/NousResearch/hermes-agent) instance (Docker or native Linux) connected to your preferred chat gateway (WhatsApp, Telegram, Discord, or CLI).
  - *Don't have Hermes running yet?* See [`docker/docker-compose.example.yml`](docker/docker-compose.example.yml) for a ready-to-use 24/7 Docker Compose setup (including Fedora SELinux `:Z` and multi-user isolation).
- `python3` and `curl` available in the Hermes runtime.

### Fast Path — 1-Command Interactive Setup

```bash
git clone https://github.com/shokucl/hermesjobs.git
cd hermesjobs
./setup.sh
```

`setup.sh` detects Docker or native installs, installs both skills (`job-hunter` + `cv-tailor`), installs the static Typst binary permanently, verifies 1-page PDF compilation, and optionally writes `JOBS_EMAIL` / `JOBS_APP_PASS` with `chmod 600`.

### Manual Setup (Docker or Native)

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

**Native Linux (`~/.hermes`):**
```bash
./scripts/install_skills.sh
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

### 3. Register the Cron Job from Chat
Open [`prompts/setup-cron.md`](prompts/setup-cron.md) and paste the English or Spanish prompt into your Hermes chat (WhatsApp, Telegram, or Discord).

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
- **Fedora / SELinux & container UID permissions:** Hermes Docker images restrict `/opt/data` bind mounts to an internal UID (e.g., `10000:10000`, `drwx------`). Use `setup.sh` / `docker exec` rather than editing files directly on the host, and keep `:Z` on the volume mount in Compose.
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
