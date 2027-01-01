#!/usr/bin/env python3
"""MainBoardMerge5 hand step, KiCad's bundled Python: take out vias that DRC calls dangling, by net and KiCad position,
in place. A via is taken out only if no pad of its net touches it and the tracks of its net that touch it (end or
mid-segment) are all on one layer, so it joins nothing across layers (they still meet each other):
    rmvia.py <board> NET@x,y [NET@x,y ...]        (KiCad mm, as DRC prints them)
"""
import sys

import pcbnew as p

b = p.LoadBoard(sys.argv[1])
tol = p.FromMM(0.01)
for spec in sys.argv[2:]:
    net, _, xy = spec.partition("@")
    x, y = (p.FromMM(float(v)) for v in xy.split(","))
    vias = [t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and t.GetNetname().split("/")[-1] == net and
            abs(t.GetPosition().x - x) < tol and abs(t.GetPosition().y - y) < tol]
    if len(vias) != 1:
        sys.exit("%s: %d vias found" % (spec, len(vias)))
    v = vias[0]
    r = v.GetWidth(p.F_Cu) // 2
    q = v.GetPosition()
    ends = [t for t in b.GetTracks() if t.Type() != p.PCB_VIA_T and t.GetNetCode() == v.GetNetCode() and
            t.HitTest(q, r)]                    # any track of its net touching it, end or mid-segment
    pads = [pd for f in b.GetFootprints() for pd in f.Pads() if pd.GetNetCode() == v.GetNetCode() and pd.HitTest(q, r)]
    if pads or len({t.GetLayer() for t in ends}) > 1:
        sys.exit("%s: not dangling (%d tracks on %d layers, %d pads on it)" % (
            spec, len(ends), len({t.GetLayer() for t in ends}), len(pads)))
    b.Remove(v)
    print("%s: via taken out (%d tracks touched it, one layer)" % (spec, len(ends)))
p.SaveBoard(sys.argv[1], b)
