"""Wires routes, error handling and shared services into one ASGI application."""

import logging
from pathlib import Path

from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.requests import ClientDisconnect, Request
from starlette.routing import Mount, Route

from app.api import auth, batches, changes, control, dossiers, pages
from app.builds import BuildRunner
from app.clock import Clock
from app.errors import ApiError, error_response
from app.storage import Store

log = logging.getLogger(__name__)

_HTTP_CODES = {404: "not_found", 405: "method_not_allowed"}


async def _api_error(_: Request, error: ApiError):
    return error_response(error.status, error.code, error.message)


async def _http_error(_: Request, error: HTTPException):
    code = _HTTP_CODES.get(error.status_code, "malformed_request")
    return error_response(error.status_code, code, str(error.detail))


async def _client_gone(_: Request, __: ClientDisconnect):
    return error_response(400, "malformed_request", "The request body was incomplete.")


async def _unexpected(_: Request, error: Exception):
    log.error("unhandled error", exc_info=error)
    return error_response(500, "internal_error", "Unexpected server error.")


def create_app(data_directory: Path) -> Starlette:
    endpoints = (auth.ROUTES + pages.ROUTES + dossiers.ROUTES + batches.ROUTES
                 + changes.ROUTES + control.ROUTES)
    app = Starlette(
        routes=[Route(path, endpoint, methods=[method]) for method, path, endpoint in endpoints]
        + [Mount("/static", app=pages.static_files)],
        exception_handlers={
            ApiError: _api_error,
            HTTPException: _http_error,
            ClientDisconnect: _client_gone,
            Exception: _unexpected,
        },
    )
    app.router.redirect_slashes = False
    app.state.clock = Clock()
    app.state.store = Store(data_directory, app.state.clock)
    app.state.builds = BuildRunner(app.state.store)
    return app
