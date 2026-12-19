from fastapi import APIRouter

from app.api.deps import PrincipalDep, ServicesDep
from app.api.schemas.answers import AnswerRequest, AnswerResponse

router = APIRouter(prefix="/answers", tags=["answers"])


@router.post("")
def create_answer(
    body: AnswerRequest, principal: PrincipalDep, services: ServicesDep
) -> AnswerResponse:
    answer = services.answers.answer(principal, body.question, body.category)
    return AnswerResponse.from_domain(answer)
