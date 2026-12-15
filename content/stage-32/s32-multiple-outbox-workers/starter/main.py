from dataclasses import dataclass

@dataclass
class Lease:
    generation: int = 0
    until: int = 0
    delivered: bool = False

    def claim(self, now: int) -> int | None:
        if self.delivered or now < self.until:
            return None
        self.generation += 1
        self.until = now + 5
        return self.generation

    def finish(self, generation: int, now: int) -> bool:
        if self.delivered or generation != self.generation or now >= self.until:
            return False
        self.delivered = True
        return True

lease = Lease()
old = lease.claim(10)
assert old == 1 and lease.claim(12) is None
new = lease.claim(15)
assert new == 2
assert not lease.finish(old, 16)
assert lease.finish(new, 16) and lease.claim(22) is None
print("Поколение", lease.generation, "завершено", lease.delivered)
