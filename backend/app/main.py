from __future__ import annotations

import asyncio
import shlex
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from sqlalchemy import select
from sqlalchemy.orm import Session

from .check_feedback import backend_feedback
from .content import AI_TRACK, content_repo
from .database import Base, SessionLocal, engine, get_db
from .mentor import Answer, Mentor, MentorGuard, Question
from .models import Attempt, CodeFile, InterviewProgress, LessonProgress, UserState
from .runner_client import execute_in_runner
from .schemas import FilesPayload, InterviewAnswerPayload, PreferencesPayload, RunPayload, TerminalPayload, TheoryPayload
from .sql_content import workspace_kind
from .index_routes import SPECS as INDEX_LESSONS, router as index_router
from .sql_routes import SQLBodyLimit, router as sql_router
from .sql_runner_client import SqlServiceError
from .sql_sessions import SQLSessions
from .sql_check import SQLChecks
from .transaction_routes import TransactionService, LESSONS as TRANSACTION_LESSONS, router as transaction_router


def get_state(db: Session) -> UserState:
    state = db.get(UserState, 1)
    if state is None:
        state = UserState(id=1)
        db.add(state)
        db.flush()
    return state


def get_progress(db: Session, slug: str) -> LessonProgress:
    progress = db.scalar(select(LessonProgress).where(LessonProgress.lesson_slug == slug))
    if progress is None:
        progress = LessonProgress(lesson_slug=slug)
        db.add(progress)
        db.flush()
    return progress


def saved_files(db: Session, slug: str) -> dict[str, str]:
    rows = db.scalars(select(CodeFile).where(CodeFile.lesson_slug == slug)).all()
    return {row.path: row.content for row in rows}


def persist_files(db: Session, slug: str, files: dict[str, str]) -> None:
    existing = {row.path: row for row in db.scalars(select(CodeFile).where(CodeFile.lesson_slug == slug)).all()}
    for path, row in existing.items():
        if path not in files:
            db.delete(row)
    for path, content in files.items():
        row = existing.get(path)
        if row:
            row.content = content
        else:
            db.add(CodeFile(lesson_slug=slug, path=path, content=content))


