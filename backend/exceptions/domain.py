"""领域异常定义

服务层抛出领域异常，路由层负责转换为 HTTPException。
禁止在服务层直接处理 HTTP 语义。
"""


class DomainError(Exception):
    """所有领域异常的基类"""

    def __init__(self, message: str = ""):
        super().__init__(message)
        self.message = message


class EntityNotFoundError(DomainError):
    """请求的实体（包/文档等）不存在"""

    def __init__(self, entity_type: str, entity_id: str):
        self.entity_type = entity_type
        self.entity_id = entity_id
        super().__init__(f"{entity_type} 不存在: {entity_id}")


class ValidationError(DomainError):
    """业务校验失败（如 manifest 格式错误、文件类型不符）"""

    pass


class PackageImportError(DomainError):
    """亚文化包导入失败"""

    pass


class DuplicatePackageError(DomainError):
    """同名同版本的包已存在"""

    def __init__(self, name: str, version: str):
        self.name = name
        self.version = version
        super().__init__(f"同名同版本的包已存在: {name}@{version}")
