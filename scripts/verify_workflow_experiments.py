"""Check two published examples and the corresponding browser models with CPython and Node."""

from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
NODE = """
import { readFileSync } from 'node:fs';
import { search } from './frontend/app/experiments/workflow/rag.ts';
import { checkpointTrace } from './frontend/app/experiments/workflow/checkpoint.ts';
const [queries, restarts] = JSON.parse(readFileSync(0, 'utf8'));
console.log(JSON.stringify([
  queries.map(query => {
    const {hits, context, remaining, reply} = search(query);
    return [hits.map(row => row.id), context.map(row => row.id), remaining, reply];
  }),
  restarts.map(input => {
    const trace = checkpointTrace(input);
    return [trace.find(f => !f.process).saved, trace.at(-1).resumed, trace.at(-1).live];
  })
]));
"""


def example(slug):
    path, = (ROOT / "content").glob(f"ai-stage-*/{slug}/example.py")
    return subprocess.check_output([sys.executable, str(path)], text=True).splitlines()


def pack(mode, k, budget):
    documents = {"a": "зал 4", "b": "18:00", "c": "2"}
    ranking = {"hit": "bac", "noisy": "abc", "missing": "ac", "denied": "ac"}[mode][:k]
    kept = {}
    for key in ranking:
        size = len(documents[key].encode("utf-8"))
        if size <= budget:
            kept[key] = documents[key]
            budget -= size
    reply = f"{kept['b']} [b]" if "b" in kept else None
    return [list(ranking), list(kept), budget, reply]


# The writer and reader have separate interpreters. Only the JSON file crosses
# the process boundary. This exercise models a serial plan, not LangGraph's API.
WRITE = """
import json
from pathlib import Path
t = {"thread": "T", "next": "retrieve"}
u = {"thread": "U", "fact": "D8", "draft": "День 8", "next": "show"}
for phase in ("early", "saved", "drafted", "done"):
    Path(phase).write_text(json.dumps({"T": t, "U": u}))
    if phase == "early":
        t.update(fact="D3", next="draft")
    elif phase == "saved":
        t.update(draft="День 3", next="show")
    else:
        t.update(next=None)
"""

READ = """
import json, sys
from pathlib import Path
results = []
for item in json.load(sys.stdin):
    snapshots = json.loads(Path(item["stop"]).read_text())
    key = item["source"]
    state = snapshots.get(key)
    resumed = state and state["next"]
    if state:
        state = dict(state)
        while state["next"]:
            if state["next"] == "retrieve":
                state.update(fact="D3", next="draft")
            elif state["next"] == "draft":
                state.update(draft="День " + state["fact"][1:], next="show")
            else:
                state["next"] = None
    results.append([snapshots, resumed, state])
print(json.dumps(results))
"""


def verify():
    queries = [dict(mode=m, k=k, budget=b) for m, k, b in
               product(("hit", "noisy", "missing", "denied"), range(1, 4), range(17))]
    restarts = [dict(stop=stop, source=source) for stop, source in
                product(("early", "saved", "drafted", "done"), ("T", "U", "chat", "other"))]
    actual, traces = json.loads(subprocess.check_output(
        ["node", "--experimental-strip-types", "--input-type=module", "-e", NODE],
        cwd=ROOT, input=json.dumps([queries, restarts]), text=True,
    ))
    assert actual == [pack(**query) for query in queries]
    replies = [actual[queries.index(dict(mode="hit", k=1, budget=b))][-1] for b in (4, 5)]
    assert example("ai06-plain-python-rag") == [
        *(reply or "skip" for reply in replies), f"calls {sum(map(bool, replies))}",
    ]

    with TemporaryDirectory() as directory:
        subprocess.run([sys.executable, "-c", WRITE], cwd=directory, check=True)
        expected = json.loads(subprocess.check_output(
            [sys.executable, "-c", READ], input=json.dumps(restarts), cwd=directory, text=True,
        ))
    assert traces == expected
    snapshot = traces[restarts.index(dict(stop="saved", source="T"))][0]["T"]
    assert example("ai09-checkpoint-persistence") == [
        "chat has fact field False", "{thread} {next} {fact}".format(**snapshot),
    ]
    print(f"OK: {len(queries)} context budgets, {len(restarts)} restarts and two example.py programs")


if __name__ == "__main__":
    verify()
