import pytest

from main import launch_args


def test_keep_both_defaults():
    assert launch_args(["python", "-m"], ["worker", "--dry"], []) == [
        "python", "-m", "worker", "--dry"
    ]
    assert launch_args(["api"], [], []) == ["api"]


def test_replace_all_defaults_and_keep_word_boundaries():
    actual = launch_args(["tool", "new"], ["--id", "3"], ["--title", "a b", ""])
    assert actual == ["tool", "new", "--title", "a b", ""]


def test_no_entrypoint():
    assert launch_args([], ["sleep", "3"], []) == ["sleep", "3"]
    assert launch_args([], ["sleep", "3"], ["--help"]) == ["--help"]


def test_missing_command():
    with pytest.raises(ValueError):
        launch_args([], [], [])


def test_independent_list():
    for args in ((["a"], ["b"], ["c"]), ([], ["b"], []), ([], [], ["c"])):
        before = [x.copy() for x in args]
        result = launch_args(*args)
        result.append("changed")
        assert list(args) == before
