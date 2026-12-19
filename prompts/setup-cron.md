# Chat Setup Prompts (WhatsApp / Telegram / Discord)

Once you have installed the skills (`job-hunter` and `cv-tailor`), installed
Typst, and filled in your personal `master-cv.md` and `criteria.md`, paste one
of the prompts below directly into your Hermes Agent chat.

---

## 1. Register the Daily Job-Digest Cron Job

### English
```text
Create a recurring weekday cron job at 09:00 AM (adjust to your timezone) that
runs the `job-hunter` skill and delivers the numbered job digest to this chat.

Rules:
- Always follow `$HERMES_DATA/skills/job-hunter/SKILL.md` and `references/criteria.md`.
- Score each offer against `$HERMES_DATA/skills/cv-tailor/references/master-cv.md`.
- Pull recent job alerts with `fetch_job_alerts.py --days 2` (read-only IMAP)
  and supplement with public web searches.
- Deduplicate against `workspace/seen_jobs.json` so I never see the same link twice.
- Never send emails or submit applications without my explicit confirmation.

Confirm once the cron job is created, and run one test digest right now.
```

### Español
```text
Crea un trabajo programado (cron) de lunes a viernes a las 09:00 AM (en mi zona
horaria) que ejecute la skill `job-hunter` y envíe el resumen numerado de
ofertas a este chat.

Reglas:
- Sigue siempre `$HERMES_DATA/skills/job-hunter/SKILL.md` y `references/criteria.md`.
- Calcula el % de match usando `$HERMES_DATA/skills/cv-tailor/references/master-cv.md`.
- Lee las alertas de empleo por correo usando `fetch_job_alerts.py --days 2`
  (solo lectura IMAP) y complementa con búsquedas públicas en los portales.
- Deduplica contra `workspace/seen_jobs.json` para nunca repetirme un aviso.
- Nunca envíes correos ni postulaciones sin mi confirmación explícita.

Confírmame cuando el cron quede creado y haz una primera búsqueda de prueba ahora.
```

---

## 2. Tailor a CV On-Demand (Single Job Posting)

### English
```text
Use the `cv-tailor` skill to adapt my CV to this job posting:
[paste job description or URL]
```

### Español
```text
Usa la skill `cv-tailor` para adaptar mi CV a esta oferta:
[pega el texto o link de la oferta]
```

---

## 3. Optional: Auto-Tailor Only High-Match Offers in the Cron

If you want Hermes to automatically pre-generate a tailored PDF during the
morning digest *only* for top matches (saving LLM tokens on weak leads), add
this line to your cron prompt:

```text
If an offer scores >= 80% match against master-cv.md, also run `cv-tailor`
automatically and attach the compiled 1-page PDF along with the honest gap
summary so I can review and apply right away.
```
