"""Routing stage, after route_board.py: take out the track segments that DRC finds too close to another net.

Usage (KiCad's Python): route_repair.py <board> <drc .json>
  then:                 route_board.py --board=<board> --passes=1 --only=<the nets it prints>

The grid router's line-of-sight smoothing can leave a long diagonal segment a few hundredths of a mm inside the
clearance (route of a0cdd41: U0TXD on B.Cu, 0.134 mm from a GND via, rule 0.150). This deletes each such segment;
the --only re-route joins the two halves again under the normal rules. Nothing is waived. Deterministic.
MainBoardRouteSmall: one segment per violation, never a guarded or WSn_PWR one (see PROTECTED).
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

# MainBoardRouteSmall (checker, d18acdb): this used to delete every track segment in a clearance violation, on both
# nets, R5's guarded nets included, and R5 would still pass on the broken net. Now, per violation, only one segment
# goes: never one of a protected net (R5's guarded nets, WSn_PWR); of the others, the net routed last (the higher
# routing group). A violation with no segment it may take out is reported, and the exit code is 1.
PROTECTED = set(RB.GUARDED) | {"WS%d_PWR" % n for n in (1, 2, 3, 4)}

b = p.LoadBoard(board)
d = json.load(open(rpt))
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
