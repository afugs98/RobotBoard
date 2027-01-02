#!/usr/bin/env python3
"""Job 0d.3 (MainBoardMerge5, 2027-01-01), hand steps for WIDEGAP and the K1_ALLOW spots: small, exact copper edits
a reroute can't make (guarded nets, or a via a hair too close). KiCad's bundled Python, in place. Coordinates KiCad mm.

    job0d3_reshape.py <board> via NET x,y nx,ny
        moves NET's via at (x, y) (within 0.005 mm) to (nx, ny), with every NET track end that was on it
    job0d3_reshape.py <board> path NET LAYER width box=x0,y0,x1,y1 x,y x,y ...
        takes out NET's tracks on LAYER with both ends inside the box, then lays a track through the points
    job0d3_reshape.py <board> link NET LAYER width x,y x,y ...
        lays a track through the points (nothing taken out)
    job0d3_reshape.py <board> drop NET x,y[,r] ...
        takes out NET's via at (x, y) and every NET track with an end within r (default 0.005 mm) of it
Prints what it did; fails if a via or point it needs isn't there.
"""
import math
import sys

import pcbnew as p

B, op = sys.argv[1], sys.argv[2]
b = p.LoadBoard(B)
mm, FM = p.ToMM, p.FromMM
net = sys.argv[3]
nets = {n.GetNetname().split("/")[-1]: n for n in b.GetNetsByNetcode().values()}
NI = nets[net]
TOL = 0.005


def xy(s):
    return [float(v) for v in s.split(",")]


def same(q, x, y, tol=TOL):
    return math.hypot(mm(q.x) - x, mm(q.y) - y) <= tol


def mine(t):
    return t.GetNetname().split("/")[-1] == net


def lay(name):
    return {"F.Cu": p.F_Cu, "B.Cu": p.B_Cu}[name]


def add(L, w, pts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = p.PCB_TRACK(b)
        t.SetStart(p.VECTOR2I(FM(x0), FM(y0)))
        t.SetEnd(p.VECTOR2I(FM(x1), FM(y1)))
        t.SetWidth(FM(w))
        t.SetLayer(L)
        t.SetNet(NI)
        b.Add(t)
    print("%s: laid %s %.2f through %s" % (net, b.GetLayerName(L), w, " ".join("(%.3f, %.3f)" % q for q in pts)))


if op == "via":
    (x, y), (nx, ny) = xy(sys.argv[4]), xy(sys.argv[5])
    vs = [t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and mine(t) and same(t.GetPosition(), x, y)]
    assert len(vs) == 1, "no via of %s at (%s, %s)" % (net, x, y)
    n = 0
    for t in b.GetTracks():
        if t.Type() != p.PCB_VIA_T and mine(t):
            for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
                if same(get(), x, y):
                    put(p.VECTOR2I(FM(nx), FM(ny)))
                    n += 1
    vs[0].SetPosition(p.VECTOR2I(FM(nx), FM(ny)))
    print("%s: via (%.3f, %.3f) -> (%.3f, %.3f), %d track ends with it" % (net, x, y, nx, ny, n))
elif op in ("path", "link"):
    L, w = lay(sys.argv[4]), float(sys.argv[5])
    rest = sys.argv[6:]
    if op == "path":
        bx = xy(rest[0][4:])
        rest = rest[1:]
        inb = lambda q: bx[0] <= mm(q.x) <= bx[2] and bx[1] <= mm(q.y) <= bx[3]
        take = [t for t in b.GetTracks() if t.Type() != p.PCB_VIA_T and mine(t) and t.GetLayer() == L
                and inb(t.GetStart()) and inb(t.GetEnd())]
        assert take, "no %s track inside the box" % net
        for t in take:
            s, e = t.GetStart(), t.GetEnd()
            print("%s: took out %s (%.3f, %.3f)-(%.3f, %.3f)" % (net, b.GetLayerName(L), mm(s.x), mm(s.y), mm(e.x), mm(e.y)))
        for t in take:
            b.Remove(t)
    add(L, w, [tuple(xy(a)) for a in rest])
elif op == "drop":
    take = []
    for a in sys.argv[4:]:
        v = xy(a)
        x, y, r = v[0], v[1], (v[2] if len(v) > 2 else TOL)
        got = [t for t in b.GetTracks() if mine(t) and (
            (t.Type() == p.PCB_VIA_T and same(t.GetPosition(), x, y)) or
            (t.Type() != p.PCB_VIA_T and (same(t.GetStart(), x, y, r) or same(t.GetEnd(), x, y, r))))]
        assert got, "nothing of %s at (%s, %s)" % (net, x, y)
        take += [t for t in got if t not in take]
    for t in take:
        if t.Type() == p.PCB_VIA_T:
            print("%s: took out via (%.3f, %.3f)" % (net, mm(t.GetPosition().x), mm(t.GetPosition().y)))
        else:
            s, e = t.GetStart(), t.GetEnd()
            print("%s: took out %s (%.3f, %.3f)-(%.3f, %.3f)" % (net, b.GetLayerName(t.GetLayer()), mm(s.x), mm(s.y),
                                                              mm(e.x), mm(e.y)))
    for t in take:
        b.Remove(t)
else:
    sys.exit("unknown op " + op)
b.Save(B)