@asynccontextmanager
async def lifespan(application: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        get_state(db)
        db.commit()
    application.state.mentor = Mentor()
    application.state.sql_sessions = SQLSessions()
    application.state.sql_checks = SQLChecks()
    application.state.transaction_lab = TransactionService(application.state.sql_checks.lock)
    application.state.sql_sessions.start()
    try:
        yield
    finally:
        await application.state.transaction_lab.client.aclose()
        await application.state.sql_sessions.shutdown()


app = FastAPI(title="Pythoria API", version="0.1.0", lifespan=lifespan)
origins = os.getenv("FRONTEND_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
app.add_middleware(SQLBodyLimit)
app.add_middleware(MentorGuard, origins=origins)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(sql_router)
app.include_router(transaction_router)
app.include_router(index_router)


@app.exception_handler(SqlServiceError)
async def sql_error(request, exc):
    return JSONResponse({"error": {"code": exc.code, "message": str(exc)}}, status_code=exc.status)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    if request.url.path.endswith("/api/mentor"):
        # Default FastAPI errors echo invalid fields, including potential secrets.
        return JSONResponse({"detail": "Проверь вопрос, историю и вложения. До 1500 символов в вопросе "
                                       "и до 6000 в коде."}, status_code=422)
    if request.url.path.startswith(("/api/sql/", "/api/transactions/", "/api/index-lab/")):
        return JSONResponse({"error": {"code": "invalid_request", "message": "Некорректные параметры SQL-запроса."}}, status_code=422)
    return await request_validation_exception_handler(request, exc)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "backend"}


def course_summary(modules: list[dict], progress_rows: dict[str, LessonProgress]) -> dict:
    total = completed = 0
    for module in modules:
        for lesson in module["lessons"]:
            progress = progress_rows.get(lesson["slug"])
            lesson["status"] = progress.status if progress else "not_started"
            lesson["theory_completed"] = progress.theory_completed if progress else False
            lesson["task_completed"] = progress.task_completed if progress else False
            total += 1
            completed += int(lesson["status"] == "completed")
    return {"total": total, "completed": completed, "percent": round(completed / total * 100) if total else 0}


@app.get("/api/course")
def get_course(db: Session = Depends(get_db)):
    modules = content_repo.modules()
    ai_modules = content_repo.modules(track=AI_TRACK)
    progress_rows = {row.lesson_slug: row for row in db.scalars(select(LessonProgress)).all()}
    state = get_state(db)
    return {
        "title": "Python Backend Interview Trainer",
        "modules": modules,
        "summary": {
            **course_summary(modules, progress_rows),
            "xp": state.xp,
            "last_opened_lesson": state.last_opened_lesson or modules[0]["lessons"][0]["slug"],
            "theme": state.theme,
        },
        "ai": {
            "modules": ai_modules,
            "summary": course_summary(ai_modules, progress_rows),
            "roadmap": content_repo.ai_roadmap(),
        },
    }


def lesson_workspace(lesson: dict) -> str:
    """Resolve overlapping lab registrations in the same order for API and audit."""
    slug = lesson["slug"]
    kind = workspace_kind(lesson)
    if slug in TRANSACTION_LESSONS:
        kind = "transaction"
    elif lesson["module_slug"] == "stage-11":
        kind = "postgres_examples"
    if slug in INDEX_LESSONS:
        kind = "index"
    if slug == "s11-connection-pooling":
        kind = "project"
    return kind


@app.post("/api/mentor", response_model=Answer)
async def ask_mentor(payload: Question, request: Request):
    metadata, _ = content_repo.lesson_dir(payload.lesson_slug)

    async def disconnected():
        # FastAPI already consumed the JSON body. Wait for the ASGI disconnect without polling.
        while True:
            if (await request.receive())["type"] == "http.disconnect":
                return

    reply = asyncio.create_task(request.app.state.mentor.ask(payload, metadata, lesson_workspace(metadata)))
    closed = asyncio.create_task(disconnected())
    try:
        await asyncio.wait((reply, closed), return_when=asyncio.FIRST_COMPLETED)
        if reply.done():
            return reply.result()
        raise HTTPException(499, "Клиент закрыл соединение.")
    finally:
        # Closing the transport releases the local slot. It cannot undo provider usage.
        reply.cancel()
        closed.cancel()
        await asyncio.gather(reply, closed, return_exceptions=True)


@app.get("/api/lessons/{slug}")
def get_lesson(slug: str, db: Session = Depends(get_db)):
    lesson = content_repo.lesson(slug)
    kind = lesson_workspace(lesson)
    files = saved_files(db, slug)
    if not files:
        files = content_repo.starter_files(slug)
    elif kind == "python" and AI_TRACK not in lesson.get("tracks", []) and (
        lesson.get("has_task") is False or "example_code" in lesson
    ):
        # Returning learners may still have the old note in their saved main.py.
        # Keep the public demo and the graded starter separate from those files.
        starter = content_repo.starter_files(slug)
        if starter.keys() == {"main.py"} and starter["main.py"] != files.get("main.py"):
            if lesson.get("has_task") is True:
                lesson["starter_code"] = starter["main.py"]
            else:
                lesson.setdefault("example_code", starter["main.py"])
    progress = get_progress(db, slug)
    db.commit()
    return {
        **lesson,
        "workspace_kind": kind,
        "files": files,
        "progress": {
            "status": progress.status,
            "theory_completed": progress.theory_completed,
            "task_completed": progress.task_completed,
        },
    }


@app.post("/api/lessons/{slug}/open")
def open_lesson(slug: str, db: Session = Depends(get_db)):
    metadata, _ = content_repo.lesson_dir(slug)
    progress = get_progress(db, slug)
    if progress.status == "not_started":
        progress.status = "in_progress"
    if AI_TRACK not in metadata.get("tracks", []):
        get_state(db).last_opened_lesson = slug
    db.commit()
    return {"status": progress.status}


@app.put("/api/lessons/{slug}/files")
def save_lesson_files(slug: str, payload: FilesPayload, db: Session = Depends(get_db)):
    content_repo.lesson(slug)
    persist_files(db, slug, payload.files)
    db.commit()
    return {"saved": True, "files": len(payload.files)}


@app.post("/api/run")
async def run_code(payload: RunPayload, db: Session = Depends(get_db)):
    content_repo.lesson(payload.lesson_slug)
    if payload.entrypoint not in payload.files or not payload.entrypoint.endswith(".py"):
        raise HTTPException(status_code=400, detail="Выбери существующий Python-файл")
    persist_files(db, payload.lesson_slug, payload.files)
    result = await execute_in_runner(
        {"mode": "run", "files": payload.files, "command": ["python", payload.entrypoint]}
    )
    db.add(
        Attempt(
            lesson_slug=payload.lesson_slug,
            kind="run",
            passed=result["exit_code"] == 0,
            stdout=result.get("stdout", ""),
            stderr=result.get("stderr", ""),
            exit_code=result["exit_code"],
        )
    )
    db.commit()
    return result


@app.post("/api/check")
async def check_code(payload: RunPayload, db: Session = Depends(get_db)):
    lesson = content_repo.lesson(payload.lesson_slug)
    if not lesson["has_task"]:
        raise HTTPException(status_code=409, detail="Задача для этого урока пока не добавлена")
    tests = content_repo.hidden_tests(payload.lesson_slug)
    if not tests:
        raise HTTPException(status_code=409, detail="Hidden tests пока не добавлены")
    ai_task = AI_TRACK in lesson.get("tracks", [])
    persist_files(db, payload.lesson_slug, payload.files)
    result = await execute_in_runner(
        {
            "mode": "check",
            "files": payload.files,
            "tests": tests,
            "command": ["pytest", "-v", "--tb=no", "-p", "no:cacheprovider", "tests"],
        }
    )
    passed = result["exit_code"] == 0 and result.get("tests_total", 0) > 0
    if ai_task:
        passed = passed and result["tests_passed"] == result["tests_total"]
        if result["timed_out"]:
            feedback = "Проверка превысила лимит времени."
        elif passed:
            feedback = "Все сценарии контракта пройдены."
        else:
            feedback = "Контракт проверки не выполнен. Сверь сигнатуру, открытые примеры и граничные случаи в условии."
        result.update(
            stdout=feedback + "\n",
            stderr="",
            tests=[
                {**item, "name": f"Сценарий {index}"}
                for index, item in enumerate(result.get("tests", []), 1)
            ],
        )
    else:
        result = backend_feedback(result, tests, passed)
    progress = get_progress(db, payload.lesson_slug)
    state = get_state(db)
    xp_awarded = 0
    if passed and not progress.task_completed:
        progress.task_completed = True
        progress.status = "completed"
        state.xp += 20
        xp_awarded = 20
    elif not passed and progress.status == "not_started":
        progress.status = "in_progress"
    db.add(
        Attempt(
            lesson_slug=payload.lesson_slug,
            kind="check",
            passed=passed,
            tests_passed=result.get("tests_passed", 0),
            tests_total=result.get("tests_total", 0),
            stdout=result.get("stdout", ""),
            stderr=result.get("stderr", ""),
            exit_code=result["exit_code"],
        )
    )
    db.commit()
    return {**result, "passed": passed, "xp_awarded": xp_awarded, "xp": state.xp}


@app.post("/api/terminal")
async def terminal(payload: TerminalPayload, db: Session = Depends(get_db)):
    persist_files(db, payload.lesson_slug, payload.files)
    db.commit()
    try:
        parts = shlex.split(payload.command)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Некорректная команда") from exc
    if not parts:
        return {"stdout": "", "stderr": "", "exit_code": 0, "duration_ms": 0, "timed_out": False}
    if parts[0] == "pwd" and len(parts) == 1:
        return {"stdout": "/workspace\n", "stderr": "", "exit_code": 0, "duration_ms": 0, "timed_out": False}
    if parts[0] == "ls" and len(parts) == 1:
        return {"stdout": "\n".join(sorted(payload.files)) + "\n", "stderr": "", "exit_code": 0, "duration_ms": 0, "timed_out": False}
    if parts[0] == "python" and len(parts) == 2 and parts[1] in payload.files and parts[1].endswith(".py"):
        command = parts
    elif parts == ["pytest"]:
        command = ["pytest", "-q", "-p", "no:cacheprovider"]
    else:
        raise HTTPException(status_code=400, detail="Разрешены: python <file.py>, pytest, ls, pwd, clear")
    return await execute_in_runner({"mode": "terminal", "files": payload.files, "command": command})


@app.post("/api/progress/{slug}/theory")
def complete_theory(slug: str, payload: TheoryPayload, db: Session = Depends(get_db)):
    metadata, _ = content_repo.lesson_dir(slug)
    progress = get_progress(db, slug)
    state = get_state(db)
    xp_awarded = 0
    if payload.completed and not progress.theory_completed:
        progress.theory_completed = True
        if AI_TRACK in metadata.get("tracks", []) and not metadata["has_task"]:
            progress.status = "completed"
        elif progress.status == "not_started":
            progress.status = "in_progress"
        state.xp += 5
        xp_awarded = 5
    db.commit()
    return {"theory_completed": progress.theory_completed, "xp_awarded": xp_awarded, "xp": state.xp}


@app.get("/api/lessons/{slug}/solution")
def get_solution(slug: str):
    return {"files": content_repo.solution_files(slug)}


@app.get("/api/interview")
def interview(set_slug: str | None = None, db: Session = Depends(get_db)):
    catalog = content_repo.interview_sets()
    active_set = set_slug or catalog.get("default_set") or None
    questions = content_repo.interview_questions(active_set)
    completed = {row.question_id for row in db.scalars(select(InterviewProgress)).all()}
    state = get_state(db)
    return {
        "questions": [{**item, "completed": item["id"] in completed} for item in questions],
        "current_index": min(state.interview_index, max(0, len(questions) - 1)),
        "sets": catalog.get("sets", []),
        "active_set": active_set,
    }


@app.post("/api/interview/complete")
def complete_interview(payload: InterviewAnswerPayload, db: Session = Depends(get_db)):
    valid_ids = {item["id"] for item in content_repo.interview_questions()}
    if payload.question_id not in valid_ids:
        raise HTTPException(status_code=404, detail="Вопрос не найден")
    row = db.scalar(select(InterviewProgress).where(InterviewProgress.question_id == payload.question_id))
    state = get_state(db)
    xp_awarded = 0
    if row is None:
        db.add(InterviewProgress(question_id=payload.question_id, answer=payload.answer))
        state.xp += 5
        xp_awarded = 5
    else:
        row.answer = payload.answer
    db.commit()
    return {"completed": True, "xp_awarded": xp_awarded, "xp": state.xp}


@app.put("/api/preferences")
def preferences(payload: PreferencesPayload, db: Session = Depends(get_db)):
    state = get_state(db)
    state.theme = payload.theme
    db.commit()
    return {"theme": state.theme}
