#!/usr/bin/env bash
# Optional foreground scheduler for the private workspace.
set -eu
cd "$(dirname "$0")/.."
while true; do
  ops/private sync || echo 'TED sync failed. Retrying next cycle.' >&2
  sleep 21600
done
