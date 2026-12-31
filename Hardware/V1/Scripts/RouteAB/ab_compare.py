#!/usr/bin/env python3
"""RouteAB (2026-12-31): table and pairwise stuck-net differences from ab_measure.py's JSON files.

    ab_compare.py name=path/m.json [name=path/m.json ...] [--pairs=A:B,A:A2,...]      (any Python 3)
"""
import collections
import json
import sys

runs, pairs = {}, []
for a in sys.argv[1:]:
    if a.startswith("--pairs="):
        pairs = [tuple(x.split(":")) for x in a[8:].split(",")]
    else:
        k, v = a.split("=", 1)
        runs[k] = json.load(open(v))

print("| Run | Islands | Nets | Deferred | DRC unconnected | Wide copper >= 0.4 mm (mm) | Wide area (mm2) | Vias |")
print("|---|---|---|---|---|---|---|---|")
for k, m in runs.items():
    print("| %s | %d | %d | %d | %s | %.0f | %.0f | %d |" % (
        k, m["islands"], m["nets"], m["deferred"], m.get("drc_unconnected", "-"), m["wide_total_mm"],
        m.get("wide_area_mm2", 0), m["vias"]))


def isl(m):
    return collections.Counter(s["net"] for s in m["stuck"])


print()
for a, b in pairs:
    ia, ib = isl(runs[a]), isl(runs[b])
    na, nb = set(ia), set(ib)
    oa, ob, both = sorted(na - nb), sorted(nb - na), na & nb
    print("### %s vs %s" % (a, b))
    print("- stuck in both: %d nets (%d vs %d islands); Jaccard %.2f" % (
        len(both), sum(ia[n] for n in both), sum(ib[n] for n in both), len(both) / max(1, len(na | nb))))
    print("- stuck only in %s: %d nets, %d islands: %s" % (a, len(oa), sum(ia[n] for n in oa),
                                                         ", ".join("%s%s" % (n, "" if ia[n] == 1 else " (%d)" % ia[n]) for n in oa)))
    print("- stuck only in %s: %d nets, %d islands: %s" % (b, len(ob), sum(ib[n] for n in ob),
                                                         ", ".join("%s%s" % (n, "" if ib[n] == 1 else " (%d)" % ib[n]) for n in ob)))
    print()
