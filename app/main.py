from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.exceptions import ApiError
from app.routes_expenses import router as expenses_router
from app.routes_groups import router as groups_router


def _api_error(request: Request, error: ApiError):
    return JSONResponse(status_code=error.status_code, content={"detail": str(error)})


def _invalid_request(request: Request, error: RequestValidationError):
    # FastAPI's default echoes the input, which crashes on NaN or lone surrogates.
    detail = [{key: item[key] for key in ("type", "loc", "msg")} for item in error.errors()]
    return JSONResponse(status_code=422, content={"detail": detail})


def create_app() -> FastAPI:
    application = FastAPI(title="SplitBill")
    application.add_exception_handler(ApiError, _api_error)
    application.add_exception_handler(RequestValidationError, _invalid_request)
    application.include_router(groups_router)
    application.include_router(expenses_router)
    return application
