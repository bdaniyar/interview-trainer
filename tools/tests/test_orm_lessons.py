"""Exercise the published examples on disposable local databases."""
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from textwrap import indent

import pytest

from backend.app.content import content_repo
from runner.app.main import ExecutionRequest, execute_local


ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS = ROOT / "scripts/booking_migrations"


def run(script):
    return subprocess.run(
        [sys.executable, str(script)], cwd=script.parent, capture_output=True,
        text=True, timeout=20,
    )


@pytest.mark.parametrize(("lesson", "expected"), [
    ("s16-session-get", "True 1\n2"),
    ("s16-selectinload", "[2, 0] 2\nTrue"),
    ("s16-joinedload", "['ready', 'ready']\n[('ready', 2), ('empty', 0)]"),
    ("s16-relationships", "True None\n1 1\n[(207, 1)]"),
    ("s16-session-lifecycle", "0 422 []\n207 201 [207]\n207 409 [207]"),
    ("s16-add-flush-commit-and-refresh", "None\n1\n207\n208\n[]"),
    ("s16-rollback", "нужен rollback\n['a@example.com']"),
    ("s16-explicit-transactions", "[(1, 20), (2, 5)]"),
    ("s16-n-plus-1", "[2, 0] 3\n[2, 0] 2"),
    ("s17-autogenerate", "['add_column', 'remove_column']\nApril"),
    ("s17-data-migrations", "1\n0\n['arun', 'keep']"),
])
def test_lesson_output(tmp_path, lesson, expected):
    path = ROOT / "content" / f"stage-{lesson[1:3]}" / lesson / "lesson.md"
    source = path.read_text(encoding="utf-8").split("## Примеры кода", 1)[1]
    script = tmp_path / "example.py"
    script.write_text(re.search(r"```python\n(.*?)\n```", source, re.S).group(1), encoding="utf-8")
    result = run(script)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == expected


@pytest.mark.parametrize("split_commits", [False, True], ids=["solution", "two-commits"])
def test_transfer_check_requires_atomicity(tmp_path, split_commits):
    lesson = ROOT / "content/stage-16/s16-explicit-transactions"
    shutil.copytree(lesson / "tests", tmp_path / "tests")
    main = tmp_path / "main.py"
    if split_commits:
        main.write_text("""def transfer(session, source, target, amount):
    if amount <= 0 or amount > source.balance:
        raise ValueError
    source.balance -= amount
    session.commit()
    target.balance += amount
    session.commit()
""", encoding="utf-8")
    else:
        shutil.copyfile(lesson / "solution/main.py", main)

    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
        cwd=tmp_path, capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == (1 if split_commits else 0), result.stdout + result.stderr
    if split_commits:
        assert "test_credit_failure_rolls_back_debit" in result.stdout
        assert "(17, 5)" in result.stdout


def test_revision_path_with_old_booking(tmp_path):
    lab = shutil.copytree(MIGRATIONS, tmp_path / "lab", ignore=shutil.ignore_patterns("__pycache__"))
    result = run(lab / "verify.py")
    assert result.returncode == 0, result.stderr
    before = "bookings ['id', 'room'] [(1, 207)]"
    added = "note ['id', 'room', 'note'] [(1, 207, None)]"
    edited = "note ['id', 'room', 'note'] [(1, 207, 'late')]"
    assert result.stdout.splitlines() == [before, added, edited, before, added]

    # A downgrade that only moves the version pointer must fail the exercise.
    revision = lab / "versions/002_note.py"
    source = revision.read_text(encoding="utf-8")
    revision.write_text(source.replace('op.drop_column("bookings", "note")', 'pass'), encoding="utf-8")
    result = run(lab / "verify.py")
    assert result.returncode != 0
    assert "Expected bookings" in result.stderr


# GitHub's Ubuntu image ships a local server. Exercise both dialects there.
# Elsewhere, opt into the same socket-only Check with PostgreSQL 17 on PATH:
# PYTHORIA_ORM_POSTGRES=1 python -m pytest tools/tests/test_orm_lessons.py -k orm_check
ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"
DIALECTS = ["sqlite"]
if ACTIONS or os.environ.get("PYTHORIA_ORM_POSTGRES") == "1":
    DIALECTS.append("postgresql")


