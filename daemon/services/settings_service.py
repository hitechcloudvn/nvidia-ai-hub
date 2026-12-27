"""Per-recipe settings for NVIDIA AI Hub.

Currently supports the autostart flag: recipes marked autostart are launched
automatically when the Hub backend boots (for example after a host reboot).
"""

from datetime import datetime, timezone

from daemon.db import get_db


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


async def get_recipe_settings(slug: str) -> dict:
    db = await get_db()
    try:
        row = await db.execute_fetchone(
            "SELECT slug, autostart, updated_at FROM recipe_settings WHERE slug = ?",
            (slug,),
        )
    finally:
        await db.close()

    if not row:
        return {"slug": slug, "autostart": False, "updated_at": None}
    return {
        "slug": row["slug"],
        "autostart": bool(row["autostart"]),
        "updated_at": row["updated_at"],
    }


async def set_recipe_autostart(slug: str, enabled: bool) -> dict:
    db = await get_db()
    try:
        await db.execute(
            """
            INSERT INTO recipe_settings (slug, autostart, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                autostart = excluded.autostart,
                updated_at = excluded.updated_at
            """,
            (slug, 1 if enabled else 0, _now()),
        )
        await db.commit()
    finally:
        await db.close()

    return {"slug": slug, "autostart": bool(enabled)}


async def list_autostart_slugs() -> list[str]:
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT slug FROM recipe_settings WHERE autostart = 1 ORDER BY slug"
        )
    finally:
        await db.close()
    return [row["slug"] for row in rows]


async def list_recipe_settings() -> dict[str, dict]:
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT slug, autostart, updated_at FROM recipe_settings ORDER BY slug"
        )
    finally:
        await db.close()
    return {
        row["slug"]: {
            "slug": row["slug"],
            "autostart": bool(row["autostart"]),
            "updated_at": row["updated_at"],
        }
        for row in rows
    }
