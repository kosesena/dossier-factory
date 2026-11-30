"""The error envelope of spec §5 and the JSON response type."""

from starlette.responses import JSONResponse


class JsonResponse(JSONResponse):
    media_type = "application/json; charset=utf-8"


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error_response(status: int, code: str, message: str) -> JsonResponse:
    return JsonResponse({"error": {"code": code, "message": message}}, status_code=status)


def malformed(message: str) -> ApiError:
    return ApiError(400, "malformed_request", message)


def invalid(message: str) -> ApiError:
    return ApiError(422, "validation_failed", message)


def unauthenticated() -> ApiError:
    return ApiError(401, "unauthenticated", "A valid credential is required.")


def not_found() -> ApiError:
    return ApiError(404, "not_found", "No such resource.")
