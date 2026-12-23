#!/usr/bin/env python3
"""Compares bsort with GNU sort on short strings of characters that collate in unlike ways.

usage: tests/collate.py BSORT [--gnu SORT] [--seconds N] [--seed N]
"""
import argparse, os, random, subprocess, sys, time

# Letters, digits, punctuation, accents, scripts with and without weights, and what combines.
PARTS = ["a", "b", "A", "e", "l", "L", "z", "0", "1", "9", " ", "-", ":", ".", '"', "_", "\t", "\x01", "é", "É", "ß", "æ", "·", "\u0301",
         "\u0308", "ж", "Я", "λ", "Ά", "日", "本", "가", "か", "が", "ก", "ا", "א", "あ", "½", "²", "€", "’", "𝛀", "😀", "\u200b", "\ufeff"]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("bsort")
    a.add_argument("--gnu", default="sort")
    a.add_argument("--seconds", type=float, default=30)
    a.add_argument("--seed", type=int, default=1)
    o = a.parse_args()
    end, seed, lines, bad = time.time() + o.seconds, o.seed, 0, 0
    while time.time() < end and bad < 5:
        r = random.Random(seed)
        parts = r.sample(PARTS, r.randrange(2, 9))
        text = "".join("".join(r.choices(parts, k=r.randrange(9))) + "\n" for _ in range(r.choice([50, 3000, 20000]))).encode()
        lines += text.count(b"\n")
        args = r.choice([[], ["-s"], ["-u"], ["-r"]])
        env = {**os.environ, "LC_ALL": "en_US.UTF-8"}
        want, got = [subprocess.run([s] + args, env=env, input=text, capture_output=True).stdout.split(b"\n") for s in (o.gnu, o.bsort)]
        if want != got:
            bad += 1
            i = next((i for i, (x, y) in enumerate(zip(want, got)) if x != y), min(len(want), len(got)))
            print(f"seed {seed}: sort {' '.join(args)} of {parts}\n  gnu   {[x.decode() for x in want[i:i + 3]]}\n  bsort {[x.decode() for x in got[i:i + 3]]}")
        seed += 1
    print(f"{lines} lines from seed {o.seed}, {bad} differ")
    sys.exit(bad > 0)


main()
