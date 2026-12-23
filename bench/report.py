#!/usr/bin/env python3
"""Puts the results in bench/results/*.json, as written by bench.py, in charts and in the README, and
those in bench/results/rivals/*.json, one for each part, in a table there.

usage: bench/report.py
"""
import glob, html, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
README = os.path.join(HERE, "..", "README.md")
# Which machine the chart is about, and which cases: name and locale.
CHART = "linux-x64"
SHOWN = [("Whole lines", "en_US.UTF-8"), ("Whole lines", "C"), ("Words with many repeats", "en_US.UTF-8"), ("Unique words", "en_US.UTF-8"),
         ("Numbers", "en_US.UTF-8"), ("File sizes", "C"), ("Version numbers", "C"), ("Table by city, then amount", "en_US.UTF-8"),
         ("Log by status, size, client", "en_US.UTF-8"), ("Count words, most frequent first", "en_US.UTF-8"), ("Whole lines, 100 MB of memory", "C")]
# What the table of other programs shows: name, locale and heading.
COMPARED = [("Whole lines", "C", "Lines"), ("Whole lines, one thread", "C", "Lines, one thread"), ("Whole lines, 100 MB of memory", "C", "Lines, 100 MB"),
            ("Numbers", "C", "`-n`"), ("File sizes", "C", "`-h`"), ("Version numbers", "C", "`-V`"), ("Whole lines", "en_US.UTF-8", "Lines, en_US"),
            ("Table by city, then amount", "en_US.UTF-8", "Two keys, en_US"), ("200 runs on three lines", "en_US.UTF-8", "Three lines, 200 runs")]
RIVALS = {"blood-example": ("Blood's own example", "https://github.com/anomalyco/blood/tree/v0.0.19/apps/bsort"),
          "gnu-9.12": ("GNU sort 9.12", "https://www.gnu.org/software/coreutils/"),
          "uutils-0.13": ("uutils 0.13", "https://github.com/uutils/coreutils"),
          "claude-rewrite": ("claude-rewrites-gnu-sort", "https://github.com/rockingshan/claude-rewrites-gnu-sort"),
          "fcoreutils-0.22": ("fcoreutils 0.22", "https://crates.io/crates/fcoreutils"),
          "rust_sort-1.0.5": ("gnu-sort 1.0.5", "https://crates.io/crates/gnu-sort"),
          "dogfish-0.1": ("gnu-dogfish", "https://github.com/oddurs/gnu-dogfish"),
          "gsort-0.6.1": ("gsort 0.6.1", "https://crates.io/crates/gsort"),
          "rank-0.1": ("rank", "https://github.com/tenseleyFlow/rank"),
          "zsort": ("zsort", "https://github.com/andrezaiats/zsort")}
# Colors: surface, text, lesser text, line, GNU, bsort.
MODES = {"light": ("#ffffff", "#191919", "#666666", "#e6e6e6", "#b3b3b3", "#257de0"),
         "dark": ("#0d1117", "#efefef", "#9c9c9c", "#2b3038", "#6b6b6b", "#338ced")}
SANS = "-apple-system, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def bar(x, y, w, h, color):
    """Square where it starts, round where it ends."""
    r = min(4, w / 2, h / 2)
    return f'<path d="M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z" fill="{color}"/>'


