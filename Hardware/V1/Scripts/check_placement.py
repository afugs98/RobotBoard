#!/usr/bin/env python3
"""MainBoardPlacement (2026-12-28): placement checks on the board file. Run with KiCad's bundled Python (pcbnew):

    check_placement.py [board] [--tall out.json]

1. Zio sockets (also run by build_layout.py, which fails the build on any problem): every pad n of J1502-J1505 must sit
   on Zio pin n of the Nucleo, from an independent copy of the table in
   Jobs/2026-12-RobotBoard/Research/2026-12-28-ZioPositionsFromUM2408.md (H1503's own frame), turned with H1503's
   pose as read from the board, and against hand-computed KiCad points for each socket's first and last pins.
2. Every part in design.py is on the board, on the top side, inside the outline.
3. No two courtyards overlap (polygon test, not just boxes).
4. The Nucleo's keep-outs: under the Nucleo (KiCad x 273.95-344.05, y 53.89-187.39) only H1503, the four sockets and
   parts no taller than 1.25 mm (listed; fix pass: the lead's limit for the interface block, inside the study's 4.5 mm;
   UNDER_OK lists the exceptions); the ST-LINK plug corridor (x 285-301, y 187.39-210) and the RJ45 overhang clear;
   no courtyard within 3.6 mm of any of H1503's five standoff holes (sockets and H1503 excepted). For each hole, the
   room between a SPACER_OD round spacer and the nearest socket body is reported (a WARN line if it is under 0).
5. Heights: every part's height from its KiCad 3D model (the STEP file's z extent, with the model's offset, scale and
   rotation), or an EST from HEIGHT_EST below where KiCad ships no model. Prints the parts taller than 4.5 mm and
   every part within 10 mm of the Nucleo, with the cable direction for connectors. --tall writes them as JSON.

Exit code 1 if any check fails. Coordinates in the report are KiCad absolute mm (board mm + 50).
"""
import glob
import json
import math
import os
import re
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

MODELS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels"
T = 0.001                                   # mm tolerance for pad positions

# ---------------------------------------------------------------- 1. Zio sockets
# Independent copy of the research note's table (H1503 frame, mm): rows, odd-pin x, even-pin x, first row y, last row y
ZIO = {"CN7": (10, 53.34, 55.88, 1.016, 23.876), "CN8": (8, 7.62, 10.16, 10.16, 27.94),
       "CN9": (15, 7.62, 10.16, 33.02, 68.58), "CN10": (17, 53.34, 55.88, 27.94, 68.58)}
H1503_AT, H1503_ROT = (340.75, 155.6), 180.0          # the brief: KiCad (340.75, 155.6), 180 deg, F.Cu
# Hand-computed (KiCad absolute = (340.75 - x, 155.6 - y) for a 180 deg turn): socket, pin -> (x, y)
HAND = {("CN7", 1): (287.41, 154.584), ("CN7", 20): (284.87, 131.724),
        ("CN8", 1): (333.13, 145.44), ("CN8", 15): (333.13, 127.66), ("CN8", 16): (330.59, 127.66),
        ("CN9", 1): (333.13, 122.58), ("CN9", 30): (330.59, 87.02),
        ("CN10", 1): (287.41, 127.66), ("CN10", 2): (284.87, 127.66), ("CN10", 34): (284.87, 87.02)}


def mmxy(v):
    return p.ToMM(v.x), p.ToMM(v.y)


def socket_refs():
    import design
    by_role = {q["role"]: q["ref"] for q in design.PARTS if q.get("role")}
    return {cn: by_role["J_" + cn] for cn in ZIO}


