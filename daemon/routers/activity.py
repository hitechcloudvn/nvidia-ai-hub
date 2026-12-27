from fastapi import APIRouter, HTTPException

from daemon.services import activity_service

router = APIRouter(tags=["activity"])


@router.get("/api/activity")
async def get_activity(
    limit: int = 50,
    offset: int = 0,
    slug: str | None = None,
    action: str | None = None,
    status: str | None = None,
):
    """Recent hub activity events, newest first."""
    events = await activity_service.list_activity(
        limit=limit,
        offset=offset,
        slug=slug,
        action=action,
        status=status,
    )
    return {"events": events, "limit": limit, "offset": offset}


@router.get("/api/activity/summary")
async def get_activity_summary():
    """Aggregated activity counters per recipe plus recent failures."""
    return await activity_service.activity_summary()


@router.delete("/api/activity")
async def clear_activity(slug: str | None = None):
    deleted = await activity_service.clear_activity(slug)
    return {"status": "cleared", "deleted": deleted, "slug": slug}


@router.get("/api/recipes/{slug}/history")
async def get_recipe_history(slug: str, limit: int = 50, offset: int = 0):
    """Install/update/launch history for one recipe."""
    events = await activity_service.list_activity(limit=limit, offset=offset, slug=slug)
    if not events:
        # Distinguish unknown recipe from an empty history.
        from daemon.services.registry_service import get_recipe

        if not get_recipe(slug):
            raise HTTPException(status_code=404, detail="Recipe not found")
    return {"slug": slug, "events": events}
