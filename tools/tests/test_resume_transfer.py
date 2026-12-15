"""Run the project-defense examples and change one input at a time."""
import asyncio
from pathlib import Path
import runpy
import sqlite3

import pytest
from sqlalchemy.exc import IntegrityError

from tools.lesson_markdown import fenced_blocks, public_markdown, sections


STAGE = Path(__file__).resolve().parents[2] / "content/stage-32"


def lesson(slug, block=0, *, heading="Примеры кода"):
    directory = STAGE / f"s32-{slug}"
    markdown = (directory / "lesson.md").read_text(encoding="utf-8")
    example = next(s.body for s in sections(markdown) if s.title == heading)
    source = fenced_blocks(public_markdown(example))[block][1]
    return directory / "starter/main.py", source


def demo(slug, block=0):
    path, source = lesson(slug, block)
    assert path.read_text(encoding="utf-8") == source
    return runpy.run_path(str(path))


def test_access_decision_and_actual_edit_are_distinct():
    read = demo("studyhub-in-60-seconds")["can_read"]
    assert [read(visibility="members", is_member=m) for m in (True, False)] == [True, False]
    app = demo("roles-and-permissions")
    assert app["edits"] == [(7, 7)]
    del app["roles"][7, 10]
    assert not app["edit"](7, app["Material"](10, 7))
    assert app["edits"] == [(7, 7)]


def test_validation_happens_before_saving():
    _, source = lesson("why-python-and-fastapi")
    state = {}
    exec(source, state)
    assert state["saved"] == ["Вопрос"]
    # Repeat the extension with a required second field and no initial posts.
    extended = source.split("with TestClient")[0].replace(
        "    title: str", "    community_id: int = Field(gt=0)\n    title: str"
    )
    state = {}
    exec(extended, state)
    with state["TestClient"](state["app"]) as client:
        for fields, expected, count in [({}, 422, 0), ({"community_id": 0}, 422, 0),
                                        ({"community_id": 12}, 200, 1)]:
            response = client.post("/posts", json={"title": "Вопрос", **fields})
            assert response.status_code == expected
            assert len(state["saved"]) == count


def test_review_post_validation_then_membership(capsys):
    _, source = lesson("why-python-and-fastapi", heading="Практика")
    exec(source, {})
    assert capsys.readouterr().out.splitlines() == ["200 1", "200 2", "200 3"]

    extended = source.replace("    title: str", "    community_id: int = Field(gt=0)\n    title: str")
    exec(extended, {})
    assert capsys.readouterr().out.splitlines() == ["422 0", "422 0", "200 1"]

    # One possible student extension. Identity comes from the simulated server.
    secured = extended.split("cases =")[0].replace(
        "    saved.append", """    if current_user not in members.get(data.community_id, set()):
        raise HTTPException(status_code=403)
    saved.append"""
    )
    from fastapi import HTTPException
    state = {"HTTPException": HTTPException, "members": {12: {7}}}
    exec(secured, state)
    with state["TestClient"](state["app"]) as client:
        for actor, group, status in [(8, 12, 403), (7, 13, 403), (7, 12, 200)]:
            state["current_user"] = actor
            response = client.post("/posts", json={"title": "Вопрос", "community_id": group})
            assert response.status_code == status
            assert state["saved"] == (["Вопрос"] if status == 200 else [])


def test_break_even_includes_transfer():
    total = demo("why-one-backend-language")["remote_total"]
    assert [total(cost) for cost in [7, 8, 12]] == [139, 140, 144]


def test_ready_event_need_not_suspend(capsys):
    main = demo("why-async")["main"]
    asyncio.run(main(ready=True))
    assert capsys.readouterr().out.splitlines() == [
        "['db-wait', 'another-request', 'db-done']",
        "['db-wait', 'db-done', 'another-request']",
    ]


def test_missing_row_and_closed_connection_do_not_poison_cache():
    model = demo("why-postgresql-and-redis-together")
    assert model["title"](2) is None
    model["db"].close()
    with pytest.raises(sqlite3.ProgrammingError):
        model["title"](2)
    assert model["cache"] == {1: "Базы данных"}


@pytest.mark.parametrize(("room", "received"), [
    ("notes", ["[16]", "[16]", "[]"]),
    ("books", ["[]", "[]", "[16]"]),
])
def test_each_room_member_gets_a_copy(room, received, capsys):
    _, source = lesson("websockets-plus-redis-pub-sub", heading="Практика")
    exec(source.replace("/test-events/notes/16", f"/test-events/{room}/16"), {})
    assert capsys.readouterr().out.splitlines() == received


def test_review_moving_one_subscriber_does_not_move_the_others(capsys):
    _, source = lesson("websockets-plus-redis-pub-sub", heading="Практика")
    exec(source.replace('"B2": "notes"', '"B2": "books"'), {})
    assert capsys.readouterr().out.splitlines() == ["[16]", "[]", "[]"]


def test_client_only_confirms_contiguous_history():
    confirm = demo("why-pub-sub-is-not-storage")["confirmed_after"]
    assert confirm(4, [5, 6], [6, 8]) == [5, 6]
    assert confirm(4, [5, 6], [6, 8, 7]) == [5, 6, 7, 8]


