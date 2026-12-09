"""Request-scoped LangChain tools over the real, read-only P3 service."""
import json

from langchain_core.tools import StructuredTool, ToolException
from langsmith import tracing_context

from projects.booking_assistant.bookings import BookingArgs, Tools
from projects.booking_assistant.contracts import Principal, StrictModel


class LocalReadTool(StructuredTool):
    async def ainvoke(self, input, config=None, **kwargs):
        with tracing_context(enabled=False):
            return await super().ainvoke(input, config=config, **kwargs)

    def invoke(self, input, config=None, **kwargs):
        with tracing_context(enabled=False):
            return super().invoke(input, config=config, **kwargs)


def for_booking_request(service: Tools, actor: Principal):
    """Make new tools per request; never reuse a closure across actors."""
    async def invoke(name, arguments):
        try:
            response = await service.execute(actor, "lc-read", name, json.dumps(arguments))
        except Exception:
            raise ToolException("unavailable") from None
        return response.model_dump(mode="json", exclude_none=True)

    async def get_booking(booking_id: int):
        return await invoke("get_booking", {"booking_id": booking_id})

    async def list_my_bookings():
        return await invoke("list_my_bookings", {})

    return (
        LocalReadTool.from_function(
            coroutine=get_booking,
            args_schema=BookingArgs,
            description="Return a permitted booking summary by positive integer ID.",
            handle_validation_error="invalid_arguments",
            handle_tool_error="unavailable",
        ),
        LocalReadTool.from_function(
            coroutine=list_my_bookings,
            args_schema=StrictModel,
            description="List booking summaries visible to the current caller.",
            handle_validation_error="invalid_arguments",
            handle_tool_error="unavailable",
        ),
    )
