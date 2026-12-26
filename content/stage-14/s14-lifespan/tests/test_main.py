import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from main import make_app


class Pool:
    def __init__(self, name):
        self.name = name
        self.closes = 0

    async def aclose(self):
        self.closes += 1


def test_one_pool_per_start_and_no_early_close():
    opened = []

    async def acquire():
        pool = Pool(f"pool-{len(opened)}")
        opened.append(pool)
        return pool

    app = make_app(acquire)
    assert isinstance(app, FastAPI)
    assert opened == []
    for number in range(2):
        with TestClient(app) as client:
            assert len(opened) == number + 1
            pool = opened[number]
            assert app.state.pool is pool
            for _ in range(2):
                response = client.get("/ready")
                assert response.status_code == 200
                assert response.json() == {"pool": pool.name}
                assert app.state.pool is pool and pool.closes == 0
        assert len(opened) == number + 1
        assert all(p.closes == 1 for p in opened)


def test_exit_after_exception_in_lifespan():
    pool = Pool("temporary")
    error = RuntimeError("failure during lifespan")

    async def acquire():
        return pool

    async def exercise():
        app = make_app(acquire)
        with pytest.raises(RuntimeError) as caught:
            async with app.router.lifespan_context(app):
                assert app.state.pool is pool and pool.closes == 0
                raise error
        assert caught.value is error
        assert pool.closes == 1

    asyncio.run(exercise())


def test_startup_failure_reaches_caller():
    error = RuntimeError("pool unavailable")

    async def acquire():
        raise error

    app = make_app(acquire)
    with pytest.raises(RuntimeError) as caught:
        with TestClient(app):
            pytest.fail("startup should have failed")
    assert caught.value is error
