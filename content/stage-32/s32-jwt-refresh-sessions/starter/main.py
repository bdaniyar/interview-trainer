from dataclasses import dataclass, field


@dataclass
class RefreshSession:
    current_digest: str
    expires_at: int
    used_digests: set[str] = field(default_factory=set)
    revoked: bool = False

    def rotate(self, presented: str, replacement: str, now: int) -> str:
        if self.revoked or now >= self.expires_at:
            return "denied"
        if presented in self.used_digests:
            self.revoked = True
            return "reuse_detected"
        if presented != self.current_digest:
            return "denied"
        if not replacement or replacement == presented or replacement in self.used_digests:
            raise ValueError("Нужен новый идентификатор")
        self.used_digests.add(presented)
        self.current_digest = replacement
        return "rotated"


session = RefreshSession("old", expires_at=100)
assert session.rotate("unknown", "next", now=10) == "denied"
assert session.rotate("old", "next", now=11) == "rotated"
assert session.rotate("old", "unused", now=12) == "reuse_detected"
assert session.rotate("next", "another", now=13) == "denied"
print("revoked", session.revoked, "used", len(session.used_digests))
