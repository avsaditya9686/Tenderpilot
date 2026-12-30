"""Run during a maintenance window before the private API and worker start."""

import argparse
import os
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select
from backend.database import SessionLocal
from backend.retention import purge
from backend.models import Document
from backend.workspace_models import Run
from backend.identity import Identity


def expire_cases(days, apply=False):
    if days < 1:
        raise ValueError("Expected a positive retention period")
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    with SessionLocal() as db:
        keys = db.execute(select(Run.org, Run.tender_id).distinct()).all()
    for org, tid in keys:
        with SessionLocal.begin() as db:
            db.info["identity"] = Identity("operator", "ADMIN", org)
            runs = db.scalars(
                select(Run)
                .filter_by(tender_id=tid)
                .order_by(Run.id.desc())
                .with_for_update()
            ).all()
            if (
                not runs
                or runs[0].status != "closed"
                or any(r.status == "queued" for r in runs)
            ):
                continue
            decision = runs[0].decision or {}
            if decision.get("outcome") not in ("bid", "no-bid") or not decision.get(
                "time"
            ):
                continue
            if datetime.fromisoformat(decision["time"]) >= cutoff:
                continue
            if db.scalar(
                select(Document.id)
                .filter_by(tender_id=tid)
                .where(Document.created_at >= cutoff)
            ):
                continue
            print("Expired case", org, tid, purge(db, org, tid, apply))


def expire_archives(root, days, apply=False):
    if days < 1 or root.is_symlink():
        raise ValueError("Invalid backup policy")
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).timestamp()
    archives = []
    for path in root.glob("private.*"):
        if not re.fullmatch(r"private\.[a-zA-Z0-9]{8}", path.name) or path.is_symlink():
            continue
        marker = path / ".verified"
        if (
            marker.is_file()
            and not marker.is_symlink()
            and (path / "pilot.dump").is_file()
            and (path / "files").is_dir()
        ):
            archives.append((marker.stat().st_mtime, path))
    for stamp, path in sorted(archives)[:-1]:
        if stamp < cutoff:
            print("Expired archive", path)
            if apply:
                shutil.rmtree(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    cases = int(os.getenv("PILOT_CASE_DAYS", "0"))
    backups = int(os.getenv("PILOT_BACKUP_DAYS", "0"))
    if min(cases, backups) < 0:
        parser.error("Negative retention period")
    print(
        "Apply" if args.apply else "Preview",
        "case days",
        cases,
        "archive days",
        backups,
        "(0 disables)",
    )
    if cases:
        expire_cases(cases, args.apply)
    if backups:
        expire_archives(Path("storage/backups"), backups, args.apply)
