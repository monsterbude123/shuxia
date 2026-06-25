"""统一异常处理器测试"""
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from middleware.error_handler import add_error_handlers
from exceptions.domain import (
    EntityNotFoundError,
    DuplicatePackageError,
    ValidationError,
    PackageImportError,
)


def _build_app() -> FastAPI:
    app = FastAPI()

    @app.get("/raise/http-404")
    async def raise_404():
        raise HTTPException(status_code=404, detail="包不存在")

    @app.get("/raise/http-500")
    async def raise_500():
        raise HTTPException(status_code=500, detail="内部故障")

    @app.get("/raise/generic")
    async def raise_generic():
        raise RuntimeError("未捕获异常")

    @app.get("/raise/validation")
    async def raise_validation(q: int):
        return {"q": q}

    # DomainError 映射测试端点
    @app.get("/raise/entity-not-found")
    async def raise_entity_not_found():
        raise EntityNotFoundError("Package", "test-id")

    @app.get("/raise/duplicate-package")
    async def raise_duplicate_package():
        raise DuplicatePackageError("test-pkg", "1.0.0")

    @app.get("/raise/domain-validation")
    async def raise_domain_validation():
        raise ValidationError("manifest.yaml 格式错误")

    @app.get("/raise/package-import")
    async def raise_package_import():
        raise PackageImportError("ZIP 解压失败")

    add_error_handlers(app)
    return app


@pytest.fixture
def client():
    # raise_server_exceptions=False 让兜底异常处理器接管，而非直接抛出
    return TestClient(_build_app(), raise_server_exceptions=False)


class TestErrorHandler:
    def test_http_exception_404(self, client):
        resp = client.get("/raise/http-404")
        assert resp.status_code == 404
        body = resp.json()
        assert body["success"] is False
        assert body["code"] == "NOT_FOUND"
        assert body["message"] == "包不存在"
        # 兼容字段
        assert body["detail"] == "包不存在"

    def test_http_exception_500(self, client):
        resp = client.get("/raise/http-500")
        assert resp.status_code == 500
        body = resp.json()
        assert body["success"] is False
        assert body["code"] == "INTERNAL_ERROR"

    def test_generic_exception_returns_500(self, client):
        resp = client.get("/raise/generic")
        assert resp.status_code == 500
        body = resp.json()
        assert body["success"] is False
        assert body["code"] == "INTERNAL_ERROR"
        # 不泄露内部异常文本
        assert "未捕获异常" not in body["message"]

    def test_validation_error_returns_422(self, client):
        resp = client.get("/raise/validation", params={"q": "not-an-int"})
        assert resp.status_code == 422
        body = resp.json()
        assert body["success"] is False
        assert body["code"] == "UNPROCESSABLE_ENTITY"
        assert isinstance(body["details"], list)
        assert len(body["details"]) >= 1
        # 字段级错误结构
        first = body["details"][0]
        assert "field" in first
        assert "message" in first
        assert "type" in first


class TestDomainErrorMapping:
    """领域异常 → HTTP 映射测试"""

    def test_entity_not_found_returns_404(self, client):
        resp = client.get("/raise/entity-not-found")
        assert resp.status_code == 404
        body = resp.json()
        assert body["success"] is False
        assert body["code"] == "NOT_FOUND"
        assert "Package 不存在" in body["message"]

    def test_duplicate_package_returns_409(self, client):
        resp = client.get("/raise/duplicate-package")
        assert resp.status_code == 409
        body = resp.json()
        assert body["success"] is False
        assert body["code"] == "CONFLICT"
        assert "同名同版本" in body["message"]
        assert "test-pkg@1.0.0" in body["message"]

    def test_domain_validation_returns_400(self, client):
        resp = client.get("/raise/domain-validation")
        assert resp.status_code == 400
        body = resp.json()
        assert body["success"] is False
        assert body["code"] == "BAD_REQUEST"
        assert body["message"] == "manifest.yaml 格式错误"

    def test_package_import_error_returns_400(self, client):
        resp = client.get("/raise/package-import")
        assert resp.status_code == 400
        body = resp.json()
        assert body["success"] is False
        assert body["code"] == "BAD_REQUEST"
        assert body["message"] == "ZIP 解压失败"
