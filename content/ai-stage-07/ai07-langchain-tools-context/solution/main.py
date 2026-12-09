async def get_summary(actor, arguments, policies, read):
    if (not isinstance(arguments, dict) or set(arguments) != {"booking_id"}
            or type(arguments["booking_id"]) is not int or arguments["booking_id"] <= 0
            or arguments["booking_id"] > 2147483647):
        return ("invalid_arguments", None)
    number = arguments["booking_id"]
    tenant, subject, scopes = actor
    if "booking:read" not in scopes or policies.get(number) != (tenant, subject, False):
        return ("unavailable", None)
    return ("ok", await read(number))


if __name__ == "__main__":
    import asyncio
    async def read(number):
        return "confirmed"
    print(asyncio.run(get_summary(("north", "alice", {"booking:read"}),
                                  {"booking_id": 7}, {7: ("north", "alice", False)}, read)))
