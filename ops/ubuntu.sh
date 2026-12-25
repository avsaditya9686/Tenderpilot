#!/usr/bin/env bash
# Fresh Ubuntu 24.04 Lightsail server only. Run once with sudo.
set -euo pipefail
source /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 && "$(uname -m)" == x86_64 ]]
apt-get update
apt-get install -y ca-certificates curl gnupg openssl debian-keyring debian-archive-keyring
install -d -m 0755 /etc/apt/keyrings
url=https://download.docker.com/linux/ubuntu
curl -fsSL "$url/gpg" -o /etc/apt/keyrings/docker.asc
chmod 644 /etc/apt/keyrings/docker.asc
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] $url $VERSION_CODENAME stable" > /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker
docker compose version
