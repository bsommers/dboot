"""End-to-end Phase 4 & Phase 5 gate tests across dboot-mcp, bilterm --mcp, cvm serve-mcp, and gantt-swarm-tracker."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest


REPO = pathlib.Path(__file__).resolve().parents[1]


def _mcp_exchange(cmd: list[str], requests: list[dict], env: dict[str, str] | None = None) -> list[dict]:
    """Spawn a stdio MCP server, send newline-delimited JSON-RPC requests, and parse responses."""
    stdin_payload = "\n".join(json.dumps(r) for r in requests) + "\n"
    proc = subprocess.run(
        cmd,
        input=stdin_payload,
        capture_output=True,
        text=True,
        env=env,
        timeout=20,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"MCP command {cmd} failed ({proc.returncode}): {proc.stderr}")
    responses = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        responses.append(json.loads(line))
    return responses


class Phase4And5GateTests(unittest.TestCase):
    def test_phase4_and_5_end_to_end_flow(self) -> None:
        dboot_mcp = str(REPO / "bin" / "dboot-mcp")
        bilterm_bin = shutil.which("bilterm")
        cvm_bin = shutil.which("cvm")
        node_bin = shutil.which("node")
        track_mjs = pathlib.Path.home() / "src" / "gantt-swarm-tracker" / "bin" / "track.mjs"

        self.assertIsNotNone(bilterm_bin, "bilterm must be in PATH")
        self.assertIsNotNone(cvm_bin, "cvm must be in PATH")
        self.assertIsNotNone(node_bin, "node must be in PATH")
        self.assertTrue(track_mjs.is_file(), f"missing {track_mjs}")

        init_req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "dboot-gate", "version": "1.0"}},
        }
        inited_notif = {"jsonrpc": "2.0", "method": "notifications/initialized"}

        # 1. Connect to dboot-mcp, bilterm --mcp, and cvm serve-mcp concurrently/back-to-back and run probe -> sandbox -> playbook
        dboot_resps = _mcp_exchange(
            [dboot_mcp, "--stdio"],
            [
                init_req,
                inited_notif,
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "host_probe", "arguments": {"role": "leader"}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "dfind", "arguments": {"query": "windows build vm"}}},
            ],
        )
        dboot_by_id = {r["id"]: r for r in dboot_resps if "id" in r}
        self.assertIn("host_probe", {t["name"] for t in dboot_by_id[2]["result"]["tools"]})
        probe_payload = json.loads(dboot_by_id[3]["result"]["content"][0]["text"])
        self.assertTrue(probe_payload["ok"], probe_payload)
        self.assertIn("host", probe_payload["host_profile"])

        with tempfile.TemporaryDirectory() as cvm_tmp:
            cvm_env = dict(os.environ)
            cvm_env["CVM_CONFIG_DIR"] = os.path.join(cvm_tmp, "config")
            cvm_env["CVM_RUNTIME_DIR"] = os.path.join(cvm_tmp, "runtime")
            cvm_resps = _mcp_exchange(
                [cvm_bin, "serve-mcp"],
                [
                    init_req,
                    inited_notif,
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "cvm_list_sandboxes", "arguments": {}}},
                ],
                env=cvm_env,
            )
        cvm_by_id = {r["id"]: r for r in cvm_resps if "id" in r}
        cvm_tools = {t["name"] for t in cvm_by_id[2]["result"]["tools"]}
        self.assertIn("cvm_run_task", cvm_tools)
        self.assertIn("cvm_list_sandboxes", cvm_tools)
        self.assertFalse(cvm_by_id[3]["result"].get("isError", False), cvm_by_id[3])

        playbook_toml = (REPO / "playbooks" / "leader-2tier-swarm.toml").read_text(encoding="utf-8")
        remote_toml = (REPO / "playbooks" / "remote-builder-fleet.toml").read_text(encoding="utf-8")
        bilterm_resps = _mcp_exchange(
            [bilterm_bin, "--mcp"],
            [
                init_req,
                inited_notif,
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "bilterm_run_playbook", "arguments": {"toml": playbook_toml}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "bilterm_agents_list", "arguments": {"view": "tree"}}},
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "bilterm_run_playbook", "arguments": {"toml": remote_toml}}},
            ],
        )
        bilterm_by_id = {r["id"]: r for r in bilterm_resps if "id" in r}
        bilterm_tools = {t["name"] for t in bilterm_by_id[2]["result"]["tools"]}
        self.assertIn("bilterm_run_playbook", bilterm_tools)
        self.assertIn("bilterm_agent_mail", bilterm_tools)
        self.assertIn("result", bilterm_by_id[3], bilterm_by_id[3])
        self.assertFalse(bilterm_by_id[3]["result"].get("isError", False), bilterm_by_id[3])
        self.assertIn("result", bilterm_by_id[4], bilterm_by_id[4])
        self.assertFalse(bilterm_by_id[4]["result"].get("isError", False), bilterm_by_id[4])
        self.assertIn("result", bilterm_by_id[5], bilterm_by_id[5])
        self.assertFalse(bilterm_by_id[5]["result"].get("isError", False), bilterm_by_id[5])

        import tomllib
        swarm_plan = tomllib.loads((REPO / "playbooks" / "leader-swarm-plan.toml").read_text(encoding="utf-8"))
        self.assertIn("swarm", swarm_plan)
        self.assertGreaterEqual(len(swarm_plan.get("node", [])), 4)

        # 2. Emit tracker events + check + token telemetry into an isolated .tracker/ directory
        with tempfile.TemporaryDirectory() as tmp:
            cmds = [
                [node_bin, str(track_mjs), "--root", tmp, "--init", "dboot-gate-test"],
                [node_bin, str(track_mjs), "--root", tmp, "leader", "start", "10", "host_probe ok"],
                [node_bin, str(track_mjs), "--root", tmp, "subswarm-cvm", "done", "100", "cvm_list_sandboxes ok"],
                [node_bin, str(track_mjs), "--root", tmp, "--check", "mcp-mesh", "pass", "dboot+bilterm+cvm MCP verified"],
                [node_bin, str(track_mjs), "--root", tmp, "--tokens", "leader", "1000", "200", "300", "1500", "claude-sonnet-4-6"],
                [node_bin, str(track_mjs), "--root", tmp, "leader", "done", "100", "gate complete"],
            ]
            for c in cmds:
                res = subprocess.run(c, capture_output=True, text=True, timeout=10, check=False)
                self.assertEqual(res.returncode, 0, f"{c} failed: {res.stderr}")

            tracker_dir = pathlib.Path(tmp) / ".tracker"
            self.assertTrue((tracker_dir / "events" / "leader.jsonl").is_file())
            self.assertTrue((tracker_dir / "checks" / "mcp-mesh.json").is_file())
            self.assertTrue((tracker_dir / "tokens" / "leader.json").is_file())


if __name__ == "__main__":
    unittest.main()
