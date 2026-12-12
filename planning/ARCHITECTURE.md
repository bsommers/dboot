# dboot Composable Architecture

## Design Principles

1. **Hub, Not Monolith:** `dboot` holds contracts, catalogs, bootstrap manifests, and thin glue. Heavy execution stays in `bilterm`, `cvm`, `buildwatch`, `win-devvm`, `gha-vm-runners`, and `gantt-swarm-tracker`.
2. **Deterministic First, Agentic Fallback:** Registry/index lookups (`catalog.json`) always run first in <100ms. Subscription CLIs (`claude`, `agy`, `cursor-agent`) are invoked only when semantic ranking or synthesis is requested.
3. **Composable Servers over Loopback / SSH:** Every node runs only the local HTTP/MCP servers appropriate for its role; the leader composes them via MCP client config and `buildwatch` SSH ControlMaster.
4. **Zero Hardcoded Paths or Secrets:** Configs resolve via `$HOME`, `~/src` (or `$DBOOT_SRC_ROOT`), and `~/.config/dboot/`. Machine-specific hostnames/IPs live only in `~/.config/dboot/` or `~/.config/buildwatch/`—never in public git.

---

## Component Stack

```
┌───────────────────────────────────────────────────────────────────────────┐
│ HUMAN / LEADER AGENT (Dark OS / Antigravity / Claude / Cursor)           │
│   CLI: dboot | dfind | bilterm | buildwatch | cvm                        │
└───────────────┬───────────────────────────────┬───────────────────────────┘
                │                               │
                ▼                               ▼
┌───────────────────────────────┐ ┌─────────────────────────────────────────┐
│ DISCOVERY & BOOTSTRAP LAYER   │ │ COMPOSABLE CONTROL-PLANE SERVICES       │
│                               │ │                                         │
│ • dboot-catalog (unified      │ │ • dboot-mcp / dboot-httpd (loopback)    │
│   repo-index + tool-registry  │ │ • bilterm --mcp / --http (swarm panes)  │
│   + build-tooling + darkos)   │ │ • cvm serve-mcp / daemon (sandboxes)    │
│ • dfind (deterministic +      │ │ • buildwatch serve (SSH fleet + flock)  │
│   claude/agy/cursor fallback) │ │ • gantt-swarm-tracker (SSE + tokens)    │
│ • dboot init --role <role>    │ │ • forge (OpenAPI -> MCP 5-gate builder) │
└───────────────┬───────────────┘ └─────────────────────┬───────────────────┘
                │                                       │
                └───────────────────┬───────────────────┘
                                    ▼
┌───────────────────────────────────────────────────────────────────────────┐
│ EXECUTION SUBSTRATES (Local & Remote Hosts)                               │
│                                                                           │
│ • cvm (13 backends: KVM, Firecracker, Docker, Podman, Seatbelt, Tart)    │
│ • win-devvm (Windows 11 KVM/Parallels + FreeBSD/OpenBSD QEMU)             │
│ • gha-vm-runners (disposable Ubuntu KVM GitHub Actions runners)           │
│ • Remote hosts over SSH/tmux (e.g., Linux x64 <-> macOS arm64)            │
└───────────────────────────────────────────────────────────────────────────┘
```

---

## Swarm-of-Swarms Topology (Leader Pattern)

- **Tier 0 (Leader Host):** Runs `bilterm` daemon + `gantt-swarm-tracker` + `buildwatch serve` + `dboot-mcp`.
- **Tier 1 (Domain Sub-Swarms):** Each sub-swarm is a `bilterm` session/group (`:groupview`) or `cvm mesh` namespace owning one workstream (e.g., `build-win`, `build-mac`, `test-bsd`, `mcp-servers`).
- **Tier 2 (Worker Agents):** Individual `claude`, `agy`, or `cursor-agent` instances inside `cvm` sandboxes or `bilterm` composite panes, communicating via `bilterm :agent send|inbox|wait` and emitting progress to `.tracker/`.
- **Rollup:** `buildwatch` monitors host health, VMs, `flock` build locks, and remote `tmux`/agent processes without installing agents on target hosts.
