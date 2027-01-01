#!/usr/bin/env python3
"""MainBoardMerge5 1b, fix 1's other half: U724's 3V3 feed, thin. KiCad mm, in place:

    merge5_fix1b_3v3thin.py <board>

MOTOR_BUS_IN's 1.0 mm trunk is back in its 8e4ecd2 corridor (F.Cu y ~192.5, x 64-98, then up x 63.5 to F103), so
U724 and R701 sit in a pocket between the trunk and the board's west and south edges. The router (job R1, --only=3V3)
joined them the one way it found: 166 mm up the west edge, round F103's north end, to C210.1's small F.Cu 3V3 pour and
the In2 pour at (117.67, 73.38). No shorter way exists under the router's rules: plane_reach found no path to the
3V3 plane with windows up to 130 mm, with START_RAW's copper taken out too; B.Cu under the trunk is PACK_IN's and
PACK_PROT's pours and CON2_LO. R1 sized it for 2 A (0.55 mm, 1.2 mm vias) because R701 (330R) counted as carrying the
net's current; with R701 and the other 330R LED feeds in REF_AMPS (<= 10 mA), this copper carries at most U724's
~7 mA and R701's 10 mA. So its tracks go to 0.25 mm and its vias to 0.6/0.3, on the same centrelines (only smaller,
so no clearance gets worse). The copper is the chain from R701.1 to C210.1's pour, walked fresh here.
Except R1's link from C210.1's small F.Cu pour to the In2 via at (117.67, 73.38) (x >= 98.9, y 66-76): it also
carries that pour's share of the net (check_routing WIDTH: 2 A, 0.51 mm and 3 A vias), so it keeps R1's 0.55 mm and
1.2/0.6 vias (and gets them back on a board where the first version of this step thinned it).
The router joins its own segments by overlap, not always end to end (raster steps): at 0.55 mm a segment's end 0.2 mm
off the next one's centreline still joined; at 0.25 mm it doesn't. So every chain end that no longer meets another
chain item gets a 0.25 mm link to the nearest point of the item it overlapped before, inside the old 0.55 mm copper
(the first try left one such gap at (104.68, 73.63), which DRC caught as a missing connection). Running it again on
a board already narrowed only adds the missing links.
"""
import sys

import pcbnew as p

B = sys.argv[1]
b = p.LoadBoard(B)
b.BuildConnectivity()
F, mm = p.FromMM, p.ToMM
net = [c for c, n in b.GetNetsByNetcode().items() if n.GetNetname().split("/")[-1] == "3V3"][0]
r701 = [pd for pd in b.FindFootprintByReference("R701").Pads() if pd.GetNumber() == "1"][0]
pads = {}
for fp in b.GetFootprints():
    for pd in fp.Pads():
        if pd.GetNetCode() == net:
            pads[fp.GetReference() + "." + pd.GetNumber()] = pd
zones = [z for z in b.Zones() if z.GetNetCode() == net]
items = [t for t in b.GetTracks() if t.GetNetCode() == net]


TOL = F(0.15)                                          # walk tolerance: R1's 0.55 mm overlap joints


def touches(a, c, tol=TOL):
    if a.Type() == p.PCB_VIA_T and c.Type() == p.PCB_VIA_T:
        return a.GetPosition() == c.GetPosition()
    if c.Type() == p.PCB_VIA_T:
        a, c = c, a
    if a.Type() == p.PCB_VIA_T:
        q = a.GetPosition()
        return c.HitTest(q, tol) if c.Type() != p.PCB_VIA_T else False
    pts = (a.GetStart(), a.GetEnd())
    return a.GetLayer() == c.GetLayer() and (any(c.HitTest(q, tol) for q in pts) or
                                             any(a.HitTest(q, tol) for q in (c.GetStart(), c.GetEnd())))


def on_pour(t):
    q = t.GetPosition() if t.Type() == p.PCB_VIA_T else None
    pts = [q] if q is not None else [t.GetStart(), t.GetEnd()]
    for z in zones:
        for lay in z.GetLayerSet().Seq():
            if (t.Type() == p.PCB_VIA_T or t.GetLayer() == lay) and any(z.HitTestFilledArea(lay, x) for x in pts):
                return True
    return False


def on_pad(t, skip):
    pts = [t.GetPosition()] if t.Type() == p.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
    return [k for k, pd in pads.items() if k not in skip and any(pd.HitTest(x) for x in pts) and
            (t.Type() == p.PCB_VIA_T or pd.IsOnLayer(t.GetLayer()))]


