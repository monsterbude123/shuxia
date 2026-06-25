"""领域异常包"""
from .domain import (
    DomainError,
    EntityNotFoundError,
    ValidationError,
    PackageImportError,
    DuplicatePackageError,
)

__all__ = [
    "DomainError",
    "EntityNotFoundError",
    "ValidationError",
    "PackageImportError",
    "DuplicatePackageError",
]
