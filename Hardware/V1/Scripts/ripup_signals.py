#!/usr/bin/env python3
"""MainBoardSixLayerTrial (2026-12-31): take every signal net's tracks and vias off a board, keep the power copper.

    ripup_signals.py <board>       # KiCad's bundled Python; saves the board in place (work on a copy)

A signal net here is one route_board.wclass puts on "sig" or "hz" (0.15 mm under --small): no current floor, not
Power class, not a supply or plane net. Kept, as they are: every net with a floor (route_width.NET_AMPS), Power
class, supplies, the plane nets (their stubs and vias), R5's guarded nets (K_BUF too: its 10 vias and both outer
layers are the rule), WSn_PWR, and thermal or stitching vias of those nets. The Zio anchor vias of signal nets go
too; route_board places them again.
"""
import os
import sys
from collections import Counter

BOARD = sys.argv[1]
sys.argv = [sys.argv[0], "--board=" + BOARD]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbnew as p           # noqa: E402
import route_board as RB     # noqa: E402

b = p.LoadBoard(BOARD)
gone = Counter()
nets = set()
for t in list(b.GetTracks()):
    full = t.GetNetname()
    s = RB.short(full)
    if t.GetNetCode() <= 0 or s in RB.GUARDED or s.startswith("WS") and s.endswith("_PWR"):
        continue
    if RB.wclass(full) in ("sig", "hz"):
        gone["via" if t.Type() == p.PCB_VIA_T else "track"] += 1
        nets.add(s)
        b.Remove(t)
p.SaveBoard(BOARD, b)
print("signal nets ripped up: %d; tracks %d, vias %d" % (len(nets), gone["track"], gone["via"]))
