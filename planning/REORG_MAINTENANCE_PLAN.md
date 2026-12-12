# Maintenance-Window `~/src` Directory Reorganization Plan

> **DO NOT EXECUTE TODAY.** 30–50 active agent sessions hold open working directories and symlinks under `~/src`. Run this only during the scheduled maintenance window after draining sessions.

## Current Drift Problems

- Tooling is split across `~/src/tools/`, `~/src/ai/`, `~/src/infra/`, `~/src/gha-vm-runners/`, and `~/src/gantt-swarm-tracker/` without a consistent taxonomy.
- `build-tooling` `CHECKOUTS` expects `tools/win-devvm`, `tools/bilterm`, `infra/gha-vm-runners`, `tools/swarm-tracker`, whereas actual checkouts on Linux sit at `infra/win-devvm`, `ai/bilterm`, `gha-vm-runners`, `ai/agents/swarm-tracker`.
- Multiple historical copies exist (`tools/gantt-swarm-tracker` vs `gantt-swarm-tracker`, `ai/agents/swarm-tracker` vs `tools/swarm-tracker`).

## Proposed Target Layout (for Maintenance Window)

```text
~/src/
├── dboot/                      # Canonical hub (bootstrap, registry, dfind, playbooks)
├── core/                       # Core control plane & build infrastructure
│   ├── bilterm/
│   ├── build-tooling/
│   ├── buildwatch/
│   ├── cvm/
│   ├── gha-vm-runners/
│   ├── win-devvm/
│   └── gantt-swarm-tracker/
├── tools/                      # Supporting dev & MCP tools
│   ├── coordinator/
│   ├── forge/
│   ├── repo-index/
│   ├── build-tracker/
│   └── nexus/
├── skills/                     # Agent skills & standards
│   └── swe-skills-2/
└── orgs/                       # Optional grouping for org-owned repos (cobg, nonontic, etc.)
```

## Safe Migration Procedure (Tomorrow)

1. **Pre-flight:**
   - Verify 0 active `claude`, `agy`, `cursor`, `bilterm`, or `cvm` sessions writing to `~/src`.
   - Snapshot git status across `~/src` (`coordinator scan --full` + check for uncommitted changes/stashes).
2. **Move + Symlink Bridge:**
   - Move each repo to its target location.
   - Leave a temporary symlink at the old path (e.g., `~/src/ai/bilterm -> ~/src/core/bilterm`) for 7 days so any `~/.local/bin` venvs or lingering scripts keep resolving.
3. **Re-index & Re-link:**
   - Re-run `install.sh` for `build-tooling`, `swe-skills-2`, `coordinator`, and `dboot init --role leader`.
   - Run `repo-index` + `tool-registry.py update` + `dboot doctor`.
4. **Cleanup:**
   - Remove temporary symlinks after verifying all `build-tooling where <name>` and `dfind` checks pass.
