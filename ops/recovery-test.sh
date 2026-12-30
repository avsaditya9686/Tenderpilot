#!/usr/bin/env bash
# Disposable PostgreSQL database. No reads or writes to live application tables.
set -euo pipefail
cd "$(dirname "$0")/.."
source ops/private.env
admin() { docker compose --env-file ops/private.env -f ops/private.yml exec -T db "$@"; }
name="worker_test_$(openssl rand -hex 8)"
admin createdb -U postgres "$name"
trap 'admin dropdb -U postgres --force "$name"' EXIT
admin psql -U postgres -d "$name" -v ON_ERROR_STOP=1 -c 'CREATE EXTENSION vector; GRANT USAGE, CREATE ON SCHEMA public TO pilot_app;'
export DATABASE_URL="postgresql+psycopg://pilot_app:$APP_PASSWORD@127.0.0.1:55439/$name"
export PYTHON_DOTENV_DISABLED=1 PYTHONPATH=. HF_HUB_OFFLINE=1 QDRANT_URL=http://127.0.0.1:6339 PILOT_COLLECTION="$name"
unset PILOT_ASSESSMENT_MODEL
.workspace/bin/python -m alembic upgrade head
.workspace/bin/python tests/recovery.py
