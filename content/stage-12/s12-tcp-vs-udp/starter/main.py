def feed(tail, chunk):
    raise NotImplementedError


if __name__ == "__main__":
    buf = b""
    for chunk in [b"\x03G", b"ET\x02OK"]:
        buf += chunk
        while buf and len(buf) >= 1 + buf[0]:
            end = 1 + buf[0]
            print("команда", buf[1:end])
            buf = buf[end:]
        print("остаток", len(buf))


if __name__ == "__main__":
    try:
        print(feed(b"GE", b"T\nOK\nN"))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
