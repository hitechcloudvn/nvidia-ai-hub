"""Persistent activity log for NVIDIA AI Hub.

Tracks operator-visible events (install, update, launch, stop, remove, fork,
registry sync, ...) in SQLite so the UI can show an activity timeline and
per-recipe install history.
"""

import json
from datetime import datetime, timezone

from daemon.db import get_db

# Keep the table bounded on high-churn hosts.
MAX_ACTIVITY_ROWS = 5000

KNOWN_ACTIONS = (
    "install",
    "update",
    "launch",
    "stop",
    "restart",
    "remove",
    "purge",
    "fork_save",
    "fork_activate",
    "fork_deactivate",
    "fork_delete",
    "fork_export",
    "registry_sync",
    "compose_reset",
    "env_reset",
    "compose_save",
    "env_save",
    "autostart_enable",
    "autostart_disable",
    "backup_export",
    "backup_restore",
)

ACTION_ICONS = {
    "install": "download",
    "update": "refresh",
    "launch": "play",
    "stop": "stop",
    "restart": "restart",
    "remove": "trash",
    "purge": "trash",
    "fork_save": "branch",
    "fork_activate": "branch",
    "fork_deactivate": "branch",
    "fork_delete": "branch",
    "fork_export": "export",
    "registry_sync": "refresh",
    "compose_reset": "reset",
    "env_reset": "reset",
    "compose_save": "save",
    "env_save": "save",
    "autostart_enable": "power",
    "autostart_disable": "power",
    "backup_export": "export",
    "backup_restore": "restore",
}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


async def record_activity(
    action: str,
    slug: str | None = None,
    status: str = "success",
    message: str = "",
    meta: dict | None = None,
) -> None:
    """Append an activity event. Never raises — logging must not break actions."""
    try:
        db = await get_db()
        try:
            await db.execute(
                """
                INSERT INTO activity_events (slug, action, status, message, meta, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    slug or "",
                    action,
                    status,
                    message or "",
                    json.dumps(meta or {}, ensure_ascii=False),
                    _now(),
                ),
            )
            await db.execute(
                """
                DELETE FROM activity_events WHERE id NOT IN (
                    SELECT id FROM activity_events ORDER BY id DESC LIMIT ?
                )
                """,
                (MAX_ACTIVITY_ROWS,),
            )
            await db.commit()
        finally:
            await db.close()
    except Exception:
        # Activity logging is best-effort; surface nothing to the API caller.
        pass


def _row_to_event(row) -> dict:
    try:
        meta = json.loads(row["meta"] or "{}")
    except (TypeError, ValueError, json.JSONDecodeError):
        meta = {}
    return {
        "id": row["id"],
        "slug": row["slug"] or None,
        "action": row["action"],
        "status": row["status"],
        "message": row["message"] or "",
        "meta": meta,
        "icon": ACTION_ICONS.get(row["action"], "activity"),
        "created_at": row["created_at"],
    }


async def list_activity(
    limit: int = 50,
    offset: int = 0,
    slug: str | None = None,
    action: str | None = None,
    status: str | None = None,
) -> list[dict]:
    limit = max(1, min(int(limit), 500))
    offset = max(0, int(offset))

    clauses = []
    params: list = []
    if slug:
        clauses.append("slug = ?")
        params.append(slug)
    if action:
        clauses.append("action = ?")
        params.append(action)
    if status:
        clauses.append("status = ?")
        params.append(status)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            f"""
            SELECT id, slug, action, status, message, meta, created_at
            FROM activity_events
            {where_sql}
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            tuple(params + [limit, offset]),
        )
    finally:
        await db.close()
    return [_row_to_event(row) for row in rows]


async def activity_summary() -> dict:
    db = await get_db()
    try:
        total_row = await db.execute_fetchone("SELECT COUNT(*) AS total FROM activity_events")
        per_slug_rows = await db.execute_fetchall(
            """
            SELECT slug,
                   SUM(CASE WHEN action = 'install' THEN 1 ELSE 0 END) AS installs,
                   SUM(CASE WHEN action = 'update' THEN 1 ELSE 0 END) AS updates,
                   SUM(CASE WHEN action = 'launch' THEN 1 ELSE 0 END) AS launches,
                   SUM(CASE WHEN action = 'remove' THEN 1 ELSE 0 END) AS removals,
                   MAX(created_at) AS last_event_at
            FROM activity_events
            WHERE slug != ''
            GROUP BY slug
            ORDER BY last_event_at DESC
            """
        )
        recent_failures = await db.execute_fetchall(
            """
            SELECT id, slug, action, status, message, meta, created_at
            FROM activity_events
            WHERE status IN ('error', 'failed')
            ORDER BY id DESC
            LIMIT 10
            """
        )
    finally:
        await db.close()

    return {
        "total_events": total_row["total"] if total_row else 0,
        "per_slug": [
            {
                "slug": row["slug"],
                "installs": row["installs"] or 0,
                "updates": row["updates"] or 0,
                "launches": row["launches"] or 0,
                "removals": row["removals"] or 0,
                "last_event_at": row["last_event_at"],
            }
            for row in per_slug_rows
        ],
        "recent_failures": [_row_to_event(row) for row in recent_failures],
    }


async def clear_activity(slug: str | None = None) -> int:
    db = await get_db()
    try:
        if slug:
            cursor = await db.execute("DELETE FROM activity_events WHERE slug = ?", (slug,))
        else:
            cursor = await db.execute("DELETE FROM activity_events")
        await db.commit()
        deleted = cursor.rowcount or 0
    finally:
        await db.close()
    return deleted
