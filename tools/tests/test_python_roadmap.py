"""Verify the worked predictions and the separate exercises for Python stages 3–7."""
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from backend.app.content import content_repo
from runner.app.main import ExecutionRequest, execute_local
from tools.content_quality import lesson_issues
from tools.lesson_markdown import fenced_blocks, public_markdown, sections


def example_and_output(slug):
    lesson = content_repo.lesson(slug)
    reference = content_repo.solution_files(slug)["main.py"] if lesson["has_task"] else ""
    assert not lesson_issues(lesson, lesson["markdown"], lesson["interview"], reference)
    examples = next(s.body for s in sections(lesson["markdown"]) if s.title == "Примеры кода")
    (lang, example, _), (fmt, output, _) = fenced_blocks(examples)
    assert (lang, fmt) == ("python", "text")
    assert output.strip() not in public_markdown(examples)
    return example, output


def run(source):
    result = execute_local(ExecutionRequest(
        mode="run", files={"main.py": source}, command=["python", "main.py"],
    ))
    assert result["exit_code"] == 0, result
    return result["stdout"]


def failures(slug, source):
    result = execute_local(ExecutionRequest(
        mode="check", files={"main.py": source}, tests=content_repo.hidden_tests(slug),
        command=["pytest", "-v", "--tb=short", "-p", "no:cacheprovider", "tests"],
    ))
    assert result["tests_total"] > 0, result
    failed = {case["name"] for case in result["tests"] if case["status"] == "failed"}
    assert result["exit_code"] == (1 if failed else 0), result
    return failed


@pytest.mark.parametrize(("slug", "before", "after", "miss", "demo"), [
    ("s03-method-and-class-decorators", "return method(self, *args, **kwargs)",
     "return method(self, *args)", "test_forwarding_and_separate_instances", "0 [('Job', 'save')]"),
    ("s04-yield-from", "yield from page", "for row in page:\n            yield row",
     "test_close_active_page_with_external_owner", "['ab', 'ab', 0]"),
    ("s05-callable-objects", "size > self.remaining", "size >= self.remaining",
     "test_zero_size_at_zero_limit", "True False True 0"),
    ("descriptors", "self._validate(self._start, value)\n        self._end = value",
     "self._end = value\n        self._validate(self._start, value)",
     "test_invalid_update_preserves_both_boundaries", "20"),
    ("generic", "def take(self) -> T:", "def take(self) -> object:",
     "test_one_parameter_for_both_methods", "0"),
    ("s06-self", "return cls(0)", "return Cursor(0)",
     "test_factory_keeps_subclass_and_independence", "5"),
    ("object-lifetime", "obj is target", "obj == target",
     "test_preserve_equal_but_distinct_and_do_not_clear_data", "2 {'b': [1]}"),
    ("cyclic-gc", "pending = list(roots)", "pending = roots",
     "test_directed_edges_reachable_and_unreachable_cycles", "{'c'}"),
    ("s04-generator-send", "if size is None:", "if not size:",
     "test_accumulate_and_finish", "0 4 7"),
    ("s05-slots", '__slots__ = ("attempt",)', "pass",
     "test_no_dict_or_extra_attributes", "a 2"),
    ("metaclasses", "super().__init_subclass__(**kwargs)", "super().__init_subclass__()",
     "test_chain_and_rejected_registration", "True"),
    ("s05-metaclasses", 'return type(name, (base,), {"table": table})',
     "cls = type(name, (base,), {})\n    cls.table = table\n    return cls",
     "test_table_visible_during_hook_and_base_unchanged", "Bill bills"),
    ("s06-covariance-and-contravariance", "send: Callable[[Refund], str]",
     "send: Callable[[Message], str]", "test_declared_input_and_result_types", "['r7']"),
    ("weak-references", "self._items = WeakValueDictionary()", "self._items = {}",
     "test_no_ownership_and_reloading", "True"),
    ("s07-memory-allocation-basics", "for row in rows:", "for row in list(rows):",
     "test_no_prefetch_and_no_mutation", "[[1, 2], [3]]"),
])
def test_python_roadmap_check(slug, before, after, miss, demo):
    example, expected = example_and_output(slug)
    assert run(example) == expected
    starter = content_repo.starter_files(slug)["main.py"]
    assert run(starter).startswith(expected)
    assert failures(slug, starter)

    reference = content_repo.solution_files(slug)["main.py"]
    guard = 'if __name__ == "__main__":'
    solved = reference + "\n" + guard + starter.split(guard, 1)[1]
    assert run(solved) == expected + demo + "\n"
    assert not failures(slug, solved)
    assert reference.count(before) == 1
    assert miss in failures(slug, reference.replace(before, after))


def test_callable_example_can_be_injected_without_reconstructing_it():
    example, _ = example_and_output("s05-callable-objects")
    namespace = {}
    exec(example, namespace)
    app = FastAPI()

    @app.get("/")
    def included(ok: bool = Depends(namespace["check"])):
        return ok

    with TestClient(app) as client:
        assert client.get("/", params={"code": "kz-7"}).json() is True
        assert client.get("/", params={"code": "kz2-1"}).json() is False
        assert client.get("/").status_code == 422


def test_extra_owner_delays_reclamation():
    example, _ = example_and_output("object-lifetime")
    retained = example.replace("recent.clear()", "saved = recent[0]\nrecent.clear()")
    assert run(retained + "del saved\nprint(watch() is not None)") == "True\nTrue\nFalse\n"


def test_collection_cannot_remove_reachable_cycle():
    example, _ = example_and_output("cyclic-gc")
    retained = example.replace("del job", "pending = [job]\n    del job")
    retained = retained.replace(
        "finally:", "    pending.clear()\n    gc.collect()\n    print(watch() is not None)\nfinally:",
    )
    assert run(retained) == "True\nTrue\nFalse\n"


def test_referencing_an_existing_buffer_avoids_the_large_allocation():
    example, _ = example_and_output("s07-memory-allocation-basics")
    reused = example.replace("bytearray(100_000)", "small[0]")
    assert run(reused + "print(large[0] is small[0])") == "True\nFalse\nTrue\nTrue\n"
