"""验证 API 路由"""
from fastapi import APIRouter, HTTPException, Query
from subculture.services.validation_service import validate_package, get_last_validation

router = APIRouter(prefix="/api/packages", tags=["validation"])


@router.post("/{package_id}/validate")
async def api_validate(package_id: str):
    try:
        report = await validate_package(package_id)
        return {"report": report}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{package_id}/validate")
async def api_get_validation(package_id: str):
    report, validated_at = await get_last_validation(package_id)
    if not report:
        raise HTTPException(status_code=404, detail="尚未验证")
    return {"report": report, "validated_at": validated_at}


@router.get("/{package_id}/graph")
async def api_graph(package_id: str, limit: int = 200):
    from subculture.services.graph_service import build_dependency_graph
    try:
        graph = await build_dependency_graph(package_id, limit=limit)
        return {"package_id": package_id, "graph": graph}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
