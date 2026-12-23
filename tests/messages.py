#!/usr/bin/env python3
"""Compares exit codes, output and error messages for command lines that go wrong or look odd.

usage: tests/messages.py BSORT [--gnu SORT]
"""
import os, shlex, subprocess, sys, tempfile

CASES = r"""
-k | -k 0 | -k 1.0 | -k 1.x | -k a | -k 1, | -k 1x | -k 1,0 | -k 1,2.x | -k 1.2,3.0 f | -k ' 1' f | -k +1 f | -k -1 | -k '' | -k 1,2,3
-k 99999999999999999999999 f | -k 1.99999999999999999999999 f | -k 1,1n,2 | -k 2b.1 | -k1,1.1b f
--foo | --s | --reverse=1 f | --key | --k 1 f | -x | -rx | --rev f | --random | --no | --che f | --check=q f | --check=d f | --check=foo f | --check= f
-t '' | -t ab | -t '\n' | -t '\0' f | -t a -t b | -t a -t a f | -t "it's" | -t 'a\b' | -t é
-S x | -S 1x | -S '' | -S -1 | -S 1kb | -S 5% f | -S 5%% | -S 100000% f | -S 3b f | -S 1M -S 2x | -S 99999999999999999999999 | -S 1Q | -S 9999999Y | --buffer-size=y | --buffer-size=1x | --buffer-size=99999999999999999999 | -S +5 f | -S 1E f
--parallel=0 | --parallel=x | --parallel=1x | --parallel | --parallel=2 f
--batch-size=1 | --batch-size=x | --batch-size=99999999 | --batch-size=99999999999999999999999 | --batch-size=2 f | --batch-size=3k
-o a -o b f | -o a -o a -c f | -c f f2 | -C f f2 f3 | -cC f | -c -m f | -m -c -c f | -c --debug f | -C --debug f | -o x --debug f | -c -o x f | -C -o x f
--compress-program=a --compress-program=b f | --random-source=a --random-source=b f | --random-source=nope -R f | --random-source=short -R f | --random-source=nope f
--sort=foo f | --sort=n f | --sort=general f | --sort= f | --sort=h f2 | --sort=v f | --sort=month f | --sort=g -k1n f
nope | -m nope | -c nope | -C nope | nope f | f nope | '' | 'no such' | "it's" | 'new\nline' | 'a"b$c' | -o /nope/x f | -o . f | . | -m . | -c . | dir/
--files0-from=nope | --files0-from=names f | --files0-from=names | --files0-from=dash | --files0-from=hole | --files0-from=empty | --files0-from=- | --files0-from=names 'x y' | --files0-from=.
-nM f | -hn f | -gh f | -k1,1nM f | -Mdn f | -id f | -ig f | -RV --random-source=names f | -Rn f | -Vh f | -dfiMbr f | -k1hg -n f | -bnrg f | -dM -k1 f | -dM -k1n f
-y f | -y1 f | -y 12 f | -y nope | +1 f | +1 -2 f | +1.x f | +1x f | +1 -2.x f | +1 -2x f | +0 -1.1 f2 | +1n -1.0r f2 | + f | +1.1b -2.3n f2 | -k1 +2 f2 | f +1 | +1 -- f | -- +1 | -- -r | -u -- f
-r f -n f2 | f -r | f -- -r | f -k | f -o out2 | -- f -r | -ru f | -zu f | -z f | -srn f | -bf f | -cu f | -cs f2 | -cr f | -c f2 | -Cu f2 | -cz f | -c empty | -m empty | empty f | -u empty f
-m f f2 | -m -r f f2 | -mu f f2 | -m f2 f f2 f f2 f | -m - f | -um f f2 | - - | - f | -s f f f | -m -o f f f2
"""

