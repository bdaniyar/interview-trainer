from dataclasses import dataclass
import pytest
from main import require_role

@dataclass
class User: roles: set[str]

def protected_delete():
    @require_role("admin")
    def delete(user, item_id):
        return item_id

    return delete


def test_allows():
    assert protected_delete()(User({"admin"}), 7) == 7


def test_denies():
    delete = protected_delete()
    with pytest.raises(PermissionError):
        delete(User({"reader"}), 7)


def test_metadata():
    assert protected_delete().__name__ == "delete"


def test_denial_precedes_side_effect():
    recorded = []

    @require_role("editor")
    def publish(user, note_id):
        recorded.append(note_id)
        return note_id

    with pytest.raises(PermissionError):
        publish(User({"reader"}), 17)
    assert recorded == []
    assert publish(User({"editor"}), 21) == 21
    assert recorded == [21]


def test_required_roles_are_not_interchangeable():
    recorded = []
    for required, other in [("admin", "editor"), ("editor", "admin")]:
        @require_role(required)
        def save(user):
            recorded.append(user)

        with pytest.raises(PermissionError):
            save(User({other}))
        assert recorded == []


def test_forwards_user_and_keyword_argument():
    @require_role("editor")
    def tag_note(user, note_id, *, tag):
        return user, note_id, tag

    editor = User({"editor"})
    assert tag_note(editor, 19, tag="draft") == (editor, 19, "draft")


def test_additional_role_does_not_cancel_admin_access():
    user = User({"admin", "editor"})
    assert protected_delete()(user, 9) == 9