@pytest.fixture(scope="module", params=DIALECTS)
def orm_backend(request):
    if request.param == "sqlite":
        yield {}
        return

    # Never use an existing server, environment DSN or the application's data.
    env = {key: value for key, value in os.environ.items() if not key.startswith("PG")}
    if ACTIONS:
        # Ubuntu 24.04 provides 16 by default. Prefer 17 when installed.
        for version in ("17", "16"):
            bindir = Path("/usr/lib/postgresql") / version / "bin"
            if (bindir / "initdb").is_file():
                env["PATH"] = str(bindir) + os.pathsep + env["PATH"]
                break
    with tempfile.TemporaryDirectory(prefix="orm-") as directory:
        data = Path(directory) / "data"
        subprocess.run(
            ["initdb", "-D", data, "--auth-local=peer", "--auth-host=reject",
             "--no-locale", "-E", "UTF8"], check=True, env=env,
        )
        assert (data / "PG_VERSION").read_text().strip() in ({"16", "17"} if ACTIONS else {"17"})
        ctl = ["pg_ctl", "-D", data, "-w"]
        options = f"-c listen_addresses='' -c unix_socket_permissions=0700 -k {shlex.quote(directory)}"
        subprocess.run(
            [*ctl, "-l", Path(directory) / "server.log", "-o", options, "start"],
            check=True, env=env,
        )
        try:
            subprocess.run(["createdb", "-h", directory, "orm_checks"], check=True, env=env)
            # Parametrize the engine fixture only in the temporary Check directory.
            # The same tests, setup and assertions run on both dialects.
            yield {"tests/conftest.py": f"""
from sqlalchemy import create_engine

def pytest_generate_tests(metafunc):
    if 'engine' in metafunc.fixturenames:
        engine = create_engine('postgresql+psycopg:///orm_checks', connect_args={{'host': {directory!r}}})
        metafunc.parametrize('engine', [engine], ids=['postgresql'])
"""}
        finally:
            subprocess.run([*ctl, "-m", "fast", "stop"], check=True, env=env)


def run_orm_check(slug, backend, source, *, counter_test=None):
    tests = {**content_repo.hidden_tests(slug), **backend}
    target = "tests"
    if counter_test:
        target = "tests/test_counter.py"
        tests[target] = counter_test
    result = execute_local(ExecutionRequest(
        mode="check", files={"main.py": source}, tests=tests,
        command=["pytest", "-v", "--tb=short", "-p", "no:cacheprovider", target],
    ))
    failures = {
        test["name"].partition("[")[0] for test in result["tests"]
        if test["status"] == "failed"
    }
    assert result["tests_total"] > 0, result
    assert result["exit_code"] == (1 if failures else 0), result
    assert result["tests_passed"] + len(failures) == result["tests_total"], result
    if backend:
        assert all(case["name"].endswith("[postgresql]") for case in result["tests"]), result
    if counter_test:
        assert not failures, result["stdout"]
    return failures


@pytest.mark.parametrize("slug", ["s16-session-get", "s16-selectinload"])
def test_orm_check_reference_and_starter(orm_backend, slug):
    assert not run_orm_check(slug, orm_backend, content_repo.solution_files(slug)["main.py"])
    assert run_orm_check(slug, orm_backend, content_repo.starter_files(slug)["main.py"])


CACHED = "test_cached_item_reloads_only_after_expiration"
MISSING = "test_missing_item_needs_one_read"
CHILD = "test_child_select_uses_parent_keys"
COUNT = "test_empty_project_survives_and_tasks_are_ready_after_close"


@pytest.mark.parametrize(("body", "failures"), [
    pytest.param("return session.get(entity=model, ident=object_id)", set(), id="named-get"),
    pytest.param("return session.scalar(select(model).where(model.id == object_id))",
                 {CACHED}, id="explicit-select"),
    pytest.param("return session.get(model, object_id, populate_existing=True)",
                 {CACHED}, id="forced-refresh"),
    pytest.param("session.scalar(select(model.id).where(model.id == object_id).cte().select())\n"
                 "return session.get(model, object_id)", {CACHED, MISSING}, id="extra-cte"),
    pytest.param("return session.get(model, object_id) or session.get(model, object_id)",
                 {MISSING}, id="double-get-on-miss"),
])
def test_orm_check_get(orm_backend, body, failures):
    source = ("from sqlalchemy import select\n\n"
              "def get_or_none(session, model, object_id):\n" + indent(body, "    "))
    assert run_orm_check("s16-session-get", orm_backend, source) == failures


