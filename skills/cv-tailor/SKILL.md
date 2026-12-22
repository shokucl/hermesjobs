---
name: cv-tailor
description: >-
  Tailor a master CV to a specific job posting, optimize ATS keywords without
  fabricating experience, compile a strict 1-page PDF using Typst, and deliver
  the PDF directly in chat via a bare MEDIA: line. Supports English and Spanish
  postings. Use proactively whenever the user asks for a CV OR expresses/implies
  intent to apply to a job offer (e.g. "voy a postular", "me interesa", "yes 1",
  or shares a job link to apply).
license: MIT
compatibility: "Requires Typst binary (installed via scripts/install_typst.sh)"
metadata:
  version: "1.1.0"
---

# CV Tailor Skill

Generate a clean, single-page, ATS-friendly PDF resume tailored to a specific
job offer while staying 100% faithful to the candidate's real background, and
deliver the compiled PDF directly in the chat.

## Paths & Files

Resolve `HERMES_DATA` as `$HERMES_HOME` if set, otherwise `/opt/data` (Docker)
if it exists, otherwise `$HOME/.hermes` (local native).

- **Source of truth (Master CV):**
  `$HERMES_DATA/skills/cv-tailor/references/master-cv.md`
- **Typst template:**
  `$HERMES_DATA/skills/cv-tailor/assets/template.typ`
- **Compiler & 1-page validator:**
  `$HERMES_DATA/skills/cv-tailor/scripts/build_cv.sh`
- **Lifecycle cleanup script:**
  `$HERMES_DATA/skills/cv-tailor/scripts/cleanup_cvs.py`
- **Output directory (temporary per-application artifacts):**
  `$HERMES_DATA/workspace/generated-cvs/YYYY-MM-DD_<company>_<role>/`

## Strict Rules

1. **Zero Fabrication:** Never invent companies, job titles, dates, degrees,
   metrics, certifications, or technologies that are not explicitly present in
   `master-cv.md`.
2. **Proactive Generation (Don't Wait to Be Asked):** Whenever the user implies
   they intend to apply to a job posting — even without explicitly saying
   "generate my CV" or "send the PDF" (e.g., *"voy a postular"*, *"me interesa
   esta"*, *"me tinca"*, *"postularé"*, *"I'll apply"*, *"let's go for #1"*) —
   immediately tailor, compile, and attach the 1-page PDF in the same reply.
3. **Direct Chat PDF Delivery (`MEDIA:` Directive):** Never leave the user with
   only a server path. Always include a **standalone bare line** in your final
   reply using Hermes' native media directive with the exact absolute PDF path:
   `MEDIA:<absolute_path_to_pdf>`
   - **CRITICAL:** Do NOT wrap the `MEDIA:` line in backticks, code fences,
     quotes, or markdown bullets — Hermes' messaging gateway ignores paths
     inside code formatting.
   - Chat gateways (WhatsApp, Telegram, Discord, Signal) intercept this bare
     line, strip it from the visible text, and upload the PDF as a native file
     attachment.
   - In local CLI mode, the bare line still displays the exact file path so the
     user can open it directly.
4. **Language Matching:** Write the tailored CV in the **same language** as the
   job posting (English or Spanish).
5. **Strict Orthography (Spanish):** When writing in Spanish, always use proper
   UTF-8 accents and `ñ` across headings, contact details, and bullet points
   (e.g., *Ingeniería, Análisis, Producción, Educación, Implementé, Diseñé*).
   Set `#set text(lang: "es")` in Typst (`lang: "en"` for English).
6. **Complete Contact Header:** Always keep the full contact line from
   `master-cv.md` (location, phone, email, LinkedIn, GitHub/portfolio). Include
   optional items like driver's license only when relevant to the role (e.g.,
   field/plant roles).
7. **Strict 1-Page Limit:** Never deliver a 2+ page PDF. Always validate with
   `build_cv.sh` and iterate until it exits `0` (`1 page(s)`).
8. **Honest ATS Optimization:** Mirror terminology and keywords from the job
   description *only* when they truthfully reflect experience documented in
   `master-cv.md`.
9. **Visual Density:** Keep 4–6 concise, impact-oriented bullets for the most
   recent role and 2–3 bullets for older roles so the page breathes cleanly.

## Procedure

1. **Read inputs:** Load `references/master-cv.md` and `assets/template.typ`.
   If `master-cv.md` does not exist, stop and ask the user to copy
   `master-cv.example.md` to `master-cv.md` and fill in their real background.
2. **Analyze the job posting:** Extract:
   - Role title, company name, location/modality, and posting language (ES/EN).
   - 8–12 priority keywords (tools, methodologies, domain terms, soft skills).
   - Hard requirements vs. nice-to-haves.
3. **Select & tailor content:**
   - Choose the profile summary angle that best matches the target role.
   - Select the most relevant roles, projects, and achievements from
     `master-cv.md`.
   - Rewrite bullets to emphasize relevant outcomes and matching real keywords.
   - Reorder the Skills section so the most relevant tools appear first.
4. **Write workspace artifacts:**
   - Create `$HERMES_DATA/workspace/generated-cvs/YYYY-MM-DD_<company>_<role>/`
     (slugify company and role to lowercase ASCII with hyphens).
   - Write `cv.typ` based on `assets/template.typ` (remember to escape `@` as
     `\@` in Typst strings when outside raw code).
   - Write `notes.md` containing:
     - Target job summary & link
     - Matched keywords vs. **honest gaps** (requirements absent from
       `master-cv.md`)
     - Suggested answers to likely screening questions
     - Short 3–4 line recruiter note / cover message
5. **Compile & validate 1-page fit:**
   - Run:
     ```bash
     "$HERMES_DATA/skills/cv-tailor/scripts/build_cv.sh" \
       "<output_dir>/cv.typ" \
       "<output_dir>/CV_<Company>.pdf"
     ```
   - If the script exits with code `2` (`WARNING_OVERFLOW`), tighten wording or
     trim lower-priority bullets/projects and re-run until it prints
     `PDF_OK: ... (1 page(s))`.
6. **Deliver the PDF attachment & concise summary to the user:**
   - Output the bare media line on its own line (no backticks, no quotes, no
     markdown formatting) so Hermes sends the PDF file directly into the chat:

     MEDIA:/absolute/path/to/CV_<Company>.pdf

   - Summarize in 6 lines or fewer:
     - What was prioritized/reframed compared to the master CV.
     - Covered keywords vs. **real gaps** (so the candidate knows what to
       prepare or clarify).
     - Ready-to-paste 3-line recruiter message in the posting's language.

## Artifact Lifecycle & Cleanup

Generated folders in `workspace/generated-cvs/` are **temporary** — once the
PDF has been delivered in chat and the application is logged in
`applications.csv`, the folder should not remain on disk forever.

- `job-hunter` automatically runs `cleanup_cvs.py` on every scheduled cron run:
  ```bash
  python3 "$HERMES_DATA/skills/cv-tailor/scripts/cleanup_cvs.py"
  ```
- **Default retention policy:**
  - Applications marked `applied`, `postulado`, `enviada`, `dismissed`, or
    `descartado` in `applications.csv` (or `seen_jobs.json`): deleted on the
    next cleanup/cron run.
  - Unconfirmed `prepared` (or untracked) folders: deleted automatically after
    **3 days** (`--max-age-days 3`), assuming the user already submitted or
    moved on.
  - Durable history in `applications.csv` and `seen_jobs.json` is never deleted.
