from pydantic import Field

from app.api.schemas.base import (
    Content,
    DocumentIdStr,
    Label,
    RequestModel,
    ResponseModel,
    Title,
)
from app.domain.access import RoleName
from app.domain.documents import Document, DocumentId


class UpdateDocumentRequest(RequestModel):
    title: Title
    category: Label
    content: Content
    tags: list[Label] = Field(default=[], max_length=50)
    allowed_roles: list[str] = Field(
        min_length=1, description="Roles that may use this document. Names come from config.yaml."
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
    doc_id: DocumentIdStr | None = Field(default=None, description="Generated if omitted.")


class DocumentResponse(ResponseModel):
    doc_id: str
    chunks_indexed: int
