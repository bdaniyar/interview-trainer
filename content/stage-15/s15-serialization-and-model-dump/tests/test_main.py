import json
from copy import deepcopy
from datetime import date

import pytest
from main import public_patch
from pydantic import ValidationError


def test_omitted_and_explicit_defaults():
    assert public_patch({}) == {}
    result = public_patch({"guest_name": None, "notify": False})
    assert result == {"guestName": None, "notify": False}
    assert result["notify"] is False
    assert public_patch({"arrival_on": None}) == {"arrivalOn": None}


def test_aliases_json_values_and_no_mutation():
    data = {"guest_name": "Айдана", "arrival_on": date(2028, 2, 29), "notify": True}
    before = deepcopy(data)
    result = public_patch(data)
    assert data == before
    assert isinstance(result, dict)
    assert json.loads(json.dumps(result)) == {
        "guestName": "Айдана", "arrivalOn": "2028-02-29", "notify": True,
    }
    assert public_patch({"arrival_on": "2026-01-01"}) == {"arrivalOn": "2026-01-01"}


def test_public_fields_only():
    private = {"internal_note": "staff", "extra_status": "draft"}
    assert public_patch(private) == {}
    assert public_patch({**private, "guest_name": "A"}) == {"guestName": "A"}


def test_invalid_date_is_not_serialized():
    with pytest.raises(ValidationError):
        public_patch({"arrival_on": "2026-02-29"})