@pytest.mark.parametrize(("body", "failures"), [
    pytest.param("return select(Project).order_by(Project.id.asc())"
                 ".options(Load(Project).selectinload(Project.tasks))", set(), id="load-asc"),
    pytest.param("ids = select(Project.id).cte()\n"
                 "return select(Project).join(ids, ids.c.id == Project.id)"
                 ".options(selectinload(Project.tasks)).order_by(Project.id)", set(), id="cte"),
    pytest.param("return select(Project).options(subqueryload(Project.tasks)).order_by(Project.id)",
                 {CHILD}, id="subquery-instead-of-in"),
    pytest.param("return select(Project).options(selectinload(Project.tasks))"
                 ".order_by(Project.id).execution_options(yield_per=1)",
                 {COUNT, CHILD}, id="extra-child-query"),
])
def test_orm_check_selectinload(orm_backend, body, failures):
    source = ("from sqlalchemy import select\n"
              "from sqlalchemy.orm import Load, selectinload, subqueryload\n\n"
              "def projects_with_tasks(Project):\n" + indent(body, "    "))
    assert run_orm_check("s16-selectinload", orm_backend, source) == failures


@pytest.mark.parametrize("with_cte", [False, True], ids=["plain", "cte"])
def test_orm_check_from_statement_extra_read_on_miss(orm_backend, with_cte):
    sql = "SELECT id FROM items WHERE id = :key"
    if with_cte:
        sql = "WITH src AS (SELECT id FROM items) SELECT id FROM src WHERE id = :key"
    source = f"""from sqlalchemy import select, text

def get_or_none(session, model, object_id):
    item = session.get(model, object_id)
    if item is not None:
        return item
    query = select(model).from_statement(text({sql!r}))
    return session.scalar(query, {{"key": object_id}})
"""
    assert run_orm_check("s16-session-get", orm_backend, source) == {MISSING}


@pytest.mark.parametrize("with_cte", [False, True], ids=["plain", "cte"])
def test_orm_check_from_statement_selectinload(orm_backend, with_cte):
    sql = "SELECT id FROM projects ORDER BY id"
    if with_cte:
        sql = "WITH src AS (SELECT id FROM projects) SELECT id FROM src ORDER BY id"
    source = f"""from sqlalchemy import select, text
from sqlalchemy.orm import selectinload

def projects_with_tasks(Project):
    return select(Project).options(selectinload(Project.tasks)).from_statement(text({sql!r}))
"""
    assert not run_orm_check("s16-selectinload", orm_backend, source)


@pytest.mark.parametrize("slug", ["s16-session-get", "s16-selectinload"])
def test_orm_check_counts_only_reads(orm_backend, slug):
    counter_test = """
from sqlalchemy import Integer, literal, select, text
from sqlalchemy.orm import DeclarativeBase, Session, mapped_column
from test_main import capture_reads, engine

class Base(DeclarativeBase):
    pass

class Probe(Base):
    __tablename__ = "probe"
    id = mapped_column(Integer, primary_key=True)

def test_reads(engine):
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE TEMP TABLE probe (id INTEGER PRIMARY KEY)")
        conn.exec_driver_sql("INSERT INTO probe VALUES (1)")
        reads = capture_reads(engine)
        assert conn.scalar(select(1)) == 1
        assert len(reads) == 1
        service = "PRAGMA user_version" if engine.dialect.name == "sqlite" else "SHOW server_version"
        conn.exec_driver_sql(service).all()
        assert len(reads) == 1
        assert conn.scalar(select(literal(2).label("value")).cte().select()) == 2
        assert len(reads) == 2
        conn.exec_driver_sql("WITH ids AS (SELECT 1) UPDATE probe SET id = 2 RETURNING id").all()
        assert len(reads) == 2
        assert conn.scalar(text("/* plain */ SELECT 3")) == 3
        assert len(reads) == 3
        conn.exec_driver_sql("SAVEPOINT nested")
        conn.exec_driver_sql("RELEASE SAVEPOINT nested")
        assert len(reads) == 3
        assert conn.exec_driver_sql("/* outer */ WITH t AS (SELECT 4) SELECT * FROM t").scalar() == 4
        assert len(reads) == 4
        assert conn.scalar(text("-- prefix\\nWITH t AS (SELECT 5) SELECT * FROM t")) == 5
        assert len(reads) == 5
        with Session(conn) as session:
            update = text("WITH src AS (SELECT 3 AS n) UPDATE probe SET id = (SELECT n FROM src) RETURNING id")
            assert session.scalar(select(Probe).from_statement(update)).id == 3
            assert len(reads) == 5
"""
    source = content_repo.solution_files(slug)["main.py"]
    run_orm_check(slug, orm_backend, source, counter_test=counter_test)
