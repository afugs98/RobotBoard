#!/usr/bin/env python3
"""Job 0d.3 part 2 (MainBoardMerge5, 2027-01-01), hand step: apply a copper delta file to the board, in place (KiCad's
bundled Python), then refill the zones.

    job0d3_copper.py <board> <delta.tsv>

Each line (tab-separated, '#' lines skipped, KiCad mm):
    del|add  NET  F.Cu|B.Cu  x0  y0  x1  y1  width
    del|add  NET  via        x   y   diameter  drill
A 'del' must match exactly one track or via of NET (ends in either order, within 0.002 mm, same width); it stops
otherwise, so the file only applies to the board it was made from. The file was made by diffing the board after
0d.3 part 1 against the final 0d.3 board: the cluster reroute round K1's coil chain, and the hand hops and pushes
listed in the job report (Reports/2027-01-01-MainBoardMerge5-Job0c0d.md, job 0d.3).
"""
import sys

import pcbnew as p

b = p.LoadBoard(sys.argv[1])
FM, mm = p.FromMM, p.ToMM
nets = {}
for ni in b.GetNetsByNetcode().values():
    nets.setdefault(ni.GetNetname().split("/")[-1], []).append(ni)
TOL = 0.002


def near(q, x, y):
    return abs(mm(q.x) - x) < TOL and abs(mm(q.y) - y) < TOL


lines = [l.rstrip("\n").split("\t") for l in open(sys.argv[2]) if l.strip() and not l.startswith("#")]
dels = [l for l in lines if l[0] == "del"]
adds = [l for l in lines if l[0] == "add"]
tracks = list(b.GetTracks())
take = []
for l in dels:
    net, lay = l[1], l[2]
    v = [float(x) for x in l[3:]]
    if lay == "via":
        hit = [t for t in tracks if t.Type() == p.PCB_VIA_T and t.GetNetname().split("/")[-1] == net
               and near(t.GetPosition(), v[0], v[1]) and abs(mm(t.GetWidth(p.F_Cu)) - v[2]) < TOL]
    else:
        L = b.GetLayerID(lay)
        hit = [t for t in tracks if t.Type() == p.PCB_TRACE_T and t.GetNetname().split("/")[-1] == net
               and t.GetLayer() == L and abs(mm(t.GetWidth()) - v[4]) < TOL and (
                   (near(t.GetStart(), v[0], v[1]) and near(t.GetEnd(), v[2], v[3])) or
                   (near(t.GetStart(), v[2], v[3]) and near(t.GetEnd(), v[0], v[1])))]
    hit = [t for t in hit if t not in take]
    assert hit, "no match for " + " ".join(l)
    take.append(hit[0])
for t in take:
    b.Remove(t)
for l in adds:
    net, lay = l[1], l[2]
    v = [float(x) for x in l[3:]]
    ni = nets[net]
    assert len(ni) == 1, "net name %s is not unique" % net
    if lay == "via":
        t = p.PCB_VIA(b)
        t.SetPosition(p.VECTOR2I(FM(v[0]), FM(v[1])))
        t.SetWidth(FM(v[2]))
        t.SetDrill(FM(v[3]))
        t.SetLayerPair(p.F_Cu, p.B_Cu)
    else:
        t = p.PCB_TRACK(b)
        t.SetStart(p.VECTOR2I(FM(v[0]), FM(v[1])))
        t.SetEnd(p.VECTOR2I(FM(v[2]), FM(v[3])))
        t.SetWidth(FM(v[4]))
        t.SetLayer(b.GetLayerID(lay))
    t.SetNet(ni[0])
    b.Add(t)
p.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1])
print("job0d3_copper: took out %d, added %d; zones refilled" % (len(take), len(adds)))
