# Chat & Local CLI Prompts

Once you have installed the skills (`job-hunter` and `cv-tailor`), installed
Typst, and filled in your personal `master-cv.md` and `criteria.md`, paste one
of the prompts below directly into your Hermes Agent chat (WhatsApp, Telegram,
Discord) or local `hermes` CLI session.

---

## 1. Register the Daily Job-Digest Cron Job (24/7 Server / Chat Gateway)

### English
```text
Create a recurring weekday cron job at 09:00 AM (adjust to your timezone) that
runs the `job-hunter` skill and delivers the numbered job digest to this chat.

Rules:
- Always follow `$HERMES_DATA/skills/job-hunter/SKILL.md` and `references/criteria.md`.
- Start every run by cleaning up submitted/expired temporary CVs with
  `cleanup_cvs.py` (never delete `applications.csv`).
- Score each offer against `$HERMES_DATA/skills/cv-tailor/references/master-cv.md`.
- Pull recent job alerts with `fetch_job_alerts.py --days 2` (read-only IMAP)
  and supplement with public web searches.
- Deduplicate against `workspace/seen_jobs.json` so I never see the same link twice.
- Whenever I imply I will apply to an offer (e.g. "yes 1", "I'll apply to #2",
  or sharing a job link to apply), proactively run `cv-tailor` and attach the
  compiled 1-page PDF directly in chat using a standalone bare `MEDIA:<abs_path>` line.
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
- Al inicio de cada ejecución limpia los CVs temporales ya postulados o expirados
  ejecutando `cleanup_cvs.py` (sin borrar `applications.csv`).
- Calcula el % de match usando `$HERMES_DATA/skills/cv-tailor/references/master-cv.md`.
- Lee las alertas de empleo por correo usando `fetch_job_alerts.py --days 2`
  (solo lectura IMAP) y complementa con búsquedas públicas en los portales.
- Deduplica contra `workspace/seen_jobs.json` para nunca repetirme un aviso.
- Cada vez que insinúe que voy a postular a una oferta (ej. "sí 1", "voy a
  postular a la 2", "me interesa esta", o al compartir un link para postular),
  ejecuta `cv-tailor` de inmediato y entrégame el PDF de 1 página adjunto en el
  chat usando una línea sola `MEDIA:<ruta_absoluta>` sin backticks.
- Nunca envíes correos ni postulaciones sin mi confirmación explícita.

Confírmame cuando el cron quede creado y haz una primera búsqueda de prueba ahora.
```

---

## 2. Run On-Demand Locally (No Server / No Cron Required)

If you run HermesJobs locally on your laptop/desktop (`hermes` CLI or
`docker compose -f docker/docker-compose.local.yml run --rm hermes-cli`), just
paste this whenever you sit down to job-hunt:

### English
```text
Run the `job-hunter` skill now: clean up old generated CVs with `cleanup_cvs.py`,
check my job alerts and public boards against `criteria.md` and `master-cv.md`,
and give me today's numbered digest. Whenever I say I want to apply to one,
generate my tailored 1-page PDF automatically.
```

### Español
```text
Ejecuta la skill `job-hunter` ahora: limpia los CVs temporales antiguos con
`cleanup_cvs.py`, revisa mis alertas y portales según `criteria.md` y
`master-cv.md`, y entrégame el resumen numerado de hoy. Si te digo o insinúo
que voy a postular a alguna, genera y entrégame mi CV PDF de 1 página al tiro.
```

---

## 3. Tailor a CV On-Demand (Single Job Posting)

### English
```text
I'm going to apply to this job — review it and prepare my tailored 1-page PDF CV:
[paste job description or URL]
```

### Español
```text
Voy a postular a esta oferta — revísala y prepárame mi CV PDF de 1 página adaptado:
[pega el texto o link de la oferta]
```

---

## 4. Optional: Auto-Tailor Only High-Match Offers in the Cron

If you want Hermes to automatically pre-generate a tailored PDF during the
morning digest *only* for top matches (saving LLM tokens on weak leads), add
this line to your cron prompt:

```text
If an offer scores >= 80% match against master-cv.md, also run `cv-tailor`
automatically and attach the compiled 1-page PDF (using a bare `MEDIA:<abs_path>`
line) along with the honest gap summary so I can review and apply right away.
```
