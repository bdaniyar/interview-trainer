from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class BookingPatch(BaseModel):
    model_config = ConfigDict(extra="allow")
    guest_name: str | None = Field(default=None, serialization_alias="guestName")
    arrival_on: date | None = Field(default=None, serialization_alias="arrivalOn")
    notify: bool = False
    internal_note: str | None = None


def public_patch(data):
    patch = BookingPatch.model_validate(data)
    return patch.model_dump(
        mode="json",
        by_alias=True,
        include={"guest_name", "arrival_on", "notify"},
        exclude_unset=True,
    )
