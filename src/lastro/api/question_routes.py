"""Accountant's cancellation of a question to the client (REV-02)."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.api.client_access import AuthorizedClient
from lastro.api.problems import Problem, problem
from lastro.api.routes import UNAUTHORIZED_RESPONSES, get_clock
from lastro.core.db import get_session
from lastro.questions.contracts import QuestionClosedError, QuestionNotFoundError
from lastro.questions.service import cancel_question as cancel

router = APIRouter()
_RESPONSES = {
    **UNAUTHORIZED_RESPONSES,
    403: {"model": Problem},
    404: {"model": Problem},
    409: {"model": Problem},
}


@router.post(
    "/clients/{client_id}/questions/{question_id}/cancel",
    status_code=204,
    response_model=None,
    responses=_RESPONSES,
)
async def cancel_question(
    question_id: str,
    access: AuthorizedClient,
    db: Annotated[AsyncSession, Depends(get_session)],
    now: Annotated[datetime, Depends(get_clock)],
) -> Response | JSONResponse:
    """Cancel one open question of a client authorized through P-09."""
    try:
        await cancel(
            db, access.firm_id, access.client_id, question_id, access.member_id, now
        )
    except QuestionNotFoundError:
        return problem(
            404, "Pergunta não encontrada",
            "Esta pergunta não está mais disponível. Atualize a revisão para ver as perguntas abertas.",
        )
    except QuestionClosedError:
        return problem(
            409, "Pergunta já encerrada",
            "Esta pergunta já foi respondida, resolvida ou cancelada. Atualize a revisão.",
        )
    return Response(status_code=204)
