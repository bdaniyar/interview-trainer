from dataclasses import dataclass


@dataclass(frozen=True)
class ResetGrant:
    user_id: int
    expires_at: int


def consume(grants: dict[str, ResetGrant], digest: str, now: int) -> int | None:
    grant = grants.pop(digest, None)
    if grant is None or now >= grant.expires_at:
        return None
    return grant.user_id


grants = {"first": ResetGrant(42, 300), "expired": ResetGrant(7, 100)}
assert consume(grants, "first", now=120) == 42
assert consume(grants, "first", now=121) is None
assert consume(grants, "expired", now=100) is None
print("Ссылка погашена один раз, просроченная отклонена")
