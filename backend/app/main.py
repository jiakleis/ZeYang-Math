from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.core.config import get_settings
from app.frontend import install_frontend_routes
from app.schemas.common import ApiError, ApiFailure

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0", debug=settings.debug)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router, prefix=settings.api_v1_prefix)
install_frontend_routes(app)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    failure = ApiFailure(
        error=ApiError(code="VALIDATION_ERROR", message="请求参数校验失败", details=exc.errors())
    )
    return JSONResponse(status_code=422, content=failure.model_dump(by_alias=True, mode="json"))


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    failure = ApiFailure(
        error=ApiError(code="HTTP_ERROR", message=str(exc.detail))
    )
    return JSONResponse(status_code=exc.status_code, content=failure.model_dump(by_alias=True, mode="json"))


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    failure = ApiFailure(error=ApiError(code="INTERNAL_ERROR", message="服务内部错误"))
    return JSONResponse(status_code=500, content=failure.model_dump(by_alias=True, mode="json"))
