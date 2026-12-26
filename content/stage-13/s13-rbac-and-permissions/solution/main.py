def on_note(memberships, team, action, perform):
    rights = {
        "reader": {"note:read"},
        "editor": {"note:read", "note:edit"},
    }
    role = memberships.get(team)
    if not team or action not in rights.get(role, set()):
        return False
    perform()
    return True
