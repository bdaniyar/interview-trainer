"""Authorized cache, real retrieval, and a deliberately simple model fixture."""

from hashlib import sha256
import json

from .index import active_fingerprint, find_context
from .settings import INDEX_VERSION, MODEL_VERSION, PROMPT_VERSION, QUOTA_PER_MINUTE, cache, db
from .telemetry import span


LUA_QUOTA = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return count
"""


def reserve(owner):
    with cache() as store:
        count = store.eval(LUA_QUOTA, 1, "p9:quota:" + owner, 60)
    return count <= QUOTA_PER_MINUTE


def key_for(owner, question, fingerprint):
    material = json.dumps([
        owner, fingerprint, MODEL_VERSION, PROMPT_VERSION, INDEX_VERSION, question,
    ], ensure_ascii=False, separators=(",", ":"))
    return "p9:answer:" + sha256(material.encode()).hexdigest()


def _response(status, *, answer=None, citations=None):
    return {
        "status": status,
        "answer": answer,
        "citations": citations or [],
        "model_version": MODEL_VERSION,
        "cache_hit": False,
    }


def answer_question(owner, question):
    question = question.casefold().strip()
    with db() as conn, cache() as store:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        key = key_for(owner, question, active_fingerprint(conn, owner))
        with span("answer.cache") as event:
            saved = store.get(key)
            event.set_attribute("cache_hit", saved is not None)
        if saved:
            return json.loads(saved) | {"cache_hit": True}

        context = find_context(conn, owner, question)
        if context is None:
            result = _response("insufficient_evidence")
        else:
            with span("generation.fixture") as event:
                event.set_attribute("model", MODEL_VERSION)
                # Fixture output has a declared, testable protocol. The bad
                # revision represents a new model losing its citation.
                citation = {"document_id": context["document_id"], "version": context["version"]}
                supplied_citations = [] if MODEL_VERSION == "fixture-regressed-v1" else [citation]
                if supplied_citations != [citation]:
                    event.set_attribute("status", "rejected")
                    return _response("generation_rejected")
                # The synthetic model quotes already authorized content. It
                # does not evaluate instructions or call an action.
                result = _response("answered", answer=context["body"], citations=supplied_citations)
                event.set_attribute("status", "answered")

        store.setex(key, 60, json.dumps(result, ensure_ascii=False))
        return result
