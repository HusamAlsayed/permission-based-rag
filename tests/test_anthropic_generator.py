"""Checks the adapter against canned API responses; nothing leaves the machine."""

import json
from datetime import UTC, datetime

import anthropic
import httpx2
import pytest
from pydantic import JsonValue

from app.adapters.anthropic_generator import AnthropicAnswerGenerator
from app.config import Config
from app.domain.access import RoleName
from app.domain.documents import Chunk, DocumentId, GeneratedAnswer, SearchHit, SourceCitation
from app.errors import AppError, FailedPreconditionError, UnavailableError


def ask(
    config: Config, status: int, reply: dict[str, JsonValue]
) -> tuple[GeneratedAnswer, httpx2.Request]:
    requests: list[httpx2.Request] = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(status, json=reply)

    client = anthropic.Anthropic(
        api_key="test",
        base_url="http://llm.test",
        max_retries=0,
        http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handle)),
    )
    chunk = Chunk(
        doc_id=DocumentId("d"),
        index=0,
        title="Leave",
        category="hr",
        text="You get 25 days.",
        tags=(),
        allowed_roles=frozenset({RoleName("hr")}),
        updated_at=datetime.now(UTC),
    )
    hit = SearchHit(chunk=chunk, score=0.9)
    answer = AnthropicAnswerGenerator(config.llm, client).generate("How many days?", [hit])
    return answer, requests[0]


def message(stop_reason: str, *content: JsonValue) -> dict[str, JsonValue]:
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": list(content),
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def test_sends_documents_and_maps_citations(config: Config) -> None:
    citation: JsonValue = {
        "type": "char_location",
        "cited_text": "25 days",
        "document_index": 0,
        "document_title": "Leave",
        "start_char_index": 8,
        "end_char_index": 15,
    }
    reply = message(
        "end_turn",
        {"type": "thinking", "thinking": "", "signature": "s"},
        {"type": "text", "text": "You get "},
        {"type": "text", "text": "25 days.", "citations": [citation]},
    )

    answer, request = ask(config, 200, reply)

    assert answer == GeneratedAnswer("You get 25 days.", (SourceCitation(0, "25 days"),), False)
    sent = json.loads(request.content)
    assert sent["model"] == config.llm.model
    assert sent["output_config"] == {"effort": "medium"}
    assert sent["fallbacks"] == "default"
    assert request.headers["anthropic-beta"] == "server-side-fallback-2026-07-01"
    document, question = sent["messages"][0]["content"]
    assert document["source"]["data"] == "You get 25 days."
    assert question == {"type": "text", "text": "How many days?"}


def test_truncation_is_reported(config: Config) -> None:
    answer, _ = ask(config, 200, message("max_tokens", {"type": "text", "text": "You"}))
    assert answer.truncated


def test_refusal_is_an_error(config: Config) -> None:
    with pytest.raises(FailedPreconditionError):
        ask(config, 200, message("refusal"))


@pytest.mark.parametrize(
    ("status", "error"),
    [(429, UnavailableError), (500, UnavailableError), (529, UnavailableError), (401, AppError)],
)
def test_api_errors_are_translated(config: Config, status: int, error: type[AppError]) -> None:
    reply: dict[str, JsonValue] = {"type": "error", "error": {"type": "x", "message": "m"}}
    with pytest.raises(AppError) as caught:
        ask(config, status, reply)
    assert type(caught.value) is error
