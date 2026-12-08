import asyncio
import json
import os
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from psycopg.conninfo import conninfo_to_dict
from pydantic import PrivateAttr

from projects.document_rag.corpus_data import ACTORS, SCOPES, cases, seed
from projects.document_rag.pipeline import Context
from projects.document_rag.retrieval import Evidence, RetrievalStore
from projects.document_rag.scripted import FACT, topic
from projects.document_rag.service import RagService
from projects.vector_search.contracts import AccessDenied, Actor, Source
from tools.langchain_verify.rag_generator import LangChainRagGenerator, build_messages, parse_message
from tools.langchain_verify.scripted import ScriptedChatModel


class CorpusChatModel(ScriptedChatModel):
    """Deterministic test model: only the serialized framework input is available."""
    _capture: list = PrivateAttr(default_factory=list)

    def _generate(self, messages, stop=None, **kwargs):
        self._requests += 1
        assert [m.type for m in messages] == ["system", "human"]
        data = json.loads(messages[1].content)
        self._capture.append(data)
        expected = topic(data["question"])
        found = {}
        for item in data["evidence"]:
            for key, value in FACT.findall(item["excerpt"]):
                if expected == key:
                    found.setdefault(value, set()).add(item["handle"])
        wire = {"kind": "abstain", "claims": []}
        if len(found) > 1:
            wire["kind"] = "conflict"
        elif found:
            value, handles = next(iter(found.items()))
            wire.update(kind="answer", claims=[{"text": f"{expected}={value}", "evidence": sorted(handles)}])
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=json.dumps(wire)))])


def model():
    return CorpusChatModel(message=AIMessage(content="unused"))


def context():
    original = Source("docA", 3, "fixture-v1", "chunkA", "line", 0, 19, 7)
    return Context("bridge", (Evidence(original, "Fact: bridge = OK"),), 40)


def test_provenance_is_original_source_not_model_constructed():
    ctx = context()
    result = asyncio.run(LangChainRagGenerator(model())(ctx))
    assert result.kind == "answer" and result.claims[0].text == "bridge=OK"
    assert result.claims[0].sources[0] is ctx.evidence[0].source


@pytest.mark.parametrize("wire", [
    '{"kind":"answer","claims":[{"text":"bridge=OK","evidence":[1]}]}',
    '{"kind":"answer","claims":[{"text":"bridge=OK","evidence":[-1]}]}',
    '{"kind":"answer","claims":[{"text":"bridge=OK","evidence":[false]}]}',
    '{"kind":"answer","claims":[{"text":"bridge=OK","evidence":[0,0]}]}',
    '{"kind":"answer","claims":[{"text":"bridge=OK","evidence":[0],"epoch":7}]}',
    '{"kind":"answer","kind":"abstain","claims":[]}',
    '{"kind":"answer","claims":[]}',
    'x' * 4100,
])
def test_invalid_wire_result_is_not_a_citation(wire):
    assert parse_message(AIMessage(content=wire), context()) is None


def test_message_budget_limits_utf8_and_keeps_data_separate():
    ctx = context()
    sys, human = build_messages(ctx)
    data = json.loads(human.content)
    assert data == {"question": "bridge", "evidence": [{"handle": 0, "excerpt": "Fact: bridge = OK"}]}
    assert "Fact: bridge = OK" not in sys.content
    with pytest.raises(ValueError, match="budget"):
        build_messages(ctx, max_bytes=40)


@pytest.fixture(scope="module")
def store():
    dsn = os.environ.get("LANGCHAIN_TEST_PG_DSN")
    if not dsn:
        pytest.skip("Set LANGCHAIN_TEST_PG_DSN to an explicitly disposable PostgreSQL lab")
    options = conninfo_to_dict(dsn)
    assert options.get("host") in {"localhost", "127.0.0.1"}
    assert options.get("dbname") == "vector_lab" and options.get("user") == "vector_app"
    return RetrievalStore(dsn)


@pytest.fixture(scope="module")
def frozen_store(store):
    seed(store)
    return store


@pytest.mark.parametrize("split", ["dev", "holdout"])
def test_frozen_p5_corpus_parity_on_postgres(frozen_store, split):
    store = frozen_store
    direct = RagService(store)
    scripted = model()
    wrapped = RagService(store, generate_draft=LangChainRagGenerator(scripted))
    async def compare():
        count = 0
        for case in (c for c in cases() if c["split"] == split):
            actor = ACTORS[case["actor"]]
            expected = await direct.ask(actor, case["question"])
            actual = await wrapped.ask(actor, case["question"])
            assert (actual.status, actual.claims, actual.retrieved, actual.context_bytes) == (
                expected.status, expected.claims, expected.retrieved, expected.context_bytes), case["id"]
            assert actual.status == case["expected"], case["id"]
            assert [c.text for c in actual.claims] == case["claims"]
            allowed = set(map(tuple, case["qrels"]))
            assert all((s.document_id, s.version) in allowed for claim in actual.claims for s in claim.sources)
            count += 1
        assert count == {"dev": 18, "holdout": 12}[split]
        assert scripted._requests > 0
    asyncio.run(compare())


@pytest.mark.parametrize("mutation", ["replace", "revoke", "delete"])
def test_rechecks_original_source_after_framework_invocation(store, mutation):
    key = uuid4().hex[:12]
    owner = Actor("north", "owner-" + key, SCOPES)
    reader = Actor("north", "reader-" + key, frozenset({"read"}))
    disposable = RagService(store)
    disposable.ingest(owner, key, 1, "# Ferry\n\nFact: ferry = V1\n")
    store.grant(owner, key, reader.subject, True)
    async def check():
        gen = LangChainRagGenerator(model())
        async def changed(ctx):
            result = await gen(ctx)
            assert result and result.kind == "answer"
            if mutation == "revoke":
                await asyncio.to_thread(store.grant, owner, key, reader.subject, False)
            elif mutation == "delete":
                await asyncio.to_thread(store.delete, owner, key)
            else:
                await asyncio.to_thread(disposable.ingest, owner, key, 2, "# Ferry\n\nFact: ferry = V2\n")
            return result
        wrapped = RagService(store, generate_draft=changed)
        result = await wrapped.ask(reader, "ferry")
        assert result.status == "stale_evidence" and not result.claims
    asyncio.run(check())


def test_postgres_does_not_send_forbidden_text_or_answer_unsupported_claims(store):
    key = uuid4().hex[:12]
    north = Actor("north", "owner-" + key, SCOPES)
    south = Actor("south", "owner-" + key, SCOPES)
    seed_service = RagService(store)
    seed_service.ingest(north, key, 1, "# Vault\n\nFact: vault = N1\n")
    seed_service.ingest(south, key, 1, "# Vault\n\nFact: vault = FORBIDDEN\n")
    scripted = model()
    wrapped = RagService(store, generate_draft=LangChainRagGenerator(scripted))
    good = asyncio.run(wrapped.ask(north, "vault", method="fts"))
    assert good.status == "answered"
    assert "FORBIDDEN" not in str(scripted._capture)
    missing = Actor("north", north.subject, frozenset())
    with pytest.raises(AccessDenied):
        asyncio.run(wrapped.ask(missing, "vault"))
    assert scripted._requests == 1

    message = AIMessage(content='{"kind":"answer","claims":[{"text":"vault=FORGED","evidence":[0]}]}')
    wrapped = RagService(store, generate_draft=LangChainRagGenerator(ScriptedChatModel(message=message)))
    assert asyncio.run(wrapped.ask(north, "vault")).status == "unsupported"