def zio_check(board):
    probs = []
    h = board.FindFootprintByReference("H1503")
    if h is None:
        return "Zio sockets: H1503 missing", ["H1503 (the Nucleo footprint) is not on the board"]
    hx, hy = mmxy(h.GetPosition())
    hr = h.GetOrientationDegrees() % 360
    if h.IsFlipped() or h.GetLayer() != p.F_Cu:
        probs.append("H1503 is on the bottom side: a flip mirrors x, the Zio map would be wrong")
    if abs(hx - H1503_AT[0]) > T or abs(hy - H1503_AT[1]) > T or abs(hr - H1503_ROT) > 1e-6:
        probs.append("H1503 at (%.3f, %.3f) %.1f deg, the study's spot is (%.2f, %.2f) %.0f deg"
                     % (hx, hy, hr, H1503_AT[0], H1503_AT[1], H1503_ROT))
    a = math.radians(hr)

    def frame(fx, fy):                    # KiCad's footprint rotation, y down
        return hx + fx * math.cos(a) + fy * math.sin(a), hy - fx * math.sin(a) + fy * math.cos(a)
    npads = 0
    for cn, ref in sorted(socket_refs().items()):
        rows, xo, xe, y0, y1 = ZIO[cn]
        if abs(y0 + (rows - 1) * 2.54 - y1) > T:
            probs.append("%s: table rows don't add up (%.3f + %d x 2.54 != %.3f)" % (cn, y0, rows - 1, y1))
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            probs.append("%s (%s) is not on the board" % (ref, cn)); continue
        if fp.IsFlipped() or fp.GetLayer() != p.F_Cu:
            probs.append("%s (%s) is on the bottom side" % (ref, cn))
        pads = {pd.GetNumber(): mmxy(pd.GetPosition()) for pd in fp.Pads() if pd.GetNumber()}
        if set(pads) != {str(n) for n in range(1, 2 * rows + 1)}:
            probs.append("%s (%s): pads %s, want 1-%d" % (ref, cn, sorted(pads, key=int), 2 * rows))
        for n in range(1, 2 * rows + 1):
            row = (n - 1) // 2
            ex, ey = frame(xo if n % 2 else xe, y0 + row * 2.54)
            if str(n) not in pads:
                continue
            px, py = pads[str(n)]
            npads += 1
            if abs(px - ex) > T or abs(py - ey) > T:
                probs.append("%s (%s) pad %d at (%.3f, %.3f), Zio pin %d is at (%.3f, %.3f)"
                             % (ref, cn, n, px, py, n, ex, ey))
            if (cn, n) in HAND:
                hx_, hy_ = HAND[(cn, n)]
                if abs(px - hx_) > T or abs(py - hy_) > T:
                    probs.append("%s (%s) pad %d at (%.3f, %.3f), hand-computed (%.3f, %.3f)"
                                 % (ref, cn, n, px, py, hx_, hy_))
    return ("Zio sockets: %d pads on 4 sockets checked against the table (H1503 at (%.2f, %.2f), %.0f deg), "
            "%d hand-computed points; %d problems" % (npads, hx, hy, hr, len(HAND), len(probs))), probs


# ---------------------------------------------------------------- 2-4. placement
NUC = (273.95, 53.89, 344.05, 187.39)
CORRIDOR = (285.0, 187.39, 301.0, 210.0)
RJ45 = (292.5, 50.0, 306.7, 53.89)
STANDOFF_R = 3.6
UNDER_MAX = 1.25                      # mm: fix pass (lead): TSSOP / SOT-23 / 0402-0805 under the Nucleo, "<= 1.2 mm";
                                      # an 0805 MLCC of 10 uF is 1.25 mm thick (its KiCad model), hence 1.25. The study's
                                      # own limit is 4.5 mm (8.5 mm sockets, ~5.5 mm clear, ASSUMED)
UNDER_OK = {"MH5": "main-board M3 screw head (HEIGHT_EST 3.0 mm) under a 0.75 x 1.85 mm corner of the Nucleo, 8.5 mm up; "
                   "fit it before the Nucleo (FAB note)"}
SPACER_OD = 4.0                       # mm: round M2.5 spacer, ASSUMED (fix pass 2, the lead: 4.0 mm on all five; 4.5 mm
                                      # touched CN7's body); the stack height stays EST
# Courtyards allowed past the 0.3 mm edge margin, with the reason
EDGE_OK = {"U401": "the ESP32's stock courtyard includes its antenna clearance past the top edge (antenna at the "
                   "edge, as in Layout2; the copper keep-out is the board's rule area)"}


def courtyard(fp):
    cy = fp.GetCourtyard(p.F_CrtYd)
    if cy.OutlineCount():
        return cy
    s = p.SHAPE_POLY_SET(); s.NewOutline()
    bb = fp.GetBoundingBox(False)
    for x, y in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()), (bb.GetRight(), bb.GetBottom()),
                 (bb.GetLeft(), bb.GetBottom())):
        s.Append(x, y)
    return s


def box(poly):
    b = poly.BBox()
    return p.ToMM(b.GetLeft()), p.ToMM(b.GetTop()), p.ToMM(b.GetRight()), p.ToMM(b.GetBottom())


def rect_poly(r):
    s = p.SHAPE_POLY_SET(); s.NewOutline()
    for x, y in ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])):
        s.Append(p.FromMM(x), p.FromMM(y))
    return s


def overlap_area(a, b):
    s = a.CloneDropTriangulation() if hasattr(a, "CloneDropTriangulation") else p.SHAPE_POLY_SET(a)
    s.BooleanIntersection(b)
    return sum(s.Outline(i).Area() for i in range(s.OutlineCount())) / 1e12      # nm^2 -> mm^2