def test_inbox_rolls_back_on_interruption():
    model = demo("outbox-pattern")
    db, receive = model["db"], model["receive"]

    def counts():
        return [db.execute(f"SELECT COUNT(*) FROM {table} WHERE event_id='e'").fetchone()[0]
                for table in ("inbox", "notifications")]

    try:
        with pytest.raises(RuntimeError):
            receive("e", interrupt=True)
        assert counts() == [0, 0]
        receive("e")
        receive("e")
        assert counts() == [1, 1]
    finally:
        db.close()


def test_publish_again_after_missing_confirmation():
    model = demo("why-outbox-instead-of-celery-in-studyhub")
    assert not model["pending"]
    assert model["published"] == ["post-7", "post-7"]
    assert list(model["notifications"]) == ["post-7"]
    model["relay"]("post-7", confirmed=True)
    assert len(model["published"]) == 2


def test_expired_lease_alone_blocks_completion():
    lease = demo("multiple-outbox-workers")["Lease"]()
    token = lease.claim(18)
    assert not lease.finish(token, 23)
    assert lease.claim(23) == token + 1


def test_two_requests_at_window_boundary(capsys):
    demo("rate-limiting")
    assert capsys.readouterr().out.splitlines() == [
        "30 (True, 10)", "39 (True, 1)", "40 (True, 10)", "40 (True, 10)", "41 (False, 9)",
    ]


def test_finalize_requires_ownership_and_a_matching_checked_version():
    # The first example needs boto3 and only creates a local signature.
    finalize = demo("minio-and-presigned-urls", block=1)["finalize"]
    assert finalize(7, 7, "v1", "v2") is None
    assert finalize(7, 7, "v1", "v1") == "v1"
    assert finalize(9, 7, "v1", "v1") is None
    assert finalize(7, 7, None, None) is None


def test_legacy_insert_requires_final_backfill():
    _, source = lesson("alembic", heading="Практика")
    state = {}
    exec(source, state)
    assert state["result"] == [("Старая заявка", 2), ("Новая заявка", 2)]
    with pytest.raises(IntegrityError, match="NOT NULL"):
        exec(source.replace("UPDATE ticket SET priority=2 WHERE priority IS NULL",
                            "UPDATE ticket SET priority=2 WHERE 0"), {})


def test_boundary_inputs_distinguish_similar_predicates():
    model = demo("pytest-and-80-coverage-gate")
    assert model["can_book"](0) is False
    assert model["incorrect"](0) is True
    model = demo("hotel-booking-and-double-booking")
    model["db"].close()
    assert model["overlaps"](11, 13)
    assert not model["overlaps"](12, 14)


def test_new_dates_or_expiration_trigger_refresh():
    model = demo("redis-caching-in-hotel-booking")
    model["cache"].clear()
    search = model["search"]
    assert search(model["first"], 0, 1) == 1
    assert search(model["same"], 50, 0) == 1
    assert search(model["other"], 59, 0) == 0
    assert search(model["same"], 59, 0) == 1
    assert search(model["same"], 60, 0) == 0


def test_partial_upload_stays_private_until_retry():
    model = demo("celery-workers")
    publish = model["publish_variants"]
    for _ in range(2):
        assert publish("x", decoding_ok=True, stop=True) == "interrupted"
        assert "x" not in model["outputs"]
    assert publish("x", decoding_ok=True) == "ready"
    assert publish("x", decoding_ok=True) == "already-ready"
    assert model["outputs"]["x"] == ("x/small.webp", "x/large.webp")
    assert publish("x:v2", decoding_ok=True) == "ready"
    assert publish("x:v2", decoding_ok=True) == "already-ready"
    assert model["outputs"]["x:v2"] != model["outputs"]["x"]


def test_interval_and_release_both_restrict_the_group(capsys):
    demo("prometheus-grafana-sentry")
    assert capsys.readouterr().out.splitlines() == [
        "/hotels 0.02", "/bookings 0.25", "PoolTimeout",
    ]


def test_callback_consumes_only_its_own_state(capsys):
    model = demo("oauth2-authorization-code-plus-pkce")
    assert capsys.readouterr().out.splitlines() == ["B matched ['A']", "A matched []", "B ignored []"]
    model["pending"]["C"] = "c" * 43
    assert model["callback"]("C", "code-A") == "mismatch"


def test_expiry_and_reuse_use_independent_grants():
    model = demo("redis-backed-password-reset")
    grant, consume = model["ResetGrant"], model["consume"]
    assert consume({"key": grant(17, 200)}, "key", 200) is None
    grants = {"key": grant(17, 200), "other": grant(8, 300)}
    assert consume(grants, "missing", 199) is None
    assert consume(grants, "key", 199) == 17
    assert consume(grants, "key", 199) is None
    assert grants == {"other": grant(8, 300)}


def test_local_state_ends_with_the_batch():
    local = demo("honest-boundaries")["local_effects"]
    assert local(["x", "x"]) == (2, ["x"])
    assert local(["x"])[1] + local(["x"])[1] == ["x", "x"]
