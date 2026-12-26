from pydantic import BaseModel, StrictInt, ValidationError


class Wire(BaseModel):
    nights: StrictInt


for value in ("2", 0, 2):
    try:
        data = Wire.model_validate({"nights": value})
    except ValidationError:
        print("wire rejected")
        continue
    print("accepted" if 1 <= data.nights <= 14 else "domain rejected")
