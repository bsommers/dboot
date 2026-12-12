# Repository Coordinates (Local & GitHub)

All paths use portable `~` relative to `$HOME`. Remote coordinates span `github.com/bsommers`, `github.com/nonont1010`, and GitHub orgs `cobg`, `nonontic`, `spicyspacepotatoes`, `bilism1010`.

> **Note:** Local paths reflect the *current* disk layout (frozen until Phase 6 maintenance window).

## Core Hub & Discovery

| Name | Local Path (Current) | GitHub Remote | Role |
|---|---|---|---|
| `dboot` | `~/src/dboot` | `github.com/bsommers/dboot` | Canonical hub, planning, bootstrap, `dfind`, `dboot-mcp` |
| `build-tooling` | `~/src/tools/build-tooling` | `github.com/bsommers/build-tooling` | Host probe, target matrix, recipes, checkout locator |
| `swe-skills-2` | `~/src/swe-skills-2` | `github.com/bsommers/swe-skills-2` | Skills, `tool-registry.py`, `repo-index.py` |
| `repo-index` | `~/src/tools/repo-index` | `github.com/bsommers/repo-index` | GitHub account ↔ local checkout indexer |
| `coordinator` | `~/src/tools/coordinator` | `github.com/bsommers/coordinator` | TUI/CLI scanner for `~/src` checkpoints & hot repos |

## Swarm, Terminal & Telemetry Control Plane

| Name | Local Path (Current) | GitHub Remote | Role |
|---|---|---|---|
| `bilterm` | `~/src/ai/bilterm` | `github.com/bsommers/bilterm` | Terminal multiplexer, `--mcp`, `--http`, `:agent` mail, `:ssh-tmux` |
| `buildwatch` | `~/src/tools/buildwatch` | `github.com/bsommers/buildwatch` | Agentless SSH fleet monitor, VM control, `flock` dispatch, `serve` |
| `gantt-swarm-tracker` | `~/src/gantt-swarm-tracker` | `github.com/bsommers/gantt-swarm-tracker` | Live Gantt SSE dashboard, token/cost analytics, replay |
| `swarm-tracker` | `~/src/ai/agents/swarm-tracker` | `github.com/bsommers/swarm-tracker` | Lightweight Node 18+ swarm event protocol + SSE dashboard |
| `build-tracker` | `~/src/tools/build-tracker` | `github.com/bsommers/build-tracker` | Stdlib Python build Gantt tracker |
| `forge` | `~/src/tools/forge` | `github.com/bsommers/forge` | OpenAPI → hardened FastMCP 4.x server generator |

## Sandboxes, VMs & Local CI

| Name | Local Path (Current) | GitHub Remote | Role |
|---|---|---|---|
| `cvm` | `~/src/ai/projects/cvm` | `github.com/bsommers/cvm` | 13-backend agent sandbox, `cvm mesh`, `cvm serve-mcp`, `cvm daemon` |
| `win-devvm` | `~/src/infra/win-devvm` | `github.com/bsommers/win-devvm` | Windows 11 (KVM/Parallels) & FreeBSD/OpenBSD QEMU dev VMs |
| `gha-vm-runners` | `~/src/gha-vm-runners` | `github.com/bsommers/gha-vm-runners` | Disposable KVM GitHub Actions self-hosted runners |
| `prov-vms` | `~/src/infra/prov-vms` | `github.com/bsommers/prov-vms` | VM provisioning helpers (`prov-vm`) |

## Dark OS & Cross-Org Discovery

| Scope | Local Path (Current) | GitHub Remote | Role |
|---|---|---|---|
| Dark OS specs/CLI | `~/src/grok/factory_instructions` / `~/src/grok/central_skills` | `github.com/bsommers/...` | Dark OS architecture standards, `darkos_discover.py`, capability schemas |
| `nonont1010` repos | `~/src/...` (indexed by `repo-index`) | `github.com/nonont1010/*` | Secondary account repos (indexed in Phase 1) |
| Orgs (`cobg`, `nonontic`, `spicyspacepotatoes`, `bilism1010`) | `~/src/...` (indexed by `repo-index`) | `github.com/{cobg,nonontic,spicyspacepotatoes,bilism1010}/*` | Org repos included in unified `dboot` catalog (Phase 1) |
