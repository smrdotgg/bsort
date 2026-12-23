#!/usr/bin/env python3
"""Times bsort against GNU sort.

usage: bench/bench.py BSORT [--gnu SORT] [--rivals DIR] [--runs N] [--scale X] [--only TEXT]... [--part I/N] [--json FILE]

Runs alternate between the two programs, output goes to /dev/null, and inputs are in the page
cache. Each case first checks that both print the same bytes. The figures are medians.

--rivals adds the programs in a folder, such as rivals.sh makes. Only those that print the same as
GNU sort are timed. --part does every Nth case, to spread them over machines.
"""
import argparse, hashlib, itertools, json, os, platform, random, re, statistics, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
LETTERS = b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
US = "en_US.UTF-8"
TAB = "\t"

# What it shows, input, options, locale.
CASES = [
    ("Whole lines", "text", [], "C"),
    ("Whole lines", "text", [], US),
    ("Whole lines, one thread", "text", ["--parallel=1"], "C"),
    ("Whole lines, 100 MB of memory", "text", ["-S", "100M"], "C"),
    ("Words with many repeats", "words", [], "C"),
    ("Words with many repeats", "words", [], US),
    ("Unique words", "words", ["-u"], US),
    ("Numbers", "ints", ["-n"], "C"),
    ("Numbers", "ints", ["-n"], US),
    ("File sizes", "sizes", ["-h"], "C"),
    ("Version numbers", "versions", ["-V"], "C"),
    ("Table by city, then amount", "table", ["-t", TAB, "-k3,3", "-k4,4nr"], "C"),
    ("Table by city, then amount", "table", ["-t", TAB, "-k3,3", "-k4,4nr"], US),
    ("Log by status, size, client", "log", ["-k7,7n", "-k8,8nr", "-k1,1"], US),
]


def words(r, n, low, high):
    return ["".join(r.choices("etaoinshrdlucmfwypvbgkjqxz", range(26, 0, -1), k=r.randint(low, high))) for _ in range(n)]


def generate(name, scale):
    """The lines of one input. The same on every machine."""
    r = random.Random(name)
    n = lambda million: int(million * 1e6 * scale)
    if name == "text":
        pool = r.randbytes(n(5) * 34 + 100).translate(bytes(LETTERS[i % 64] for i in range(256)))
        at = 0
        for k in r.choices(range(8, 61), k=n(5)):
            if at + k > len(pool): at = 0
            yield pool[at:at + k].decode()
            at += k
    elif name == "words":
        pool = words(r, 200_000, 2, 12)
        pool += [w.capitalize() for w in pool[:50_000]]
        yield from r.choices(pool, [1 / (i + 10) for i in range(len(pool))], k=n(10))
    elif name == "ints":
        yield from map(str, (r.randrange(-10**9, 10**9) for _ in range(n(8))))
    elif name == "sizes":
        for x in r.choices(range(1, 1024), k=n(4)):
            yield f"{x if x > 9 else x + x / 10}{r.choice('KKKMMG')}\t./{x * 7919 % 100003}"
    elif name == "versions":
        pool = words(r, 3000, 3, 9)
        for _ in range(n(1)):
            yield f"{r.choice(pool)}-{r.randrange(12)}.{r.randrange(30)}.{r.randrange(100)}{r.choice(['', '-rc1', '~beta', '-2'])}.tar.gz"
    elif name == "table":
        names, cities = words(r, 20_000, 3, 9), [w.capitalize() for w in words(r, 5000, 4, 10)]
        for i in range(n(4)):
            yield f"{i}\t{r.choice(names)}\t{r.choice(cities)}\t{r.randrange(1, 10**6)}.{r.randrange(100):02}\t2025-{r.randrange(1, 13):02}-{r.randrange(1, 29):02}"
    elif name == "log":
        clients = [f"10.{r.randrange(256)}.{r.randrange(256)}.{r.randrange(1, 255)}" for _ in range(5000)]
        paths = [f"/api/v{r.randrange(1, 4)}/{r.choice(['users', 'orders', 'items', 'carts'])}/{r.randrange(100_000)}" for _ in range(50_000)]
        at = 0
        for _ in range(n(3)):
            at += r.randrange(3)
            stamp = f"[{1 + at // 86400 % 28:02}/Dec/2025:{at // 3600 % 24:02}:{at // 60 % 60:02}:{at % 60:02} +0000]"
            yield f'{r.choice(clients)} - {stamp} "GET {r.choice(paths)}" {r.choice([200, 200, 200, 301, 404, 500])} {r.randrange(100, 100_000)}'


