# Example Daily Digest & Interactive Workflow

Below is an anonymized example of how `job-hunter` and `cv-tailor` work together
inside WhatsApp, Telegram, or Discord.

---

### Morning Cron Digest (09:00 AM)

> **Hermes:**
> Good morning! Found **3 new matches** (filtered out 14 duplicates & 5 out-of-criteria postings):
>
> **1. Quality Assurance Coordinator — Apex Industrial Components**
> - Location: Austin, TX (Hybrid, 3d onsite)
> - Salary: $3,600/mo | Source: LinkedIn Alert
> - **Match: 88%** — Direct overlap with QA/QC inspections, RCA/6M, and Python KPI automation.
> - Link: `https://example.com/jobs/101`
>
> **2. Operations & Reporting Analyst (Junior) — NorthStar Energy**
> - Location: Remote (US / LATAM)
> - Salary: Not listed | Source: Indeed Alert
> - **Match: 82%** — Strong fit for Python (Pandas/OpenPyXL), SQL, and operational KPI dashboards.
> - Link: `https://example.com/jobs/204`
>
> **3. Maintenance Planner — WestGate Logistics**
> - Location: West Airport Zone (Onsite) ⚠️ *Long commute / toll*
> - Salary: $3,200/mo | Source: Public Board
> - **Match: 71%** — Good fit on preventive maintenance docs and technical manuals; asks for SAP PM (gap).
> - Link: `https://example.com/jobs/309`
>
> ---
> Reply `yes <number>` to tailor your 1-page CV & prep the application, or `no <numbers>` to dismiss.

---

### Human-in-the-Loop Reply

> **User:**
> `no 3`
> `yes 1`

> **Hermes:**
> Dismissed #3 in `seen_jobs.json`.
>
> Tailored your CV for **Apex Industrial Components — Quality Assurance Coordinator**:
> - **PDF:** `/opt/data/workspace/generated-cvs/2026-04-12_apex-industrial_qa-coordinator/CV_Apex_Industrial.pdf` *(validated: 1 page)*
> - **Prioritized:** QA/QC inspection checklists, RCA/6M/Pareto defect analysis, and the Python KPI reporting pipeline.
> - **Keywords covered:** QA/QC, CAPA, RCA, 6M, Pareto, ISO 9001, Python, KPI dashboards, ERP master data.
> - **Honest gaps (not in your master CV):** Direct experience with Minitab and IATF 16949 automotive audits — be ready to mention your Python statistical analysis as a transferable alternative.
> - **Recruiter note:**
>   *"Hi [Name], I'm applying for the Quality Assurance Coordinator role at Apex Industrial. At Acme Manufacturing I led plant QA/QC inspections, standardized CAPA workflows, and built a Python KPI reporting pipeline that cut weekly reporting time by ~70%. Attached is my tailored resume—happy to connect."*
> - Logged to `workspace/applications.csv` as `prepared`.
