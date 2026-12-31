#!/usr/bin/env python3
"""MainBoardRouteSmall hand step (2026-12-30), KiCad's bundled Python: which footprints moved between two boards.
usage: posediff.py <board a> <board b>
Keep the right .kicad_pro next to any board copy: a board loaded without it gets default netclasses."""
import pcbnew as p, sys
def poses(f):
    b = p.LoadBoard(f)
    return {fp.GetReference(): (fp.GetPosition().x, fp.GetPosition().y, round(fp.GetOrientationDegrees(), 2), fp.IsFlipped()) for fp in b.GetFootprints()}
a, c = poses(sys.argv[1]), poses(sys.argv[2])
print("changed:", sorted(r for r in a if a[r] != c.get(r)), "missing/new:", sorted(set(a) ^ set(c)))
