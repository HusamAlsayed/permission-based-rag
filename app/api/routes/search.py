from fastapi import APIRouter

from app.api.deps import PrincipalDep, ServicesDep
from app.api.schemas.search import SearchRequest, SearchResponse, SearchResult

router = APIRouter(prefix="/search", tags=["search"])


@router.post("")
def search(body: SearchRequest, principal: PrincipalDep, services: ServicesDep) -> SearchResponse:
    hits = services.search.search(principal, body.query, body.category, body.limit)
    return SearchResponse(results=[SearchResult.from_domain(hit) for hit in hits])
