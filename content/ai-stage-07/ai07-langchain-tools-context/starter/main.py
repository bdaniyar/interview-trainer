async def get_summary(actor, arguments, policies, read):
    raise NotImplementedError


if __name__ == "__main__":
    import asyncio
    async def read(number):
        return "confirmed"
    print(asyncio.run(get_summary(("north", "alice", {"booking:read"}),
                                  {"booking_id": 7}, {7: ("north", "alice", False)}, read)))
