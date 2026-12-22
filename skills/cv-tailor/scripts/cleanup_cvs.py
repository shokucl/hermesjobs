#!/usr/bin/env python3
"""Lifecycle cleanup for generated CV artifacts in HermesJobs.

Prevents tailored CV folders (PDFs, .typ sources, notes.md) from accumulating
indefinitely on disk while keeping durable tracking logs (`applications.csv`
and `seen_jobs.json`) intact.

Deletion policy:
  1. Done applications (`applied`, `postulado`, `enviada`, `dismissed`,
     `descartado`, `rejected`, etc. in applications CSV or seen_jobs JSON):
     removed on the next cleanup/cron run (configurable via
     `--applied-grace-hours`, default: 0).
  2. Unconfirmed / stale `prepared` (or untracked) folders:
     removed once older than `--max-age-days` (default: 3 days) so forgotten
     drafts never linger forever.

Stdlib only — zero external dependencies. Safe for Docker, native Linux/macOS,
and local Windows/WSL runs.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
import unicodedata
from typing import Any

DONE_STATUSES = {
    "applied",
    "submitted",
    "postulado",
    "postulada",
    "aplicado",
    "aplicada",
    "enviada",
    "enviado",
    "enviada_no_respuesta",
    "enviado_plataforma",
    "enviada_plataforma",
    "dismissed",
    "descartado",
    "descartada",
    "rejected",
    "rechazado",
    "rechazada",
    "expired",
    "cerrada",
    "closed",
    "withdrawn",
    "interview",
    "entrevista",
    "offer",
    "oferta",
    "hired",
    "contratado",
}

DONE_STATUS_PREFIXES = (
    "applied",
    "submitted",
    "postulad",
    "aplicad",
    "enviad",
    "dismissed",
    "descartad",
    "rejected",
    "rechazad",
    "entrevista",
    "interview",
)


def is_done_status(status: str) -> bool:
    norm = normalize_text(status)
    return norm in DONE_STATUSES or any(norm.startswith(p) for p in DONE_STATUS_PREFIXES)

LEGAL_STOPWORDS = {
    "sa",
    "spa",
    "ltda",
    "srl",
    "inc",
    "llc",
    "corp",
    "co",
    "ltd",
    "gmbh",
    "chile",
    "cl",
    "group",
    "grupo",
    "holding",
    "servicios",
    "ingenieria",
    "industrial",
    "comercial",
    "the",
    "and",
    "de",
    "del",
    "la",
    "las",
    "los",
}

DATE_PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:[_\-\s]|$)")
NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def normalize_text(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value or "")
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return ascii_only.lower().strip()


def tokenize(value: str, drop_legal: bool = False) -> set[str]:
    norm = normalize_text(value)
    tokens = {t for t in NON_ALNUM_RE.split(norm) if len(t) >= 3}
    if drop_legal:
        tokens -= LEGAL_STOPWORDS
    return tokens


def parse_iso_date(raw: str) -> dt.date | None:
    cleaned = (raw or "").strip()
    if not cleaned:
        return None
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", cleaned)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def resolve_hermes_data(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser()
    env_home = os.environ.get("HERMES_HOME", "").strip()
    if env_home:
        return Path(env_home).expanduser()
    if Path("/opt/data").is_dir():
        return Path("/opt/data")
    return Path.home() / ".hermes"


def discover_cvs_dirs(data_dir: Path, explicit: list[str] | None) -> list[Path]:
    if explicit:
        return [Path(p).expanduser() for p in explicit]
    candidates = [
        data_dir / "workspace" / "generated-cvs",
        data_dir / "workspace" / "cvs-generados",
    ]
    found = [p for p in candidates if p.is_dir()]
    if not found:
        return [candidates[0]]
    return found


def discover_existing_files(candidates: list[Path], explicit: list[str] | None) -> list[Path]:
    if explicit:
        return [Path(p).expanduser() for p in explicit if Path(p).expanduser().is_file()]
    seen: set[Path] = set()
    out: list[Path] = []
    for path in candidates:
        resolved = path.resolve() if path.exists() else path
        if path.is_file() and resolved not in seen:
            seen.add(resolved)
            out.append(path)
    return out


def _pick_field(row: dict[str, str], keys: tuple[str, ...]) -> str:
    lowered = {normalize_text(k): (v or "").strip() for k, v in row.items() if k}
    for key in keys:
        if key in lowered and lowered[key]:
            return lowered[key]
    return ""


def load_application_records(csv_paths: list[Path], seen_paths: list[Path]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []

    for csv_path in csv_paths:
        try:
            with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    status = normalize_text(_pick_field(row, ("status", "estado")))
                    if not status:
                        continue
                    records.append(
                        {
                            "source": str(csv_path),
                            "date": parse_iso_date(_pick_field(row, ("date", "fecha"))),
                            "company": _pick_field(row, ("company", "empresa")),
                            "role": _pick_field(row, ("role", "cargo", "puesto", "title")),
                            "cv_file": _pick_field(
                                row, ("cv_file", "cv", "archivo_cv", "pdf", "ruta_cv")
                            ),
                            "status": status,
                        }
                    )
        except OSError:
            continue

    for seen_path in seen_paths:
        try:
            payload = json.loads(seen_path.read_text(encoding="utf-8", errors="ignore"))
        except (OSError, json.JSONDecodeError):
            continue
        seen_map = payload.get("seen", payload) if isinstance(payload, dict) else {}
        if not isinstance(seen_map, dict):
            continue
        for entry in seen_map.values():
            if not isinstance(entry, dict):
                continue
            status = normalize_text(str(entry.get("status", "")))
            if not status or status == "sent":
                # "sent" in seen_jobs.json means digest sent, not application submitted
                continue
            records.append(
                {
                    "source": str(seen_path),
                    "date": parse_iso_date(str(entry.get("date", "") or entry.get("updated_at", ""))),
                    "company": str(entry.get("company", "") or entry.get("empresa", "")),
                    "role": str(entry.get("role", "") or entry.get("cargo", "") or entry.get("title", "")),
                    "cv_file": str(entry.get("cv_file", "") or entry.get("cv_dir", "")),
                    "status": status,
                }
            )

    return records


def folder_stats(entry: Path) -> tuple[float, int, list[str]]:
    """Return (newest_mtime_epoch, total_bytes, child_filenames)."""
    if entry.is_file():
        st = entry.stat()
        return st.st_mtime, st.st_size, [entry.name]

    newest_mtime = entry.stat().st_mtime
    total_bytes = 0
    filenames: list[str] = []
    for root, _, files in os.walk(entry, followlinks=False):
        root_path = Path(root)
        for fname in files:
            fpath = root_path / fname
            if fpath.is_symlink():
                continue
            try:
                st = fpath.stat()
            except OSError:
                continue
            newest_mtime = max(newest_mtime, st.st_mtime)
            total_bytes += st.st_size
            filenames.append(fname)
    return newest_mtime, total_bytes, filenames


def match_record_for_entry(
    entry: Path,
    child_filenames: list[str],
    entry_mtime_date: dt.date,
    records: list[dict[str, Any]],
) -> dict[str, Any] | None:
    entry_name_norm = normalize_text(entry.name)
    child_norms = {normalize_text(name) for name in child_filenames}

    # 1. Exact path / folder name / PDF filename match via cv_file
    for rec in records:
        cv_file = normalize_text(rec.get("cv_file", ""))
        if not cv_file:
            continue
        cv_base = normalize_text(Path(cv_file).name)
        if entry_name_norm in cv_file or (cv_base and cv_base in child_norms):
            return rec

    # 2. Date + Company token match (supports CSVs without a cv_file column)
    m_date = DATE_PREFIX_RE.match(entry.name)
    folder_date = parse_iso_date(m_date.group(1)) if m_date else entry_mtime_date
    entry_tokens = tokenize(entry.name, drop_legal=True)
    for fname in child_filenames:
        if fname.lower().endswith(".pdf"):
            entry_tokens |= tokenize(Path(fname).stem, drop_legal=True)

    best_match: dict[str, Any] | None = None
    best_score = 0
    for rec in records:
        comp_tokens = tokenize(rec.get("company", ""), drop_legal=True)
        if not comp_tokens:
            continue
        overlap_company = comp_tokens & entry_tokens
        if not overlap_company:
            continue

        rec_date = rec.get("date")
        if rec_date and folder_date:
            delta_days = abs((rec_date - folder_date).days)
            if delta_days > 3:
                continue

        role_tokens = tokenize(rec.get("role", ""), drop_legal=True)
        overlap_role = role_tokens & entry_tokens
        score = len(overlap_company) * 10 + len(overlap_role) * 3
        if is_done_status(rec.get("status", "")):
            score += 1
        if score > best_score:
            best_score = score
            best_match = rec

    return best_match


def cleanup(
    data_dir: Path,
    cvs_dirs: list[Path],
    csv_paths: list[Path],
    seen_paths: list[Path],
    max_age_days: float,
    applied_grace_hours: float,
    dry_run: bool,
) -> dict[str, Any]:
    records = load_application_records(csv_paths, seen_paths)
    now = time.time()

    deleted: list[dict[str, Any]] = []
    kept: list[dict[str, Any]] = []
    freed_bytes = 0
    scanned_dirs: list[str] = []

    for cvs_dir in cvs_dirs:
        if not cvs_dir.is_dir():
            continue
        cvs_dir_resolved = cvs_dir.resolve()
        scanned_dirs.append(str(cvs_dir_resolved))

        for entry in sorted(cvs_dir.iterdir(), key=lambda p: p.name):
            if entry.is_symlink() or entry.name.startswith("."):
                continue
            try:
                entry_resolved = entry.resolve()
            except OSError:
                continue
            if entry_resolved.parent != cvs_dir_resolved:
                continue

            if not (entry.is_dir() or entry.suffix.lower() in (".pdf", ".typ")):
                continue

            newest_mtime, size_bytes, child_filenames = folder_stats(entry)
            age_hours = max(0.0, (now - newest_mtime) / 3600.0)
            entry_mtime_date = dt.date.fromtimestamp(newest_mtime)

            matched = match_record_for_entry(entry, child_filenames, entry_mtime_date, records)
            status = matched["status"] if matched else "untracked"

            delete_reason: str | None = None
            if is_done_status(status) and age_hours >= applied_grace_hours:
                delete_reason = f"status:{status}"
            elif max_age_days > 0 and age_hours >= max_age_days * 24.0:
                delete_reason = f"expired_ttl(>={max_age_days:g}d, status={status})"

            if delete_reason:
                if not dry_run:
                    if entry.is_dir():
                        shutil.rmtree(entry)
                    else:
                        entry.unlink()
                freed_bytes += size_bytes
                deleted.append(
                    {
                        "path": str(entry),
                        "reason": delete_reason,
                        "age_hours": round(age_hours, 2),
                        "bytes": size_bytes,
                    }
                )
            else:
                kept.append(
                    {
                        "path": str(entry),
                        "status": status,
                        "age_hours": round(age_hours, 2),
                        "bytes": size_bytes,
                    }
                )

    return {
        "ok": True,
        "dry_run": dry_run,
        "data_dir": str(data_dir),
        "scanned_dirs": scanned_dirs,
        "tracking_sources": [str(p) for p in (csv_paths + seen_paths)],
        "deleted_count": len(deleted),
        "kept_count": len(kept),
        "freed_bytes": freed_bytes,
        "deleted": deleted,
        "kept": kept,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Clean up old or already-submitted tailored CV artifacts."
    )
    parser.add_argument(
        "--data-dir",
        help="Override HERMES_DATA directory (default: $HERMES_HOME, /opt/data, or ~/.hermes)",
    )
    parser.add_argument(
        "--cvs-dir",
        action="append",
        help="Generated CVs directory to clean (repeatable; defaults to workspace/generated-cvs)",
    )
    parser.add_argument(
        "--applications",
        action="append",
        help="Path to applications.csv / postulaciones.csv (repeatable)",
    )
    parser.add_argument(
        "--seen",
        action="append",
        help="Path to seen_jobs.json / ofertas_vistas.json (repeatable)",
    )
    parser.add_argument(
        "--max-age-days",
        type=float,
        default=3.0,
        help="Delete unconfirmed/prepared CVs older than N days (default: 3; 0 disables TTL)",
    )
    parser.add_argument(
        "--applied-grace-hours",
        type=float,
        default=0.0,
        help="Minimum age in hours before deleting CVs marked applied/dismissed (default: 0)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would be deleted without removing any files",
    )
    args = parser.parse_args()

    data_dir = resolve_hermes_data(args.data_dir)
    cvs_dirs = discover_cvs_dirs(data_dir, args.cvs_dir)
    csv_paths = discover_existing_files(
        [
            data_dir / "workspace" / "applications.csv",
            data_dir / "workspace" / "postulaciones.csv",
            data_dir / "applications.csv",
            data_dir / "postulaciones.csv",
        ],
        args.applications,
    )
    seen_paths = discover_existing_files(
        [
            data_dir / "workspace" / "seen_jobs.json",
            data_dir / "workspace" / "ofertas_vistas.json",
            data_dir / "seen_jobs.json",
            data_dir / "ofertas_vistas.json",
        ],
        args.seen,
    )

    result = cleanup(
        data_dir=data_dir,
        cvs_dirs=cvs_dirs,
        csv_paths=csv_paths,
        seen_paths=seen_paths,
        max_age_days=args.max_age_days,
        applied_grace_hours=args.applied_grace_hours,
        dry_run=args.dry_run,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
