"""Client administration contracts; CAD-10 will replace the 501 bodies."""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from lastro.access.contracts import SignedInMember
from lastro.api.client_access import AuthorizedClient
from lastro.api.problems import Problem, problem
from lastro.api.routes import ClientDetailResponse, require_signed_in_member
from lastro.core.contracts import Role
from lastro.registry.contracts import ManagerOnlyError

router = APIRouter()
UNAVAILABLE = {501: {"model": Problem}}


class ClientPatchRequest(BaseModel):
    """Client name chosen by the responsible member."""

    name: str


@router.patch(
    "/clients/{client_id}",
    response_model=ClientDetailResponse,
    responses=UNAVAILABLE,
)
async def patch_client(
    body: ClientPatchRequest, access: AuthorizedClient
) -> ClientDetailResponse | JSONResponse:
    """Reserve client editing for CAD-10."""
    return problem(501, "Ainda não disponível", "Ainda não disponível.")


@router.post(
    "/clients/{client_id}/deactivate",
    status_code=204,
    responses=UNAVAILABLE,
)
async def deactivate_client(
    access: AuthorizedClient,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
) -> JSONResponse:
    """Reserve client deactivation for a manager."""
    if member.role is not Role.MANAGER:
        raise ManagerOnlyError
    return problem(501, "Ainda não disponível", "Ainda não disponível.")
