"""Routes of the statement upload and reading (ENV-01). Empty until the feature that owns it adds its routes."""

from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()
ERROR_HANDLERS: dict[
    type[Exception], Callable[[Request, Exception], Awaitable[JSONResponse]]
] = {}
