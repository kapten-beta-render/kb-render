#!/usr/bin/env python3
"""Parse the hf-plates 'ranges' input into a matrix.

Reads the workflow event payload for the input, converts each "start-end" window
in seconds to frames at 30 fps, checks it against the plan total, and appends a
`ranges=` JSON line to the file named on the command line (GITHUB_OUTPUT).

Prints window indices and frame counts only: no scene names, no project path.
"""
import json
import os
import re
import sys


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: plates_parse.py <github_output_path>")
    project = os.environ["PROJECT"]
    plan_path = os.path.join("_assets", project, "segments", "plan.json")
    plan = json.load(open(plan_path, encoding="utf-8"))
    total = plan[-1][1]

    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as fh:
        raw = json.load(fh)["inputs"]["ranges"]

    windows = []
    for i, part in enumerate(p.strip() for p in raw.split(",") if p.strip()):
        m = re.fullmatch(r"(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)", part)
        if not m:
            sys.exit(f'window {i} is not "start-end" in seconds: {part!r}')
        first = round(float(m.group(1)) * 30)
        last = round(float(m.group(2)) * 30)
        if not 0 <= first < last <= total:
            sys.exit(f"window {i} is outside the plan: {first}..{last} of {total}")
        windows.append({"i": i, "first": first, "last": last})

    if not windows:
        sys.exit("no windows given")

    for w in windows:
        print(f"window {w['i']}: frames {w['first']}..{w['last']} ({w['last'] - w['first']} frames)")
    print(f"windows: {len(windows)}, frames: {sum(w['last'] - w['first'] for w in windows)}")

    with open(sys.argv[1], "a", encoding="utf-8") as fh:
        fh.write("ranges=" + json.dumps(windows) + "\n")


if __name__ == "__main__":
    main()
