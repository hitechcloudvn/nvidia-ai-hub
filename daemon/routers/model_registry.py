from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from daemon.services import model_registry_service as registry

router = APIRouter(prefix="/api/models/registry", tags=["model-registry"])


@router.get("")
async def list_models(
    query: str | None = Query(None, max_length=200),
    category: str | None = Query(None, max_length=64),
    capability: str | None = Query(None, max_length=64),
    standard: str | None = Query(None, max_length=64),
    license: str | None = Query(None, max_length=64),
    publisher: str | None = Query(None, max_length=120),
    max_min_gpu_ram_gb: float | None = Query(None, ge=0),
    min_context_window: int | None = Query(None, ge=0),
    sort: str = Query("name", max_length=32),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    result = registry.search_models(
        query=query,
        category=category,
        capability=capability,
        standard=standard,
        license=license,
        publisher=publisher,
        max_min_gpu_ram_gb=max_min_gpu_ram_gb,
        min_context_window=min_context_window,
        sort=sort,
        limit=limit,
        offset=offset,
    )
    result["stats"] = registry.get_stats()
    return result


@router.get("/categories")
async def categories():
    return {"categories": registry.get_categories()}


@router.get("/stats")
async def stats():
    return registry.get_stats()


@router.get("/{slug}")
async def model_detail(slug: str):
    detail = registry.get_model(slug)
    if not detail:
        raise HTTPException(status_code=404, detail="Model not found in registry")
    return detail
