"""Scan stdin in a disposable container with no network or host mounts."""

import subprocess
from threading import BoundedSemaphore
from fastapi import HTTPException

SLOT = BoundedSemaphore(1)


def scan_pdf(data):
    if not SLOT.acquire(timeout=3):
        raise HTTPException(503, "PDF scanner busy. Retry shortly.")
    try:
        result = subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--pull=never",
                "--platform",
                "linux/amd64",
                "--network",
                "none",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges",
                "--memory=2g",
                "--pids-limit=64",
                "-i",
                "--entrypoint",
                "clamscan",
                "clamav/clamav:stable",
                "--no-summary",
                "--alert-exceeds-max=yes",
                "-",
            ],
            input=data,
            capture_output=True,
            timeout=120,
        )
        if result.returncode == 1:
            raise HTTPException(422, "PDF rejected by malware scanner")
        if result.returncode or not result.stdout.strip().endswith(b": OK"):
            raise HTTPException(503, "PDF scan incomplete. Contact the operator.")
    except (OSError, subprocess.SubprocessError) as exc:
        raise HTTPException(
            503, "PDF scanner unavailable. Contact the operator."
        ) from exc
    finally:
        SLOT.release()
