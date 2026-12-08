"""Use real LangChain invocation and streaming on a fully local scripted model."""
import asyncio

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from pydantic import PrivateAttr


class ScriptedChatModel(BaseChatModel):
    message: AIMessage
    chunks: tuple[AIMessageChunk, ...] = ()
    pause: float = 0.0
    fail: bool = False
    _closed: int = PrivateAttr(0)
    _requests: int = PrivateAttr(0)

    @property
    def _llm_type(self):
        return "pythoria-scripted"

    def _generate(self, messages, stop=None, **kwargs):
        self._requests += 1
        if self.fail:
            raise RuntimeError("Scripted upstream failure")
        return ChatResult(generations=[ChatGeneration(message=self.message.model_copy(deep=True))])

    async def _agenerate(self, messages, stop=None, **kwargs):
        if self.pause:
            await asyncio.sleep(self.pause)
        return self._generate(messages, stop, **kwargs)

    async def _astream(self, messages, stop=None, **kwargs):
        self._requests += 1
        try:
            for chunk in self.chunks:
                await asyncio.sleep(self.pause)
                yield ChatGenerationChunk(message=chunk.model_copy(deep=True))
            if self.fail:
                raise RuntimeError("Scripted upstream failure")
        finally:
            self._closed += 1
