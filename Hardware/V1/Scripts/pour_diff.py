#!/usr/bin/env python3
"""Job 0d.3b (CheckJob0d3 SHOULD 3): the pours of two boards, refilled the same way, side by side. KiCad's Python:

    $PY Scripts/pour_diff.py <before> <after> [--flag=20]

Each board is loaded from its path, every zone refilled with ZONE_FILLER, and never saved. Per zone and layer it
prints the filled area (mm2) and island count on both boards, and the change. A zone that loses more than --flag mm2
(default 20, the pour check's flag) or gains an island is marked FLAG, with each new island's box and area. The last
line is "pour_diff: N flagged". It always exits 0: it reports, the reviewer judges. After the checker's pours.py.
"""
import sys

import pcbnew as p


def fill(path):
    b = p.LoadBoard(path)
    p.ZONE_FILLER(b).Fill(b.Zones())
    out = {}
    for z in b.Zones():
        for L in z.GetLayerSet().CuStack():
            ps = z.GetFilledPolysList(L)
            isl = []
            for i in range(ps.OutlineCount()):
                o = ps.Outline(i)
                bb = o.BBox()
                isl.append((abs(o.Area()) / 1e12, (p.ToMM(bb.GetX()), p.ToMM(bb.GetY()), p.ToMM(bb.GetRight()),
                                                   p.ToMM(bb.GetBottom()))))
            k = (z.GetNetname().split("/")[-1], z.GetZoneName(), b.GetLayerName(L))
            a = sum(a_ for a_, _ in isl) - sum(abs(ps.Hole(i, h).Area()) / 1e12 for i in range(ps.OutlineCount())
                                               for h in range(ps.HoleCount(i)))
            out.setdefault(k, [0.0, []])
            out[k][0] += a
            out[k][1] += isl
    return out


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    flag = 20.0
    for a in argv[1:]:
        if a.startswith("--flag="):
            flag = float(a.split("=")[1])
    A, B = fill(args[0]), fill(args[1])
    nflag = 0
    print("%-14s %-24s %-6s %12s %12s %9s %7s" % ("net", "zone", "layer", "before mm2", "after mm2", "change", "islands"))
    for k in sorted(set(A) | set(B)):
        a, ia = A.get(k, [0.0, []])
        c, ic = B.get(k, [0.0, []])
        new = [x for x in ic if not any(abs(x[0] - y[0]) < 0.01 and all(abs(u - v) < 0.05 for u, v in zip(x[1], y[1]))
                                        for y in ia)]
        fl = (a - c) > flag or len(ic) > len(ia)
        nflag += fl
        print("%-14s %-24s %-6s %12.3f %12.3f %+9.3f %3d->%-3d%s" % (k[0], k[1][:24], k[2], a, c, c - a, len(ia),
                                                                   len(ic), "  FLAG" if fl else ""))
        if len(ic) > len(ia):
            for ar, bb in sorted(new)[:5]:
                print("      new or changed island %.3f mm2 at (%.2f-%.2f, %.2f-%.2f)" % (ar, bb[0], bb[2], bb[1],
                                                                                          bb[3]))
    print("pour_diff: %d flagged" % nflag)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
