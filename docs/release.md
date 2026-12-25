# Synthetic demo release runbook

Extracted from the supplied TenderPilot DE guide. The server uses port 8000. The developer checkout uses port 8008. These are deployment instructions. Remote publishing, server activation, rollback and HTTPS still require verification.

## 14. GitHub Actions

### A. Open the first pull request

First check that `git check-ignore ops/.env` prints the path. Review staged filenames carefully. Exclude credentials, database dumps, uploaded documents and private keys.

```bash
git check-ignore ops/.env
git add .github/workflows/pilot.yml ops frontend checks
git diff --cached --name-only
git diff --cached --check
```

After reviewing the staged changes, publish the branch.

```bash
git commit -m "Add TenderPilot search demo, integration checks and release workflow"
git push -u origin feature/first-deployment
```

Open a pull request to `main`. In GitHub, check **Actions → TenderPilot → verify**. Review the first run with your mentor. If GitHub requests workflow approval for a contributor, inspect the changes first. Enable Actions in repository settings if disabled. Where branch protection is available, require the `verify` check and review before merging.

| Trigger | What happens | What to inspect |
|---|---|---|
| Pull request or push to main | Ruff checks, React query test, TypeScript build, Docker build, PostgreSQL smoke test, pytest and Trivy scan | Job logs and failing step |
| Manual run on main with `DEPLOY` | Rebuild and repeat checks, then push that tested image with the commit SHA and `approved` tags | Package digest and workflow summary |
| Lightsail checks the approved tag | Save a database backup on upgrades, switch by digest and check API, database and UI | Server journal and browser |

The scanner blocks fixable critical vulnerabilities. Review the affected package and update it before rerunning. The workflow deletes only its disposable runner’s test volume. The local and AWS databases are separate. Never run this workflow on the demo server as a self-hosted runner.

### B. Approve the first image

1. Merge the reviewed change, wait for the main check to pass, then update your laptop with `git switch main` and `git pull --ff-only`.
2. Open **Actions → TenderPilot → Run workflow** on `main`. Check the commit and enter `DEPLOY`. This manual trigger is a release decision by a repository writer. It does not enforce a second reviewer. Reserve write access for trusted maintainers. This is separate from the human bid-report review in Week 7.
3. Check the **publish** job and the account or organisation’s **Packages** page. Confirm that the package is private, linked to the intended repository and accessible to the deployment account. The expected image for the original repository is `ghcr.io/avsaditya9686/tenderpilot-demo`. For a fork, copy the lower-case image path from the workflow summary.
4. Record the commit SHA and SHA-256 digest printed by Docker. Green **publish** confirms GHCR received the image. The server must still pull and verify it. On a rerun of an older revision, check the commit carefully because it can replace the approved tag.

The workflow uses GitHub’s temporary token. No AWS keys, server SSH keys, database passwords or registry write tokens go into the repository. For stronger controls later, pin actions and base images to reviewed digests, separate release permissions and use [protected environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) where your plan supports them.

