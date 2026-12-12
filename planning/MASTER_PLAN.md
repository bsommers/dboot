# dboot Master Plan (Phased & Parallelized)

**Goal:** Unify fragmented build tooling, cross-org repo registries, host bootstrapping, deterministic+agentic discovery (`dfind`), composable local HTTP/MCP servers, and `bilterm` swarm-of-swarms orchestration under one Dark OS-aligned entrypoint (`~/src/dboot` / `github.com/bsommers/dboot`).

**Constraints:**
- Public GitHub repositories: zero credentials, zero `/home/<user>` hardcoded paths, zero private host IPs/inventories.
- Planning-only hub: heavy implementations live in their respective leaf repos (or small focused new repos) and are referenced by coordinate.
- **No directory moves today:** 30–50 active agent sessions are running. Directory reorg is isolated to Phase 6 (maintenance window).

---

## Parallel Execution DAG

```
[Phase 0: dboot Hub + Contracts]
        │
        ├──────────────────┬──────────────────┐
        ▼                  ▼                  ▼
[Phase 1: Registry   [Phase 2: dfind     [Phase 3: Bootstrap
 Convergence]         CLI (Reg + Sub)]    Scripts (Roles)]
        │                  │                  │
        └─────────┬────────┴──────────────────┘
                  ▼
       [Phase 4: Composable Local HTTP & MCP Servers]
                  │
                  ▼
       [Phase 5: Leader Swarm-of-Swarms (bilterm + cvm + Dark OS)]
                  │
                  ▼
       [Phase 6: Maintenance-Window ~/src Reorg (Tomorrow)]
```

---

## Phase 0 — Hub & Shared Contracts (Sequential Gate, ~30m)
**Owner:** Coordinator  
**Deliverables in `~/src/dboot`:**
1. Public repo `github.com/bsommers/dboot` initialized with `README.md`, `AGENTS.md`, `planning/*`.
2. Canonical JSON schema contracts (referenced by Phases 1–4):
   - `HostProfile`: `{ host, os, arch, role, toolchains[], hypervisors[], vms[], endpoints{} }`
   - `RepoCoordinate`: `{ owner, name, remote, local_relpath, category, capabilities[], entrypoints{}, mcp?, http? }`
   - `BootstrapManifest`: `{ role, required_repos[], binaries[], skills[], services[] }`

**Gate:** Schemas reviewed; zero credentials/hardcoded paths verified.

---

## Phase 1 — Unified Registry & Cross-Org Catalog (Parallel Wave A)
**Problem:** Three overlapping catalogs exist with drifted paths (`tools/build-tooling`, `swe-skills-2/scripts/tool-registry.py`, `tools/repo-index`) plus Dark OS discovery (`central_skills/scripts/darkos_discover.py`).  
**Parallel Workstreams:**
- **1A (`tools/repo-index`):** Extend multi-owner/org indexing to cover `bsommers`, `nonont1010`, and orgs `cobg`, `nonontic`, `spicyspacepotatoes`, `bilism1010` into a unified local cache (`~/.local/share/dboot/catalog.json`).
- **1B (`swe-skills-2/scripts/tool-registry.py`):** Emit `RepoCoordinate`-compatible records and export a clean capability index without machine-specific paths.
- **1C (`tools/build-tooling`):** Replace static `CHECKOUTS` assumptions with dynamic resolution (querying `~/.local/share/dboot/catalog.json` first, falling back to `$BUILD_TOOLING_ROOTS` search) and update `hosts/` snapshots.

**Gate:** Single `dboot-catalog` JSON generated deterministically across all configured orgs + local `~/src` checkouts.

---

## Phase 2 — Deterministic-First Agentic Finder CLI (`dfind`) (Parallel Wave A)
**Problem:** Humans and agents need one CLI command to find repos/tools by capability ("find a repo that does X with Y") deterministically when possible, and agentically via existing CLI subscriptions when fuzzy.  
**Parallel Workstreams:**
- **2A (Deterministic Core):** Fast local search over `catalog.json` + `tool-registry.json` + `build-tooling` (`dfind "<query>" --json`, `--owner`, `--phase`, `--cap`). Zero LLM calls when deterministic confidence threshold is met.
- **2B (Switchable Subscription Adapter):** Pluggable provider flag `--provider auto|claude|agy|cursor` invoking local subscription CLIs in non-interactive print mode:
  - `claude -p --output-format json ...`
  - `agy -p --output-format json ...`
  - `cursor-agent` (headless prompt mode)
  Passes top-K deterministic candidates + repo summaries as grounded context; never fabricates paths/remotes.
