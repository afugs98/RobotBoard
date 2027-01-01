#!/usr/bin/env python3
"""MainBoardMerge5 1b, fix 4: the charger jumpers' silkscreen (README, "Board update list"). KiCad mm, in place:

    merge5_fix1b_silk.py <board> [--dry] [--reach=12]

- JP701: "JP701: CUT + FIT Q704 = HW CHG LOCK" (over lines). Nothing that size fits within 12 mm of JP701 (0603
  rows and U719 all round), so the label names the jumper itself and goes at the nearest free spot (--reach=22); a silk outline round JP701's pads, and a cut mark: two short
  ticks outside the outline on the line between its pads, where the net tie's bridge is. The stock footprint already
  has a 0.12 mm box 0.25 mm outside its pads; the new 0.15 mm box sits 0.55 mm outside them, so JP701 reads as a
  double box, unlike JP702 and JP801.
- JP702: "3V3 | AND | CHG".
- JP801: "CHG OVR: bridge = no charger" (two lines if one won't fit).
And each jumper's reference ("JP701" ...) as its own silk text: every other reference on this board is on F.Fab.
Text 1.0 mm high, 0.15 mm stroke (the board's min_text_height and min_text_thickness; its other texts use the
same), upright (0 deg) where it fits, else turned 90 deg, on F.Silkscreen. The board is dense round the jumpers, so a
label may also be condensed (character width 0.8 or 0.7 mm; the height stays 1.0 mm, the board's min_text_height)
or broken over lines. The spot picked is the one with the lowest score: its distance from the jumper's centre,
plus 1.5 mm for width 0.8, 3 mm for 0.7, 0.5 mm per extra line and 1 mm for a turned text. Vias are tented on this board (setup: tenting
front and back), so silk may cross them. Each text goes at the free spot nearest its jumper: a spot is free when the
text's box, grown 0.10 mm, meets no pad (any copper layer with a front opening), no F.Mask opening, no other
F.Silkscreen item (footprint outlines and reference texts included) and stays 0.5 mm inside the board edge. Spots are
tried on a 0.25 mm grid out to 12 mm from the jumper's centre. Prints where each one went.
"""
import math
import sys

import pcbnew as p

B = sys.argv[1]
DRY = "--dry" in sys.argv
KMAX = int(float(([a[8:] for a in sys.argv if a.startswith("--reach=")] or ["12"])[0]) / 0.25)   # search box, mm
b = p.LoadBoard(B)
F, mm = p.FromMM, p.ToMM
M = 0.10                                              # margin round every obstacle (min_silk_clearance is 0)
EDGE = (49.95 + 0.5, 49.95 + 0.5, 350.05 - 0.5, 210.05 - 0.5)
JOBS = [("JP701", ["JP701: CUT + FIT Q704\n= HW CHG LOCK", "JP701: CUT + FIT\nQ704 = HW CHG LOCK",
                   "JP701:\nCUT + FIT Q704\n= HW CHG LOCK"], True),
        ("JP701", ["JP701"], False),
        ("JP702", ["3V3 | AND | CHG", "3V3 | AND\n| CHG"], False),
        ("JP702", ["JP702"], False),
        ("JP801", ["CHG OVR: bridge = no charger", "CHG OVR:\nbridge = no charger"], False),
        ("JP801", ["JP801"], False)]


def rect(bb, g=0.0):
    return (mm(bb.GetX()) - g, mm(bb.GetY()) - g, mm(bb.GetRight()) + g, mm(bb.GetBottom()) + g)


def hit(a, c):
    return a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]


obst = []
for fp in b.GetFootprints():
    for pd in fp.Pads():
        if pd.IsOnLayer(p.F_Cu) or pd.IsOnLayer(p.F_Mask):
            obst.append(("pad " + fp.GetReference(), rect(pd.GetBoundingBox())))
    for it in list(fp.GraphicalItems()) + [fp.Reference(), fp.Value()]:
        if it.GetLayer() in (p.F_SilkS, p.F_Mask) and (not hasattr(it, "IsVisible") or it.IsVisible()):
            obst.append(("silk " + fp.GetReference(), rect(it.GetBoundingBox())))
for it in b.GetDrawings():
    if it.GetLayer() in (p.F_SilkS, p.F_Mask):
        obst.append(("silk board", rect(it.GetBoundingBox())))


def free(r, near):
    if r[0] < EDGE[0] or r[1] < EDGE[1] or r[2] > EDGE[2] or r[3] > EDGE[3]:
        return False
    g = (r[0] - M, r[1] - M, r[2] + M, r[3] + M)
    return not any(hit(g, o) for o in near)