def placement_check(board):
    import design
    probs, notes = [], []
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    missing = [q["ref"] for q in design.PARTS if q["ref"] not in fps]
    if missing:
        probs.append("not on the board: %s" % missing)
    bottom = [r for r, f in fps.items() if f.IsFlipped()]
    if bottom:
        probs.append("on the bottom side: %s" % bottom)
    eb = board.GetBoardEdgesBoundingBox()
    ex0, ey0, ex1, ey1 = p.ToMM(eb.GetLeft()), p.ToMM(eb.GetTop()), p.ToMM(eb.GetRight()), p.ToMM(eb.GetBottom())
    polys = {r: courtyard(f) for r, f in fps.items()}
    boxes = {r: box(s) for r, s in polys.items()}
    for r, (x0, y0, x1, y1) in sorted(boxes.items()):
        if r in EDGE_OK:
            notes.append("%s past the edge margin, accepted: %s" % (r, EDGE_OK[r]))
            continue
        if x0 < ex0 + 0.3 - 1e-6 or y0 < ey0 + 0.3 - 1e-6 or x1 > ex1 - 0.3 + 1e-6 or y1 > ey1 - 0.3 + 1e-6:
            probs.append("%s courtyard (%.2f, %.2f)-(%.2f, %.2f) within 0.3 mm of the edge or outside" % (r, x0, y0, x1, y1))
    refs = sorted(boxes)
    nover = 0
    for i, r in enumerate(refs):
        a = boxes[r]
        for s_ in refs[i + 1:]:
            b = boxes[s_]
            if a[0] >= b[2] or b[0] >= a[2] or a[1] >= b[3] or b[1] >= a[3]:
                continue
            ar = overlap_area(polys[r], polys[s_])
            if ar > 1e-4:
                nover += 1
                probs.append("courtyards overlap: %s and %s (%.3f mm^2)" % (r, s_, ar))
    socks = set(socket_refs().values())
    allowed = socks | {"H1503"}
    nuc_poly = rect_poly(NUC)
    under = []
    for name, r_, poly in (("under the Nucleo", NUC, nuc_poly), ("in the ST-LINK plug corridor", CORRIDOR, None),
                           ("under the RJ45 overhang", RJ45, None)):
        poly = poly or rect_poly(r_)
        for r in refs:
            if r in allowed:
                continue
            b = boxes[r]
            if b[0] >= r_[2] or r_[0] >= b[2] or b[1] >= r_[3] or r_[1] >= b[3]:
                continue
            if overlap_area(polys[r], poly) > 1e-4:
                h, src = part_height(fps[r])
                if name == "under the Nucleo" and h is not None and h <= UNDER_MAX:
                    under.append((r, h, src))
                    continue
                if name == "under the Nucleo" and r in UNDER_OK:
                    notes.append("%s under the Nucleo (height %s), accepted: %s" % (r, h, UNDER_OK[r]))
                    continue
                probs.append("%s is %s (height %s)" % (r, name, "unknown" if h is None else "%.1f mm" % h))
    holes = [mmxy(pd.GetPosition()) for pd in fps["H1503"].Pads() if pd.GetAttribute() == p.PAD_ATTRIB_NPTH]
    if len(holes) != 5:
        probs.append("H1503 has %d holes, want 5" % len(holes))
    for hx, hy in holes:
        for r in refs:
            if r in allowed:
                continue
            x0, y0, x1, y1 = boxes[r]
            d = math.hypot(max(x0 - hx, 0, hx - x1), max(y0 - hy, 0, hy - y1))
            if d < STANDOFF_R:
                probs.append("%s courtyard is %.2f mm from the standoff hole at (%.2f, %.2f) (keep %.1f)"
                             % (r, d, hx, hy, STANDOFF_R))
        # socket bodies: pad rows +-1.27 mm (a 2.54 mm socket's plastic), the room a standoff has
        best = None
        for r in sorted(socks):
            pts = [mmxy(pd.GetPosition()) for pd in fps[r].Pads()]
            x0, x1 = min(x for x, _ in pts) - 1.27, max(x for x, _ in pts) + 1.27
            y0, y1 = min(y for _, y in pts) - 1.27, max(y for _, y in pts) + 1.27
            d = math.hypot(max(x0 - hx, 0, hx - x1), max(y0 - hy, 0, hy - y1))
            if best is None or d < best[0]:
                best = (d, r)
        room = best[0] - SPACER_OD / 2
        notes.append("%sstandoff hole (%.2f, %.2f): nearest socket body %s at %.3f mm from the hole centre; a %.1f mm "
                     "round spacer clears it by %.3f mm (largest that fits: %.2f mm; body = pad rows +-1.27 mm)"
                     % ("WARN " if room < 0 else "", hx, hy, best[1], best[0], SPACER_OD, room, 2 * best[0]))
    notes.append("under the Nucleo, <= %.2f mm: %d parts, tallest %.2f mm: %s" % (
        UNDER_MAX, len(under), max([h for _, h, _ in under] or [0]), ", ".join("%s %.2f" % (r, h) for r, h, _ in under)))
    summary = ("placement: %d footprints, %d design parts, %d missing, %d courtyard overlaps, %d problems"
               % (len(fps), len(design.PARTS), len(missing), nover, len(probs)))
    return summary, probs, notes


