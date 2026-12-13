"""MCP & HTTP mesh manifest and user service template helpers."""

from __future__ import annotations

import json
import os
import pathlib
from typing import Any


def repo_root() -> pathlib.Path:
    """Return the dboot repository root."""
    return pathlib.Path(__file__).resolve().parents[2]


def mesh_config_path() -> pathlib.Path:
    """Return the active user mcp-mesh.json path."""
    env = os.environ.get("DBOOT_MESH_CONFIG")
    if env:
        return pathlib.Path(os.path.expanduser(env))
    return pathlib.Path.home() / ".config" / "dboot" / "mcp-mesh.json"


def load_mesh_template() -> dict[str, Any]:
    """Load templates/mcp-mesh.example.json from the repo."""
    tpl = repo_root() / "templates" / "mcp-mesh.example.json"
    return json.loads(tpl.read_text(encoding="utf-8"))


def expand_tilde_value(val: Any, home: str) -> Any:
    """Recursively expand leading `~/` strings to an explicit home path."""
    if isinstance(val, str):
        if val == "~":
            return home
        if val.startswith("~/"):
            return f"{home}/{val[2:]}"
        return val
    if isinstance(val, list):
        return [expand_tilde_value(item, home) for item in val]
    if isinstance(val, dict):
        return {k: expand_tilde_value(v, home) for k, v in val.items()}
    return val


def load_mesh_config(expand_home: bool = False) -> dict[str, Any]:
    """Load ~/.config/dboot/mcp-mesh.json or fall back to repo template."""
    path = mesh_config_path()
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else load_mesh_template()
    if expand_home:
        return expand_tilde_value(data, str(pathlib.Path.home()))
    return data


def write_mesh_config(out_path: pathlib.Path | None = None, *, expand_home: bool = False) -> pathlib.Path:
    """Materialize mcp-mesh.json idempotently."""
    target = out_path or mesh_config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    data = load_mesh_template()
    if expand_home:
        data = expand_tilde_value(data, str(pathlib.Path.home()))
    target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return target


def render_service_templates(
    out_dir: pathlib.Path,
    *,
    platform_kind: str = "all",
    home_dir: str | None = None,
) -> list[pathlib.Path]:
    """Render systemd --user and/or launchd service templates into out_dir."""
    home = home_dir or str(pathlib.Path.home())
    src_root = os.environ.get("DBOOT_SRC_ROOT") or f"{home}/src"
    tpl_root = repo_root() / "templates"
    written: list[pathlib.Path] = []

    kinds = ["systemd", "launchd"] if platform_kind == "all" else [platform_kind]
    for kind in kinds:
        src_dir = tpl_root / kind
        if not src_dir.is_dir():
            continue
        dest_dir = out_dir / kind
        dest_dir.mkdir(parents=True, exist_ok=True)
        for tpl in sorted(src_dir.iterdir()):
            if not tpl.is_file():
                continue
            text = tpl.read_text(encoding="utf-8")
            rendered = text.replace("__HOME__", home).replace("__SRC_ROOT__", src_root)
            out_file = dest_dir / tpl.name
            out_file.write_text(rendered, encoding="utf-8")
            written.append(out_file)
    return written


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `dboot mesh`."""
    import sys
    args = list(sys.argv[1:] if argv is None else argv)
    action = args[0] if args else "status"
    if action == "init":
        out = write_mesh_config(expand_home="--expand" in args[1:])
        print(f"wrote: {out}")
        return 0
    if action == "status":
        print(
            json.dumps(
                {
                    "config_path": str(mesh_config_path()),
                    "exists": mesh_config_path().is_file(),
                    "mesh": load_mesh_config(),
                },
                indent=2,
            )
        )
        return 0
    if action == "render-services":
        out_dir = pathlib.Path(os.path.expanduser(args[1])) if len(args) > 1 else pathlib.Path.home() / ".config" / "dboot" / "services"
        kind = args[2] if len(args) > 2 else "all"
        for p in render_service_templates(out_dir, platform_kind=kind):
            print(f"rendered: {p}")
        return 0
    print(f"dboot mesh: unknown action {action}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

