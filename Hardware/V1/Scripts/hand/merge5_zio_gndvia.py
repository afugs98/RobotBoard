#!/usr/bin/env python3
"""MainBoardMerge5 step 2, after the Zio run: the run's new EXP_ENC2_A via at (304.48, 99.42) (KiCad mm), beside
EXP_ENC1_B's two vias, choked the In1 GND fill round D2115.2's GND via at (303.82, 99.97), so D2115.2.2 lost the
plane (check_routing JOINED: GND). Plane copper may not move in step 2, and the signal via has no clear spot that
frees the fill (4 clear spots within 2 mm, none does), so this adds copper only: a second GND via, with an F.Cu stub
from the pad's centre as wide as the old one, at the nearest spot on a 0.05 mm grid within 2 mm where the via clears
every other net's track, via and pad by 0.20 mm on all four layers, the stub clears them by 0.20 mm on F.Cu, the via
keeps 0.05 mm off every SMD pad (VIP), and after a refill the pad is on the GND plane. The old via and stub stay. No
copper moves. In place:

    merge5_zio_gndvia.py <board>
"""
import math
import sys

import pcbnew as p

B = sys.argv[1]
F, mm = p.FromMM, p.ToMM
b = p.LoadBoard(B)
gnd = [c for c, n in b.GetNetsByNetcode().items() if n.GetNetname().split("/")[-1] == "GND"][0]
pad = [q for q in b.FindFootprintByReference("D2115").Pads() if q.GetNumber() == "2"][0]
P = pad.GetPosition()
VO = p.VECTOR2I(F(303.82), F(99.97))
near = lambda a, q: (a - q).EuclideanNorm() < F(0.02)
old = [t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and t.GetNetCode() == gnd and near(t.GetPosition(), VO)][0]
ostub = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetNetCode() == gnd and
         (near(t.GetStart(), VO) or near(t.GetEnd(), VO))]
assert len(ostub) == 1
ostub = ostub[0]
LAYERS = (p.F_Cu, p.B_Cu, p.In1_Cu, p.In2_Cu)
others = [it for it in list(b.GetTracks()) + [q for f in b.GetFootprints() for q in f.Pads()]
          if it.GetNetCode() != gnd and (it.GetPosition() - P).EuclideanNorm() < F(8)]
smd = [q for f in b.GetFootprints() for q in f.Pads() if q.GetAttribute() == p.PAD_ATTRIB_SMD and
       (q.GetPosition() - P).EuclideanNorm() < F(4)]
R = int(old.GetWidth(p.F_Cu) // 2)


def clear(x, y):
    NV = p.VECTOR2I(F(x), F(y))
    c = p.SHAPE_CIRCLE(NV, R)
    for q in smd:
        L = p.F_Cu if q.IsOnLayer(p.F_Cu) else p.B_Cu
        if q.GetEffectiveShape(L).Collide(c, F(0.05)):
            return False
    s = p.SHAPE_SEGMENT(P, NV, ostub.GetWidth())
    for it in others:
        for L in LAYERS:
            if it.IsOnLayer(L) and it.GetEffectiveShape(L).Collide(c, F(0.20)):
                return False
        if it.IsOnLayer(p.F_Cu) and it.GetEffectiveShape(p.F_Cu).Collide(s, F(0.20)):
            return False
    return True


cands = sorted(((i * 0.05, j * 0.05) for i in range(-40, 41) for j in range(-40, 41)
                if 0.3 <= math.hypot(i * 0.05, j * 0.05) <= 2.0), key=lambda d: math.hypot(*d))
px, py = mm(P.x), mm(P.y)
filler = p.ZONE_FILLER(b)
for dx, dy in cands:
    x, y = px + dx, py + dy
    if not clear(x, y):
        continue
    NV = p.VECTOR2I(F(x), F(y))
    v = p.PCB_VIA(b)
    v.SetPosition(NV)
    v.SetWidth(old.GetWidth(p.F_Cu))
    v.SetDrill(old.GetDrill())
    v.SetLayerPair(p.F_Cu, p.B_Cu)
    v.SetNetCode(gnd)
    t = p.PCB_TRACK(b)
    t.SetStart(P)
    t.SetEnd(NV)
    t.SetWidth(ostub.GetWidth())
    t.SetLayer(p.F_Cu)
    t.SetNetCode(gnd)
    b.Add(v)
    b.Add(t)
    filler.Fill(b.Zones())
    b.BuildConnectivity()
    if any(it.Type() == p.PCB_ZONE_T and it.GetNetCode() == gnd for it in b.GetConnectivity().GetConnectedItems(pad)):
        print("D2115.2: second GND via at (%.2f, %.2f) (%.2f mm from the pad), %.2f mm F.Cu stub; 0.20 mm clear of "
              "other nets; the pad is on the GND plane again" % (x, y, math.hypot(dx, dy), mm(ostub.GetWidth())))
        b.Save(B)
        sys.exit(0)
    b.Remove(t)
    b.Remove(v)
raise SystemExit("no spot found")
