#!/usr/bin/env bash
# Optional. Run once on the new Ubuntu host after configuring DNS.
set -euo pipefail
base=https://dl.cloudsmith.io/public/caddy/stable
key=/usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -fsSL "$base/gpg.key" | gpg --dearmor -o "$key"
curl -fsSL "$base/debian.deb.txt" -o /etc/apt/sources.list.d/caddy-stable.list
chmod 644 "$key" /etc/apt/sources.list.d/caddy-stable.list
apt-get update
apt-get install -y caddy
