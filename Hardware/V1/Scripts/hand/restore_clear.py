#!/usr/bin/env python3
"""MainBoardMerge5 1b, hand step: put some nets' old tracks and vias back from another board of the same placement,
but only the items that clear every other net's copper on this board (tracks, vias, pads; 0.15 mm, or 0.25 mm when
either side is a Field24 net). The rest stays out, so the nets come back in pieces; a route_board --only run then
joins the pieces. KiCad mm:

    restore_clear.py <SRC board> <DST board> <OUT board> NET[,NET...]

Used for CHG_INH_RAW and PR_PWM_R: ripchains took them out to clear CON_AUX_RAW's way at Field24 clearance, and the
router can't draw them again from nothing (J801.1 and R1817.2 fail even routed first).
"""
import os
import sys

import pcbnew as p

SRC, DST, OUT = sys.argv[1:4]
NETS = sys.argv[4].split(",")
# the Field24 nets: layout_placement.FIELD_NETS (that file is exec'd by build_layout, not importable)
_src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "layout_placement.py")).read()
_i = _src.index("FIELD_NETS = [")
FIELD_NETS = eval(_src[_i + len("FIELD_NETS = "):_src.index("]", _i) + 1])

s, d = p.LoadBoard(SRC), p.LoadBoard(DST)


def sh(x):
    return x.GetNetname().split("/")[-1]


obst = [t for t in d.GetTracks() if sh(t) not in NETS]
obst += [pd for fp in d.GetFootprints() for pd in fp.Pads() if sh(pd) not in NETS]
gone = [t for t in d.GetTracks() if sh(t) in NETS]
trash = []
for t in gone:
    d.Remove(t)
    trash.append(t)
kept = skipped = 0
why = {}
for t in s.GetTracks():
    if sh(t) not in NETS:
        continue
    lays = [p.F_Cu, p.B_Cu] if t.Type() == p.PCB_VIA_T else [t.GetLayer()]
    bad = None
    bb = t.GetBoundingBox()
    bb.Inflate(p.FromMM(0.5))
    for o in obst:
        if not o.GetBoundingBox().Intersects(bb) or o.GetNetCode() == 0 and o.Type() != p.PCB_PAD_T:
            continue
        clr = 0.25 if (sh(o) in FIELD_NETS or sh(t) in FIELD_NETS) else 0.15
        for L in lays:
            if not o.IsOnLayer(L):
                continue
            if t.GetEffectiveShape(L).Collide(o.GetEffectiveShape(L), p.FromMM(clr) - 1):
                bad = sh(o) or "pad"
                break
        if bad:
            break
    if bad:
        skipped += 1
        why[bad] = why.get(bad, 0) + 1
        continue
    c = t.Duplicate()
    c.SetNet(d.FindNet(t.GetNetname()))
    d.Add(c)
    kept += 1
print("took out %d items; put back %d old items, left out %d that meet: %s" % (
    len(trash), kept, skipped, ", ".join("%s %d" % kv for kv in sorted(why.items()))))
p.ZONE_FILLER(d).Fill(d.Zones())
p.SaveBoard(OUT, d)
