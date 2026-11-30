"""The browser application: one HTML shell, whose script renders the screen for the URL."""

from pathlib import Path

from starlette.requests import Request
from starlette.responses import HTMLResponse
from starlette.staticfiles import StaticFiles

WEB = Path(__file__).resolve().parent.parent / "web"
_SHELL = (WEB / "index.html").read_text(encoding="utf-8")
# Only this service's own files may load or run, and no inline script or style.
_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; base-uri 'none'; frame-ancestors 'none'",
    "Cache-Control": "no-store",
    "Vary": "Accept",
}


def wants_html(request: Request) -> bool:
    return "text/html" in request.headers.get("accept", "").lower()


def shell() -> HTMLResponse:
    return HTMLResponse(_SHELL, headers=_HEADERS)


async def screen(_: Request) -> HTMLResponse:
    return shell()


static_files = StaticFiles(directory=WEB / "static")

# These must precede the API's `/dossiers/{domain:path}`.
ROUTES = [
    ("GET", path, screen)
    for path in ("/", "/contested", "/signup", "/login", "/dossiers/{domain:path}/evidence")
]
