"""Dark OS Capability Manifest v2 generator and validator for dboot."""

from __future__ import annotations

import hashlib
import json
import pathlib
from typing import Any


SCHEMA_V2_URI = "https://darkos.org/schemas/darkos-capability-v2.json"


def compute_manifest_sha256(manifest: dict[str, Any]) -> str:
    """Compute canonical SHA-256 digest matching Dark OS CapabilityManifestV2."""
    d = dict(manifest)
    d["manifest_sha256"] = ""
    d["last_reconciled"] = ""
    canonical = json.dumps(d, sort_keys=True, indent=2)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_dboot_capabilities(last_reconciled: str = "2026-12-13T00:00:00Z") -> dict[str, Any]:
    """Construct dboot's Dark OS v2 capability manifest."""
    capabilities = [
        {
            "id": "CAP-DBOOT-CATALOG",
            "name": "Unified Multi-Org Repository Catalog",
            "category": "Fleet Orchestration & Seeding",
            "status": "OPERATIONAL",
            "description": "Indexes local ~/src checkouts, swe-skills-2 seed registry, and multi-org GitHub repos into ~/.local/share/dboot/catalog.json.",
            "entrypoints": {
                "cli": "dboot-catalog update [--gh] [--json]",
                "python": "repo_index.dboot_catalog",
            },
            "verification": {"test_command": "bash ~/src/tools/repo-index/scripts/verify.sh"},
            "dependencies": [],
            "tags": ["catalog", "registry", "repo-index", "dboot"],
        },
        {
            "id": "CAP-DBOOT-DFIND",
            "name": "Deterministic-First Agentic Repository Finder",
            "category": "Introspection & Metrics",
            "status": "OPERATIONAL",
            "description": "Resolves capability and repo queries deterministically over catalog.json in <100ms with switchable claude/agy/cursor fallback.",
            "entrypoints": {
                "cli": "dfind <query> [--json] [--agentic] [--provider auto|claude|agy|cursor]",
                "python": "dfind.cli",
            },
            "verification": {"test_command": "python3 -m unittest discover -s ~/src/tools/dfind/tests"},
            "dependencies": ["CAP-DBOOT-CATALOG"],
            "tags": ["dfind", "discovery", "search", "agentic"],
        },
        {
            "id": "CAP-DBOOT-INIT",
            "name": "Role-Based Idempotent Host Bootstrapper",
            "category": "Fleet Orchestration & Seeding",
            "status": "OPERATIONAL",
            "description": "Bootstraps leader, linux-builder, mac-builder, and minimal-agent nodes from declarative role manifests.",
            "entrypoints": {
                "cli": "dboot init --role <leader|linux-builder|mac-builder|minimal-agent> [--dry-run]",
            },
            "verification": {"test_command": "bash tests/test_dboot.sh"},
            "dependencies": [],
            "tags": ["bootstrap", "roles", "init", "dboot"],
        },
        {
            "id": "CAP-DBOOT-DOCTOR",
            "name": "Host Capability & Tooling Probe",
            "category": "Quality Gates & Verification",
            "status": "OPERATIONAL",
            "description": "Audits PATH, core CLIs, and wraps build-tooling probe into structured HostProfile JSON.",
            "entrypoints": {
                "cli": "dboot doctor [--json]",
                "python": "dboot_hub.probe.run_host_probe",
            },
            "verification": {"test_command": "bash tests/test_dboot.sh"},
            "dependencies": [],
            "tags": ["doctor", "probe", "host-profile"],
        },
        {
            "id": "CAP-DBOOT-MCP",
            "name": "Composable dboot MCP Hub Server",
            "category": "Autonomous Swarms & Execution",
            "status": "OPERATIONAL",
            "description": "Exposes catalog_search, catalog_where, dfind, host_probe, bootstrap_status, and bootstrap_plan over stdio and loopback Streamable HTTP.",
            "entrypoints": {
                "cli": "dboot-mcp [--stdio | --http 127.0.0.1:8795]",
                "python": "dboot_hub.mcp_server.handle_jsonrpc",
            },
            "verification": {"test_command": "python3 -m unittest discover -s tests"},
            "dependencies": ["CAP-DBOOT-CATALOG", "CAP-DBOOT-DFIND", "CAP-DBOOT-DOCTOR"],
            "tags": ["mcp", "json-rpc", "hub", "composable"],
        },
        {
            "id": "CAP-DBOOT-HTTPD",
            "name": "Loopback REST & MCP Mesh Control Server",
            "category": "Autonomous Swarms & Execution",
            "status": "OPERATIONAL",
            "description": "Loopback-only HTTP REST + Streamable /mcp hub composing bilterm, cvm, buildwatch, and gantt-swarm-tracker.",
            "entrypoints": {
                "cli": "dboot-httpd --bind 127.0.0.1:8795",
                "python": "dboot_hub.httpd.create_server",
            },
            "verification": {"test_command": "python3 -m unittest discover -s tests"},
            "dependencies": ["CAP-DBOOT-MCP"],
            "tags": ["http", "loopback", "mesh", "systemd", "launchd"],
        },
        {
            "id": "CAP-DBOOT-SWARM-PLAYBOOK",
            "name": "Leader 2-Tier Swarm-of-Swarms Playbooks",
            "category": "Autonomous Swarms & Execution",
            "status": "OPERATIONAL",
            "description": "Declarative bilterm TOML playbooks and :swarm load DAG plans coordinating cvm meshes, buildwatch fleets, and gantt-swarm-tracker telemetry.",
            "entrypoints": {
                "cli": "bilterm run ~/src/dboot/playbooks/leader-2tier-swarm.toml",
            },
            "verification": {"test_command": "python3 -m unittest tests/test_phase4_5_gates.py"},
            "dependencies": ["CAP-DBOOT-MCP", "CAP-DBOOT-HTTPD"],
            "tags": ["bilterm", "cvm", "buildwatch", "gantt-swarm-tracker", "swarm"],
        },
    ]

    categories = sorted({c["category"] for c in capabilities})
    summary = {
        "total_capabilities": len(capabilities),
        "operational": sum(1 for c in capabilities if c["status"] == "OPERATIONAL"),
        "mechanism_verified": 0,
        "beta": sum(1 for c in capabilities if c["status"] == "BETA"),
        "planned": sum(1 for c in capabilities if c["status"] == "PLANNED"),
        "categories": categories,
    }
    quick_answers = {
        "can_find_repo_by_capability": {
            "supported": True,
            "capability_id": "CAP-DBOOT-DFIND",
            "command": "dfind \"<query>\" --json",
            "details": "Deterministic search over ~/.local/share/dboot/catalog.json with optional claude/agy/cursor fallback.",
        },
        "can_probe_build_host": {
            "supported": True,
            "capability_id": "CAP-DBOOT-DOCTOR",
            "command": "dboot doctor --json",
            "details": "Verifies local control-plane tools and captures build-tooling host capabilities.",
        },
        "can_serve_composable_mcp": {
            "supported": True,
            "capability_id": "CAP-DBOOT-MCP",
            "command": "dboot-mcp --stdio",
            "details": "Exposes catalog, dfind, host_probe, and bootstrap MCP tools and composes bilterm + cvm via mcp-mesh.json.",
        },
        "can_launch_leader_swarm": {
            "supported": True,
            "capability_id": "CAP-DBOOT-SWARM-PLAYBOOK",
            "command": "bilterm run ~/src/dboot/playbooks/leader-2tier-swarm.toml",
            "details": "Coordinates 2-tier bilterm leader + sub-swarms with cvm, buildwatch, and gantt-swarm-tracker.",
        },
    }

    manifest: dict[str, Any] = {
        "$schema": SCHEMA_V2_URI,
        "repository": "bsommers/dboot",
        "stratum": 40,
        "version": "0.2.0",
        "upstream_node": "bsommers/factory_instructions",
        "last_reconciled": last_reconciled,
        "manifest_sha256": "",
        "summary": summary,
        "quick_answers": quick_answers,
        "capabilities": capabilities,
    }
    manifest["manifest_sha256"] = compute_manifest_sha256(manifest)
    return manifest


def write_capabilities_json(out_path: pathlib.Path) -> pathlib.Path:
    """Write docs/capabilities.json deterministically."""
    data = build_dboot_capabilities()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out_path
