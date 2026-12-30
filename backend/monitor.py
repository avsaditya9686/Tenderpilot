"""Operator-only aggregate health checks. Never print tender or account data."""

import json, os, subprocess, sys, time
from datetime import datetime, timezone
import httpx
from sqlalchemy import select, func
from backend.database import SessionLocal
from backend.workspace_models import Run


def queue(db, now):
    count, oldest = db.execute(
        select(func.count(), func.min(Run.created_at)).where(Run.status == "queued")
    ).one()
    failed = db.scalar(
        select(func.count()).select_from(Run).where(Run.status == "failed")
    )
    age = (
        max(
            0,
            int(
                (
                    now - oldest.replace(tzinfo=timezone.utc)
                    if oldest.tzinfo is None
                    else now - oldest
                ).total_seconds()
            ),
        )
        if oldest
        else 0
    )
    return dict(queued=count, oldest_seconds=age, failed=failed)


def check():
    alerts = []
    data = {}
    with httpx.Client(timeout=4, trust_env=False) as client:
        endpoints = {
            "desk": "http://127.0.0.1:8010/health",
            "vectors": os.environ["QDRANT_URL"] + "/readyz",
        }
        if os.getenv("PILOT_ASSESSMENT_MODEL"):
            endpoints["model"] = "http://127.0.0.1:11434/api/tags"
        for key, url in endpoints.items():
            start = time.monotonic()
            try:
                response = client.get(url).raise_for_status()
                if key == "model" and os.environ["PILOT_ASSESSMENT_MODEL"] not in [
                    m["name"] for m in response.json()["models"]
                ]:
                    alerts.append("model_missing")
                data[key + "_ms"] = round(1000 * (time.monotonic() - start))
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                alerts.append(key + "_unavailable")
    try:
        with SessionLocal() as db:
            data.update(queue(db, datetime.now(timezone.utc)))
        if data["failed"]:
            alerts.append("failed_reports")
        if data["oldest_seconds"] >= int(os.getenv("PILOT_QUEUE_WARN_SECONDS", "900")):
            alerts.append("old_queue")
    except Exception:
        alerts.append("database_or_queue_check_failed")
    try:
        subprocess.run(
            ["docker", "image", "inspect", "clamav/clamav:stable"],
            capture_output=True,
            timeout=5,
            check=True,
        )
    except (subprocess.SubprocessError, OSError):
        alerts.append("scanner_image_unavailable")
    return {**data, "alerts": alerts}


if __name__ == "__main__":
    while True:
        report = check()
        print(
            json.dumps(report),
            file=sys.stderr if report["alerts"] else sys.stdout,
            flush=True,
        )
        if "--watch" not in sys.argv:
            sys.exit(int(bool(report["alerts"])))
        time.sleep(60)
