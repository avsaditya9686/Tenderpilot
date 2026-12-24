#!/bin/sh
(
set -eu
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  --set=app_pw="$APP_PASSWORD" <<'SQL'
CREATE EXTENSION IF NOT EXISTS vector;
CREATE ROLE pilot_app LOGIN PASSWORD :'app_pw';
GRANT USAGE, CREATE ON SCHEMA public TO pilot_app;
SQL
)
