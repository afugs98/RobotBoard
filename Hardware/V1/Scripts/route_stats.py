#!/usr/bin/env python3
"""Routing-stage numbers for the report: track length and segment count per layer, vias by size, the routed length of
each R5 guarded net next to its placement tree (net_lengths.py, MST over pad centres), and per-net vias for them.

    route_stats.py [board]          # KiCad's bundled Python; reads only
"""
import os
import sys
from collections import Counter, defaultdict

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import route_board as RB      # noqa: E402
import net_lengths as NL      # noqa: E402

BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "RobotBoardV1.kicad_pcb")
b = p.LoadBoard(BOARD)
seg = Counter()
length = defaultdict(float)
vias = Counter()
per_net = defaultdict(float)
per_net_layer = defaultdict(lambda: defaultdict(float))
per_net_vias = Counter()
for t in b.GetTracks():
    n = RB.short(t.GetNetname())
    if t.Type() == p.PCB_VIA_T:
        vias["%.1f/%.1f" % (p.ToMM(t.GetWidth(p.F_Cu)), p.ToMM(t.GetDrillValue()))] += 1
        per_net_vias[n] += 1
        continue
    L = b.GetLayerName(t.GetLayer())
    seg[L] += 1
    length[L] += p.ToMM(t.GetLength())
    per_net[n] += p.ToMM(t.GetLength())
    per_net_layer[n][L] += p.ToMM(t.GetLength())
print("tracks: %s" % "; ".join("%s %d segments, %.0f mm" % (L, seg[L], length[L]) for L in sorted(seg)))
print("vias: %d (%s)" % (sum(vias.values()), ", ".join("%s mm: %d" % kv for kv in sorted(vias.items()))))
print("guarded nets (R5): routed length vs the placement tree (MST over pad centres)")
trees = {n: L for n, L, _ in NL.lengths(b, sorted(RB.GUARDED))}
for n in sorted(RB.GUARDED):
    tree = trees.get(n)
    lay = ", ".join("%s %.1f" % (L, v) for L, v in sorted(per_net_layer[n].items()))
    print("   %-14s routed %6.1f mm (%s), vias %d%s" % (n, per_net[n], lay or "-", per_net_vias[n],
                                                        (", tree %.1f mm" % tree) if tree is not None else ""))
