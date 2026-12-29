#!/usr/bin/env bash
# Only a disposable Compose project is touched. No Railway account required.
set -euo pipefail
cd "$(dirname "$0")/.."
export TEST_DB_PASSWORD="$(openssl rand -hex 24)"
project="pilotcheck-$(openssl rand -hex 8)"
compose() {
  docker compose --project-name "$project" --env-file /dev/null -f ops/railway-test.yml "$@"
}
cleanup() {
  if [[ $? != 0 ]]; then compose logs --tail 40 || true; fi
  compose down --volumes --rmi local
}
trap cleanup EXIT
compose up --build --wait --wait-timeout 180
compose exec -T db psql -U postgres -d demo -Atc "SELECT extname FROM pg_extension WHERE extname='vector'" | grep -qx vector
base="http://$(compose port web 8080)"
python tests/railway_smoke.py "$base"
