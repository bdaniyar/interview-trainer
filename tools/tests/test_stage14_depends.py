"""Run the published Check against synthetic solutions for lesson 14.8."""
from pathlib import Path

from runner.app.main import ExecutionRequest, execute_local


LESSON = Path(__file__).resolve().parents[2] / "content/stage-14/s14-dependency-injection-with-depends"
ASYNC_SOLUTION = """
from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()

async def require_admin(role: str | None = Header(None, alias="X-Role")):
    if role != "admin":
        raise HTTPException(403)

@app.get("/admin", dependencies=[Depends(require_admin)])
async def admin():
    return {"role": "admin"}
"""
HANDLER_ONLY = """
from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()

def require_admin(x_role: str | None = Header(None)):
    return x_role

@app.get("/admin")
def admin(role=Depends(require_admin)):
    if role != "admin":
        raise HTTPException(403)
    return {"role": role}
"""


def failed_checks(source):
    result = execute_local(ExecutionRequest(
        mode="check",
        files={"main.py": source},
        tests={"tests/test_main.py": (LESSON / "tests/test_main.py").read_text()},
        command=["pytest", "-v", "--tb=short", "-p", "no:cacheprovider", "tests"],
    ))
    output = result["stdout"] + result["stderr"]
    failures = {test["name"] for test in result["tests"] if test["status"] == "failed"}
    assert result["tests_total"] > 0, output
    assert result["exit_code"] == (1 if failures else 0), output
    return failures


def test_accepts_sync_and_async_dependencies():
    assert not failed_checks((LESSON / "solution/main.py").read_text())
    assert not failed_checks(ASYNC_SOLUTION)


def test_rejects_editor_access():
    source = ASYNC_SOLUTION.replace('role != "admin"', 'role not in ("admin", "editor")')
    assert failed_checks(source) == {"test_editor_denied", "test_require_admin_on_independent_route"}


def test_rejects_role_check_only_in_handler():
    assert failed_checks(HANDLER_ONLY) == {"test_require_admin_on_independent_route"}
