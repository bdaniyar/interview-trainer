outputs: dict[str, tuple[str, str]] = {}

def publish_variants(image_id: str, *, decoding_ok: bool) -> str:
    if image_id in outputs:
        return "already-ready"
    if not decoding_ok:
        return "invalid"
    outputs[image_id] = (f"{image_id}/small.webp", f"{image_id}/large.webp")
    return "ready"

assert publish_variants("upload-1", decoding_ok=True) == "ready"
assert publish_variants("upload-1", decoding_ok=True) == "already-ready"
assert publish_variants("upload-2", decoding_ok=False) == "invalid"
assert len(outputs) == 1 and len(outputs["upload-1"]) == 2
print(outputs["upload-1"])
