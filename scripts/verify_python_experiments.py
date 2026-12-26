"""Compare the frontend model with Python 3.12. Run from any directory with Node >=22.13."""

import asyncio
import itertools
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from time import perf_counter

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"

# Import the very same pure module the browser uses. No built site, network or npm install.
MODEL = """
import { readFileSync } from 'node:fs';
import { callState, copyState, timeline } from './app/experiments/python/model.ts';
const data = JSON.parse(readFileSync(0, 'utf8'));
console.log(JSON.stringify({
  copies: data.copies.map(({input, step}) => {
    const {a, b} = copyState(input, step);
    return [a, b, a === b, a[0] === b[0]];
  }),
  calls: data.calls.map(({input, step}) => {
    const {objects, records} = callState(input, step);
    return [objects, records.map(r => [r.ref, r.printed, r.current])];
  }),
  waits: data.waits.map(timeline)
}));
"""


def copies():
    targets = ["outer", "inner"]
    for binding, first, second in itertools.product(["alias", "shallow", "deep"], targets, [*targets, "skip"]):
        options = dict(binding=binding, first=first, second=second)
        a = [[1, 2], 3]
        b = a if binding == "alias" else a.copy() if binding == "shallow" else deepcopy(a)
        for step, target in enumerate([None, first, second], 1):
            if target == "skip":
                break
            if target == "inner":
                b[0].append(step + 2)
            elif target == "outer":
                b.append(step + 2)
            yield dict(input=options, step=step), deepcopy([a, b, a is b, a[0] is b[0]])


def defaults():
    for value, explicit, count in itertools.product(["[]", "None"], [False, True], range(2, 5)):
        options = dict(bucket=value, explicit=explicit, calls=count)

        def add(x, bucket=[] if value == "[]" else None):
            if bucket is None:
                bucket = []
            bucket.append(x)
            return bucket

        saved = add.__defaults__[0]
        objects = [saved] if saved is not None else []
        records = []
        yield dict(input=options, step=1), deepcopy([objects, records])
        for x in range(1, count + 1):
            result = add(x, []) if explicit and x == 2 else add(x)
            if not any(result is item for item in objects):
                objects.append(result)
            ref = next(i for i, item in enumerate(objects, 1) if result is item)
            records.append([ref, result.copy(), result])
            yield dict(input=options, step=x + 1), deepcopy([objects, records])


async def check_waits(delays, model):
    # The lesson uses real asyncio.sleep. Assert overlap and ordering, never a wall-clock limit.
    async def read(job):
        events.append(("start", job))
        await asyncio.sleep(delays[job] / 10)
        events.append(("end", job))
        return job

    events = []
    start = perf_counter()
    sequential = [await read(job) for job in delays]
    elapsed = perf_counter() - start
    assert events == [(kind, job) for job in delays for kind in ("start", "end")], events
    events.clear()
    start = perf_counter()
    result = await asyncio.gather(*(read(job) for job in delays))
    concurrent = perf_counter() - start
    assert result == model["results"] == sequential
    assert all(kind == "start" for kind, _ in events[:3]), events
    # For equal delays compare the group, not the order within the group.
    done = [job for kind, job in events if kind == "end"]
    for event in model["events"]:
        if group := event["done"]:
            assert set(done[:len(group)]) == set(group), (events, group)
            del done[:len(group)]
    assert not done
    assert model["sum"] == sum(delays.values())
    assert model["longest"] == max(delays.values())
    print(f"{delays} · await {elapsed:.3f} s · gather {concurrent:.3f} s · {events[3:]} · {result}")


async def main():
    copy_cases, copy_results = zip(*copies())
    call_cases, call_results = zip(*defaults())
    waits = [dict(A=4, B=2, C=3), dict(A=1, B=1, C=1), dict(A=1, B=3, C=2)]
    cases = dict(copies=copy_cases, calls=call_cases, waits=waits)
    output = subprocess.run(
        ["node", "--experimental-strip-types", "--input-type=module", "-e", MODEL],
        cwd=FRONTEND, input=json.dumps(cases), capture_output=True, text=True,
    )
    if output.returncode:
        sys.exit(output.stderr)
    actual = json.loads(output.stdout)
    for name, expected in [("copies", copy_results), ("calls", call_results)]:
        for case, value, prediction in zip(cases[name], expected, actual[name], strict=True):
            assert value == prediction, (case, value, prediction)
        print(f"Python {sys.version.split()[0]} · {name} · {len(expected)} snapshots matched")
    for inputs, trace in zip(waits, actual["waits"], strict=True):
        await check_waits(inputs, trace)


if __name__ == "__main__":
    asyncio.run(main())
