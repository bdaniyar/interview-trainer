from dataclasses import dataclass

@dataclass
class Window:
    period: int
    limit: int
    expires: int = 0
    count: int = 0

    def attempt(self, now: int) -> tuple[bool, int]:
        if now >= self.expires:
            self.expires = now + self.period
            self.count = 0
        self.count += 1
        return self.count <= self.limit, self.expires - now

quota = Window(period=10, limit=2)
assert quota.attempt(12) == (True, 10)
assert quota.attempt(13) == (True, 9)
assert quota.attempt(14) == (False, 8)
assert quota.attempt(22) == (True, 10)
window = Window(period=10, limit=2)
for t in [30, 39, 40, 40, 41]:
    print(t, window.attempt(t))
