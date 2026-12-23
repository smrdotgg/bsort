#!/usr/bin/env python3
"""Compares bsort with GNU sort on inputs that are big and skewed enough to split many times over.

usage: tests/deep.py BSORT [--gnu SORT] [--seconds N] [--seed N] [--lines N]
"""
import argparse, os, random, re, shlex, shutil, subprocess, sys, tempfile, time

WORDS = ["the", "The", "THE", "of", "a", "A", "und", "über", "Über", "naïve", "naive", "Åre", "åre", "Are", "co-op", "coop", "Coop", "straße", "strasse",
         "L·l", "Ll", "日本", "日本語", "жук", "Жук", "x" * 30, "x" * 30 + "y", "x" * 30 + "Y", "X" * 30, '"the', "(the)", "the ",
         "international", "internationally", "International", ""]
KEYS = [["-k1,1", "-k2,2nr"], ["-k1,1r", "-k3,3n"], ["-k2,2n", "-k1,1"], ["-k2,2h", "-k3,3"], ["-k1,1V", "-k2,2"], ["-k1,1f", "-k2,2r"],
        ["-s", "-k1,1"], ["-u", "-k1,1", "-k2,2n"], ["-k1.2,1.9", "-k2r"], ["-k1,1", "-k2,2", "-k3,3r"], ["-r", "-k2,2"],
        ["-k2,2g", "-k1,1d"], ["-k3,3hr", "-k1,1fr"], ["-k1,1M", "-k2,2"]]


def field(r, kind):
    pick = lambda items, weights: r.choices(items, weights)[0]
    match kind:
        case 0: return pick(WORDS[:4], [90, 5, 1, 4])
        case 1: return r.choice(WORDS)
        case 2: return pick(["200", "404", "500", "20000000000000000001", "20000000000000000002"], [80, 10, 5, 3, 2])
        case 3: return r.choice(["1K", "1.5K", "2M", "1024", "999999999999999.5K", "1,000K", "5", "-3G", "-0K"])
        case 4: return str(r.randrange(-50, 50))
        case 5: return pick(["san francisco bay ", "San Fernando "], [97, 3]) + r.choice(WORDS)
        case 6: return f"v{pick([1, 2, 10], [95, 3, 2])}.{r.randrange(3)}"
        case 7: return "p" * r.choice([5, 6, 40, 40, 40]) + r.choice(WORDS)
        case 8: return str(r.randrange(10**9))
        case 9: return pick(["", "-", "-97yq", "0", " "], [90, 3, 3, 3, 1])
        case 10: return pick(["", "\0", "a", "a\0", "a\0\0b", "\0" * 8 + "b", "abcdefg", "abcdefg\0", "abcdefgh", "abcdefgh\0"], [30, 5, 30, 5, 5, 5, 5, 5, 5, 5])
        case 11: return "".join(r.choices("ab1", k=r.choice([3, 7, 8, 9, 20, 90])))
        case 13: return "".join(r.choices("abXY", k=r.choice([0, 2, 3, 4, 5, 7, 8, 9, 17]))) + r.choice(["-", "-", ".", ""]) + ".".join(
            str(r.choice([r.randrange(12), r.randrange(200), r.randrange(70000), r.randrange(10 ** r.choice([1, 9, 40]))])) for _ in range(r.randrange(1, 5))) + r.choice(["", ".tar.gz", "~beta.tar.gz", "-2.tar.gz", ".so.3"])
        case 12: return pick(["", "5", "1234567890123456"], [2, 95, 3]) + pick(["", "0", "7", ".5"], [90, 4, 3, 3])


def feed(r, path, box):
    """Ways to hand over a file: the arguments, what to use as standard input, and where the output goes."""
    way = r.randrange(6)
    if way == 0: return ["-"], path, None
    if way == 1:
        with open(path, "rb") as f: d = f.read()
        cut = r.choice([len(d) // 2, len(d) // 3, 4096, len(d) - 1])
        for name, part in (("a", d[:cut]), ("b", d[cut:])):
            with open(os.path.join(box, name), "wb") as f: f.write(part)
        return [os.path.join(box, "a"), os.path.join(box, "b")], None, None
    if way == 2: return [path], None, os.path.join(box, "same")
    return [path], None, None


def run(exe, args, files, stdin, onto, env):
    """`onto` is a copy of the input that the output replaces."""
    if onto:
        shutil.copyfile(files[0], onto)
        files = [onto, "-o", onto]
    p = subprocess.run([exe] + args + files, env=env, stdin=open(stdin, "rb") if stdin else subprocess.DEVNULL, capture_output=True)
    if not onto: return p.returncode, p.stdout, p.stderr
    with open(onto, "rb") as f: return p.returncode, f.read(), p.stderr


def main():
    a = argparse.ArgumentParser()
    a.add_argument("bsort")
    a.add_argument("--gnu", default="sort")
    a.add_argument("--seconds", type=float, default=60)
    a.add_argument("--seed", type=int, default=1)
    a.add_argument("--lines", type=int, default=150_000)
    o = a.parse_args()
    exe, box = os.path.abspath(o.bsort), tempfile.mkdtemp(prefix="bsort-deep-")
    end, seed, ran, bad = time.time() + o.seconds, o.seed, 0, 0
    while time.time() < end and bad < 5:
        r = random.Random(seed)
        shape = [r.randrange(14) for _ in range(r.choice([1, 2, 3, 3]))]
        # Files from 4 MB on are mapped.
        if r.random() < 0.4: shape.append(11)
        path = os.path.join(box, f"in{seed}")
        with open(path, "w") as f:
            f.writelines(":".join([field(r, k) for k in shape]) + "\n" for _ in range(o.lines))
            if r.random() < 0.3: f.write("last")
        kept = False
        for _ in range(4):
            args = r.choice([[], [], ["-u"], ["-r"], ["-f"], ["-d"], ["-s"], ["-n"], ["-V"], ["-Vr"], ["-h"]]) if r.random() < 0.3 else ["-t:"] + r.choice(KEYS)
            if r.random() < 0.3: args = args + ["-S", r.choice(["2M", "2M", "5M", "8M"])]
            env = {**os.environ, "LC_ALL": r.choice(["C", "en_US.UTF-8", "en_US.UTF-8"])}
            threads = f"--parallel={r.choice([1, 2, 3, 4])}"
            how = feed(r, path, box)
            want, got = [run(s, [threads] + args, *how, env) for s in (o.gnu, exe)]
            # On macOS, GNU sort gives up on text that isn't valid, which options can make it.
            if re.search(rb"string (comparison|transformation) failed", want[2]): continue
            ran += 1
            if want[:2] != got[:2]:
                bad, kept = bad + 1, True
                print(f"seed {seed}: LC_ALL={env['LC_ALL']} sort {threads} {shlex.join(args)} {path} {how}\n  {got[0]} {got[2][:300]}", flush=True)
        if not kept: os.remove(path)
        seed += 1
    print(f"{ran} runs from seed {o.seed}, {bad} differ")
    if not bad: shutil.rmtree(box)
    sys.exit(bad > 0)


main()
