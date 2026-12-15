"""Stage 5. Run each editor example and verify a change to its state or dispatch."""

from pathlib import Path
import re

import pytest

from runner.app.main import ExecutionRequest, execute_local


ROOT = Path(__file__).resolve().parents[2] / "content" / "stage-05"


def run(code):
    result = execute_local(ExecutionRequest(
        mode="run", files={"main.py": code}, command=["python", "main.py"],
    ))
    assert result["exit_code"] == 0, result["stderr"]
    return result["stdout"].splitlines()


@pytest.mark.parametrize(("slug", "output", "before", "after", "changed"), [
    ("class-instance-and-attributes", ["a@example.com account User"],
     'user = User("a@example.com")', 'user = User("b@example.com")\nUser.kind = "guest"',
     ["b@example.com guest User"]),
    ("instance-vs-class-attributes", ["[1] [] False"],
     "Cart(), Cart()", "BadCart(), BadCart()", ["[1] [1] True"]),
    ("methods-and-self", ["2"],
     "print(counter.increment(2))",
     "old = counter\nstep = counter.increment\ncounter = Counter()\nstep(3)\nprint(old.value, counter.value)",
     ["3 0"]),
    ("encapsulation-abstraction-and-polymorphism", ["('Заказ 12 принят',)"],
     "print(notifier.messages())",
     'assert notifier.messages() == ("Заказ 12 принят",)\n'
     'class ConsoleNotifier:\n    def send(self, text):\n        print(text)\nconfirm(ConsoleNotifier(), 12)',
     ["Заказ 12 принят"]),
    ("method-overriding-and-super", ["urgent message: saved"],
     'print(UrgentFormatter().format("saved"))',
     'class AuditFormatter(UrgentFormatter):\n    def format(self, text):\n'
     '        return "[audit] " + super().format(text)\n'
     'for text in ["saved", ""]:\n    print(AuditFormatter().format(text))',
     ["[audit] urgent message: saved", "[audit] urgent message: "]),
    ("mro-and-multiple-inheritance", [
        "['ApiHandler', 'TraceMixin', 'ValidateMixin', 'Handler', 'object']",
        "['trace', 'validate', 'handler']",
    ], "TraceMixin, ValidateMixin, Handler", "TraceMixin, Handler, ValidateMixin", [
        "['ApiHandler', 'TraceMixin', 'Handler', 'ValidateMixin', 'object']",
        "['trace', 'handler']",
    ]),
    ("abstract-base-classes", ["{'id': 1}", "{'id': 99}"],
     'return {"id": item_id}', 'return {1: {"id": 1}}.get(item_id)', ["{'id': 1}", "None"]),
    ("new-vs-init", ["init", "SpecialOrder"],
     "return object.__new__(SpecialOrder)", 'return "missing"', ["str"]),
    ("repr-and-str", ["Задача 7", "[Job(job_id=7)]"],
     "job = Job(7)\nprint(job)", 'job = Job(7)\njob.token = "TEST_TOKEN"\nprint(job)\nprint(repr(job))',
     ["Задача 7", "Job(job_id=7)", "[Job(job_id=7)]"]),
    ("eq-and-hash", ["True", "Aida"],
     "    value: int", "    value: int\n\n    def __hash__(self):\n        return 0\n\n"
     'users = {UserId(7): "Aida", UserId(8): "Dana"}\n'
     'print(len(users), users[UserId(7)], users[UserId(8)])', ["2 Aida Dana", "True", "Aida"]),
])
def test_editor_and_variant(slug, output, before, after, changed):
    folder = ROOT / f"s05-{slug}"
    code = (folder / "starter/main.py").read_text()
    lesson = (folder / "lesson.md").read_text().split("## Примеры кода\n", 1)[1]
    assert re.search(r"```python\n(.*?)```", lesson, re.S)[1] == code
    assert run(code) == output
    assert code.count(before) == 1
    assert run(code.replace(before, after)) == changed


def test_instance_shadowing_then_class_fallback():
    lesson = (ROOT / "s05-class-instance-and-attributes/lesson.md").read_text()
    practice = lesson.split("## Практика\n", 1)[1]
    example = re.search(r"```python\n(.*?)```", practice, re.S)[1]
    assert run(example + "del alice.kind\nprint(alice.kind, bob.kind)") == [
        "staff guest guest", "guest guest",
    ]


def test_roles_are_shared_until_allocated_per_user():
    lesson = (ROOT / "s05-instance-vs-class-attributes/lesson.md").read_text()
    prediction = lesson.split("## Предсказание результата кода\n", 1)[1]
    example = re.search(r"```python\n(.*?)```", prediction, re.S)[1]
    probe = example + "print(a.roles, a.roles is b.roles)\n"
    assert run(probe) == ["['admin']", "['admin'] True"]
    separate = probe.replace("roles = []", "def __init__(self):\n        self.roles = []")
    assert run(separate) == ["[]", "['admin'] False"]
