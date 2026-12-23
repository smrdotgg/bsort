#!/usr/bin/env python3
"""Compares -g with GNU sort on numbers that differ in their last bits, for a few seconds.

usage: tests/floats.py BSORT [--gnu SORT] [--seconds S]

Which numbers are equal depends on what a `long double` is, so this only means something with a GNU
sort built for the same machine.
"""
import argparse, decimal, fractions, os, random, subprocess, sys, time


def near(r, bits):
    """A number halfway between two that a mantissa of `bits` can hold, or a hair off."""
    top = (1 << (bits - 1)) | r.getrandbits(bits - 1)
    half = fractions.Fraction(2 * top + r.choice([0, 1, 1, 1, 2]), 2)
    exp = r.choice([r.randrange(-80, 80), r.randrange(-1100, 1030), r.randrange(-16500, 16390)]) - bits
    decimal.getcontext().prec = r.choice([17, 21, 40, 80, 400])
    d = decimal.Decimal(half.numerator) / decimal.Decimal(half.denominator)
    d = d * decimal.Decimal(2) ** exp
    if r.random() < 0.3: d += d * decimal.Decimal(10) ** -r.randrange(20, 60)
    return str(d).replace("+", r.choice(["", "+"]))


def hexed(r):
    n = r.choice([1, 4, 14, 16, 17, 28, 30, 40])
    digits = "".join(r.choice("0123456789abcdefF08") for _ in range(n))
    at = r.randrange(n + 1)
    return "0x" + digits[:at] + r.choice(["", "."]) + digits[at:] + r.choice(["", f"p{r.randrange(-1200, 1200)}", f"P{r.randrange(-16600, 16600)}"])


def main():
    a = argparse.ArgumentParser()
    a.add_argument("bsort")
    a.add_argument("--gnu", default="/usr/bin/sort")
    a.add_argument("--seconds", type=float, default=10)
    a.add_argument("--seed", type=int, default=int(time.time()))
    o = a.parse_args()
    r = random.Random(o.seed)
    end, lines, ran = time.time() + o.seconds, 0, 0
    env = {**os.environ, "LC_ALL": "C"}
    while time.time() < end:
        text = []
        for _ in range(40):
            x = near(r, r.choice([53, 64, 113])) if r.random() < 0.7 else hexed(r)
            text += [r.choice(["", "", "-"]) + y for y in {x, x[:-1], x + "1", x.replace("e", "E"), x[:18] + x[-5:]}]
        data = "\n".join(text).encode() + b"\n"
        for options in (["-g", "-s"], ["-g", "-u"]):
            runs = [subprocess.run([t] + options, input=data, env=env, capture_output=True) for t in (o.gnu, o.bsort)]
            # Apple's strtold has assertions that some long numbers fail, which ends GNU sort.
            if runs[0].returncode < 0: continue
            want, got = [x.stdout for x in runs]
            if want != got:
                w, g = want.split(b"\n"), got.split(b"\n")
                i = next(i for i in range(max(len(w), len(g))) if w[i:i + 1] != g[i:i + 1])
                open("floats.in", "wb").write(data)
                sys.exit(f"seed {o.seed}, run {ran}, {options}: line {i + 1} of floats.in's output\n"
                         f" gnu   {runs[0].returncode} {runs[0].stderr} {w[max(i - 1, 0):i + 2]}\n bsort {runs[1].returncode} {runs[1].stderr} {g[max(i - 1, 0):i + 2]}")
        ran += 1
        lines += len(text)
    print(f"{lines} numbers, 0 differ")


main()
