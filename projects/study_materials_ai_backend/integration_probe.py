"""HTTP fixture client shared by the local P9 evaluation and recovery checks."""

import json
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener


OWNER = "north-alice"


class LocalAPI:
    def __init__(self, origin: str):
        url = urlsplit(origin)
        if (
            url.scheme != "http" or url.hostname not in {"127.0.0.1", "localhost", "api"}
            or not url.port or url.path or url.query or url.fragment or url.username is not None
        ):
            raise ValueError("use a local or Compose API origin with a port")
        self.origin = origin
        self.opener = build_opener(ProxyHandler({}))

    def call(self, path: str, method: str = "GET", data: dict | None = None,
             actor: str | None = OWNER, expected: int = 200):
        payload = json.dumps(data).encode() if data is not None else None
        headers = {"Content-Type": "application/json"}
        if actor is not None:
            headers["X-Lab-Actor"] = actor
        request = Request(self.origin + path, data=payload, method=method, headers=headers)
        try:
            with self.opener.open(request, timeout=8) as response:
                code, body = response.status, response.read()
        except HTTPError as response:
            code, body = response.code, response.read()
        if code != expected:
            raise AssertionError(f"{method} {path}: expected HTTP {expected}, got {code}")
        return json.loads(body) if body else None

    def index(
        self, document_id: str, text: str, actor: str = OWNER, *, version: int = 1,
        fail_once: bool = False,
    ) -> str:
        submitted = self.call(
            "/documents", "POST", {"id": document_id, "text": text, "version": version, "fail_once": fail_once},
            actor=actor, expected=202,
        )
        return submitted["job_id"]

    def wait(self, job_id: str, actor: str = OWNER) -> dict:
        deadline = monotonic() + 35
        while monotonic() < deadline:
            job = self.call("/jobs/" + job_id, actor=actor)
            if job["status"] == "indexed":
                return job
            if job["status"] not in {"queued", "retrying"}:
                raise AssertionError(f"indexing ended in {job['status']}")
            sleep(0.2)
        raise AssertionError("Celery did not activate the document")

    def answer(self, question: str, actor: str = OWNER, *, expected: int = 200) -> dict:
        return self.call("/answers", "POST", {"question": question}, actor=actor, expected=expected)
