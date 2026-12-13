"""Catalog search, dfind bridge, and bootstrap plan/status helpers."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
from typing import Any


def repo_root() -> pathlib.Path:
    """Return the dboot repository root."""
    return pathlib.Path(__file__).resolve().parents[2]


def catalog_path() -> pathlib.Path:
    """Resolve the active catalog JSON path."""
    env = os.environ.get("DBOOT_CATALOG_PATH") or os.environ.get("DFIND_CATALOG")
    if env:
        return pathlib.Path(os.path.expanduser(env))
    default = pathlib.Path.home() / ".local" / "share" / "dboot" / "catalog.json"
    if default.is_file():
        return default
    src_root = pathlib.Path(os.path.expanduser(os.environ.get("DBOOT_SRC_ROOT", "~/src")))
    return src_root / "swe-skills-2" / "docs" / "tool-registry.seed.json"


def _load_catalog_records() -> tuple[pathlib.Path, list[dict[str, Any]]]:
    path = catalog_path()
    if not path.is_file():
        return path, []
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and isinstance(data.get("repos"), list):
        return path, data["repos"]
    if isinstance(data, dict) and isinstance(data.get("tools"), list):
        return path, data["tools"]
    if isinstance(data, list):
        return path, data
    return path, []


def _score_record(rec: dict[str, Any], terms: list[str]) -> tuple[float, list[str]]:
    if not terms:
        return 1.0, ["all"]
    score = 0.0
    matched: list[str] = []
    name = str(rec.get("name", "")).lower()
    summary = str(rec.get("summary", "")).lower()
    category = str(rec.get("category", "")).lower()
    caps = " ".join(str(x).lower() for x in rec.get("capabilities", []))
    tags = " ".join(str(x).lower() for x in rec.get("tags", []))
    phases = " ".join(str(x).lower() for x in rec.get("lifecycle_phases", []))
    for t in terms:
        if t == name:
            score += 10.0
            matched.append("name:exact")
        elif t in name:
            score += 6.0
            matched.append("name")
        if t in caps:
            score += 4.0
            matched.append("capabilities")
        if t in tags:
            score += 3.0
            matched.append("tags")
        if t in summary:
            score += 2.0
            matched.append("summary")
        if t in category or t in phases:
            score += 1.5
            matched.append("category")
    return score, sorted(set(matched))


def catalog_search(
    query: str = "",
    *,
    cap: str | None = None,
    phase: str | None = None,
    owner: str | None = None,
    top: int = 10,
) -> dict[str, Any]:
    """Deterministically search the unified dboot catalog."""
    path, records = _load_catalog_records()
    filtered: list[dict[str, Any]] = []
    for rec in records:
        if owner and str(rec.get("owner", "")).lower() != owner.lower():
            continue
        if cap:
            caps = [str(c).lower() for c in rec.get("capabilities", [])]
            if not any(cap.lower() in c for c in caps):
                continue
        if phase:
            phases = [str(p).lower() for p in rec.get("lifecycle_phases", [])]
            if not any(phase.lower() in p for p in phases):
                continue
        filtered.append(rec)

    terms = [t.lower() for t in query.split() if t.strip()]
    scored: list[tuple[float, dict[str, Any], list[str]]] = []
    for rec in filtered:
        s, fields = _score_record(rec, terms)
        if s > 0:
            scored.append((s, rec, fields))
    scored.sort(key=lambda item: (-item[0], str(item[1].get("name", ""))))

    matches = []
    for s, rec, fields in scored[: max(1, top)]:
        entry = dict(rec)
        entry["score"] = s
        entry["matched_fields"] = fields
        matches.append(entry)

    return {
        "query": query,
        "catalog_path": str(path),
        "total_catalog": len(records),
        "filtered_count": len(filtered),
        "matches": matches,
    }


def catalog_where(name: str) -> dict[str, Any]:
    """Resolve a tool/repo location via `build-tooling where` and catalog lookup."""
    matches = catalog_search(name, top=5)["matches"]
    exact = [m for m in matches if str(m.get("name", "")).lower() == name.lower()]
    bt_path = None
    bt_bin = shutil.which("build-tooling")
    if bt_bin:
        proc = subprocess.run(
            [bt_bin, "where", name],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            bt_path = proc.stdout.strip().splitlines()[0]
    return {
        "name": name,
        "build_tooling_path": bt_path,
        "catalog_match": exact[0] if exact else (matches[0] if matches else None),
    }


def run_dfind(
    query: str,
    *,
    cap: str | None = None,
    phase: str | None = None,
    owner: str | None = None,
    agentic: bool = False,
    provider: str = "auto",
    top: int = 10,
) -> dict[str, Any]:
    """Run `dfind --json` if installed, falling back to `catalog_search`."""
    dfind_bin = shutil.which("dfind")
    if not dfind_bin:
        res = catalog_search(query, cap=cap, phase=phase, owner=owner, top=top)
        res["mode"] = "deterministic"
        res["warning"] = "dfind binary not in PATH; used in-process catalog_search"
        return res

    cmd = [dfind_bin, query, "--json", "--top", str(top)]
    if cap:
        cmd.extend(["--cap", cap])
    if phase:
        cmd.extend(["--phase", phase])
    if owner:
        cmd.extend(["--owner", owner])
    if agentic:
        cmd.extend(["--agentic", "--provider", provider])
    else:
        cmd.append("--no-agentic")

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
    if proc.returncode == 0 and proc.stdout.strip():
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError:
            pass
    return {
        "ok": False,
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def bootstrap_status() -> dict[str, Any]:
    """Return `dboot doctor --json` output."""
    dboot_bin = shutil.which("dboot") or str(repo_root() / "bin" / "dboot")
    proc = subprocess.run(
        [dboot_bin, "doctor", "--json"],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    if proc.stdout.strip():
        try:
            data = json.loads(proc.stdout)
            data["ok"] = proc.returncode == 0
            return data
        except json.JSONDecodeError:
            pass
    return {
        "ok": False,
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def bootstrap_plan(role: str, src_root: str | None = None) -> dict[str, Any]:
    """Return role manifest and dry-run `dboot init` plan without mutating disk."""
    manifest_file = repo_root() / "manifests" / f"{role}.json"
    if not manifest_file.is_file():
        available = sorted(p.stem for p in (repo_root() / "manifests").glob("*.json"))
        return {"ok": False, "error": f"unknown role: {role}", "available_roles": available}

    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    dboot_bin = shutil.which("dboot") or str(repo_root() / "bin" / "dboot")
    env = dict(os.environ)
    if src_root:
        env["DBOOT_SRC_ROOT"] = os.path.expanduser(src_root)
    proc = subprocess.run(
        [dboot_bin, "init", "--role", role, "--dry-run"],
        capture_output=True,
        text=True,
        env=env,
        timeout=20,
        check=False,
    )
    return {
        "ok": proc.returncode == 0,
        "role": role,
        "manifest": manifest,
        "dry_run_steps": [ln for ln in proc.stdout.splitlines() if ln.strip()],
        "stderr": proc.stderr.strip() if proc.stderr.strip() else None,
    }
