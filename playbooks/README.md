# dboot Leader Swarm-of-Swarms Playbooks

Declarative `bilterm` playbooks and `:swarm load` DAG plans for Tier 0 leader orchestration across `cvm` meshes, `buildwatch` SSH/flock fleets, and `gantt-swarm-tracker` telemetry.

## Files
- `leader-2tier-swarm.toml` — Headless-verifiable 2-tier `bilterm` playbook (`:groupview` tree + `:agent name|send|broadcast` across `leader`, `subswarm-cvm`, `subswarm-buildwatch`, and `tracker-rollup`).
- `leader-2tier-live.toml` — Live PTY playbook executing `dboot doctor --json`, `cvm mesh` checks, `buildwatch` fleet status, and `gantt-track` `.tracker/` event emission across split panes.
- `leader-swarm-plan.toml` — `:swarm load` DAG plan (`[swarm]` + `[[node]]`) coordinating probe, `cvm` sandbox verification, `buildwatch` verification, and tracker rollup.
- `remote-builder-fleet.toml` — Remote builder fleet topology using `:remote add` / `:ssh-tmux` (configure host profiles in `~/.config/bilterm/config.toml`; zero private hostnames committed).

## Usage

```bash
# Run headless playbook verification via bilterm
bilterm run ~/src/dboot/playbooks/leader-2tier-swarm.toml

# Or drive a running bilterm daemon (--host-ptys)
bilterm --daemon --name main --host-ptys --attach --http 127.0.0.1:8088
bilterm run ~/src/dboot/playbooks/leader-2tier-live.toml

# Load DAG plan inside bilterm
:swarm load ~/src/dboot/playbooks/leader-swarm-plan.toml
```
