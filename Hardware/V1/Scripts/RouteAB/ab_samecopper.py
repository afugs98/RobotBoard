#!/usr/bin/env python3
"""RouteAB: are two routed boards the same copper? Compares tracks and vias as multisets (uuids and order ignored).

    ab_samecopper.py a.kicad_pcb b.kicad_pcb        (any Python 3; reads text only)
"""
import collections
import re
import sys


def items(path):
    s = open(path).read()
    out = collections.Counter()
    for m in re.finditer(r"\n\t\((segment|via|arc)\b(.*?)\n\t\)", s, re.S):
        body = re.sub(r'\(uuid "[^"]*"\)', "", m.group(2))
        body = re.sub(r"\s+", " ", body).strip()
        if m.group(1) == "segment":   # a track is the same either way round
            st = re.search(r"\(start ([^)]*)\)", body).group(1)
            en = re.search(r"\(end ([^)]*)\)", body).group(1)
            a, b = sorted((st, en))
            body = re.sub(r"\(start [^)]*\) \(end [^)]*\)", "(ends %s | %s)" % (a, b), body)
        out[(m.group(1), body)] += 1
    return out


a, b = items(sys.argv[1]), items(sys.argv[2])
print("a: %d items, b: %d items; only in a: %d, only in b: %d" % (
    sum(a.values()), sum(b.values()), sum((a - b).values()), sum((b - a).values())))
print("SAME COPPER" if a == b else "DIFFERENT COPPER")
