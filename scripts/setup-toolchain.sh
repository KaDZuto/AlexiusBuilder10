#!/usr/bin/env bash
# Download the Linux iOS toolchain and the iOS 10.3 SDK used by AlexiusBuilder10.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLCHAIN_TAG="${TOOLCHAIN_TAG:-test-210562a}"
TOOLCHAIN_DIR="$ROOT/toolchain/linux/iphone"
SDK_REPO="$ROOT/sdks/theos-sdks"
SDK_DIR="$SDK_REPO/iPhoneOS10.3.sdk"

log() { printf '\n==> %s\n' "$*"; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

for cmd in curl tar git xz python3; do
    command -v "$cmd" >/dev/null 2>&1 || die "missing dependency: $cmd"
done

python3 - <<'PY' || die "Python 3.11+ is required"
import sys
raise SystemExit(0 if sys.version_info >= (3, 11) else 1)
PY

case "$(uname -m)" in
    x86_64|amd64)  TOOLCHAIN_ARCH=x86_64 ;;
    aarch64|arm64) TOOLCHAIN_ARCH=aarch64 ;;
    *) die "unsupported host architecture: $(uname -m)" ;;
esac

if [ -x "$TOOLCHAIN_DIR/bin/clang" ] && "$TOOLCHAIN_DIR/bin/clang" --version >/dev/null 2>&1; then
    log "Toolchain already installed: $TOOLCHAIN_DIR"
else
    URL="https://github.com/L1ghtmann/llvm-project/releases/download/${TOOLCHAIN_TAG}/iOSToolchain-${TOOLCHAIN_ARCH}.tar.xz"
    TMP_DIR="$(mktemp -d "$ROOT/.toolchain-download.XXXXXX")"
    trap 'rm -rf "$TMP_DIR"' EXIT

    log "Downloading toolchain (${TOOLCHAIN_ARCH}, ${TOOLCHAIN_TAG})"
    curl -fL --retry 3 --retry-delay 2 -o "$TMP_DIR/toolchain.tar.xz" "$URL"

    log "Extracting toolchain"
    tar -xJf "$TMP_DIR/toolchain.tar.xz" -C "$TMP_DIR"

    rm -rf "$ROOT/toolchain"
    mkdir -p "$ROOT/toolchain"
    mv "$TMP_DIR/linux" "$ROOT/toolchain/linux"
    rm -rf "$TMP_DIR"
    trap - EXIT
fi

[ -x "$TOOLCHAIN_DIR/bin/clang" ] || die "clang was not installed correctly"
[ -x "$TOOLCHAIN_DIR/bin/ldid" ]  || die "ldid was not installed correctly"

if [ -d "$SDK_DIR/System/Library/Frameworks/UIKit.framework" ]; then
    log "SDK already installed: $SDK_DIR"
else
    if [ ! -d "$SDK_REPO/.git" ]; then
        log "Cloning theos/sdks"
        mkdir -p "$ROOT/sdks"
        rm -rf "$SDK_REPO"
        git clone --depth 1 --filter=blob:none --sparse \
            https://github.com/theos/sdks.git "$SDK_REPO"
    fi

    log "Checking out iPhoneOS10.3.sdk"
    git -C "$SDK_REPO" sparse-checkout set iPhoneOS10.3.sdk
fi

[ -d "$SDK_DIR/System/Library/Frameworks/UIKit.framework" ] \
    || die "iPhoneOS10.3.sdk is incomplete: $SDK_DIR"

if [ ! -f "$ROOT/linuxios.toml" ]; then
    cp "$ROOT/linuxios.toml.example" "$ROOT/linuxios.toml"
    log "Created linuxios.toml from linuxios.toml.example"
fi

log "Ready"
printf 'Toolchain: %s\nSDK:       %s\n\n' "$TOOLCHAIN_DIR" "$SDK_DIR"
printf 'Next:\n  python3 linuxios.py new HelloPad\n  python3 linuxios.py build --project HelloPad\n'
