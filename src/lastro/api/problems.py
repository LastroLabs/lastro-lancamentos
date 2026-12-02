"""Error body shared by every route (RFC 9457, application/problem+json)."""

from fastapi.responses import JSONResponse
from pydantic import BaseModel

PROBLEM_JSON = "application/problem+json"


class Problem(BaseModel):
    """Error body in RFC 9457 (application/problem+json)."""

    type: str
    title: str
    status: int
    detail: str


def problem(status_code: int, title: str, detail: str) -> JSONResponse:
    """Build the error response: what happened (title) and what to do (detail)."""
    body = Problem(type="about:blank", title=title, status=status_code, detail=detail)
    return JSONResponse(
        status_code=status_code, content=body.model_dump(), media_type=PROBLEM_JSON
    )
