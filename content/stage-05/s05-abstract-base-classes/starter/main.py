from abc import ABC, abstractmethod

class Repository(ABC):
    @abstractmethod
    def get(self, item_id): ...

class MemoryRepository(Repository):
    def get(self, item_id):
        return {"id": item_id}

repo = MemoryRepository()
print(repo.get(1))
print(repo.get(99))