def new_text(s, ang=0, ws=1.0):
    t = p.PCB_TEXT(b)
    t.SetText(s)
    t.SetLayer(p.F_SilkS)
    t.SetTextSize(p.VECTOR2I(F(ws), F(1.0)))
    t.SetTextThickness(F(0.15))
    t.SetHorizJustify(p.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(p.GR_TEXT_V_ALIGN_CENTER)
    t.SetTextAngleDegrees(ang)
    return t


added = []
for ref, texts, outline in JOBS:
    fp = b.FindFootprintByReference(ref)
    c = fp.GetPosition()
    cx, cy = mm(c.x), mm(c.y)
    if outline:
        pr = [rect(pd.GetBoundingBox()) for pd in fp.Pads()]
        o = (min(r[0] for r in pr) - 0.55, min(r[1] for r in pr) - 0.55, max(r[2] for r in pr) + 0.55,
             max(r[3] for r in pr) + 0.55)
        own = [r for n, r in obst if n == "silk " + ref]
        sh = p.PCB_SHAPE(b)
        sh.SetShape(p.SHAPE_T_RECT)
        sh.SetStart(p.VECTOR2I(F(o[0]), F(o[1])))
        sh.SetEnd(p.VECTOR2I(F(o[2]), F(o[3])))
        sh.SetLayer(p.F_SilkS)
        sh.SetWidth(F(0.15))
        sh.SetFilled(False)
        clash = [n for n, r in obst if n not in ("pad " + ref, "silk " + ref) and hit((o[0] - 0.075, o[1] - 0.075,
                                                                                         o[2] + 0.075, o[3] + 0.075), r)]
        print("%s outline: (%.2f, %.2f)-(%.2f, %.2f), 0.15 mm line; the footprint's own silk: %d items; meets: %s" % (
            ref, o[0], o[1], o[2], o[3], len(own), ", ".join(sorted(set(clash))) or "nothing"))
        b.Add(sh)
        added.append(sh)
        obst.append(("silk outline " + ref, (o[0] - 0.075, o[1] - 0.075, o[2] + 0.075, o[3] + 0.075)))
        ps = sorted(fp.Pads(), key=lambda q: q.GetNumber())
        q1, q2 = ps[0].GetPosition(), ps[1].GetPosition()
        mx, my = mm(q1.x + q2.x) / 2, mm(q1.y + q2.y) / 2
        vert = abs(q1.x - q2.x) < abs(q1.y - q2.y)          # pads one above the other: the cut line runs across
        for sgn in (-1, 1):
            tk = p.PCB_SHAPE(b)
            tk.SetShape(p.SHAPE_T_SEGMENT)
            if vert:
                e = o[2] if sgn > 0 else o[0]
                a, c = (e + sgn * 0.3, my), (e + sgn * 1.1, my)
            else:
                e = o[3] if sgn > 0 else o[1]
                a, c = (mx, e + sgn * 0.3), (mx, e + sgn * 1.1)
            tk.SetStart(p.VECTOR2I(F(a[0]), F(a[1])))
            tk.SetEnd(p.VECTOR2I(F(c[0]), F(c[1])))
            tk.SetLayer(p.F_SilkS)
            tk.SetWidth(F(0.15))
            r = (min(a[0], c[0]) - 0.075, min(a[1], c[1]) - 0.075, max(a[0], c[0]) + 0.075, max(a[1], c[1]) + 0.075)
            clash = [n for n, rr in obst if hit(r, rr)]
            print("%s cut mark: (%.2f, %.2f)-(%.2f, %.2f); meets: %s" % (ref, a[0], a[1], c[0], c[1],
                                                                          ", ".join(sorted(set(clash))) or "nothing"))
            b.Add(tk)
            added.append(tk)
            obst.append(("silk cut " + ref, r))
    best = None
    near = [o for _, o in obst if hit(o, (cx - KMAX / 4 - 8, cy - KMAX / 4 - 8, cx + KMAX / 4 + 8, cy + KMAX / 4 + 8))]
    for s, ang, ws in [(s_, a_, w_) for w_ in (1.0, 0.8, 0.7) for a_ in (0, 90) for s_ in texts]:
        pen = {1.0: 0.0, 0.8: 1.5, 0.7: 3.0}[ws] + 0.5 * s.count("\n") + (1.0 if ang else 0.0)
        t = new_text(s, ang, ws)
        t.SetPosition(p.VECTOR2I(F(cx), F(cy)))
        r0 = rect(t.GetBoundingBox())
        w, h = r0[2] - r0[0], r0[3] - r0[1]
        for k in range(0, KMAX + 1):
            if best and k * 0.25 + pen > best[0] + 0.36:
                break
            for i in range(-k, k + 1):
                for j in range(-k, k + 1):
                    if max(abs(i), abs(j)) != k:
                        continue
                    x, y = cx + i * 0.25, cy + j * 0.25
                    r = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                    d = math.hypot(i * 0.25, j * 0.25)
                    if (best is None or d + pen < best[0] - 1e-9) and free(r, near):
                        best = (d + pen, s, x, y, w, h, ang, ws, d)
    if not best:
        print("%s: NO SPOT for %r" % (ref, texts))
        continue
    _, s, x, y, w, h, ang, ws, d = best
    t = new_text(s, ang, ws)
    t.SetPosition(p.VECTOR2I(F(x), F(y)))
    b.Add(t)
    added.append(t)
    obst.append(("silk text " + ref, rect(t.GetBoundingBox())))
    print("%s: %r at (%.2f, %.2f), %d deg, char width %.1f, %.1f x %.1f mm, %.1f mm from the jumper's centre "
          "(%.2f, %.2f)" % (ref, s, x, y, ang, ws, w, h, d, cx, cy))
if not DRY:
    b.Save(B)
