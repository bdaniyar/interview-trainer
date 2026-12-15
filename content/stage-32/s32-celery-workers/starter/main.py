files = set()
outputs = {}

def publish_variants(image_id: str, *, decoding_ok: bool, stop=False) -> str:
    if image_id in outputs:
        return "already-ready"
    if not decoding_ok:
        return "invalid"
    small, large = f"{image_id}/small.webp", f"{image_id}/large.webp"
    files.add(small)
    if stop:
        return "interrupted"
    files.add(large)
    outputs[image_id] = (small, large)
    return "ready"

for stop in (True, False, False):
    status = publish_variants("upload-1", decoding_ok=True, stop=stop)
    print(status, len(files), len(outputs))

assert publish_variants("upload-2", decoding_ok=False) == "invalid"
assert len(outputs) == 1 and len(outputs["upload-1"]) == 2
