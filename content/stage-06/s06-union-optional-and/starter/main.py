def label(value: str | None) -> str:
    if value is None:
        return "guest"
    return value.strip()

print(label("  Aida  "))
print(label(None))
try:
    label()
except TypeError:
    print("missing argument")