# ---------------------------------------------------------------- 5. heights
# EST heights (mm above the board) where KiCad ships no 3D model, with where the number comes from
HEIGHT_EST = {
    "Molex_Micro-Fit_3.0_43650-0215_1x02_P3.00mm_Vertical": (9.9, "EST: Molex Micro-Fit 3.0 vertical header, ~9.9 mm (typ. catalog figure, unverified)"),
    "Molex_Micro-Fit_3.0_43650-0415_1x04_P3.00mm_Vertical": (9.9, "EST: as the 1x2 vertical"),
    "NucleoZio_Socket_2x08_P2.54mm": (8.5, "the socket body the Owner buys (8.5 mm, placement study)"),
    "NucleoZio_Socket_2x10_P2.54mm": (8.5, "as above"),
    "NucleoZio_Socket_2x15_P2.54mm": (8.5, "as above"),
    "NucleoZio_Socket_2x17_P2.54mm": (8.5, "as above"),
    "ModeLink_3Pad_0603_FitB": (0.55, "a 0603 resistor (0.45-0.55 mm)"),
    "ModeLink_3Pad_0603_FitA": (0.55, "a 0603 resistor (0.45-0.55 mm)"),
    "NucleoH755ZIQ_Holes_M2.5": (0.0, "holes only on our board (fix pass); the Nucleo stack is listed separately"),
    # KiCad 10 lists these models but this install doesn't ship the files: EST from typical catalog figures, unverified
    "Molex_Micro-Fit_3.0_43045-2400_2x12_P3.00mm_Horizontal": (13.0, "EST: Micro-Fit dual-row right-angle, ~13 mm"),
    "Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal": (10.0, "EST: Micro-Fit single-row right-angle, ~10 mm"),
    "Molex_Micro-Fit_3.0_43650-0400_1x04_P3.00mm_Horizontal": (10.0, "EST: as the 1x2 right-angle"),
    "Molex_Micro-Fit_3.0_43650-0600_1x06_P3.00mm_Horizontal": (10.0, "EST: as the 1x2 right-angle"),
    "Molex_Micro-Fit_3.0_43650-0800_1x08_P3.00mm_Horizontal": (10.0, "EST: as the 1x2 right-angle"),
    "Molex_Mini-Fit_Jr_5569-02A2_2x01_P4.20mm_Horizontal": (13.5, "EST: Mini-Fit Jr right-angle, ~13.5 mm"),
    "AMASS_XT60PW-M_1x02_P7.20mm_Horizontal": (10.0, "EST: XT60 right-angle PCB plug, ~10 mm"),
    "Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin": (25.0, "EST: ATO holder with the fuse standing in it, ~25 mm"),
    "USB_C_Receptacle_HRO_TYPE-C-31-M-12": (3.3, "EST: HRO TYPE-C-31-M-12 mid-mount, ~3.3 mm"),
    "Fuse_1812_4532Metric": (1.8, "EST: 1812 PTC, <= ~1.8 mm"),
    "Texas_DGN0008B_VSSOP-8-1EP_3x3mm_P0.65mm_EP2x3mm_Mask1.88x1.98mm_ThermalVias": (1.1, "VSSOP-8, 1.1 mm max"),
    "MountingHole_3.2mm_M3": (3.0, "EST: an M3 screw head, ~2.5-3 mm"),
    "Fiducial_1mm_Mask2mm": (0.0, "copper only"),
    "TestPoint_Pad_D1.5mm": (0.0, "copper only"),
}


def resolve(fn):
    fn = re.sub(r"\$\{KICAD\d*_3DMODEL_DIR\}", MODELS, fn)
    if not os.path.exists(fn):
        alt = os.path.splitext(fn)[0] + ".step"
        if os.path.exists(alt):
            return alt
        return None
    return fn


