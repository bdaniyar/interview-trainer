from dataclasses import dataclass, replace

@dataclass(frozen=True)
class RefreshSession:
    current_generation: int
    expires_at: int
    revoked: bool = False

def may_refresh(session, generation, now):
    return (
        not session.revoked
        and now < session.expires_at
        and generation == session.current_generation
    )

session = RefreshSession(current_generation=1, expires_at=100)
assert may_refresh(session, 1, now=20)
rotated = replace(session, current_generation=2)
assert not may_refresh(rotated, 1, now=21)
assert may_refresh(rotated, 2, now=21)
assert not may_refresh(replace(rotated, revoked=True), 2, now=21)
print("новое поколение разрешено, предыдущее и отозванное отклонены")
