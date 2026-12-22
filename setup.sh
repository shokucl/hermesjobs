#!/usr/bin/env bash
# Interactive one-command installer for HermesJobs.
# Supports:
#   1) Existing Docker container (personal server / 24/7 chat gateway)
#   2) Local machine — Native CLI (Linux / macOS / WSL2 — no server needed)
#   3) Local machine — Local Docker Desktop (macOS / Windows / Linux — no server needed)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=========================================="
echo "  HermesJobs — Guided Setup"
echo "=========================================="
echo ""
echo "How do you want to run HermesJobs?"
echo "  1) Existing Docker container (personal server / 24/7 gateway)"
echo "  2) Local machine — Native install (~/.hermes — Linux / macOS / WSL2, no server needed)"
echo "  3) Local machine — Local Docker (Docker Desktop / Colima, no server needed)"
read -rp "Choose [1/2/3] (default 1): " MODE
MODE="${MODE:-1}"

if [ "$MODE" = "1" ]; then
  if ! command -v docker >/dev/null 2>&1; then
    echo "ERROR: docker not found in PATH." >&2
    exit 1
  fi

  echo ""
  echo "Running Docker containers:"
  docker ps --format "  - {{.Names}} ({{.Image}})"
  echo ""
  read -rp "Enter your Hermes container name: " CONTAINER
  if [ -z "$CONTAINER" ]; then
    echo "ERROR: container name cannot be empty." >&2
    exit 1
  fi

  echo ""
  echo "[1/4] Installing job-hunter & cv-tailor skills into '$CONTAINER'..."
  "$REPO_ROOT/scripts/install_skills.sh" --docker "$CONTAINER"

  echo ""
  echo "[2/4] Installing persistent Typst binary into /opt/data/.local/bin/typst..."
  docker exec -i "$CONTAINER" bash < "$REPO_ROOT/scripts/install_typst.sh"

  echo ""
  echo "[3/4] Running 1-page PDF self-test..."
  docker exec "$CONTAINER" /opt/data/skills/cv-tailor/scripts/build_cv.sh \
    /opt/data/skills/cv-tailor/assets/template.typ /tmp/test-cv.pdf
  docker exec "$CONTAINER" rm -f /tmp/test-cv.pdf

  echo ""
  echo "[4/4] Optional: Configure read-only IMAP job alerts (LinkedIn, Indeed, etc.)"
  read -rp "Configure JOBS_EMAIL & JOBS_APP_PASS now? [y/N]: " CFG_IMAP
  if [[ "${CFG_IMAP:-n}" =~ ^[Yy]$ ]]; then
    read -rp "Job alerts email (e.g. alerts@gmail.com): " JOBS_EMAIL
    read -rsp "16-char Gmail App Password (no spaces): " JOBS_APP_PASS
    echo ""
    JOBS_APP_PASS="${JOBS_APP_PASS// /}"
    docker exec -e "J_EMAIL=$JOBS_EMAIL" -e "J_PASS=$JOBS_APP_PASS" "$CONTAINER" sh -c '
      umask 077
      touch /opt/data/.env
      tmp="/opt/data/.env.tmp.$$"
      grep -vE "^(JOBS_EMAIL|JOBS_APP_PASS)=" /opt/data/.env > "$tmp" || true
      printf "JOBS_EMAIL=%s\nJOBS_APP_PASS=%s\n" "$J_EMAIL" "$J_PASS" >> "$tmp"
      mv "$tmp" /opt/data/.env
      chmod 600 /opt/data/.env
      if id hermes >/dev/null 2>&1 && [ "$(id -u)" -eq 0 ]; then
        chown hermes:hermes /opt/data/.env
      fi
    '
    echo "Saved JOBS_EMAIL & JOBS_APP_PASS to /opt/data/.env (mode 600)."
    read -rp "Restart container '$CONTAINER' now to load .env? [Y/n]: " DO_RESTART
    if [[ ! "${DO_RESTART:-y}" =~ ^[Nn]$ ]]; then
      docker restart "$CONTAINER" >/dev/null
      echo "Restarted '$CONTAINER'."
    fi
  fi

  echo ""
  echo "=========================================="
  echo "  Setup complete! Remaining manual steps:"
  echo "=========================================="
  echo "  1. Edit your Master CV inside the container:"
  echo "     /opt/data/skills/cv-tailor/references/master-cv.md"
  echo "  2. Edit your job search filters:"
  echo "     /opt/data/skills/job-hunter/references/criteria.md"
  echo "     (Tip: you can also send your CV directly to Hermes in chat and ask"
  echo "      it to populate master-cv.md and criteria.md for you!)"
  echo "  3. Paste a prompt from prompts/setup-cron.md into your Hermes chat."

