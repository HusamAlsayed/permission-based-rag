from http import HTTPStatus

from fastapi import APIRouter

from app.api.deps import PrincipalDep, ServicesDep
from app.api.schemas.profile_photos import PhotoResponse, ReplacePhotoRequest

router = APIRouter(prefix="/auth/profile/photo", tags=["auth"])


@router.get("")
def get_photo(principal: PrincipalDep, services: ServicesDep) -> PhotoResponse:
    return PhotoResponse.from_bytes(services.profile_photos.get(principal))


@router.put("")
def replace_photo(
    body: ReplacePhotoRequest, principal: PrincipalDep, services: ServicesDep
) -> PhotoResponse:
    """Set the caller's own photo. It is cropped to a square around its center."""
    return PhotoResponse.from_bytes(services.profile_photos.replace(principal, body.to_bytes()))


@router.delete("", status_code=HTTPStatus.NO_CONTENT)
def delete_photo(principal: PrincipalDep, services: ServicesDep) -> None:
    services.profile_photos.delete(principal)
