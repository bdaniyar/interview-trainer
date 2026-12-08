from main import check_exchange

VERSION = "io.modelcontextprotocol/protocolVersion"
CAPS = "io.modelcontextprotocol/clientCapabilities"


def packet(method="tools/list", version="2026-07-28", **params):
    return {"jsonrpc":"2.0","id":5,"method":method,"params":{"_meta":{VERSION:version,CAPS:{}},**params}}


def reply(**result):
    return {"jsonrpc":"2.0","id":5,**result}


def test_discovery_and_list_capability():
    assert check_exchange(packet("server/discover"), reply(result={}), False) == "ok"
    assert check_exchange(packet(), reply(result={}), False) == "missing_capability"
    assert check_exchange(packet(), reply(result={}), True) == "ok"


def test_versions_and_methods_are_not_interchangeable():
    assert check_exchange(packet(version="2025-11-25"), reply(result={}), True) == "unsupported_version"
    assert check_exchange(packet("initialize"), reply(result={}), True) == "unknown_method"


def test_rpc_metadata_names_are_exact():
    request = packet()
    del request["params"]["_meta"][CAPS]
    request["params"]["_meta"]["clientCapabilities"] = {}
    assert check_exchange(request, reply(result={}), True) == "invalid_request"


def test_arguments_and_response_shape():
    assert check_exchange(packet("tools/call", name="read"), reply(result={}), True) == "invalid_request"
    good = packet("tools/call", name="read",arguments={})
    assert check_exchange(good, reply(result={})|{"id":"5"}, True) == "invalid_response"
    assert check_exchange(good, reply(result={})|{"id":6}, True) == "invalid_response"
    assert check_exchange(good, reply(result={},error={}), True) == "invalid_response"
    assert check_exchange(good, reply(error={"code":-32602,"message":"bad"}), True) == "rpc_error"
