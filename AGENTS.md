# dboot Agent Instructions

- **Canonical Hub:** `~/src/dboot` (`github.com/bsommers/dboot`).
- **Planning Directory:** Read `planning/MASTER_PLAN.md`, `planning/ARCHITECTURE.md`, and `planning/REPO_COORDINATES.md` before proposing new tools or scripts.
- **Zero Hardcoded Paths / Credentials:** Never commit machine-specific usernames, `/home/<user>` paths, tokens, or private host inventories. Use `~/src/...` or `$HOME` and `github.com/<owner>/<repo>`.
- **Active Session Safety:** Do **not** move or rename existing `~/src/*` directories outside a scheduled maintenance window (see `planning/REORG_MAINTENANCE_PLAN.md`).
- **Parallelism:** Execute independent phase tasks concurrently across separate repos/worktrees; serialize only true schema/contract dependencies.
