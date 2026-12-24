from app.domain.access import Principal
from app.domain.ports import IdentityStore, PhotoProcessor
from app.errors import NotFoundError


class ProfilePhotoService:
    """Everyone manages their own photo only, so there is no permission to check."""

    def __init__(self, store: IdentityStore, processor: PhotoProcessor) -> None:
        self._store = store
        self._processor = processor

    def get(self, principal: Principal) -> bytes | None:
        return self._store.get_photo(principal.user_id)

    def replace(self, principal: Principal, image: bytes) -> bytes:
        photo = self._processor.to_profile_photo(image)
        self._save(principal, photo)
        return photo

    def delete(self, principal: Principal) -> None:
        self._save(principal, None)

    def _save(self, principal: Principal, photo: bytes | None) -> None:
        if not self._store.set_photo(principal.user_id, photo):
            raise NotFoundError("there is no account for this access token; sign in again")
