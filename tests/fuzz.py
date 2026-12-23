#!/usr/bin/env python3
"""Runs random command lines through GNU sort and bsort and compares everything they say.

usage: tests/fuzz.py BSORT [--seed N] [--seconds S] [--only TEXT] [--gnu SORT]
"""
import argparse, os, platform, random, re, shlex, subprocess, sys, tempfile, time

LOCALES = ["C", "C", "C", "en_US.UTF-8", "C.UTF-8"]
# What GNU sort 9.1 to 9.4 gets wrong between digits where `char` is signed, as on x64: a no-break
# space in Latin-1, and the byte it mistakes for a separator where there is none.
ODD_BYTES = "\udca0\udc80"
KINDS = ["", "", "n", "g", "h", "M", "V", "R"]
SEPARATORS = [",", ":", "\t", " ", "x", "0", "\\0", "."]


def number(r):
    kind = r.randrange(9)
    digits = "".join(r.choice("0123456789") for _ in range(r.choice([1, 1, 2, 3, 5, 16, 17, 20, 40])))
    if kind == 0: digits = "0" * r.randrange(4) + digits
    if kind == 1: digits += "." + "".join(r.choice("0019") for _ in range(r.randrange(6)))
    if kind == 2: digits = "." + digits
    if kind == 3: digits += r.choice(["e", "E"]) + r.choice(["", "+", "-"]) + str(r.randrange(400))
    if kind == 4: digits += r.choice("kKMGTPEZYRQmgi") + r.choice(["", "", "i", "B"])
    if kind == 5: digits = f"{int(digits[:12]):,}".replace(",", r.choice([",", ",", ",", ".", " ", *ODD_BYTES])) + r.choice(["", "", "K", "M"])
    if kind == 6: digits = r.choice(["0x", "0X"]) + "".join(r.choice("0123456789abcF.p") for _ in range(6))
    return r.choice(["", "", "", "-", "+", " ", "  -", "\t"]) + digits


def version(r):
    parts = [r.choice(["a", "lib", "1", "10", "2", "02", ".", "-", "~", "~rc1", ".tar", ".gz", ".txt", "b", "0", "_", "+"])
             for _ in range(r.randrange(7))]
    return "".join(parts)


def word(r):
    pick = r.randrange(12)
    if pick == 0: return number(r)
    if pick == 1: return version(r)
    if pick == 2: return r.choice(["jan", "FEB", " Mar", "apr", "MAY", "Jun", "july", "AUGUST", "sep", "oct", "nov", "Dec", "Janx", "ja"])
    if pick == 3: return r.choice(["nan", "NaN(1)", "-nan", "inf", "-inf", "infinity", "INF", "-0", "0", "-", "+", ".", "", "00", "-00.0"])
    if pick == 4: return r.choice(["é", "É", "e", "E", "Å", "å", "ß", "ss", "ñ", "日本", "ä", "Z", "\u2019", "co-op", "coop", "co op"])
    if pick == 5: return "".join(chr(r.randrange(1, 127)) for _ in range(r.randrange(5))).replace("\n", "")
    if pick == 6: return "\0" * r.randrange(3) + r.choice(["", "a", "\1", "\1\2"])
    letters = r.choice(["ab", "aB", "abc", "aAbB _-", "01", "a"])
    return "".join(r.choice(letters) for _ in range(r.choice([0, 1, 1, 2, 3, 5, 9, 20])))