elif [ "$MODE" = "2" ]; then
  BASE="${HERMES_HOME:-$HOME/.hermes}"

  echo ""
  echo "[1/4] Installing job-hunter & cv-tailor skills into '$BASE'..."
  "$REPO_ROOT/scripts/install_skills.sh" --local

  echo ""
  echo "[2/4] Installing Typst binary (Linux / macOS / WSL2)..."
  "$REPO_ROOT/scripts/install_typst.sh"

  echo ""
  echo "[3/4] Running 1-page PDF self-test..."
  "$BASE/skills/cv-tailor/scripts/build_cv.sh" \
    "$BASE/skills/cv-tailor/assets/template.typ" /tmp/test-cv.pdf
  rm -f /tmp/test-cv.pdf

  echo ""
  echo "[4/4] Optional: Configure read-only IMAP job alerts"
  read -rp "Configure JOBS_EMAIL & JOBS_APP_PASS now? [y/N]: " CFG_IMAP
  if [[ "${CFG_IMAP:-n}" =~ ^[Yy]$ ]]; then
    read -rp "Job alerts email: " JOBS_EMAIL
    read -rsp "16-char Gmail App Password (no spaces): " JOBS_APP_PASS
    echo ""
    JOBS_APP_PASS="${JOBS_APP_PASS// /}"
    (
      umask 077
      touch "$BASE/.env"
      tmp="$BASE/.env.tmp.$$"
      grep -vE "^(JOBS_EMAIL|JOBS_APP_PASS)=" "$BASE/.env" > "$tmp" || true
      printf "JOBS_EMAIL=%s\nJOBS_APP_PASS=%s\n" "$JOBS_EMAIL" "$JOBS_APP_PASS" >> "$tmp"
      mv "$tmp" "$BASE/.env"
      chmod 600 "$BASE/.env"
    )
    echo "Saved JOBS_EMAIL & JOBS_APP_PASS to $BASE/.env (mode 600)."
  fi

  echo ""
  echo "=========================================="
  echo "  Local setup complete! Next steps:"
  echo "=========================================="
  if ! command -v hermes >/dev/null 2>&1; then
    echo "  0. Install Hermes Agent CLI if not installed yet:"
    echo "     https://github.com/NousResearch/hermes-agent"
  fi
  echo "  1. Fill in: $BASE/skills/cv-tailor/references/master-cv.md"
  echo "  2. Fill in: $BASE/skills/job-hunter/references/criteria.md"
  echo "  3. Launch Hermes locally in your terminal (hermes) and paste an"
  echo "     on-demand prompt from prompts/setup-cron.md (no 24/7 server needed!)."

