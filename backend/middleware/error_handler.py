"""统一异常处理中间件

注册顺序：具体 → 通用
1. RequestValidationError → 422 字段级详情
2. DomainError → 按子类型映射（EntityNotFound→404, DuplicatePackage→409）
3. HTTPException → 按状态码映射 error code
4. Exception → 500 兜底，记录完整 traceback
"""
import logging
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from responses.api import ErrorResponse

logger = logging.getLogger("shuxia.error_handler")

# Starlette/FastAPI 版本兼容
try:
    HTTP_422_STATUS = status.HTTP_422_UNPROCESSABLE_CONTENT
except AttributeError:
    HTTP_422_STATUS = 422

STATUS_CODE_MAP: Dict[int, str] = {
    status.HTTP_400_BAD_REQUEST: "BAD_REQUEST",
    status.HTTP_401_UNAUTHORIZED: "UNAUTHORIZED",
    status.HTTP_403_FORBIDDEN: "FORBIDDEN",
    status.HTTP_404_NOT_FOUND: "NOT_FOUND",
    status.HTTP_409_CONFLICT: "CONFLICT",
    HTTP_422_STATUS: "UNPROCESSABLE_ENTITY",
    status.HTTP_500_INTERNAL_SERVER_ERROR: "INTERNAL_ERROR",
}


async def domain_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """处理领域异常（EntityNotFound / DuplicatePackage 等）"""
    from exceptions.domain import EntityNotFoundError, DuplicatePackageError, \
        ValidationError as DomainValidationError, PackageImportError

    if isinstance(exc, EntityNotFoundError):
        detail = exc.message
        error_code = "NOT_FOUND"
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, DuplicatePackageError):
        detail = exc.message
        error_code = "CONFLICT"
        status_code = status.HTTP_409_CONFLICT
    elif isinstance(exc, DomainValidationError):
        detail = exc.message
        error_code = "BAD_REQUEST"
        status_code = status.HTTP_400_BAD_REQUEST
    elif isinstance(exc, PackageImportError):
        detail = exc.message
        error_code = "BAD_REQUEST"
        status_code = status.HTTP_400_BAD_REQUEST
    else:
        detail = exc.message or "领域错误"
        error_code = "INTERNAL_ERROR"
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    if status_code >= 500:
        logger.error("HTTP %s %s %s → %s: %s",
                     request.method, request.url.path, status_code, error_code, str(exc))
    else:
        logger.warning("HTTP %s %s %s → %s: %s",
                      request.method, request.url.path, status_code, error_code, detail)

    body = ErrorResponse(message=detail, code=error_code).model_dump()
    body["detail"] = detail
    return JSONResponse(status_code=status_code, content=body)


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """处理 HTTPException，输出统一错误体"""
    status_code = exc.status_code
    detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    error_code = STATUS_CODE_MAP.get(status_code, "HTTP_ERROR")

    if status_code >= 500:
        logger.error("HTTP %s %s %s → %s: %s",
                     request.method, request.url.path, status_code, error_code, detail)
    elif status_code >= 400:
        logger.warning("HTTP %s %s %s → %s: %s",
                       request.method, request.url.path, status_code, error_code, detail)

    body = ErrorResponse(message=detail, code=error_code).model_dump()
    # 保留 detail 字段兼容旧客户端
    body["detail"] = detail
    return JSONResponse(status_code=status_code, content=body)


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """处理 Pydantic 请求校验错误，输出字段级详情"""
    field_errors: List[Dict[str, Any]] = []
    for error in exc.errors():
        field_errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"],
        })

    logger.warning("HTTP %s %s → 校验失败: %d 个字段",
                   request.method, request.url.path, len(field_errors))

    body = ErrorResponse(
        message="请求参数校验失败",
        code="UNPROCESSABLE_ENTITY",
        details=field_errors,
    ).model_dump()
    return JSONResponse(status_code=HTTP_422_STATUS, content=body)


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """兜底处理未捕获异常，记录完整 traceback"""
    message = str(exc) if exc else "服务端内部错误"
    logger.exception("HTTP %s %s → 未捕获异常: %s",
                     request.method, request.url.path, message)

    body = ErrorResponse(message="服务端内部错误", code="INTERNAL_ERROR").model_dump()
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=body)


def add_error_handlers(app: FastAPI) -> None:
    """注册统一异常处理器"""
    from exceptions.domain import DomainError

    # 注册顺序：具体 → 通用
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(DomainError, domain_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
    logger.info("统一异常处理器已注册")
