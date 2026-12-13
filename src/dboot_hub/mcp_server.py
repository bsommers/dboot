"""Loopback/stdio Model Context Protocol (MCP) server for dboot."""

from __future__ import annotations

import json
import pathlib
import sys
from typing import Any

from . import __version__
from .catalog import (
    bootstrap_plan,
    bootstrap_status,
    catalog_search,
    catalog_where,
    repo_root,
    run_dfind,
)
from .mesh import load_mesh_config
from .probe import run_host_probe


PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "dboot-mcp", "version": __version__}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "catalog_search",
        "description": "Search the unified dboot catalog (~/.local/share/dboot/catalog.json) by query, capability, phase, or owner.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "default": ""},
                "cap": {"type": "string"},
                "phase": {"type": "string"},
                "owner": {"type": "string"},
                "top": {"type": "integer", "minimum": 1, "maximum": 100, "default": 10},
            },
        },
    },
    {
        "name": "catalog_where",
        "description": "Locate a repository or build tool checkout via build-tooling and the unified dboot catalog.",
        "inputSchema": {
            "type": "object",
            "required": ["name"],
            "properties": {"name": {"type": "string"}},
        },
    },
    {
        "name": "dfind",
        "description": "Deterministic-first repository/tool capability finder with optional agentic subscription CLI fallback.",
        "inputSchema": {
            "type": "object",
            "required": ["query"],
            "properties": {
                "query": {"type": "string"},
                "cap": {"type": "string"},
                "phase": {"type": "string"},
                "owner": {"type": "string"},
                "agentic": {"type": "boolean", "default": False},
                "provider": {"type": "string", "enum": ["auto", "claude", "agy", "cursor"], "default": "auto"},
                "top": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
            },
        },
    },
    {
        "name": "host_probe",
        "description": "Run `build-tooling probe` and return structured HostProfile JSON (toolchains, hypervisors, VMs, checkouts).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "role": {"type": "string", "enum": ["leader", "linux-builder", "mac-builder", "minimal-agent"]},
            },
        },
    },
    {
        "name": "bootstrap_status",
        "description": "Run `dboot doctor --json` to inspect PATH, installed control-plane tools, and local probe status.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "bootstrap_plan",
        "description": "Return a role's bootstrap manifest and `dboot init --dry-run` plan without mutating disk.",
        "inputSchema": {
            "type": "object",
            "required": ["role"],
            "properties": {
                "role": {"type": "string", "enum": ["leader", "linux-builder", "mac-builder", "minimal-agent"]},
                "src_root": {"type": "string"},
            },
        },
    },
]

RESOURCES: list[dict[str, Any]] = [
    {"uri": "dboot://host-profile", "name": "Host Profile", "mimeType": "application/json"},
    {"uri": "dboot://mesh", "name": "MCP & HTTP Mesh Config", "mimeType": "application/json"},
    {"uri": "dboot://capabilities", "name": "Dark OS Capabilities", "mimeType": "application/json"},
    {"uri": "dboot://manifests/leader", "name": "Leader Bootstrap Manifest", "mimeType": "application/json"},
    {"uri": "dboot://manifests/linux-builder", "name": "Linux Builder Bootstrap Manifest", "mimeType": "application/json"},
    {"uri": "dboot://manifests/mac-builder", "name": "Mac Builder Bootstrap Manifest", "mimeType": "application/json"},
    {"uri": "dboot://manifests/minimal-agent", "name": "Minimal Agent Bootstrap Manifest", "mimeType": "application/json"},
]


def call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Execute one dboot-mcp tool and return structured JSON."""
    if name == "catalog_search":
        return catalog_search(
            str(args.get("query", "")),
            cap=args.get("cap"),
            phase=args.get("phase"),
            owner=args.get("owner"),
            top=int(args.get("top", 10)),
        )
    if name == "catalog_where":
        return catalog_where(str(args["name"]))
    if name == "dfind":
        return run_dfind(
            str(args["query"]),
            cap=args.get("cap"),
            phase=args.get("phase"),
            owner=args.get("owner"),
            agentic=bool(args.get("agentic", False)),
            provider=str(args.get("provider", "auto")),
            top=int(args.get("top", 10)),
        )
    if name == "host_probe":
        return run_host_probe(role=args.get("role"))
    if name == "bootstrap_status":
        return bootstrap_status()
    if name == "bootstrap_plan":
        return bootstrap_plan(str(args["role"]), src_root=args.get("src_root"))
    raise KeyError(f"unknown tool: {name}")


def read_resource(uri: str) -> str:
    """Read a dboot:// MCP resource URI as JSON text."""
    if uri == "dboot://host-profile":
        return json.dumps(run_host_probe(), indent=2)
    if uri == "dboot://mesh":
        return json.dumps(load_mesh_config(expand_home=False), indent=2)
    if uri == "dboot://capabilities":
        cap_file = repo_root() / "docs" / "capabilities.json"
        if cap_file.is_file():
            return cap_file.read_text(encoding="utf-8")
        raise FileNotFoundError(str(cap_file))
    if uri.startswith("dboot://manifests/"):
        role = uri.split("dboot://manifests/", 1)[1].strip("/")
        mfile = repo_root() / "manifests" / f"{role}.json"
        if mfile.is_file():
            return mfile.read_text(encoding="utf-8")
        raise FileNotFoundError(str(mfile))
    raise KeyError(f"unknown resource: {uri}")


def handle_jsonrpc(req: dict[str, Any]) -> dict[str, Any] | None:
    """Handle one JSON-RPC 2.0 MCP request; return None for notifications."""
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "notifications/initialized" or (req_id is None and method.startswith("notifications/")):
        return None

    def ok(result: Any) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def err(code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    if method == "initialize":
        return ok(
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": SERVER_INFO,
            }
        )
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS})
    if method == "tools/call":
        tname = params.get("name")
        targs = params.get("arguments") or {}
        if not isinstance(tname, str) or not isinstance(targs, dict):
            return err(-32602, "invalid params: name (str) and arguments (object) required")
        try:
            payload = call_tool(tname, targs)
            return ok(
                {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                    "structuredContent": payload,
                    "isError": False,
                }
            )
        except KeyError as exc:
            return err(-32602, str(exc))
        except Exception as exc:  # pragma: no cover - defensive runtime boundary
            return ok(
                {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                }
            )
    if method == "resources/list":
        return ok({"resources": RESOURCES})
    if method == "resources/read":
        uri = params.get("uri")
        if not isinstance(uri, str):
            return err(-32602, "invalid params: uri (str) required")
        try:
            text = read_resource(uri)
            return ok({"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]})
        except (KeyError, FileNotFoundError) as exc:
            return err(-32002, str(exc))

    if req_id is None:
        return None
    return err(-32601, f"method not found: {method}")


def run_stdio() -> int:
    """Run newline-delimited JSON-RPC 2.0 MCP server over stdin/stdout."""
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
            continue
        if isinstance(req, list):
            out = [r for r in (handle_jsonrpc(item) for item in req) if r is not None]
            if out:
                sys.stdout.write(json.dumps(out) + "\n")
                sys.stdout.flush()
            continue
        resp = handle_jsonrpc(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0
