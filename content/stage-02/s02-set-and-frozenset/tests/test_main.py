from main import normalize_scopes

def test_normalizes(): assert normalize_scopes([" Read ", "WRITE", "read"]) == frozenset({"read", "write"})
def test_empty_values(): assert normalize_scopes(["", "  "]) == frozenset()
def test_immutable(): assert isinstance(normalize_scopes(["read"]), frozenset)


def test_internal_spaces_distinguish_scopes():
    assert normalize_scopes([" Read All ", "READALL", "Read  All"]) == frozenset({
        "read all", "readall", "read  all",
    })


def test_strip_whitespace_at_edges_only():
    scopes = ["\tREAD\t", "\nWrite Post\t", " \t\n"]
    assert normalize_scopes(scopes) == frozenset({"read", "write post"})
