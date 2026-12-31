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
  Aggressor pads, vias and pours get no waiver of their own. "Within GUARD_ESC of a pad" means of the pad's own outline
  (fix pass 3), as the router draws it.
- Fix pass 3: each guarded pad's outline is also measured against aggressor tracks (sampled, with the aggressor's
  own-pad waiver), vias and pours (no waiver). Aggressor pads beside guarded pads are placement, not checked here.
- The guarded track is sampled every SAMPLE mm along its centre line, ends included.
"""
import math

import pcbnew as p

SAMPLE = 0.05            # mm between sample points along a guarded track
TOL = 0.005              # mm: rounding slack, as in R3


def _short(n):
    return n.split("/")[-1]


def _own_pads(board, nets):
    """net -> [(pad, bounding box grown by GUARD_ESC + 0.1 mm)]."""
    import route_board as RB
    out = {}
    for fp in board.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() in nets:
                bb = pd.GetBoundingBox()
                bb.Inflate(p.FromMM(RB.GUARD_ESC + 0.1))
                out.setdefault(pd.GetNetCode(), []).append((pd, bb))
    return out


def _near(x, y, pads, layer):
    """Within GUARD_ESC of one of these pads' own outline (fix pass 3, nit 4: was half the bounding box +
    GUARD_ESC from the centre). The router's waiver is drawn the same way."""
    import route_board as RB
    v = p.VECTOR2I(int(x), int(y))
    esc = p.FromMM(RB.GUARD_ESC)
    for pd, bb in pads:
        if bb.Contains(v):
            lay = layer if pd.IsOnLayer(layer) else (p.F_Cu if pd.IsOnLayer(p.F_Cu) else p.B_Cu)
            if pd.GetEffectiveShape(lay).Collide(v, esc):
                return True
    return False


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
    gdisc = _own_pads(board, gnets)
    adisc = _own_pads(board, anets)
    probs = []
    waived = 0
    tracks = list(board.GetTracks())
    for t in tracks:
        if (t.GetNetCode() in gnets and nets[t.GetNetCode()] not in RB.GUARDED_2L
                and (t.Type() == p.PCB_VIA_T or t.GetLayer() != p.F_Cu)) or \
                (t.GetNetCode() in gnets and t.Type() != p.PCB_VIA_T and t.GetLayer() not in (p.F_Cu, p.B_Cu)):
            c = t.GetPosition()
            probs.append("%s %s at (%.2f, %.2f)" % (nets[t.GetNetCode()], "via" if t.Type() == p.PCB_VIA_T else
                                                    "track on " + t.GetLayerName(), p.ToMM(c.x) - RB.OX,
                                                    p.ToMM(c.y) - RB.OY))
    gap = p.FromMM(0.15 + RB.GUARD_GAP - TOL)
    import route_rules as RR
    for layer in RR.sig_layers(board):   # MainBoardSixLayerTrial: inner signal layers too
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
                    if _near(x, y, own, layer):
                        waived += 1
                        continue
                    if kind == "track":
                        a, b_ = it2.GetStart(), it2.GetEnd()
                        qx, qy = _nearest_on_segment(x, y, a.x, a.y, b_.x, b_.y)
                        if _near(qx, qy, adisc.get(nc2, []), layer):
                            waived += 1
                            continue
                    hit = (x, y)
                    break
                if hit:
                    probs.append("%s track within %.2f mm of %s %s at (%.2f, %.2f) (%s.Cu)" % (
                        nets[t.GetNetCode()], 0.15 + RB.GUARD_GAP, nets[nc2], kind, p.ToMM(int(hit[0])) - RB.OX,
                        p.ToMM(int(hit[1])) - RB.OY, board.GetLayerName(layer)[:-3]))
        # fix pass 3 (checker should-fix 3): each guarded pad's own outline against aggressor tracks, vias and pours.
        # An aggressor track is waived only at points near one of its own net's pads; vias and pours get no waiver.
        # Aggressor pads next to guarded pads are the parts' placement (pin pitch), not checked here.
        for fp in board.GetFootprints():
            for pd in fp.Pads():
                if pd.GetNetCode() not in gnets or not (pd.IsOnLayer(layer) and pd.FlashLayer(layer)):
                    continue
                shp = pd.GetEffectiveShape(layer)
                bb = pd.GetBoundingBox()
                bb.Inflate(p.FromMM(1.0))
                for nc2, sh2, it2, kind in aggr:
                    if kind.startswith("pad"):
                        continue
                    ib = it2.GetBoundingBox() if kind != "pour" else sh2.BBox()
                    if not bb.Intersects(ib):
                        continue
                    hit = None
                    if kind == "track":
                        hw2 = it2.GetWidth() // 2
                        s, e = it2.GetStart(), it2.GetEnd()
                        n = max(1, int(math.ceil(math.hypot(e.x - s.x, e.y - s.y) / p.FromMM(SAMPLE))))
                        for k in range(n + 1):
                            x, y = s.x + (e.x - s.x) * k / n, s.y + (e.y - s.y) * k / n
                            if not shp.Collide(p.VECTOR2I(int(x), int(y)), gap + hw2):
                                continue
                            if _near(x, y, adisc.get(nc2, []), layer):
                                waived += 1
                                continue
                            hit = (x, y)
                            break
                    elif sh2.Collide(shp, gap):
                        c = it2.GetPosition() if kind == "via" else pd.GetPosition()
                        hit = (c.x, c.y)
                    if hit:
                        probs.append("%s pad %s.%s within %.2f mm of %s %s at (%.2f, %.2f) (%s.Cu)" % (
                            nets[pd.GetNetCode()], fp.GetReference(), pd.GetNumber(), 0.15 + RB.GUARD_GAP, nets[nc2],
                            kind, p.ToMM(int(hit[0])) - RB.OX, p.ToMM(int(hit[1])) - RB.OY,
                            board.GetLayerName(layer)[:-3]))
    return probs, waived, len(gnets), len(anets)
