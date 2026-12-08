"""A LangChain generation adapter; P5 still owns retrieval and citation validation."""
import json
from typing import Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langsmith import tracing_context
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from projects.document_rag.pipeline import Claim, Context, Draft


class WireClaim(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    text: str = Field(min_length=1, max_length=100)
    evidence: list[int] = Field(min_length=1, max_length=12)


class WireDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["answer", "abstain", "conflict"]
    claims: list[WireClaim] = Field(max_length=8)


def build_messages(context: Context, *, max_bytes: int = 4096):
    system = (
        context.policy + " Return JSON with kind (answer, abstain, conflict) and claims. "
        "Each claim has text and evidence (a list of provided integer evidence handles). "
        "If the evidence is insufficient, return abstain with no claims."
    )
    data = json.dumps({
        "question": context.question,
        "evidence": [
            {"handle": i, "excerpt": item.text}
            for i, item in enumerate(context.evidence)
        ],
    }, ensure_ascii=False, separators=(",", ":"))
    if len(system.encode()) + len(data.encode()) > max_bytes:
        raise ValueError("message content budget")
    return [SystemMessage(content=system), HumanMessage(content=data)]


def _object(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError("duplicate key")
        data[key] = value
    return data


def parse_message(message: AIMessage, context: Context):
    """Bind request-local handles to original Source objects without trusting IDs."""
    if not isinstance(message, AIMessage):
        return None
    blocks = message.content_blocks
    if any(block["type"] == "refusal" for block in blocks):
        return Draft("abstain")
    reason = message.response_metadata.get("finish_reason")
    if reason in ("refusal", "content_filter"):
        return Draft("abstain")
    if reason not in (None, "stop", "end_turn") or message.tool_calls:
        return None
    text = "".join(b["text"] for b in blocks if b["type"] == "text")
    if len(text.encode()) > 4096:
        return None
    try:
        raw = WireDraft.model_validate(json.loads(text, object_pairs_hook=_object))
    except (ValueError, ValidationError, RecursionError):
        return None
    if raw.kind != "answer":
        return None if raw.claims else Draft(raw.kind)
    if not raw.claims:
        return None
    claims = []
    for claim in raw.claims:
        if len(set(claim.evidence)) != len(claim.evidence):
            return None
        if any(i < 0 or i >= len(context.evidence) for i in claim.evidence):
            return None
        claims.append(Claim(claim.text, tuple(context.evidence[i].source for i in claim.evidence)))
    return Draft("answer", tuple(claims))


class LangChainRagGenerator:
    def __init__(self, model: BaseChatModel):
        self._model = model

    async def __call__(self, context: Context) -> Draft | None:
        messages = build_messages(context)
        # Original RagService owns deadline and verifies citations after this call.
        with tracing_context(enabled=False):
            response = await self._model.ainvoke(messages)
        return parse_message(response, context)
