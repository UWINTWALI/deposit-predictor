"""Turn every input error into the same simple 422 shape:

    {"detail": [{"field": "age", "error": "must be between 18 and 95"}, ...]}
"""
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.predictor import InvalidRecordError

LEAKAGE_MESSAGE = "must not be sent: call length is only known after the call (target leakage)"


def _field_name(location):
    """('body', 'clients', 0, 'age') -> 'clients[0].age'; ('body', 'age') -> 'age'."""
    name = ""
    for part in location[1:] if location and location[0] == "body" else location:
        name += f"[{part}]" if isinstance(part, int) else (f".{part}" if name else str(part))
    return name or "body"


def _message(error):
    field = error["loc"][-1] if error["loc"] else ""
    if error["type"] == "extra_forbidden":
        return LEAKAGE_MESSAGE if field == "duration" else "is not a known field"
    if error["type"] == "missing":
        return "is required"
    return error["msg"].removeprefix("Value error, ")


async def schema_error_handler(request: Request, exc: RequestValidationError):
    detail = [{"field": _field_name(e["loc"]), "error": _message(e)} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": detail})


async def record_error_handler(request: Request, exc: InvalidRecordError):
    detail = [{"field": i.field, "error": i.error} for i in exc.issues]
    return JSONResponse(status_code=422, content={"detail": detail})
