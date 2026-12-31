"""Read-only: candidate spots for the charger jumpers (JP701, JP702, JP801) on a board that doesn't have them yet,
using KiCad's own stock footprints (their real courtyards and pad sizes), plus the copper the net changes touch.
usage: $PY Scripts/hand/charger_jumper_spots.py RobotBoardV1.kicad_pcb        (KiCad's bundled Python; saves nothing)
MainBoardChargerSW 2 (checker on 4be9720, findings 3, 5, 6): stock courtyards, not estimates; JP801 kept clear of
fine-pitch pads because it's bridged by hand in the field; JP702's pads kept clear of the guarded high-Z TMR_RC.
Other parts' courtyards are taken as their bounding boxes (conservative). Pad gaps are edge to edge, as rectangles."""
import math, sys, pcbnew
LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Jumper.pretty"
b = pcbnew.LoadBoard(sys.argv[1])
mm, MM = pcbnew.ToMM, pcbnew.FromMM
short = lambda n: n.split("/")[-1]
fps = {f.GetReference(): f for f in b.GetFootprints()}

def where(r):
    f = fps[r]; p = f.GetPosition()
    return "%s at (%.3f, %.3f) rot %.0f %s" % (r, mm(p.x), mm(p.y), f.GetOrientationDegrees(),
                                              "top" if f.GetLayer() == pcbnew.F_Cu else "bottom")

for r in ("Q704", "R708", "U702", "U703", "U504", "R518"):
    print(where(r), "|", ", ".join("%s:%s@(%.3f,%.3f)" % (p.GetNumber(), short(p.GetNetname()), mm(p.GetPosition().x),
                                                         mm(p.GetPosition().y)) for p in fps[r].Pads()))

def rect(bb):
    return (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
def rgap(a, c):
    dx = max(c[0] - a[2], a[0] - c[2], 0); dy = max(c[1] - a[3], a[1] - c[3], 0)
    return math.hypot(dx, dy)
def inside(pt, a):
    return a[0] <= pt[0] <= a[2] and a[1] <= pt[1] <= a[3]

crt = []
for f in b.GetFootprints():
    cy = f.GetCourtyard(pcbnew.F_CrtYd)
    if cy.OutlineCount():
        crt.append((f.GetReference(), rect(cy.BBox())))
    elif f.GetLayer() == pcbnew.F_Cu or any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in f.Pads()):
        crt.append((f.GetReference(), rect(f.GetBoundingBox(False, False))))
def fine_pitch(f):
    ps = [p.GetPosition() for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    return min((math.hypot(mm(a.x - c.x), mm(a.y - c.y)) for i, a in enumerate(ps) for c in ps[i + 1:]), default=9) <= 0.8
pads = []
for f in b.GetFootprints():
    fp_ = fine_pitch(f)
    for p in f.Pads():
        if p.IsOnLayer(pcbnew.F_Cu):
            pads.append((f.GetReference(), p.GetNumber(), short(p.GetNetname()), rect(p.GetBoundingBox()), fp_))
items = []   # F.Cu tracks/arcs and all vias: (net, kind, rect, (x0, y0, x1, y1), half-width)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        w = mm(t.GetWidth(pcbnew.F_Cu)); x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
        items.append((short(t.GetNetname()), "via", (x - w / 2, y - w / 2, x + w / 2, y + w / 2), (x, y, x, y), w / 2))
    elif t.GetLayer() == pcbnew.F_Cu:
        s, e = t.GetStart(), t.GetEnd(); w = mm(t.GetWidth())
        items.append((short(t.GetNetname()), "trk", rect(t.GetBoundingBox()), (mm(s.x), mm(s.y), mm(e.x), mm(e.y)), w / 2))
def seg_rect_gap(sg, hw, r):
    # sample the segment (fine enough at 0.05 mm) against a rectangle
    x0, y0, x1, y1 = sg; n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 0.05))
    return min(rgap((x0 + (x1 - x0) * k / n,) * 1 + (y0 + (y1 - y0) * k / n,) * 1 + (x0 + (x1 - x0) * k / n,) * 1 +
                    (y0 + (y1 - y0) * k / n,) * 1, r) for k in range(n + 1)) - hw

def stock(fpname):
    f = pcbnew.FootprintLoad(LIB, fpname)
    f.SetPosition(pcbnew.VECTOR2I(0, 0))
    cy = rect(f.GetCourtyard(pcbnew.F_CrtYd).BBox())
    pl = [(mm(p.GetPosition().x), mm(p.GetPosition().y), mm(p.GetSize().x), mm(p.GetSize().y)) for p in f.Pads()]
    return cy, pl
def place(st, x, y, rot):
    cy, pl = st
    if rot == 0:
        c = (x + cy[0], y + cy[1], x + cy[2], y + cy[3])
        ps = [(x + px - sx / 2, y + py - sy / 2, x + px + sx / 2, y + py + sy / 2) for px, py, sx, sy in pl]
    else:   # 90: (px, py) -> (py, -px), sizes swap
        c = (x + cy[1], y - cy[2], x + cy[3], y - cy[0])
        ps = [(x + py - sy / 2, y - px - sx / 2, x + py + sy / 2, y - px + sx / 2) for px, py, sx, sy in pl]
    return c, ps

