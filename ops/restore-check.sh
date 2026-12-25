#!/usr/bin/env bash
# Smoke-test a demo backup in a new temporary database inside pilotdemo only.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
mkdir -p storage/backups
dump=$(mktemp storage/backups/demo.XXXXXXXX)
db="restore_$(openssl rand -hex 8)"
admin() { ops/dc exec -T db "$@"; }
count() { admin psql -U postgres -d "$1" -Atc 'select count(*) from tenders'; }
admin pg_dump -U postgres -d pilot -Fc > "$dump"
admin createdb -U postgres "$db"
trap 'admin dropdb -U postgres "$db"' EXIT
admin pg_restore --exit-on-error -U postgres -d "$db" < "$dump"
n=$(count "$db")
test "$n" = "$(count pilot)"
echo "Restored $n tenders from $dump"
