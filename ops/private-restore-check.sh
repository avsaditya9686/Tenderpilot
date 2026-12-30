#!/usr/bin/env bash
# Run while uploads and sync are idle. Only the randomly named copy is migrated.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
source ops/private.env
admin() { docker compose --env-file ops/private.env -f ops/private.yml exec -T db "$@"; }
mkdir -p storage/backups
archive=$(mktemp -d storage/backups/private.XXXXXXXX)
name="rehearsal_$(openssl rand -hex 8)"
admin pg_dump --exclude-table-data=public.logins -U postgres -d pilot -Fc > "$archive/pilot.dump"
mkdir "$archive/files"
if [[ -d storage/private ]]; then cp -R storage/private/. "$archive/files/"; fi
admin createdb -U postgres "$name"
trap 'admin dropdb -U postgres "$name"' EXIT
admin pg_restore -U postgres --exit-on-error -d "$name" < "$archive/pilot.dump"
counts() { admin psql -U postgres -At -d "$1" -c 'select (select count(*) from tenders),(select count(*) from documents),(select count(*) from document_chunks),(select count(*) from analysis_runs)'; }
expected=$(counts pilot)
test "$expected" = "$(counts "$name")"
export DATABASE_URL="postgresql+psycopg://pilot_app:$APP_PASSWORD@127.0.0.1:55439/$name"
export PYTHON_DOTENV_DISABLED=1
export PATH="$PWD/.workspace/bin:$PATH"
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
python -m alembic current
touch "$archive/.verified"
echo "Verified $archive. Tenders|documents|chunks|runs $expected"
