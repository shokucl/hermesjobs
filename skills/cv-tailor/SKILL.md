---
name: cv-tailor
description: >-
  Tailor a master CV to a specific job posting, optimize ATS keywords without
  fabricating experience, and compile a strict 1-page PDF using Typst. Supports
  English and Spanish postings. Use when the user asks to adapt, tailor, or
  generate a CV/resume for a job offer.
license: MIT
compatibility: "Requires Typst binary (installed via scripts/install_typst.sh)"
metadata:
  version: "1.0.0"
---

# CV Tailor Skill

Generate a clean, single-page, ATS-friendly PDF resume tailored to a specific
job offer while staying 100% faithful to the candidate's real background.

## Paths & Files

Resolve `HERMES_DATA` as `/opt/data` (Docker) if it exists, otherwise
`$HOME/.hermes`.

- **Source of truth (Master CV):**
  `$HERMES_DATA/skills/cv-tailor/references/master-cv.md`
- **Typst template:**
  `$HERMES_DATA/skills/cv-tailor/assets/template.typ`
- **Compiler & 1-page validator:**
  `$HERMES_DATA/skills/cv-tailor/scripts/build_cv.sh`
- **Output directory:**
  `$HERMES_DATA/workspace/generated-cvs/YYYY-MM-DD_<company>_<role>/`

## Strict Rules

1. **Zero Fabrication:** Never invent companies, job titles, dates, degrees,
   metrics, certifications, or technologies that are not explicitly present in
   `master-cv.md`.
2. **Language Matching:** Write the tailored CV in the **same language** as the
   job posting (English or Spanish).
3. **Strict Orthography (Spanish):** When writing in Spanish, always use proper
   UTF-8 accents and `ñ` across headings, contact details, and bullet points
   (e.g., *Ingeniería, Análisis, Producción, Educación, Implementé, Diseñé*).
   Set `#set text(lang: "es")` in Typst (`lang: "en"` for English).
4. **Complete Contact Header:** Always keep the full contact line from
   `master-cv.md` (location, phone, email, LinkedIn, GitHub/portfolio). Include
   optional items like driver's license only when relevant to the role (e.g.,
   field/plant roles).
5. **Strict 1-Page Limit:** Never deliver a 2+ page PDF. Always validate with
   `build_cv.sh` and iterate until it exits `0` (`1 page(s)`).
6. **Honest ATS Optimization:** Mirror terminology and keywords from the job
   description *only* when they truthfully reflect experience documented in
   `master-cv.md`.
7. **Visual Density:** Keep 4–6 concise, impact-oriented bullets for the most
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
6. **Deliver concise summary to the user:**
   - Attach or provide the path to `CV_<Company>.pdf`.
   - Summarize in 6 lines or fewer:
     - What was prioritized/reframed compared to the master CV.
     - Covered keywords vs. **real gaps** (so the candidate knows what to
       prepare or clarify).
     - Ready-to-paste 3-line recruiter message in the posting's language.
