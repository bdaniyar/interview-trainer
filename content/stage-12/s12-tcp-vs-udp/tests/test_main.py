from main import feed


def test_incomplete_and_empty():
    assert feed(b"", b"") == ([], b"")
    assert feed(b"hi", b"") == ([], b"hi")
    assert feed(b"A", b"B") == ([], b"AB")


def test_empty_frames_are_messages():
    assert feed(b"", b"\n\n") == ([b"", b""], b"")
    assert feed(b"A", b"\n\nX") == ([b"A", b""], b"X")


def test_preserve_raw_bytes():
    assert feed(b"\xff", b"\x00 \r\n\t") == ([b"\xff\x00 \r"], b"\t")


def test_all_two_chunk_boundaries():
    stream = "Зима\nДень\n\nт".encode()
    for cut in range(len(stream) + 1):
        first, tail = feed(b"", stream[:cut])
        second, rest = feed(tail, stream[cut:])
        assert first + second == ["Зима".encode(), "День".encode(), b""]
        assert rest == "т".encode()
