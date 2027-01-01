#!/usr/bin/env python3
"""MainBoardFreeroute2 (2027-01-01): copy chosen nets' new copper from a Freerouting result onto another board.
KiCad's bundled Python:

    freeroute2_harvest.py <from.kicad_pcb> <base.kicad_pcb> <onto.kicad_pcb> <out.kicad_pcb> NET[,NET...]

A track or via of <from> is NEW when <base> (the board Freerouting started from, d37f9de's) has no item with the
same net, layer, width and end points (or position and size). The new items of the named nets (short names, the
part after the last "/") are copied onto <onto>, which is usually the main line's board; zones are refilled and
<out> is saved. Nothing on <onto> is moved or deleted. If <onto> already has copper where the new copper goes,
the copy is still made: run the gates on <out> before keeping it.
"""
import functools
import sys

import pcbnew as p

print = functools.partial(print, flush=True)
SRC, BASE, ONTO, OUT, NETS = sys.argv[1:6]
WANT = set(NETS.split(","))


def short(n):
    return n.rsplit("/", 1)[-1]


def key(t):
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition()
        return ("v", t.GetNetname(), round(c.x / 1000), round(c.y / 1000), round(t.GetWidth(p.F_Cu) / 1000))
    s, e = t.GetStart(), t.GetEnd()
    a, c = (round(s.x / 1000), round(s.y / 1000)), (round(e.x / 1000), round(e.y / 1000))
    return ("t", t.GetNetname(), t.GetLayer(), round(t.GetWidth() / 1000), min(a, c), max(a, c))


def copy_item(dst, t):
    """As in freeroute2_merge.py: a fresh track or through via on <onto>, on the net of the same full name."""
    net = dst.FindNet(t.GetNetname())
    if net is None:
        sys.exit("net %s is not on %s" % (t.GetNetname(), ONTO))
    if t.Type() == p.PCB_VIA_T:
        v = p.PCB_VIA(dst)
        v.SetViaType(t.GetViaType())
        v.SetLayerPair(p.F_Cu, p.B_Cu)
        v.SetPosition(t.GetPosition())
        v.SetWidth(p.F_Cu, t.GetWidth(p.F_Cu))
        v.SetDrill(t.GetDrill())
        v.SetNet(net)
        dst.Add(v)
        return
    n = p.PCB_TRACK(dst)
    n.SetStart(t.GetStart())
    n.SetEnd(t.GetEnd())
    n.SetWidth(t.GetWidth())
    n.SetLayer(t.GetLayer())
    n.SetNet(net)
    dst.Add(n)


old = {key(t) for t in p.LoadBoard(BASE).GetTracks()}
src = p.LoadBoard(SRC)
dst = p.LoadBoard(ONTO)
have = {key(t) for t in dst.GetTracks()}
got = {}
for t in src.GetTracks():
    n = short(t.GetNetname())
    if n not in WANT or key(t) in old or key(t) in have:
        continue
    copy_item(dst, t)
    g = got.setdefault(n, [0, 0, 0.0])
    if t.Type() == p.PCB_VIA_T:
        g[1] += 1
    else:
        g[0] += 1
        g[2] += p.ToMM(t.GetLength())
for n in sorted(WANT):
    g = got.get(n, [0, 0, 0.0])
    print("%-16s %3d tracks %7.1f mm %2d vias" % (n, g[0], g[2], g[1]))
p.ZONE_FILLER(dst).Fill(dst.Zones())
dst.Save(OUT)
print("wrote", OUT)
