# TenderPilot DE — project handoff

**24 December 2026** · Branch `feature/first-deployment` · Implementation `6b2bb59`

The local pilot supports an analyst and a reviewer from tender discovery through a recorded decision. Cloud deployment and production validation remain open. No workflow submits a bid.

## What we built

| Area | Delivered |
| --- | --- |
| Demo | React and TypeScript search page backed by FastAPI and PostgreSQL 17 with pgvector. The demo uses synthetic data and a separate Docker volume. |
| Discovery | TED import for German IT and software notices, duplicate detection, search, pagination and an optional six-hour sync loop. |
| Private workspace | Company profile, separate analyst and reviewer keys, PDF uploads, page-aware text extraction, local file storage and Alembic migrations. |
| Document search | Keyword search and multilingual MiniLM embeddings with Qdrant. Results include original passages, filenames and page numbers. |
| Assessment | A background worker runs rule-based LangGraph branches for requirements, capabilities and risk. Reports distinguish mandatory clauses and preferences, flag missing or expired evidence and preserve earlier versions. |
| Review | Analysts attach evidence references. Reviewers record a reason for bid, no-bid or revision on the latest version. Reports download as JSON. |
| Operations | Read-only MCP tools, optional console tracing, tests, GitHub Actions, container publishing configuration, Lightsail scripts, HTTPS configuration and recovery scripts. |

## What we verified locally

- Imported 30 TED notices. A repeat sync skipped all 30 duplicates.
- Passed seven backend tests, the frontend query test, both React builds and the Docker database smoke test.
- Verified browser search and private login. In a disposable workspace, uploaded a synthetic PDF, retrieved a German clause on page two, reassessed with evidence and recorded a reviewer decision.
- Verified MCP tool discovery and tender lookup. Restored a demo backup into a temporary database and confirmed the tender count.
- On the small development fixture, keyword search returned the expected page for 8 of 8 queries. Rules found 5 of 5 mandatory clauses after tuning on those examples. Accuracy on unseen tenders remains unmeasured.

## Pending from Aditya

### Now — GitHub access

- [ ] Authenticate a GitHub account with permission to push branches and workflow files to [avsaditya9686/Tenderpilot](https://github.com/avsaditya9686/Tenderpilot). Skip this step if the branch is already visible on GitHub. Keep passwords and tokens out of chat and Git.
- [ ] Review the feature branch and approve merging after the GitHub checks pass. Confirm Actions and GitHub Container Registry package permissions are enabled.

### After the checks pass — deployment

- [ ] Approve the first release from main. The manual publish workflow requires the confirmation word `DEPLOY`.
- [ ] Confirm the AWS account, region, budget alert and current Lightsail price before provisioning a paid server. Provide authorised access through the account, keeping SSH private keys local.
- [ ] Decide whether an SSH-only demo is sufficient. Public HTTPS additionally needs a domain and DNS access. A private container package needs server-side read access.

### Before real business use

- [ ] Provide an authorised company profile, current certification references and representative German and English PDFs with expected answers for independent evaluation.
- [ ] Identify the reviewers and agree on access controls and document retention. No paid model key is needed for the current pilot.

## Engineering work still open

- Run GitHub CI and the image scan, verify the approved registry digest, deploy the synthetic demo and exercise server rollback and recovery. Local restore testing covered only the demo database.
- Validate OCR and optional model-assisted quote selection. Expand TED pagination and amendment handling. Confirm lot-specific deadlines on TED.
- Evaluate retrieval, extraction, citations and latency on held-out documents. Add production monitoring, individual accounts, upload isolation and tested private backups before shared use.

## How to try it

From the repository root, start Docker and run `ops/dc up -d --wait`, `ops/private db` and `ops/start-local.sh` if services are stopped. This checkout uses [demo search](http://127.0.0.1:8008/ui/) and the [private desk](http://127.0.0.1:8010/ui/). Search for Cloud in the demo. Follow the [login instructions](README.md#use-this-checkout) to try the two private roles.

The silent walkthrough is local at `storage/tenderpilot-demo.webm`. Local credentials, PDFs, backups and generated media stay out of Git. See the [evaluation notes](docs/evaluation.md) and [release runbook](docs/release.md) for reproducible checks.
