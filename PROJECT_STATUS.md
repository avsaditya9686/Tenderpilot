# TenderPilot DE — project handoff

**30 December 2026 · Local feature branch** — The private desk now uses named accounts and company-scoped records. New PDFs pass through ClamAV. Optional local AI processes all eligible lines in batches and highlights source passages. The desk flags financial and date conflicts. Expiry remains off until an operator configures retention. See the [evaluation results](docs/evaluation.md). See [setup and limits](README.md). The public demo is unchanged. Earlier results below describe the previous release.

**27 December 2026** · [Pull request #1](https://github.com/avsaditya9686/Tenderpilot/pull/1) · [Adithya’s checklist](adithya%20pending%2024.md)

The local pilot supports an analyst and a reviewer from tender discovery through a recorded decision. The [public Railway demo](https://tenderpilot-production-0b6f4c62.up.railway.app/ui/) serves five synthetic notices. The private workspace remains local. No workflow submits a bid.

## What we built

| Area | Delivered |
| --- | --- |
| Demo | React and TypeScript search page backed by FastAPI and PostgreSQL 17 with pgvector. The demo uses synthetic data and a separate Docker volume. |
| Discovery | TED import for German IT and software notices, duplicate detection, search, pagination and an optional six-hour sync loop. |
| Private workspace | Company profile, invitation-based analyst and reviewer accounts, PDF uploads, page-aware text extraction, local file storage and Alembic migrations. |
| Document search | Keyword search and multilingual MiniLM embeddings with Qdrant. Results include original passages, filenames and page numbers. |
| Assessment | A background worker runs rule-based LangGraph branches for requirements, capabilities and risk. Reports distinguish mandatory clauses and preferences, flag missing or expired evidence and preserve earlier versions. |
| Review | Analysts attach evidence references. Reviewers record a reason for bid, no-bid or revision on the latest version. Reports download as JSON. |
| Operations | Read-only MCP tools, optional console tracing, tests, GitHub Actions, container publishing configuration, Lightsail scripts, HTTPS configuration and recovery scripts. |

## What we verified locally

- The private database contained 123 distinct notices after testing several windows. Repeating the three-batch cursor sync skipped all 90 returned notices.
- A synthetic PDF with German and English scans passed OCR. Local Llama 3.2 returned an exact English quote. A separate API test rejected an invented quote.
- Passed 11 backend tests, including recovery from a saved stage, bounded failures, partial-page blocking and repeat decision rejection. The frontend query test, both React builds and the Docker database smoke test passed.
- Verified browser search and private login. In a disposable workspace, uploaded a synthetic PDF, retrieved a German clause on page two, reassessed with evidence and recorded a reviewer decision.
- Verified MCP tool discovery and tender lookup. Restored a demo backup into a temporary database and confirmed the tender count.
- On the small development fixture, keyword search returned the expected page for 8 of 8 queries. Rules found 5 of 5 mandatory clauses after tuning on those examples. Accuracy on unseen tenders remains unmeasured.

## Pending from Aditya

### Completed release

- [x] GitHub access verified. The feature branch is published and the pull request is open.

- [x] PR #1 merged into main. [Release workflow](https://github.com/avsaditya9686/Tenderpilot/actions/runs/51739781496) published both tags with the same digest.
- [x] Deployed the [Railway demo](docs/railway.md) and checked desktop and mobile search.

### Hosting follow-up

- [ ] Review trial usage and decide whether to continue hosting before credits expire.
- [ ] Rehearse Railway rollback and off-platform restore. AWS is optional.


### Before real business use

- [ ] Provide an authorised company profile, current certification references and representative German and English PDFs with expected answers for independent evaluation.
- [ ] Identify the reviewers and agree on access controls and document retention. No paid model key is needed for the current pilot.

## Engineering work still open

- Validate complex tables and mixed-content pages, independently evaluate model answers, and confirm amendments and ambiguous lot deadlines against original notices.
- Evaluate retrieval, extraction, citations and latency on held-out documents. Add production monitoring, upload isolation and tested private backups before shared use.

## How to try it

From the repository root, start Docker and run `ops/dc up -d --wait`, `ops/private db` and `ops/start-local.sh` if services are stopped. This checkout uses [demo search](http://127.0.0.1:8008/ui/) and the [private desk](http://127.0.0.1:8010/ui/). Search for Cloud in the demo. Follow the [login instructions](README.md#use-this-checkout) to try the two private roles.

The silent walkthrough is local at `storage/tenderpilot-demo.webm`. Local credentials, PDFs, backups and generated media stay out of Git. See the [evaluation notes](docs/evaluation.md) and [release runbook](docs/release.md) for reproducible checks.
