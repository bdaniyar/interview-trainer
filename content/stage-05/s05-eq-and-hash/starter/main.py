from dataclasses import dataclass

@dataclass(frozen=True)
class UserId:
    value: int

left, right = UserId(7), UserId(7)
print(left == right)
print({left: "Aida"}[right])