def make(name, scale):
    folder = os.path.join(HERE, "data")
    path = os.path.join(folder, f"{name}-{scale}")
    if not os.path.exists(path):
        os.makedirs(folder, exist_ok=True)
        # In a process of its own: what this one holds would count towards what it runs.
        fresh = f"{path}.{os.getpid()}"
        subprocess.run([sys.executable, __file__, "--generate", name, str(scale), fresh], check=True)
        os.rename(fresh, path)
    return path


def run(command, locale):
    """Wall seconds, CPU seconds and peak memory in bytes, or none if it fails."""
    env = {**os.environ, "LC_ALL": locale}
    with open(os.devnull, "rb") as nothing, open(os.devnull, "wb") as null:
        began = time.perf_counter()
        p = subprocess.Popen(command, env=env, stdin=nothing, stdout=null)
        _, status, use = os.wait4(p.pid, 0)
        wall = time.perf_counter() - began
        p.returncode = os.waitstatus_to_exitcode(status)
    if p.returncode: return None
    return wall, use.ru_utime + use.ru_stime, use.ru_maxrss * (1 if sys.platform == "darwin" else 1024)


def digest(command, locale):
    """The hash of what it prints, or none if it fails."""
    h = hashlib.sha256()
    with subprocess.Popen(command, env={**os.environ, "LC_ALL": locale}, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as p:
        # A program that hangs shouldn't stop the rest.
        timer = threading.Timer(120, p.kill)
        timer.start()
        while block := p.stdout.read(1 << 20): h.update(block)
        timer.cancel()
    return None if p.returncode else h.hexdigest()


def compare(tools, commands, locale, runs):
    """Results of the first two tools, and by name those of others."""
    want, *rest = [digest(c, locale) for c in commands]
    if want is None or rest[0] != want: sys.exit(f"output differs: {commands[:2]}")
    wrong = {t: "fails" if d is None else "differs" for t, d in zip(tools[1:], rest) if d != want}
    commands = [c for t, c in zip(tools, commands) if t not in wrong]
    tools = [t for t in tools if t not in wrong]
    taken = [[] for _ in tools]
    for i in range(runs):
        # Whoever goes first changes, in case one run affects the next.
        for j in sorted(range(len(tools)), reverse=i % 2): taken[j].append(run(commands[j], locale))
    for t, s in zip(tools, taken):
        if None in s: wrong[t] = "fails"
    if wrong.keys() & set(tools[:2]): sys.exit(f"failed: {wrong}")
    done = [{"tool": t, "wall": statistics.median(x[0] for x in s), "fastest": min(x[0] for x in s), "slowest": max(x[0] for x in s),
             "cpu": statistics.median(x[1] for x in s), "memory": max(x[2] for x in s)} for t, s in zip(tools, taken) if t not in wrong]
    return done[0], done[1], {**{x["tool"]: x for x in done[2:]}, **wrong}


def machine(gnu, bsort):
    model = platform.processor() or platform.machine()
    try: model = re.search(r"model name\s*: (.*)", open("/proc/cpuinfo").read()).group(1)
    except (OSError, AttributeError):
        if sys.platform == "darwin": model = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
        else:
            out = subprocess.run(["lscpu"], capture_output=True, text=True).stdout
            if m := re.search(r"Model name:\s*(.*)", out): model = m.group(1)
    first = lambda c: subprocess.run([c, "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return {"cpu": model, "cores": os.cpu_count(), "memory": os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"),
            "system": f"{platform.system()} {platform.release()}", "gnu": first(gnu), "bsort": first(bsort)}


def main():
    if sys.argv[1:2] == ["--generate"]:
        with open(sys.argv[4], "w") as f: f.write("\n".join(generate(sys.argv[2], float(sys.argv[3]))) + "\n")
        return
    a = argparse.ArgumentParser()
    a.add_argument("bsort")
    a.add_argument("--gnu", default="sort")
    a.add_argument("--rivals")
    a.add_argument("--runs", type=int, default=5)
    a.add_argument("--scale", type=float, default=1.0)
    a.add_argument("--only", action="append", default=[])
    a.add_argument("--part", default="1/1")
    a.add_argument("--json")
    o = a.parse_args()
    exe = os.path.abspath(o.bsort)
    out = {"machine": machine(o.gnu, exe), "scale": o.scale, "runs": o.runs, "cases": []}
    m = out["machine"]
    print(f"{m['cpu']}, {m['cores']} cores, {m['memory'] / 2**30:.0f} GiB, {m['system']}\n{m['gnu']} against {m['bsort']}\n", flush=True)
    print(f"{'':44}{'GNU':>9}{'bsort':>9}{'faster':>9}{'CPU':>8}{'memory':>16}", flush=True)

    def report(name, shown, locale, got):
        g, b, others = got
        out["cases"].append({"name": name, "command": shown, "locale": locale, "gnu": g, "bsort": b, "others": others})
        title = f"{name} ({locale})"
        print(f"{title:44}{g['wall']:8.2f}s{b['wall']:8.2f}s{g['wall'] / b['wall']:8.1f}x{g['cpu'] / b['cpu']:7.1f}x"
              f"{g['memory'] / 1e6:8.0f}{b['memory'] / 1e6:5.0f} MB", flush=True)
        for t, x in others.items():
            print(f"    {t:40}" + (x if isinstance(x, str) else f"{x['wall']:8.2f}s{'':9}{x['wall'] / b['wall']:8.1f}x{x['cpu'] / b['cpu']:7.1f}x{x['memory'] / 1e6:8.0f} MB"), flush=True)

    others = {n: os.path.join(os.path.abspath(o.rivals), n) for n in sorted(os.listdir(o.rivals)) if n[0] != "."} if o.rivals else {}
    names, programs = ["gnu", "bsort", *others], [o.gnu, exe, *others.values()]
    part, parts = map(int, o.part.split("/"))
    turn = itertools.count(1)
    wanted = lambda text: (not o.only or any(x in text for x in o.only)) and (next(turn) - part) % parts == 0
    for name, data, options, locale in CASES:
        shown = " ".join(["sort"] + ["$'\\t'" if x == TAB else x for x in options] + [data])
        if not wanted(f"{name} {shown} {locale}"): continue
        path = make(data, o.scale)
        report(name, shown, locale, compare(names, [[t] + options + [path] for t in programs], locale, o.runs))
    if wanted("Count words, most frequent first pipeline"):
        path = make("words", o.scale)
        line = "{0} '{1}' | uniq -c | {0} -rn"
        got = compare(names, [["sh", "-c", line.format(t, path)] for t in programs], US, o.runs)
        report("Count words, most frequent first", "sort words | uniq -c | sort -rn", US, got)
    if wanted("200 tiny files startup"):
        path = os.path.join(HERE, "data", "tiny")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f: f.write("pear\napple\nfig\n")
        line = "i=0; while [ $i -lt 200 ]; do {} '{}'; i=$((i+1)); done"
        got = compare(names, [["sh", "-c", line.format(t, path)] for t in programs], US, o.runs)
        report("200 runs on three lines", "sort tiny", US, got)
    if o.json:
        with open(o.json, "w") as f: json.dump(out, f, indent=1)


main()
