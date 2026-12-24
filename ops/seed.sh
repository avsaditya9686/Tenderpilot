#!/usr/bin/env bash
export DEMO_PORT=${DEMO_PORT:-$(sed -n "s/^DEMO_PORT=//p" ops/.env 2>/dev/null || true)}
set -eu
curl -fsS http://127.0.0.1:${DEMO_PORT:-8000}/tenders -H 'Content-Type: application/json' \
  -d '{"notice_id":"DEMO-001","title":"Cloud hosting for schools","country":"Germany","contracting_authority":"Example City","description":"Synthetic IT tender for a classroom demonstration."}'
echo
