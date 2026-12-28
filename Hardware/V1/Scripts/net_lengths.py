#!/usr/bin/env python3
"""MainBoardPlacement fix pass (2026-12-28): the straight-line length of nets on a placed (unrouted) board.

    net_lengths.py <board.kicad_pcb> NET [NET ...]        (KiCad's bundled Python: needs pcbnew)

For each net: the minimum spanning tree over its pad centres (what the ratsnest shows), in mm, plus the pads it
joins. A routed track is longer (typically 1.2-1.5x the tree); the tree is what placement decides. A net name may be
given without its sheet path. Prints "-" for a net that isn't on the board.
"""
import math
import sys

import pcbnew as p


def pads_by_net(board):
    out = {}
    for fp in board.GetFootprints():
        for pd in fp.Pads():
            n = str(pd.GetNetname())
            if not n:
                continue
            c = pd.GetPosition()
            out.setdefault(n.split("/")[-1], []).append((fp.GetReference(), str(pd.GetNumber()),
                                                         p.ToMM(c.x), p.ToMM(c.y)))
    return out


def mst(points):
    """Prim's algorithm on the complete graph of points (x, y); returns the total length."""
    if len(points) < 2:
        return 0.0
    left = list(range(1, len(points)))
    best = {i: math.hypot(points[i][0] - points[0][0], points[i][1] - points[0][1]) for i in left}
    total = 0.0
    while left:
        i = min(left, key=lambda k: best[k])
        total += best[i]
        left.remove(i)
        for k in left:
            d = math.hypot(points[k][0] - points[i][0], points[k][1] - points[i][1])
            if d < best[k]:
                best[k] = d
    return total


def lengths(board, nets):
    pbn = pads_by_net(board)
    rows = []
    for n in nets:
        pads = pbn.get(n)
        if not pads:
            rows.append((n, None, []))
            continue
        rows.append((n, mst([(x, y) for _, _, x, y in pads]), sorted({"%s.%s" % (r, k) for r, k, _, _ in pads})))
    return rows


if __name__ == "__main__":
    b = p.LoadBoard(sys.argv[1])
    for n, L, pads in lengths(b, sys.argv[2:]):
        print("%-16s %8s  %s" % (n, "-" if L is None else "%.1f" % L, " ".join(pads)))
