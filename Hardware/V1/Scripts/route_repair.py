"""Routing stage, after route_board.py: take out the track segments that DRC finds too close to another net.

Usage (KiCad's Python): route_repair.py <board> <drc .json>
  then:                 route_board.py --board=<board> --passes=1 --only=<the nets it prints>

The grid router's line-of-sight smoothing can leave a long diagonal segment a few hundredths of a mm inside the
clearance (route of a0cdd41: U0TXD on B.Cu, 0.134 mm from a GND via, rule 0.150). This deletes each such segment;
the --only re-route joins the two halves again under the normal rules. Nothing is waived. Deterministic.
"""
import json
import sys

import pcbnew as p

board, rpt = sys.argv[1], sys.argv[2]
b = p.LoadBoard(board)
d = json.load(open(rpt))
bad = set()
for v in d.get("violations", []):
    if v.get("type") != "clearance":
        continue
    for it in v.get("items", []):
        bad.add(it.get("uuid"))
nets, n = set(), 0
for t in list(b.GetTracks()):
    if t.Type() == p.PCB_TRACE_T and t.m_Uuid.AsString() in bad:
        nets.add(t.GetNetname().split("/")[-1])
        print("removed", t.GetNetname().split("/")[-1], t.GetLayerName(),
              [round(p.ToMM(c) - 50, 3) for c in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)])
        b.Remove(t)
        n += 1
b.Save(board)
print("removed %d segments; re-route with --only=%s" % (n, ",".join(sorted(nets))))
