from types import SimpleNamespace

from main import can_edit


def user(active=True, staff=True, code="catalog.change_book"):
    return SimpleNamespace(is_active=active, is_staff=staff, pk=16, has_perm={code}.__contains__)


def book(editor=16, state="draft"):
    return SimpleNamespace(editor_id=editor, state=state)


def test_general_permission_without_a_book():
    assert can_edit(user()) is True
    assert can_edit(user(), None) is True
    assert can_edit(user(code="catalog.view_book")) is False


def test_site_access():
    for actor in [user(active=False), user(staff=False)]:
        assert can_edit(actor) is False
        assert can_edit(actor, book()) is False


def test_model_permission():
    for code in ["catalog.change_author", "catalog.view_book", "other.change_book"]:
        assert can_edit(user(code=code), book()) is False


def test_assigned_editor_only():
    assert can_edit(user(), book()) is True
    assert can_edit(user(), book(editor=7)) is False


def test_only_drafts():
    for state in ["published", "archived", "draft_old"]:
        assert can_edit(user(), book(state=state)) is False
