from dataclasses import dataclass

@dataclass(frozen=True)
class ValidatedGrant:
    audience: str
    scopes: frozenset[str]

def may_create_event(grant):
    return grant.audience == "calendar-api" and "calendar:write" in grant.scopes

readonly = ValidatedGrant("calendar-api", frozenset({"calendar:read"}))
writer = ValidatedGrant("calendar-api", frozenset({"calendar:write"}))
assert not may_create_event(readonly)
assert may_create_event(writer)
print("чтение календаря не даёт разрешение на создание события")
