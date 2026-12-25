#!/usr/bin/env bash
# Run on a disposable GitHub Linux runner.
set -euo pipefail
python3 -m venv "$RUNNER_TEMP/pilot"
source "$RUNNER_TEMP/pilot/bin/activate"
pip install -q 'ruff>=0.11,<1' 'pytest>=8,<10' 'httpx>=0.28,<1'
ruff check --select E9,F63,F7,F82 backend checks ops/serve.py
bash ops/check.sh
pytest -q checks/
docker save pilot:local > "$RUNNER_TEMP/pilot.tar"
docker run --rm -v "$RUNNER_TEMP/pilot.tar:/pilot.tar:ro" aquasec/trivy:0.77.0 \
  image --input /pilot.tar --scanners vuln --severity CRITICAL --ignore-unfixed --exit-code 1
