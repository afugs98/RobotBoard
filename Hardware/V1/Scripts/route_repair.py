"""Routing stage, after route_board.py: take out the track segments that DRC finds too close to another net.

Usage (KiCad's Python): route_repair.py <board> <drc .json>
  then:                 route_board.py --board=<board> --passes=1 --only=<the nets it prints>

The grid router's line-of-sight smoothing can leave a long diagonal segment a few hundredths of a mm inside the
clearance (route of a0cdd41: U0TXD on B.Cu, 0.134 mm from a GND via, rule 0.150). This deletes each such segment;
the --only re-route joins the two halves again under the normal rules. Nothing is waived. Deterministic.
MainBoardRouteSmall: one segment per violation, never a guarded or WSn_PWR one (see PROTECTED). Also a same-net
via pair too close hole to hole: the smaller via goes, if that opens nothing; and dangling vias and track stubs
(DRC warnings, so run DRC with --severity-all), each only if removing it opens nothing.
MainBoardRouteSmall fixes (checker on 03c9070, finding 10): the via and stub deletions also never touch a protected
net, and never one whose removal leaves a floored net with more WIDTH failures (a parallel via that carried current
opens nothing the unconnected count would show). It never adds a via, so it adds no via-in-pad.
"""
import json
import os
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
board, rpt = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], "--board=" + board]          # route_board reads its options at import
sys.path.insert(0, HERE)
import route_board as RB    # noqa: E402  (net sets and groups only)
import route_rules as RR    # noqa: E402  (WIDTH, for the current check)
import route_width as W     # noqa: E402

# MainBoardRouteSmall (checker, d18acdb): this used to delete every track segment in a clearance violation, on both
# nets, R5's guarded nets included, and R5 would still pass on the broken net. Now, per violation, only one segment
# goes: never one of a protected net (R5's guarded nets, WSn_PWR); of the others, the net routed last (the higher
# routing group). A violation with no segment it may take out is reported, and the exit code is 1.
PROTECTED = set(RB.GUARDED) | {"WS%d_PWR" % n for n in (1, 2, 3, 4)}

b = p.LoadBoard(board)
d = json.load(open(rpt))


def width_fails(net_name):
    """Tracks and via groups of a floored net below their current (route_rules.width_rule); 0 for other nets."""
    if not W.has_floor(net_name):
        return 0
    b.BuildConnectivity()
    RR.width_rule(b, {net_name})
    return len(RR.LAST_BAD) + len(RR.LAST_VIAS)


def removable(x):
    """Whether x (a via or track) may go: not a protected net's, and the current check holds."""
    if RB.short(x.GetNetname()) in PROTECTED:
        stuck.append("%s %s: a protected net, left" % ("via" if x.Type() == p.PCB_VIA_T else "track",
                                                       RB.short(x.GetNetname())))
        return False
    return True
tracks = {t.m_Uuid.AsString(): t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T}
take, stuck = {}, []
for v in d.get("violations", []):
    if v.get("type") != "clearance":
        continue
    cands = [tracks[it.get("uuid")] for it in v.get("items", []) if it.get("uuid") in tracks]
    cands = [t for t in cands if RB.short(t.GetNetname()) not in PROTECTED]
    if not cands:
        stuck.append(" / ".join(it.get("description", "?") for it in v.get("items", [])))
        continue
    t = max(cands, key=lambda t: (RB.group(t.GetNetname()), RB.short(t.GetNetname())))
    take[t.m_Uuid.AsString()] = t
