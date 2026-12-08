import asyncio
import socket

import pytest
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, AIMessageChunk

from projects.chat_api.contracts import ProviderUnavailable
from tools.langchain_verify.adapter import LangChainProvider
from tools.langchain_verify.scripted import ScriptedChatModel


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Provider must not use external networking")
    monkeypatch.setattr(socket, "getaddrinfo", deny)
    monkeypatch.setattr(socket.socket, "connect", deny)


def model(chunks=(), *, message=None, **kwargs):
    return ScriptedChatModel(message=message or AIMessage(content="Привет!"), chunks=chunks, **kwargs)


def events(provider):
    async def consume():
        return [event async for event in provider.stream("Как дела?")]
    return asyncio.run(consume())


def test_real_import_and_invoke():
    assert callable(create_agent)
    local = model()
    result = asyncio.run(LangChainProvider(local).generate("Привет"))
    assert (result.status, result.text, result.usage) == ("completed", "Привет!", None)
    assert local._requests == 1


def test_unicode_order_and_usage():
    meta = {"input_tokens": 7, "output_tokens": 3, "total_tokens": 10,
            "input_token_details": {"cache_read": 2}}
    local = model((AIMessageChunk(content="Сәлем"), AIMessageChunk(content=" 🌍"),
                   AIMessageChunk(content="", usage_metadata=meta)))
    received = events(LangChainProvider(local))
    assert [event.kind for event in received] == ["delta", "delta", "completed"]
    assert [event.text for event in received[:-1]] == ["Сәлем", " 🌍"]
    assert received[-1].usage.model_dump() == {"input_tokens": 7, "output_tokens": 3, "cached_tokens": 2}
    assert local._closed == local._requests == 1


@pytest.mark.parametrize("status,content,finish", [
    ("refusal", [{"type": "refusal", "refusal": "do not copy"}], None),
    ("incomplete", "partial", "length"),
    ("incomplete", [{"type": "reasoning", "reasoning": "do not copy"}], None),
    ("completed", [{"type": "reasoning", "reasoning": "hidden"},
                   {"type": "text", "text": "visible"}], "stop"),
])
def test_typed_content(status, content, finish):
    metadata = {"finish_reason": finish} if finish else {}
    local = model((AIMessageChunk(content=content, response_metadata=metadata),),
                  message=AIMessage(content=content, response_metadata=metadata))
    provider = LangChainProvider(local)
    result = asyncio.run(provider.generate("question"))
    received = events(provider)
    assert result.status == received[-1].kind == status
    assert result.text == ("visible" if status == "completed" else None)
    assert all(event.text not in ("hidden", "do not copy") for event in received)
    assert received[-1].usage is None


@pytest.mark.parametrize("kwargs", [{"fail": True}, {"pause": 1.0}])
def test_no_retry_and_error_mapping(kwargs):
    local = model((AIMessageChunk(content="one"),), **kwargs)
    provider = LangChainProvider(local, timeout=.05)
    with pytest.raises(ProviderUnavailable, match="did not complete"):
        asyncio.run(provider.generate("question"))
    before = local._requests
    assert events(provider)[-1].kind == "failed"
    assert local._closed == 1
    assert local._requests == before + 1


def test_explicit_close_and_cancellation():
    async def consume():
        local = model((AIMessageChunk(content="one"), AIMessageChunk(content="two")))
        stream = LangChainProvider(local).stream("question")
        assert (await anext(stream)).text == "one"
        await stream.aclose()
        await asyncio.sleep(0)
        assert local._closed == 1

        slow = model((AIMessageChunk(content="one"),), pause=10.0)
        stream = LangChainProvider(slow).stream("question")
        task = asyncio.create_task(anext(stream))
        while not slow._requests:
            await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert slow._closed == 1
    asyncio.run(consume())
