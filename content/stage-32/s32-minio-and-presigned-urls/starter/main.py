def finalize(actor, owner, checked_version, current_version):
    if actor != owner or checked_version is None or current_version != checked_version:
        return None
    return checked_version

print(finalize(7, 7, "v1", "v2"))
