import uuid
from datetime import UTC, date, datetime, time
from typing import Self

from pydantic import Field

from app.api.schemas.base import (
    Content,
    DocumentIdStr,
    Label,
    QueryModel,
    RequestModel,
    ResponseModel,
    Title,
)
from app.domain.access import RoleName, UserId
from app.domain.documents import (
    Document,
    DocumentFilter,
    DocumentId,
    DocumentInfo,
    DocumentPage,
    StoredDocument,
)


class UpdateDocumentRequest(RequestModel):
    title: Title
    category: Label
    content: Content
    tags: list[Label] = Field(default=[], max_length=50, examples=[["api", "rollout"]])
    allowed_roles: list[str] = Field(
        min_length=1,
        description="Roles that may use this document. Names come from config.yaml.",
        examples=[["engineering", "support"]],
    )

    def to_domain(self, doc_id: DocumentId) -> Document:
        return Document(
            doc_id=doc_id,
            title=self.title,
            category=self.category,
            content=self.content,
            tags=tuple(self.tags),
            allowed_roles=frozenset(RoleName(role) for role in self.allowed_roles),
        )


class CreateDocumentRequest(UpdateDocumentRequest):
    doc_id: DocumentIdStr | None = Field(
        default=None,
        description="Generated if omitted.",
        examples=["eng-rollout-001"],
    )


class DocumentResponse(ResponseModel):
    doc_id: str = Field(examples=["eng-rollout-001"])
    chunks_indexed: int = Field(examples=[7])


class ListDocumentsQuery(QueryModel):
    """Filters are combined with AND."""

    writer: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
        description="User id of the document's creator.",
        examples=["alice"],
    )
    from_date: date | None = Field(
        default=None,
        description="Last updated on or after this day (UTC).",
        examples=["2026-01-01"],
    )
    to_date: date | None = Field(
        default=None,
        description="Last updated on or before this day (UTC).",
        examples=["2026-12-31"],
    )
    tags: list[Label] = Field(
        default=[],
        max_length=50,
        description="Repeat for several tags; a document must have all of them.",
        examples=[["api", "rollout"]],
    )
    search: str | None = Field(
        default=None,
        min_length=1,
        max_length=300,
        description="Text the title contains, ignoring case. Use /v1/search to search content.",
        examples=["playbook"],
    )
    limit: int = Field(default=50, ge=1, le=100, examples=[50])
    page_token: uuid.UUID | None = Field(
        default=None,
        description="next_page_token of the previous page. Keep the filters the same.",
        examples=["1b4e28ba-2fa1-5bd2-883f-0016d3cca427"],
    )

    def to_domain(self) -> DocumentFilter:
        return DocumentFilter(
            writer=UserId(self.writer) if self.writer is not None else None,
            updated_from=(
                datetime.combine(self.from_date, time.min, UTC)
                if self.from_date is not None
                else None
            ),
            updated_to=(
                datetime.combine(self.to_date, time.max, UTC) if self.to_date is not None else None
            ),
            tags=tuple(self.tags),
            title_contains=self.search,
        )


class DocumentSummary(ResponseModel):
    doc_id: str = Field(examples=["eng-rollout-001"])
    title: str = Field(examples=["Engineering playbook"])
    category: str = Field(examples=["engineering"])
    tags: list[str] = Field(examples=[["api", "rollout"]])
    allowed_roles: list[str] = Field(examples=[["engineering", "support"]])
    writer: str | None = Field(
        description="User id of the creator; null if the document predates this field.",
        examples=["alice"],
    )
    updated_at: datetime = Field(examples=["2026-12-24T19:30:00Z"])

    @classmethod
    def from_domain(cls, info: DocumentInfo) -> Self:
        return cls(
            doc_id=info.doc_id,
            title=info.title,
            category=info.category,
            tags=list(info.tags),
            allowed_roles=[str(role) for role in sorted(info.allowed_roles)],
            writer=info.writer,
            updated_at=info.updated_at,
        )


class ListDocumentsResponse(ResponseModel):
    documents: list[DocumentSummary] = Field(
        examples=[
            [
                {
                    "doc_id": "eng-rollout-001",
                    "title": "Engineering playbook",
                    "category": "engineering",
                    "tags": ["api", "rollout"],
                    "allowed_roles": ["engineering", "support"],
                    "writer": "alice",
                    "updated_at": "2026-12-24T19:30:00Z",
                }
            ]
        ]
    )
    next_page_token: uuid.UUID | None = Field(
        description="Pass as page_token to get the next page; null on the last one.",
        examples=["1b4e28ba-2fa1-5bd2-883f-0016d3cca427"],
    )

    @classmethod
    def from_domain(cls, page: DocumentPage) -> Self:
        return cls(
            documents=[DocumentSummary.from_domain(info) for info in page.documents],
            next_page_token=page.next_cursor,
        )


class GetDocumentResponse(ResponseModel):
    document: DocumentSummary
    content: str | None = Field(
        description="The full text; null if the document was indexed before originals were kept.",
        examples=["Use peer reviews and CI checks before merging any change."],
    )

    @classmethod
    def from_domain(cls, stored: StoredDocument) -> Self:
        return cls(document=DocumentSummary.from_domain(stored.info), content=stored.content)
