import json
import logging
from collections.abc import Iterator
from typing import cast

import pytest
from fastapi.testclient import TestClient
from opentelemetry import trace
from opentelemetry.sdk.logs.export import InMemoryLogRecordExporter
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind, StatusCode

from app.api.deps import Services
from app.api.server import new_api
from app.config import TelemetryConfig, load_config
from app.domain.documents import Vector
from app.telemetry import new_tracer_provider, setup_telemetry, span
from tests.conftest import CONFIG_PATH, FakeEmbedder, Login

_exporter = InMemorySpanExporter()


@pytest.fixture(scope="module")
def _tracing() -> None:
    """OpenTelemetry accepts one global provider per process, hence the module scope."""
    provider = new_tracer_provider(load_config(CONFIG_PATH).telemetry)
    provider.add_span_processor(SimpleSpanProcessor(_exporter))
    trace.set_tracer_provider(provider)


@pytest.fixture
def exporter(_tracing: None) -> Iterator[InMemorySpanExporter]:
    _exporter.clear()
    yield _exporter
    _exporter.clear()


def server_span(exporter: InMemorySpanExporter) -> ReadableSpan:
    (found,) = [s for s in exporter.get_finished_spans() if s.kind is SpanKind.SERVER]
    return found


def test_request_span_names_endpoint_caller_and_ip(
    client: TestClient, login: Login, exporter: InMemorySpanExporter
) -> None:
    client.delete("/v1/documents/abc", headers=login("team-0") | {"User-Agent": "curl"})

    found = server_span(exporter)
    assert found.attributes is not None
    assert found.attributes["http.route"] == "/v1/documents/{doc_id}"
    assert found.attributes["http.response.status_code"] == 404
    assert found.attributes["client.address"] == "testclient"
    assert found.attributes["user_agent.original"] == "curl"
    assert found.attributes["user.id"] == "someone"


def test_steps_of_a_request_are_children_of_its_span(
    client: TestClient, login: Login, exporter: InMemorySpanExporter
) -> None:
    client.post("/v1/search", json={"query": "q"}, headers=login("team-0"))

    (step,) = [s for s in exporter.get_finished_spans() if s.name == "qdrant.search"]
    parent = server_span(exporter)
    assert step.parent is not None and parent.context is not None
    assert step.parent.span_id == parent.context.span_id


@pytest.mark.parametrize("flags", ["00", "01"])
def test_callers_trace_is_continued_whatever_its_sampling_flag(
    client: TestClient, exporter: InMemorySpanExporter, flags: str
) -> None:
    trace_id = "0af7651916cd43dd8448eb211c80319c"
    client.get("/nope", headers={"traceparent": f"00-{trace_id}-b7ad6b7169203331-{flags}"})

    context = server_span(exporter).context
    assert context is not None
    assert context.trace_id == int(trace_id, 16)


def test_access_log_carries_the_attributes_grafana_filters_on(
    client: TestClient,
    login: Login,
    exporter: InMemorySpanExporter,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, "app.access"):
        client.post("/v1/search", json={"query": "secret"}, headers=login("team-0"))
        client.get("/a%0Ab")

    search, unknown = [r for r in caplog.records if r.name == "app.access"]
    assert vars(search)["http.route"] == "/v1/search"
    assert vars(search)["user.id"] == "someone"
    assert vars(search)["duration_ms"] > 0
    assert "secret" not in str(vars(search))
    assert "\n" not in unknown.getMessage()


def test_query_string_is_neither_traced_nor_logged(
    client: TestClient, exporter: InMemorySpanExporter, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, "app.access"):
        client.post("/v1/auth/login?password=hunter2", json={})
        client.get("/nope?token=hunter2")

    assert len(caplog.records) == 2
    assert all("hunter2" not in str(vars(record)) for record in caplog.records)
    assert all("hunter2" not in s.to_json() for s in exporter.get_finished_spans())


def test_failed_request_is_logged_without_details_in_the_trace(
    client: TestClient,
    login: Login,
    exporter: InMemorySpanExporter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def explode(self: FakeEmbedder, text: str) -> Vector:
        with span("step"):
            raise RuntimeError("secret detail")

    monkeypatch.setattr(FakeEmbedder, "embed_query", explode)
    client.post("/v1/search", json={"query": "q"}, headers=login("team-0"))

    assert server_span(exporter).status.status_code is StatusCode.ERROR
    assert all("secret detail" not in s.to_json() for s in exporter.get_finished_spans())


def test_sampling_limits_traces_but_not_the_access_log(
    caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = 100.0
    monkeypatch.setattr("time.monotonic", lambda: now)
    exporter = InMemorySpanExporter()
    provider = _provider(max_traces_per_second=2)
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("test")

    def request() -> None:
        with tracer.start_as_current_span("request", kind=SpanKind.SERVER):
            tracer.start_span("step").end()

    with caplog.at_level(logging.INFO, "app.access"):
        for _ in range(5):
            request()
        assert [s.name for s in exporter.get_finished_spans()] == ["step", "request"] * 2
        now = 101.0
        request()

    assert len(exporter.get_finished_spans()) == 6
    assert len([r for r in caplog.records if r.name == "app.access"]) == 6


def test_setup_exports_the_right_logs_and_flushes_on_shutdown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    logs, spans = InMemoryLogRecordExporter(), InMemorySpanExporter()
    monkeypatch.setattr("app.telemetry.OTLPLogExporter", lambda endpoint, timeout: logs)
    monkeypatch.setattr("app.telemetry.OTLPSpanExporter", lambda endpoint, timeout: spans)
    providers: list[TracerProvider] = []
    monkeypatch.setattr("opentelemetry.trace.set_tracer_provider", providers.append)
    root = logging.getLogger()
    monkeypatch.setattr(root, "handlers", [])
    monkeypatch.setattr(root, "level", logging.WARNING)

    shutdown = setup_telemetry(load_config(CONFIG_PATH).telemetry)
    with providers[0].get_tracer("test").start_as_current_span("request", kind=SpanKind.SERVER):
        logging.getLogger("app.test").warning("kept")
        logging.getLogger("opentelemetry.exporter").warning("would loop")
    shutdown()

    exported = [str(item.log_record.body) for item in logs.get_finished_logs()]
    assert exported[0] == "kept"
    # The access log is there although the root level is WARNING.
    assert len(exported) == 2 and exported[1].endswith("user=None")
    assert [s.name for s in spans.get_finished_spans()] == ["request"]


def test_api_calls_on_shutdown_when_it_stops() -> None:
    calls: list[str] = []
    with TestClient(new_api(cast(Services, object()), on_shutdown=lambda: calls.append("stop"))):
        assert calls == []
    assert calls == ["stop"]


def test_dashboard_offers_every_endpoint() -> None:
    root = CONFIG_PATH.parent
    dashboard = json.loads((root / "monitoring/grafana/dashboards/endpoints.json").read_text())
    (endpoint,) = [v for v in dashboard["templating"]["list"] if v["name"] == "endpoint"]
    paths = json.loads((root / "openapi.json").read_text())["paths"]
    assert endpoint["query"].split(",") == sorted(paths)


def _provider(*, max_traces_per_second: int) -> TracerProvider:
    config: TelemetryConfig = load_config(CONFIG_PATH).telemetry
    return new_tracer_provider(
        config.model_copy(update={"max_traces_per_second": max_traces_per_second})
    )
