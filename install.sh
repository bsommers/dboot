#!/usr/bin/env bash
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
chmod +x "$REPO/bin/dboot"
mkdir -p "$HOME/.local/bin"
ln -sfn "$REPO/bin/dboot" "$HOME/.local/bin/dboot"
echo "installed: $HOME/.local/bin/dboot -> $REPO/bin/dboot"
case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) echo "note: add $HOME/.local/bin to PATH" ;;
esac
