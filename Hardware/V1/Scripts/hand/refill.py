#!/usr/bin/env python3
"""MainBoardRouteSmall hand step (2026-12-30), KiCad's bundled Python: refill every zone.
usage: refill.py <board in> <board out>
Keep the right .kicad_pro next to any board copy: a board loaded without it gets default netclasses."""
import pcbnew as p, sys
b = p.LoadBoard(sys.argv[1]); p.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2])
