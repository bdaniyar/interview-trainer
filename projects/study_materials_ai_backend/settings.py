"""Connections and local fixture versions for the P9 project."""

import os

from psycopg import connect
from psycopg.rows import dict_row
from redis import Redis


DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://study:local_p9_only@127.0.0.1/study")
REDIS_URL = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")
BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://127.0.0.1:6379/1")
MODEL_VERSION = os.environ.get("P9_MODEL_REV", "fixture-grounded-v1")
PROMPT_VERSION = "extract-from-authorized-context-v1"
INDEX_VERSION = "lexical-hash-64-v1"
MODELS = {"fixture-grounded-v1", "fixture-grounded-v2", "fixture-regressed-v1"}
FAULTS = os.environ.get("P9_FAULTS", "0") == "1"
QUOTA_PER_MINUTE = int(os.environ.get("P9_QUOTA_PER_MINUTE", "180"))
ACTORS = frozenset({"north-alice", "north-bob", "south-alice"})

if MODEL_VERSION not in MODELS or not 1 <= QUOTA_PER_MINUTE <= 10_000:
    raise ValueError("unsupported P9 configuration")


def db():
    return connect(DATABASE_URL, row_factory=dict_row, connect_timeout=3, options="-c statement_timeout=2500")


def cache():
    return Redis.from_url(REDIS_URL, socket_connect_timeout=2, socket_timeout=2, decode_responses=True)
