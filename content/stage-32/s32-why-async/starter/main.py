import asyncio

async def main() -> None:
    waiting = asyncio.Event()
    release_io = asyncio.Event()
    actions = []

    async def slow_request() -> None:
        actions.append("db-wait")
        waiting.set()
        await release_io.wait()
        actions.append("db-done")

    async def fast_request() -> None:
        await waiting.wait()
        actions.append("another-request")
        release_io.set()

    await asyncio.gather(slow_request(), fast_request())
    assert actions == ["db-wait", "another-request", "db-done"]
    print(actions)

asyncio.run(main())
