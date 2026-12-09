from dataclasses import dataclass

@dataclass(frozen=True)
class Material:
    community: int
    owner: int

def can_edit(user: int, material: Material, memberships: dict[tuple[int, int], str]) -> bool:
    role = memberships.get((user, material.community))
    return role == "moderator" or (role == "member" and user == material.owner)

roles = {(7, 10): "moderator", (8, 10): "member"}
assert can_edit(7, Material(10, 8), roles)
assert not can_edit(7, Material(20, 8), roles)
assert can_edit(8, Material(10, 8), roles)
assert not can_edit(8, Material(10, 9), roles)
del roles[(7, 10)]
assert not can_edit(7, Material(10, 8), roles)
print("Границы сообщества и отзыв роли проверены")
