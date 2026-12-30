#!/usr/bin/env python3
"""Merge a Freerouting result into the prepped board, keeping only what was asked for.

Usage (KiCad's bundled Python):
  freeroute_merge.py <prepped.kicad_pcb> <scaffold.json> <imported.kicad_pcb> <incomplete.json> <guard_ref.kicad_pcb> <out>

<imported> is freeroute_import.py's output. Freerouting also adds copper to nets that were already joined, and it
can move the 0.1 mm scaffold links; neither is wanted. The merge starts from the prepped board, deletes its
scaffold links, and copies in only the session's NEW tracks and vias on nets KiCad called incomplete, leaving out
guarded, GUARDED_2L and WSn_PWR nets and any 0.1 mm link. Then every guarded and GUARDED_2L net's copper is put
back exactly as on <guard_ref> (d18acdb), so R5 copper is unchanged item for item.
"""
import functools
import json
import os
import re
import sys

import pcbnew as p

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_board as RB  # noqa: E402

print = functools.partial(print, flush=True)
PREP, SCAF, IMP, INC, GREF, OUT = sys.argv[1:7]
LINK_W = 100000


def key(t):
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition()
        return ("v", t.GetNetname(), round(c.x / 1000), round(c.y / 1000), round(t.GetWidth(p.F_Cu) / 1000))
    s, e = t.GetStart(), t.GetEnd()
    a, c = (round(s.x / 1000), round(s.y / 1000)), (round(e.x / 1000), round(e.y / 1000))
    return ("t", t.GetNetname(), t.GetLayer(), round(t.GetWidth() / 1000), min(a, c), max(a, c))


def keep_out_net(name):
    s = RB.short(name)
    return s in RB.GUARDED or s in RB.GUARDED_2L or re.match(r"^WS[1-4]_PWR$", s)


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


b = p.LoadBoard(PREP)
prep_keys = {key(t) for t in b.GetTracks()}
scaf = set()
for net, lay, s_, e_ in json.load(open(SCAF)):
    a, c = (round(s_[0] / 1000), round(s_[1] / 1000)), (round(e_[0] / 1000), round(e_[1] / 1000))
    scaf.add((net, lay, min(a, c), max(a, c)))
dead = [t for t in b.GetTracks() if t.Type() != p.PCB_VIA_T and t.GetWidth() == LINK_W
        and (t.GetNetname(), b.GetLayerName(t.GetLayer()), *key(t)[4:6]) in scaf]
for t in dead:
    b.Delete(t)
inc = set(json.load(open(INC)))
imp = p.LoadBoard(IMP)
added_t = added_v = 0
skipped = {"joined net": 0, "guarded/WSn_PWR": 0, "0.1 mm link": 0}
for t in imp.GetTracks():
    if key(t) in prep_keys:
        continue
    if t.GetNetname() not in inc:
        skipped["joined net"] += 1
        continue
    if keep_out_net(t.GetNetname()):
        skipped["guarded/WSn_PWR"] += 1
        continue
    if t.Type() != p.PCB_VIA_T and t.GetWidth() <= LINK_W:
        skipped["0.1 mm link"] += 1
        continue
    copy_item(b, t)
    if t.Type() == p.PCB_VIA_T:
        added_v += 1
    else:
        added_t += 1
# guarded copper exactly as on the reference board
g_del = [t for t in b.GetTracks() if RB.short(t.GetNetname()) in RB.GUARDED | RB.GUARDED_2L]
for t in g_del:
    b.Delete(t)
g_ref = [t for t in p.LoadBoard(GREF).GetTracks() if RB.short(t.GetNetname()) in RB.GUARDED | RB.GUARDED_2L]
for t in g_ref:
    copy_item(b, t)
left = [t for t in b.GetTracks() if t.Type() != p.PCB_VIA_T and t.GetWidth() == LINK_W]
print("merge: %d scaffold links deleted; added %d tracks, %d vias; left out %s" % (len(dead), added_t, added_v, skipped))
print("guarded copper: %d items replaced by %d from %s; 0.1 mm tracks left: %d" % (
    len(g_del), len(g_ref), os.path.basename(GREF), len(left)))
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(OUT, b)
print("wrote %s" % OUT)
