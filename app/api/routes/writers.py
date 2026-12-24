from fastapi import APIRouter

from app.api.deps import PrincipalDep, ServicesDep
from app.api.schemas.writers import ListWritersResponse

router = APIRouter(prefix="/writers", tags=["documents"])


@router.get("")
def list_writers(principal: PrincipalDep, services: ServicesDep) -> ListWritersResponse:
    """List who wrote the documents the caller may read, by name."""
    return ListWritersResponse.from_domain(services.documents.writers(principal))
