#!/usr/bin/env python3
"""MainBoardRoute (2026-12-28): what the router left unjoined, read from the routed board itself.

    route_stuck.py <board.kicad_pcb> [out.tsv]          (KiCad's bundled Python: needs pcbnew)

For each net: its islands (KiCad connectivity, zone fills included). The deferred Zio socket stubs (islands of socket
pads only, route_board.is_socket_pad) are listed apart; a plane net's island that reaches its plane counts as joined.
Every other island beyond the first is one stuck connection. MainBoardRouteSmall: islands come from tracks and
vias too (route_rules.stuck_of, the corrected count: an anchor via joined to nothing is a stuck island, listed
"(no pad)"); the main island is the one with the most pads. Prints the counts by routing group and by sheet, and
writes one line per stuck island (net, group, sheets, pads, board-mm box) to out.tsv if given.
"""
import collections
import os
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:]]
BOARD = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else None
sys.argv = [sys.argv[0], "--board=" + BOARD]   # route_board reads its options at import
sys.path.insert(0, HERE)
import route_board as RB    # noqa: E402

b = p.LoadBoard(BOARD)
p.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity()


import route_rules as RR    # noqa: E402  (MainBoardRouteSmall: the same count as check_routing's ISLANDS)

M = RR.model(b)
stuck, deferred = [], []
for net, groups in RR.all_islands(M).items():
    name = M.nets[net]
    st, de = RR.stuck_of(M, net, groups)
    deferred += [(name, g) for g in de]
    for g in st:
        pads = sorted(RR.pad_name(it) for it in g if it.Type() == p.PCB_PAD_T)
        stuck.append((name, RB.group(M.full[net]), sorted(RB.NET_SHEETS.get(name, ())), pads or ["(no pad)"],
                      RR.where(g)))

print("stuck islands: %d on %d nets" % (len(stuck), len({s[0] for s in stuck})))
print("by group: %s" % ", ".join("%s: %d" % kv for kv in sorted(collections.Counter(s[1] for s in stuck).items())))
sc = collections.Counter(sh for s in stuck for sh in (s[2] or ["-"]))
print("by sheet: %s" % ", ".join("%s: %d" % kv for kv in sc.most_common()))
print("deferred socket stubs: %d" % len(deferred))
if OUT:
    with open(OUT, "w") as f:
        f.write("net\tgroup\tsheets\tpads\tbox (board mm)\n")
        for name, g, sh, pads, box in stuck:
            f.write("%s\t%s\t%s\t%s\t%s\n" % (name, g, ",".join(sh), " ".join(pads), box))
    print("wrote %s" % OUT)
