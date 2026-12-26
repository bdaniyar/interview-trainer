from contextlib import asynccontextmanager

from fastapi import FastAPI


def make_app(open_pool):
    @asynccontextmanager
    async def lifespan(app):
        pool = await open_pool()
        app.state.pool = pool
        try:
            yield
        finally:
            await pool.aclose()

    app = FastAPI(lifespan=lifespan)

    @app.get("/ready")
    def ready():
        return {"pool": app.state.pool.name}

    return app
