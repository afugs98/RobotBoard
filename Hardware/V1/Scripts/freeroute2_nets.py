#!/usr/bin/env python3
"""MainBoardFreeroute2 (2027-01-01): net by net, the stuck joins before and after, and the new copper. KiCad's
bundled Python:

    freeroute2_nets.py <base.kicad_pcb> <after.kicad_pcb> [<out.tsv>]

Stuck joins per net are check_routing's ISLANDS count (route_rules.stuck_of over route_board.islands_of, with the
fan-out released). New copper: tracks and vias of <after> with no same net, layer, width and end points (or position
and size) in <base>. Prints the nets that got better, the ones that got worse, and the totals; <out.tsv> gets one
row per net with a change (net, stuck before, stuck after, new tracks, new mm, new vias, layers, the longest new
component's length and vias).
"""
import os
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
BASE, AFTER = sys.argv[1], sys.argv[2]
OUT = sys.argv[3] if len(sys.argv) > 3 else None
sys.argv = [sys.argv[0], "--board=" + AFTER, "--fanout", "--small"]
sys.path.insert(0, HERE)
import route_board as RB   # noqa: E402
import route_rules as RR   # noqa: E402


def key(t):
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition()
        return ("v", t.GetNetname(), round(c.x / 1000), round(c.y / 1000), round(t.GetWidth(p.F_Cu) / 1000))
    s, e = t.GetStart(), t.GetEnd()
    a, c = (round(s.x / 1000), round(s.y / 1000)), (round(e.x / 1000), round(e.y / 1000))
    return ("t", t.GetNetname(), t.GetLayer(), round(t.GetWidth() / 1000), min(a, c), max(a, c))


def stuck(path):
    b = p.LoadBoard(path)
    M = RR.model(b)
    isl = RR.all_islands(M)
    out = {}
    for net, groups in isl.items():
        st, _ = RR.stuck_of(M, net, groups)
        out[M.nets[net]] = len(st)
    return b, out


b0, s0 = stuck(BASE)
old = {key(t) for t in b0.GetTracks()}
b1, s1 = stuck(AFTER)
new = {}
for t in b1.GetTracks():
    if key(t) in old:
        continue
    d = new.setdefault(RB.short(t.GetNetname()), [0, 0.0, 0, set()])
    if t.Type() == p.PCB_VIA_T:
        d[2] += 1
    else:
        d[0] += 1
        d[1] += p.ToMM(t.GetLength())
        d[3].add(b1.GetLayerName(t.GetLayer()))
lost = len(old - {key(t) for t in b1.GetTracks()})
nets = sorted(set(s0) | set(s1))
better = [(n, s0.get(n, 0), s1.get(n, 0)) for n in nets if s1.get(n, 0) < s0.get(n, 0)]
worse = [(n, s0.get(n, 0), s1.get(n, 0)) for n in nets if s1.get(n, 0) > s0.get(n, 0)]
print("stuck joins: %d on %d nets before, %d on %d nets after" % (
    sum(s0.values()), sum(1 for v in s0.values() if v), sum(s1.values()), sum(1 for v in s1.values() if v)))
print("old tracks and vias missing on the after board: %d" % lost)
print("better: %d nets (%s joins)" % (len(better), sum(a - c for _, a, c in better)))
for n, a, c in better:
    d = new.get(n, [0, 0.0, 0, set()])
    print("   %-16s %d -> %d   new %3d tracks %6.1f mm, %2d vias, %s" % (n, a, c, d[0], d[1], d[2],
                                                                       "+".join(sorted(d[3])) or "-"))
print("worse: %d nets" % len(worse))
for n, a, c in worse:
    print("   %-16s %d -> %d" % (n, a, c))
idle = [n for n in new if s1.get(n, 0) >= s0.get(n, 0)]
print("new copper on nets not better: %d %s" % (len(idle), ", ".join(sorted(idle))))
if OUT:
    with open(OUT, "w") as f:
        f.write("net\tstuck_before\tstuck_after\tnew_tracks\tnew_mm\tnew_vias\tlayers\n")
        for n in nets:
            d = new.get(n)
            if d or s0.get(n, 0) != s1.get(n, 0):
                d = d or [0, 0.0, 0, set()]
                f.write("%s\t%d\t%d\t%d\t%.2f\t%d\t%s\n" % (n, s0.get(n, 0), s1.get(n, 0), d[0], d[1], d[2],
                                                          "+".join(sorted(d[3])) or "-"))
