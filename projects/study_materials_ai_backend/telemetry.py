"""Small redacted OpenTelemetry exporter for the terminal-based lab."""

import json

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator


SAFE_FIELDS = {"status", "cache_hit", "attempt", "http_status", "queue_wait_ms", "route", "model"}


class RedactedExporter(SpanExporter):
    def export(self, spans):
        for span in spans:
            print(json.dumps({
                "trace_id": format(span.context.trace_id, "032x"),
                "span_id": format(span.context.span_id, "016x"),
                "parent_id": format(span.parent.span_id, "016x") if span.parent else None,
                "span": span.name,
                "duration_ms": round((span.end_time - span.start_time) / 1_000_000, 3),
                "attributes": {key: value for key, value in (span.attributes or {}).items() if key in SAFE_FIELDS},
            }), flush=True)
        return SpanExportResult.SUCCESS


provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(RedactedExporter()))
tracer = provider.get_tracer("pythoria.p9")
propagation = TraceContextTextMapPropagator()


def span(name, **kwargs):
    return tracer.start_as_current_span(name, record_exception=False, set_status_on_exception=False, **kwargs)


def task_headers():
    headers = {}
    propagation.inject(headers)
    return headers
