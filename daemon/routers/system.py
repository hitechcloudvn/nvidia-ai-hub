import asyncio
import shutil
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from daemon.config import HUB_VERSION, settings
from daemon.models.container import DeploymentPlan, GpuTopologySnapshot, RecipeMetrics, SystemMetrics
from daemon.services.backup_service import apply_backup_restore, build_backup_snapshot, get_backup_restore_job, preview_backup_restore, start_backup_restore
from daemon.services.deployment_service import get_recipe_deployment_selection
from daemon.services import hf_token
from daemon.services.monitor_service import _run_command, get_gpu_topology_snapshot, get_recipe_deployment_plan, get_recipe_metrics, get_system_metrics
from daemon.services.registry_service import get_recipe, get_recipes, get_registry_status
from daemon.services.docker_service import get_installed_slugs, get_running_recipe_slugs

router = APIRouter(tags=["system"])

HUB_STARTED_AT = datetime.now(timezone.utc)


@router.get("/api/system/health")
async def health():
    """Aggregated hub health snapshot: backend, docker, database, registry, storage."""
    checks: dict[str, dict] = {}

    # Docker availability
    docker_version = ""
    try:
        docker_version = (await _run_command("docker", "version", "--format", "{{.Server.Version}}", timeout_seconds=5.0)).strip()
        checks["docker"] = {
            "status": "ok" if docker_version else "degraded",
            "detail": f"Docker engine {docker_version}" if docker_version else "Docker did not report a server version",
        }
    except Exception as exc:
        checks["docker"] = {"status": "error", "detail": f"Docker unreachable: {exc}"}

    # Database reachability
    try:
        from daemon.db import get_db

        db = await get_db()
        try:
            await db.execute_fetchone("SELECT 1")
            checks["database"] = {"status": "ok", "detail": str(settings.db_path)}
        finally:
            await db.close()
    except Exception as exc:
        checks["database"] = {"status": "error", "detail": f"Database unavailable: {exc}"}

    # Registry
    try:
        recipes = get_recipes()
        registry_status = get_registry_status()
        changed = registry_status.get("changed_recipe_count") or len(registry_status.get("changed_recipe_slugs") or [])
        checks["registry"] = {
            "status": "ok",
            "detail": f"{len(recipes)} recipes loaded",
            "recipes": len(recipes),
            "changed": changed,
        }
    except Exception as exc:
        checks["registry"] = {"status": "error", "detail": f"Registry unavailable: {exc}"}

    # Storage
    try:
        usage = shutil.disk_usage(str(settings.data_dir))
        free_gb = round(usage.free / (1024 ** 3), 1)
        total_gb = round(usage.total / (1024 ** 3), 1)
        checks["storage"] = {
            "status": "ok" if free_gb > 5 else "degraded",
            "detail": f"{free_gb} GB free of {total_gb} GB",
            "free_gb": free_gb,
            "total_gb": total_gb,
        }
    except Exception as exc:
        checks["storage"] = {"status": "error", "detail": f"Storage stats unavailable: {exc}"}

    # Frontend bundle
    index_file = settings.frontend_dist_path / "index.html"
    checks["frontend"] = {
        "status": "ok" if index_file.is_file() else "degraded",
        "detail": str(settings.frontend_dist_path) if index_file.is_file() else "Frontend bundle missing; run npm run build",
    }

    # GPU + app counts
    gpu_names: list[str] = []
    try:
        metrics = await get_system_metrics()
        gpu_names = [gpu.name for gpu in (metrics.gpus or []) if getattr(gpu, "name", None)]
        checks["gpu"] = {
            "status": "ok" if gpu_names else "degraded",
            "detail": ", ".join(gpu_names) if gpu_names else "No GPU detected",
            "count": len(gpu_names),
        }
    except Exception as exc:
        checks["gpu"] = {"status": "error", "detail": f"GPU telemetry unavailable: {exc}"}

    installed_count = 0
    running_count = 0
    try:
        installed_count = len(await get_installed_slugs())
        running_count = len(await get_running_recipe_slugs())
    except Exception:
        pass

    statuses = [check["status"] for check in checks.values()]
    overall = "ok"
    if "error" in statuses:
        overall = "degraded"
    elif "degraded" in statuses:
        overall = "degraded"

    now = datetime.now(timezone.utc)
    return {
        "status": overall,
        "version": HUB_VERSION,
        "started_at": HUB_STARTED_AT.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "uptime_seconds": int((now - HUB_STARTED_AT).total_seconds()),
        "checks": checks,
        "gpu_names": gpu_names,
        "installed_recipes": installed_count,
        "running_recipes": running_count,
    }


