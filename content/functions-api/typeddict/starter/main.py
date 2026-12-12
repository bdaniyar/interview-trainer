from typing import Literal, NotRequired, TypedDict

class UserPayload(TypedDict):
    email: str
    role: Literal["reader", "writer"]
    display_name: NotRequired[str]

user: UserPayload = {"email": "a@example.org", "role": "reader"}
print(type(user).__name__, user["role"])
print("display_name" in user)
print(user.get("display_name", "guest"))
