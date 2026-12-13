#!/usr/bin/env bash
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DBOOT="${DBOOT_BIN:-$REPO/bin/dboot}"

fail() { echo "FAIL: $*" >&2; exit 1; }

# 1. Validate manifests against bootstrap-manifest.schema.json requirements
python3 - "$REPO" <<'PY'
import json, pathlib, sys
repo = pathlib.Path(sys.argv[1])
schema = json.loads((repo / "schemas" / "bootstrap-manifest.schema.json").read_text())
roles = ["leader", "linux-builder", "mac-builder", "minimal-agent"]
for role in roles:
    p = repo / "manifests" / f"{role}.json"
    assert p.is_file(), f"missing manifest: {p}"
    data = json.loads(p.read_text())
    for k in schema["required"]:
        assert k in data, f"{p}: missing {k}"
    assert data["role"] == role, f"{p}: role mismatch {data['role']}"
    for item in data["required_repos"]:
        for rk in ("name", "remote", "default_relpath"):
            assert rk in item and isinstance(item[rk], str) and item[rk], f"{p}: bad repo {item}"
    assert all(isinstance(b, str) and b for b in data["binaries"]), f"{p}: bad binaries"
print("manifests: ok (4/4)")
PY

# 2. Check line budget (<200 lines) and no hardcoded user paths
lines="$(wc -l < "$DBOOT")"
[ "$lines" -lt 200 ] || fail "bin/dboot has $lines lines (must be <200)"
! grep -rnE --exclude-dir=__pycache__ '/home/[a-zA-Z0-9_.-]+' "$REPO/bin" "$REPO/manifests" "$REPO/install.sh" "$REPO/tests" "$REPO/src" "$REPO/templates" "$REPO/playbooks" "$REPO/docs" "$REPO/schemas" >/dev/null 2>&1 \
  || fail "hardcoded /home/<user> path found"

# 3. Test dboot init --dry-run on all 4 roles against an empty temp SRC_ROOT
tmp_src="$(mktemp -d)"
trap 'rm -rf "$tmp_src"' EXIT

for role in leader linux-builder mac-builder minimal-agent; do
  out="$(DBOOT_SRC_ROOT="$tmp_src" "$DBOOT" init --role "$role" --dry-run)"
  echo "$out" | grep -q "dboot init: role=$role" || fail "$role dry-run missing header"
  echo "$out" | grep -q "\[dry-run\] git clone" || fail "$role dry-run missing clone step"
  [ -z "$(ls -A "$tmp_src")" ] || fail "$role --dry-run mutated $tmp_src"
done
echo "dry-run init: ok (4/4)"

# 4. Test dboot doctor (text and --json)
doc_txt="$("$DBOOT" doctor)"
echo "$doc_txt" | grep -q "^PATH:" || fail "doctor missing PATH line"
echo "$doc_txt" | grep -q "^tool git:" || fail "doctor missing git check"

doc_json="$("$DBOOT" doctor --json)"
python3 - "$doc_json" <<'PY'
import json, sys
d = json.loads(sys.argv[1])
assert "path_local_bin" in d and "ok" in d["path_local_bin"]
for t in ("gh", "git", "python3", "build-tooling", "dfind", "dboot-catalog"):
    assert t in d["tools"], f"missing tool {t}"
assert "probe" in d and "ok" in d["probe"]
PY
echo "doctor: ok"

# 5. Test dboot probe / where delegation if build-tooling is available
if command -v build-tooling >/dev/null 2>&1; then
  "$DBOOT" where build-tooling >/dev/null || fail "dboot where build-tooling failed"
  "$DBOOT" probe >/dev/null || fail "dboot probe failed"
  echo "probe/where delegation: ok"
fi

echo "ALL TESTS PASSED"
