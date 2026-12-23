# bsort

GNU `sort`, rewritten from scratch in [Blood](https://blood-lang.org). Same options, same output, 8 to 36 times faster on Linux.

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
  <img alt="Bar chart of the seconds GNU sort and bsort take for eleven tasks. bsort is 8 to 32 times faster, as in the table below." src="bench/results/chart-light.svg">
</picture>

How many times faster than GNU sort, on three machines:

<!-- results: bench/report.py -->
| | Options | Locale | linux-x64 | linux-arm64 | macos-arm64 |
|---|---|---|---:|---:|---:|
| Whole lines |  | C | 16.3× | 20.6× | 12.5× |
| Whole lines |  | en_US | 31.5× | 35.7× | 62.1× |
| Whole lines, one thread | `--parallel=1` | C | 12.9× | 12.5× | 10.2× |
| Whole lines, 100 MB of memory | `-S 100M` | C | 8.1× | 11.2× | 7.7× |
| Words with many repeats |  | C | 11.2× | 15.8× | 11.2× |
| Words with many repeats |  | en_US | 15.1× | 15.3× | 31.3× |
| Unique words | `-u` | en_US | 16.1× | 16.2× | 31.3× |
| Numbers | `-n` | C | 25.7× | 28.6× | 18.9× |
| Numbers | `-n` | en_US | 24.7× | 29.2× | 20.7× |
| File sizes | `-h` | C | 19.8× | 19.4× | 15.5× |
| Version numbers | `-V` | C | 18.0× | 14.6× | 24.4× |
| Table by city, then amount | `-t $'\t' -k3,3 -k4,4nr` | C | 24.4× | 21.9× | 22.6× |
| Table by city, then amount | `-t $'\t' -k3,3 -k4,4nr` | en_US | 24.6× | 21.4× | 29.1× |
| Log by status, size, client | `-k7,7n -k8,8nr -k1,1` | en_US | 25.6× | 24.0× | 26.9× |
| Count words, most frequent first | `sort \| uniq -c \| sort -rn` | en_US | 12.9× | 12.2× | 18.1× |
| 200 runs on three lines |  | en_US | 1.3× | 1.3× | 1.2× |
<!-- end of results -->

These are medians of five runs on GitHub's runners, which other people's jobs share: an AMD EPYC 9V45 and a Neoverse N2 with 4 cores each, and an Apple M1 with 3. On Linux, runs of the same thing were within 10% of each other, or 30% with the memory limit on arm64. The Mac was noisier: some runs took twice as long as others. Its `en_US` numbers are that high because text comparison in Apple's C library is slow. Both programs use all cores unless noted, print to `/dev/null`, and read files the system has cached. bsort needs a quarter to three quarters of the memory GNU sort does, except where that is capped or the input is tiny. The [full results](bench/results) have times, CPU use and memory.

On small inputs there is little to win: either takes about a millisecond.

### Other sorts

How long other programs take, as a multiple of bsort's time, on 4 x64 cores. In **bold** where they are faster. ✗ means that the output isn't what GNU sort prints, or that the program fails. Without a locale named it is C.

<!-- rivals: bench/report.py -->
| | Lines | Lines, one thread | Lines, 100 MB | `-n` | `-h` | `-V` | Lines, en_US | Two keys, en_US | Three lines, 200 runs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Blood's own example](https://github.com/anomalyco/blood/tree/v0.0.19/apps/bsort) | 1.1× | 1.1× | 1.5× | 1.2× | 1.4× | 1.1× | ✗ | 1.0× | 1.2× |
| [GNU sort 9.12](https://www.gnu.org/software/coreutils/) | 14.8× | 10.3× | 7.9× | 16.7× | 13.5× | 17.2× | 33.1× | 15.3× | **0.90×** |
| [uutils 0.13](https://github.com/uutils/coreutils) | 13.7× | 7.8× | 6.3× | 12.9× | 18.9× | 27.3× | 62.7× | 26.1× | 2.3× |
| [claude-rewrites-gnu-sort](https://github.com/rockingshan/claude-rewrites-gnu-sort) | 2.2× | 1.5× | 2.3× | 3.1× | 4.7× | 16.1× | ✗ | 10.4× | 1.2× |
| [fcoreutils 0.22](https://crates.io/crates/fcoreutils) | 2.5× | 1.2× | 1.3× | 3.6× | 4.2× | 20.4× | ✗ | 13.6× | 1.5× |
| [gnu-sort 1.0.5](https://crates.io/crates/gnu-sort) | 20.6× | 5.1× | ✗ | 5.3× | ✗ | ✗ | 67.2× | ✗ | 1.1× |
| [gnu-dogfish](https://github.com/oddurs/gnu-dogfish) | 7.5× | 5.3× | 5.0× | 10.1× | 10.8× | 18.9× | ✗ | 14.0× | 1.6× |
| [gsort 0.6.1](https://crates.io/crates/gsort) | 14.0× | 7.6× | 7.4× | 67.0× | ✗ | ✗ | ✗ | ✗ | 1.7× |
| [rank](https://github.com/tenseleyFlow/rank) | 9.8× | 4.8× | 13.2× | 48.2× | 21.7× | 36.9× | 70.3× | 71.6× | **0.78×** |
| [zsort](https://github.com/andrezaiats/zsort) | 3.6× | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | **0.90×** |
<!-- end of rivals -->

fcoreutils and gnu-sort use more than one thread even when told not to, and fcoreutils, gsort and rank hardly heed the memory limit. Blood's example orders text by its bytes in every locale, which is less work and happens to be right for the table.

On large inputs nothing beats bsort on x64, though Blood's example ties with it on numbers in `en_US`. On arm64, Blood's example is by 2 to 8% for one thread, versions and the table in `en_US`. On the Mac it is by 32% for one thread, where fcoreutils is by 5%, and by up to 9% for many repeats, numbers in `en_US` and that table. On tiny inputs, starting up is all there is, and a few programs do that up to a quarter faster. The numbers are in [bench/results/rivals](bench/results/rivals).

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
- With `-u`, repeats of lines that a thread has just seen are dropped before they take any sorting.
- Fields and line ends are found 64 bytes at a time. Numbers are read 16 digits at a time.
- A single file of 4 MB or more is mapped into memory instead of copied there.
- All cores split, sort and write at once. Inputs beyond the memory limit are sorted in pieces, written to temporary files and merged.

All of it is written in Blood: no C, no assembly. Blood's own library reaches files and threads through the system's C library, and bsort itself asks that for a few more things:

- the rules of the locale: `setlocale`, `nl_langinfo`, `strcoll` and `strxfrm`. On Linux, bsort makes its keys from glibc's tables. It calls `strcoll` once, to check them, and `strxfrm` for `-R` or where a locale has no tables. Apple doesn't share its tables, so on a Mac `strxfrm` makes the keys of most text in a locale
- which bytes are spaces, letters and so on, once at the start: `isspace`, `isblank`, `isprint`, `isalnum`, `toupper`
- how wide characters are, for `--debug`: `mbrtowc`, `wcwidth`, `iswcntrl`
- memory: `madvise` for huge pages on Linux, `sysconf` for how much a Mac has

[tests/pure.py](tests/pure.py) keeps it at that.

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
tests/pure.py                 # no C functions but those it lists
tests/errors.py               # the words for errors, against the C library's
```

## License

[MIT](LICENSE). The GNU tests are downloaded when needed and aren't part of this repository. Blood's own repository has a sort among its examples, also called bsort. This one is unrelated and was written without looking at its code.
