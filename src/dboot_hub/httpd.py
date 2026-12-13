"""Loopback-only HTTP + Streamable HTTP MCP server (`dboot-httpd`)."""

from __future__ import annotations

import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import sys
from typing import Any
from urllib.parse import parse_qs, urlparse

from . import __version__
from .catalog import bootstrap_plan, bootstrap_status, catalog_search, catalog_where, run_dfind
from .mcp_server import handle_jsonrpc
from .mesh import load_mesh_config
from .probe import run_host_probe


DEFAULT_BIND = "127.0.0.1:8795"


def validate_loopback_bind(bind: str) -> tuple[str, int]:
    """Validate and split a loopback-only HOST:PORT bind string."""
    if bind.startswith("["):
        if "]:" not in bind:
            raise ValueError(f"invalid IPv6 bind address: {bind}")
        host, port_s = bind[1:].split("]:", 1)
    elif ":" in bind:
        host, port_s = bind.rsplit(":", 1)
    else:
        host, port_s = bind, "8795"

    port = int(port_s)
    if not (0 <= port <= 65535):
        raise ValueError(f"port out of range: {port}")

    if host != "localhost":
        addr = ipaddress.ip_address(host)
        if not addr.is_loopback:
            raise ValueError(f"refusing non-loopback bind host: {host} (loopback-only required)")
    return host, port


def _allowed_host_header(host_header: str) -> bool:
    if not host_header:
        return True
    h = host_header.split(":", 1)[0].strip("[]").lower()
    return h in ("127.0.0.1", "localhost", "::1")


class DbootHttpHandler(BaseHTTPRequestHandler):
    """REST + stateless Streamable HTTP MCP handler."""

    server_version = f"dboot-httpd/{__version__}"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_json(self, status: int, payload: Any) -> None:
        body = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _guard_loopback(self) -> bool:
        if not _allowed_host_header(self.headers.get("Host", "")):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "forbidden Host header"})
            return False
        sec_fetch = self.headers.get("Sec-Fetch-Site", "").lower()
        if sec_fetch in ("cross-site", "same-site"):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "cross-site requests rejected"})
            return False
        return True

    def _read_json_body(self) -> Any:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        if length > 1024 * 1024:
            raise ValueError("request body too large")
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:  # noqa: N802
        if not self._guard_loopback():
            return
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        path = parsed.path

        if path in ("/health", "/healthz"):
            self._send_json(
                HTTPStatus.OK,
                {"ok": True, "service": "dboot-httpd", "version": __version__, "loopback_only": True},
            )
            return
        if path == "/api/catalog/search":
            q = qs.get("q", qs.get("query", [""]))[0]
            cap = qs.get("cap", [None])[0]
            phase = qs.get("phase", [None])[0]
            owner = qs.get("owner", [None])[0]
            top = int(qs.get("top", ["10"])[0])
            self._send_json(HTTPStatus.OK, catalog_search(q, cap=cap, phase=phase, owner=owner, top=top))
            return
        if path == "/api/catalog/where":
            name = qs.get("name", [""])[0]
            if not name:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "name query parameter required"})
                return
            self._send_json(HTTPStatus.OK, catalog_where(name))
            return
        if path == "/api/dfind":
            q = qs.get("q", qs.get("query", [""]))[0]
            if not q:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "q query parameter required"})
                return
            agentic = qs.get("agentic", ["0"])[0].lower() in ("1", "true", "yes")
            provider = qs.get("provider", ["auto"])[0]
            cap = qs.get("cap", [None])[0]
            phase = qs.get("phase", [None])[0]
            owner = qs.get("owner", [None])[0]
            top = int(qs.get("top", ["10"])[0])
            self._send_json(
                HTTPStatus.OK,
                run_dfind(q, cap=cap, phase=phase, owner=owner, agentic=agentic, provider=provider, top=top),
            )
            return
        if path == "/api/host/probe":
            role = qs.get("role", [None])[0]
            self._send_json(HTTPStatus.OK, run_host_probe(role=role))
            return
        if path == "/api/bootstrap/status":
            self._send_json(HTTPStatus.OK, bootstrap_status())
            return
        if path == "/api/bootstrap/plan":
            role = qs.get("role", ["leader"])[0]
            src_root = qs.get("src_root", [None])[0]
            res = bootstrap_plan(role, src_root=src_root)
            code = HTTPStatus.OK if res.get("ok") else HTTPStatus.BAD_REQUEST
            self._send_json(code, res)
            return
        if path == "/api/mesh":
            expand = qs.get("expand", ["0"])[0].lower() in ("1", "true", "yes")
            self._send_json(HTTPStatus.OK, load_mesh_config(expand_home=expand))
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"not found: {path}"})

    def do_POST(self) -> None:  # noqa: N802
        if not self._guard_loopback():
            return
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"invalid JSON: {exc}"})
            return

        if path == "/mcp":
            if isinstance(body, list):
                out = [r for r in (handle_jsonrpc(item) for item in body) if r is not None]
                self._send_json(HTTPStatus.OK if out else HTTPStatus.ACCEPTED, out)
                return
            if not isinstance(body, dict):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON-RPC object required"})
                return
            resp = handle_jsonrpc(body)
            if resp is None:
                self.send_response(HTTPStatus.ACCEPTED)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self._send_json(HTTPStatus.OK, resp)
            return

        if path == "/api/dfind":
            q = str(body.get("query", "")).strip()
            if not q:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "query field required"})
                return
            self._send_json(
                HTTPStatus.OK,
                run_dfind(
                    q,
                    cap=body.get("cap"),
                    phase=body.get("phase"),
                    owner=body.get("owner"),
                    agentic=bool(body.get("agentic", False)),
                    provider=str(body.get("provider", "auto")),
                    top=int(body.get("top", 10)),
                ),
            )
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"not found: {path}"})


def create_server(bind: str = DEFAULT_BIND) -> ThreadingHTTPServer:
    """Construct a loopback-only ThreadingHTTPServer."""
    host, port = validate_loopback_bind(bind)
    ThreadingHTTPServer.allow_reuse_address = True
    return ThreadingHTTPServer((host, port), DbootHttpHandler)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for dboot-httpd."""
    parser = argparse.ArgumentParser(prog="dboot-httpd", description="Loopback HTTP & Streamable MCP hub for dboot")
    parser.add_argument("--bind", default=DEFAULT_BIND, help=f"Loopback bind address (default: {DEFAULT_BIND})")
    args = parser.parse_args(argv)
    try:
        server = create_server(args.bind)
    except ValueError as exc:
        print(f"dboot-httpd: {exc}", file=sys.stderr)
        return 2
    host, port = server.server_address[:2]
    print(f"dboot-httpd listening on http://{host}:{port}", file=sys.stderr, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
