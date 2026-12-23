#!/usr/bin/env python3
"""Fails if bsort calls C functions it isn't meant to, or has sources in other languages.

usage: tests/pure.py [DIR]
"""
import os, re, sys

# What may be called, and why. Nothing here sorts, compares or parses for bsort, except `strcoll`
# and `strxfrm`, which are the only way to learn a locale's order on macOS.
ALLOWED = {
    # The locale's rules, which only the C library knows.
    "setlocale", "nl_langinfo", "strcoll", "strxfrm",
    # Which bytes are blank, printable and so on, asked once per byte at the start.
    "isspace", "isblank", "isprint", "isalnum", "toupper",
    # How wide characters are on a terminal, for --debug.
    "mbrtowc", "wcwidth", "iswcntrl",
    # Huge pages on Linux, and how much memory a Mac has. Blood's std has neither.
    "madvise", "sysconf",
}
# Written in Blood. It has a name for C only so that its address can be taken.
OWN = {"bsort_file_shrank"}
# The only place that reads memory by address: the tables that `nl_langinfo` points to.
UNSAFE = {"collate.blood"}


def main():
    top = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    problems, used = [], set()
    for folder, _, names in os.walk(os.path.join(top, "src")):
        for name in sorted(names):
            path = os.path.join(folder, name)
            shown = os.path.relpath(path, top)
            if not name.endswith(".blood"):
                problems.append(f"{shown}: not a Blood source")
                continue
            with open(path, encoding="utf-8") as f: text = f.read()
            code = re.sub(r"^\s*//.*$", "", text, flags=re.M)
            services = re.findall(r"\bextern\s+service\b[^{]*\{(.*?)^\}|\bextern\s+service\b[^{\n]*\{([^\n]*)\}", code, flags=re.M | re.S)
            found = set(re.findall(r'@c_symbol\(\s*"([^"]*)"', code))
            for body in services: found |= set(re.findall(r'=\s*"([^"]*)"', "".join(body)))
            for body in services:
                for op in re.findall(r"(@c_symbol\([^)]*\)\s*)?\bfn\s+(\w+)([^;]*);", "".join(body)):
                    if not op[0] and "=" not in op[2]: found.add(op[1])
            for symbol in sorted(found - ALLOWED - OWN): problems.append(f"{shown}: calls the C function {symbol}, which is not on the list in tests/pure.py")
            used |= found
            if "Ptr.from_raw" in code and name not in UNSAFE: problems.append(f"{shown}: reads or writes memory by address")
            if re.search(r"\b(inline_)?asm\b\s*[!({]", code): problems.append(f"{shown}: has assembly")
    with open(os.path.join(top, "package.blood"), encoding="utf-8") as f: package = re.sub(r"^\s*//.*$", "", f.read(), flags=re.M)
    listed = re.search(r"symbols:\s*\[(.*?)\]", package, flags=re.S)
    listed = set(re.findall(r'"([^"]*)"', listed[1])) if listed else set()
    for symbol in sorted(listed - ALLOWED - OWN): problems.append(f"package.blood: lists the C function {symbol}, which is not on the list in tests/pure.py")
    for symbol in sorted((ALLOWED | OWN) - (listed & used)): problems.append(f"tests/pure.py: {symbol} is on the list but not used any more")
    for word in re.findall(r"\b(common|macos|linux|windows|c_sources|include_dirs|c_flags|libs|lib_dirs|frameworks|ld_flags)\s*:", package): problems.append(f"package.blood: brings in something from outside with {word}")
    for p in problems: print(p)
    print(f"{len(listed - OWN)} C functions, {len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__": main()
