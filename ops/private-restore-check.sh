#!/usr/bin/env bash
# Run while uploads and sync are idle. Only the randomly named copy is migrated.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
source ops/private.env
admin() { docker compose --env-file ops/private.env -f ops/private.yml exec -T db "$@"; }
export PATH="$PWD/.workspace/bin:$PATH" PYTHON_DOTENV_DISABLED=1
source_db=pilot
files=storage/private
if [[ ${1:-} == --fixture ]]; then
  source_db="fixture_$(openssl rand -hex 8)"
  tmp=$(mktemp -d)
  archive="$tmp/archive"
  files="$tmp/files"
  mkdir "$files" "$archive"
  admin createdb -U postgres "$source_db"
  cleanup_fixture() {
    admin dropdb -U postgres "$source_db"
    python -c 'import shutil,sys;shutil.rmtree(sys.argv[1])' "$tmp"
  }
  trap cleanup_fixture EXIT
  admin psql -U postgres -d "$source_db" -v ON_ERROR_STOP=1 -c 'CREATE EXTENSION vector; GRANT USAGE, CREATE ON SCHEMA public TO pilot_app;'
  export DATABASE_URL="postgresql+psycopg://pilot_app:$APP_PASSWORD@127.0.0.1:55439/$source_db"
  python -m alembic upgrade head
  PYTHONPATH=. python tests/restore_fixture.py seed "$files"
else
  mkdir -p storage/backups
  archive=$(mktemp -d storage/backups/private.XXXXXXXX)
fi
name="rehearsal_$(openssl rand -hex 8)"
admin pg_dump --exclude-table-data=public.logins -U postgres -d "$source_db" -Fc > "$archive/pilot.dump"
mkdir "$archive/files"
if [[ -d "$files" ]]; then cp -R "$files/." "$archive/files/"; fi
admin createdb -U postgres "$name"
cleanup() {
  admin dropdb -U postgres "$name"
  if [[ "$source_db" != pilot ]]; then cleanup_fixture; fi
}
trap cleanup EXIT
admin pg_restore -U postgres --exit-on-error -d "$name" < "$archive/pilot.dump"
counts() { admin psql -U postgres -At -d "$1" -c 'select (select count(*) from tenders),(select count(*) from documents),(select count(*) from document_chunks),(select count(*) from analysis_runs)'; }
expected=$(counts "$source_db")
test "$expected" = "$(counts "$name")"
export DATABASE_URL="postgresql+psycopg://pilot_app:$APP_PASSWORD@127.0.0.1:55439/$name"
python -m alembic upgrade head
test "$expected" = "$(counts "$name")"
python - "$archive/files" <<'PY'
from pathlib import Path
from hashlib import sha256
import sys
from backend.database import SessionLocal
from backend.models import Document
from backend.workspace_models import DocumentOwner
from sqlalchemy import select
with SessionLocal() as db:
    for d in db.scalars(select(Document)):
        data=(Path(sys.argv[1])/(d.content_hash+".pdf")).read_bytes()
        org=db.get(DocumentOwner,d.id).org
        prefix=str(d.tender_id) if org==1 else f"{org}:{d.tender_id}"
        if sha256(f"{prefix}:".encode()+data).hexdigest()!=d.content_hash:
            raise RuntimeError(f"Backup mismatch for document {d.id}")
PY
test "$(admin psql -U postgres -At -d "$name" -c 'select count(*) from logins')" = 0
if [[ "$source_db" != pilot ]]; then
  PYTHONPATH=. python tests/restore_fixture.py verify "$archive/files"
fi
python -m alembic current
touch "$archive/.verified"
echo "Verified $archive. Tenders|documents|chunks|runs $expected"