**Free usage.** Standard runners on public repositories are free. On GitHub Free, private repositories share a monthly compute allowance. GitHub lists $12 of included compute, about 2,000 minutes at the $0.006 standard Linux x64 rate if used solely for these jobs. An eight-minute run 50 times would use about 400 minutes. Actual duration varies. Monitor usage and set a budget that stops paid usage. Review [plan allowances](https://docs.github.com/en/billing/reference/product-usage-included), [runner rates](https://docs.github.com/en/billing/reference/actions-runner-pricing) and [GHCR billing](https://docs.github.com/en/billing/concepts/product-billing/github-packages) before relying on them.

## 15. AWS Lightsail

### A. Choose the size and set a budget

Use a personal learning account or an authorised college sandbox. Enable MFA, use a limited administrative identity for setup and check the billing dashboard. If a college account restricts Lightsail, ask its administrator about the approved lab setup. Avoid rental charges until the local demo and package are ready.

| Mumbai Linux bundle with public IPv4 | Full month before taxes | Suggested use |
|---|---:|---|
| 2 vCPU, 2 GB RAM, 60 GB SSD | $12 | First demo with the image built on GitHub |
| 2 vCPU, 4 GB RAM, 80 GB SSD | $24 | Later CPU embedding experiments after measuring memory |

At a planning rate of ₹93 per dollar these are approximately ₹1,116 and ₹2,232. Confirm rates in the console. The estimate excludes domain registration, optional snapshots, storage overages, excess transfer, tax and model API fees. Mumbai has a lower included transfer allowance than the headline bundle. Eligible new accounts can use credits for Lightsail. Check the expiry date and available balance. A Free plan can end before your demonstration, so export data first.

In **Billing and Cost Management → Budgets**, create a monthly cost budget of $15 for the $12 plan. Add email notifications at $5, $10 and $15 or the corresponding percentages. Confirm the notification address. Budget alerts warn you when spending crosses a threshold. Charges can continue afterwards. Check the [Lightsail price list](https://aws.amazon.com/lightsail/pricing/), [credit eligibility](https://aws.amazon.com/free/compute/lightsail/) and [AWS Budgets pricing](https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/).

### B. Create a fresh server

1. In Lightsail, choose **Create instance → Mumbai → Linux/Unix → OS only → Ubuntu 24.04 LTS**. Use **x86_64/amd64** to match GitHub’s runner. Choose the $12 public IPv4 bundle. Name it `tenderpilot-demo`. Keep the SSH private key in a private folder on the laptop.
2. Attach a static IPv4 address. Under **Networking**, restrict TCP 22 to your current public IP. Remove broad SSH rules. Review both IPv4 and IPv6. Leave 80 and 443 closed until Section 16. Keep ports 8000, 5432, 6333 and 6334 private. See [Lightsail firewall rules](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-editing-firewall-rules.html).
3. On the **laptop**, from the updated main checkout, set the actual key path and address. The sample address is reserved for examples. Verify the host fingerprint through a trusted console before accepting the first SSH connection. Keep this terminal for later commands.

```bash
KEY="$HOME/.ssh/tenderpilot.pem"
HOST="ubuntu@203.0.113.10"
chmod 600 "$KEY"
ssh -i "$KEY" "$HOST" 'uname -m && cat /etc/os-release'
git archive --format=tar HEAD ops | ssh -i "$KEY" "$HOST" \
  'sudo mkdir -p /opt/pilot && sudo tar -xf - -C /opt/pilot'
ssh -i "$KEY" "$HOST"
```

The archive transfers committed setup files only. Your local passwords stay on the laptop. Check for `x86_64` and Ubuntu 24.04 before installing packages.

### C. Prepare the server and pull the first release

Run the following commands **on Lightsail**. The rest of this server session uses a root shell to install and manage Docker. Use a new server dedicated to the exercise. Review `ops/ubuntu.sh` against the [Docker installation instructions](https://docs.docker.com/engine/install/ubuntu/).

```bash
sudo -i
cd /opt/pilot
bash ops/ubuntu.sh
bash ops/configure.sh
printf '%s\n' ghcr.io/avsaditya9686/tenderpilot-demo > image-name
docker login ghcr.io -u YOUR_GITHUB_USERNAME
```

For a fork, replace the image path. Replace `YOUR_GITHUB_USERNAME` with the account allowed to read the private package. At the password prompt paste a short-lived [GitHub personal access token (classic)](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) with only `read:packages`. Authorise it for organisation SSO if required. Keep it out of commands and screenshots. Docker can store credentials in root’s configuration file. Restrict server access, rotate the token before expiry and revoke it at shutdown.

```bash
bash ops/release.sh
cat current
bash ops/dc ps
bash ops/seed.sh
curl -fsS 'http://127.0.0.1:8000/tenders/search?q=Cloud'
```

Expect a healthy database and API, the same digest as the approved package and one sample record. The server uses its own database. `bootstrap.sh` enables the vector extension and creates an application role on an empty database. The application starts with `backend.init_db`, which creates missing tables. **This cannot upgrade existing table definitions.** Restrict this demo to compatible changes until you add and test Alembic migrations.

### D. Confirm the server works before sharing

Open another terminal on the **laptop**. Set `KEY` and `HOST` again if necessary, then leave this command running.

```bash
ssh -N -o ExitOnForwardFailure=yes -i "$KEY" -L 18000:127.0.0.1:8000 "$HOST"
```

Visit [the remote demo through SSH](http://127.0.0.1:18000/ui/). Search for Cloud and confirm the result. Port **18000** is the server through the tunnel. Port **8000** on the laptop is your local development stack. Press Ctrl+C in the tunnel terminal to disconnect. For a classroom presentation with screen sharing, this is enough.

### E. Turn on deployment polling

Back in the **server root shell**, enable a small timer after the first successful deployment.

```bash
cd /opt/pilot
install -m 0644 ops/pilot.service ops/pilot.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now pilot.timer
systemctl list-timers pilot.timer
systemctl start pilot.service
journalctl -u pilot.service -n 25 --no-pager
```

The timer checks GHCR about every five minutes. GitHub never needs inbound SSH access. An approved new image triggers a backup and service replacement. The current image stays in place if the pull or backup fails. A failed application health check pauses automatic updates and attempts to restore the previous digest. On the very first release there is no previous version. A single server can have brief downtime during replacement.

**Deployment boundary.** New image contents arrive through GHCR. Changes to Compose, server scripts, Caddy, systemd or secrets require separate review and installation on the server. For those changes, stop the timer, back up the current configuration, transfer only reviewed files, reload the affected services and verify them before resuming. Keep `ops/.env`, `current`, `previous` and `backups/` intact.

## 16. Sharing the demo

Skip this section if you only need a private presentation. To give colleagues a link, use a domain or subdomain you control. Caddy handles HTTPS and password protection in this example, so there is no separate Nginx configuration. Keep the API bound to loopback. The public route permits only GET and HEAD requests. The SSH tunnel remains an administrator path with write access.

1. Create an A record such as `demo.yourdomain.org` pointing to the attached static IP. Remove any stale AAAA record unless IPv6 is configured. Verify DNS resolution. Replace the sample domain everywhere below.
2. In the **server root shell**, install Caddy from its [official repository](https://caddyserver.com/docs/install). Generate a strong, unique demo password and store it in a password manager. The command prompts for it.

```bash
cd /opt/pilot
bash ops/https.sh
caddy hash-password
cp ops/Caddyfile /etc/caddy/Caddyfile
nano /etc/caddy/Caddyfile
```

3. Replace `demo.example.org` with the real domain and `REPLACE_WITH_HASH` with the complete printed hash. Keep the username `aditya` or change it. Save the file. Never place the plaintext password in the configuration. See [Caddy basic authentication](https://caddyserver.com/docs/caddyfile/directives/basic_auth).
4. Validate the configuration. Open only TCP 80 and 443 for public web traffic in Lightsail, then reload Caddy.

```bash
caddy validate --config /etc/caddy/Caddyfile
systemctl reload caddy
journalctl -u caddy -n 25 --no-pager
```

5. From the **laptop**, verify HTTPS after certificate issuance. curl prompts for the password on commands using `-u aditya`.

```bash
SITE=https://demo.yourdomain.org
curl -sS -o /dev/null -w '%{http_code}\n' "$SITE/ui/"
curl -fsS -u aditya "$SITE/tenders/search?q=Cloud"
curl -sS -u aditya -X POST -o /dev/null -w '%{http_code}\n' "$SITE/tenders"
```

Expected results in order are **401**, JSON containing the demo tender, then **405**. If any check fails, close public web access until corrected. Open `/ui/` in a private browser window, sign in and search. Share the URL and password through separate channels with intended reviewers. Rotate it afterwards. This shared demo login is inadequate for confidential data, individual permissions or formal approvals.

## 17. Release and recovery

### First supervised release drill

1. Change the visible demo heading in `frontend/main.tsx` on a new branch. Run `bash ops/check.sh`. Commit, push, open a pull request, review the checks and merge to main.
2. Run the manual `DEPLOY` workflow. Record the package digest. On the server wait for the timer or run `systemctl start pilot.service`. Check `cat current`, `bash ops/dc ps` and `journalctl -u pilot.service -n 30 --no-pager`. Confirm the new heading and the old sample record both appear.
3. With two healthy releases saved, practise returning to the previous application. Run these commands in the **server root shell**.

```bash
cd /opt/pilot
cat current previous
bash ops/release.sh rollback
cat current
curl -fsS 'http://127.0.0.1:8000/tenders/search?q=Cloud'
```

Verify the earlier heading is back. A `HOLD` file prevents the timer from immediately reinstalling the rejected version. Rolling back the image leaves the data in place. If a schema change is incompatible, stop and recover from a tested backup or use a forward migration.

4. To resume, first confirm the approved image is safe or publish a corrected release. Then run the following on the server.

```bash
cd /opt/pilot
rm -f HOLD
systemctl start pilot.service
journalctl -u pilot.service -n 30 --no-pager
cat current
```

### Save and test a database backup

Before each replacement the script saves a PostgreSQL archive under `/opt/pilot/backups/` and checks its contents list. Keep a separate copy away from the server. Use this exercise even if you have only deployed once. The restore goes to a fresh, temporary database. Run each step in order, stopping on any error.

```bash
cd /opt/pilot
umask 077
mkdir -p backups
bash ops/dc exec -T db pg_dump -U postgres -d pilot -Fc > backups/mentor.dump
bash ops/dc exec -T db pg_restore --list < backups/mentor.dump | head
TESTDB="restore_check_$(date +%s)"
bash ops/dc exec -T db createdb -U postgres "$TESTDB"
bash ops/dc exec -T db pg_restore -U postgres -d "$TESTDB" --exit-on-error < backups/mentor.dump
bash ops/dc exec -T db psql -U postgres -d "$TESTDB" -c 'SELECT count(*) FROM tenders;'
```

Compare the count with the source. After confirming the name starts with `restore_check_`, remove only the temporary database with `bash ops/dc exec -T db dropdb -U postgres "$TESTDB"`. Do not drop `pilot`. On the **laptop**, copy the archive to private storage outside Git.

```bash
umask 077
ssh -i "$KEY" "$HOST" 'sudo cat /opt/pilot/backups/mentor.dump' > "$HOME/pilot-$(date +%Y%m%d-%H%M%S).dump"
```

Verify the copy against the server’s SHA-256 checksum before decommissioning. Run `sha256sum /opt/pilot/backups/mentor.dump` on Linux and `shasum -a 256 PATH_TO_DOWNLOADED_DUMP` on macOS. Keep the Git commit and image digest with the backup. Review `df -h`, `docker system df` and backup sizes regularly. Retain working rollback images and verified archives. There is no automatic retention policy.

### Troubleshooting

| Symptom | Check and fix |
|---|---|
| Local Docker cannot bind port 8000 | Stop the other development server using it. The checks expect loopback port 8000. |
| Database login fails or vector type is missing | Check `bash ops/dc logs db`. Confirm the original credentials and initialized volume belong together. Bootstrap scripts run only on first initialization. Preserve useful data before repairs. |
| Build cannot find a module | Review `ops/api.in`, rerun `bash ops/lock.sh` and inspect the lockfile diff. Add any newly imported backend files to the explicit Dockerfile copy list. |
| Tests fail on the first pull request | Read the first failing step. Fix the failing test or dependency, then push to the branch. Avoid disabling the gate. |
| GHCR denies access | Check the lowercase image path, package permissions, token expiry and SSO. Log in as the same server user that runs the timer. |
| Workflow is green but UI is unchanged | Compare the digest in `current` with GHCR. Check `HOLD`, timer logs, server disk space and your browser cache. |
| HTTPS fails or Caddy returns 502 | Check DNS, the Lightsail firewall, Caddy logs and `curl -fsS http://127.0.0.1:8000/health` on the server. |
| First release fails | Inspect logs, fix the cause, publish a corrected image, clear `HOLD` and run `bash ops/release.sh` again before enabling the timer. |

### Shut down without leaving charges

For a short pause, `systemctl disable --now pilot.timer` stops release checks. It does not stop billing. When the project ends, verify the off-server backup, remove public DNS records, run `docker logout ghcr.io` as root and revoke the deployment token. With the owner's approval, delete the unused Lightsail instance, release unused static IPs and review disks, snapshots, buckets, DNS and domain renewals. Stopped instances still incur charges. Check Billing again after usage posts. See [Lightsail billing](https://docs.aws.amazon.com/en_en/lightsail/latest/userguide/amazon-lightsail-frequently-asked-questions-faq-billing-and-account-management.html).
