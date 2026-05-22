"""OpenTelemetry helpers for MCP."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
import logging

from opentelemetry.context import Context
from opentelemetry.propagate import extract, inject
from opentelemetry.trace import SpanKind, get_tracer, get_current_span, format_trace_id, format_span_id

_tracer = get_tracer("mcp-python-sdk")

class OTelLogCorrelationFilter(logging.Filter):
    """Logging filter that injects trace context into log records.

    Adds `otel_trace_id` and `otel_span_id` attributes to every log record
    from the current active span. When no span is active, fields are empty strings.
    """
    def filter(self, record: logging.LogRecord) -> bool:
        span = get_current_span()
        ctx = span.get_span_context()
        if ctx and ctx.trace_id:
            record.otel_trace_id = format_trace_id(ctx.trace_id)
            record.otel_span_id = format_span_id(ctx.span_id)
        else:
            record.otel_trace_id = ""
            record.otel_span_id = ""
        return True

def enable_log_correlation(logger_name: str | None = None) -> None:
    """Install the OTel log correlation filter on a logger.

    Args:
        logger_name: Logger to attach to. None means root logger.
    """
    target = logging.getLogger(logger_name)
    target.addFilter(OTelLogCorrelationFilter())

@contextmanager
def otel_span(
    name: str,
    *,
    kind: SpanKind,
    attributes: dict[str, Any] | None = None,
    context: Context | None = None,
) -> Iterator[Any]:
    """Create an OTel span."""
    with _tracer.start_as_current_span(name, kind=kind, attributes=attributes, context=context) as span:
        yield span


def inject_trace_context(meta: dict[str, Any]) -> None:
    """Inject W3C trace context (traceparent/tracestate) into a `_meta` dict."""
    inject(meta)


def extract_trace_context(meta: dict[str, Any]) -> Context:
    """Extract W3C trace context from a `_meta` dict."""
    return extract(meta)
