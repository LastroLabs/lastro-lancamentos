"""Rule P-09 for the route files outside `routes.py` (seam of INT-01 and REV-01).

`statement_routes.py` (INT-01) and `review_routes.py` (REV-01) authorize the signed-in
member on the client of the path in one of two ways:

- `AuthorizedClient`, a FastAPI dependency, for routes with `{client_id}` in the path. Use it
  whenever the route has a body: it answers 401, 404 or 403 **before** the body is validated
  (P-09, item 5), which a check inside the route cannot do.
- `require_client_access(db, member, client_id)`, the same check as a plain call.

Both hand back a `ClientAccess` with the ids the services need. The 404 and 403 bodies come
from the handlers already registered in the app (`routes.EXCEPTION_HANDLERS`).
"""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from lastro.access import service as access
from lastro.access.contracts import SignedInMember
from lastro.api.routes import require_signed_in_member
from lastro.core.contracts import Membership
from lastro.core.db import get_session
from lastro.registry import service as registry


@dataclass(frozen=True, slots=True)
class ClientAccess:
    """The member may act on the client: ids already checked, ready for the services.

    Attributes:
        firm_id: firm of the session; the session of the request already serves it.
        client_id: id of the client in canonical lower-case form (not the path's spelling).
        member_id: membership of the signed-in member (author of a review, for instance).
    """

    firm_id: str
    client_id: str
    member_id: str


async def require_client_access(
    db: AsyncSession, member: SignedInMember, client_id: str
) -> ClientAccess:
    """Apply rule P-09 to the client before any read or write about it.

    Args:
        db: the session of the request (the one `require_signed_in_member` used).
        member: who is signed in.
        client_id: the client of the path, in any spelling.

    Returns:
        The checked ids.

    Raises:
        ClientNotFoundError: malformed, missing, of another firm or of another portfolio (404).
        ClientNotAssignedError: manager of the same firm who is not the responsible (403).
    """
    membership = Membership(
        member_id=member.member_id,
        firm_id=member.firm_id,
        role=member.role,
        is_active=True,  # `identify` already refused inactive users, memberships and firms
    )
    client = await registry.get_client(
        db, membership, client_id, access.responsible_member_ids
    )
    return ClientAccess(
        firm_id=member.firm_id,
        client_id=client.client_id,
        member_id=member.member_id,
    )


async def authorized_client(
    client_id: str,
    member: Annotated[SignedInMember, Depends(require_signed_in_member)],
    db: Annotated[AsyncSession, Depends(get_session)],
) -> ClientAccess:
    """FastAPI dependency: `require_client_access` on the `{client_id}` of the path."""
    return await require_client_access(db, member, client_id)


AuthorizedClient = Annotated[ClientAccess, Depends(authorized_client)]
"""Parameter type of a route with `{client_id}`: `access: AuthorizedClient`."""
