#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
compose=(docker compose -p "pythoria-queue-test-$$" -f projects/durable_queue/compose.test.yml)
cleanup() { "${compose[@]}" down --remove-orphans; }
trap cleanup EXIT
"${compose[@]}" build api
"${compose[@]}" up -d --wait db api
if (( $# == 0 )); then
  "${compose[@]}" run --rm tests
else
  "${compose[@]}" run --rm tests pytest -v -p no:cacheprovider "$@"
fi
