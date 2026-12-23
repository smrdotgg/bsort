#!/usr/bin/env python3
"""Compares bsort with GNU sort on short strings of characters that collate in unlike ways.

usage: tests/collate.py BSORT [--gnu SORT] [--seconds N] [--seed N] [--locales NAME,...]

With LOCPATH set, locales come from there.
"""
import argparse, os, random, re, subprocess, sys, time

# Letters, digits, punctuation, accents, scripts with and without weights, and what combines.
PARTS = ["a", "b", "A", "e", "l", "L", "z", "0", "1", "9", " ", "-", ":", ".", '"', "_", "\t", "\x01", "é", "É", "ß", "æ", "·", "\u0301",
         "\u0308", "ж", "Я", "λ", "Ά", "日", "本", "가", "か", "が", "ก", "ا", "א", "あ", "½", "²", "€", "’", "𝛀", "😀", "\u200b", "\ufeff"]
# Letters with a place of their own in some languages, and groups that sort as one letter.
LETTERS = ["c", "h", "ch", "Ch", "CH", "cs", "dz", "dzs", "DZS", "ddz", "gy", "ggy", "sz", "ssz", "d", "s", "y", "u", "g", "i", "I", "ı", "İ", "aa", "Aa", "AA", "å", "Å",
           "ä", "Ä", "ö", "Ö", "ø", "Ø", "ü", "ů", "č", "Č", "ř", "š", "ž", "ñ", "ll", "rr", "ą", "ł", "ż", "ź", "ư", "ơ", "đ", "ă", "ạ", "ế", "ệ", "ng", "ph", "ff", "dd", "rh",
           "เ", "แ", "า", "ข", "ค", "่", "้", "ا", "إ", "ة", "ى", "ア", "ぁ", "ー", "漢", "字", "中", "国", "ê", "ç", "œ", "w", "x", " ", "-"]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("bsort")
    a.add_argument("--gnu", default="sort")
    a.add_argument("--seconds", type=float, default=30)
    a.add_argument("--seed", type=int, default=1)
    a.add_argument("--locales", default="en_US.UTF-8")
    o = a.parse_args()
    locales = o.locales.split(",")
    end, seed, lines, bad = time.time() + o.seconds, o.seed, 0, 0
    while time.time() < end and bad < 5:
        r = random.Random(seed)
        name = locales[seed % len(locales)]
        # See Locale.push_order in src/locale.blood.
        if sys.platform == "darwin": PARTS[:] = [x for x in PARTS if x not in ("\t", "\x01")]
        code = {"UTF-8": "utf-8", "eucjp": "euc-jp"}.get(name.partition(".")[2], "latin-1")
        pool = PARTS + LETTERS if r.random() < 0.3 else r.choice([PARTS, LETTERS])
        # Small ASCII text has tables of its own.
        if r.random() < 0.25: pool = [x for x in pool if x.isascii()]
        parts = r.sample(pool, r.randrange(2, 9))
        text = "".join("".join(r.choices(parts, k=r.randrange(9))) + "\n" for _ in range(r.choice([50, 3000, 20000]))).encode(code, "ignore")
        args = r.choice([[], ["-s"], ["-u"], ["-r"]])
        env = {**os.environ, "LC_ALL": name}
        done = [subprocess.run([s] + args, env=env, input=text, capture_output=True) for s in (o.gnu, o.bsort)]
        seed += 1
        # On macOS, GNU sort gives up when it has to tell some letters apart.
        if re.search(rb"string (comparison|transformation) failed", done[0].stderr): continue
        want, got = [x.stdout.split(b"\n") for x in done]
        lines += len(want) - 1
        if want != got:
            bad += 1
            i = next((i for i, (x, y) in enumerate(zip(want, got)) if x != y), min(len(want), len(got)))
            print(f"seed {seed - 1}: LC_ALL={name} sort {' '.join(args)} of {parts}\n  gnu   {[x.decode(code, 'replace') for x in want[i:i + 3]]}\n  bsort {[x.decode(code, 'replace') for x in got[i:i + 3]]}")
    print(f"{lines} lines from seed {o.seed}, {bad} differ")
    sys.exit(bad > 0)


main()
