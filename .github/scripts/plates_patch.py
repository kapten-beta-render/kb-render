#!/usr/bin/env python3
"""Switch the overlay layers off in a copy of the episode page.

Adds one style block to index.html that hides the caption layer (#cap), the
title mark (#mark) and the gold dash above the caption (#text::before). Every
diegetic element stays: the letter writing, the plaque and the name cards
(#prop1) are objects in the world, and the floor-arch row is canvas set
dressing.

Only ever run this against a throwaway copy. It refuses a file that already
carries the marker, so a second pass cannot silently stack rules.
"""
import sys

MARKER = "plates: overlays off"
STYLE = (
    "<style>/* " + MARKER + " */"
    "#cap{display:none!important}"
    "#mark{display:none!important}"
    "#text::before{display:none!important}"
    "</style>"
)


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: plates_patch.py <path to index.html>")
    path = sys.argv[1]
    with open(path, encoding="utf-8") as fh:
        html = fh.read()
    if MARKER in html:
        sys.exit("already patched")
    if "</head>" not in html:
        sys.exit("index.html has no </head>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html.replace("</head>", STYLE + "</head>", 1))
    print("patched: caption layer, title mark and the dash are off; props and arches untouched")


if __name__ == "__main__":
    main()
