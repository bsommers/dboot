# dboot Capabilities (Dark OS v2)

Canonical machine-readable manifest: [capabilities.json](capabilities.json) (`https://darkos.org/schemas/darkos-capability-v2.json`).

| ID | Category | Entrypoint |
|---|---|---|
| `CAP-DBOOT-CATALOG` | Fleet Orchestration & Seeding | `dboot-catalog update [--gh] [--json]` |
| `CAP-DBOOT-DFIND` | Introspection & Metrics | `dfind <query> [--json] [--agentic]` |
| `CAP-DBOOT-INIT` | Fleet Orchestration & Seeding | `dboot init --role <role> [--dry-run]` |
| `CAP-DBOOT-DOCTOR` | Quality Gates & Verification | `dboot doctor [--json]` |
| `CAP-DBOOT-MCP` | Autonomous Swarms & Execution | `dboot-mcp [--stdio \| --http 127.0.0.1:8795]` |
| `CAP-DBOOT-HTTPD` | Autonomous Swarms & Execution | `dboot-httpd --bind 127.0.0.1:8795` |
| `CAP-DBOOT-SWARM-PLAYBOOK` | Autonomous Swarms & Execution | `bilterm run ~/src/dboot/playbooks/leader-2tier-swarm.toml` |
