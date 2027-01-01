#!/usr/bin/env python3
"""MainBoardMerge5 1b, fix 2 (TRK_FUSED), hand step before the router, in place (KiCad mm):

    merge5_fix1b_trk.py <board>

1. PACK_PROT's dead end: on 8e4ecd2 its 2.0 mm B.Cu trunk ran on to F1101.1 at (221.75, 164.38). The Merge5 update
   moved F1101 to (209.0, 176.75) and PACK_PROT gained a branch down to it at x 209.2, but the trunk's last 9.6 mm,
   its two 1.2/0.6 vias and their 1.0 mm links (to (219.97, 165.88)) stayed, joined to no pad. They come out (the trunk
   now ends at the branch, (209.18, 165.40)), which frees B.Cu for TRK_FUSED.
2. TRK_FUSED: every track and via comes out except the F.Cu track on Q1101.3's sense pin; route_board lays the net
   again at 1.4 mm (F1101's 4 A trip) with its layer changes doubled (VIA_GROUP_AMPS).
"""
import sys

import pcbnew as p

B = sys.argv[1]
b = p.LoadBoard(B)
F, mm = p.FromMM, p.ToMM
trash = []


def near(q, x, y, tol=0.03):
    return abs(mm(q.x) - x) < tol and abs(mm(q.y) - y) < tol


n_pp = 0
for t in list(b.GetTracks()):
    if t.GetNetname().split("/")[-1] != "PACK_PROT":
        continue
    if t.Type() == p.PCB_VIA_T and (near(t.GetPosition(), 218.78, 165.18) or near(t.GetPosition(), 219.97, 165.88)):
        b.Remove(t); trash.append(t); n_pp += 1
    elif t.Type() == p.PCB_TRACE_T:
        ends = (t.GetStart(), t.GetEnd())
        if all(near(q, 218.78, 165.18) or near(q, 219.97, 165.88) for q in ends):
            b.Remove(t); trash.append(t); n_pp += 1
        elif near(t.GetStart(), 218.78, 165.18) and near(t.GetEnd(), 124.97, 167.32):
            t.SetStart(p.VECTOR2I(F(209.18), F(165.40)))
            print("PACK_PROT trunk: end (218.78, 165.18) -> (209.18, 165.40), 9.6 mm shorter")
print("PACK_PROT dead end: %d items out" % n_pp)
n_t = 0
for t in list(b.GetTracks()):
    if t.GetNetname().split("/")[-1] != "TRK_FUSED":
        continue
    if t.Type() == p.PCB_TRACE_T and {(round(mm(q.x), 2), round(mm(q.y), 2)) for q in (t.GetStart(), t.GetEnd())} == \
            {(223.82, 156.93), (222.43, 156.93)}:
        continue
    b.Remove(t); trash.append(t); n_t += 1
print("TRK_FUSED: %d items out (the Q1101.3 sense track kept)" % n_t)
b.Save(B)
