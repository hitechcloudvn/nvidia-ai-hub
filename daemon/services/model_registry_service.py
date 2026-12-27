"""Curated custom model registry (registry/models) for NVIDIA AI Hub.

Loads the generated YAML catalog produced by
``scripts/generate_model_registry.py`` and exposes search/filter helpers used by
``/api/models/registry`` and the MCP server.
"""

from __future__ import annotations

import threading
import time
from pathlib import Path

import yaml

from daemon.config import settings

_INDEX_CACHE: dict | None = None
_INDEX_MTIME: float = 0.0
_DETAIL_CACHE: dict[str, dict] = {}
_CACHE_LOCK = threading.Lock()


def registry_dir() -> Path:
    return settings.base_dir / "registry" / "models"


def index_path() -> Path:
    return registry_dir() / "index.yaml"


def _load_index() -> dict:
    global _INDEX_CACHE, _INDEX_MTIME
    path = index_path()
    if not path.is_file():
        return {
            "total_models": 0,
            "categories": [],
            "models": [],
            "standards_supported": [],
            "capability_counts": {},
            "standard_counts": {},
            "error": "Model registry not generated",
        }
    mtime = path.stat().st_mtime
    with _CACHE_LOCK:
        if _INDEX_CACHE is not None and mtime == _INDEX_MTIME:
            return _INDEX_CACHE
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        _INDEX_CACHE = data
        _INDEX_MTIME = mtime
        return data


def reload() -> dict:
    with _CACHE_LOCK:
        _DETAIL_CACHE.clear()
    return _load_index()


def get_registry_index() -> dict:
    return _load_index()


def get_categories() -> list[dict]:
    return list(_load_index().get("categories") or [])


def get_stats() -> dict:
    index = _load_index()
    return {
        "total_models": index.get("total_models", 0),
        "categories": index.get("categories", []),
        "capability_counts": index.get("capability_counts", {}),
        "standard_counts": index.get("standard_counts", {}),
        "standards_supported": index.get("standards_supported", []),
        "generated_at": index.get("generated_at"),
        "generator_version": index.get("generator_version"),
    }


def _index_rows() -> list[dict]:
    return list(_load_index().get("models") or [])


def search_models(
    query: str | None = None,
    category: str | None = None,
    capability: str | None = None,
    standard: str | None = None,
    license: str | None = None,
    publisher: str | None = None,
    max_min_gpu_ram_gb: float | None = None,
    min_context_window: int | None = None,
    sort: str = "name",
    limit: int = 50,
    offset: int = 0,
) -> dict:
    rows = _index_rows()

    def _match(row: dict) -> bool:
        if category and row.get("category") != category:
            return False
        if capability and capability not in (row.get("capabilities") or []):
            return False
        if standard and standard not in (row.get("standards") or []):
            return False
        if license and row.get("license") != license:
            return False
        if publisher and row.get("publisher", "").lower() != publisher.lower():
            return False
        if max_min_gpu_ram_gb is not None and (row.get("min_gpu_ram_gb") or 0) > max_min_gpu_ram_gb:
            return False
        if min_context_window is not None and (row.get("context_window") or 0) < min_context_window:
            return False
        if query:
            haystack = " ".join(
                str(row.get(key) or "")
                for key in ("slug", "name", "family", "publisher", "task", "hf_repo", "ollama_tag")
            ).lower()
            tokens = [token for token in query.lower().split() if token]
            if not all(token in haystack for token in tokens):
                return False
        return True

    matched = [row for row in rows if _match(row)]

    sorters = {
        "name": lambda r: (str(r.get("name") or "").lower(),),
        "slug": lambda r: (str(r.get("slug") or "").lower(),),
        "params_desc": lambda r: (-(r.get("params_b") or 0),),
        "params_asc": lambda r: ((r.get("params_b") or 0),),
        "context_desc": lambda r: (-(r.get("context_window") or 0),),
        "vram_asc": lambda r: ((r.get("min_gpu_ram_gb") or 0),),
        "category": lambda r: (str(r.get("category") or ""), str(r.get("name") or "").lower()),
    }
    matched.sort(key=sorters.get(sort, sorters["name"]))

    limit = max(1, min(int(limit), 200))
    offset = max(0, int(offset))
    page = matched[offset : offset + limit]

    return {
        "total": len(matched),
        "offset": offset,
        "limit": limit,
        "sort": sort,
        "filters": {
            "query": query or "",
            "category": category or "",
            "capability": capability or "",
            "standard": standard or "",
            "license": license or "",
            "publisher": publisher or "",
            "max_min_gpu_ram_gb": max_min_gpu_ram_gb,
            "min_context_window": min_context_window,
        },
        "models": page,
    }


def get_model(slug: str) -> dict | None:
    slug = (slug or "").strip().lower()
    if not slug:
        return None

    with _CACHE_LOCK:
        cached = _DETAIL_CACHE.get(slug)
    if cached is not None:
        return cached

    row = next((row for row in _index_rows() if row.get("slug") == slug), None)
    if row is None:
        return None

    path = registry_dir() / str(row.get("path") or "")
    if not path.is_file():
        return {**row, "detail_available": False}

    try:
        detail = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {**row, "detail_available": False}

    detail["detail_available"] = True
    with _CACHE_LOCK:
        _DETAIL_CACHE[slug] = detail
    return detail
