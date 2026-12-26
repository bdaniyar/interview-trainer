"""The private Compose hop carries student files and tests, even with a proxy configured."""
import asyncio

from backend.app import runner_client


def test_private_runner_ignores_environment_proxy(monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:1")
    monkeypatch.setenv("NO_PROXY", "")
    monkeypatch.setattr(runner_client, "RUNNER_URL", "http://runner:8001")
    client_cls = runner_client.httpx.AsyncClient
    requests = []

    async def post(self, url, *, json):
        request = self.build_request("POST", url, json=json)
        assert self._transport_for_url(request.url) is self._transport
        requests.append(request)
        return runner_client.httpx.Response(200, json={"exit_code": 0})

    monkeypatch.setattr(client_cls, "post", post)
    assert asyncio.run(runner_client.execute_in_runner({"files": {"main.py": "1"}})) == {"exit_code": 0}
    assert [str(r.url) for r in requests] == ["http://runner:8001/execute"]
