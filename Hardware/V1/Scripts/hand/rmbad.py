#!/usr/bin/env python3
"""MainBoardRouteSmall hand step (2026-12-30), KiCad's bundled Python: take out the tracks route_rules.width_rule finds too thin (LAST_BAD), for the named nets.
usage: rmbad.py <scripts dir> <board in> <board out> NET,NET
Keep the right .kicad_pro next to any board copy: a board loaded without it gets default netclasses."""
import sys
scripts, src, dst, nets = sys.argv[1], sys.argv[2], sys.argv[3], set(sys.argv[4].split(","))
sys.path.insert(0, scripts); sys.argv = [sys.argv[0], "--board=" + src, "--small"]
import pcbnew as p, route_rules as RR
b = p.LoadBoard(src); b.BuildConnectivity()
RR.width_rule(b, nets)
n = 0
for name, t, need in list(RR.LAST_BAD):
    b.Remove(t); n += 1
print("removed", n, "tracks below their need on", sorted(nets))
b.Save(dst)