# MainBoardRouteSmall: hole_to_hole between two vias of ONE net (a 1.2 mm 3 A via next to a plane-stub via, 0.15 mm
# drill to drill): drop the smaller via, but only if the board's unconnected count doesn't change; else report it.
vias = {t.m_Uuid.AsString(): t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T}
conn = b.GetConnectivity()
for v in d.get("violations", []):
    if v.get("type") != "hole_to_hole":
        continue
    vv = [vias[it.get("uuid")] for it in v.get("items", []) if it.get("uuid") in vias]
    if len(vv) != 2 or vv[0].GetNetCode() != vv[1].GetNetCode():
        stuck.append("hole_to_hole: " + " / ".join(it.get("description", "?") for it in v.get("items", [])))
        continue
    small = min(vv, key=lambda x: x.GetBoundingBox().GetWidth())
    if not removable(small):
        continue
    nm_ = RB.short(small.GetNetname())
    w0 = width_fails(nm_)
    conn = b.GetConnectivity()
    conn.RecalculateRatsnest()
    n0 = conn.GetUnconnectedCount(True)
    b.Remove(small)
    b.BuildConnectivity()
    conn = b.GetConnectivity()
    conn.RecalculateRatsnest()
    if conn.GetUnconnectedCount(True) != n0 or width_fails(nm_) > w0:
        b.Add(small)
        b.BuildConnectivity()
        conn = b.GetConnectivity()
        stuck.append("hole_to_hole (removing the smaller via would open the net): " +
                     " / ".join(it.get("description", "?") for it in v.get("items", [])))
        continue
    print("removed via", RB.short(small.GetNetname()), round(p.ToMM(small.GetBoundingBox().GetWidth()), 2),
          [round(p.ToMM(c) - 50, 3) for c in (small.GetPosition().x, small.GetPosition().y)], "(hole to hole, same net)")
# MainBoardRouteSmall: a dangling via or a dangling track stub (any length since the fixes) left by a re-route (needs a DRC report
# with warnings: --severity-all). Removed only if the board's unconnected count doesn't change. Never a via of a Zio
# socket net: the fan-out anchors dangle by design until their stubs are drawn, and removing one opens nothing that
# the unconnected count would show (a first try took out 18 of them).
SOCKETS = ("J1502", "J1503", "J1504", "J1505")
socket_nets = {pd.GetNetCode() for f in b.GetFootprints() if f.GetReference() in SOCKETS for pd in f.Pads()}
items = {t.m_Uuid.AsString(): t for t in b.GetTracks()}
SOCKET_NEAR = p.FromMM(10.0)
socket_pads = [pd.GetPosition() for f in b.GetFootprints() if f.GetReference() in SOCKETS for pd in f.Pads()]


def near_socket(x):
    q = x.GetPosition() if x.Type() == p.PCB_VIA_T else x.GetStart()
    return any((q - s_).EuclideanNorm() < SOCKET_NEAR for s_ in socket_pads)


for v in d.get("violations", []):
    if v.get("type") not in ("via_dangling", "track_dangling"):
        continue
    for it in v.get("items", []):
        x = items.get(it.get("uuid"))
        if x is None or (x.GetNetCode() in socket_nets and near_socket(x)):
            continue                                  # MainBoardRouteSmall fixes: any length now (a 3.3 mm 3V3 stub
                                                      # was left); never a socket net's via or track within
                                                      # SOCKET_NEAR of a socket pad (the fan-out anchors)
        if not removable(x):
            continue
        nm_ = RB.short(x.GetNetname())
        w0 = width_fails(nm_)
        conn = b.GetConnectivity()
        conn.RecalculateRatsnest()
        n0 = conn.GetUnconnectedCount(True)
        b.Remove(x)
        b.BuildConnectivity()
        conn = b.GetConnectivity()
        conn.RecalculateRatsnest()
        if conn.GetUnconnectedCount(True) != n0 or width_fails(nm_) > w0:
            b.Add(x)
            b.BuildConnectivity()
            continue
        print("removed dangling", "via" if x.Type() == p.PCB_VIA_T else "track", RB.short(x.GetNetname()),
              [round(p.ToMM(c) - 50, 3) for c in (x.GetPosition().x, x.GetPosition().y)])
nets = set()
for t in take.values():
    nets.add(RB.short(t.GetNetname()))
    print("removed", RB.short(t.GetNetname()), t.GetLayerName(),
          [round(p.ToMM(c) - 50, 3) for c in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)])
    b.Remove(t)
for s in stuck:
    print("NOT REPAIRED (no unprotected segment): " + s)
b.Save(board)
print("removed %d segments; re-route with --only=%s" % (len(take), ",".join(sorted(nets))))
sys.exit(1 if stuck else 0)
