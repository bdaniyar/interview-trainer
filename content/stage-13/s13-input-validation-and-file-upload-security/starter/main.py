from secrets import token_hex
from pydantic import BaseModel, ConfigDict, Field, ValidationError

class NoteFile(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    text: str = Field(min_length=1, max_length=60)

def prepare_note(body, may_upload):
    if not may_upload:
        raise PermissionError("upload denied")
    if len(body) > 128:
        raise ValueError("size limit")
    note = NoteFile.model_validate_json(body)
    return token_hex(16) + ".json", note.text

key, text = prepare_note(b'{"text":"Reading notes"}', may_upload=True)
assert text == "Reading notes" and len(key) == 37
try:
    prepare_note(b'{"text":"Reading notes"}', may_upload=False)
except PermissionError:
    pass
else:
    raise AssertionError("upload must require authorization")
try:
    prepare_note(b'{"text":"Reading notes","pages":2}', may_upload=True)
except ValidationError:
    print("корректная заметка подготовлена, неизвестное поле отклонено")
else:
    raise AssertionError("unexpected field accepted")
