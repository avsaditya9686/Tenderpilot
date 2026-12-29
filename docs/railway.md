# TenderPilot DE on Railway

[Public demo](https://tenderpilot-production-0b6f4c62.up.railway.app/ui/) · [Health](https://tenderpilot-production-0b6f4c62.up.railway.app/health) · [Project dashboard](https://railway.com/project/18bea7a4-73b0-436b-8eb5-e706566bcdf9)

On 27 December 2026 the project used a Railway trial. The app and database consume credits while running. Check usage and trial expiry in the Railway dashboard. No permanent free hosting or uptime is assumed.

## Public boundary

The Dockerfile pins the published demo image by digest. Its new entry point serves the compiled React assets, a health probe and keyword search. Five synthetic notices are upserted into a dedicated PostgreSQL table on startup. Requests have no write routes. No authentication is needed to see these examples. The private dashboard, live TED data, uploaded documents and assessment records are excluded.

## Deployment

The Railway project is TenderPilot-DE, environment production. The Postgres service uses a persistent volume and a private connection. The application service is tenderpilot. It uses PORT=8000 and a Railway reference for DATABASE_URL (`${{Postgres.DATABASE_URL}}`). Use a dedicated database. Set the deployment health check to /health with a 120-second timeout and three restart retries. The generated HTTPS domain targets port 8000.

Updates are manual. After publishing a new base image, verify its digest and update the FROM line in ops/railway/Dockerfile. Deploy only the ops/railway directory. Do not upload the repository root or local environment files.

```bash
export PATH="$PWD/.ops-cache/node_modules/.bin:$PATH"
cd ops/railway
railway status
railway up . --path-as-root -s tenderpilot --detach -y
railway service list
```

On a fresh checkout install the Railway CLI, sign in and link this directory to the existing project first. Verify the project and environment before deploying. In the dashboard, check the active deployment and logs. To recover a faulty release, redeploy a previous verified read-only deployment, then repeat the smoke test. Do not expose the original GHCR entry point directly because it includes write endpoints.

## Verification

From the repository root with Playwright and Chromium installed, run the following.

```bash
.workspace/bin/python tests/railway_smoke.py https://tenderpilot-production-0b6f4c62.up.railway.app
```

This checks database health, sample counts, German text, rejection of private and write routes, search, empty results and recovery at mobile and desktop widths. Test an off-platform backup and restore before using any persistent non-synthetic data.

## PR verification and release record

The `railway-checks` job on pull requests and pushes to main runs the Railway wrapper against a disposable pgvector PostgreSQL 18 service. The job uses a random database password, a loopback port and an isolated Compose project. It requires no Railway credentials and never deploys. Run the same test from a fresh checkout with Docker Compose, OpenSSL and Python 3.12. The base image targets linux/amd64, so Apple Silicon requires Docker's x86 emulation.

```bash
python3.12 -m venv .ops-cache/railway-test
source .ops-cache/railway-test/bin/activate
python -m pip install httpx==0.29.0 playwright==1.66.1
python -m playwright install chromium --only-shell
bash ops/railway-check.sh
```

The script checks the installed extension, tests the running app and tears down its own containers and volume on exit. Run the separate live check above after an approved deployment.

| Item | Verified baseline on 29 December 2026 |
| --- | --- |
| GHCR base revision | `2d51b01` |
| Base image digest | `sha256:3416905b5615f54163524c8ef4d8f6ca49f2b3cdfcc4305622105410289313eb` |
| Railway wrapper source | `852b149` on `deployment/railway-demo` |
| Live deployment ID | `f6d15e7b-d900-4aef-b3f0-77af38606d3c` |
| Scope | Five synthetic notices and read-only search |
| Smoke test | Local Docker and live HTTPS passed API checks and Chromium at 1280 and 375 pixels |

The live service was uploaded manually. The smoke test checks its behaviour. It does not attest byte-for-byte identity with a later Git build. Record the merged commit, new deployment ID and test result together on the next rollout.
