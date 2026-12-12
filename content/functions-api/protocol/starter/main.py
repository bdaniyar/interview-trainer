from typing import Protocol

class UserReader(Protocol):
    def get(self, user_id: int) -> str | None: ...

class MemoryUsers:
    def get(self, user_id: int) -> str | None:
        return {7: "Aida"}.get(user_id)

def load(repo: UserReader, user_id: int) -> str:
    name = repo.get(user_id)
    return "missing" if name is None else name

users = MemoryUsers()
print(load(users, 7))
print(load(users, 8))
