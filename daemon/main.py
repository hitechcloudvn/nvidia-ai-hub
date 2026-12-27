import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from daemon.config import HUB_VERSION, settings
from daemon.db import init_db
from daemon.errors import register_error_handlers
from daemon.routers import recipes, containers, models, system, remote_sessions, activity, model_registry, mcp
from daemon.services.backup_service import resume_backup_restore_jobs
from daemon.services.registry_service import load_recipes, get_recipes
from daemon.services.settings_service import list_autostart_slugs
from daemon.services.docker_service import (
    is_recipe_running,
    launch_recipe,
    start_health_check,
    get_installed_slugs,
)

DIST_DIR = Path(settings.frontend_dist_path)


async def _check_running_readiness():
    """On startup, probe already-running recipes so ready cache is warm."""
    await asyncio.sleep(2)  # let everything initialize
    for slug in get_recipes().keys():
        if await is_recipe_running(slug):
            await start_health_check(slug)


async def _autostart_recipes():
    """Launch installed recipes flagged for autostart after a host reboot."""
    await asyncio.sleep(6)
    try:
        autostart_slugs = set(await list_autostart_slugs())
    except Exception:
        return
    if not autostart_slugs:
        return
    try:
        installed_slugs = await get_installed_slugs()
    except Exception:
        return
    for slug in sorted(autostart_slugs & installed_slugs):
        try:
            if await is_recipe_running(slug):
                continue
            result = await launch_recipe(slug)
            if result == "launched":
                await start_health_check(slug)
        except Exception:
            # Autostart is best-effort; never block startup on one recipe.
            continue


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    load_recipes()
    asyncio.create_task(_check_running_readiness())
    asyncio.create_task(_autostart_recipes())
    models.start_hf_queue_worker()
    resume_backup_restore_jobs()
    yield
    await models.stop_hf_queue_worker()


app = FastAPI(title="NVIDIA AI Hub by Pho Tue SoftWare Solutions JSC", version=HUB_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)

# API and WebSocket routers first — order matters
app.include_router(recipes.router)
app.include_router(containers.router)
app.include_router(models.router)
app.include_router(system.router)
app.include_router(remote_sessions.router)
app.include_router(activity.router)
app.include_router(model_registry.router)
app.include_router(mcp.router)

# Serve static assets (js, css, etc.) under /assets
if DIST_DIR.is_dir():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(request: Request, full_path: str):
        # Try to serve the exact file first
        file_path = DIST_DIR / full_path
        if full_path and file_path.is_file():
            return FileResponse(file_path)
        # Fall back to index.html for SPA routing
        index = DIST_DIR / "index.html"
        if index.is_file():
            return FileResponse(index)
        return Response(status_code=404)
