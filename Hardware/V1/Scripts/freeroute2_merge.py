#!/usr/bin/env python3
"""MainBoardFreeroute2 (2027-01-01): put Freerouting's NEW copper onto the untouched board, and nothing else.

    freeroute2_merge.py <start.kicad_pcb> <prepped.kicad_pcb> <imported.kicad_pcb> <targets.json> <out.kicad_pcb>

KiCad's bundled Python. <start> is the board the round began from (the prep's input, no scaffold, no split tracks);
<prepped> is freeroute2_prep.py's output; <imported> is freeroute_import.py's output. A track or via of <imported> is
new when <prepped> has no item with the same net, layer, width and end points (or position and size). Only new items
on the round's target nets are copied, and never a scaffold-width (0.1 mm) link or a zero-length track. The copy
goes onto <start>, so no existing item is split, moved or renumbered; zones are refilled and <out> is saved.
"""
import functools
import json
import sys

import pcbnew as p

print = functools.partial(print, flush=True)
START, PREP, IMP, TGT, OUT = sys.argv[1:6]
LINK_W = 100000


def key(t):
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition()
        return ("v", t.GetNetname(), round(c.x / 1000), round(c.y / 1000), round(t.GetWidth(p.F_Cu) / 1000))
    s, e = t.GetStart(), t.GetEnd()
    a, c = (round(s.x / 1000), round(s.y / 1000)), (round(e.x / 1000), round(e.y / 1000))
    return ("t", t.GetNetname(), t.GetLayer(), round(t.GetWidth() / 1000), min(a, c), max(a, c))


def copy_item(dst, t):
    net = dst.FindNet(t.GetNetname())
    assert net is not None, t.GetNetname()
    if t.Type() == p.PCB_VIA_T:
        v = p.PCB_VIA(dst)
        v.SetViaType(t.GetViaType())
        v.SetLayerPair(p.F_Cu, p.B_Cu)
        v.SetPosition(t.GetPosition())
        v.SetWidth(p.F_Cu, t.GetWidth(p.F_Cu))
        v.SetDrill(t.GetDrill())
        v.SetNet(net)
        dst.Add(v)
        return v
    n = p.PCB_TRACK(dst)
    n.SetStart(t.GetStart())
    n.SetEnd(t.GetEnd())
    n.SetWidth(t.GetWidth())
    n.SetLayer(t.GetLayer())
    n.SetNet(net)
    dst.Add(n)
    return n


targets = set(json.load(open(TGT)))
prep_keys = {key(t) for t in p.LoadBoard(PREP).GetTracks()}
b = p.LoadBoard(START)
start_keys = {key(t) for t in b.GetTracks()}
imp = p.LoadBoard(IMP)
added = {"tracks": 0, "vias": 0, "mm": 0.0}
skipped = {"not a target": 0, "0.1 mm link": 0, "zero length": 0, "already on the start board": 0}
per_net = {}
for t in imp.GetTracks():
    k = key(t)
    if k in prep_keys:
        continue
    if t.GetNetname() not in targets:
        skipped["not a target"] += 1
        continue
    if t.Type() != p.PCB_VIA_T:
        if t.GetWidth() <= LINK_W:
            skipped["0.1 mm link"] += 1
            continue
        if t.GetStart() == t.GetEnd():
            skipped["zero length"] += 1
            continue
    if k in start_keys:
        skipped["already on the start board"] += 1
        continue
    copy_item(b, t)
    d = per_net.setdefault(t.GetNetname().split("/")[-1], [0, 0, 0.0])
    if t.Type() == p.PCB_VIA_T:
        added["vias"] += 1
        d[1] += 1
    else:
        added["tracks"] += 1
        added["mm"] += p.ToMM(t.GetLength())
        d[0] += 1
        d[2] += p.ToMM(t.GetLength())
print("merge: added %d tracks (%.1f mm) and %d vias on %d nets; left out %s" % (
    added["tracks"], added["mm"], added["vias"], len(per_net), skipped))
for n, (nt, nv, mm) in sorted(per_net.items()):
    print("   %-16s %3d tracks %6.1f mm, %2d vias" % (n, nt, mm, nv))
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(OUT, b)
print("wrote %s" % OUT)
