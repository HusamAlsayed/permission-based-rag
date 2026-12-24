import uuid
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import PrincipalDep, ServicesDep
from app.api.schemas.base import DocumentIdStr
from app.api.schemas.documents import (
    CreateDocumentRequest,
    DocumentResponse,
    GetDocumentResponse,
    ListDocumentsQuery,
    ListDocumentsResponse,
    UpdateDocumentRequest,
)
from app.domain.documents import DocumentId

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("")
def list_documents(
    query: Annotated[ListDocumentsQuery, Query()], principal: PrincipalDep, services: ServicesDep
) -> ListDocumentsResponse:
    """List the documents the caller may read; administrators see all of them."""
    page = services.documents.list(principal, query.to_domain(), query.limit, query.page_token)
    return ListDocumentsResponse.from_domain(page)


@router.get("/{doc_id}")
def get_document(
    doc_id: DocumentIdStr, principal: PrincipalDep, services: ServicesDep
) -> GetDocumentResponse:
    return GetDocumentResponse.from_domain(services.documents.get(principal, DocumentId(doc_id)))


@router.post("", status_code=HTTPStatus.CREATED)
def create_document(
    body: CreateDocumentRequest, principal: PrincipalDep, services: ServicesDep
) -> DocumentResponse:
    doc_id = DocumentId(body.doc_id or str(uuid.uuid4()))
    chunks = services.documents.create(principal, body.to_domain(doc_id))
    return DocumentResponse(doc_id=doc_id, chunks_indexed=chunks)


@router.put("/{doc_id}")
def update_document(
    doc_id: DocumentIdStr,
    body: UpdateDocumentRequest,
    principal: PrincipalDep,
    services: ServicesDep,
) -> DocumentResponse:
    chunks = services.documents.update(principal, body.to_domain(DocumentId(doc_id)))
    return DocumentResponse(doc_id=doc_id, chunks_indexed=chunks)


@router.delete("/{doc_id}", status_code=HTTPStatus.NO_CONTENT)
def delete_document(doc_id: DocumentIdStr, principal: PrincipalDep, services: ServicesDep) -> None:
    services.documents.delete(principal, DocumentId(doc_id))
