# TenderPilot DE

[Open the live Railway demo](https://tenderpilot-production-0b6f4c62.up.railway.app/ui/) · [Railway deployment guide](docs/railway.md)

TenderPilot helps one organisation review German IT notices. An analyst attaches authorised documents and records company evidence. A reviewer records a decision on a specific version. No route submits bids.

## Use this checkout

Start Docker. Run these commands at the repository root if the services have stopped.

```bash
ops/dc up -d --wait
docker pull --platform linux/amd64 clamav/clamav:stable
ops/private db
ops/start-local.sh
```

* Open [synthetic search](http://127.0.0.1:8008/ui/) and search for Cloud. This checkout uses port 8008 because port 8000 was occupied.
* On macOS, issue your first private analyst invitation from a second terminal in the project root. This copies the code to the clipboard. Keep it private.

```bash
ops/private invite aditya ANALYST | tr -d '\n' | pbcopy
```

Open [the private desk](http://127.0.0.1:8010/ui/), select **Use invitation**, enter `aditya`, paste the code and choose a password of at least 15 characters. Invitations expire after 24 hours. Sign in with your password on later visits. Sessions expire after eight hours.

1. Expand Company profile. Save a name and comma-separated capabilities. Sync TED if the list is empty.
2. Select a notice and verify the original notice and lot dates on TED. Upload a permitted text PDF up to 12 MB and 100 pages. Download the original via the filename.
3. Search for a passage. The first semantic search loads multilingual MiniLM on CPU. Clear Semantic to use keyword search. Check page references against the original.
4. Select Assess tender. The worker reads the stored snapshot. Missing proof remains unknown even if the profile mentions a skill.
5. Add a reference to a company record for each assessed clause and its expiry when relevant. Reassess to create a new version. The software checks presence and dates. The reviewer checks authenticity and applicability.
6. Issue a separate invitation for a colleague using `ops/private invite colleague REVIEWER`, replacing colleague with their username. Deliver it privately. The reviewer should inspect the evidence and record a decision with a reason. Authors cannot approve their own assessments.

### Private operations

The operator controls account provisioning. Use the same `--org NUMBER` for colleagues. Organisation 1 owns legacy private records. TED notices are shared. Use `ops/private disable USER` to block access or `ops/private reset USER` to issue a replacement invitation. Both revoke active sessions. Keep operator access restricted. Review activity in the desk.

Pause writes and preview removal with `ops/private purge ORG TENDER_ID`. Adding `--confirm` removes that organisation’s case files, extracted text, vectors and assessments. The notice and audit history remain.

**Retention is disabled by default.** Preview a proposed policy with `PILOT_CASE_DAYS=90 PILOT_BACKUP_DAYS=30 ops/private expiry`. These are example periods. After approval set the chosen variables in ignored `ops/private.env`. Each `ops/start-local.sh` startup applies them before serving traffic. On continuously running machines schedule `ops/private expiry --apply` in a maintenance window with writers stopped. Zero disables each policy independently.

The policy covers all organisations. It removes a case’s PDFs, vectors and report history only after a final bid or no-bid decision and the newest PDF are both old enough. Open, queued and revision cases remain. Archive cleanup covers only verified private backups marked by the updated restore drill. It always keeps the newest verified copy. Review older unmarked archives, offsite copies and audit records separately.

**Upload scanning** uses a disposable offline ClamAV container on Docker Desktop. Refresh its bundled definitions by repeating the Docker pull command above and check their date with `docker run --rm --platform linux/amd64 --network none --entrypoint clamscan clamav/clamav:stable --version`. Scanning may take up to two minutes under emulation. Detection, timeout or unavailable scanner blocks new uploads. Previously stored files require separate review.

For local model assistance, start with `PILOT_ASSESSMENT_MODEL=llama3.2:latest ops/start-local.sh` with the model installed in Ollama. The worker sends all eligible extracted lines in batches of up to 24. Failed batches leave rules and successful results visible and block bid approval. Start a new assessment to retry. The executive report combines verified counts and model-selected source passages. Submission dates are compared across documents in ISO and German formats. Cross-document amount comparisons flag possible differences by financial category and currency or percentage. Check lots, dates, units and amendments before acting. Verify candidates, conflicts and warnings against the complete original. A capability match alone provides no proof.

## Reproduce on a fresh machine

Use Docker Compose, Git, Node 24, Python 3.12, uv and OpenSSL. The original root Compose project and .env are independent.

```bash
ops/configure.sh
docker pull --platform linux/amd64 clamav/clamav:stable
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

The worker commits progress after parallel extraction and after eligibility checks. Citation validation and recommendation routing finish in one transaction. A crash releases the row lock and another worker can resume at the last completed stage. Three caught failures mark a run as failed. The dashboard shows the stage, attempt count and latest 20 versions. Retrieve older versions with authenticated GET /runs/{id}/report. Reassess older open reports after upgrading because their snapshots lack source and page completeness metadata.

The optional foreground scheduler is `ops/sync-loop.sh` every six hours. Point a trusted local MCP client's stdio command to the absolute path of `ops/private` with argument `mcp_server`. Pass a valid session token from POST /auth/login as PILOT_MCP_SESSION through a protected environment. Read-only calls check session validity and organisation scope. Set PILOT_TRACE=1 before starting the API and worker for local OpenTelemetry console spans. Treat traces as sensitive.

## Verification

With the private environment activated, run the following from the root. Browser tests expect both local sites running, a seeded demo, a synced private database and free port 8011.

```bash
ops/test.sh
(cd frontend && npm test && npm run private)
python -m playwright install chromium --only-shell
python tests/browser.py
ops/restore-check.sh
```

The browser test writes to a temporary SQLite database, PDF directory and independent Qdrant collection. Set RECORD_DEMO=1 to record the synthetic walkthrough with keyword search in storage/tenderpilot-demo.webm. The backup drill restores the synthetic PostgreSQL database into a temporary database, checks the tender count and keeps the archive under storage/backups. A private backup must also preserve storage/private, database credentials and the private database. Test upgrades on a copy first. The initial Alembic adoption migration assumes the existing core schema matches the models.

### Optional local checks

Run `ops/ocr.sh` to download checksum-verified German and English language data, then restart the private application. With the workspace environment active, run `PYTHONPATH=. python tests/local_intelligence.py` for a synthetic mixed PDF. Prefix that command with `OLLAMA_MODEL=llama3.2:latest` to test an installed local Ollama model. Set the same variable when starting the API to enable quote selection.

Run `ops/private-restore-check.sh --fixture` with the private Docker services running to test two synthetic companies in temporary databases. It checks document hashes, PDF text, ownership, chunks, report snapshots and session exclusion. GitHub Actions runs the same drill.

Pause private writes and run `ops/private-restore-check.sh` before an upgrade. It archives PostgreSQL and PDF files under ignored `storage/backups`, restores to a new database, runs migrations on that copy and compares row counts and PDF hashes. It removes the temporary database while retaining the local archive. Store a protected copy off the machine separately. This drill does not rebuild Qdrant.

See [evaluation](docs/evaluation.md) and [release operations](docs/release.md).

## Limits

* TED sync requests three batches of 30 German IT notices by default. Authenticated analysts can set `POST /sync?pages=5&start_page=1` for up to ten batches. Starting at page one uses a cursor for multiple batches. Later starting pages use numbered pagination, which can overlap when notices share a publication date. Each sync refreshes recognised TED records, preserves amendment references and skips unchanged entries. This is a bounded window. Check older notices and amendments directly on TED.
* A Berlin deadline appears only for one date and one time with an explicit offset and no more than one lot. Verify the deadline in the original notice. TED search can flatten several lots into separate lists.
* PDF extraction can miss images on pages that already have text and can lose table structure. OCR runs on textless pages when installed. Incomplete extraction blocks a bid decision. Upload trusted PDFs only. The parser runs in a separate process without a hardened sandbox. Ruled table rows may duplicate original text. Scanning cannot guarantee a safe PDF.
* Semantic search indexes on demand. Rules scan extracted text alongside optional local model suggestions. Answers default to retrieved text. Optional local Ollama selects an exact quote. The API rejects quotes absent from the selected passage. This checks verbatim support, not relevance. No paid API is required.
* Qdrant is loopback-only and stores vectors in a local volume. Private PostgreSQL stores sensitive text, company records and report history. The private app is outside the release image. Never expose its ports publicly.
* The demo API permits local test writes. The optional Caddy configuration restricts remote access to authenticated reads. Keep it synthetic.

## Private service checks

Run `PILOT_ASSESSMENT_MODEL=llama3.2:latest ops/private monitor` for a local JSON health report. Omit the variable for rules-only operation. Add `--watch` for a foreground check every minute. Failures go to stderr and the single check exits nonzero. The monitor checks the desk health route, Qdrant readiness, configured Ollama model availability, Docker scanner image presence and aggregate PostgreSQL queue state. It warns on failed reports or queue age of at least 900 seconds. Adjust `PILOT_QUEUE_WARN_SECONDS` for long jobs. An idle queue does not prove the worker is running. External alert delivery still needs configuration.

See [evaluation notes](docs/evaluation.md) for the worker interruption drill, vector rebuild and bilingual retrieval checks.