_ZCACHE = {}
_PT = re.compile(r"CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*([-\d.Ee+]+)\s*,\s*([-\d.Ee+]+)\s*,\s*([-\d.Ee+]+)\s*\)")


def step_points(fn):
    if fn not in _ZCACHE:
        txt = open(fn, errors="replace").read()
        pts = [(float(a), float(b), float(c)) for a, b, c in _PT.findall(txt)]
        if len(pts) > 200000:                     # thin a very large model; the extent barely changes
            pts = pts[::max(1, len(pts) // 200000)]
        _ZCACHE[fn] = pts
    return _ZCACHE[fn]


def model_height(fp):
    best = None
    for m in fp.Models():
        if not m.m_Show:
            continue
        fn = resolve(m.m_Filename)
        if not fn:
            continue
        pts = step_points(fn)
        if not pts:
            continue
        rx, ry, rz = (math.radians(-v) for v in (m.m_Rotation.x, m.m_Rotation.y, m.m_Rotation.z))
        sx, sy, sz = m.m_Scale.x, m.m_Scale.y, m.m_Scale.z
        top = None
        for x, y, z in pts:
            x, y, z = x * sx, y * sy, z * sz
            y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)   # about x
            x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)  # about y
            z += m.m_Offset.z
            top = z if top is None or z > top else top
        best = top if best is None or top > best else best
    return best


def cable_dir(fp, ref, eb):
    name = str(fp.GetFPID().GetLibItemName())
    if ref[0] != "J" and "Fuseholder" not in name:
        return ""
    if "Vertical" in name or "IDC-Header" in name or "PinHeader" in name or "PinSocket" in name or "Zio" in name:
        return "up (vertical)"
    x, y = mmxy(fp.GetPosition())
    d = {"left edge": x - p.ToMM(eb.GetLeft()), "right edge": p.ToMM(eb.GetRight()) - x,
         "top edge": y - p.ToMM(eb.GetTop()), "bottom edge": p.ToMM(eb.GetBottom()) - y}
    side = min(d, key=d.get)
    return "out through the %s (horizontal)" % side if "Fuseholder" not in name else "fuse lifts out upward"


def part_height(fp):
    name = str(fp.GetFPID().GetLibItemName())
    if name in HEIGHT_EST:
        return HEIGHT_EST[name]
    h = model_height(fp)
    return (h, "KiCad 3D model") if h is not None else (None, "no 3D model and no EST")


def heights(board):
    eb = board.GetBoardEdgesBoundingBox()
    rows = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        name = str(fp.GetFPID().GetLibItemName())
        h, src = part_height(fp)
        x0, y0, x1, y1 = box(courtyard(fp))
        dn = math.hypot(max(NUC[0] - x1, 0, x0 - NUC[2]), max(NUC[1] - y1, 0, y0 - NUC[3]))
        rows.append(dict(ref=ref, fp=name, value=fp.GetValue(), height=None if h is None else round(h, 2), src=src,
                         x=round(p.ToMM(fp.GetPosition().x), 2), y=round(p.ToMM(fp.GetPosition().y), 2),
                         box=[round(v, 2) for v in (x0, y0, x1, y1)], nucleo_mm=round(dn, 2),
                         cable=cable_dir(fp, ref, eb), dnp=fp.IsDNP()))
    return rows


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    path = args[0] if args else os.path.join(HERE, "..", "RobotBoardV1.kicad_pcb")
    b = p.LoadBoard(path)
    fail = 0
    s, pr = zio_check(b)
    print(s)
    for l_ in pr:
        print("  ZIO: " + l_)
    fail += len(pr)
    s, pr, nt = placement_check(b)
    print(s)
    for l_ in pr:
        print("  PLACEMENT: " + l_)
    for l_ in nt:
        print("  note: " + l_)
    fail += len(pr)
    if "--tall" in sys.argv:
        out = sys.argv[sys.argv.index("--tall") + 1]
        rows = heights(b)
        json.dump(rows, open(out, "w"), indent=1, sort_keys=True)
        tall = sorted((r for r in rows if r["height"] is not None and r["height"] > 4.5), key=lambda r: -r["height"])
        print("parts taller than 4.5 mm: %d (all heights in %s)" % (len(tall), out))
        for r in tall:
            print("  %-6s %5.1f mm  %-55s %s %s" % (r["ref"], r["height"], r["fp"][:55], r["cable"], "DNP" if r["dnp"] else ""))
        nomodel = [r["ref"] for r in rows if r["height"] is None]
        print("no height known: %s" % nomodel)
    print("check_placement: %s" % ("FAIL (%d)" % fail if fail else "PASS"))
    sys.exit(1 if fail else 0)
