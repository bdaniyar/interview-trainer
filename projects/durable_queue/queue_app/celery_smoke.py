"""Short Stage 19–20 lab. Two real Redis clients and a separate Celery worker."""

import os
from uuid import uuid4

from redis import Redis

from .celery_demo import retry_once, sum_squares


def cache_race():
    # The local variable stands in for the committed room price in the database.
    url = os.environ["REDIS_URL"]
    key = f"room:7:{uuid4().hex}"
    with Redis.from_url(url, socket_timeout=2) as reader, Redis.from_url(
        url, socket_timeout=2
    ) as writer:
        try:
            price = 100
            assert reader.get(key) is None
            pending = price
            price = 120
            writer.delete(key)
            reader.set(key, pending, ex=60)
            cached = int(writer.get(key))
            assert cached == 100 and 0 < writer.ttl(key) <= 60
            print(f"source={price} cache={cached}")
        finally:
            writer.delete(key)


def main():
    cache_race()
    direct = sum_squares.delay(10)
    try:
        result = direct.get(timeout=20)
        assert result == 385
        print(f"sum_squares(10)={result}")
    finally:
        direct.forget()
    retried = retry_once.delay(3)
    try:
        result = retried.get(timeout=20)
        assert result == {"retries": 1, "value": 14}
        print(f"retries={result['retries']} value={result['value']}")
    finally:
        retried.forget()


if __name__ == "__main__":
    main()
