#!/usr/bin/env python3
"""Unrouted length from a DRC report (a copy of the step 4 scratch's unr.py): the sum of the straight-line lengths of
DRC's unconnected items, then in brackets the same without the Zio socket pads. Plain python3:

    freeroute2_unrouted.py <drc.rpt or drc.json>
"""
import math
import re
import sys

if sys.argv[1].endswith(".json"):
    import json
    u = json.load(open(sys.argv[1])).get("unconnected_items", [])
    tot = noz = 0
    for v in u:
        a, b = v["items"][0], v["items"][1]
        d = math.hypot(a["pos"]["x"] - b["pos"]["x"], a["pos"]["y"] - b["pos"]["y"])
        tot += d
        if not re.search(r" of J150[1-4]", a["description"] + b["description"]):
            noz += d
    print("unrouted: %d unconnected items, %.0f (%.0f) mm" % (len(u), tot, noz))
    sys.exit(0)
t = open(sys.argv[1]).read().split("\n")
tot = noz = 0
n = 0
for i, l in enumerate(t):
    if l.startswith("[unconnected_items]"):
        a, b = t[i + 2], t[i + 3]
        pa = [float(x) for x in re.findall(r"@\(([-\d.]+) mm, ([-\d.]+) mm\)", a)[0]]
        pb = [float(x) for x in re.findall(r"@\(([-\d.]+) mm, ([-\d.]+) mm\)", b)[0]]
        d = math.hypot(pa[0] - pb[0], pa[1] - pb[1])
        tot += d
        n += 1
        if not re.search(r" of J150[1-4]", a + b):
            noz += d
print("unrouted: %d unconnected items, %.0f (%.0f) mm" % (n, tot, noz))
