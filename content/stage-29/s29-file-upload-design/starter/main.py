from dataclasses import dataclass

@dataclass
class Upload:
    owner: int
    staging_key: str
    limit_bytes: int
    ready_version: str | None = None

def finalize(upload: Upload, actor: int, key: str, size: int, verified_version: str) -> str:
    if actor != upload.owner or key != upload.staging_key:
        return "denied"
    if upload.ready_version is not None:
        return "ready" if upload.ready_version == verified_version else "conflict"
    if not 0 < size <= upload.limit_bytes or not verified_version:
        return "invalid"
    upload.ready_version = verified_version
    return "ready"

upload = Upload(owner=7, staging_key="stage/abc", limit_bytes=1000)
assert finalize(upload, 8, "stage/abc", 500, "v1") == "denied"
assert finalize(upload, 7, "stage/abc", 1001, "v1") == "invalid"
assert finalize(upload, 7, "stage/abc", 500, "v1") == "ready"
assert finalize(upload, 7, "stage/abc", 500, "v1") == "ready"
assert finalize(upload, 7, "stage/abc", 500, "v2") == "conflict"
print(upload.ready_version)
print(finalize(upload, 7, "stage/abc", 500, "v2"), upload.ready_version)
