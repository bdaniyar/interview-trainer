from secrets import token_urlsafe
from pydantic import SecretStr

def load_settings(environment):
    value = environment.get("NOTES_API_KEY")
    if not value or not value.strip():
        raise RuntimeError("NOTES_API_KEY is required")
    return SecretStr(value)

test_value = token_urlsafe(24)
masked = load_settings({"NOTES_API_KEY": test_value})
assert test_value not in repr(masked)
try:
    load_settings({})
except RuntimeError as error:
    assert str(error) == "NOTES_API_KEY is required"
else:
    raise AssertionError("missing credential must stop startup")
print("настройка проверена без раскрытия значения")