elif [ "$MODE" = "3" ]; then
  if ! command -v docker >/dev/null 2>&1; then
    echo "ERROR: docker not found in PATH." >&2
    exit 1
  fi

  DATA_DIR="$REPO_ROOT/docker/data"
  mkdir -p "$DATA_DIR"

  echo ""
  echo "[1/3] Installing skills & Typst into local Docker volume ($DATA_DIR)..."
  docker run --rm \
    -e HERMES_HOME=/opt/data \
    -v "$DATA_DIR:/opt/data" \
    -v "$REPO_ROOT:/src:ro" \
    --entrypoint bash \
    nousresearch/hermes-agent:latest -c '
      set -euo pipefail
      mkdir -p /opt/data/skills/cv-tailor/references \
               /opt/data/skills/cv-tailor/assets \
               /opt/data/skills/cv-tailor/scripts \
               /opt/data/skills/job-hunter/references \
               /opt/data/skills/job-hunter/scripts \
               /opt/data/workspace/generated-cvs
      cp /src/skills/cv-tailor/SKILL.md /opt/data/skills/cv-tailor/SKILL.md
      cp /src/skills/cv-tailor/assets/template.typ /opt/data/skills/cv-tailor/assets/template.typ
      cp /src/skills/cv-tailor/scripts/build_cv.sh /opt/data/skills/cv-tailor/scripts/build_cv.sh
      cp /src/skills/cv-tailor/scripts/cleanup_cvs.py /opt/data/skills/cv-tailor/scripts/cleanup_cvs.py
      cp /src/skills/cv-tailor/references/master-cv.example.md /opt/data/skills/cv-tailor/references/master-cv.example.md
      cp /src/skills/job-hunter/SKILL.md /opt/data/skills/job-hunter/SKILL.md
      cp /src/skills/job-hunter/scripts/fetch_job_alerts.py /opt/data/skills/job-hunter/scripts/fetch_job_alerts.py
      cp /src/skills/job-hunter/scripts/extract_job.py /opt/data/skills/job-hunter/scripts/extract_job.py
      cp /src/skills/job-hunter/references/criteria.example.md /opt/data/skills/job-hunter/references/criteria.example.md
      chmod +x /opt/data/skills/cv-tailor/scripts/build_cv.sh \
               /opt/data/skills/cv-tailor/scripts/cleanup_cvs.py \
               /opt/data/skills/job-hunter/scripts/fetch_job_alerts.py \
               /opt/data/skills/job-hunter/scripts/extract_job.py
      [ -f /opt/data/skills/cv-tailor/references/master-cv.md ] || \
        cp /opt/data/skills/cv-tailor/references/master-cv.example.md /opt/data/skills/cv-tailor/references/master-cv.md
      [ -f /opt/data/skills/job-hunter/references/criteria.md ] || \
        cp /opt/data/skills/job-hunter/references/criteria.example.md /opt/data/skills/job-hunter/references/criteria.md
      bash /src/scripts/install_typst.sh
      /opt/data/skills/cv-tailor/scripts/build_cv.sh \
        /opt/data/skills/cv-tailor/assets/template.typ /tmp/test-cv.pdf
      rm -f /tmp/test-cv.pdf
      if id hermes >/dev/null 2>&1 && [ "$(id -u)" -eq 0 ]; then
        chown -R hermes:hermes /opt/data/skills/cv-tailor /opt/data/skills/job-hunter /opt/data/workspace/generated-cvs
      fi
    '

  echo ""
  echo "[2/3] Optional: Configure read-only IMAP job alerts"
  read -rp "Configure JOBS_EMAIL & JOBS_APP_PASS now? [y/N]: " CFG_IMAP
  if [[ "${CFG_IMAP:-n}" =~ ^[Yy]$ ]]; then
    read -rp "Job alerts email: " JOBS_EMAIL
    read -rsp "16-char Gmail App Password (no spaces): " JOBS_APP_PASS
    echo ""
    JOBS_APP_PASS="${JOBS_APP_PASS// /}"
    docker run --rm \
      -e "J_EMAIL=$JOBS_EMAIL" \
      -e "J_PASS=$JOBS_APP_PASS" \
      -v "$DATA_DIR:/opt/data" \
      --entrypoint sh \
      nousresearch/hermes-agent:latest -c '
        umask 077
        touch /opt/data/.env
        tmp="/opt/data/.env.tmp.$$"
        grep -vE "^(JOBS_EMAIL|JOBS_APP_PASS)=" /opt/data/.env > "$tmp" || true
        printf "JOBS_EMAIL=%s\nJOBS_APP_PASS=%s\n" "$J_EMAIL" "$J_PASS" >> "$tmp"
        mv "$tmp" /opt/data/.env
        chmod 600 /opt/data/.env
        if id hermes >/dev/null 2>&1 && [ "$(id -u)" -eq 0 ]; then
          chown hermes:hermes /opt/data/.env
        fi
      '
    echo "Saved JOBS_EMAIL & JOBS_APP_PASS to $DATA_DIR/.env (mode 600)."
  fi

  echo ""
  echo "[3/3] Checking Hermes first-time configuration..."
  echo ""
  echo "=========================================="
  echo "  Local Docker setup complete! Next steps:"
  echo "=========================================="
  echo "  1. First time only — configure your LLM provider/API key:"
  echo "     docker compose -f docker/docker-compose.local.yml run --rm hermes-cli setup"
  echo "  2. Edit your Master CV & search filters:"
  echo "     docker/data/skills/cv-tailor/references/master-cv.md"
  echo "     docker/data/skills/job-hunter/references/criteria.md"
  echo "  3. Start an interactive local session anytime (no 24/7 server needed):"
  echo "     docker compose -f docker/docker-compose.local.yml run --rm hermes-cli"
  echo "  4. Generated PDFs will be saved right in: docker/data/workspace/generated-cvs/"
else
  echo "Invalid choice: $MODE" >&2
  exit 1
fi
