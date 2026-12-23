# bsort

GNU `sort`, rewritten from scratch in [Blood](https://blood-lang.org). Same options, same output, less waiting.

Work in progress: in-memory sorting matches GNU `sort` for every ordering option and locale tested so far. Checking (`-c`), merging (`-m`), `--debug` and files larger than memory are next, then releases and benchmarks.

## Build

Needs [Blood](https://blood-lang.org) 0.0.19 and Clang 16 or newer.

```sh
blood build --release -o bsort
```

## Test

```sh
blood test                    # unit tests
tests/fuzz.py ./bsort         # random command lines, compared with the system's GNU sort
```

## License

MIT
