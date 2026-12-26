def can_edit(user, obj=None):
    if not (user.is_active and user.is_staff and user.has_perm("catalog.change_book")):
        return False
    if obj is None:
        return True
    return obj.editor_id == user.pk and obj.state == "draft"
