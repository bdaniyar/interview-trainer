#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
project="pythoria-architecture-$(python3 -c 'from uuid import uuid4; print(uuid4().hex)')"
export PYTHORIA_TEST_IMAGE="$project:test"
compose=(docker compose -p "$project" -f projects/architecture_lab/compose.test.yml)
cleanup() {
  "${compose[@]}" down
  docker image rm --no-prune "$PYTHORIA_TEST_IMAGE" >&2
}
"${compose[@]}" build orders
trap cleanup EXIT
"${compose[@]}" up -d --wait db orders notifications monolith
"${compose[@]}" run --rm tests pytest -q -p no:cacheprovider tests "$@"
