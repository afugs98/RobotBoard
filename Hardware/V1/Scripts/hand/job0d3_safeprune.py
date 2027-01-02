#!/usr/bin/env python3
"""Job 0d.3 (MainBoardMerge5, 2027-01-01), hand step: take out the stubs the reroutes left on named nets, and only
where that costs no connection. KiCad's bundled Python, in place:

    job0d3_safeprune.py <board> NET[,NET...]

Candidates, as prune_dangling.py: a track with an end KiCad calls dangling (TestTrackEndpointDangling), and a via
with no pad or fill whose tracks are all on one layer. Each candidate is taken out alone, and stays out only if the
board's unconnected count (KiCad's connectivity) doesn't rise; else it goes back. A one-layer via that joins two
tracks stays (its tracks don't dangle). Repeats until a round takes nothing. Then the zones are refilled.
"""
import sys

import pcbnew as p

B = sys.argv[1]
NETS = set(sys.argv[2].split(","))
b = p.LoadBoard(B)
mm = p.ToMM
keep_alive = []


def unconnected():
    b.BuildConnectivity()
    return b.GetConnectivity().GetUnconnectedCount(False)


base = unconnected()
print("unconnected at the start: %d" % base)
total = 0
for rnd in range(30):
    b.BuildConnectivity()
    cn = b.GetConnectivity()
    cands = []
    for t in b.GetTracks():
        if t.GetNetname().split("/")[-1] not in NETS:
            continue
        if t.Type() == p.PCB_VIA_T:
            q, r, code = t.GetPosition(), t.GetWidth(p.F_Cu) // 2, t.GetNetCode()
            if any(pd.GetNetCode() == code and pd.HitTest(q) for fp in b.GetFootprints() for pd in fp.Pads()):
                continue
            if any(z.GetNetCode() == code and any(z.HitTestFilledArea(L, q) for L in (p.F_Cu, p.B_Cu))
                   for z in b.Zones()):
                continue
            tr = [x for x in b.GetTracks() if x.GetNetCode() == code and x.Type() == p.PCB_TRACE_T and
                  any((e - q).EuclideanNorm() <= r for e in (x.GetStart(), x.GetEnd()))]
            if len({x.GetLayer() for x in tr}) <= 1 and len(tr) <= 1:
                cands.append(t)
        elif cn.TestTrackEndpointDangling(t, False):
            cands.append(t)
    took = 0
    for t in cands:
        desc = ("%s via (%.3f, %.3f)" % (t.GetNetname().split("/")[-1], mm(t.GetPosition().x), mm(t.GetPosition().y))
                if t.Type() == p.PCB_VIA_T else "%s %s track (%.3f, %.3f)-(%.3f, %.3f)" % (
                    t.GetNetname().split("/")[-1], b.GetLayerName(t.GetLayer()), mm(t.GetStart().x),
                    mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y)))
        keep_alive.append(t)
        b.Remove(t)
        if unconnected() > base:
            b.Add(t)
            print("kept (it carries a connection):", desc)
        else:
            print("took out", desc)
            took += 1
    total += took
    if not took:
        break
p.ZONE_FILLER(b).Fill(b.Zones())
print("%d items taken out; unconnected at the end: %d" % (total, unconnected()))
b.Save(B)
