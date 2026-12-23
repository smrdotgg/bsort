# bsort

GNU `sort`, rewritten from scratch in [Blood](https://blood-lang.org). Same options, same output, 5 to 18 times faster.

## Install

On Linux (x64, arm64) and macOS (Apple silicon):

```sh
curl -fsSL https://raw.githubusercontent.com/smrdotgg/bsort/main/install.sh | sh
```

This puts one file, `bsort`, in `~/.local/bin`. Run it again to update. Set `BSORT_DIR` to put it elsewhere, or `BSORT_VERSION` to get a certain version:

```sh
curl -fsSL https://raw.githubusercontent.com/smrdotgg/bsort/main/install.sh | BSORT_DIR=/usr/local/bin sudo -E sh
```

The archives and their checksums are on the [releases page](https://github.com/smrdotgg/bsort/releases). Linux needs glibc 2.34 or later: Ubuntu 22.04, Debian 12, Fedora 35, RHEL 9, Amazon Linux 2023. There is no build for Intel Macs, Alpine or Windows.

Then use it as you would `sort`:

```sh
bsort access.log | uniq -c | bsort -rn | head
alias sort=bsort
```

## Benchmarks

Seconds to sort, against GNU sort 9.4 on a 4-core x64 machine. Less is better.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="bench/results/chart-dark.svg">
  <img alt="Bar chart of the seconds GNU sort and bsort take for eleven tasks. The table below has the ratios." src="bench/results/chart-light.svg">
</picture>

How many times faster than GNU sort, on three machines:

<!-- results: bench/report.py -->

<!-- end of results -->

MACHINES

To run them yourself, on your machine or on GitHub's:

```sh
bench/bench.py ./bsort        # a few minutes and 1 GB of disk
gh workflow run Benchmark     # in a fork
```

## Compatibility

Every option of GNU sort 9.4 works, and the output is the same byte for byte, error messages and exit codes included. That covers locales, `-V`, `-h`, `-g`, `-M`, `-R`, `--debug`, `--compress-program`, `--files0-from` and the obsolete `+1 -2` keys.

Every push is tested on Linux x64, Linux arm64 and macOS:

- the sort tests of GNU coreutils 9.4, on Linux: 23 pass. The other one needs a locale that Ubuntu doesn't have, and GNU sort skips it as well
- tens of thousands of random command lines and inputs, whose output has to equal GNU sort's
- 492 command lines that go wrong or look odd, on Linux, where messages have to be equal too

What differs:

- `--version` says bsort, and messages are in English whatever the locale.
- When a program given to `--compress-program` fails, bsort says so. GNU sort can stop without a word.
- On macOS, `strcoll` puts some texts with tabs in an order that goes around in circles, so there is no right one to match. GNU sort also gives up on text that isn't valid UTF-8 there, which bsort sorts.

## How it works

- Every line gets eight bytes that order like the start of its key: text, a number or a version. Lines are split into 259 buckets by those, then into more by the next eight, until few enough are left to compare. Most lines are never looked at twice.
- For text in a locale, those bytes are one code per letter, made from the weights in the C library's own tables. Full collation keys, on which GNU sort spends most of its time, are left for lines that tie.
- Fields and line ends are found 32 bytes at a time.
- All cores split, sort and write at once. Inputs beyond the memory limit are sorted in pieces, written to temporary files and merged.

## Build

Needs [Blood](https://blood-lang.org) 0.0.19 and Clang 16 or later.

```sh
blood build --release -o bsort
```

## Test

```sh
blood test                    # unit tests
tests/gnu.sh ./bsort          # the sort tests of GNU coreutils
tests/fuzz.py ./bsort         # random command lines, against the system's GNU sort
tests/messages.py ./bsort     # command lines that go wrong
```

## License

[MIT](LICENSE). The GNU tests are downloaded when needed and aren't part of this repository. Blood's own repository has a sort among its examples, also called bsort. This one is unrelated and was written without looking at it.
