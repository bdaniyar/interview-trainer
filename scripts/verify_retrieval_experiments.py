"""Compare the offline TypeScript calculations with the four Python lessons.

Run from the repository with Python 3.12 and Node >= 22.13. No services needed.
"""
import json
from itertools import product
from math import acos, degrees, isclose
from pathlib import Path
import runpy
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
NODE = """
import { pack, compare, split, quote, fuse } from './frontend/app/experiments/retrieval/model.ts';
import { readFileSync } from 'node:fs';
const [budgets, vectors, texts, searches] = JSON.parse(readFileSync(0, 'utf8'));
console.log(JSON.stringify([
  budgets.map(pack), vectors.map(compare),
  texts.map(item => split(item).map(span => [span.start, span.end, quote(item.text, span)])),
  searches.map(item => fuse(item).map(row => [row.id, row.score])),
]));
"""


def lesson(slug):
    directory, = (ROOT / "content").glob(f"ai-stage-*/{slug}")
    sys.path.insert(0, str(directory / "starter"))
    try:
        return runpy.run_path(str(directory / "solution/main.py"))
    finally:
        sys.path.pop(0)


def verify():
    context = lesson("ai02-context-window-budget")
    from fixtures import Block
    vectors = lesson("ai06-cosine-similarity")
    chunk = lesson("ai06-chunking-and-provenance")["chunk_text"]
    rrf = lesson("ai06-hybrid-and-rerank")["rrf"]
    budgets = [dict(window=w, reserve=r, history=h, sources=s)
               for w, r, h, s in product([12, 18, 24, 40], [0, 8, 12], [3, 5, 6, 12], [2, 3, 9])]
    pairs = [dict(q=dict(x=x, y=y), d=dict(x=a, y=b)) for (x, y), (a, b) in product(
        [(2, 0), (3, 4), (-3, -4), (0, 0)], [(6, 0), (0, 3), (-6, 0), (-3, 4), (0, 0)])]
    passages = [dict(text=text, size=size, overlap=overlap) for text in ["", "зал в 10", "🌙е\u0308  A🌍"]
                for size in (1, 3, 5, 10) for overlap in range(size)]
    searches = [dict(lexical=list(a), semantic=list(b), k=k)
                for a, b in [("AB", "CB"), ("ADFB", "CEB"), ("BBCA", "CCCBA")]
                for k in (1, 2, 5, 60)]
    result = subprocess.run(
        ["node", "--experimental-strip-types", "--input-type=module", "-e", NODE],
        cwd=ROOT, input=json.dumps([budgets, pairs, passages, searches]), check=True,
        text=True, capture_output=True,
    )
    packed, angles, slices, rankings = json.loads(result.stdout)
    for p, actual in zip(budgets, packed, strict=True):
        history = Block("t", ("call", "reply"), p["history"], priority=2)
        sources = Block("t", ("sources",), p["sources"], priority=1)
        blocks = [Block(None, ("policy",), 3, True), history, sources, Block("t", ("question",), 4, True)]
        try:
            kept = context["select_context"](blocks, "t", p["window"], p["reserve"], 4)
        except ValueError:
            assert actual["available"] < 0, p
        else:
            assert (history in kept, sources in kept) == (actual["keepHistory"], actual["keepSources"]), p
            assert p["window"] - p["reserve"] - 4 - sum(b.tokens for b in kept) == actual["free"], p
    for p, actual in zip(pairs, angles, strict=True):
        a, b = [tuple(value.values()) for value in p.values()]
        try:
            expected = vectors["cosine"](a, b)
        except ValueError:
            assert actual["angle"] is None and actual["cosine"] is None, p
        else:
            assert vectors["dot"](a, b) == actual["dot"], p
            assert isclose(expected, actual["cosine"], abs_tol=1e-12), p
            assert isclose(degrees(acos(expected)), actual["angle"], abs_tol=1e-6), p
    for p, actual in zip(passages, slices, strict=True):
        refs = chunk("local", 1, **p)
        assert [[row.start, row.end, row.text] for row in refs] == actual, p
    for p, actual in zip(searches, rankings, strict=True):
        expected = rrf([p["lexical"], p["semantic"]], rank_constant=p["k"])
        assert [list(row) for row in expected] == actual, p
    print(f"Verified {len(packed)} budgets, {len(angles)} vector pairs, "
          f"{len(slices)} passages, {len(rankings)} rankings.")


if __name__ == "__main__":
    verify()
