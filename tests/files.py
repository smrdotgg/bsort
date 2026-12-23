#!/usr/bin/env python3
"""Compares bsort with GNU sort on files that are big enough to be mapped, in odd situations.

usage: tests/files.py BSORT [--gnu SORT]
"""
import argparse, os, random, shutil, subprocess, sys, tempfile, time

MB = 1 << 20
ENV = {**os.environ, "LC_ALL": "C"}


def lines(name, size, line, tail="\n"):
    out, n = [], 0
    while n < size:
        out.append(line() + "\n")
        n += len(out[-1])
    write(name, "".join(out)[:size - len(tail)] + tail)


def write(name, text):
    with open(name, "w") as f: f.write(text)


def shell(command):
    p = subprocess.run(["bash", "-c", command], env=ENV, capture_output=True)
    return p.returncode, p.stdout, p.stderr


def main():
    a = argparse.ArgumentParser()
    a.add_argument("bsort")
    a.add_argument("--gnu", default="sort")
    o = a.parse_args()
    exe, gnu, box = os.path.abspath(o.bsort), shutil.which(o.gnu), tempfile.mkdtemp(prefix="bsort-files-")
    os.chdir(box)
    r = random.Random(1)
    short = lambda: "%x" % r.getrandbits(120)
    ran = bad = 0

    def same(command):
        nonlocal ran, bad
        ran += 1
        want, got = [shell(command.replace("SORT", s)) for s in (gnu, exe)]
        if want[:2] == got[:2]: return
        bad += 1
        print(f"{command}\n  gnu {want[0]}, {len(want[1])} bytes; bsort {got[0]}, {len(got[1])} bytes {got[2][:300]}", flush=True)

    # Where the last page ends.
    for size in (4 * MB - 1, 4 * MB, 4 * MB + 1, 5 * MB + 4095, 5 * MB + 65536, 6 * MB - 1):
        for tail in ("\n", "x"):
            lines("f", size, short, tail)
            same("SORT f")
    lines("f", 9 * MB, short)
    lines("g", 5 * MB, short, "q")
    lines("s", 1000, short, "z")
    for size in ("", "-S 1M --parallel=2", "-S 3M", "-S 8M", "-S 12M"):
        same(f"SORT {size} f")
        same(f"SORT {size} g s f")
        same(f"SORT {size} f f")
        same(f"SORT {size} < f")
        same(f"(head -c 100000 > /dev/null; SORT {size} - g) < f")
        # What gets written must not change what is still being sorted.
        same(f"cp f h; SORT {size} -o h h; cat h")
        same(f"cp f h; SORT {size} h >> h; cat h")
    # Lines that don't fit in the memory there is.
    lines("long", 20 * MB, lambda: "%x" % r.getrandbits(80) * r.choice([1, 1, 1, 60000]))
    write("one", "a" * 12 * MB)
    write("two", "b" * 12 * MB + "\n" + "a" * 9 * MB)
    write("empty", "\n" * 5 * MB)
    for name in ("long", "one", "two", "empty"):
        same(f"SORT {name}")
        same(f"SORT -S 2M {name}")
    same("SORT -n two")
    same("SORT -u empty")
    same("SORT -z empty")
    # A file that becomes shorter ends the program, but not without a word.
    lines("big", 40 * MB, short)
    for i in range(10):
        shutil.copyfile("big", "less")
        p = subprocess.Popen([exe, "less"], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(0.004 * i)
        os.truncate("less", 1000)
        out, err = p.communicate()
        ran += 1
        if (p.returncode, bool(err)) not in ((0, False), (2, True)) or b"crash" in err:
            bad += 1
            print(f"shortened after {4 * i} ms: {p.returncode} {err[:300]}")
    print(f"{ran} runs, {bad} differ")
    shutil.rmtree(box)
    sys.exit(bad > 0)


main()
