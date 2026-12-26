permissions = {
    "reader": {"note:read"},
    "editor": {"note:read", "note:edit"},
}
writes = []

def may_edit(role, team, note_team):
    if not team or team != note_team:
        return False
    return "note:edit" in permissions.get(role, set())

def rename(role, team, note_team, title):
    if not may_edit(role, team, note_team):
        return 403
    writes.append(title)
    return 204

print(rename("editor", "north", "south", "A"), writes)
print(rename("editor", None, None, "B"), writes)
print(rename("editor", "north", "north", "C"), writes)
