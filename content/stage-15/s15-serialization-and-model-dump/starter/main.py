from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class BookingPatch(BaseModel):
    model_config = ConfigDict(extra="allow")
    guest_name: str | None = Field(default=None, serialization_alias="guestName")
    arrival_on: date | None = Field(default=None, serialization_alias="arrivalOn")
    notify: bool = False
    internal_note: str | None = None


def public_patch(data):
    raise NotImplementedError


if __name__ == "__main__":
    changes = {"guest_name": None, "notify": False, "internal_note": "test"}
    try:
        print(public_patch({}))
        print(public_patch(changes))
        print(public_patch({"arrival_on": date(2026, 7, 3)}))
    except NotImplementedError:
        print("Допиши public_patch и сравни пустой PATCH с очисткой имени.")
