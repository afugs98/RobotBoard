#!/usr/bin/env python3
"""MainBoardMerge5 1b, hand step after TRK_FUSED's 1.4 mm track: ESTOP_OK (U1701.4 to U1702.6) again. KiCad mm:

    merge5_fix1b_estopok.py <SRC board with the old ESTOP_OK> <board, in place>

TRK_FUSED's new track crosses ESTOP_OK's old F.Cu diagonal, and PR_VREF_L (routed again after the corridor was
cleared) took the old via spot under U1701; route_board then failed U1701.4 three times. By hand, probed clear with
rs/m5/probe.py (0.15 mm from every other net):
- U1701.4 (219.48, 169.69) up 0.15 mm on F.Cu to a 0.45/0.20 via at (219.60, 168.75), between pins 4 and 5;
- B.Cu 0.15 mm to (218.60, 167.20), (218.20, 165.60) (east of PR_VREF_L's via at (217.18, 166.47)) and on to a
  0.45/0.20 via at (212.40, 160.98), under TRK_FUSED's F.Cu;
- from there the old copper from SRC: the old F.Cu diagonal from (212.40, 160.98) (on its old line) to the via at
  (200.12, 147.93), and everything west of it as it was.
"""
import sys

import pcbnew as p

SRC, B = sys.argv[1:3]
s, b = p.LoadBoard(SRC), p.LoadBoard(B)
F, mm = p.FromMM, p.ToMM
net = b.FindNet([n.GetNetname() for n in b.GetNetsByNetcode().values() if n.GetNetname().split("/")[-1] == "ESTOP_OK"][0])
assert not [t for t in b.GetTracks() if t.GetNetCode() == net.GetNetCode()], "ESTOP_OK already has copper"


def V(x, y):
    return p.VECTOR2I(F(x), F(y))


def track(a, c, lay, w=0.15):
    t = p.PCB_TRACK(b)
    t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(F(w)); t.SetLayer(lay); t.SetNet(net)
    b.Add(t)


def via(x, y):
    v = p.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(F(0.45)); v.SetDrill(F(0.20)); v.SetLayerPair(p.F_Cu, p.B_Cu)
    v.SetViaType(p.VIATYPE_THROUGH); v.SetNet(net)
    b.Add(v)


n_old = 0
for t in s.GetTracks():
    if t.GetNetname().split("/")[-1] != "ESTOP_OK":
        continue
    xs = [mm(t.GetPosition().x)] if t.Type() == p.PCB_VIA_T else [mm(t.GetStart().x), mm(t.GetEnd().x)]
    if t.Type() == p.PCB_TRACE_T and {(round(mm(q.x), 2), round(mm(q.y), 2)) for q in (t.GetStart(), t.GetEnd())} == \
            {(216.07, 164.88), (200.12, 147.93)}:
        track((212.40, 160.98), (200.12, 147.93), p.F_Cu)      # the old diagonal, from the new via on
        n_old += 1
        continue
    if max(xs) > 212.5:
        continue                                               # the old east end: replaced below
    c = t.Duplicate()
    c.SetNet(net)
    b.Add(c)
    n_old += 1
track((219.48, 169.69), (219.60, 168.75), p.F_Cu)
via(219.60, 168.75)
for a, c in (((219.60, 168.75), (218.60, 167.20)), ((218.60, 167.20), (218.20, 165.60)), ((218.20, 165.60), (212.40, 160.98))):
    track(a, c, p.B_Cu)
via(212.40, 160.98)
print("ESTOP_OK: %d old items kept (west of x 212.5, the diagonal shortened), 5 new (3 B.Cu, 1 F.Cu, 2 vias)" % n_old)
p.ZONE_FILLER(b).Fill(b.Zones())
b.Save(B)
