#!/usr/bin/env bash
set -euo pipefail
# Run from the repository root. Review changes before committing lockfiles.
docker run --rm -v "$PWD/frontend:/ui" -w /ui node:24-bookworm-slim \
  npm install --package-lock-only --ignore-scripts --no-audit --no-fund
docker run --rm -v "$PWD/ops:/deps:ro" python:3.12-slim sh -ec \
  'pip install -q --disable-pip-version-check -r /deps/api.in >&2 && pip freeze' > ops/api.lock.tmp
test -s ops/api.lock.tmp
mv ops/api.lock.tmp ops/api.lock
