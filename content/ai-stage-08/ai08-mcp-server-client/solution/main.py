async def read_via_gateway(caller, bound, name, arguments, send):
    if caller != bound or name not in ("get_booking_summary", "search_notes"):
        return ("unavailable", "")
    if not isinstance(arguments, dict):
        return ("unavailable", "")
    if name == "get_booking_summary":
        value = arguments.get("booking_id")
        if set(arguments) != {"booking_id"} or type(value) is not int or not 0 < value <= 2147483647:
            return ("unavailable", "")
    else:
        value = arguments.get("query")
        if set(arguments) != {"query"} or not isinstance(value, str) or not 0 < len(value.strip()) <= len(value) <= 120:
            return ("unavailable", "")
    try:
        result = await send(name, arguments)
    except (RuntimeError, TimeoutError):
        return ("unavailable", "")
    if (not isinstance(result,dict) or set(result) != {"outcome","value"}
            or result.get("outcome") != "ok" or not isinstance(result.get("value"),str)):
        return ("unavailable", "")
    return ("ok", result["value"])


if __name__ == "__main__":
    import asyncio
    async def send(name, arguments):
        return {"outcome":"ok","value":"confirmed"}
    print(asyncio.run(read_via_gateway("alice","alice","get_booking_summary",{"booking_id":42},send)))
