# bsort

GNU `sort`, rewritten from scratch in [Blood](https://blood-lang.org). Same options, same output, 7 to 36 times faster on Linux.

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
  <img alt="Bar chart of the seconds GNU sort and bsort take for eleven tasks. bsort is 7 to 33 times faster, as in the table below." src="bench/results/chart-light.svg">
</picture>

How many times faster than GNU sort, on three machines:

<!-- results: bench/report.py -->
| | Options | Locale | linux-x64 | linux-arm64 | macos-arm64 |
|---|---|---|---:|---:|---:|
| Whole lines |  | C | 16.4× | 22.3× | 11.7× |
| Whole lines |  | en_US | 33.3× | 36.5× | 66.7× |
| Whole lines, one thread | `--parallel=1` | C | 11.7× | 12.5× | 10.4× |
| Whole lines, 100 MB of memory | `-S 100M` | C | 7.4× | 10.6× | 7.3× |
| Words with many repeats |  | C | 10.0× | 15.3× | 9.9× |
| Words with many repeats |  | en_US | 14.4× | 15.5× | 27.7× |
| Unique words | `-u` | en_US | 14.9× | 16.2× | 33.4× |
| Numbers | `-n` | C | 20.4× | 29.5× | 21.8× |
| Numbers | `-n` | en_US | 20.3× | 30.5× | 20.5× |
| File sizes | `-h` | C | 17.0× | 18.6× | 16.2× |
| Version numbers | `-V` | C | 16.2× | 14.8× | 22.8× |
| Table by city, then amount | `-t $'\t' -k3,3 -k4,4nr` | C | 20.6× | 21.7× | 20.2× |
| Table by city, then amount | `-t $'\t' -k3,3 -k4,4nr` | en_US | 21.5× | 21.2× | 29.1× |
| Log by status, size, client | `-k7,7n -k8,8nr -k1,1` | en_US | 23.6× | 24.6× | 23.7× |
| Count words, most frequent first | `sort \| uniq -c \| sort -rn` | en_US | 12.0× | 12.6× | 17.3× |
| 200 runs on three lines |  | en_US | 1.2× | 1.1× | 1.4× |
<!-- end of results -->

These are medians of five runs on GitHub's runners, which other people's jobs share: an AMD EPYC 9V74 and a Neoverse N2 with 4 cores each, and an Apple M1 with 3. On Linux, runs of the same thing were within 15% of each other. The Mac was noisier: some runs took twice as long as others. Its `en_US` numbers are that high because text comparison in Apple's C library is slow. Both programs use all cores unless noted, print to `/dev/null`, and read files the system has cached. bsort needs a quarter to three quarters of the memory GNU sort does, except where that is capped or the input is tiny. The [full results](bench/results) have times, CPU use and memory.

On small inputs there is little to win: either takes about a millisecond.

### Other sorts

How long other programs take, as a multiple of bsort's time, on 4 x64 cores. In **bold** where they are faster. ✗ means that the output isn't what GNU sort prints, or that the program fails. Without a locale named it is C.

<!-- rivals: bench/report.py -->
| | Lines | Lines, one thread | Lines, 100 MB | `-n` | `-h` | `-V` | Lines, en_US | Two keys, en_US | Three lines, 200 runs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Blood's own example](https://github.com/anomalyco/blood/tree/v0.0.19/apps/bsort) | 1.3× | 1.2× | 1.6× | 1.2× | 1.4× | 1.1× | ✗ | **0.98×** | 1.1× |
| [GNU sort 9.12](https://www.gnu.org/software/coreutils/) | 15.6× | 11.0× | 7.1× | 16.8× | 14.3× | 16.5× | 33.1× | 15.0× | **0.82×** |
| [uutils 0.13](https://github.com/uutils/coreutils) | 14.8× | 8.1× | 5.0× | 12.9× | 16.1× | 26.7× | 62.3× | 26.1× | 2.1× |
| [claude-rewrites-gnu-sort](https://github.com/rockingshan/claude-rewrites-gnu-sort) | 2.5× | 1.6× | 2.7× | 3.2× | 4.3× | 15.5× | ✗ | 10.9× | 1.1× |
| [fcoreutils 0.22](https://crates.io/crates/fcoreutils) | 2.7× | 1.3× | 1.4× | 3.7× | 3.4× | 18.2× | ✗ | 13.7× | 1.4× |
| [gnu-sort 1.0.5](https://crates.io/crates/gnu-sort) | 21.9× | 5.3× | ✗ | 5.2× | ✗ | ✗ | 65.8× | ✗ | 1.0× |
| [gnu-dogfish](https://github.com/oddurs/gnu-dogfish) | 8.3× | 5.5× | 4.5× | 10.3× | 12.0× | 18.2× | ✗ | 13.8× | 1.5× |
| [gsort 0.6.1](https://crates.io/crates/gsort) | 15.3× | 8.2× | 6.2× | 70.9× | ✗ | ✗ | ✗ | ✗ | 1.5× |
| [rank](https://github.com/tenseleyFlow/rank) | 10.0× | 5.1× | 9.8× | 48.5× | 21.0× | 34.3× | 68.0× | 71.1× | **0.71×** |
| [zsort](https://github.com/andrezaiats/zsort) | 4.1× | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | **0.83×** |
<!-- end of rivals -->

fcoreutils and gnu-sort use more than one thread even when told not to, and fcoreutils, gsort and rank hardly heed the memory limit. Blood's example orders text by its bytes in every locale, which is less work and happens to be right for the table.

It looks much the same on the other machines. Only Blood's example is ever faster there on large inputs: on arm64 by 2 to 10% for one thread, versions and the table in `en_US`, and on the Mac by 7 to 21% for one thread, many repeats, file sizes and that table. The numbers are in [bench/results/rivals](bench/results/rivals).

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

[MIT](LICENSE). The GNU tests are downloaded when needed and aren't part of this repository. Blood's own repository has a sort among its examples, also called bsort. This one is unrelated and was written without looking at its code.
