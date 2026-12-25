# TenderPilot DE — Adithya’s pending checklist

**Updated 25 December 2026** · [Project status](PROJECT_STATUS.md) · [Setup and login](README.md) · [Release runbook](docs/release.md)

**Next step** — Review [pull request #1](https://github.com/avsaditya9686/Tenderpilot/pull/1) and its [latest checks](https://github.com/avsaditya9686/Tenderpilot/pull/1/checks). Merge and publishing are separate approvals.

## Adithya’s decisions and setup

### Before merging

- [x] GitHub authentication, branch push and Actions confirmed.
- [ ] Confirm the release can write to GitHub Container Registry when approved.
- [ ] Review the pull request and approve the merge after the tests, Docker build and security scan pass.

### After the merge

- [ ] Approve the first release by running the TenderPilot workflow from `main` with confirmation `DEPLOY`.
- [ ] Once the image is published, confirm AWS account access, region, current Lightsail price and monthly spending limit. Set a billing alert and approve the cost before creating a server.
- [ ] Choose an SSH-only demo or a password-protected HTTPS link. For HTTPS, provide a domain and DNS access.
- [ ] Arrange server SSH access and, for a private image, a package credential with read-only access. Keep keys, passwords and tokens out of Git and chat.

### Before using real company data

- [ ] Supply an authorised company profile, capabilities, certification references and expiry dates.
- [ ] Select German and English tender PDFs that can be used for testing. Record expected requirements, answers and page references, including questions with no answer.
- [ ] Name the analysts and reviewers. Agree who can access documents, approve assessments and retain or delete records.
- [ ] Decide whether to add generative reporting. The current pilot requires no paid AI key.

## Remaining engineering work

### 1. GitHub and release

- [x] Open PR #1 and run the demo and private workspace checks. Verify the latest revision before merging.
- [ ] Merge after approval. Verify the main branch checks and the manually approved image publication. Record the Git commit and image digest.

### 2. Deploy the synthetic demo

- [ ] Provision the approved Lightsail server, configure networking, install Docker and pull the approved image. Keep the databases and private dashboard off the public internet.
- [ ] Verify health and Cloud search through an SSH tunnel. If HTTPS was chosen, configure DNS, Caddy, authentication and read-only access.
- [ ] Enable release polling. Deploy a visible change, roll back, verify recovery and resume updates.
- [ ] Back up the server database, copy the archive off-server and restore it into a separate database. Local database restore checks passed for both projects. The private copy contained no documents or runs.
- [ ] Record the demo URL or tunnel instructions, monthly estimate, release evidence and recovery results for the mentor.

### 3. Improve discovery and document analysis

- [x] Test multi-batch TED discovery, duplicate handling, amendment references, offset-aware times and transient network failures.
- [ ] Check ambiguous lot deadlines and amendment chains against the originals. Verify the six-hour schedule over multiple cycles.
- [x] Test a mixed PDF with German and English scanned pages and block a bid when page extraction is incomplete.
- [ ] Evaluate tables, mixed text and images on the same page, overlapping clauses and citation coverage on real documents.
- [x] Test local Ollama quote selection and reject an invented quote.
- [ ] Evaluate grounding, absent answers and instructions embedded in unseen documents before broader model use.
- [x] Save progress by stage, resume after a simulated failure, limit retries and reject duplicate reviewer decisions.
- [ ] Exercise a hard worker restart under concurrent load.

### 4. Validate and prepare the private workspace

- [ ] Use unseen bilingual documents to measure retrieval recall, citation accuracy, mandatory clause recall, unsupported claims and workflow completion. Compare the workflow with a single-agent baseline and publish results in [evaluation notes](docs/evaluation.md).
- [ ] Replace shared role keys with individual accounts, permission checks and an audit trail. Isolate uploaded files and enforce the agreed retention policy.
- [ ] Add production monitoring, alerts and load tests. Measure latency, memory and model costs before sizing the private deployment.
- [ ] Test migrations on a database copy. Verify private database and PDF recovery, vector index rebuilding and rollback.
- [ ] Package and deploy the private workspace separately after access controls and recovery tests pass. Verify the full analyst-to-reviewer workflow on the target host.

## Completion record

| Evidence | Link or result |
| --- | --- |
| Pull request and passing checks | [Initial successful run](https://github.com/avsaditya9686/Tenderpilot/actions/runs/51736921539) · [Current checks](https://github.com/avsaditya9686/Tenderpilot/pull/1/checks) |
| Main commit and approved image digest | |
| Demo access and monthly estimate | |
| Rollback and restore results | |
| Independent evaluation and private deployment review | |
