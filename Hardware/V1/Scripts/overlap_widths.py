#!/usr/bin/env python3
"""Narrowest track per net, on the copper that actually carries current, from a copper-overlap graph.

Usage (KiCad's bundled Python): overlap_widths.py <board> [--base=<board>] NET[,NET...]

The graph joins any two items of a net (pads on the layers they're flashed on, vias, tracks, each filled zone
island) whose copper touches on a shared layer, as KiCad's connectivity does; a T-join or an overlapping corner
counts. Dead-end tracks (touching one item only, and no pad) are peeled off again and again, so what's left is the
copper between pads. For each net it prints the narrowest of those tracks, the length at that width and below
0.4 mm, whether that narrowest copper ends in a pad no wider than itself (a pin-entry neck), and with --base how
much of it is new against the base board. It never changes the board.
"""
import collections
import os
import sys

import pcbnew as p

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_board as RB  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
OPTS = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
b = p.LoadBoard(args[0])
NETS = args[1].split(",")
CU = (p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu)
p.ZONE_FILLER(b).Fill(b.Zones())


def tkey(t):
    s, e = t.GetStart(), t.GetEnd()
    a, c = (round(s.x / 1000), round(s.y / 1000)), (round(e.x / 1000), round(e.y / 1000))
    return (RB.short(t.GetNetname()), t.GetLayer(), round(t.GetWidth() / 1000), min(a, c), max(a, c))


old = set()
if OPTS.get("base"):
    old = {tkey(t) for t in p.LoadBoard(OPTS["base"]).GetTracks() if t.Type() != p.PCB_VIA_T}

items = collections.defaultdict(list)   # net -> [kind, obj, {layer: shape}, bbox]
for fp in b.GetFootprints():
    for pd in fp.Pads():
        n = RB.short(pd.GetNetname())
        if n in NETS:
            items[n].append(["pad", pd, {L: pd.GetEffectiveShape(L) for L in CU if pd.IsOnLayer(L) and pd.FlashLayer(L)},
                             pd.GetBoundingBox()])
for t in b.GetTracks():
    n = RB.short(t.GetNetname())
    if n not in NETS:
        continue
    if t.Type() == p.PCB_VIA_T:
        items[n].append(["via", t, {L: t.GetEffectiveShape(L) for L in CU}, t.GetBoundingBox()])
    else:
        items[n].append(["trk", t, {t.GetLayer(): t.GetEffectiveShape(t.GetLayer())}, t.GetBoundingBox()])
for z in b.Zones():
    n = RB.short(z.GetNetname())
    if z.GetIsRuleArea() or n not in NETS:
        continue
    for L in z.GetLayerSet().Seq():
        f = z.GetFilledPolysList(L)
        for k in range(f.OutlineCount()):
            u = f.UnitSet(k)
            items[n].append(["zone", z, {L: u}, u.BBox()])

print("net          tracks  narrowest  at it (mm)  <0.4 mm (mm)  new <0.4 (mm)  pin-entry  where (board mm)")
for n in NETS:
    it = items.get(n, [])
    adj = collections.defaultdict(set)
    for i in range(len(it)):
        for j in range(i + 1, len(it)):
            if not it[i][3].Intersects(it[j][3]):
                continue
            for L, s in it[i][2].items():
                s2 = it[j][2].get(L)
                if s2 is not None and s2.Collide(s, 0):
                    adj[i].add(j)
                    adj[j].add(i)
                    break
    alive = set(range(len(it)))
    while True:          # peel dead-end tracks
        dead = [i for i in alive if it[i][0] == "trk" and len(adj[i] & alive) <= 1]
        dead += [i for i in alive if it[i][0] == "via" and len(adj[i] & alive) <= 1]
        if not dead:
            break
        alive -= set(dead)
    trks = [it[i][1] for i in alive if it[i][0] == "trk"]
    if not trks:
        print("%-12s %5d  (no tracks between pads)" % (n, 0))
        continue
    wmin = min(t.GetWidth() for t in trks)
    at = [t for t in trks if t.GetWidth() == wmin]
    thin = [t for t in trks if t.GetWidth() < p.FromMM(0.4) - 1]
    new_thin = [t for t in thin if tkey(t) not in old] if old else []
    pads = [x[1] for x in it if x[0] == "pad"]

    def pin_entry(t):
        for e in (t.GetStart(), t.GetEnd()):
            for pd in pads:
                if pd.IsOnLayer(t.GetLayer()) and pd.HitTest(e):
                    sz = pd.GetSize(t.GetLayer())
                    if min(sz.x, sz.y) <= t.GetWidth() + p.FromMM(0.15):
                        return True
        return False
    pe = all(pin_entry(t) for t in at)
    s = max(at, key=lambda t: t.GetLength()).GetStart()
    print("%-12s %5d  %8.2f  %10.2f  %12.1f  %13s  %9s  (%.2f, %.2f)" % (
        n, len(trks), p.ToMM(wmin), sum(p.ToMM(t.GetLength()) for t in at), sum(p.ToMM(t.GetLength()) for t in thin),
        ("%.1f" % sum(p.ToMM(t.GetLength()) for t in new_thin)) if old else "-", "yes" if pe else "no",
        p.ToMM(s.x) - RB.OX, p.ToMM(s.y) - RB.OY))
