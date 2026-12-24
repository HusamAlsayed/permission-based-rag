"""Traces and logs, exported with OpenTelemetry to Tempo and Loki and read in Grafana.

FastAPI creates one server span per request and the Anthropic SDK one per LLM call. To see
another step in a trace, wrap it: `with span("step"):`, or `@span("step")` on a function.
"""

import logging
import time
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Lock
from urllib.parse import quote

from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.exporter.otlp.proto.http.log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.logging.handler import LoggingHandler
from opentelemetry.sdk.logs import LoggerProvider, LogRecordLimits
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, SpanLimits, SpanProcessor, TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace.sampling import (
    Decision,
    ParentBased,
    Sampler,
    SamplingResult,
)
from opentelemetry.trace import Link, Span, SpanKind, StatusCode, TraceState
from opentelemetry.util.types import Attributes, AttributeValue
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.config import TelemetryConfig

# Loki rejects entries with more than 64 KB of attributes. Without these limits a caller
# could keep a request out of the logs by sending a huge path or header.
MAX_SPAN_ATTRIBUTE_LENGTH = 1024
MAX_LOG_ATTRIBUTE_LENGTH = 16_384

# Per batch, retries included. When a backend is down, stopping the server waits this long
# for each batch still queued.
EXPORT_TIMEOUT_SECONDS = 3

_tracer = trace.get_tracer("app")
_access_logger = logging.getLogger("app.access")


@contextmanager
def span(name: str, **attributes: AttributeValue) -> Iterator[Span]:
    """Trace one step of a request. Never put document text or credentials in attributes.

    As a decorator it is for plain functions only: on an async or generator function it
    would end before the body runs. Use `with` inside those.
    """
    with _tracer.start_as_current_span(
        name,
        attributes=attributes,
        # Exception messages can contain document text or internals; they go to the log only.
        record_exception=False,
        set_status_on_exception=False,
    ) as current:
        try:
            yield current
        except Exception as exc:
            current.set_attribute("error.type", type(exc).__qualname__)
            current.set_status(StatusCode.ERROR)
            raise


class CallerMiddleware:
    """Adds who is calling to the server span. The user id is added once authenticated."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            current = trace.get_current_span()
            # Behind a proxy, uvicorn has already replaced this with the forwarded address.
            if client := scope.get("client"):
                current.set_attribute("client.address", client[0])
            if user_agent := Headers(scope=scope).get("user-agent"):
                current.set_attribute("user_agent.original", user_agent)
            # No endpoint reads the query string, so whatever is in it was sent by mistake,
            # possibly a password or a question. FastAPI has already put it on the span.
            if scope.get("query_string"):
                current.set_attribute("url.query", "REDACTED")
        await self._app(scope, receive, send)


class AccessLog(SpanProcessor):
    """Logs every request, including those whose trace is not exported because of sampling."""

    def on_end(self, span: ReadableSpan) -> None:
        if span.kind is not SpanKind.SERVER:
            return
        attributes = dict(span.attributes or {})
        duration_ms = ((span.end_time or 0) - (span.start_time or 0)) / 1e6
        _access_logger.info(
            "%s %s %s %.0fms client=%s user=%s",
            attributes.get("http.request.method"),
            # The path is already decoded: quoting stops line breaks from forging entries.
            quote(str(attributes.get("url.path", ""))),
            attributes.get("http.response.status_code"),
            duration_ms,
            attributes.get("client.address"),
            attributes.get("user.id"),
            extra={**attributes, "duration_ms": duration_ms},
        )


class RateLimitedSampler(Sampler):
    """Exports every trace up to a number per second, and none beyond that."""

    def __init__(self, max_per_second: int) -> None:
        self._max_per_second = max_per_second
        self._lock = Lock()
        self._second = 0
        self._count = 0

    def should_sample(
        self,
        parent_context: Context | None,
        trace_id: int,
        name: str,
        kind: SpanKind | None = None,
        attributes: Attributes = None,
        links: Sequence[Link] | None = None,
        trace_state: TraceState | None = None,
    ) -> SamplingResult:
        second = int(time.monotonic())
        with self._lock:
            if second != self._second:
                self._second, self._count = second, 0
            self._count += 1
            allowed = self._count <= self._max_per_second
        # RECORD_ONLY rather than DROP: the access log still needs the span's attributes.
        return SamplingResult(Decision.RECORD_AND_SAMPLE if allowed else Decision.RECORD_ONLY)

    def get_description(self) -> str:
        return f"RateLimitedSampler{{{self._max_per_second}}}"


def new_tracer_provider(config: TelemetryConfig) -> TracerProvider:
    limited = RateLimitedSampler(config.max_traces_per_second)
    provider = TracerProvider(
        resource=_resource(config),
        # A caller may continue its own trace, but does not decide whether we keep it.
        sampler=ParentBased(
            limited, remote_parent_sampled=limited, remote_parent_not_sampled=limited
        ),
        span_limits=SpanLimits(max_attribute_length=MAX_SPAN_ATTRIBUTE_LENGTH),
    )
    provider.add_span_processor(AccessLog())
    return provider


def setup_telemetry(config: TelemetryConfig) -> Callable[[], None]:
    """Start exporting. Returns the function that sends what is left and stops."""
    if not config.enabled:
        return lambda: None

    tracer_provider = new_tracer_provider(config)
    tracer_provider.add_span_processor(
        BatchSpanProcessor(
            OTLPSpanExporter(endpoint=config.traces_url, timeout=EXPORT_TIMEOUT_SECONDS)
        )
    )
    trace.set_tracer_provider(tracer_provider)

    logger_provider = LoggerProvider(
        resource=_resource(config),
        log_record_limits=LogRecordLimits(max_attribute_length=MAX_LOG_ATTRIBUTE_LENGTH),
    )
    logger_provider.add_log_record_processor(
        BatchLogRecordProcessor(
            OTLPLogExporter(endpoint=config.logs_url, timeout=EXPORT_TIMEOUT_SECONDS)
        )
    )
    # Libraries log request bodies at DEBUG, and those contain document text.
    handler = LoggingHandler(level=logging.INFO, logger_provider=logger_provider)
    # Exporting the exporter's own failures would only produce more of them.
    handler.addFilter(lambda record: not record.name.startswith("opentelemetry"))
    logging.getLogger().addHandler(handler)
    # The dashboard is built on the access log, so server.log_level does not silence it.
    _access_logger.setLevel(logging.INFO)

    def shutdown() -> None:
        # In parallel, so that two backends that are down cost one timeout and not two.
        with ThreadPoolExecutor() as pool:
            pool.submit(tracer_provider.shutdown)
            pool.submit(logger_provider.shutdown)

    return shutdown


def _resource(config: TelemetryConfig) -> Resource:
    return Resource.create({"service.name": config.service_name})
