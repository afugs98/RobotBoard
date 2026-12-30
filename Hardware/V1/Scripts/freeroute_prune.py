#!/usr/bin/env python3
"""Cut bad new copper out of a merged Freerouting result, then tidy what dangles.

Usage (KiCad's bundled Python):
  freeroute_prune.py <in.kicad_pcb> <base.kicad_pcb> <out.kicad_pcb> ["--cut=x:y:r:NET[+NET];..."] [--widen=x:y:NET:w;...]

Only NEW copper is ever touched: a track or via is new when <base> (d18acdb) has no item of the same net, layer,
width and end points. --cut deletes the new tracks and vias of the listed nets within r mm of (x, y), in board
millimetres (KiCad mm minus 50, as in the reports). Then any new track or via left with a dangling end is deleted,
again and again until none is left. --widen sets the new track of NET through (x, y) to width w mm.
"""
import functools
import os
import sys

import pcbnew as p

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_board as RB  # noqa: E402

print = functools.partial(print, flush=True)
SRC, BASE, OUT = sys.argv[1:4]
OPTS = dict(a[2:].split("=", 1) for a in sys.argv[4:] if a.startswith("--"))


def key(t):
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition()
        return ("v", t.GetNetname(), round(c.x / 1000), round(c.y / 1000))
    s, e = t.GetStart(), t.GetEnd()
    a, c = (round(s.x / 1000), round(s.y / 1000)), (round(e.x / 1000), round(e.y / 1000))
    return ("t", t.GetNetname(), t.GetLayer(), round(t.GetWidth() / 1000), min(a, c), max(a, c))


def dist(t, c):
    if t.Type() == p.PCB_VIA_T:
        return (t.GetPosition() - c).EuclideanNorm()
    return p.SEG(t.GetStart(), t.GetEnd()).Distance(c)


def pt(x, y):
    return p.VECTOR2I(p.FromMM(float(x) + RB.OX), p.FromMM(float(y) + RB.OY))


def via_layers(conn, v):
    out = set()
    for it in conn.GetConnectedItems(v):
        if it.Type() in (p.PCB_TRACE_T, p.PCB_ARC_T):
            out.add(it.GetLayer())
        elif it.Type() == p.PCB_PAD_T:
            out |= {L for L in (p.F_Cu, p.B_Cu) if it.IsOnLayer(L)}
        elif it.Type() == p.PCB_ZONE_T:
            out |= {L for L in it.GetLayerSet().CuStack()}
    return out


b = p.LoadBoard(SRC)
old = {key(t) for t in p.LoadBoard(BASE).GetTracks()}
guard = RB.GUARDED | RB.GUARDED_2L
cut = 0
for spec in filter(None, OPTS.get("cut", "").split(";")):
    x, y, r, nets = spec.split(":")
    nets = set(nets.split("+"))
    assert not nets & guard, "never cut guarded-net copper"
    c = pt(x, y)
    dead = [t for t in b.GetTracks() if RB.short(t.GetNetname()) in nets and key(t) not in old
            and dist(t, c) <= p.FromMM(float(r))]
    print("cut %s: %d new items of %s" % (spec, len(dead), "+".join(sorted(nets))))
    for t in dead:
        b.Delete(t)
    cut += len(dead)
for spec in filter(None, OPTS.get("widen", "").split(";")):
    x, y, net, w = spec.split(":")
    c = pt(x, y)
    hit = [t for t in b.GetTracks() if t.Type() != p.PCB_VIA_T and RB.short(t.GetNetname()) == net
           and key(t) not in old and dist(t, c) <= p.FromMM(0.01)]
    for t in hit:
        t.SetWidth(p.FromMM(float(w)))
    print("widen %s: %d new tracks" % (spec, len(hit)))
# --dangling=this_drc.json:base_drc.json: also delete the old copper DRC calls dangling on this board but not on
# the base (stubs left by --remove, --clear or --cut); the base's own dangling anchor vias stay.
drc_dead = 0
if OPTS.get("dangling"):
    import json
    cur, ref = OPTS["dangling"].split(":")

    def dang(fn):
        out = set()
        for v in json.load(open(fn))["violations"]:
            if v["type"] in ("via_dangling", "track_dangling"):
                i = v["items"][0]
                out.add((v["type"][0], round(i["pos"]["x"] * 1000), round(i["pos"]["y"] * 1000)))
        return out
    want = dang(cur) - dang(ref)
    for t in list(b.GetTracks()):
        if RB.short(t.GetNetname()) in guard:
            continue
        pts = [t.GetPosition()] if t.Type() == p.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
        kind = "v" if t.Type() == p.PCB_VIA_T else "t"
        if any((kind, round(q.x / 1000), round(q.y / 1000)) in want for q in pts):
            b.Delete(t)
            drc_dead += 1
    print("dangling per DRC: %d wanted, %d items deleted" % (len(want), drc_dead))
tidy = 0
while True:
    b.BuildConnectivity()
    conn = b.GetConnectivity()
    dead = []
    for t in b.GetTracks():
        if (key(t) in old and not drc_dead) or RB.short(t.GetNetname()) in guard:
            continue
        if t.Type() == p.PCB_VIA_T and key(t) in old:
            continue                     # old vias only by DRC's word (anchor vias stay)
        if t.Type() == p.PCB_VIA_T:
            if len(via_layers(conn, t)) < 2:         # joined on one layer only: a dead end
                dead.append(t)
        elif conn.TestTrackEndpointDangling(t, False):
            dead.append(t)
    if not dead:
        break
    for t in dead:
        b.Delete(t)
    tidy += len(dead)
print("prune: %d cut, %d dangling new items tidied" % (cut, tidy))
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(OUT, b)
print("wrote %s" % OUT)
