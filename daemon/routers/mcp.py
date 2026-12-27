from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from daemon.config import HUB_VERSION
from daemon.mcp_server import PROTOCOL_VERSION, SERVER_INFO, TOOL_DEFINITIONS, handle_rpc

router = APIRouter(prefix="/api/mcp", tags=["mcp"])


@router.post("")
async def mcp_endpoint(payload: dict):
    """Streamable-HTTP style MCP endpoint (JSON-RPC 2.0, stateless)."""
    if isinstance(payload, list):
        responses = []
        for item in payload:
            response = await handle_rpc(item)
            if response is not None:
                responses.append(response)
        return JSONResponse(responses or [])
    response = await handle_rpc(payload)
    if response is None:
        return JSONResponse({})
    status = 200 if "error" not in response else 200
    return JSONResponse(response, status_code=status)


@router.get("/manifest")
async def mcp_manifest():
    return {
        "name": SERVER_INFO["name"],
        "title": SERVER_INFO["title"],
        "version": HUB_VERSION,
        "protocol_version": PROTOCOL_VERSION,
        "transports": {
            "http": {"endpoint": "/api/mcp", "method": "POST", "encoding": "application/json (JSON-RPC 2.0)"},
            "stdio": {"command": "python -m daemon.mcp_server", "encoding": "newline-delimited JSON-RPC 2.0"},
        },
        "tools": [
            {"name": tool["name"], "description": tool["description"]}
            for tool in TOOL_DEFINITIONS
        ],
        "standards": [
            "mcp (Model Context Protocol)",
            "openai-function-calling",
            "openai-structured-output",
            "openai-embeddings / rerank / audio / vision APIs",
            "ollama tags",
            "huggingface repositories",
            "gguf + safetensors formats",
        ],
        "client_config_examples": {
            "vscode_mcp_json": {
                "servers": {
                    "nvidia-ai-hub": {
                        "type": "http",
                        "url": "http://127.0.0.1:9000/api/mcp",
                    }
                }
            },
            "claude_desktop": {
                "mcpServers": {
                    "nvidia-ai-hub": {
                        "command": "python",
                        "args": ["-m", "daemon.mcp_server"],
                        "cwd": "/workspaces/nvidia-ai-hub",
                    }
                }
            },
        },
    }


@router.get("/tools")
async def mcp_tools():
    return {"tools": TOOL_DEFINITIONS}
