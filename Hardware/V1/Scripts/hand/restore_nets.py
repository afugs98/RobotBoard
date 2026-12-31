#!/usr/bin/env python3
"""MainBoardFinish4, hand step after the --ripold run: put some nets' tracks and vias back as they were on another
board of the same placement (cff772c's), taking out their copper on this one, then refill the zones. KiCad's
bundled Python:

    restore_nets.py <SRC board> <DST board> <OUT board> NET[,NET...]

Used once: BRAKE3_SNS and BRAKE4_SNS back to cff772c's copper. The run kept them at 1 -> 1 open island (no gain),
and their moved vias near U1601.21 cut that 3V3 pad off from its In2 pour (check_routing JOINED: 3V3). No check on
clearance here: run DRC and check_routing after it.
"""
import sys

import pcbnew as p

SRC, DST, OUT = sys.argv[1:4]
NETS = sys.argv[4].split(",")
s, d = p.LoadBoard(SRC), p.LoadBoard(DST)


def sh(t):
    return t.GetNetname().split("/")[-1]


gone = [t for t in d.GetTracks() if sh(t) in NETS]
for t in gone:
    d.Remove(t)
n = 0
for t in s.GetTracks():
    if sh(t) in NETS:
        c = t.Duplicate()
        c.SetNet(d.FindNet(t.GetNetname()))
        d.Add(c)
        n += 1
print("removed", len(gone), "added", n)
p.ZONE_FILLER(d).Fill(d.Zones())
p.SaveBoard(OUT, d)
