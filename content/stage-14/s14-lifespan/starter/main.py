from contextlib import asynccontextmanager

from fastapi import FastAPI


def make_app(open_pool):
    raise NotImplementedError


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    events = []

    class Pool:
        name = "demo"

        async def aclose(self):
            events.append("close")

    async def open_demo():
        events.append("open")
        return Pool()

    try:
        app = make_app(open_demo)
    except NotImplementedError:
        print("Допиши make_app. Сколько открытий понадобится двум запросам?")
    else:
        with TestClient(app) as client:
            print(client.get("/ready").json())
            print(client.get("/ready").json())
        print(events)
