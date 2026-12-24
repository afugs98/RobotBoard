#!/usr/bin/env python3
"""List every place a routed track crosses another net's power pour (a cut in that pour), for the checker's heat
re-run. Run with KiCad's bundled Python:

  .../Python.framework/Versions/Current/bin/python3 Scripts/route_cuts.py ROUTED.kicad_pcb [UNROUTED.kicad_pcb] [out.tsv]

A cut is a run of track (or a via) lying inside the outline of a higher-priority pour of a different power net
(VBUS, BUS-, the phases, LSS) on the same layer. The slot it makes in the pour is the track width plus the zone's
clearance on each side (0.4 mm, build_layout.py). "FET area" marks cuts within 1.5 mm of a FET footprint or in
the FET row (y 58.85-84.6), where the checker's heat model has its copper.

Given the unrouted board too (build_layout.py's output), it also compares the filled copper of every power and
GND pour before and after routing (both boards refilled here), which catches what the cut list can't: a pour
pulled back from a track that runs beside it rather than through it.
"""
import os
import sys

import numpy as np
import pcbnew as p

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_board as RB  # noqa: E402

ZONE_CLR = 0.4
STEP = 0.05


def main():
    path = sys.argv[1]
    base = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2].endswith(".kicad_pcb") else None
    out = ([a for a in sys.argv[2:] if not a.endswith(".kicad_pcb")] or [None])[0]
    board = p.LoadBoard(path)
    M = RB.Model(board)
    fets = []
    for fp in board.GetFootprints():
        if fp.GetReference().startswith("Q"):
            bb = fp.GetBoundingBox(False)
            fets.append((p.ToMM(bb.GetX()) - 1.5, p.ToMM(bb.GetY()) - 1.5,
                         p.ToMM(bb.GetRight()) + 1.5, p.ToMM(bb.GetBottom()) + 1.5))

    def fet_area(x, y):
        return 58.85 <= y <= 84.6 or any(a <= x <= c and b <= y <= d for a, b, c, d in fets)

    rows = []
    for t in board.GetTracks():
        net = t.GetNetCode()
        if t.Type() == p.PCB_VIA_T:
            x, y = p.ToMM(t.GetPosition().x), p.ToMM(t.GetPosition().y)
            j, i = int(y / RB.RES), int(x / RB.RES)
            for li, L in enumerate(RB.LAYS):
                e = int(M.eff[li][j, i])
                if e in M.power and e != net:
                    rows.append((M.nets.get(net, "?"), "via " + board.GetLayerName(L), M.nets[e], x, y, x, y, 0.0,
                                 RB.VIA_D + 2 * ZONE_CLR, fet_area(x, y)))
            continue
        L = t.GetLayer()
        if L not in RB.LAYS:
            continue
        li = RB.LAYS.index(L)
        x0, y0 = p.ToMM(t.GetStart().x), p.ToMM(t.GetStart().y)
        x1, y1 = p.ToMM(t.GetEnd().x), p.ToMM(t.GetEnd().y)
        n = max(int(np.hypot(x1 - x0, y1 - y0) / STEP), 1)
        run = None
        for k in range(n + 1):
            x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            e = int(M.eff[li][int(y / RB.RES), int(x / RB.RES)])
            hit = e if (e in M.power and e != net) else 0
            if run and (hit != run[0] or k == n):
                ex, ey = (x, y) if hit == run[0] else (xp, yp)
                rows.append((M.nets.get(net, "?"), board.GetLayerName(L), M.nets[run[0]], run[1], run[2], ex, ey,
                             float(np.hypot(ex - run[1], ey - run[2])), p.ToMM(t.GetWidth()) + 2 * ZONE_CLR,
                             fet_area(run[1], run[2]) or fet_area(ex, ey)))
                run = None
            if hit and run is None:
                run = (hit, x, y)
            xp, yp = x, y
    rows.sort(key=lambda r: (r[2], r[1], r[0]))
    lines = ["net\tlayer\tpour\tx0\ty0\tx1\ty1\tlength_mm\tslot_mm\tfet_area"]
    for r in rows:
        lines.append("%s\t%s\t%s\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\t%s" % (r[:9] + ("yes" if r[9] else "no",)))
    tot = {}
    for r in rows:
        k = (r[2], r[1].replace("via ", ""))
        tot[k] = tot.get(k, 0.0) + r[7] * r[8] + (r[8] ** 2 * 0.785 if r[1].startswith("via") else 0)
    lines.append("")
    lines.append("# copper removed from each pour, mm^2 (slot length x width; via antipads as discs)")
    for k in sorted(tot):
        lines.append("# %s on %s: %.1f mm^2" % (k[0], k[1], tot[k]))
    if base:
        def areas(b):
            p.ZONE_FILLER(b).Fill(b.Zones())
            a = {}
            for z in b.Zones():
                if z.GetIsRuleArea():
                    continue
                for L in z.GetLayerSet().Seq():
                    k = (z.GetZoneName() or "?", b.GetLayerName(L), z.GetNetname().split("/")[-1])
                    a[k] = a.get(k, 0.0) + z.GetFilledPolysList(L).Area() / 1e12
            return a
        a0, a1 = areas(p.LoadBoard(base)), areas(board)
        lines.append("")
        lines.append("# filled copper per pour, unrouted -> routed (mm^2); only pours that changed by >= 0.5 mm^2")
        lines.append("# zone\tlayer\tnet\tunrouted\trouted\tchange")
        for k in sorted(set(a0) | set(a1), key=lambda k: (a1.get(k, 0) - a0.get(k, 0))):
            d = a1.get(k, 0) - a0.get(k, 0)
            if abs(d) >= 0.5:
                lines.append("%s\t%s\t%s\t%.1f\t%.1f\t%+.1f" % (k + (a0.get(k, 0), a1.get(k, 0), d)))
    txt = "\n".join(lines)
    print(txt)
    if out:
        open(out, "w").write(txt + "\n")


if __name__ == "__main__":
    main()
