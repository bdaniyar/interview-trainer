"""Offline Chromium smoke. Use the built frontend on 127.0.0.1:13781 (see README)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlsplit

import httpx2
from fastapi.testclient import TestClient
from playwright.sync_api import expect, sync_playwright

UI = "http://127.0.0.1:13781"
SLUG = "mutability-references"
ANSWER = "Какой объект видит каждая переменная?"


def smoke(directory: str):
    # Before importing the application, isolate both persistence and credentials.
    for name in list(os.environ):
        if name.startswith("OPENAI_"):
            del os.environ[name]
    os.environ.update(
        DATABASE_URL=f"sqlite:///{directory}/smoke.db",
        CONTENT_ROOT=str(Path(__file__).resolve().parents[1] / "content"),
        FRONTEND_ORIGINS=UI, OPENAI_API_KEY="synthetic-offline-only", OPENAI_MODEL="gpt-6.2-sol",
    )
    from backend.app import main
    from runner.app.main import ExecutionRequest, execute_local

    starter = main.content_repo.starter_files(SLUG)
    sends, calls, runs = [], [], []

    async def run_starter(payload):
        # Only this trusted repository starter, with the real runner and real lesson checks.
        if payload["files"] != starter or payload["mode"] not in ("run", "check"):
            raise ValueError("Unexpected runner input")
        execution = execute_local(ExecutionRequest(**payload))
        runs.append((payload["mode"], execution))
        return execution

    def provider(request):
        assert request.url.path == "/v1/responses"
        body = json.loads(request.content)
        assert body["model"] == "gpt-6.2-sol" and body["store"] is False
        calls.append(json.loads(body["input"]))
        if calls[-1]["question"] == "Квота?":
            return httpx2.Response(429, json={
                "error": {"code": "insufficient_quota", "message": "PRIVATE_PROVIDER_TEXT"}
            })
        return httpx2.Response(200, json={
            "id": "resp_offline", "object": "response", "model": "gpt-6.2-sol", "status": "completed",
            "output": [{"type": "message", "role": "assistant", "status": "completed",
                        "content": [{"type": "output_text", "text": ANSWER, "annotations": []}]}],
        })

    async def offline(self, request):
        return await httpx2.MockTransport(provider).handle_async_request(request)

    def route_request(route):
        # The browser talks to the real FastAPI routes in-process. No live API or runner port.
        request = route.request
        url = urlsplit(request.url)
        if url.path.startswith("/api/"):
            if url.path == "/api/mentor" and request.method == "POST":
                sends.append(request.post_data_json)
            headers = {"origin": UI, "content-type": "application/json"}
            response = client.request(request.method, url.path, headers=headers, content=request.post_data_buffer)
            route.fulfill(status=response.status_code, body=response.content, headers=dict(response.headers))
        elif request.url.startswith(UI + "/"):
            route.continue_()
        else:
            route.abort()

    with (
        patch.object(main, "execute_in_runner", run_starter),
        patch.object(httpx2.AsyncHTTPTransport, "handle_async_request", offline),
        TestClient(main.app) as client,
        sync_playwright() as playwright,
    ):
        browser = playwright.chromium.launch(executable_path=os.getenv("SQL_TEST_CHROME"))
        page = browser.new_page(viewport={"width": 1440, "height": 900}, service_workers="block")
        page.route("**/*", route_request)
        page.goto(f"{UI}/?lesson={SLUG}")
        page.locator(".editor-panel .monaco-editor").first.wait_for()
        page.locator(".mentor-button").click()
        dialog = page.get_by_role("dialog", name="AI-ментор")
        question = dialog.get_by_label("Твой вопрос")
        send = dialog.get_by_role("button", name="Отправить")
        boxes = dialog.get_by_role("checkbox")
        expect(boxes).to_have_count(2)
        page.locator(".workspace-actions .run-button").click()
        expect(page.locator(".terminal-result-summary")).to_contain_text("exit 0")
        page.locator(".workspace-actions .check-button").click()
        expect(boxes.nth(1)).to_be_enabled(timeout=15000)
        assert [mode for mode, _ in runs] == ["run", "check"] and not sends and not calls
        assert not boxes.first.is_checked() and not boxes.last.is_checked()

        question.fill("Как связаны имена?")
        send.click()
        expect(dialog.get_by_text(ANSWER)).to_be_visible()
        assert len(calls) == 1 and set(calls[0]) == {"question", "lesson"}
        assert set(calls[0]["lesson"]) == {"title", "goal", "task"}
        print("Open + Run + Check: 0 calls. Send: 1 mock Responses call, no code or Check.")

        boxes.first.check()
        boxes.last.check()
        question.fill("А в моём коде?")
        send.click()
        expect(dialog.get_by_text(ANSWER)).to_have_count(2)
        check = runs[-1][1]
        assert len(calls) == 2 and calls[1]["code"] == starter["main.py"]
        assert calls[1]["check"] == {"status": "failed", "tests_passed": check["tests_passed"],
                                     "tests_total": check["tests_total"]}
        assert calls[1]["history"] == [{"role": "user", "content": calls[0]["question"]},
                                       {"role": "assistant", "content": ANSWER}]
        assert not boxes.first.is_checked() and not boxes.last.is_checked()

        page.set_viewport_size({"width": 390, "height": 844})
        assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth")
        question.fill("Ещё одна подсказка")
        send.click()
        expect(dialog.get_by_text("Ещё одна подсказка")).to_be_visible()
        assert len(calls) == 3 and set(calls[2]) == {"question", "lesson", "history"}
        assert starter["main.py"] not in str(calls[2]["history"])

        question.fill("Квота?")
        send.click()
        alert = dialog.get_by_role("alert")
        expect(alert).to_contain_text("Квота OpenAI исчерпана")
        expect(alert).not_to_contain_text("PRIVATE_PROVIDER_TEXT")
        expect(question).to_have_value("Квота?")
        assert len(calls) == len(sends) == 4

        # A real in-app transition must discard the previous conversation and draft.
        page.set_viewport_size({"width": 1440, "height": 900})
        dialog.get_by_label("Закрыть ментора").click()
        page.locator(".lesson-pane").get_by_role("button", name="Далее", exact=True).click()
        page.wait_for_url(lambda url: f"lesson={SLUG}" not in url)
        page.locator(".mentor-button").click()
        expect(question).to_have_value("")
        expect(dialog.get_by_role("log")).to_have_count(0)
        expect(alert).to_have_count(0)
        expect(boxes.last).to_be_disabled()
        assert len(calls) == len(sends) == 4
        question.fill("С чего начать?")
        send.click()
        expect(dialog.get_by_text(ANSWER)).to_be_visible()
        assert len(calls) == len(sends) == 5
        assert sends[-1]["lesson_slug"] != SLUG and sends[-1]["history"] == []
        assert set(calls[-1]) == {"question", "lesson"}
        assert calls[-1]["lesson"]["title"] != calls[0]["lesson"]["title"]
        assert [item["question"] for item in sends] == [item["question"] for item in calls]
        print("Provider quota: 1 call, no retry. Next lesson: no old draft, history, code or Check.")

        del os.environ["OPENAI_API_KEY"]
        question.fill("Без ключа")
        send.click()
        expect(dialog.get_by_role("alert")).to_contain_text("не настроен")
        assert len(sends) == 6 and len(calls) == 5
        print("Explicit editor + Check summary, followup without attachments at 390 px, missing key: OK.")
        browser.close()


if __name__ == "__main__":
    with TemporaryDirectory(prefix="pythoria-mentor-") as temp:
        smoke(temp)
