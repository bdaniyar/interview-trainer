def read_report(scopes, load):
    if scopes is None:
        return 401, "Bearer", None
    if "reports:read" not in scopes:
        return 403, 'Bearer error="insufficient_scope"', None
    return 200, None, load()
