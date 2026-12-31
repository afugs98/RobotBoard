#!/usr/bin/env python3
"""MainBoardRouteSmall fixes 2, hand step: take copper out of a routed board before a route_board.py --only run.
KiCad's bundled Python, in place:

    rip.py <board> [--nets=A,B] [--box=x0,y0,x1,y1[@A|B]]... [--court=REF,REF] [--keep=A,B] [--thin]

- --nets: every track and via of these nets (short names, exact).
- --box: every track and via (of the nets after @, else of any net) touching the box (board mm).
- --court: every track and via of any other net touching one of these footprints' courtyards (+ 0.15 mm).
- --keep: nets never touched (default: none). Zones are never touched.
- --thin: only tracks up to 0.20 mm wide and vias up to 0.45 mm (signal copper; power, plane and floored
  copper stays).
Prints what it took out, per net. Keep the right .kicad_pro next to the board (route_board reads the netclasses).
"""
import sys

import pcbnew as p

OX = OY = 50.0
B = sys.argv[1]
nets, boxes, court, keep = set(), [], [], set()
thin = False
for a in sys.argv[2:]:
    k, _, v = a[2:].partition("=")
    if k == "nets":
        nets |= set(v.split(","))
    elif k == "box":
        xy, _, f = v.partition("@")
        x0, y0, x1, y1 = [float(t) for t in xy.split(",")]
        boxes.append(((x0, y0, x1, y1), set(f.split("|")) if f else None))
    elif k == "court":
        court += v.split(",")
    elif k == "keep":
        keep |= set(v.split(","))
    elif k == "thin":
        thin = True
    else:
        raise SystemExit("unknown option " + a)


def short(n):
    return n.split("/")[-1]


b = p.LoadBoard(B)
polys = []
for r in court:
    fp = b.FindFootprintByReference(r)
    c = fp.GetCourtyard(p.F_CrtYd)
    own = {pd.GetNetname() for pd in fp.Pads()}
    polys.append((c, own))


def in_box(t, bx):
    x0, y0, x1, y1 = [p.FromMM(v + OX) if i % 2 == 0 else p.FromMM(v + OY) for i, v in enumerate(bx)]
    r = p.BOX2I(p.VECTOR2I(x0, y0), p.VECTOR2I(x1 - x0, y1 - y0))
    return t.GetBoundingBox().Intersects(r)


def in_court(t, c):
    if t.Type() == p.PCB_VIA_T:
        return c.Collide(t.GetPosition(), t.GetWidth(p.F_Cu) // 2 + p.FromMM(0.15))
    if t.GetLayer() != p.F_Cu:
        return False
    return c.Collide(p.SEG(t.GetStart(), t.GetEnd()), t.GetWidth() // 2 + p.FromMM(0.15))


out = {}
for t in list(b.GetTracks()):
    n = short(t.GetNetname())
    if n in keep:
        continue
    why = n in nets
    wide = thin and ((t.GetWidth(p.F_Cu) > p.FromMM(0.45) + 10) if t.Type() == p.PCB_VIA_T else (t.GetWidth() > p.FromMM(0.2) + 10))
    for bx, f in boxes:
        if wide:
            break
        if not why and (f is None or n in f) and in_box(t, bx):
            why = True
    for c, own in polys:
        if not why and not wide and t.GetNetname() not in own and in_court(t, c):
            why = True
    if why:
        out[n] = out.get(n, 0) + 1
        b.Remove(t)
print("removed: " + (", ".join("%s %d" % kv for kv in sorted(out.items())) or "nothing"))
b.Save(B)
