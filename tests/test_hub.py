"""Unit and loopback HTTP/MCP tests for dboot_hub."""

from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from dboot_hub.darkos import build_dboot_capabilities, compute_manifest_sha256  # noqa: E402
from dboot_hub.httpd import create_server, validate_loopback_bind  # noqa: E402
from dboot_hub.mcp_server import handle_jsonrpc  # noqa: E402
from dboot_hub.mesh import load_mesh_template, render_service_templates, write_mesh_config  # noqa: E402
from dboot_hub.probe import parse_probe_text  # noqa: E402


SAMPLE_PROBE = """Host: testbox  (Linux x86_64)

Toolchains
  rust                   1.100.1, targets: x86_64-unknown-linux-gnu wasm32-unknown-unknown
  node                   v26.8.1

Containers and hypervisors
  docker
installed, daemon not running
  podman                 podman version 5.7.0
  kvm                    /dev/kvm present

Virtual machines

Tooling checkouts
  cvm                    ~/src/ai/projects/cvm
  blender-swarm-kit      (not on this host)
"""


class DbootHubTests(unittest.TestCase):
    def test_parse_probe_text(self) -> None:
        prof = parse_probe_text(SAMPLE_PROBE, role="leader")
        self.assertEqual(prof["host"], "testbox")
        self.assertEqual(prof["os"], "Linux")
        self.assertEqual(prof["arch"], "x86_64")
        self.assertEqual(prof["role"], "leader")
        self.assertEqual(prof["toolchains"]["rust"]["version"], "1.100.1")
        self.assertIn("wasm32-unknown-unknown", prof["toolchains"]["rust"]["targets"])
        self.assertIn("docker", prof["hypervisors"])
        self.assertIn("podman", prof["hypervisors"])
        self.assertIsNone(prof["tooling_checkouts"]["blender-swarm-kit"])
        self.assertEqual(prof["tooling_checkouts"]["cvm"], "~/src/ai/projects/cvm")

    def test_loopback_bind_validation(self) -> None:
        self.assertEqual(validate_loopback_bind("127.0.0.1:0"), ("127.0.0.1", 0))
        self.assertEqual(validate_loopback_bind("localhost:8795"), ("localhost", 8795))
        self.assertEqual(validate_loopback_bind("[::1]:8795"), ("::1", 8795))
        with self.assertRaises(ValueError):
            validate_loopback_bind("0.0.0.0:8795")
        with self.assertRaises(ValueError):
            validate_loopback_bind("192.168.1.50:8795")

    def test_mcp_jsonrpc_tools_and_resources(self) -> None:
        init = handle_jsonrpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init["result"]["serverInfo"]["name"], "dboot-mcp")

        tools = handle_jsonrpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = {t["name"] for t in tools["result"]["tools"]}
        self.assertEqual(
            names,
            {"catalog_search", "catalog_where", "dfind", "host_probe", "bootstrap_status", "bootstrap_plan"},
        )

        plan = handle_jsonrpc(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "bootstrap_plan", "arguments": {"role": "minimal-agent"}},
            }
        )
        self.assertFalse(plan["result"]["isError"])
        self.assertEqual(plan["result"]["structuredContent"]["role"], "minimal-agent")

        res = handle_jsonrpc(
            {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "dboot://mesh"}}
        )
        mesh_obj = json.loads(res["result"]["contents"][0]["text"])
        self.assertIn("bilterm", mesh_obj["mcp_servers"])
        self.assertIn("cvm", mesh_obj["mcp_servers"])

    def test_httpd_rest_and_streamable_mcp(self) -> None:
        srv = create_server("127.0.0.1:0")
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(f"http://127.0.0.1:{port}/health", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                health = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(health["ok"])
                self.assertTrue(health["loopback_only"])

            with opener.open(f"http://127.0.0.1:{port}/api/bootstrap/plan?role=leader", timeout=5) as resp:
                plan = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(plan["ok"])
                self.assertEqual(plan["role"], "leader")

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/mcp",
                data=json.dumps({"jsonrpc": "2.0", "id": 10, "method": "tools/list"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with opener.open(req, timeout=5) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(len(body["result"]["tools"]), 6)

            bad_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/health",
                headers={"Sec-Fetch-Site": "cross-site"},
                method="GET",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                opener.open(bad_req, timeout=5)
            self.assertEqual(ctx.exception.code, 403)
            ctx.exception.close()
        finally:
            srv.shutdown()
            srv.server_close()

    def test_mesh_and_service_templates(self) -> None:
        schema = json.loads((REPO / "schemas" / "mcp-mesh.schema.json").read_text(encoding="utf-8"))
        tpl = load_mesh_template()
        for k in schema["required"]:
            self.assertIn(k, tpl)
        for srv_name in ("dboot", "bilterm", "cvm", "iwq", "iwq-http"):
            self.assertIn(srv_name, tpl["mcp_servers"])
        for http_name in ("dboot-httpd", "bilterm", "cvm-daemon", "buildwatch", "gantt-swarm-tracker", "iwq-httpd"):
            self.assertIn(http_name, tpl["http_services"])
            self.assertTrue(tpl["http_services"][http_name]["bind"].startswith("127.0.0.1:"))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            mesh_out = write_mesh_config(tmp_path / "mcp-mesh.json", expand_home=True)
            self.assertTrue(mesh_out.is_file())
            rendered = render_service_templates(tmp_path / "services", home_dir="/tmp/testhome")
            self.assertGreaterEqual(len(rendered), 11)
            for p in rendered:
                txt = p.read_text(encoding="utf-8")
                self.assertNotIn("__HOME__", txt)
                self.assertNotIn("__SRC_ROOT__", txt)

    def test_darkos_capabilities_manifest(self) -> None:
        cap_file = REPO / "docs" / "capabilities.json"
        self.assertTrue(cap_file.is_file(), "docs/capabilities.json missing")
        data = json.loads(cap_file.read_text(encoding="utf-8"))
        expected = build_dboot_capabilities(last_reconciled=data["last_reconciled"])
        self.assertEqual(data["manifest_sha256"], compute_manifest_sha256(data))
        self.assertEqual(data["manifest_sha256"], expected["manifest_sha256"])
        self.assertEqual(data["$schema"], "https://darkos.org/schemas/darkos-capability-v2.json")
        self.assertGreaterEqual(len(data["capabilities"]), 7)


if __name__ == "__main__":
    unittest.main()
