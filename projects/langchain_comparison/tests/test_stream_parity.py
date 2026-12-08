import asyncio
import re

import pytest
from langchain_core.messages import AIMessage, AIMessageChunk

from projects.chat_api.providers import ScriptedProvider
from tools.langchain_verify.adapter import LangChainProvider
from tools.langchain_verify.scripted import ScriptedChatModel


@pytest.mark.parametrize("question", ["What is a lock?", "Сәлем", "Где моя бронь?"])
def test_direct_p1_and_langchain_share_generation_and_stream_contract(question):
    async def check():
        usage = {"input_tokens":8, "output_tokens":12, "total_tokens":20,
                 "input_token_details":{"cache_read":2}}
        real = LangChainProvider(ScriptedChatModel(
            message=AIMessage(content=f"Учебный ответ на вопрос «{question}».",
                              usage_metadata=usage),
            chunks=(AIMessageChunk(content="Учебный ответ: "), AIMessageChunk(content=question),
                    AIMessageChunk(content="", usage_metadata=usage)),
        ))
        direct = ScriptedProvider()
        assert await real.generate(question) == await direct.generate(question)
        assert [item async for item in real.stream(question)] == [
            item async for item in direct.stream(question)
        ]
    asyncio.run(check())


def test_profile_g_deps_do_not_enter_default_runner():
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    data = (root / "runner" / "requirements.txt").read_text()
    assert not re.search(r"(?mi)^\s*(langchain|langgraph|mcp)\b", data)
