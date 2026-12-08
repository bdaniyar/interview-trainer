def check_exchange(request, response, tools_enabled):
    raise NotImplementedError


if __name__ == "__main__":
    print(check_exchange({"jsonrpc":"2.0","id":1,"method":"tools/list","params":{
        "_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28",
                 "io.modelcontextprotocol/clientCapabilities":{}}}},
        {"jsonrpc":"2.0","id":1,"result":{}}, True))
