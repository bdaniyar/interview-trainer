import json
from copy import deepcopy

from main import access_line


def test_response_fields():
    item = {"request_id": "q42", "route": "/items/{pk}", "status": 503}
    line = access_line(item)
    assert isinstance(line, str)
    data = json.loads(line)
    assert data == {"event": "http_finished", **item}
    assert type(data["status"]) is int


def test_allowlist_and_original_record(capsys):
    item = {"request_id": "other", "route": "/", "status": 204, "event": "spoof",
            "authorization": "demo", "body": {"ignored": 9}, "new_field": "unused"}
    original = deepcopy(item)
    data = json.loads(access_line(item))
    assert data == {"event": "http_finished", "request_id": "other", "route": "/", "status": 204}
    assert item == original
    assert capsys.readouterr() == ("", "")


def test_one_line_round_trip():
    item = {"request_id": 'a\r\nb"', "route": '/книги/\\новое', "status": 404}
    line = access_line(item)
    assert "\n" not in line and "\r" not in line
    assert json.loads(line) == {"event": "http_finished", **item}
