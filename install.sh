#!/bin/sh
# Installs bsort, or updates it:
#
#   curl -fsSL https://raw.githubusercontent.com/smrdotgg/bsort/main/install.sh | sh
#
# BSORT_DIR is where to put it (~/.local/bin), BSORT_VERSION which one to get (the latest).
set -eu

repo=https://github.com/smrdotgg/bsort

fail() {
    echo "bsort: $*" >&2
    exit 1
}

# What this machine runs, as in the names of the archives.
platform() {
    case "$(uname -s)-$(uname -m)" in
        Linux-x86_64 | Linux-amd64)
            if grep -qw avx2 /proc/cpuinfo && grep -qw bmi2 /proc/cpuinfo && grep -qw movbe /proc/cpuinfo; then echo linux-x64; else echo linux-x64-baseline; fi ;;
        Linux-aarch64 | Linux-arm64)
            if grep -qw asimddp /proc/cpuinfo; then echo linux-arm64; else echo linux-arm64-baseline; fi ;;
        Darwin-arm64) echo macos-arm64 ;;
        Darwin-x86_64)
            # An Intel shell can run on Apple silicon.
            if [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ]; then echo macos-arm64; fi ;;
    esac
}

fetch() {
    if command -v curl >/dev/null; then curl -fsSL --retry 3 -o "$2" "$1"
    elif command -v wget >/dev/null; then wget -qO "$2" "$1"
    else fail "needs curl or wget"; fi
}

checksum() {
    if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1
}

# In a function, so that a download that breaks off runs nothing.
main() {
    name=$(platform)
    [ -n "$name" ] || fail "there is no build for $(uname -s) on $(uname -m). See $repo#build"
    dir=${BSORT_DIR:-$HOME/.local/bin}
    if [ -n "${BSORT_VERSION:-}" ]; then from=$repo/releases/download/v${BSORT_VERSION#v}; else from=$repo/releases/latest/download; fi

    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    fetch "$from/bsort-$name.tar.gz" "$tmp/bsort.tar.gz" || fail "can't download $from/bsort-$name.tar.gz"
    fetch "$from/SHA256SUMS" "$tmp/SHA256SUMS" || fail "can't download $from/SHA256SUMS"
    want=$(sed -n "s/^\([0-9a-f]*\)  bsort-$name.tar.gz\$/\1/p" "$tmp/SHA256SUMS")
    [ -n "$want" ] && [ "$(checksum "$tmp/bsort.tar.gz")" = "$want" ] || fail "the download is damaged: its checksum is wrong"
    tar -xzf "$tmp/bsort.tar.gz" -C "$tmp" bsort
    version=$("$tmp/bsort" --version 2>"$tmp/error" | head -1 | cut -d" " -f1,2) || true
    [ -n "$version" ] || fail "it doesn't run here: $(head -1 "$tmp/error"). It needs glibc 2.34 or later on Linux, and macOS 15 or later on a Mac"

    mkdir -p "$dir"
    # Replaces a running one safely.
    mv -f "$tmp/bsort" "$dir/.bsort.new" && mv -f "$dir/.bsort.new" "$dir/bsort"
    echo "Installed $version in $dir"
    case ":$PATH:" in
        *":$dir:"*) ;;
        *) echo "That isn't on your PATH yet. Add this to your shell's startup file:"; echo "  export PATH=\"$dir:\$PATH\"" ;;
    esac
}

main
