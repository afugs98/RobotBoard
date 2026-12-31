"""Read-only: where the charger jumpers could go on the board, and which copper the net changes touch."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
fps = {f.GetReference(): f for f in b.GetFootprints()}
def where(r):
    f = fps[r]; p = f.GetPosition()
    return "%s at (%.2f, %.2f) rot %.0f %s" % (r, mm(p.x), mm(p.y), f.GetOrientationDegrees(), "top" if f.GetLayer() == pcbnew.F_Cu else "bottom")
for r in ("Q704", "R708", "Q703", "Q727", "Q729", "U702", "U703", "U504", "R518", "R803", "U801"):
    f = fps[r]
    print(where(r), "|", ", ".join("%s:%s@(%.2f,%.2f)" % (p.GetNumber(), p.GetNetname().split("/")[-1], mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in f.Pads()))
# top-side keep-outs: every footprint's courtyard (or bbox) on F, plus THT bodies on any side
boxes = []
for f in b.GetFootprints():
    cy = f.GetCourtyard(pcbnew.F_CrtYd)
    if cy.OutlineCount():
        bb = cy.BBox()
    elif f.GetLayer() == pcbnew.F_Cu or any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in f.Pads()):
        bb = f.GetBoundingBox(False, False)
    else:
        continue
    boxes.append((f.GetReference(), mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
tracks = [(t.GetNetname(), t) for t in b.GetTracks()]
def free(cx, cy, w, h, gap=0.25):
    x0, y0, x1, y1 = cx - w / 2 - gap, cy - h / 2 - gap, cx + w / 2 + gap, cy + h / 2 + gap
    return not any(not (bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1) for _, bx0, by0, bx1, by1 in boxes)
def copper_in(cx, cy, w, h):
    box = pcbnew.BOX2I(pcbnew.VECTOR2I(pcbnew.FromMM(cx - w / 2), pcbnew.FromMM(cy - h / 2)),
                       pcbnew.VECTOR2L(pcbnew.FromMM(w), pcbnew.FromMM(h)))
    out = {}
    for n, t in tracks:
        if t.GetLayer() in (pcbnew.F_Cu,) or t.Type() == pcbnew.PCB_VIA_T:
            if t.HitTest(box, False):
                out[n] = out.get(n, 0) + 1
    return out
# courtyard sizes from KiCad's stock footprints (3-pad: 3.6 x 1.5 pads span, courtyard ~4.2 x 2.0; 2-pad ~2.9 x 2.0)
JP = {"JP701": (2.9, 2.0, "Q704"), "JP702": (4.2, 2.0, "U702"), "JP801": (4.2, 2.0, "U504")}
for jp, (w, h, anchor) in JP.items():
    ap = fps[anchor].GetPosition(); ax, ay = mm(ap.x), mm(ap.y)
    best = []
    for dx10 in range(-120, 121, 5):
        for dy10 in range(-120, 121, 5):
            cx, cy = round(ax + dx10 / 10, 2), round(ay + dy10 / 10, 2)
            for rot, (ww, hh) in ((0, (w, h)), (90, (h, w))):
                if free(cx, cy, ww, hh):
                    d = (dx10 ** 2 + dy10 ** 2) ** 0.5 / 10
                    best.append((d, cx, cy, rot, ww, hh))
    best = [(bool(copper_in(cx, cy, ww, hh)), d, cx, cy, rot, ww, hh) for d, cx, cy, rot, ww, hh in best if d <= 10]
    best.sort()
    best = [x[1:] for x in best]
    print("\n%s (%.1f x %.1f mm courtyard, EST) near %s:" % (jp, w, h, where(anchor)))
    seen = 0
    for d, cx, cy, rot, ww, hh in best:
        cu = {k.split("/")[-1]: v for k, v in copper_in(cx, cy, ww, hh).items()}
        print("  (%.2f, %.2f) rot %d, %.1f mm from %s, top copper/vias in the box: %s" % (cx, cy, rot, d, anchor, cu or "none"))
        seen += 1
        if seen == 6: break
# copper that sits on a net the change renames or moves
print("\ncopper on nets the change touches (count of track/arc/via items):")
for net in ("K1_Q3", "K1_Q4", "CHG_OK_BUF", "EXP3_P14", "CHARGER_PRESENT", "CHG_OK"):
    print("  %-16s %d" % (net, sum(1 for n, _ in tracks if n.split("/")[-1] == net)))
for ref, pad in (("U702", "6"), ("R518", "2"), ("R518", "1"), ("U504", "17")):
    p = [q for q in fps[ref].Pads() if q.GetNumber() == pad][0]
    hit = [t for n, t in tracks if t.GetNetname() == p.GetNetname() and t.HitTest(p.GetPosition(), 0) if True]
    near = sum(1 for n, t in tracks if n == p.GetNetname() and p.HitTest(t.GetStart() if t.Type() != pcbnew.PCB_VIA_T else t.GetPosition()) or (n == p.GetNetname() and t.Type() != pcbnew.PCB_VIA_T and p.HitTest(t.GetEnd())))
    print("  %s pad %s now on %s: %d track ends/vias on the pad" % (ref, pad, p.GetNetname().split("/")[-1], near))
