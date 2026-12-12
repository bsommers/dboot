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

## Entrypoints (Human & Agent)

1. **Locate tooling & host capabilities:** `build-tooling probe` / `build-tooling where <name>`
2. **Query unified registry:** `swe-skills-2/scripts/tool-registry.py` & `tools/repo-index`
3. **Planned CLI & Finder:** `dboot` (bootstrap) and `dfind` (deterministic registry + switchable `claude` / `agy` / `cursor-agent` subscription fallback)
4. **Control Plane:** `bilterm` (`--mcp`, `--http`, `ctl`), `cvm` (`serve-mcp`, `mesh`), `buildwatch` (`serve`), `gantt-swarm-tracker`
