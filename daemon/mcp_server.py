"""MCP (Model Context Protocol) server for NVIDIA AI Hub.

Exposes Hub operations as MCP tools/resources so AI clients (VS Code, Claude
Desktop, Cursor, Windsurf, custom agents) can browse the curated model registry
(``registry/models``), inspect recipes, and monitor the Hub.

Transports:
- stdio:      ``python -m daemon.mcp_server`` (newline-delimited JSON-RPC 2.0)
- streamable HTTP: ``POST /api/mcp`` (served by daemon.routers.mcp)

Implements: initialize, ping, tools/list, tools/call, resources/list,
resources/read, prompts/list.
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any

from daemon.config import HUB_VERSION
from daemon.services import model_registry_service, monitor_service
from daemon.services.docker_service import get_installed_slugs, get_running_recipe_slugs
from daemon.services.registry_service import get_recipe, get_recipes, load_recipes

PROTOCOL_VERSION = "2025-06-18"
SERVER_INFO = {
    "name": "nvidia-ai-hub",
    "title": "HiTechCloud NVIDIA AI Hub",
    "version": HUB_VERSION,
}

TOOL_DEFINITIONS: list[dict] = [
    {
        "name": "hub_health",
        "description": "Health and status summary of the NVIDIA AI Hub (version, docker, registry counts, GPU).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "search_models",
        "description": "Search the curated custom model registry (300+ models: LLM, code, vision, embedding, rerank, ASR, TTS, safety, reasoning, agent, domain, Vietnamese). Supports text query and category/capability/standard filters.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Free-text query (name, family, publisher, HF repo)."},
                "category": {"type": "string", "description": "llm | code | reasoning | agent | vision | multimodal | embedding | rerank | asr | tts | safety | domain | vietnamese"},
                "capability": {"type": "string", "description": "chat | tools | vision | embedding | rerank | asr | tts | moderation | reasoning | ..."},
                "standard": {"type": "string", "description": "mcp | openai-function-calling | openai-structured-output | gguf | ollama | ..."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "model_detail",
        "description": "Full manifest of one curated model (HF repo, Ollama tag, quants, context window, license, AI standards, recommended recipes).",
        "inputSchema": {
            "type": "object",
            "properties": {"slug": {"type": "string", "description": "Model slug, e.g. qwen2.5-7b-instruct."}},
            "required": ["slug"],
            "additionalProperties": False,
        },
    },
    {
        "name": "model_categories",
        "description": "List model registry categories with model counts.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_recipes",
        "description": "List NVIDIA AI Hub recipes (deployable AI apps/runtimes). Optional text query and category filter.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "category": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 50},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "recipe_detail",
        "description": "Full details of one Hub recipe including integration info (API URL, model id, curl example).",
        "inputSchema": {
            "type": "object",
            "properties": {"slug": {"type": "string"}},
            "required": ["slug"],
            "additionalProperties": False,
        },
    },
    {
        "name": "installed_apps",
        "description": "List installed and running recipe apps on this Hub host.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "activity_feed",
        "description": "Recent Hub activity events (install, launch, stop, fork, registry sync, ...).",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10}},
            "additionalProperties": False,
        },
    },
]


def _recipe_summary(slug: str, recipe) -> dict:
    integration = getattr(recipe, "integration", None)
    return {
        "slug": slug,
        "name": getattr(recipe, "name", slug),
        "category": getattr(recipe, "category", ""),
        "description": getattr(recipe, "description", ""),
        "model_id": (getattr(integration, "model_id", "") if integration else "") or "",
    }


async def _tool_hub_health(args: dict | None = None) -> dict:
    checks: dict[str, Any] = {}
    docker_ok = False
    try:
        version = await monitor_service._run_command("docker", "version", "--format", "{{.Server.Version}}")
        docker_ok = bool(version and "Error" not in str(version) and "Cannot connect" not in str(version))
    except Exception:  # noqa: BLE001
        version = None
    checks["docker"] = {"status": "ok" if docker_ok else "error", "server_version": version}

    if not get_recipes():
        load_recipes()

    gpu_names: list[str] = []
    try:
        metrics = await monitor_service.get_system_metrics()
        gpus = getattr(metrics, "gpus", None) or []
        for gpu in gpus:
            gpu_names.append(getattr(gpu, "name", "") if not isinstance(gpu, dict) else gpu.get("name", ""))
    except Exception:  # noqa: BLE001
        pass

    recipes = get_recipes()
    installed = await get_installed_slugs()
    running = await get_running_recipe_slugs(installed)

    return {
        "status": "ok" if docker_ok else "degraded",
        "version": HUB_VERSION,
        "checks": checks,
        "gpu_names": gpu_names,
        "total_recipes": len(recipes),
        "installed_recipes": sorted(installed),
        "running_recipes": sorted(running),
        "model_registry": model_registry_service.get_stats(),
    }


async def _tool_search_models(args: dict) -> dict:
    result = model_registry_service.search_models(
        query=args.get("query"),
        category=args.get("category"),
        capability=args.get("capability"),
        standard=args.get("standard"),
        limit=min(int(args.get("limit") or 10), 50),
    )
    return {
        "total": result["total"],
        "models": result["models"],
    }


async def _tool_model_detail(args: dict) -> dict:
    detail = model_registry_service.get_model(str(args.get("slug") or ""))
    if not detail:
        return {"error": f"Model not found: {args.get('slug')}"}
    return detail


async def _tool_model_categories(args: dict | None = None) -> dict:
    return {"categories": model_registry_service.get_categories()}


async def _tool_list_recipes(args: dict) -> dict:
    if not get_recipes():
        load_recipes()
    query = str(args.get("query") or "").lower().strip()
    category = str(args.get("category") or "").lower().strip()
    limit = min(int(args.get("limit") or 50), 100)
    items = []
    for slug, recipe in get_recipes().items():
        summary = _recipe_summary(slug, recipe)
        if category and summary["category"].lower() != category:
            continue
        if query:
            haystack = f"{slug} {summary['name']} {summary['description']}".lower()
            if query not in haystack:
                continue
        items.append(summary)
        if len(items) >= limit:
            break
    return {"total": len(items), "recipes": items}


async def _tool_recipe_detail(args: dict) -> dict:
    slug = str(args.get("slug") or "")
    if not get_recipes():
        load_recipes()
    recipe = get_recipe(slug)
    if not recipe:
        return {"error": f"Recipe not found: {slug}"}
    data = recipe.model_dump() if hasattr(recipe, "model_dump") else dict(vars(recipe))
    data["slug"] = slug
    return data


async def _tool_installed_apps(args: dict | None = None) -> dict:
    installed = await get_installed_slugs()
    running = await get_running_recipe_slugs(installed)
    return {
        "installed": sorted(installed),
        "running": sorted(running),
        "installed_count": len(installed),
        "running_count": len(running),
    }


async def _tool_activity_feed(args: dict) -> dict:
    from daemon.services import activity_service

    limit = min(int(args.get("limit") or 10), 50)
    events = await activity_service.list_activity(limit=limit)
    return {"events": events}


_TOOL_HANDLERS = {
    "hub_health": _tool_hub_health,
    "search_models": _tool_search_models,
    "model_detail": _tool_model_detail,
    "model_categories": _tool_model_categories,
    "list_recipes": _tool_list_recipes,
    "recipe_detail": _tool_recipe_detail,
    "installed_apps": _tool_installed_apps,
    "activity_feed": _tool_activity_feed,
}


def _resources() -> list[dict]:
    resources = [
        {
            "uri": "registry://models/index",
            "name": "HiTechCloud model registry index",
            "description": "Curated custom model catalog (300+ models) with capabilities and AI standards.",
            "mimeType": "application/json",
        },
        {
            "uri": "registry://models/categories",
            "name": "Model categories",
            "description": "Model registry categories with counts.",
            "mimeType": "application/json",
        },
    ]
    for category in model_registry_service.get_categories():
        resources.append(
            {
                "uri": f"registry://models/category/{category['slug']}",
                "name": f"Models: {category['label']}",
                "description": category.get("description", ""),
                "mimeType": "application/json",
            }
        )
    return resources


def _read_resource(uri: str) -> dict | None:
    if uri == "registry://models/index":
        index = model_registry_service.get_registry_index()
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(index, ensure_ascii=False)}]}
    if uri == "registry://models/categories":
        payload = {"categories": model_registry_service.get_categories()}
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(payload, ensure_ascii=False)}]}
    if uri.startswith("registry://models/category/"):
        slug = uri.rsplit("/", 1)[-1]
        result = model_registry_service.search_models(category=slug, limit=200)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(result, ensure_ascii=False)}]}
    return None


def _prompts() -> list[dict]:
    return [
        {
            "name": "pick_local_model",
            "description": "Help the user pick a local model from the HiTechCloud registry based on their hardware and use case.",
            "arguments": [
                {"name": "use_case", "description": "What the model should do (chat, code, RAG, vision, ...)", "required": True},
                {"name": "gpu_ram_gb", "description": "Available GPU VRAM in GB", "required": False},
            ],
        },
        {
            "name": "hub_status_report",
            "description": "Summarize the current Hub status: recipes, running apps, model registry stats and recent activity.",
            "arguments": [],
        },
    ]


async def handle_rpc(message: dict) -> dict | None:
    """Handle one JSON-RPC 2.0 message. Returns a response dict or None for notifications."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}

    msg_id = message.get("id")
    method = message.get("method", "")
    params = message.get("params") or {}

    if msg_id is None and method.startswith("notifications/"):
        return None

    def _result(payload: dict) -> dict:
        return {"jsonrpc": "2.0", "id": msg_id, "result": payload}

    def _error(code: int, message_text: str) -> dict:
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message_text}}

    try:
        if method == "initialize":
            return _result(
                {
                    "protocolVersion": params.get("protocolVersion", PROTOCOL_VERSION),
                    "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
                    "serverInfo": SERVER_INFO,
                    "instructions": "HiTechCloud NVIDIA AI Hub MCP server. Use search_models / model_detail to browse 300+ curated models (with MCP + OpenAI tool-calling standards metadata), list_recipes for deployable AI apps, and hub_health for host status.",
                }
            )
        if method == "ping":
            return _result({})
        if method == "tools/list":
            return _result({"tools": TOOL_DEFINITIONS})
        if method == "tools/call":
            name = params.get("name")
            args = params.get("arguments") or {}
            handler = _TOOL_HANDLERS.get(name)
            if not handler:
                return _error(-32602, f"Unknown tool: {name}")
            payload = await handler(args)
            return _result(
                {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                    "isError": False,
                    "structuredContent": payload,
                }
            )
        if method == "resources/list":
            return _result({"resources": _resources()})
        if method == "resources/read":
            contents = _read_resource(str(params.get("uri") or ""))
            if contents is None:
                return _error(-32002, f"Resource not found: {params.get('uri')}")
            return _result(contents)
        if method == "prompts/list":
            return _result({"prompts": _prompts()})
        return _error(-32601, f"Method not found: {method}")
    except Exception as exc:  # noqa: BLE001
        return _error(-32603, f"Internal error: {exc}")


async def handle_message(raw: str) -> str | None:
    """Handle one raw newline-delimited JSON message (stdio transport)."""
    raw = raw.strip()
    if not raw:
        return None
    try:
        message = json.loads(raw)
    except json.JSONDecodeError:
        return json.dumps(
            {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
            ensure_ascii=False,
        )

    if isinstance(message, list):
        responses = [resp for resp in [await handle_rpc(item) for item in message] if resp is not None]
        return json.dumps(responses, ensure_ascii=False) if responses else None

    response = await handle_rpc(message)
    from daemon.db import init_db

    await init_db()
    load_recipes()
    return json.dumps(response, ensure_ascii=False) if response is not None else None


async def _stdio_loop() -> None:
    loop = asyncio.get_event_loop()
    while True:
        line = await loop.run_in_executor(None, sys.stdin.readline)
        if line == "":
            break
        response = await handle_message(line)
        if response is not None:
            sys.stdout.write(response + "\n")
            sys.stdout.flush()


def main() -> None:
    asyncio.run(_stdio_loop())


if __name__ == "__main__":
    main()
