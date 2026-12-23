#!/bin/bash
# Builds other programs that sort, to compare with. For throwaway machines: this runs their build scripts.
#
# usage: bench/rivals.sh DIR
#
# Leaves one executable per program in DIR, and builds only those that aren't there yet. Needs a C
# compiler, Rust, Blood and git.
set -u
mkdir -p "$1"; dir=$(cd "$1" && pwd); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
# This one is built for the very processor it is built on.
rm -f "$dir/zsort"

fetch() { # REPO COMMIT
    git init -q "$work/${1##*/}" && cd "$work/${1##*/}" && git fetch -q --depth 1 "https://github.com/$1" "$2" && git checkout -q FETCH_HEAD
}

gnu-9.12() {
    curl -fsSL --retry 3 https://ftp.gnu.org/gnu/coreutils/coreutils-9.12.tar.xz | tar -xJ -C "$work" && cd "$work/coreutils-9.12" &&
    ./configure --quiet --disable-nls && make -s -j4 && cp src/sort "$dir/gnu-9.12"
}
uutils-0.13() { cargo install -q --locked --root "$work/uu" uu_sort@0.13.0 && cp "$work/uu/bin/sort" "$dir/uutils-0.13"; }
rust_sort-1.0.5() { cargo install -q --root "$work/rs" gnu-sort@1.0.5 && cp "$work/rs/bin/sort" "$dir/rust_sort-1.0.5"; }
fcoreutils-0.22() { cargo install -q --root "$work/fc" --bin fsort fcoreutils@0.22.0 && cp "$work/fc/bin/fsort" "$dir/fcoreutils-0.22"; }
gsort-0.6.1() { cargo install -q --root "$work/gs" --bin gsort gsort@0.6.1 && cp "$work/gs/bin/gsort" "$dir/gsort-0.6.1"; }
claude-rewrite() { fetch rockingshan/claude-rewrites-gnu-sort dd1b0e7fae1d470e047a800c453f179897e79b7d && cargo build -q --release && cp target/release/sort "$dir/claude-rewrite"; }
dogfish-0.1() {
    fetch oddurs/gnu-dogfish 4cbd0a93c52d9351716accb18122cf81229e7f29 && cargo build -q --release && cp target/release/dogfish "$dir/.dogfish" &&
    printf '#!/bin/sh\nexec "%s" sort "$@"\n' "$dir/.dogfish" > "$dir/dogfish-0.1"
}
rank-0.1() { fetch tenseleyFlow/rank a7aaa268c2f2bb60024c0a21e90c835f4bd56cee && ./configure && make -s && cp "$(find . -name rank -type f -perm -u+x | head -1)" "$dir/rank-0.1"; }
zsort() { fetch andrezaiats/zsort 951f468d02c8cf26726ffa8ea796e35ca1006360 && make -s && cp zsort "$dir/zsort"; }
blood-example() { git clone -q --depth 1 -b v0.0.19 https://github.com/anomalyco/blood "$work/blood" && cd "$work/blood/apps/bsort" && blood build --release -o "$dir/blood-example"; }

for one in gnu-9.12 uutils-0.13 rust_sort-1.0.5 fcoreutils-0.22 gsort-0.6.1 claude-rewrite dogfish-0.1 rank-0.1 zsort blood-example; do
    [ -f "$dir/$one" ] && continue
    (set -e; "$one") >"$work/$one.log" 2>&1
    if [ -f "$dir/$one" ]; then chmod +x "$dir/$one"; echo "built $one"; else echo "can't build $one:"; tail -5 "$work/$one.log"; fi
done
