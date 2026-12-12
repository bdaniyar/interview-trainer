#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
compose=(docker compose -p "pythoria-redis-celery-$$" -f projects/durable_queue/compose.brokers.yml)
cleanup() { "${compose[@]}" down --remove-orphans; }
trap cleanup EXIT
docker compose -f projects/durable_queue/compose.test.yml build api
"${compose[@]}" up -d --wait --wait-timeout 120 redis celery
"${compose[@]}" run --rm --no-deps client python -m queue_app.celery_smoke
