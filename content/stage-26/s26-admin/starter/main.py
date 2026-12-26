def can_edit(user, obj=None):
    raise NotImplementedError


if __name__ == "__main__":
    for permissions in [{"catalog.view_book"}, {"catalog.change_book"}]:
        edit = "catalog.change_book" in permissions
        view = edit or "catalog.view_book" in permissions
        print(view, edit)


if __name__ == "__main__":
    try:
        from types import SimpleNamespace

        editor = SimpleNamespace(
            is_active=True, is_staff=True, pk=7, has_perm={"catalog.change_book"}.__contains__
        )
        for state in ["draft", "published"]:
            print(can_edit(editor, SimpleNamespace(editor_id=7, state=state)))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
