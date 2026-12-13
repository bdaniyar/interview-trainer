#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
project="pythoria-brokers-$(python3 -c 'from uuid import uuid4; print(uuid4().hex)')"
export PYTHORIA_TEST_IMAGE="$project:test"
compose=(docker compose -p "$project" -f projects/durable_queue/compose.brokers.yml)
cleanup() {
  "${compose[@]}" down
  docker image rm --no-prune "$PYTHORIA_TEST_IMAGE" >&2
}
docker compose -p "$project" -f projects/durable_queue/compose.test.yml build api
trap cleanup EXIT
"${compose[@]}" up -d --wait --wait-timeout 120 redis rabbit kafka celery
"${compose[@]}" run --rm client
python3 projects/durable_queue/check_kafka.py --project-name "$project"
