"""A new input must change the result for the reason the learner predicts."""
from pathlib import Path

import pytest

from runner.app.main import ExecutionRequest, execute_local
from tools.lesson_markdown import fenced_blocks, public_markdown, sections


CONTENT = Path(__file__).resolve().parents[2] / "content"


def starter(slug):
    directory = CONTENT / f"stage-{slug[1:3]}" / slug
    code = (directory / "starter/main.py").read_text()
    practice = next(s.body for s in sections((directory / "lesson.md").read_text()) if s.title == "Практика")
    assert code in [src for lang, src, _ in fenced_blocks(public_markdown(practice)) if lang == "python"]
    return code


def run(code):
    result = execute_local(ExecutionRequest(
        mode="run", files={"main.py": code}, command=["python", "main.py"],
    ))
    assert result["exit_code"] == 0, result
    return result["stdout"].splitlines()


@pytest.mark.parametrize(("slug", "before", "after", "original", "changed"), [
    ("s01-hashability", "(2, [3])", "(2, (3,))",
     ["(2, 3) склад", "[2, 3] TypeError", "(2, [3]) TypeError"],
     ["(2, 3) склад", "[2, 3] TypeError", "(2, (3,)) None"]),
    ("s01-assignment-aliases-and-nested-mutation", "[[0, 0] for _ in range(2)]", "[[0, 0]] * 2",
     ["[[0, 9], [0, 0]]", "False"], ["[[0, 9], [0, 9]]", "True"]),
    ("s01-numbers-strings-bytes-and-encoding", "4.20", "4.25",
     ["8 11", "Чек 9.70"], ["8 11", "Чек 9.75"]),
    ("s02-list", "snapshot = events[:]", "snapshot = [event[:] for event in events]",
     ["[['created', 'paid']]", "[['created', 'paid'], ['sent']]", "True"],
     ["[['created']]", "[['created', 'paid'], ['sent']]", "False"]),
    ("s02-tuple", '["read"]', '["read", "send"]',
     ["('db.local', 5432, ['read', 'write'])", "connection-1"],
     ["('db.local', 5432, ['read', 'send', 'write'])", "connection-1"]),
    ("s02-choosing-a-collection", "[5, 3, 5]", "[5, 3, 5, 3]", ["3 2 2"], ["4 2 2"]),
    ("s03-global-and-nonlocal", "second = make_counter()", "second = first",
     ["1 2 1 3"], ["1 2 3 4"]),
    ("s03-multiple-decorators-and-order", "@log\n@cache", "@cache\n@log",
     ["запрос 7", "расчёт 7", "70", "запрос 7", "70"], ["запрос 7", "расчёт 7", "70", "70"]),
    ("s04-generator-expression-vs-list-comprehension", "print(list(lazy))", "",
     ["compute 1", "compute 2", "[1, 4]", "compute 1", "1", "compute 2", "[4]"],
     ["compute 1", "compute 2", "[1, 4]", "compute 1", "1"]),
    ("s04-raising-and-re-raising", 'load_id("x")', 'load_id("12")',
     ["invalid id", "caller decides"], ["12"]),
    ("s04-contextlib-contextmanager", "        raise\n", "",
     ["open db", "invalid data", "close db", "caller handled error"],
     ["open db", "invalid data", "close db"]),
])
def test_independent_variation(slug, before, after, original, changed):
    code = starter(slug)
    assert code.count(before) == 1
    assert run(code) == original
    assert run(code.replace(before, after)) == changed


def test_explicit_raise_adds_frame_without_changing_the_exception_type():
    code = starter("s04-raising-and-re-raising").replace("except ValueError:", "except ValueError as exc:")
    code = code.replace('print("caller decides")', '''import traceback
    print([f.name for f in traceback.extract_tb(exc.__traceback__)].count("load_id"))''')
    assert run(code)[-1] == "1"
    assert run(code.replace("        raise\n", "        raise exc\n"))[-1] == "2"
