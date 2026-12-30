"""MainBoardRouteSmall (2026-12-30), after route_board.py: widen the tracks the WIDTH rule finds too narrow.

Usage (KiCad's Python): route_widen.py <board> [NET,NET,...]
  then:                 route_board.py --board=<board> --passes=1 --only=<the nets it prints as cut>

Why: the router sizes each join for the current that join carries. A later join that lands on an earlier track adds
its current to that track and to everything upstream of it (first test route: PACK_PROT's 1.0 mm run to F1101 also
fed F2001, 4.1 A, needs 1.39 mm). For each segment below its need (route_rules.width_rule's cut analysis):
  1. widen it in place to the narrowest class of its family that is wide enough, if the wider copper keeps
     WIDEN_CLR from every other net's pads, tracks and vias on its layer (other nets' pours re-fill round it);
  2. otherwise take it out, so the --only re-route joins the two halves again, sized for the whole cut.
Never touches R5's guarded nets or WSn_PWR (route_repair.PROTECTED's rule). Deterministic. Saves in place.
"""
import os
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
board = sys.argv[1]
only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
sys.argv = [sys.argv[0], "--board=" + board]          # route_board reads its options at import
sys.path.insert(0, HERE)
import route_board as RB    # noqa: E402
import route_rules as RR    # noqa: E402

WIDEN_CLR = 0.25            # mm: the Power class's clearance, the larger of the two the router uses
PROTECTED = set(RB.GUARDED) | {"WS%d_PWR" % n for n in (1, 2, 3, 4)}
b = p.LoadBoard(board)
p.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity()
RR.width_rule(b, only)
bad = [(n, t, need) for n, t, need in RR.LAST_BAD if n not in PROTECTED]
others = {}                 # layer -> [(bbox, item, net)]
for t in b.GetTracks():
    for L in ((p.F_Cu, p.B_Cu) if t.Type() == p.PCB_VIA_T else (t.GetLayer(),)):
        others.setdefault(L, []).append((t.GetBoundingBox(), t, t.GetNetCode()))
for f in b.GetFootprints():
    for pd in f.Pads():
        for L in (p.F_Cu, p.B_Cu):
            if pd.IsOnLayer(L) and pd.FlashLayer(L):
                others.setdefault(L, []).append((pd.GetBoundingBox(), pd, pd.GetNetCode()))
widened, cut = [], []
for name, t, need in sorted(bad, key=lambda r: (r[0], -r[2])):
    ws = sorted({RB.CLASSES[c][0] for c in RB.FAMILY["power"] + RB.FAMILY["plain"] if c not in ("sig", "hz")})
    w = min([x for x in ws if x >= need - 1e-6] or [need])
    L = t.GetLayer()
    seg = p.SHAPE_SEGMENT(t.GetStart(), t.GetEnd(), p.FromMM(w))
    bb = t.GetBoundingBox()
    bb.Inflate(p.FromMM(w + WIDEN_CLR))
    ok = True
    for obb, it, nc in others.get(L, []):
        if nc == t.GetNetCode() or not obb.Intersects(bb):
            continue
        sh = it.GetEffectiveShape(L)
        if sh.Collide(seg, p.FromMM(WIDEN_CLR) - 1):
            ok = False
            break
    xy = [round(p.ToMM(c) - 50, 2) for c in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)]
    if ok:
        t.SetWidth(p.FromMM(w))
        widened.append((name, xy, w))
    else:
        b.Remove(t)
        cut.append((name, xy, need))
for name, xy, w in widened:
    print("widened %s %s to %.2f mm" % (name, xy, w))
for name, xy, need in cut:
    print("cut %s %s (needs %.2f mm, no room in place)" % (name, xy, need))
b.Save(board)
nets = sorted({n for n, _, _ in cut})
print("widened %d, cut %d segments; re-route with --only=%s" % (len(widened), len(cut), ",".join(nets)))