@router.get("/api/health")
async def health_alias():
    """Lightweight alias kept for probes and reverse-proxy health checks."""
    return {"status": "ok", "version": HUB_VERSION}


@router.get("/api/system/hf-token")
async def get_hf_token():
    """Check if a HuggingFace token is configured."""
    return {"has_token": hf_token.has_token(), "path": str(hf_token.HUB_TOKEN_PATH)}


class HFTokenBody(BaseModel):
    token: str


class BackupRestoreBody(BaseModel):
    snapshot: dict


@router.post("/api/system/hf-token")
async def set_hf_token(body: HFTokenBody):
    """Save a HuggingFace token."""
    token = body.token.strip()
    if not token:
        raise HTTPException(status_code=400, detail="Token is required")
    hf_token.write_token(token)
    return {"status": "saved"}


@router.get("/api/system/metrics", response_model=SystemMetrics)
async def metrics():
    return await get_system_metrics()


@router.get("/api/system/recipe-metrics", response_model=dict[str, RecipeMetrics])
async def recipe_metrics():
    return await get_recipe_metrics()


@router.get("/api/system/topology", response_model=GpuTopologySnapshot)
async def topology():
    metrics = await get_system_metrics()
    return await get_gpu_topology_snapshot(metrics)


@router.get("/api/system/deployment-plan/{slug}", response_model=DeploymentPlan)
async def deployment_plan(slug: str):
    recipe = get_recipe(slug)
    if not recipe:
        return DeploymentPlan(slug=slug)
    return await get_recipe_deployment_plan(recipe, get_recipe_deployment_selection(slug))


@router.post("/api/system/backup/export")
async def export_backup():
    result = await build_backup_snapshot()
    return {"status": "exported", **result}


@router.post("/api/system/backup/preview")
async def preview_backup(body: BackupRestoreBody):
    if not isinstance(body.snapshot, dict):
        raise HTTPException(status_code=400, detail="Backup snapshot payload must be an object")
    return preview_backup_restore(body.snapshot)


@router.post("/api/system/backup/restore")
async def restore_backup(body: BackupRestoreBody):
    if not isinstance(body.snapshot, dict):
        raise HTTPException(status_code=400, detail="Backup snapshot payload must be an object")
    result = await apply_backup_restore(body.snapshot)
    return result


@router.post("/api/system/backup/restore/start")
async def start_restore_backup(body: BackupRestoreBody):
    if not isinstance(body.snapshot, dict):
        raise HTTPException(status_code=400, detail="Backup snapshot payload must be an object")
    return await start_backup_restore(body.snapshot)


@router.get("/api/system/backup/restore/{job_id}")
async def get_restore_backup_job(job_id: str):
    job = get_backup_restore_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Restore job not found")
    return job


@router.websocket("/ws/metrics")
async def metrics_ws(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            m = await get_system_metrics()
            await websocket.send_json(m.model_dump())
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass


@router.websocket("/ws/recipe-metrics")
async def recipe_metrics_ws(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            metrics = await get_recipe_metrics()
            await websocket.send_json({slug: metric.model_dump() for slug, metric in metrics.items()})
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass
