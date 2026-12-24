#!/usr/bin/env bash
export DEMO_PORT=${DEMO_PORT:-$(sed -n "s/^DEMO_PORT=//p" ops/.env 2>/dev/null || true)}
set -euo pipefail
test -s ops/api.lock && test -s frontend/package-lock.json || { echo 'Run bash ops/lock.sh first'; exit 1; }
test -f ops/.env || bash ops/configure.sh
docker build -f ops/Dockerfile -t pilot:local .
bash ops/dc up -d --wait --wait-timeout 150
{ cat checks/test_demo.py; echo 'test_tender_roundtrip()'; } | bash ops/dc exec -T api python -
echo "Smoke test passed. Open http://127.0.0.1:${DEMO_PORT:-8000}/ui/"
