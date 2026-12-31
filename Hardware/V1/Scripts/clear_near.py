#!/usr/bin/env python3
"""MainBoardSixLayerTrial (2026-12-31): take one net's tracks (and, with --vias, its vias) out within r mm of a pad,
so a boxed-in pad can be joined, then route that net again with route_board --only.

    clear_near.py <board> <net> <REF.PAD> <r mm> [--vias]      # KiCad's bundled Python; saves in place

Used for BRAKE2_G at Q902.4 and BRAKE3_G at Q903.4: the GND plane stubs of the same FETs' source pins (kept power
copper from 4082091) wall the gate pad in on F.Cu. The GND stubs are routed again afterwards.
"""
import sys

import pcbnew as p

board, net, pad, r = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
vias = "--vias" in sys.argv
b = p.LoadBoard(board)
ref, num = pad.split(".")
c = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num][0].GetPosition()
n = 0
for t in list(b.GetTracks()):
    if t.GetNetname().split("/")[-1] != net:
        continue
    if t.Type() == p.PCB_VIA_T and not vias:
        continue
    lay = p.F_Cu if t.Type() == p.PCB_VIA_T else t.GetLayer()
    if t.GetEffectiveShape(lay).Collide(c, p.FromMM(r)):
        b.Remove(t)
        n += 1
p.SaveBoard(board, b)
print("%s: %d items of %s within %.2f mm of %s taken out" % (board, n, net, r, pad))
