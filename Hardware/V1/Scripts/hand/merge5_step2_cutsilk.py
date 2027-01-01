#!/usr/bin/env python3
"""MainBoardMerge5 step 2 text fixes (checker's re-check of 663aeb3, nit 1): a small "CUT" on F.Silkscreen beside
JP701's cut ticks, if one fits within the silk rules. KiCad mm, in place:

    merge5_step2_cutsilk.py <board> [--dry]

The ticks (1b) are at y 127.00, x 132.85-133.65 (west) and 136.85-137.65 (east). "CUT" is tried at 1.0 mm high,
0.15 mm stroke (the board's minimums), character width 1.0, 0.8 or 0.7 mm, upright or turned 90 deg, on a 0.1 mm
grid within 3 mm of either tick's outer end. The free-spot test is the 1b silk script's: the text's box grown
0.10 mm meets no pad or F.Mask opening and no other F.Silkscreen item, and stays 0.5 mm inside the edge. The spot
with the lowest score wins: its distance from the tick end, +0.7 mm for width 0.8, +1.4 mm for 0.7, +0.5 mm turned.
"""
import math
import sys

import pcbnew as p

B = sys.argv[1]
DRY = "--dry" in sys.argv
b = p.LoadBoard(B)
F, mm = p.FromMM, p.ToMM
M = 0.10
EDGE = (49.95 + 0.5, 49.95 + 0.5, 350.05 - 0.5, 210.05 - 0.5)
ENDS = ((132.85, 127.00, -1), (137.65, 127.00, 1))


def rect(bb):
    return (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))


def hit(a, c):
    return a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]


box = (127.0, 121.0, 144.0, 133.0)
obst = []
for fp in b.GetFootprints():
    for pd in fp.Pads():
        if (pd.IsOnLayer(p.F_Cu) or pd.IsOnLayer(p.F_Mask)) and hit(rect(pd.GetBoundingBox()), box):
            obst.append(rect(pd.GetBoundingBox()))
    for it in list(fp.GraphicalItems()) + [fp.Reference(), fp.Value()]:
        if it.GetLayer() in (p.F_SilkS, p.F_Mask) and (not hasattr(it, "IsVisible") or it.IsVisible()):
            obst.append(rect(it.GetBoundingBox()))
for it in b.GetDrawings():
    if it.GetLayer() in (p.F_SilkS, p.F_Mask):
        if isinstance(it, p.PCB_TEXT) and it.GetText() == "CUT":
            raise SystemExit("a CUT text is already on the board")
        obst.append(rect(it.GetBoundingBox()))


def text(ang, ws):
    t = p.PCB_TEXT(b)
    t.SetText("CUT")
    t.SetLayer(p.F_SilkS)
    t.SetTextSize(p.VECTOR2I(F(ws), F(1.0)))
    t.SetTextThickness(F(0.15))
    t.SetHorizJustify(p.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(p.GR_TEXT_V_ALIGN_CENTER)
    t.SetTextAngleDegrees(ang)
    return t


best = None
for ws in (1.0, 0.8, 0.7):
    for ang in (0, 90):
        pen = {1.0: 0.0, 0.8: 0.7, 0.7: 1.4}[ws] + (0.5 if ang else 0.0)
        t = text(ang, ws)
        t.SetPosition(p.VECTOR2I(0, 0))
        r0 = rect(t.GetBoundingBox())
        w, h = r0[2] - r0[0], r0[3] - r0[1]
        for ex, ey, sgn in ENDS:
            for i in range(-30, 31):
                for j in range(-30, 31):
                    x, y = ex + i * 0.1, ey + j * 0.1
                    d = math.hypot(i * 0.1, j * 0.1)
                    if d > 3.0 or (best and d + pen >= best[0]):
                        continue
                    r = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                    if r[0] < EDGE[0] or r[1] < EDGE[1] or r[2] > EDGE[2] or r[3] > EDGE[3]:
                        continue
                    g = (r[0] - M, r[1] - M, r[2] + M, r[3] + M)
                    if not any(hit(g, o) for o in obst):
                        best = (d + pen, x, y, ang, ws, w, h, d, "west" if sgn < 0 else "east")
if not best:
    print("CUT: no free spot within 3 mm of either tick; the bring-up notes give the spot instead")
    sys.exit(0)
_, x, y, ang, ws, w, h, d, side = best
t = text(ang, ws)
t.SetPosition(p.VECTOR2I(F(x), F(y)))
b.Add(t)
print("CUT at (%.2f, %.2f), %d deg, char width %.1f, %.1f x %.1f mm, %.1f mm from the %s tick's end" % (
    x, y, ang, ws, w, h, d, side))
if not DRY:
    b.Save(B)
