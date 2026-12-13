#!/usr/bin/env bash
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "$REPO/bin/dboot" "$REPO/bin/dboot-mcp" "$REPO/bin/dboot-httpd"
mkdir -p "$HOME/.local/bin"
for bin in dboot dboot-mcp dboot-httpd; do
  ln -sfn "$REPO/bin/$bin" "$HOME/.local/bin/$bin"
  echo "installed: $HOME/.local/bin/$bin -> $REPO/bin/$bin"
done
case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) echo "note: add $HOME/.local/bin to PATH" ;;
esac
