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
