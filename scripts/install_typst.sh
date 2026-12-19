#!/usr/bin/env bash
# Install the static Typst binary into a persistent directory.
# Works both inside a Hermes Docker container (/opt/data/.local/bin)
# and on native Linux (~/.local/bin).
set -euo pipefail

if [ -d "/opt/data" ]; then
  INSTALL_DIR="${INSTALL_DIR:-/opt/data/.local/bin}"
else
  INSTALL_DIR="${INSTALL_DIR:-$HOME/.local/bin}"
fi

ARCH="$(uname -m)"
case "$ARCH" in
  x86_64|amd64)
    TARGET="typst-x86_64-unknown-linux-musl.tar.xz"
    ;;
  aarch64|arm64)
    TARGET="typst-aarch64-unknown-linux-musl.tar.xz"
    ;;
  *)
    echo "Unsupported architecture: $ARCH" >&2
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
