#!/usr/bin/env python3
"""MainBoardRouteSmall hand step (2026-12-30), KiCad's bundled Python: take out every track and via of one net (the name's ending, e.g. /TRK_SW; rip.py --nets matches exactly).
usage: rmnet.py <board> /NET
Keep the right .kicad_pro next to any board copy: a board loaded without it gets default netclasses."""
import pcbnew as p, sys
b = p.LoadBoard(sys.argv[1]); n = 0
for t in list(b.GetTracks()):
    if t.GetNetname().endswith(sys.argv[2]):
        b.Remove(t); n += 1
print("removed", n); b.Save(sys.argv[1])
