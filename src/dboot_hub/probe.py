"""Parse `build-tooling probe` output into a HostProfile-compatible dict."""

from __future__ import annotations

import os
import platform
import re
import shutil
import socket
import subprocess
from typing import Any


_HOST_RE = re.compile(r"^Host:\s+(\S+)\s+\(([^)]+)\)")
_KNOWN_SECTIONS = frozenset(
    {
        "toolchains",
        "containers and hypervisors",
        "virtual machines",
        "tooling checkouts",
    }
)


def parse_probe_text(text: str, role: str | None = None) -> dict[str, Any]:
    """Parse `build-tooling probe` text into a structured HostProfile dict."""
    host = socket.gethostname()
    os_name = platform.system()
    arch = platform.machine()
    toolchains: dict[str, Any] = {}
    hypervisors: list[str] = []
    vms: list[str] = []
    tool_checkouts: dict[str, str | None] = {}

    section: str | None = None
    last_kv_target: tuple[str, str] | None = None

    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            last_kv_target = None
            continue

        m = _HOST_RE.match(line.strip())
        if m:
            host = m.group(1)
            parts = m.group(2).split()
            if parts:
                os_name = parts[0]
            if len(parts) > 1:
                arch = parts[1]
            section = None
            last_kv_target = None
            continue

        if not line.startswith(" "):
            cand = line.strip().lower()
            if cand in _KNOWN_SECTIONS:
                section = cand
                last_kv_target = None
                continue
            if last_kv_target is not None:
                sec, key = last_kv_target
                if sec == "toolchains" and isinstance(toolchains.get(key), str):
                    toolchains[key] = f"{toolchains[key]} {line.strip()}".strip()
                continue
            section = cand
            last_kv_target = None
            continue

        stripped = line.strip()
        # Handle wrapped continuation lines (no leading 2-space key column or no >=2 spaces separator)
        if not line.startswith("  "):
            if last_kv_target is not None:
                sec, key = last_kv_target
                if sec == "toolchains":
                    toolchains[key] = f"{toolchains.get(key, '')} {stripped}".strip()
            continue

        kv = re.match(r"^\s{2}(\S+)\s{2,}(.*)$", line)
        if not kv:
            # Handle `  docker                 ` followed by `installed, daemon not running`
            solo = re.match(r"^\s{2}(\S+)\s*$", line)
            if solo and section == "containers and hypervisors":
                key = solo.group(1)
                if key not in hypervisors:
                    hypervisors.append(key)
                last_kv_target = (section, key)
            elif last_kv_target is not None and section == "toolchains":
                _, key = last_kv_target
                toolchains[key] = f"{toolchains.get(key, '')} {stripped}".strip()
            continue

        key, val = kv.group(1), kv.group(2).strip()
        if section == "toolchains":
            if "targets:" in val:
                ver, targets_str = val.split("targets:", 1)
                toolchains[key] = {
                    "version": ver.rstrip(", ").strip(),
                    "targets": targets_str.split(),
                }
            else:
                toolchains[key] = val
            last_kv_target = (section, key)
        elif section == "containers and hypervisors":
            if key not in hypervisors:
                hypervisors.append(key)
            last_kv_target = (section, key)
        elif section == "virtual machines":
            if val and not val.startswith("("):
                vms.extend(val.split())
            elif key and not key.startswith("("):
                vms.append(key)
            last_kv_target = None
        elif section == "tooling checkouts":
            tool_checkouts[key] = None if val.startswith("(") else val
            last_kv_target = None

    profile: dict[str, Any] = {
        "host": host,
        "os": os_name,
        "arch": arch,
        "role": role or os.environ.get("DBOOT_ROLE", "leader"),
        "toolchains": toolchains,
        "hypervisors": hypervisors,
        "vms": vms,
        "endpoints": {},
        "tooling_checkouts": tool_checkouts,
    }
    return profile


def run_host_probe(role: str | None = None, timeout: int = 15) -> dict[str, Any]:
    """Run `build-tooling probe` (if available) and return structured HostProfile JSON."""
    bt = shutil.which("build-tooling")
    if not bt:
        return {
            "ok": False,
            "error": "build-tooling not found in PATH",
            "host_profile": parse_probe_text("", role=role),
        }
    proc = subprocess.run(
        [bt, "probe"],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    profile = parse_probe_text(proc.stdout, role=role)
    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "host_profile": profile,
        "raw_lines": [ln for ln in proc.stdout.splitlines() if ln.strip()],
        "stderr": proc.stderr.strip() if proc.stderr.strip() else None,
    }
