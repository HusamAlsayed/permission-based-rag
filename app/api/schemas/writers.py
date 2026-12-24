from collections.abc import Iterable
from typing import Self

from pydantic import Field

from app.api.schemas.base import ResponseModel
from app.domain.documents import Writer


class WriterBody(ResponseModel):
    user_id: str = Field(examples=["alice"])
    full_name: str | None = Field(
        description="Null if there is no account with this id.", examples=["Alice Adams"]
    )


class ListWritersResponse(ResponseModel):
    writers: list[WriterBody] = Field(examples=[[{"user_id": "alice", "full_name": "Alice Adams"}]])

    @classmethod
    def from_domain(cls, writers: Iterable[Writer]) -> Self:
        return cls(writers=[WriterBody(user_id=w.user_id, full_name=w.full_name) for w in writers])
