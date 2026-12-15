def can_read(*, visibility: str, is_member: bool) -> bool:
    if visibility == "public":
        return True
    if visibility == "members":
        return is_member
    return False

assert can_read(visibility="public", is_member=False)
assert can_read(visibility="members", is_member=True)
assert not can_read(visibility="members", is_member=False)
assert not can_read(visibility="unknown", is_member=True)
for member in (True, False):
    print(member, can_read(visibility="members", is_member=member))
