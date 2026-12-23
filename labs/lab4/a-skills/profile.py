#!/usr/bin/env python3
"""Profile CSV files:  python3 profile.py [FILE ...]     (no file: every CSV in data/incoming/)

For each column it prints how many values are empty, how many distinct values there are, and the
"shapes" of the values: every digit becomes 9 and every letter becomes A, so 2026-12-01 has the shape
9999-99-99 and 01.12.2026 has the shape 99.99.9999. Two shapes in one column usually mean two formats.
It also reports repeated values in the first column, which is normally the key, within a file and,
when it profiles more than one file, across files, with the columns whose values differ.

Standard library only. It reads the files and writes nothing.
"""
import collections
import csv
import glob
import os
import re
import sys

MAX_SHAPES = 4      # shapes listed per column; the rest are counted
MAX_VALUES = 6      # a column with this many distinct values or fewer lists them


def shape(value):
    """Return the shape of a value: digits become 9, letters become A, runs of the same symbol collapse."""
    text = re.sub(r"[0-9]", "9", value)
    text = re.sub(r"[^\W\d_]", "A", text)
    return re.sub(r"(9)\1+|(A)\1+", lambda m: (m.group(1) or m.group(2)) * 2, text)


def profile(path):
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    if not rows:
        return [f"{os.path.basename(path)}: empty file"]
    header, data = rows[0], rows[1:]
    lines = [f"{os.path.basename(path)}: {len(data)} rows, {len(header)} columns"]
    widths = [len(row) for row in data if len(row) != len(header)]
    if widths:
        lines.append(f"  {len(widths)} rows do not have {len(header)} fields")
    width = max(len(name) for name in header)
    for index, name in enumerate(header):
        values = [row[index].strip() if index < len(row) else "" for row in data]
        filled = [value for value in values if value]
        empty = len(values) - len(filled)
        distinct = collections.Counter(filled)
        parts = [f"{len(distinct)} distinct"]
        if empty:
            parts.append(f"{empty} empty")
        if len(distinct) <= MAX_VALUES:
            parts.append("values " + ", ".join(f"{value} {count}" for value, count in distinct.most_common()))
        else:
            shapes = collections.Counter(shape(value) for value in filled)
            if len(shapes) > 1:
                listed = shapes.most_common(MAX_SHAPES)
                example = {s: next(v for v in filled if shape(v) == s) for s, _ in listed}
                text = ", ".join(f"{s} {count} (e.g. {example[s]})" for s, count in listed)
                more = len(shapes) - len(listed)
                parts.append(f"shapes {text}" + (f", {more} more" if more else ""))
        if index == 0:
            repeated = {value: count for value, count in distinct.items() if count > 1}
            if repeated:
                parts.append("REPEATED " + ", ".join(f"{value} x{count}" for value, count in sorted(repeated.items())))
        lines.append(f"  {name.ljust(width)}  " + "; ".join(parts))
    return lines


def across(paths):
    """Report keys (first column) that appear in more than one file, and which columns differ."""
    seen = collections.defaultdict(list)
    header = None
    for path in paths:
        try:
            with open(path, newline="", encoding="utf-8") as handle:
                rows = list(csv.reader(handle))
        except (OSError, UnicodeDecodeError, csv.Error):
            continue
        if not rows:
            continue
        header = header or rows[0]
        for row in rows[1:]:
            if row:
                seen[row[0].strip()].append((os.path.basename(path), row))
    lines = []
    for key, places in sorted(seen.items()):
        files = sorted({name for name, _ in places})
        if len(files) < 2:
            continue
        differ = [header[i] for i in range(1, len(header))
                  if len({row[i].strip() if i < len(row) else "" for _, row in places}) > 1]
        lines.append(f"  {header[0]} {key} in {', '.join(files)}"
                     + (f"; differs in {', '.join(differ)}" if differ else "; identical rows"))
    if lines:
        lines.insert(0, f"Across files: {len(lines)} keys appear in more than one file")
    return lines


def main(paths):
    if not paths:
        paths = sorted(glob.glob(os.path.join("data", "incoming", "*.csv")))
    if not paths:
        print("No CSV files given, and none found in data/incoming/.")
        return 1
    status = 0
    for path in paths:
        try:
            print("\n".join(profile(path)))
        except (OSError, UnicodeDecodeError, csv.Error) as error:
            print(f"{path}: cannot read it ({error})")
            status = 1
    if len(paths) > 1:
        print("\n".join(across(paths)))
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