def text(r, sep, end):
    n = r.choice([0, 1, 2, 3, 5, 10, 30, 100, 100, 400])
    fields = r.choice([1, 1, 2, 3, 5])
    make = r.choice([word, word, word, number, version])
    joint = "\0" if sep == "\\0" else sep or r.choice([" ", "  ", "\t", " \t"])
    pool = [joint.join(make(r) for _ in range(r.randrange(1, fields + 1))) for _ in range(max(1, n // r.choice([1, 1, 2, 10])))]
    head = r.choice(["", "", "", "same-prefix-", "same prefix that is quite long "])
    lines = [head * (r.random() < 0.95) + r.choice(pool) for _ in range(n)]
    out = end.join(lines)
    if lines and r.random() < 0.8: out += end
    data = out.encode("utf-8", "surrogateescape")
    if r.random() < 0.05: data = bytes(r.choice(BYTES) for _ in range(r.randrange(300)))
    return data


def flags(r, start):
    out = r.choice(KINDS)
    if out in ("", "R", "V") and r.random() < 0.4: out += r.choice(["d", "f", "i", "df", "di", "fi"])
    if r.random() < 0.3: out += "r"
    if r.random() < 0.3: out += "b"
    if r.random() < 0.03: out += r.choice("nghMRVdi")
    return out


def position(r, end):
    field = r.choice([1, 1, 2, 2, 3, 4, 9])
    if r.random() < 0.3: return f"{field}.{r.choice([0, 1, 2, 3, 7] if end else [1, 1, 2, 3, 7])}"
    return str(field)


def command(r, salt):
    args = []
    sep = r.choice(SEPARATORS) if r.random() < 0.4 else ""
    if sep: args += ["-t", sep]
    for _ in range(r.choice([0, 0, 1, 1, 1, 2, 3])):
        key = position(r, False) + flags(r, True)
        if r.random() < 0.6: key += "," + position(r, True) + (flags(r, False) if r.random() < 0.2 else "")
        args += ["-k", key]
    if r.random() < 0.5:
        g = flags(r, True)
        if g: args.append("-" + g)
    if r.random() < 0.2: args.append("-s")
    if r.random() < 0.2: args.append("-u")
    zero = r.random() < 0.1
    if zero: args.append("-z")
    if r.random() < 0.1: args.append(r.choice(["-c", "-C"]))
    elif r.random() < 0.1: args.append("--debug")
    elif r.random() < 0.15: args.append("-m")
    if r.random() < 0.05: args += ["+" + str(r.randrange(3)) + r.choice(["", ".1", "n", "b"]), "-" + str(r.randrange(1, 4)) + r.choice(["", ".1", "r"])]
    if any("R" in a for a in args): args += ["--random-source", salt]
    return args, sep, "\0" if zero else "\n"


def run(exe, args, data, env):
    p = subprocess.run([NAME] + args, executable=exe, input=data, env=env, capture_output=True, timeout=30)
    return p.returncode, p.stdout, p.stderr


def tame_macos(d, tabs):
    """GNU sort on macOS can't compare text that isn't valid. And tabs don't go together with characters
    that have no weight there, or several. See src/locale.blood."""
    s = d.decode("utf-8", "ignore")
    if not tabs: return s.replace("\t", " ").encode()
    s = re.sub("[日本ß\u2019\u0001-\u0008\u000e-\u001f\u007f]", "", s)
    return re.sub("[^\n\0]*[^\0-\x7f][^\n\0]*", lambda line: line[0].replace("\t", " "), s).encode()


def main():
    a = argparse.ArgumentParser()
    a.add_argument("bsort")
    a.add_argument("--seed", type=int, default=int(time.time()))
    a.add_argument("--seconds", type=float, default=30)
    a.add_argument("--only", default="")
    a.add_argument("--skip", action="append", default=[])
    a.add_argument("--gnu", default="/usr/bin/sort")
    a.add_argument("--locales", default=",".join(LOCALES), help="with LOCPATH set, they come from there")
    a.add_argument("--extra", default="", help="options only bsort gets")
    a.add_argument("--stop", type=int, default=5)
    o = a.parse_args()
    exe = os.path.abspath(o.bsort)
    global NAME, NEWER, ODD_BYTES, BYTES
    version = subprocess.run([o.gnu, "--version"], capture_output=True, text=True).stdout.split("\n")[0].split()[-1]
    NEWER = tuple(map(int, version.split("."))) > (9, 4)
    if not NEWER and platform.machine() == "x86_64": ODD_BYTES = ""
    BYTES = bytes(x for x in range(256) if ODD_BYTES or x not in (0x80, 0xA0))
    NAME = os.path.basename(o.gnu)
    box = tempfile.mkdtemp(prefix="bsort-fuzz-")
    os.chdir(box)
    with open("salt", "wb") as f: f.write(bytes(range(1, 17)))
    end, seed, ran, bad = time.time() + o.seconds, o.seed, 0, 0
    while time.time() < end and bad < o.stop:
        r = random.Random(seed)
        args, sep, delim = command(r, "salt")
        env = {"LC_ALL": r.choice(o.locales.split(",")), **{k: os.environ[k] for k in ("PATH", "LOCPATH") if k in os.environ}}
        data = text(r, sep, delim)
        tame = (lambda d: tame_macos(d, seed % 2)) if sys.platform == "darwin" and "US" in env["LC_ALL"] else lambda d: d
        data = tame(data)
        files = []
        for i in range(r.choice([0, 0, 0, 1, 2, 3])):
            files.append(f"f{i}")
            with open(f"f{i}", "wb") as f: f.write(tame(text(r, sep, delim)))
        if "-c" in args or "-C" in args: files = files[:1]
        if "-m" in args and r.random() < 0.8:
            plain = [a for a in args if a != "-m"]
            data = run(o.gnu, plain, data, env)[1]
            for f in files:
                done = run(o.gnu, plain + [f], b"", env)[1]
                with open(f, "wb") as h: h.write(done)
        if files and r.random() < 0.2: files.insert(r.randrange(len(files) + 1), "-")
        seed += 1
        shown = " ".join(args)
        if o.only and o.only not in shown: continue
        if any(x in shown for x in o.skip) or (NEWER and "--debug" in args): continue
        ran += 1
        try:
            want = run(o.gnu, args + files, data, env)
            got = run(exe, shlex.split(o.extra) + args + files, data, env)
        except subprocess.TimeoutExpired:
            want, got = None, "timeout"
        # On macOS, GNU sort gives up on text that isn't valid in the locale. There is nothing to match.
        if want and re.search(rb"string (comparison|transformation) failed", want[2]): continue
        # Newer versions leave out a word.
        if want: want, got = [(*x[:2], x[2].replace(b": note numbers", b": numbers")) if NEWER else x for x in (want, got)]
        if want != got:
            bad += 1
            print(f"seed {seed - 1}: LC_ALL={env['LC_ALL']} sort {shlex.join(args + files)}")
            with open("in", "wb") as f: f.write(data)
            if got == "timeout" or want is None: print("  timed out"); continue
            for name, w, g in zip(["exit", "stdout", "stderr"], want, got):
                if w == g: continue
                if isinstance(w, bytes):
                    ws, gs = w.split(delim.encode()), g.split(delim.encode())
                    at = next((i for i, (x, y) in enumerate(zip(ws, gs)) if x != y), min(len(ws), len(gs)))
                    print(f"  {name} differs at line {at + 1} ({len(ws)} and {len(gs)} lines)\n    gnu   {ws[at:at + 3]}\n    bsort {gs[at:at + 3]}")
                else: print(f"  {name}: gnu {w}, bsort {g}")
    print(f"{ran} runs from seed {o.seed}, {bad} differ" + (f", files in {box}" if bad else ""))
    if not bad: subprocess.run(["rm", "-r", box])
    sys.exit(1 if bad else 0)


main()