- **2C (Skill & Shell Integration):** Symlink `dfind` into `~/.local/bin` and add agent skill snippet so agents call `dfind` before inventing tools.

**Gate:** `dfind "windows build vm"` resolves deterministically in <100ms; `dfind --agentic "cross-platform swarm dashboard"` returns grounded local + GitHub coordinates via `claude` and `agy`.

---

## Phase 3 — Role-Based Idempotent Bootstrap Scripts (Parallel Wave A)
**Problem:** Setting up a new build host, leader, or worker requires manual cloning, symlinking, and skill installation.  
**Parallel Workstreams:**
- **3A (Core `dboot` Bootstrapper):** Idempotent script (`dboot init --role <role>`) supporting:
  - `leader`: `bilterm`, `cvm`, `buildwatch`, `gantt-swarm-tracker`, `coordinator`, `repo-index`, `dboot`, `dfind`
  - `linux-builder`: `cvm`, `win-devvm`, `gha-vm-runners`, `build-tooling`, `flowscope`
  - `mac-builder`: `cvm`, `win-devvm` (Parallels/QEMU), `build-tooling`, `blender-swarm-kit`
  - `minimal-agent`: `dboot`, `dfind`, `swe-skills-2`
- **3B (Verification & Self-Test):** `dboot doctor` runs `build-tooling probe`, checks `~/.local/bin` PATH, verifies `gh` auth, and validates local service ports without modifying host state.

**Gate:** Fresh container/VM test (`cvm` or Docker) runs `dboot init --role minimal-agent && dboot doctor` cleanly with exit 0.

---

## Phase 4 — Composable Local HTTP & MCP Servers (Parallel Wave B, after Phases 1–3)
**Problem:** Build hosts and the leader need uniform, machine-readable MCP and HTTP endpoints that compose rather than duplicate existing servers.  
**Parallel Workstreams:**
- **4A (`dboot-mcp` / `dboot-httpd` Thin Hub Server):** Lightweight loopback-only (`127.0.0.1`) MCP (stdio + Streamable HTTP) & REST server exposing:
  - `catalog.search` / `catalog.where` / `dfind`
  - `host.probe` (live `build-tooling probe` JSON)
  - `bootstrap.status` / `bootstrap.plan`
- **4B (Leaf Server Composition Manifest):** Standardize `~/.config/dboot/mcp-mesh.json` and `systemd --user` / `launchd` templates wiring:
  - `bilterm --mcp` & `bilterm --http` (terminal/pane/swarm control)
  - `cvm serve-mcp` & `cvm daemon` (sandbox lifecycle)
  - `buildwatch serve` (SSH fleet monitor + `flock` job dispatch)
  - `gantt-swarm-tracker` (SSE live Gantt + token/cost analytics)
  - `tools/forge` (for generating new hardened OpenAPI→MCP servers if needed)

**Gate:** Leader agent connects to `dboot-mcp`, `bilterm --mcp`, and `cvm serve-mcp` simultaneously and executes an end-to-end probe → sandbox build → tracker event flow.

---

## Phase 5 — Leader Swarm-of-Swarms Control Plane (Parallel Wave C, after Phase 4)
**Problem:** Orchestrating swarms of swarms across `bilterm` sessions, `cvm` meshes, and remote build hosts (`Monster`, `bigmac`, VMs) with Dark OS awareness.  
**Parallel Workstreams:**
- **5A (Leader Topology & `bilterm` Playbooks):** Declarative TOML playbooks in `dboot/playbooks/` launching hierarchical `bilterm` sessions (`:groupview`, `:agent send|inbox|wait`, `:ssh-tmux` to `bigmac` / VMs) where each sub-swarm runs its own `cvm mesh` or `swarm-tracker` instance and rolls up status to the leader `gantt-swarm-tracker`.
- **5B (Dark OS Integration):** Register `dboot`, `dfind`, and `dboot-mcp` as Dark OS capabilities (`darkos_discover.py` / `schemas/darkos-capability-v2.schema.json`) so Dark OS orchestrators route build/test/swarm tasks through `dboot` automatically.

**Gate:** Leader `bilterm` playbook spawns a 2-tier swarm (leader + 2 worker sub-swarms across `cvm` + `buildwatch`) with live Gantt + token telemetry.

---

## Phase 6 — Maintenance-Window `~/src` Directory Reorganization (Deferred — Tomorrow)
**Rule:** Execute **only** when active agent sessions are drained.  
See [REORG_MAINTENANCE_PLAN.md](REORG_MAINTENANCE_PLAN.md) for the exact target layout, symlink bridge strategy, and pre/post-move verification checklist.