def chart(cases, mode):
    surface, ink, soft, line, gray, blue = MODES[mode]
    left, right, top, row, width = 312, 76, 56, 46, 860
    most = max(c["gnu"]["wall"] for c in cases)
    span = width - left - right - 56
    at = lambda seconds: seconds / most * span
    height = top + row * len(cases)
    text = lambda x, y, s, color=ink, size=13, extra="": f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" {extra}>{html.escape(s)}</text>'
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{SANS}" role="img" '
           f'aria-label="Seconds that GNU sort and bsort take, for {len(cases)} tasks">', f'<rect width="{width}" height="{height}" fill="{surface}"/>']
    for x, color, name in ((left, gray, "GNU sort"), (left + 96, blue, "bsort")):
        out += [f'<rect x="{x}" y="19" width="12" height="12" rx="3" fill="{color}"/>', text(x + 18, 30, name)]
    out.append(text(width - 8, 30, "Faster", soft, 13, 'text-anchor="end"'))
    for i, c in enumerate(cases):
        y = top + i * row
        locale = "" if c["locale"] == "C" else " · en_US"
        out += [text(8, y + 11, c["name"], ink, 14, 'font-weight="600"'), text(8, y + 28, command(c) + locale, soft, 11.5, f'font-family="{MONO}"')]
        for tool, dy, color in (("gnu", 0, gray), ("bsort", 15, blue)):
            w = max(at(c[tool]["wall"]), 3)
            out += [bar(left, y + dy, w, 13, color), text(f"{left + w + 6:.1f}", y + dy + 10.5, f"{c[tool]['wall']:.2f} s", soft, 11.5)]
        out.append(text(width - 8, y + 20, times(c), ink, 16, 'font-weight="600" text-anchor="end"'))
    out.append(f'<line x1="{left - 0.5}" x2="{left - 0.5}" y1="{top - 8}" y2="{height - 10}" stroke="{line}"/>')
    return "\n".join(out + ["</svg>", ""])


def command(c):
    """The command without its input."""
    first, *rest = c["command"].split(" | ")
    return " | ".join([first.rsplit(" ", 1)[0]] + rest)


def times(c, tool="wall"):
    return f"{c['gnu'][tool] / c['bsort'][tool]:.1f}×"


def fill(text, name, lines):
    """Replaces what is between two comments in the README."""
    begin, end = f"<!-- {name}: bench/report.py -->\n", f"\n<!-- end of {name} -->"
    head, rest = text.split(begin)
    return head + begin + "\n".join(lines) + end + rest.split(end)[1]


def compare(machine):
    """A row for each program: how many times as long as bsort it takes."""
    cases = {}
    for p in glob.glob(os.path.join(HERE, "results", "rivals", machine + "-*.json")):
        for c in json.load(open(p))["cases"]: cases[c["name"], c["locale"]] = c
    lines = ["| | " + " | ".join(h for _, _, h in COMPARED) + " |", "|---|" + "---:|" * len(COMPARED)]
    for name, (title, link) in RIVALS.items():
        cells = []
        for *key, _ in COMPARED:
            c = cases[tuple(key)]
            x = c["others"].get(name, "fails")
            ratio = None if isinstance(x, str) else x["wall"] / c["bsort"]["wall"]
            cells.append("✗" if ratio is None else f"**{ratio:.2f}×**" if ratio < 0.995 else f"{ratio:.1f}×")
        lines.append(f"| [{title}]({link}) | " + " | ".join(cells) + " |")
    return lines


def main():
    results = {os.path.basename(p)[:-5]: json.load(open(p)) for p in sorted(glob.glob(os.path.join(HERE, "results", "*.json")))}
    find = lambda name, locale: next(c for c in results[CHART]["cases"] if (c["name"], c["locale"]) == (name, locale))
    for mode in MODES:
        with open(os.path.join(HERE, "results", f"chart-{mode}.svg"), "w") as f: f.write(chart([find(*s) for s in SHOWN], mode))
    order = sorted(results, key=["linux-x64", "linux-arm64", "macos-arm64"].index)
    lines = ["| | Options | Locale | " + " | ".join(order) + " |", "|---|---|---|" + "---:|" * len(order)]
    for i, c in enumerate(results[order[0]]["cases"]):
        options = command(c) if "|" in command(c) else command(c).removeprefix("sort").strip()
        cells = [times(x) for x in (results[n]["cases"][i] for n in order)]
        lines.append(f"| {c['name']} | {'`' + options.replace('|', chr(92) + '|') + '`' if options else ''} | {c['locale'].split('.')[0]} | " + " | ".join(cells) + " |")
    text = fill(open(README).read(), "results", lines)
    text = fill(text, "rivals", compare(CHART))
    with open(README, "w") as f: f.write(text)


main()
