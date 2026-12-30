# TenderPilot DE — end-to-end implementation plan

29 December 2026 · Proposed delivery sequence for one organisation

## Starting point

- The [public demo](https://tenderpilot-production-0b6f4c62.up.railway.app/ui/) serves synthetic keyword search. The health endpoint returned healthy. Railway reported both services online. Review usage privately in the Railway dashboard before budgeting for the private workload.
- At the start of Phase 1, GitHub main was at `2d51b01`. PR #1 is merged. The published GHCR base image and the live Railway service are separate releases. The Railway Dockerfile, read-only entry point and browser test are in local commit `852b149` on `deployment/railway-demo`. See [PR #2](https://github.com/avsaditya9686/Tenderpilot/pull/2) for the Railway integration.
- The private local pilot already supports TED discovery, company profiles, PDF extraction, OCR, retrieval, assessments, checkpoints and reviewer decisions. Prior tests used synthetic documents. The previous private restore contained notices but no PDFs or runs.

## Delivery goal

An authenticated analyst selects a German IT notice, verifies the applicable lot, attaches authorised documents and company evidence, asks questions with page citations and submits a versioned assessment. A different authorised reviewer records a reasoned decision. Both can retrieve the original report and decision after a restart. TenderPilot never submits a bid.

## Release sequence

Engineering owns implementation, testing and evidence capture. Adithya owns the decisions in the final section. Each milestone should ship as a reviewable change. Record the commit, CI run, environment and observed result for each acceptance test.

### 1. Put the live Railway demo under version control

- [x] Push `deployment/railway-demo` and open PR #2 against main. Confirm that no credentials, local databases, PDFs or generated media are tracked.
- [x] Extend CI to build `ops/railway/Dockerfile` with the pinned base digest and a disposable PostgreSQL database. Test the Railway entry point separately from the original GHCR demo.
- [x] Run `tests/railway_smoke.py` against the disposable app and the live URL. Verify five samples, Cloud and Köln searches, empty results, mobile and desktop layouts, rejected writes and absent private routes.
- [ ] After review, merge and verify main. Record the exact base digest, wrapper commit, Railway deployment ID and smoke-test result in [the deployment guide](railway.md).

**Pass when** a clean checkout reproduces the read-only service and the merged revision passes both CI and browser checks.

### 2. Make public releases repeatable and recoverable

- [ ] Add an approval-controlled GitHub Actions deployment from main. Use a scoped Railway credential in protected secrets. Upload only the Railway directory, serialize releases and keep the base image digest pinned. Never route public traffic to the writable base entry point.
- [ ] Save the current working deployment ID. Release a visible revision, verify HTTPS and database health, restore the previous read-only revision and confirm the new marker disappears. Reapply the tested release and verify the marker returns.
- [ ] Export the demo database to protected storage outside Railway. Restore into a disposable target, compare records and test search. Record recovery time, any data loss and cleanup. Do not overwrite the live database.
- [ ] Review usage after representative traffic and record a monthly estimate with assumptions. Pause expansion if it exceeds the approved budget.

**Pass when** a release, rollback, redeployment and independent restore have recorded evidence. A successful restart alone does not prove rollback.

### 3. Secure the private workspace

- [ ] Replace shared keys with individual sign-in and server-side analyst and reviewer permissions. Require a different reviewer from the assessment author. Record actor, time, version and rationale in an audit history.
- [ ] Enforce access checks on documents, evidence, search results, reports, exports and MCP tools. Keep MCP local or disabled in the hosted pilot until equivalent controls exist.
- [ ] Isolate PDF processing, enforce file and resource limits, use private document storage and implement retention and deletion across originals, chunks, vectors and backups. Keep credentials and document content out of logs.
- [ ] Test denied access, expired sessions, stale and duplicate decisions, simultaneous reviews and attempts to bid with missing, expired or unreadable evidence.

**Pass when** unauthorised access fails, only one decision can be recorded per version, and a reviewer can reconstruct who changed what. Use synthetic fixtures until this passes.

### 4. Validate discovery and AI quality

- [ ] Observe at least two scheduled TED cycles. Check amendments, pagination overlap, retries and source timestamps. Compare lot deadlines with original notices and leave ambiguous mappings unresolved.
- [ ] Collect 3–5 authorised German and English PDFs for an initial evaluation, including a scan, table, mixed-content page and absent answer. Label expected clauses, pages, answers and eligibility outcomes before running the pipeline. Keep an unseen set separate from tuning examples.
- [ ] Compare keyword and semantic retrieval, then compare the current graph with a single-agent baseline using the same evidence. Measure recall at five, citation support, mandatory recall, unsupported claims, completion, latency and cost. Record sample sizes and failures in [evaluation notes](evaluation.md).
- [ ] Test contradictory documents and embedded instructions. Require abstention when evidence is absent. Keep model-generated summaries optional until independently reviewed.

**Proposed evaluation targets** from the project guide are at least 90% retrieval recall at five, 95% supported citations, 95% mandatory recall and 95% workflow completion. Require zero false bid approvals in the blocking test suite. A few sample documents are a pilot check, not proof of general accuracy.

### 5. Prove recovery and size the private deployment

- [ ] Run concurrent uploads, searches and assessments. Stop a worker during each stage and verify checkpoint recovery, bounded retries and no duplicate reports or decisions.
- [ ] Back up a populated database and original PDFs. Restore to an isolated environment, run migrations, verify file hashes, rebuild Qdrant and compare cited pages, reports and audit history with the source.
- [ ] Measure API and worker CPU, peak memory, storage, model cold start, queue depth, error rate and p50/p95 latency. Test alerts for failed jobs, stale sync, low storage and unavailable dependencies.
- [ ] Estimate costs for the API, worker, PostgreSQL, private files, vectors, backups and optional inference. Select a host only after sizing. An Ollama instance on the developer laptop is not a cloud dependency.

**Pass when** recovery is demonstrated with populated data, alerts are tested and Adithya accepts the measured cost and recovery objectives.

### 6. Deploy privately and run acceptance

- [ ] Create an isolated staging environment with synthetic data, separate secrets, a private database and vector store, persistent files, worker and scheduler. Expose only the authenticated HTTPS application.
- [ ] Test a supported bid, a blocked bid, a revision after an amendment and an unknown outcome. Follow the evidence back to the original pages. Confirm a superseded version cannot be approved.
- [ ] Rehearse rollback with compatible migrations. Test a fresh login and report export after restart. Rerun public smoke tests to confirm isolation.
- [ ] After owner approval, release to designated pilot users. Hand over the deployment record, usage estimate, recovery instructions, monitoring contacts, known limitations and demo recording.

**Pass when** the complete workflow succeeds on the target host without the developer laptop, and both roles sign off.

## What Adithya needs to provide

| When | Decision or input |
| --- | --- |
| After PR checks | Review PR #2 and approve merge. Decide whether to enable approval-controlled Railway releases. |
| Before expanding hosting | Confirm a monthly ceiling and whether to continue after the trial. No paid upgrade is assumed. |
| Before private data testing | Provide permitted sample documents, company capabilities and certification references, expected answers, designated reviewers and retention requirements. Use a private channel for documents and secrets. |
| Before the pilot | Approve hosting, access, acceptable downtime and data loss, evaluation exceptions and final release. |

## Work that can run in parallel

Prepare synthetic access-control fixtures and the evaluation rubric while PR checks run. Collect usage measurements during milestone 2. Keep the public demo operating independently while developing the private service. Defer paid infrastructure and live private data until the corresponding approvals and tests are complete.
