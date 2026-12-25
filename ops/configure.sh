#!/usr/bin/env bash
set -euo pipefail
umask 077
set -C
{
  printf 'ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 24)"
  printf 'APP_PASSWORD=%s\n' "$(openssl rand -hex 24)"
} > ops/.env
