# dboot — Dark OS Build, Bootstrap & Swarm Control-Plane Hub

Single canonical entrypoint for humans and AI agents to locate tooling, bootstrap build hosts, query capabilities deterministically or agentically, and compose local HTTP/MCP servers and `bilterm` swarms-of-swarms.

> **Repo Scope:** Planning & orchestration hub only. Contains no heavy application code—references leaf repositories by portable local (`~/src/...`) and GitHub (`github.com/<owner>/<repo>`) coordinates.

## Quick Navigation

| Document | Purpose |
|---|---|
| [planning/MASTER_PLAN.md](planning/MASTER_PLAN.md) | 6-phase implementation plan with parallel execution waves |
| [planning/ARCHITECTURE.md](planning/ARCHITECTURE.md) | Composable architecture: Registry, Bootstrap, `dfind`, MCP/HTTP, Swarms |
| [planning/REPO_COORDINATES.md](planning/REPO_COORDINATES.md) | Cross-org catalog (`bsommers`, `nonont1010`, `cobg`, `nonontic`, `spicyspacepotatoes`, `bilism1010`) |
| [planning/REORG_MAINTENANCE_PLAN.md](planning/REORG_MAINTENANCE_PLAN.md) | Deferred `~/src` directory cleanup for maintenance window (do not move dirs while agent sessions are active) |
| [playbooks/README.md](playbooks/README.md) | Leader 2-tier `bilterm` + `cvm` + `buildwatch` + `gantt-swarm-tracker` playbooks |
| [docs/CAPABILITIES.md](docs/CAPABILITIES.md) | Dark OS v2 capability manifest ([docs/capabilities.json](docs/capabilities.json)) |

## Entrypoints (Human & Agent)

1. **Install CLI wrappers:** `./install.sh` (links `dboot`, `dboot-mcp`, `dboot-httpd` into `~/.local/bin`)
2. **Bootstrap & verify host:** `dboot init --role leader|linux-builder|mac-builder|minimal-agent` and `dboot doctor [--json]`
3. **Catalog & deterministic/agentic finder:** `dboot-catalog update [--gh]` and `dfind "<query>" [--json] [--agentic]`
4. **Composable MCP & loopback HTTP hub:** `dboot-mcp [--stdio | --http 127.0.0.1:8795]`, `dboot-httpd`, `dboot mesh init|status|render-services`
5. **Swarm-of-swarms control plane:** `bilterm run ~/src/dboot/playbooks/leader-2tier-swarm.toml`, `cvm serve-mcp`, `buildwatch serve`, `gantt-swarm-tracker`
