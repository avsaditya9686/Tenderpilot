# TenderPilot DE

TenderPilot helps one organisation review German IT notices. An analyst attaches authorised documents and records company evidence. A reviewer records a decision on a specific version. No route submits bids.

## Use this checkout

Start Docker. Run these commands at the repository root if the services have stopped.

```bash
ops/dc up -d --wait
ops/private db
ops/start-local.sh
```

* Open [synthetic search](http://127.0.0.1:8008/ui/) and search for Cloud. This checkout uses port 8008 because port 8000 was occupied.
* Open [the private desk](http://127.0.0.1:8010/ui/). On macOS copy the analyst key without printing it by running the command below. Paste it into Workspace key.

```bash
sed -n 's/^ANALYST_TOKEN=//p' ops/private.env | tr -d '\n' | pbcopy
```

1. Expand Company profile. Save a name and comma-separated capabilities. Sync TED if the list is empty.
2. Select a notice and verify the original notice and lot dates on TED. Upload a permitted text PDF up to 12 MB and 100 pages. Download the original via the filename.
3. Search for a passage. The first semantic search loads multilingual MiniLM on CPU. Clear Semantic to use keyword search. Check page references against the original.
4. Select Assess tender. The worker reads the stored snapshot. Missing proof remains unknown even if the profile mentions a skill.
5. Add a reference to a company record for each assessed clause and its expiry when relevant. Reassess to create a new version. The software checks presence and dates. The reviewer checks authenticity and applicability.
6. Sign out. Copy the reviewer key with the command below. Reopen the same notice, inspect the latest version and record a reason. Download the JSON report. A bid decision requires all extracted mandatory checks to be met. A decision never sends anything to TED.

```bash
sed -n 's/^REVIEWER_TOKEN=//p' ops/private.env | tr -d '\n' | pbcopy
```

Keys are local role credentials. Keep them out of chat, Git and recordings. Both keys are available to the same laptop owner. This is a local pilot with no per-user identity verification. Use separate accounts and managed secrets before a shared deployment.

## Reproduce on a fresh machine

Use Docker Compose, Git, Node 24, Python 3.12, uv and OpenSSL. The original root Compose project and .env are independent.

```bash
ops/configure.sh
echo DEMO_PORT=8008 >> ops/.env
ops/check.sh
ops/seed.sh
uv venv --python 3.12 .workspace
source .workspace/bin/activate
uv pip install -r ops/workspace.lock -r ops/semantic.in pytest playwright
python -c 'from backend.embedding_service import get_embedding_model; get_embedding_model()'
(cd frontend && npm ci && npm run private)
ops/private db
ops/private migrate
ops/private sync
ops/start-local.sh
```

Generate credentials and seed the demo once. The model download is needed once per laptop. Private startup uses the offline cache. The local private database listens on 55439 and Qdrant on 6339. Avoid shared or untrusted machines. Use Ctrl+C to stop the private API and worker. To pause containers while retaining data, run `ops/dc stop` and `docker compose --env-file ops/private.env -f ops/private.yml stop`.

## Architecture

```mermaid
flowchart LR
  TED --> API[FastAPI]
  UI[Private React desk] --> API
  API --> PG[(PostgreSQL)]
  API --> Files[Local PDF store]
  API --> V[MiniLM and Qdrant]
  PG --> W[Worker with row locking]
  W --> L[LangGraph extraction, capability and risk branches]
  L --> E[Eligibility and citation validation]
  E --> R[Versioned report]
  R --> PG
  UI --> H[Human review]
  H --> PG
```

The worker stores input and output per run, retries exceptions up to three times and replays the whole assessment after a crash. The database lock is held during this local computation. Failed runs can be retried by creating another version. There are no per-node checkpoints. The latest 20 versions appear in the desk. Retrieve an older version with authenticated GET /runs/{id}/report.

The optional foreground scheduler is `ops/sync-loop.sh` every six hours. Point a trusted local MCP client's stdio command to the absolute path of `ops/private` with argument `mcp_server`. Its three read-only tools can see the whole organisation. Set PILOT_TRACE=1 before starting the API and worker for local OpenTelemetry console spans. Treat traces as sensitive.

## Verification

With the private environment activated, run the following from the root. Browser tests expect both local sites running, a seeded demo, a synced private database and free port 8011.

```bash
ops/test.sh
(cd frontend && npm test && npm run private)
python -m playwright install chromium --only-shell
python tests/browser.py
python tests/mcp_smoke.py
ops/restore-check.sh
```

The browser test writes to a temporary SQLite database, PDF directory and independent Qdrant collection. Set RECORD_DEMO=1 to record the synthetic walkthrough with keyword search in storage/tenderpilot-demo.webm. The backup drill restores the synthetic PostgreSQL database into a temporary database, checks the tender count and keeps the archive under storage/backups. A private backup must also preserve storage/private, database credentials and the private database. Test upgrades on a copy first. The initial Alembic adoption migration assumes the existing core schema matches the models.

See [evaluation](docs/evaluation.md) and [release operations](docs/release.md).

## Limits

* TED sync reads one page of 30 notices for German buyers in CPV 48 and 72. It skips known publication IDs. This can miss changes and older opportunities. The earliest returned lot date is a date-only hint, stored at Berlin midnight. Check precise deadlines and amendments on TED.
* PDF text extraction can miss tables and images. OCR needs compatible English and German tessdata via TESSDATA_PREFIX and remains unverified. Only upload trusted files. There is no hardened parser sandbox or malware scanner.
* Semantic search indexes on demand. Matching and mandatory clause extraction use deterministic rules. Answers default to retrieved text. Optional OLLAMA_MODEL selects an exact quote through a local Ollama server and has not been tested here. No paid API is required.
* Qdrant is loopback-only and stores vectors in a local volume. Private PostgreSQL stores sensitive text, company records and report history. The private app is outside the release image. Never expose its ports publicly.
* The demo API permits local test writes. The optional Caddy configuration restricts remote access to authenticated reads. Keep it synthetic.
