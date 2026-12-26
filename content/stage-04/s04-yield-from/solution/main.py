def stream_rows(pages):
    for page in pages:
        yield from page
