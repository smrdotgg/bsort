#!/usr/bin/env python3
"""Puts the results in bench/results/*.json, as written by bench.py, in charts and in the README.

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
# Colors: surface, text, lesser text, grid, GNU, bsort.
MODES = {"light": ("#ffffff", "#191919", "#666666", "#e6e6e6", "#b3b3b3", "#257de0"),
         "dark": ("#0d1117", "#efefef", "#9c9c9c", "#2b3038", "#6b6b6b", "#338ced")}
SANS = "-apple-system, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def bar(x, y, w, h, color):
    """Square where it starts, round where it ends."""
    r = min(4, w / 2, h / 2)
    return f'<path d="M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z" fill="{color}"/>'


def chart(cases, mode):
    surface, ink, soft, grid, gray, blue = MODES[mode]
    left, right, top, row, width = 312, 76, 62, 46, 860
    most = max(c["gnu"]["wall"] for c in cases)
    step = next(s for s in (0.5, 1, 2, 5, 10) if most / s <= 8)
    span = width - left - right - 44
    at = lambda seconds: seconds / most * span
    height = top + row * len(cases) + 34
    text = lambda x, y, s, color=ink, size=13, extra="": f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" {extra}>{html.escape(s)}</text>'
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{SANS}" role="img" '
           f'aria-label="Seconds that GNU sort and bsort take, for {len(cases)} tasks">', f'<rect width="{width}" height="{height}" fill="{surface}"/>']
    for x, color, name in ((left, gray, "GNU sort"), (left + 96, blue, "bsort")):
        out += [f'<rect x="{x}" y="19" width="12" height="12" rx="3" fill="{color}"/>', text(x + 18, 30, name)]
    out.append(text(width - 8, 30, "Faster", soft, 13, 'text-anchor="end"'))
    foot = top + row * len(cases)
    for i in range(int(most / step) + 1):
        x = left + at(i * step)
        out += [f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top - 14}" y2="{foot}" stroke="{grid}"/>', text(f"{x:.1f}", foot + 18, f"{i * step:g} s", soft, 12, 'text-anchor="middle"')]
    for i, c in enumerate(cases):
        y = top + i * row
        locale = "" if c["locale"] == "C" else " · en_US"
        out += [text(8, y + 11, c["name"], ink, 14, 'font-weight="600"'), text(8, y + 28, command(c) + locale, soft, 11.5, f'font-family="{MONO}"')]
        for tool, dy, color in (("gnu", 0, gray), ("bsort", 15, blue)):
            w = max(at(c[tool]["wall"]), 3)
            out += [bar(left, y + dy, w, 13, color), text(f"{left + w + 6:.1f}", y + dy + 10.5, f"{c[tool]['wall']:.2f}", soft, 11.5)]
        out.append(text(width - 8, y + 20, times(c), ink, 16, 'font-weight="600" text-anchor="end"'))
    return "\n".join(out + ["</svg>", ""])


def command(c):
    """The command without its input."""
    first, *rest = c["command"].split(" | ")
    return " | ".join([first.rsplit(" ", 1)[0]] + rest)


def times(c, tool="wall"):
    return f"{c['gnu'][tool] / c['bsort'][tool]:.1f}×"


def main():
    results = {os.path.basename(p)[:-5]: json.load(open(p)) for p in sorted(glob.glob(os.path.join(HERE, "results", "*.json")))}
    find = lambda name, locale: next(c for c in results[CHART]["cases"] if (c["name"], c["locale"]) == (name, locale))
    for mode in MODES:
        with open(os.path.join(HERE, "results", f"chart-{mode}.svg"), "w") as f: f.write(chart([find(*s) for s in SHOWN], mode))
    order = sorted(results, key=["linux-x64", "linux-arm64", "macos-arm64"].index)
    lines = ["| | Options | Locale | " + " | ".join(order) + " |", "|---|---|---|" + "---:|" * len(order)]
    for i, c in enumerate(results[order[0]]["cases"]):
        options = command(c).removeprefix("sort").strip()
        cells = [f"{times(x)}" for x in (results[n]["cases"][i] for n in order)]
        lines.append(f"| {c['name']} | {'`' + options.replace('|', chr(92) + '|') + '`' if options else ''} | {c['locale'].split('.')[0]} | " + " | ".join(cells) + " |")
    text = open(README).read()
    begin, end = "<!-- results: bench/report.py -->\n", "\n<!-- end of results -->"
    head, rest = text.split(begin)
    with open(README, "w") as f: f.write(head + begin + "\n".join(lines) + end + rest.split(end)[1])


main()
