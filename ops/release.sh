#!/usr/bin/env bash
# Ubuntu server only. Run as root from /opt/pilot.
set -euo pipefail
cd /opt/pilot
umask 077
exec 9>deploy.lock
flock -n 9 || exit 0
repo=$(cat image-name)
[[ "$repo" =~ ^ghcr\.io/[a-z0-9.-]+/[a-z0-9_.-]+$ ]] || exit 1
dc() { bash ops/dc "$@"; }
test_live() {
  curl -fsS --max-time 8 http://127.0.0.1:8000/health >/dev/null &&
  curl -fsS --max-time 8 'http://127.0.0.1:8000/tenders/search?limit=1' >/dev/null &&
  curl -fsS --max-time 8 http://127.0.0.1:8000/ui/ | grep -q 'TenderPilot' &&
  curl -fsS --max-time 8 http://127.0.0.1:8000/ui/app.js >/dev/null
}
activate() {
  RELEASE="$1" dc up -d --wait --wait-timeout 150 && test_live
}
old=$(cat current 2>/dev/null || true)
if [[ ${1:-} == rollback ]]; then
  touch HOLD
  target=$(cat previous)
else
  [[ ! -e HOLD ]] || { echo "HOLD exists. Automatic updates are paused."; exit 0; }
  docker pull -q "$repo:approved" >/dev/null
  target=$(docker image inspect "$repo:approved" --format '{{range .RepoDigests}}{{println .}}{{end}}' | grep -F "$repo@" | head -1)
fi
[[ "$target" == "$repo@sha256:"* ]] || exit 1
if [[ "$old" == "$target" ]]; then
  test_live || activate "$old"
  exit 0
fi
if [[ -n "$old" ]]; then
  mkdir -p backups
  dump="backups/$(date -u +%Y%m%dT%H%M%SZ).dump"
  dc exec -T db pg_dump -U postgres -d pilot -Fc > "$dump.tmp"
  test -s "$dump.tmp"
  dc exec -T db pg_restore --list < "$dump.tmp" >/dev/null
  mv "$dump.tmp" "$dump"
fi
if activate "$target"; then
  if [[ -n "$old" ]]; then echo "$old" > previous; fi
  echo "$target" > current.new
  mv current.new current
  echo "Healthy $target"
else
  touch HOLD
  echo 'Deployment failed. Automatic updates paused.' >&2
  if [[ -n "$old" ]]; then
    activate "$old" || { echo 'Recovery failed. Inspect service logs.' >&2; exit 2; }
    echo "Restored $old"
  fi
  exit 1
fi
