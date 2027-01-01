#!/usr/bin/env python3
"""MainBoardMerge5, hand step: join a plane net's islands that sit far from their plane. KiCad's bundled Python, in
place on the board:

    plane_reach.py <board> NET REF.PAD[,REF.PAD...] [--margins=12,25,45,70]

route_board's route_to_plane looks for a via spot inside the plane only 1.5, 3 or 6 mm from the island, and its
fallback joins the nearest same-net copper only when that is close. U724 and R701 (the Start opto, on the bottom
edge as the opto brief places them) have no 3V3 plane or copper within ~55 mm: In2 is GND west of x 114.
This runs route_net for NET as the router does, with one change: for an island holding one of the REF.PADs,
route_to_plane's search windows are --margins mm (widths, floors and clearances as the router's own). The other islands keep the
router's margins, so they join the new copper (their nearest same-net copper) instead of each running to the plane.
Name every far island's pad: an island left to the router's fallback joins the nearest same-net copper however far
it is (the first Merge5 try named only U724.4, and U402.4 ran 160 mm along the bottom edge to U724's new track
instead of 17 mm up to the pour).
Saves the board; run check_routing and DRC after it.
"""
import os
import sys

BOARD = os.path.abspath(sys.argv[1])
NET, PADS = sys.argv[2], sys.argv[3].split(",")
OPTS = dict(a[2:].split("=", 1) for a in sys.argv[4:] if a.startswith("--") and "=" in a)
MARGINS = [float(x) for x in OPTS.get("margins", "12,25,45,70").split(",")]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "--board=" + BOARD, "--only=" + NET, "--small"]
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402
import pcbnew as p  # noqa: E402

import route_board as RB  # noqa: E402

ORIG = RB.route_to_plane


def holds(g):
    """The REF.PAD of PADS this island holds, else None."""
    for pad in PADS:
        r, _, n = pad.partition(".")
        if any(it.Type() == p.PCB_PAD_T and it.GetParentFootprint().GetReference() == r and it.GetNumber() == n
               for it in g):
            return pad
    return None


def route_to_plane_wide(M, net, g, log):
    """route_board.route_to_plane with the search windows of MARGINS, for an island holding one of PADS."""
    PAD = holds(g)
    if not PAD:
        return ORIG(M, net, g, log)
    name = M.nets[net]
    lay = RB.PLANE_NETS[name][0]
    eff = M.eff[2] if lay == "In1" else M.eff[3]
    x0, y0, x1, y1 = RB.bbox_items(g)
    pads = RB.own_pads(M, net)
    for margin in MARGINS:
        win = RB.window(x0, y0, x1, y1, margin)
        sl = (slice(win[0], win[1]), slice(win[2], win[3]))
        src = np.argwhere(RB.cells_of(g, win))
        src = [(int(a), int(b) + win[0], int(c) + win[2]) for a, b, c in src]
        e_ = eff[sl] == net
        k = int(0.6 / RB.RES)
        vt = e_.copy()
        for dj, di in ((k, 0), (-k, 0), (0, k), (0, -k), (k, k), (-k, -k), (k, -k), (-k, k)):
            vt &= np.roll(np.roll(e_, dj, 0), di, 1)
        if not vt.any():
            print("  margin %.0f mm: no %s plane in the window" % (margin, name), flush=True)
            continue
        tgt = np.zeros((RB.NL,) + vt.shape, bool)
        w_req, i_ = RB.W.need_width(name, RB.group_amps(M, g), [(99.0, False)])
        pv = "via" if i_ <= RB.VIA_AMPS["via"] else "pvia"
        if w_req <= RB.W.LIGHT_FLOOR + 1e-6 and i_ <= RB.VIA_AMPS["sv"]:
            pv = "sv"
        for cls in RB.width_classes(M, net, "s4", w_req):
            RB.NECK[0] = RB.neck_for(M, net, "s4", pads, w_req)
            path = RB.astar(M, net, cls, pv, win, src, tgt, pads, None, via_target=vt)
            nk = (RB.LAST_NARROW[0], RB.NECK[0][0]) if (path and RB.NECK[0] is not None) else (None, None)
            RB.NECK[0] = None
            if path:
                RB.commit(M, net, cls, pv, path, nk[0], nk[1])
                RB.make_via(M, net, pv, path[-1][1], path[-1][2])
                print("  %s: joined its plane, window margin %.0f mm, class %s, %d steps" % (PAD, margin, cls,
                                                                                         len(path)), flush=True)
                return True
        print("  margin %.0f mm: no path" % margin, flush=True)
    return False


RB.route_to_plane = route_to_plane_wide
board = p.LoadBoard(BOARD)
filler = p.ZONE_FILLER(board)
filler.Fill(board.Zones())
board.BuildConnectivity()
print("unconnected before: %d" % RB.unconnected(board), flush=True)
M = RB.Model(board)
code = M.code[NET]
log = []
ok, fail = RB.route_net(M, code, log)
board.BuildConnectivity()
filler.Fill(board.Zones())
print("%s: %d joined, %d failed; unconnected after: %d" % (NET, ok, fail, RB.unconnected(board)), flush=True)
for line in log[-20:]:
    print(line)
p.SaveBoard(BOARD, board)
print("saved %s" % BOARD)
