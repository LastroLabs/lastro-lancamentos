"""Client administration: rename (responsible member) and deactivate (manager) (CAD-10)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.access import service as access
from lastro.access.contracts import SignedInMember
from lastro.api.client_access import AuthorizedClient
from lastro.api.problems import Problem
from lastro.api.routes import (
    UNAUTHORIZED_RESPONSES,
    ClientDetailResponse,
    _client_detail_response,
    _membership,
    require_signed_in_member,
)
from lastro.core.db import get_session
from lastro.registry import service as registry

router = APIRouter()
CLIENT_RESPONSES = {
    **UNAUTHORIZED_RESPONSES,
    status.HTTP_403_FORBIDDEN: {"model": Problem},
    status.HTTP_404_NOT_FOUND: {"model": Problem},
}


class ClientPatchRequest(BaseModel):
    """Client name chosen by the responsible member."""

    name: str


@router.patch(
    "/clients/{client_id}",
    response_model=ClientDetailResponse,
    responses={
        **CLIENT_RESPONSES,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": Problem},
    },
)
async def patch_client(
    body: ClientPatchRequest,
    access_: AuthorizedClient,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> ClientDetailResponse:
    """Change the client name; access is checked before the name (CAD-10, c4)."""
    client = await registry.rename_client(
        db,
        _membership(member),
        access_.client_id,
        body.name,
        access.responsible_member_ids,
    )
    return _client_detail_response(client)


@router.post(
    "/clients/{client_id}/deactivate",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CLIENT_RESPONSES,
)
async def deactivate_client(
    access_: AuthorizedClient,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    """Deactivate the client: only the responsible manager (CAD-10, c5)."""
    await registry.deactivate_client(
        db, _membership(member), access_.client_id, access.responsible_member_ids
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
