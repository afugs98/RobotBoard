#!/usr/bin/env python3
"""MainBoardSixLayerTrial (2026-12-31): the unrouted length a DRC report leaves, as KiCad's ratsnest draws it.

    unrouted_length.py <drc.rpt> [<drc.rpt> ...]      # any Python; reads only

For each [unconnected_items] entry, the straight distance between the two items KiCad names (its ratsnest line).
Printed: all entries, then without the ones that touch a Zio socket pad (J1502-J1505, the deferred stubs).
A straight line is a floor on the track each would need: real routes are longer (EST 1.2-1.5x).
"""
import math
import re
import sys

SOCK = re.compile(r"of J150[2-5]\b")
for path in sys.argv[1:]:
    txt = open(path).read().split("\n")
    tot = n = tot_ns = n_ns = 0
    for k, ln in enumerate(txt):
        if not ln.startswith("[unconnected_items]"):
            continue
        pts = []
        for ln2 in txt[k + 1:k + 5]:
            m = re.match(r"\s+@\(([-0-9.]+) mm, ([-0-9.]+) mm\): (.*)", ln2)
            if m:
                pts.append((float(m.group(1)), float(m.group(2)), m.group(3)))
        if len(pts) < 2:
            continue
        d = math.hypot(pts[0][0] - pts[1][0], pts[0][1] - pts[1][1])
        tot += d
        n += 1
        if not (SOCK.search(pts[0][2]) or SOCK.search(pts[1][2])):
            tot_ns += d
            n_ns += 1
    print("%s: %d unconnected, %.0f mm straight-line; without the Zio socket stubs %d, %.0f mm" % (
        path.split("/")[-1], n, tot, n_ns, tot_ns))
