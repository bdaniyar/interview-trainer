from main import active_emails

def test_filters_and_normalizes():
    users = [
        {"active": True, "email": " A@EXAMPLE.COM "},
        {"active": False, "email": "b@example.com"},
        {"active": True},
    ]
    assert active_emails(users) == ["a@example.com"]


def test_ignore_blank_address_between_valid_ones():
    users = [{"active": True, "email": address} for address in (" Z@x.io ", "   ", "a@x.io")]
    before = [user.copy() for user in users]
    assert active_emails(users) == ["z@x.io", "a@x.io"]
    assert users == before


def test_one_address_per_active_user():
    users = [
        {"active": True, "email": " A@x.io "},
        {"active": True, "email": "b@x.io"},
        {"active": True, "email": "a@x.io"},
        {"active": True, "email": "b@x.io"},
    ]
    assert active_emails(users) == ["a@x.io", "b@x.io", "a@x.io", "b@x.io"]
