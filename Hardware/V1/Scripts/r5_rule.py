#!/usr/bin/env python3
"""Rule R5 (MainBoardPlacement fix pass, lead, mandatory): the guarded MCU nets, checked on a routed board.

Used by check_routing.py and test_r5.py; the net sets and numbers come from route_board.py, so the router and the
check can't drift apart.

- Every guarded net (route_board.GUARDED) is on F.Cu only (the layer next to In1 GND), with no vias, except
  route_board.GUARDED_2L (K_BUF), which may use B.Cu and vias but keeps the band on both layers.
- No aggressor copper (route_board.aggressor(): pads, tracks, vias and filled pours) comes within 0.15 mm +
  GUARD_GAP of a guarded track, edge to edge, on the same layer.
- Waived only where the pin pitch sets the gap, and only at the point where the two actually meet (fix pass 2,
  checker must-fix 1; before, one end at its own pad waived the whole segment):
  - the point on the guarded track is within GUARD_ESC of one of its own net's pads (pad half-size + GUARD_ESC from
    the pad's centre, the router's own waiver), or
  - the aggressor is a track, and its nearest point is within GUARD_ESC of one of its own net's pads.
  Aggressor pads, vias and pours get no waiver of their own.
- The guarded track is sampled every SAMPLE mm along its centre line, ends included.
"""
import math

import pcbnew as p

SAMPLE = 0.05            # mm between sample points along a guarded track
TOL = 0.005              # mm: rounding slack, as in R3


def _short(n):
    return n.split("/")[-1]


def _pad_discs(board, nets):
    """net -> [(x, y, waiver radius)] in nm: the pad's half-size + GUARD_ESC, as route_board.astar waives it."""
    import route_board as RB
    out = {}
    for fp in board.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() in nets:
                bb = pd.GetBoundingBox()
                r = max(bb.GetWidth(), bb.GetHeight()) / 2 + p.FromMM(RB.GUARD_ESC)
                c = pd.GetPosition()
                out.setdefault(pd.GetNetCode(), []).append((c.x, c.y, r))
    return out


def _near(x, y, discs):
    return any(math.hypot(x - cx, y - cy) <= r for cx, cy, r in discs)


def _nearest_on_segment(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return ax + t * dx, ay + t * dy


def r5_check(board):
    """Returns (problems, waived, n_guarded_nets, n_aggressor_nets). problems: list of strings."""
    import route_board as RB
    nets = {n.GetNetCode(): _short(n.GetNetname()) for n in board.GetNetsByNetcode().values() if n.GetNetCode() > 0}
    gnets = {nc for nc, s in nets.items() if s in RB.GUARDED}
    anets = {nc for nc, s in nets.items() if RB.aggressor(s)}
    gdisc = _pad_discs(board, gnets)
    adisc = _pad_discs(board, anets)
    probs = []
    waived = 0
    tracks = list(board.GetTracks())
    for t in tracks:
        if (t.GetNetCode() in gnets and nets[t.GetNetCode()] not in RB.GUARDED_2L
                and (t.Type() == p.PCB_VIA_T or t.GetLayer() != p.F_Cu)):
            c = t.GetPosition()
            probs.append("%s %s at (%.2f, %.2f)" % (nets[t.GetNetCode()], "via" if t.Type() == p.PCB_VIA_T else
                                                    "track on B.Cu", p.ToMM(c.x) - RB.OX, p.ToMM(c.y) - RB.OY))
    gap = p.FromMM(0.15 + RB.GUARD_GAP - TOL)
    for layer in (p.F_Cu, p.B_Cu):
        aggr = []                                             # (net, shape, item, kind)
        for fp in board.GetFootprints():
            for pd in fp.Pads():
                if pd.GetNetCode() in anets and pd.IsOnLayer(layer) and pd.FlashLayer(layer):
                    aggr.append((pd.GetNetCode(), pd.GetEffectiveShape(layer), pd, "pad " + fp.GetReference() + "." +
                                 pd.GetNumber()))
        for t in tracks:
            if t.GetNetCode() in anets and t.IsOnLayer(layer):
                aggr.append((t.GetNetCode(), t.GetEffectiveShape(layer), t,
                             "via" if t.Type() == p.PCB_VIA_T else "track"))
        for z in board.Zones():
            if not z.GetIsRuleArea() and z.GetNetCode() in anets and z.IsOnLayer(layer):
                fz = z.GetFilledPolysList(layer)
                if fz.OutlineCount():
                    aggr.append((z.GetNetCode(), fz, z, "pour"))
        for t in tracks:
            if t.GetNetCode() not in gnets or not t.IsOnLayer(layer):
                continue
            hw = t.GetWidth() // 2
            s, e = t.GetStart(), t.GetEnd()
            n = max(1, int(math.ceil(math.hypot(e.x - s.x, e.y - s.y) / p.FromMM(SAMPLE))))
            pts = [(s.x + (e.x - s.x) * k / n, s.y + (e.y - s.y) * k / n) for k in range(n + 1)]
            bb = t.GetBoundingBox()
            bb.Inflate(p.FromMM(1.0))
            own = gdisc.get(t.GetNetCode(), [])
            for nc2, sh2, it2, kind in aggr:
                ib = it2.GetBoundingBox() if kind != "pour" else sh2.BBox()
                if not bb.Intersects(ib):
                    continue
                hit = None
                for x, y in pts:
                    if not sh2.Collide(p.VECTOR2I(int(x), int(y)), gap + hw):
                        continue
                    if _near(x, y, own):
                        waived += 1
                        continue
                    if kind == "track":
                        a, b_ = it2.GetStart(), it2.GetEnd()
                        qx, qy = _nearest_on_segment(x, y, a.x, a.y, b_.x, b_.y)
                        if _near(qx, qy, adisc.get(nc2, [])):
                            waived += 1
                            continue
                    hit = (x, y)
                    break
                if hit:
                    probs.append("%s track within %.2f mm of %s %s at (%.2f, %.2f) (%s.Cu)" % (
                        nets[t.GetNetCode()], 0.15 + RB.GUARD_GAP, nets[nc2], kind, p.ToMM(int(hit[0])) - RB.OX,
                        p.ToMM(int(hit[1])) - RB.OY, "F" if layer == p.F_Cu else "B"))
    return probs, waived, len(gnets), len(anets)
