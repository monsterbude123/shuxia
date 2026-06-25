"""导入导出 API 路由"""
import io
import sqlite3

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from subculture.services.import_service import (
    import_from_folder,
    import_from_zip,
    preview_import_from_folder,
    preview_import_from_zip,
)
from subculture.services.export_service import export_package_zip
from exceptions.domain import DuplicatePackageError

router = APIRouter(prefix="/api/packages", tags=["import_export"])


@router.post("/import/zip")
async def api_import_zip(file: UploadFile = File(...)):
    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="请上传 .zip 文件")
    zip_data = await file.read()
    try:
        pkg = await import_from_zip(zip_data)
        return {"success": True, "package": pkg}
    except DuplicatePackageError:
        raise HTTPException(status_code=409, detail="同名同版本的包已存在")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="同名同版本的包已存在")


@router.post("/import/folder")
async def api_import_folder(
    folder_path: str = Form(...),
    name: str = Form(""),
    version: str = Form("0.1.0"),
):
    try:
        pkg = await import_from_folder(folder_path, name=name, version=version)
        return {"success": True, "package": pkg}
    except DuplicatePackageError:
        raise HTTPException(status_code=409, detail="同名同版本的包已存在")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="同名同版本的包已存在")


@router.post("/import/preview")
async def api_preview_import(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="需要上传文件")
    data = await file.read()
    try:
        preview = await preview_import_from_zip(data)
        return preview
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{package_id}/export")
async def api_export_package(package_id: str):
    zip_data = await export_package_zip(package_id)
    if not zip_data:
        raise HTTPException(status_code=404, detail="包不存在")

    return StreamingResponse(
        io.BytesIO(zip_data),
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=package_{package_id}.zip"},
    )
