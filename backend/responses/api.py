"""统一响应模型"""
from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    """标准成功响应"""

    success: bool = Field(default=True, frozen=True)
    data: T
    message: Optional[str] = None


class ErrorResponse(BaseModel):
    """标准错误响应"""

    success: bool = Field(default=False, frozen=True)
    message: str
    code: str
    details: Optional[Any] = None
