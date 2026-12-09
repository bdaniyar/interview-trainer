def check_exchange(request, response, tools_enabled):
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0" or type(request.get("id")) not in (int,str):
        return "invalid_request"
    params = request.get("params")
    meta = params.get("_meta") if isinstance(params, dict) else None
    if not isinstance(meta, dict) or not isinstance(meta.get("io.modelcontextprotocol/clientCapabilities"),dict):
        return "invalid_request"
    if meta.get("io.modelcontextprotocol/protocolVersion") != "2026-07-28":
        return "unsupported_version"
    method = request.get("method")
    if method not in ("server/discover","tools/list","tools/call"):
        return "unknown_method"
    if method != "server/discover" and not tools_enabled:
        return "missing_capability"
    if method == "tools/call" and (not isinstance(params.get("name"),str) or not params["name"]
                                   or not isinstance(params.get("arguments"),dict)):
        return "invalid_request"
    if (not isinstance(response, dict) or response.get("jsonrpc") != "2.0"
            or type(response.get("id")) is not type(request["id"])
            or response.get("id") != request["id"]
            or ("result" in response) == ("error" in response)):
        return "invalid_response"
    result, error = response.get("result"), response.get("error")
    if "error" in response:
        return ("rpc_error" if isinstance(error,dict) and type(error.get("code")) is int
                and isinstance(error.get("message"),str) else "invalid_response")
    return "ok" if isinstance(result,dict) else "invalid_response"


if __name__ == "__main__":
    print(check_exchange({"jsonrpc":"2.0","id":1,"method":"tools/list","params":{
        "_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28",
                 "io.modelcontextprotocol/clientCapabilities":{}}}},
        {"jsonrpc":"2.0","id":1,"result":{}}, True))
