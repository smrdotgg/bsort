# bsort

GNU `sort`, rewritten from scratch in [Blood](https://blood-lang.org). Same options, same output, 5 to 18 times faster on Linux.

## Install

On Linux (x64, arm64) and macOS 15 or later (Apple silicon):

```sh
curl -fsSL https://raw.githubusercontent.com/smrdotgg/bsort/main/install.sh | sh
```

This puts one file, `bsort`, in `~/.local/bin`. Run it again to update. Set `BSORT_DIR` to put it elsewhere, or `BSORT_VERSION` to get a certain version:

```sh
curl -fsSL https://raw.githubusercontent.com/smrdotgg/bsort/main/install.sh | sudo BSORT_DIR=/usr/local/bin sh
```

The archives and their checksums are on the [releases page](https://github.com/smrdotgg/bsort/releases). Linux needs glibc 2.34 or later: Ubuntu 22.04, Debian 12, Fedora 35, RHEL 9, Amazon Linux 2023. There is no build for Intel Macs, Alpine or Windows.

Use it as you would `sort`:

```sh
bsort access.log | uniq -c | bsort -rn | head
```

Or make it your `sort`, in scripts and Makefiles too. This works wherever that folder comes before `/usr/bin` in your `PATH`:

```sh
ln -s bsort ~/.local/bin/sort
```

To go back, remove that link. On a Mac, note that the `sort` that comes with it is Apple's: bsort takes GNU's options, as `gsort` from Homebrew does.

## Benchmarks

Seconds to sort 1 to 10 million lines on 4 x64 cores, against GNU sort 9.4. Shorter is better.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="bench/results/chart-dark.svg">
  <img alt="Bar chart of the seconds GNU sort and bsort take for eleven tasks. bsort is 4.6 to 17.8 times faster, as in the table below." src="bench/results/chart-light.svg">
</picture>

How many times faster than GNU sort, on three machines:

<!-- results: bench/report.py -->
| | Options | Locale | linux-x64 | linux-arm64 | macos-arm64 |
|---|---|---|---:|---:|---:|
| Whole lines |  | C | 6.2× | 8.2× | 7.8× |
| Whole lines |  | en_US | 12.6× | 16.1× | 67.4× |
| Whole lines, one thread | `--parallel=1` | C | 5.3× | 5.1× | 5.6× |
| Whole lines, 100 MB of memory | `-S 100M` | C | 4.7× | 6.2× | 6.1× |
| Words with many repeats |  | C | 5.7× | 9.0× | 9.3× |
| Words with many repeats |  | en_US | 9.6× | 11.0× | 29.1× |
| Unique words | `-u` | en_US | 11.5× | 12.7× | 31.1× |
| Numbers | `-n` | C | 8.0× | 11.0× | 7.3× |
| Numbers | `-n` | en_US | 8.1× | 11.3× | 8.7× |
| File sizes | `-h` | C | 7.9× | 10.2× | 11.3× |
| Version numbers | `-V` | C | 4.6× | 4.9× | 7.3× |
| Table by city, then amount | `-t $'\t' -k3,3 -k4,4nr` | C | 9.2× | 7.7× | 11.3× |
| Table by city, then amount | `-t $'\t' -k3,3 -k4,4nr` | en_US | 10.7× | 9.2× | 19.5× |
| Log by status, size, client | `-k7,7n -k8,8nr -k1,1` | en_US | 17.8× | 14.1× | 22.8× |
| Count words, most frequent first | `sort \| uniq -c \| sort -rn` | en_US | 8.4× | 9.0× | 14.8× |
| 200 runs on three lines |  | en_US | 1.2× | 1.1× | 1.3× |
<!-- end of results -->

These are medians of five runs on GitHub's runners, which other people's jobs share: an Intel Xeon 6975P-C and a Neoverse N2 with 4 cores each, and an Apple M1 with 3. On Linux, runs of the same thing were nearly always within 10% of each other. The Mac was noisier: some runs took twice as long as others. Its `en_US` numbers are that high because text comparison in Apple's C library is slow. Both programs use all cores unless noted, print to `/dev/null`, and read files the system has cached. bsort needs a quarter to two thirds of the memory GNU sort does, except where that is capped or the input is tiny. The [full results](bench/results) have times, CPU use and memory.

On small inputs there is nothing to win: either takes about a millisecond.

To run them yourself, on your machine or on GitHub's:

```sh
bench/bench.py ./bsort        # ten minutes and 1 GB of disk
gh workflow run Benchmark     # in a fork
```

## Compatibility

Every option of GNU sort 9.4 works, and the output is the same byte for byte, error messages and exit codes included. That covers locales, `-V`, `-h`, `-g`, `-M`, `-R`, `--debug`, `--compress-program`, `--files0-from` and the obsolete `+1 -2` keys.

Every push is tested on Linux x64, Linux arm64 and macOS:

- the sort tests of GNU coreutils 9.4, on Linux: 23 pass. The other one needs a locale that Ubuntu doesn't have, and GNU sort skips it as well
- tens of thousands of random command lines and inputs, whose output has to equal GNU sort's, in 20 locales on Linux and 3 on macOS
- 494 command lines that go wrong or look odd, on Linux, where messages have to be equal too

What differs:

- `--version` says bsort, `compatible with GNU coreutils 9.4`, and messages are in English whatever the locale.
- GNU sort 9.1 to 9.4 on x64 misread some bytes above 127 between digits as thousands separators, or not as such. bsort does what GNU sort does since 9.5, which fixed it.
- If a file of 4 MB or more gets shorter while bsort reads it, bsort stops with an error. GNU sort sorts what it got until then.
- When a program given to `--compress-program` fails, bsort says so. GNU sort can stop without a word.
- On macOS, texts that differ only in tabs at the end can come out in another order when they also have accents or letters like `ß`. The C library puts some of those in circles, so there isn't always a right order to match. GNU sort also gives up there on text that isn't valid UTF-8, which bsort sorts.

## How it works

- Every line gets eight bytes that order like the start of its key: text, a number or a version. Lines are split into 256 buckets by those, and two counting passes put each bucket in order. Only lines whose eight bytes are the same need another look, and often those bytes are all there is.
- For text in a locale, those bytes are one code per letter, made from the weights in the C library's own tables. GNU sort has the C library compare whole texts every time; here only lines that tie need that much.
- Fields and line ends are found 64 bytes at a time. Numbers are read 16 digits at a time.
- Files of 4 MB or more are mapped into memory instead of copied there.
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
tests/deep.py ./bsort         # the same with big inputs
tests/files.py ./bsort        # files that are mapped, in odd situations
tests/messages.py ./bsort     # command lines that go wrong
```

## License

[MIT](LICENSE). The GNU tests are downloaded when needed and aren't part of this repository. Blood's own repository has a sort among its examples, also called bsort. This one is unrelated and was written without looking at it.