seen, todo, stop = [], [t for t in items if t.Type() != p.PCB_VIA_T and
                        any(r701.HitTest(x) for x in (t.GetStart(), t.GetEnd()))], []
while todo:
    t = todo.pop()
    if any(t is s for s in seen):
        continue
    seen.append(t)
    hit = on_pad(t, {"R701.1", "U724.4"})
    if hit or on_pour(t):
        stop.append((hit, t))
        continue
    todo += [c for c in items if not any(c is s for s in seen) and touches(t, c)]
n_t = n_v = n_k = 0


def zone_link(t):   # by its ends or center, not the bounding box (a 0.25 mm track's box reaches 0.125 mm past its end)
    if t.Type() == p.PCB_VIA_T:
        q = [t.GetPosition()]
    else:
        q = [t.GetStart(), t.GetEnd()]
    return min(mm(v.x) for v in q) >= 98.9 and min(mm(v.y) for v in q) >= 66.0 and max(mm(v.y) for v in q) <= 76.0


for t in seen:
    if zone_link(t):
        if t.Type() == p.PCB_VIA_T and t.GetWidth(p.F_Cu) < F(1.2):
            t.SetWidth(F(1.2)); t.SetDrill(F(0.6)); n_k += 1
        elif t.Type() != p.PCB_VIA_T and t.GetWidth() < F(0.55) and t.GetLength() > F(0.5):
            t.SetWidth(F(0.55)); n_k += 1
        continue
    if t.Type() == p.PCB_VIA_T:
        if t.GetWidth(p.F_Cu) > F(0.6):
            t.SetWidth(F(0.6)); t.SetDrill(F(0.3)); n_v += 1
    elif t.GetWidth() > F(0.25):
        t.SetWidth(F(0.25)); n_t += 1


def joined_end(t, q):
    """q, an end of chain track t, meets another chain item, a pad or a pour at the new widths."""
    for c in seen:
        if c is t:
            continue
        if c.Type() == p.PCB_VIA_T:
            if c.HitTest(q, 0):
                return True
        elif c.GetLayer() == t.GetLayer() and c.HitTest(q, 0):
            return True
    if any(pd.HitTest(q) and pd.IsOnLayer(t.GetLayer()) for pd in pads.values()):
        return True
    return any(z.HitTestFilledArea(t.GetLayer(), q) for z in zones if z.IsOnLayer(t.GetLayer()))


def nearest_on(c, q):
    a, e = c.GetStart(), c.GetEnd()
    dx, dy = e.x - a.x, e.y - a.y
    L2 = float(dx * dx + dy * dy)
    u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((q.x - a.x) * dx + (q.y - a.y) * dy) / L2))
    return p.VECTOR2I(int(round(a.x + u * dx)), int(round(a.y + u * dy)))


links = []
for t in list(seen):
    if t.Type() == p.PCB_VIA_T:
        continue
    for q in (t.GetStart(), t.GetEnd()):
        if joined_end(t, q):
            continue
        best = None
        for c in seen:
            if c is t or c.Type() == p.PCB_VIA_T or c.GetLayer() != t.GetLayer() or not c.HitTest(q, TOL):
                continue
            r = nearest_on(c, q)
            d = ((r.x - q.x) ** 2 + (r.y - q.y) ** 2) ** 0.5
            if best is None or d < best[0]:
                best = (d, r)
        if best is None:
            continue
        k = p.PCB_TRACK(b)
        k.SetStart(q); k.SetEnd(best[1]); k.SetWidth(F(0.25)); k.SetLayer(t.GetLayer()); k.SetNetCode(net)
        b.Add(k)
        links.append(k)
        print("  link %s (%.3f, %.3f) -> (%.3f, %.3f), %.3f mm" % (b.GetLayerName(t.GetLayer()), mm(q.x), mm(q.y),
                                                                  mm(best[1].x), mm(best[1].y), mm(best[0])))
seen += links
L = sum(mm(t.GetLength()) for t in seen if t.Type() != p.PCB_VIA_T)
print("3V3 R701.1 chain: %d items, %.1f mm; %d tracks -> 0.25 mm, %d vias -> 0.6/0.3, %d links; %d items of the "
      "pour link back to 0.55 mm / 1.2 mm; ends at %s" % (len(seen), L, n_t, n_v, len(links), n_k, ["%s %s (%.2f, %.2f)" % (h or "pour", "via" if t.Type() == p.PCB_VIA_T else "trk",
                                                      mm(t.GetPosition().x), mm(t.GetPosition().y)) for h, t in stop]))
p.ZONE_FILLER(b).Fill(b.Zones())
b.Save(B)
