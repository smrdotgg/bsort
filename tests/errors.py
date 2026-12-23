#!/usr/bin/env python3
"""Compares the words for errors in src/errno.blood with those of this system's C library.

usage: tests/errors.py
"""
import os, re, sys

top = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
with open(os.path.join(top, "src", "errno.blood"), encoding="utf-8") as f: text = f.read()
name = "MACOS" if sys.platform == "darwin" else "LINUX"
table = re.search(r"const " + name + r"\b.*?= \[(.*?)^\]", text, flags=re.M | re.S)[1]
rows = [(int(code), words) for code, words in re.findall(r'\((\d+), "([^"]*)"\)', table)]
bad = [(code, words, os.strerror(code)) for code, words in rows if words != os.strerror(code)]
for code, ours, theirs in bad: print(f"{code}: {ours!r}, but the C library says {theirs!r}")
print(f"{len(rows)} errors, {len(bad)} differ")
sys.exit(1 if bad or not rows else 0)
