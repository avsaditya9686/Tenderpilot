#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
ops/private migrate
ops/private expiry --apply
ops/private worker &
worker=$!
trap 'kill "$worker" 2>/dev/null || true' EXIT
ops/private api
