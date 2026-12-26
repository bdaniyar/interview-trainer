from datetime import date
from pydantic import BaseModel, Field

class ProfilePatch(BaseModel):
    display_name: str | None = Field(default=None, serialization_alias="displayName")
    changed_on: date = date(2026, 1, 1)

absent = ProfilePatch()
explicit = ProfilePatch(display_name=None)
print(absent.model_dump(exclude_unset=True))
print(explicit.model_dump(mode="json", by_alias=True, exclude_unset=True))
print(type(explicit.model_dump()["changed_on"]).__name__)
print(type(explicit.model_dump(mode="json")["changed_on"]).__name__)
