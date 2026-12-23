#!/bin/bash
# Runs the sort tests of GNU coreutils against another sort.
#
# usage: tests/gnu.sh SORT [NAME...]
#
# The tests come from the release tarball, which is downloaded once. Needs perl, a C compiler and
# localedef. Settings, as environment variables:
#   CACHE      where to keep the download (build/gnu)
#   JOBS       tests to run at once (one per core)
#   LIMIT      seconds one test may take (300)
#   EXPENSIVE  yes to run the tests that GNU calls very expensive as well
set -eu
here=$(cd "$(dirname "$0")" && pwd)
exe=$(realpath "$1"); shift
version=9.4
sum=ea613a4cf44612326e917201bbbcdfbd301de21ffc3b59b6e5c07e040b275e52
cache=${CACHE:-$here/../build/gnu}
mkdir -p "$cache"; cache=$(cd "$cache" && pwd)
tar=$cache/coreutils-$version.tar.xz
[ -f "$tar" ] || curl -fsSL --retry 3 -o "$tar" "https://ftp.gnu.org/gnu/coreutils/coreutils-$version.tar.xz"
echo "$sum  $tar" | sha256sum -c --quiet
top=$cache/coreutils-$version
[ -d "$top" ] || tar -xJf "$tar" -C "$cache"
[ -x "$cache/getlimits" ] || ${CC:-cc} -o "$cache/getlimits" "$here/getlimits.c"

# Locales with other decimal points, thousands separators and month names than English.
if [ ! -d "$cache/locale" ]; then
    mkdir "$cache/locale"
    for l in fr_FR:ISO-8859-1:fr_FR fr_FR:UTF-8:fr_FR.UTF-8 en_US:UTF-8:en_US.UTF-8 ja_JP:UTF-8:ja_JP.utf8 sv_SE:ISO-8859-1:sv_SE; do
        IFS=: read -r source charmap name <<<"$l"
        localedef -i "$source" -f "$charmap" "$cache/locale/$name" 2>/dev/null || echo "no locale $name" >&2
    done
fi

work=$(mktemp -d "$cache/run.XXXXXX")
trap 'chmod -R u+w "$work"; rm -rf "$work"' EXIT
mkdir "$work/src"
ln -s "$exe" "$work/src/sort"
ln -s "$cache/getlimits" "$work/src/getlimits"
echo "#define HAVE_PTHREAD_T 1" > "$work/config.h"

run() {
    name=$1; log=$work/$name.log
    mkdir "$work/$name.tmp"; cd "$work"
    export srcdir=$top top_srcdir=$top abs_srcdir=$top abs_top_srcdir=$top abs_top_builddir=$work built_programs='sort printf'
    export CONFIG_HEADER=$work/config.h
    export VERSION=$version PACKAGE_VERSION=$version PERL=perl AWK=awk EGREP='grep -E' CC=${CC:-cc} SHELL=/bin/bash MAKE=make
    export LOCALE_FR=fr_FR LOCALE_FR_UTF8=fr_FR.UTF-8 LOCALE_JA=none LOCALE_ZH_CN=none LOCPATH=$cache/locale
    export RUN_EXPENSIVE_TESTS=yes RUN_VERY_EXPENSIVE_TESTS=${EXPENSIVE:-no} VERBOSE=yes TMPDIR=$work/$name.tmp PATH=$work/src:$PATH
    f=$top/tests/sort/$name
    . "$top/tests/lang-default"
    set +e
    began=$SECONDS
    case $name in
        *.pl) timeout -k 5 "${LIMIT:-300}" perl -w -I"$top/tests" -MCuSkip -MCoreutils "-MCuTmpdir qw($name)" "$f" ;;
        *) timeout -k 5 "${LIMIT:-300}" bash "$f" ;;
    esac >"$log" 2>&1 9>&2 </dev/null
    code=$?
    echo "$name: exit $code after $((SECONDS - began))s" >&2
    case $code in
        0) echo "PASS $name" ;;
        77) echo "SKIP $name: $(grep -h 'skipped test' "$log" | sed 's/.*skipped test: //' | tail -1)" ;;
        *) echo "FAIL $name (exit $code)"; tail -n "${LOG_LINES:-15}" "$log" | sed 's/^/    /' ;;
    esac
}
export -f run
export work top cache version

if [ $# = 0 ]; then set -- $(cd "$top/tests/sort" && ls); fi
printf '%s\n' "$@" | xargs -P "${JOBS:-$(nproc)}" -I{} bash -c 'run {} > "$work/{}.result"'
cat "$work"/*.result > "$work/all"
grep -v '^    ' "$work/all" | grep '^PASS' || true
grep -v '^PASS' "$work/all" || true
echo "$(grep -c ^PASS "$work/all" || true) pass, $(grep -c ^FAIL "$work/all" || true) fail, $(grep -c ^SKIP "$work/all" || true) skipped"
! grep -q ^FAIL "$work/all"