SHELL_CASES = [
    "sort f > /dev/full", "sort -o /dev/full f", "sort -m f f2 > /dev/full", "sort --debug f > /dev/full", "sort < f", "sort - < f2", "sort <&-",
    "(read x; sort) < f2", "cp f same; sort same -o same; cat same", "cp f same; sort -m same f2 -o same; cat same", "cp f same; sort -u -o same same; cat same",
    "cp f same; sort -m -o same - < same; cat same", "cp f same; sort -m -o same < same; cat same", "cp f same; sort -o same < same; cat same", "cp f2 same; ln same link; sort -m same f -o link; cat same",
    "sort -o new f; cat new; ls -l new | cut -c1-10", "printf 'b\\na' | sort", "printf '' | sort", "printf '\\n' | sort", "printf '\\n\\n' | sort -u",
    "printf 'b\\0a' | sort -z | od -c", "printf 'b\\0a\\0' | sort -z | od -c", "printf 'b\\0a\\0\\n' | sort | od -c", "cat f2 | sort -c", "cat f2 | sort -C", "sort -c /dev/stdin < f2",
    "_POSIX2_VERSION=200112 sort +1 f", "_POSIX2_VERSION=200112 sort +0 -1 f", "_POSIX2_VERSION=199209 sort +1 f", "_POSIX2_VERSION=x sort +1 f", "POSIXLY_CORRECT=1 sort f -r", "POSIXLY_CORRECT=1 sort +1 -2 f2",
    "POSIXLY_CORRECT=1 _POSIX2_VERSION=200112 sort +1 -2 f2", "POSIXLY_CORRECT=1 _POSIX2_VERSION=199209 sort f -o out3; cat out3", "POSIXLY_CORRECT=1 sort f -o out4", "POSIXLY_CORRECT=1 sort -c f -o",
    "seq 3000 | sort -S 10k --compress-program=gzip", "seq 3000 | sort -S 10k --compress-program=./late", "seq 3000 | sort -S 10k --compress-program=./badd", "seq 3000 | sort -S 10k --batch-size=2 --compress-program=./tr",
    "TMPDIR=/nope sort f", "TMPDIR= sort f", "sort -T /nope f", "chmod 0 locked; sort locked", "sort f | head -1", "yes | head -100000 | sort | head -1", "LC_ALL=nope sort f2", "LC_ALL=nope sort --debug f2",
    "chmod 640 f; sort f -o f; ls -l f | cut -c1-10", "ln -s f to; sort -o to f2; ls -l to | cut -c1; cat f",
    # A file that can't get smaller.
    """python3 -c "import fcntl, os; fd = os.memfd_create('x', 2); os.write(fd, b'z' * 99); fcntl.fcntl(fd, 1033, 2); os.dup2(fd, 9); os.execvp('sort', ['sort', '-o', '/dev/fd/9', 'f'])" """,
] + [
    # Lines of up to 3 MB.
    "perl -e 'print chr(97 + $_ * 7 % 26) x (1 + $_ * 70001 % 3000000), chr 9, $_ % 9, chr 10 for 1..40' | sort " + options + " | cksum"
    for options in ["", "-S 1M", "-k2,2n -k1,1", "-S 1M -k2,2n", "-S 1M -u -k2,2", "-r --parallel=1"]
]


def main():
    exe = os.path.abspath(sys.argv[1])
    gnu = sys.argv[sys.argv.index("--gnu") + 1] if "--gnu" in sys.argv else "/usr/bin/sort"
    box = tempfile.mkdtemp(prefix="bsort-messages-")
    os.chdir(box)
    bad = ran = 0
    for locale in ["C", "en_US.UTF-8"]:
        jobs = [(None, [w.replace("$NL", "\n" if "line" in w else "\\n") for w in shlex.split(c.strip().replace("\\n", "$NL"))]) for line in CASES.strip().split("\n") for c in line.split(" | ")]
        jobs += [(c, None) for c in SHELL_CASES]
        for script, args in jobs:
            seen = []
            for tool in (gnu, exe):
                os.makedirs("w", exist_ok=True)
                os.chdir("w")
                os.makedirs("bin"); os.makedirs("dir")
                os.symlink(tool, "bin/sort")
                for name, text in {"f": "b 2\na 1\nc 3\n", "f2": "10 Jan x\n9 feb y\n\n 1K z\n", "names": "f\0f2\0", "dash": "-\0", "hole": "f\0\0f2\0", "empty": "", "short": "abc", "same": "", "locked": "x\n"}.items():
                    with open(name, "w") as h: h.write(text)
                for name, text in {"late": "cat; exit 3", "badd": '[ "$1" = -d ] && exit 3; cat', "tr": '[ "$1" = -d ] && exec tr 1-90 0-9; exec tr 0-9 1-90'}.items():
                    with open(name, "w") as h: h.write("#!/bin/sh\n" + text + "\n")
                    os.chmod(name, 0o755)
                env = {"LC_ALL": locale, "PATH": os.path.abspath("bin") + ":/usr/bin:/bin"}
                p = subprocess.run(["sh", "-c", script] if script else ["sort"] + args, executable=None if script else tool, env=env, input=b"stdin 2\nin 1\n", capture_output=True, timeout=20)
                made = sorted((n, open(n, "rb").read()) for n in os.listdir(".") if os.path.isfile(n) and os.access(n, os.R_OK))
                seen.append((p.returncode, p.stdout, p.stderr, made))
                os.chdir("..")
                subprocess.run(["rm", "-rf", "w"])
            ran += 1
            if seen[0] != seen[1]:
                bad += 1
                print(f"LC_ALL={locale} {script or shlex.join(['sort'] + args)}")
                for name, w, g in zip(["exit", "stdout", "stderr", "files"], *seen):
                    if w != g: print(f"  {name}\n    gnu   {w}\n    bsort {g}")
    print(f"{ran} command lines, {bad} differ")
    os.rmdir(box)
    sys.exit(1 if bad else 0)


main()
