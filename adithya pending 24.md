# TenderPilot DE — Adithya’s pending checklist

**30 December 2026 · Local feature branch** — The private desk now uses named accounts and company-scoped records. Optional local AI suggests source passages for review. See [setup and limits](README.md). The public demo is unchanged. Earlier results below describe the previous release.

**Updated 27 December 2026** · [Project status](PROJECT_STATUS.md) · [Setup and login](README.md) · [Release runbook](docs/release.md)

**Next step** — Review trial credit usage in the [Railway dashboard](https://railway.com/project/18bea7a4-73b0-436b-8eb5-e706566bcdf9). Decide how long to keep the public demo online before credits expire.

## Adithya’s decisions and setup

- [x] Railway chosen for the demo. AWS and a custom domain are unnecessary for this deployment.
- [ ] Set a hosting budget before enabling paid usage.

### Before using real company data

- [ ] Supply an authorised company profile, capabilities, certification references and expiry dates.
- [ ] Select German and English tender PDFs that can be used for testing. Record expected requirements, answers and page references, including questions with no answer.
- [ ] Name the analysts and reviewers. Agree who can access documents, approve assessments and retain or delete records.
- [ ] Decide whether to add generative reporting. The current pilot requires no paid AI key.

## Remaining engineering work

### 1. GitHub and release

- [ ] Review [PR #2](https://github.com/avsaditya9686/Tenderpilot/pull/2), still open on 30 December. Publish the private feature branch separately.

- [x] PR #1 merged, main checks passed and [both GHCR tags published](https://github.com/avsaditya9686/Tenderpilot/actions/runs/51739781496). The approved and commit tags had identical digests.

### 2. Railway demo

- [x] Deployed the read-only synthetic app with private PostgreSQL and pgvector. Verified HTTPS, database health, write restrictions, desktop and mobile search.
- [x] Redeployed without changing the URL. See the [deployment guide](docs/railway.md).
- [ ] Exercise rollback and restore from an off-platform backup. Local restore checks already passed.
- [ ] Record estimated monthly usage after representative traffic. Deployment updates currently run manually.

### 3. Improve discovery and document analysis

- [x] Test multi-batch TED discovery, duplicate handling, amendment references, offset-aware times and transient network failures.
- [ ] Check ambiguous lot deadlines and amendment chains against the originals. Verify the six-hour schedule over multiple cycles.
- [x] Test a mixed PDF with German and English scanned pages and block a bid when page extraction is incomplete.
- [ ] Evaluate tables, mixed text and images on the same page, overlapping clauses and citation coverage on real documents.
- [x] Test local Ollama quote selection and reject an invented quote.
- [ ] Evaluate grounding, absent answers and instructions embedded in unseen documents before broader model use.
- [x] Save progress by stage, resume after a simulated failure, limit retries and reject duplicate reviewer decisions.
- [x] Recover 32 synthetic runs after a worker crash with four concurrent consumers and verify vector rebuilding.

### 4. Validate and prepare the private workspace

- [ ] Use unseen bilingual documents to measure retrieval recall, citation accuracy, mandatory clause recall, unsupported claims and workflow completion. Compare the workflow with a single-agent baseline and publish results in [evaluation notes](docs/evaluation.md).
- [x] Add named accounts, scoped access, audit history and manual case removal locally.
- [x] Add ClamAV screening, configurable startup expiry, batched AI analysis, ruled table rows and financial conflict flags.
- [ ] Invite a separate reviewer, set retention and backup expiry, and validate the model on permitted real tenders.
- [x] Add local monitoring, terminal alerts and a bilingual search benchmark.
- [ ] Connect production monitoring, external alerts and representative load tests. Measure latency, memory and model costs before sizing the private deployment.
- [x] Rehearse migrations on a database copy and rebuild a disposable vector index.
- [x] Restore two synthetic company PDFs, verify ownership, report snapshots and chunk text, and exclude active sessions.
- [ ] Rehearse production rollback and offsite recovery.
- [ ] Package and deploy the private workspace separately after access controls and recovery tests pass. Verify the full analyst-to-reviewer workflow on the target host.

## Completion record

| Evidence | Link or result |
| --- | --- |
| Pull request and passing checks | [Initial successful run](https://github.com/avsaditya9686/Tenderpilot/actions/runs/51736921539) · [Current checks](https://github.com/avsaditya9686/Tenderpilot/pull/1/checks) |
| Main commit and approved image digest | `2d51b01` · `sha256:3416905b5615f54163524c8ef4d8f6ca49f2b3cdfcc4305622105410289313eb` |
| Demo access and monthly estimate | [Live demo](https://tenderpilot-production-0b6f4c62.up.railway.app/ui/) · Trial, estimate pending |
| Rollback and restore results | |
| Independent evaluation and private deployment review | |
