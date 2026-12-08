async def read_via_gateway(caller, bound, name, arguments, send):
    raise NotImplementedError


if __name__ == "__main__":
    import asyncio
    async def send(name, arguments):
        return {"outcome":"ok","value":"confirmed"}
    print(asyncio.run(read_via_gateway("alice","alice","get_booking_summary",{"booking_id":42},send)))
