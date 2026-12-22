#!/usr/bin/env bash
# Install the static Typst binary into a persistent directory.
# Works inside a Hermes Docker container (/opt/data/.local/bin),
# on native Linux/WSL2 (~/.local/bin), and on macOS (Apple Silicon & Intel).
set -euo pipefail

FORCE="${1:-}"

if [ -d "/opt/data" ]; then
  INSTALL_DIR="${INSTALL_DIR:-/opt/data/.local/bin}"
else
  INSTALL_DIR="${INSTALL_DIR:-$HOME/.local/bin}"
fi

# Skip download on local installs if Typst is already available (unless --force)
if [ "$FORCE" != "--force" ]; then
  if [ -x "$INSTALL_DIR/typst" ]; then
    echo "Already installed: $("$INSTALL_DIR/typst" --version) ($INSTALL_DIR/typst)"
    exit 0
  fi
  if [ ! -d "/opt/data" ] && command -v typst >/dev/null 2>&1; then
    echo "Using existing Typst in PATH: $(typst --version) ($(command -v typst))"
    exit 0
  fi
fi

OS="$(uname -s)"
ARCH="$(uname -m)"

case "${OS}:${ARCH}" in
  Linux:x86_64|Linux:amd64)
    TARGET="typst-x86_64-unknown-linux-musl.tar.xz"
    ;;
  Linux:aarch64|Linux:arm64)
    TARGET="typst-aarch64-unknown-linux-musl.tar.xz"
    ;;
  Darwin:arm64|Darwin:aarch64)
    TARGET="typst-aarch64-apple-darwin.tar.xz"
    ;;
  Darwin:x86_64)
    TARGET="typst-x86_64-apple-darwin.tar.xz"
    ;;
  *)
    echo "Unsupported OS/architecture: ${OS}/${ARCH}" >&2
    echo "Install Typst manually (e.g. 'brew install typst', 'scoop install typst', or 'cargo install typst-cli')." >&2
    exit 1
    ;;
esac

URL="https://github.com/typst/typst/releases/latest/download/${TARGET}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "Downloading ${URL}..."
mkdir -p "$INSTALL_DIR"
curl -fL "$URL" -o "$TMP/$TARGET"
tar -xf "$TMP/$TARGET" -C "$TMP"
mv "$TMP"/typst-*/typst "$INSTALL_DIR/typst"
chmod +x "$INSTALL_DIR/typst"

# Preserve container UID ownership when run as root inside Docker
if id hermes >/dev/null 2>&1 && [ "$(id -u)" -eq 0 ]; then
  chown -R hermes:hermes "$INSTALL_DIR"
fi

echo "Installed: $("$INSTALL_DIR/typst" --version)"
