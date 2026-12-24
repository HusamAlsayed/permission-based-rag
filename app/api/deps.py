"""Dependencies that endpoints declare in their signature."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from opentelemetry import trace

from app.domain.access import Principal
from app.domain.ports import Authenticator
from app.errors import UnauthenticatedError
from app.services.answers import AnswerService
from app.services.auth import AuthService
from app.services.documents import DocumentService
from app.services.search import SearchService


@dataclass(frozen=True, slots=True)
class Services:
    authenticator: Authenticator
    auth: AuthService
    documents: DocumentService
    search: SearchService
    answers: AnswerService


def get_services(request: Request) -> Services:
    services: Services = request.app.state.services
    return services


ServicesDep = Annotated[Services, Depends(get_services)]

_bearer = HTTPBearer(auto_error=False)


def get_principal(
    services: ServicesDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Principal:
    if credentials is None:
        raise UnauthenticatedError("missing bearer token")
    principal = services.authenticator.authenticate(credentials.credentials)
    trace.get_current_span().set_attribute("user.id", principal.user_id)
    return principal


PrincipalDep = Annotated[Principal, Depends(get_principal)]
