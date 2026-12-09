"""Local LangChain-to-P1 adapter. Caller owns provider lifecycle and retries."""
import asyncio
from contextlib import aclosing

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage
from langchain_core.messages.ai import add_ai_message_chunks
from langsmith import tracing_context
from pydantic import ValidationError

from projects.chat_api.contracts import Generation, ProviderEvent, ProviderUnavailable, Usage


def _is_refusal(message: AIMessage, blocks) -> bool:
    return (
        message.response_metadata.get("finish_reason") in ("refusal", "content_filter")
        or any(block["type"] == "refusal" for block in blocks)
    )


def _result(message: AIMessage) -> Generation:
    blocks = message.content_blocks
    usage = None
    if (raw := message.usage_metadata) is not None:
        try:
            usage = Usage(
                input_tokens=raw.get("input_tokens"),
                output_tokens=raw.get("output_tokens"),
                cached_tokens=(raw.get("input_token_details") or {}).get("cache_read"),
            )
        except ValidationError:
            pass  # Bad usage data isn't evidence of zero tokens.
    reason = message.response_metadata.get("finish_reason")
    if _is_refusal(message, blocks):
        return Generation("refusal", usage=usage)
    text = "".join(b["text"] for b in blocks if b["type"] == "text")
    if reason not in (None, "stop", "end_turn") or message.tool_calls or not text.strip():
        return Generation("incomplete", usage=usage)
    return Generation("completed", text, usage)


class LangChainProvider:
    def __init__(self, model: BaseChatModel, *, timeout: float = 5.0):
        self._model = model
        self._timeout = timeout

    async def generate(self, question: str) -> Generation:
        try:
            with tracing_context(enabled=False):
                async with asyncio.timeout(self._timeout):
                    result = await self._model.ainvoke([HumanMessage(content=question)])
            if not isinstance(result, AIMessage):
                raise ValueError("Expected AIMessage")
            return _result(result)
        except Exception:
            raise ProviderUnavailable("LangChain model did not complete") from None

    async def stream(self, question: str):
        deadline = asyncio.get_running_loop().time() + self._timeout
        chunks = []
        refused = False
        try:
            async with aclosing(self._model.astream([HumanMessage(content=question)])) as stream:
                while True:
                    try:
                        # Don't leave a cancellation scope or tracing override active across yield.
                        with tracing_context(enabled=False):
                            async with asyncio.timeout_at(deadline):
                                chunk = await anext(stream)
                    except StopAsyncIteration:
                        break
                    if not isinstance(chunk, AIMessageChunk):
                        raise ValueError("Expected AIMessageChunk")
                    chunks.append(chunk)
                    blocks = chunk.content_blocks
                    refused = refused or _is_refusal(chunk, blocks)
                    if not refused:
                        delta = "".join(b["text"] for b in blocks if b["type"] == "text")
                        if delta:
                            yield ProviderEvent("delta", delta)
            if not chunks:
                yield ProviderEvent("failed")
                return
            result = _result(add_ai_message_chunks(chunks[0], *chunks[1:]))
            yield ProviderEvent("refusal" if refused else result.status, usage=result.usage)
        except Exception:
            yield ProviderEvent("failed")

    async def aclose(self) -> None:
        """No client created or owned by this adapter."""
