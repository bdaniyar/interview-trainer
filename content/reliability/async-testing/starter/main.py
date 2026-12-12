import asyncio
from contextlib import suppress


async def probe():
    ready = asyncio.Event()
    stop = asyncio.Event()

    async def worker():
        ready.set()
        await stop.wait()
        return "done"

    task = asyncio.create_task(worker())
    try:
        await asyncio.wait_for(ready.wait(), timeout=1)
        print("ready")
        stop.set()
        result = await asyncio.wait_for(task, timeout=1)
        print(result)
        assert result == "done"
    finally:
        if not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


asyncio.run(probe())