# (ref, footprint, anchor, nets to keep clear of, pad gap, fine-pitch pad gap, courtyard gap, search half-width mm)
JOBS = (("JP701", "SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm", "Q704", (), 0.5, 0.5, 0.25, 14),
        ("JP702", "SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm", "U702", ("TMR_RC", "TMR_HI"), 0.5, 0.5, 0.25, 14),
        ("JP801", "SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm", "U504", (), 1.0, 2.5, 0.5, 25),
        ("JP801", "SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm", "R518", (), 1.0, 2.5, 0.5, 25))
for jp, fpname, anchor, avoid, pad_min, fine_min, crt_min, half in JOBS:
    st = stock(fpname); ap = fps[anchor].GetPosition(); ax, ay = mm(ap.x), mm(ap.y)
    win = (ax - half - 4, ay - half - 4, ax + half + 4, ay + half + 4)
    lc = [c for c in crt if rgap(c[1], win) == 0]
    lp = [p for p in pads if rgap(p[3], win) == 0]
    li = [i for i in items if rgap(i[2], win) == 0]
    print("\n%s: %s, stock courtyard %.2f x %.2f mm; near %s. Rules: courtyard gap >= %.2f mm to other courtyards, pad "
          "edge >= %.1f mm from any other pad and >= %.1f mm from a fine-pitch part's pad (pitch <= 0.8 mm)%s"
          % (jp, fpname, st[0][2] - st[0][0], st[0][3] - st[0][1], where(anchor), crt_min, pad_min, fine_min,
             "; pads >= 1.0 mm from %s copper and pads (guarded high-Z, rule R3)" % "/".join(avoid) if avoid else ""))
    found = []
    for xi in range(-half * 10, half * 10 + 1, 5):
        for yi in range(-half * 10, half * 10 + 1, 5):
            x, y = round(ax + xi / 10, 2), round(ay + yi / 10, 2)
            for rot in (0, 90):
                c, ps = place(st, x, y, rot)
                g = min((rgap(c, r) for _, r in lc), default=9)
                if g < crt_min:
                    continue
                pg = min((rgap(q, p[3]) for q in ps for p in lp), default=9)
                fg = min((rgap(q, p[3]) for q in ps for p in lp if p[4]), default=9)
                if pg < pad_min or fg < fine_min:
                    continue
                ag = min([rgap(q, p[3]) for q in ps for p in lp if p[2] in avoid] +
                         [seg_rect_gap(i[3], i[4], q) for q in ps for i in li if i[0] in avoid and rgap(i[2], c) < 3] + [9])
                if ag < 1.0:
                    continue
                cu = {}
                for i in li:
                    if rgap(i[2], c) == 0 and seg_rect_gap(i[3], i[4], c) <= 0:
                        cu[i[0]] = cu.get(i[0], 0) + 1
                found.append((bool(cu), math.hypot(xi, yi) / 10, x, y, rot, g, pg, fg, ag, cu))
    found.sort(key=lambda q: (q[0], q[1]))
    for cu_, d, x, y, rot, g, pg, fg, ag, cu in found[:4]:
        print("  (%.2f, %.2f) rot %d, %.1f mm from %s: courtyard gap %.2f mm, nearest pad %.2f mm, nearest fine-pitch pad "
              "%s, %stop copper/vias in the courtyard: %s"
              % (x, y, rot, d, anchor, g, pg, "%.2f mm" % fg if fg < 9 else "> 3 mm",
                 ("%s %.2f mm, " % ("/".join(avoid), ag)) if avoid else "", cu or "none"))
    if not found:
        print("  none within %d mm" % half)

print("\nR518 pad 2 (GND today, 3V3 after the change) and what's on it:")
p2 = [q for q in fps["R518"].Pads() if q.GetNumber() == "2"][0]
for t in b.GetTracks():
    if short(t.GetNetname()) != "GND":
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        if math.hypot(mm(t.GetPosition().x - p2.GetPosition().x), mm(t.GetPosition().y - p2.GetPosition().y)) < 1.5:
            print("  GND via at (%.3f, %.3f), %.2f mm, drill %.2f" % (mm(t.GetPosition().x), mm(t.GetPosition().y),
                                                                  mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrillValue())))
    elif p2.HitTest(t.GetStart()) or p2.HitTest(t.GetEnd()):
        print("  GND track %s (%.3f, %.3f)-(%.3f, %.3f) w %.2f" % (b.GetLayerName(t.GetLayer()), mm(t.GetStart().x),
              mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth())))
for z in b.Zones():
    for ref, pt in (("R518 pad 2", p2.GetPosition()), ("the via", pcbnew.VECTOR2I(MM(223.225), MM(113.625)))):
        if z.Outline().Contains(pt):
            print("  %s is inside the %s zone outline on %s" % (ref, short(z.GetNetname()), b.GetLayerName(z.GetFirstLayer())))
print("\ncopper on nets the change touches (track, arc and via items, all layers):")
for net in ("K1_Q3", "K1_Q4", "CHG_OK_BUF", "EXP3_P14", "CHARGER_PRESENT"):
    print("  %-16s %d" % (net, sum(1 for t in b.GetTracks() if short(t.GetNetname()) == net)))
