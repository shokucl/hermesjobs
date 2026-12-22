#!/usr/bin/env bash
# Install job-hunter and cv-tailor skills into Hermes Agent.
#
# Usage:
#   ./scripts/install_skills.sh                     # Local / Native (~/.hermes or $HERMES_HOME)
#   ./scripts/install_skills.sh --local             # Alias for local / native install
#   ./scripts/install_skills.sh --docker CONTAINER  # Docker container (/opt/data)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONTAINER=""

if [ "${1:-}" = "--docker" ]; then
  CONTAINER="${2:?Pass the Docker container name, e.g. --docker hermes}"
elif [ "${1:-}" = "--local" ] || [ -z "${1:-}" ]; then
  CONTAINER=""
else
  echo "Usage: $0 [--local | --docker CONTAINER]" >&2
  exit 1
fi

install_native() {
  local base="${HERMES_HOME:-$HOME/.hermes}"
  mkdir -p "$base/skills/cv-tailor/references" \
           "$base/skills/cv-tailor/assets" \
           "$base/skills/cv-tailor/scripts" \
           "$base/skills/job-hunter/references" \
           "$base/skills/job-hunter/scripts" \
           "$base/workspace/generated-cvs"

  cp "$REPO_ROOT/skills/cv-tailor/SKILL.md" "$base/skills/cv-tailor/SKILL.md"
  cp "$REPO_ROOT/skills/cv-tailor/assets/template.typ" "$base/skills/cv-tailor/assets/template.typ"
  cp "$REPO_ROOT/skills/cv-tailor/scripts/build_cv.sh" "$base/skills/cv-tailor/scripts/build_cv.sh"
  cp "$REPO_ROOT/skills/cv-tailor/scripts/cleanup_cvs.py" "$base/skills/cv-tailor/scripts/cleanup_cvs.py"
  cp "$REPO_ROOT/skills/cv-tailor/references/master-cv.example.md" "$base/skills/cv-tailor/references/master-cv.example.md"

  cp "$REPO_ROOT/skills/job-hunter/SKILL.md" "$base/skills/job-hunter/SKILL.md"
  cp "$REPO_ROOT/skills/job-hunter/scripts/fetch_job_alerts.py" "$base/skills/job-hunter/scripts/fetch_job_alerts.py"
  cp "$REPO_ROOT/skills/job-hunter/scripts/extract_job.py" "$base/skills/job-hunter/scripts/extract_job.py"
  cp "$REPO_ROOT/skills/job-hunter/references/criteria.example.md" "$base/skills/job-hunter/references/criteria.example.md"

  chmod +x "$base/skills/cv-tailor/scripts/build_cv.sh" \
           "$base/skills/cv-tailor/scripts/cleanup_cvs.py" \
           "$base/skills/job-hunter/scripts/fetch_job_alerts.py" \
           "$base/skills/job-hunter/scripts/extract_job.py"

  # Seed user-editable files only if they do not exist yet
  if [ ! -f "$base/skills/cv-tailor/references/master-cv.md" ]; then
    cp "$REPO_ROOT/skills/cv-tailor/references/master-cv.example.md" \
       "$base/skills/cv-tailor/references/master-cv.md"
    echo "Created starter: $base/skills/cv-tailor/references/master-cv.md"
  fi
  if [ ! -f "$base/skills/job-hunter/references/criteria.md" ]; then
    cp "$REPO_ROOT/skills/job-hunter/references/criteria.example.md" \
       "$base/skills/job-hunter/references/criteria.md"
    echo "Created starter: $base/skills/job-hunter/references/criteria.md"
  fi

  echo "Skills installed to $base/skills/"
}

install_docker() {
  local c="$1"
  docker exec "$c" mkdir -p \
    /opt/data/skills/cv-tailor/references \
    /opt/data/skills/cv-tailor/assets \
    /opt/data/skills/cv-tailor/scripts \
    /opt/data/skills/job-hunter/references \
    /opt/data/skills/job-hunter/scripts \
    /opt/data/workspace/generated-cvs

  docker cp "$REPO_ROOT/skills/cv-tailor/SKILL.md" "$c:/opt/data/skills/cv-tailor/SKILL.md"
  docker cp "$REPO_ROOT/skills/cv-tailor/assets/template.typ" "$c:/opt/data/skills/cv-tailor/assets/template.typ"
  docker cp "$REPO_ROOT/skills/cv-tailor/scripts/build_cv.sh" "$c:/opt/data/skills/cv-tailor/scripts/build_cv.sh"
  docker cp "$REPO_ROOT/skills/cv-tailor/scripts/cleanup_cvs.py" "$c:/opt/data/skills/cv-tailor/scripts/cleanup_cvs.py"
  docker cp "$REPO_ROOT/skills/cv-tailor/references/master-cv.example.md" "$c:/opt/data/skills/cv-tailor/references/master-cv.example.md"

  docker cp "$REPO_ROOT/skills/job-hunter/SKILL.md" "$c:/opt/data/skills/job-hunter/SKILL.md"
  docker cp "$REPO_ROOT/skills/job-hunter/scripts/fetch_job_alerts.py" "$c:/opt/data/skills/job-hunter/scripts/fetch_job_alerts.py"
  docker cp "$REPO_ROOT/skills/job-hunter/scripts/extract_job.py" "$c:/opt/data/skills/job-hunter/scripts/extract_job.py"
  docker cp "$REPO_ROOT/skills/job-hunter/references/criteria.example.md" "$c:/opt/data/skills/job-hunter/references/criteria.example.md"

  docker exec "$c" sh -c '
    chmod +x /opt/data/skills/cv-tailor/scripts/build_cv.sh \
             /opt/data/skills/cv-tailor/scripts/cleanup_cvs.py \
             /opt/data/skills/job-hunter/scripts/fetch_job_alerts.py \
             /opt/data/skills/job-hunter/scripts/extract_job.py
    [ -f /opt/data/skills/cv-tailor/references/master-cv.md ] || \
      cp /opt/data/skills/cv-tailor/references/master-cv.example.md /opt/data/skills/cv-tailor/references/master-cv.md
    [ -f /opt/data/skills/job-hunter/references/criteria.md ] || \
      cp /opt/data/skills/job-hunter/references/criteria.example.md /opt/data/skills/job-hunter/references/criteria.md
    if id hermes >/dev/null 2>&1 && [ "$(id -u)" -eq 0 ]; then
      chown -R hermes:hermes /opt/data/skills/cv-tailor /opt/data/skills/job-hunter /opt/data/workspace/generated-cvs
    fi
  '

  echo "Skills installed inside Docker container '$c' (/opt/data/skills/)."
  echo "Tip: Install Typst inside the container with:"
  echo "  docker exec -i $c bash < scripts/install_typst.sh"
}

if [ -n "$CONTAINER" ]; then
  install_docker "$CONTAINER"
else
  install_native
fi
