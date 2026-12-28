#!/usr/bin/env python3
"""MainBoardPlacement (2026-12-28): a top-view placement drawing of the board, to scale (1 SVG unit = 1 mm, KiCad
absolute coordinates). Run with KiCad's bundled Python:

    placement_svg.py <board.kicad_pcb> <heights.json from check_placement.py --tall> <out.svg> [x0 y0 x1 y1]

Draws every courtyard, coloured by kind: parts under the Nucleo (<= 1.25 mm), parts taller than 4.5 mm (EST or 3D-model
height labelled), connectors, other parts. Overlays the Nucleo's outline, its Zio sockets with pin 1 marked, the
standoff holes with their 3.6 mm keep-outs, the ST-LINK plug corridor, the RJ45 overhang, the new column and the
real user-USB (CN13) position. Optional crop window in KiCad mm.
"""
import json
import sys

import pcbnew as p

board_path, heights_path, out = sys.argv[1:4]
crop = [float(v) for v in sys.argv[4:8]] if len(sys.argv) >= 8 else None
b = p.LoadBoard(board_path)
H = {r["ref"]: r for r in json.load(open(heights_path))}
NUC = (273.95, 53.89, 344.05, 187.39)
SOCK = {"J1502": "CN7", "J1503": "CN8", "J1504": "CN9", "J1505": "CN10"}
mm = p.ToMM
eb = b.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = crop or (mm(eb.GetLeft()) - 4, mm(eb.GetTop()) - 14, mm(eb.GetRight()) + 4, mm(eb.GetBottom()) + 26)
s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="%.2f %.2f %.2f %.2f" width="%.0fmm" height="%.0fmm" '
     'font-family="Helvetica, Arial, sans-serif">' % (X0, Y0, X1 - X0, Y1 - Y0, X1 - X0, Y1 - Y0),
     '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="#ffffff"/>' % (X0, Y0, X1 - X0, Y1 - Y0)]
# board and the column
s.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="2" fill="#f4f7f2" stroke="#222" stroke-width="0.3"/>'
         % (mm(eb.GetLeft()), mm(eb.GetTop()), mm(eb.GetWidth()), mm(eb.GetHeight())))
s.append('<rect x="250" y="50" width="23" height="160" fill="#e8eefc" stroke="none"/>')
s.append('<text x="261.5" y="47.5" font-size="2.2" text-anchor="middle" fill="#335">new column x 250-273</text>')
# keep-outs
s.append('<rect x="285" y="187.39" width="16" height="22.61" fill="#ffe2e2" stroke="#c33" stroke-width="0.2" '
         'stroke-dasharray="1,0.6"/><text x="293" y="200" font-size="1.8" text-anchor="middle" fill="#a22">ST-LINK '
         '</text><text x="293" y="202.4" font-size="1.8" text-anchor="middle" fill="#a22">plug corridor</text>')
s.append('<rect x="292.5" y="50" width="14.2" height="3.89" fill="#ffe2e2" stroke="#c33" stroke-width="0.2"/>')


def fill_for(ref, r):
    h = r.get("height") if r else None
    x0, y0, x1, y1 = r["box"] if r else (0, 0, 0, 0)
    under = x1 > NUC[0] and x0 < NUC[2] and y1 > NUC[1] and y0 < NUC[3]
    if ref in SOCK:
        return "#7a5cff", "#3b1fbf"
    if ref == "H1503":
        return "none", "#888"
    if ref.startswith(("MH", "FID")):
        return "#dddddd", "#666"
    if under:
        return "#9be29b", "#2b7a2b"
    if h is not None and h > 4.5:
        return "#ffb36b", "#b85c00"
    if ref[0] == "J":
        return "#ffe08a", "#a07800"
    return "#d9dde3", "#6b7280"


for fp in b.GetFootprints():
    ref = fp.GetReference()
    r = H.get(ref)
    cy = fp.GetCourtyard(p.F_CrtYd)
    fl, st = fill_for(ref, r)
    for i in range(cy.OutlineCount()):
        ol = cy.Outline(i)
        pts = " ".join("%.2f,%.2f" % (mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)) for k in range(ol.PointCount()))
        s.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="0.12" fill-opacity="%s"/>'
                 % (pts, fl, st, "0.15" if ref == "H1503" else "0.85"))
    if ref in SOCK:
        for pd in fp.Pads():
            c = pd.GetPosition()
            one = pd.GetNumber() == "1"
            s.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s"/>' % (mm(c.x), mm(c.y), 0.75 if one else 0.45,
                                                                      "#ff2a2a" if one else "#ffffff"))
    big = (r and r.get("height") and r["height"] > 4.5) or ref[0] in "JKU" or ref in ("L2101", "L2102", "Q1101")
    if big and ref != "H1503":
        bb = cy.BBox()
        cx, cy_ = mm(bb.GetCenter().x), mm(bb.GetCenter().y)
        lab = ref + ("" if not (r and r.get("height") and r["height"] > 4.5) else " %.1f" % r["height"])
        fs = 1.6 if ref[0] in "JK" else 1.2
        s.append('<text x="%.2f" y="%.2f" font-size="%.1f" text-anchor="middle" fill="#111">%s</text>'
                 % (cx, cy_ + 0.5, fs, lab))
    if ref in SOCK:
        bb = cy.BBox()
        s.append('<text x="%.2f" y="%.2f" font-size="2" text-anchor="middle" fill="#3b1fbf" '
                 'transform="rotate(-90 %.2f %.2f)">%s %s</text>'
                 % (mm(bb.GetCenter().x) - 3.6, mm(bb.GetCenter().y), mm(bb.GetCenter().x) - 3.6,
                    mm(bb.GetCenter().y), ref, SOCK[ref]))
# the Nucleo and its holes
s.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="none" stroke="#1d4ed8" stroke-width="0.4" '
         'stroke-dasharray="2,1"/>' % (NUC[0], NUC[1], NUC[2] - NUC[0], NUC[3] - NUC[1]))
s.append('<text x="309" y="70" font-size="3" text-anchor="middle" fill="#1d4ed8">NUCLEO-H755ZI-Q (H1503)</text>')
s.append('<text x="309" y="74" font-size="2" text-anchor="middle" fill="#1d4ed8">on 8.5 mm Zio sockets, top-up, '
         'turned 180 deg</text>')
s.append('<text x="299.6" y="57" font-size="1.6" text-anchor="middle" fill="#a22">RJ45 (top edge)</text>')
s.append('<rect x="318.35" y="53.89" width="9.5" height="5" fill="none" stroke="#a22" stroke-width="0.2"/>'
         '<text x="323.1" y="62" font-size="1.4" text-anchor="middle" fill="#a22">CN13 user USB (real, ~x 318-328)</text>')
for pd in b.FindFootprintByReference("H1503").Pads():
    if pd.GetAttribute() == p.PAD_ATTRIB_NPTH:
        c = pd.GetPosition()
        s.append('<circle cx="%.2f" cy="%.2f" r="3.6" fill="none" stroke="#c33" stroke-width="0.2" '
                 'stroke-dasharray="0.8,0.5"/><circle cx="%.2f" cy="%.2f" r="2.25" fill="none" stroke="#333" '
                 'stroke-width="0.2"/><circle cx="%.2f" cy="%.2f" r="1.45" fill="#333"/>'
                 % (mm(c.x), mm(c.y), mm(c.x), mm(c.y), mm(c.x), mm(c.y)))
# legend
ly = mm(eb.GetBottom()) + 5
items = [("#9be29b", "part under the Nucleo (&lt;= 1.25 mm)"), ("#7a5cff", "Zio socket (red dot = pin 1)"),
         ("#ffb36b", "taller than 4.5 mm (height, mm)"), ("#ffe08a", "connector"), ("#d9dde3", "other part"),
         ("#ffe2e2", "keep-out: ST-LINK plug corridor, RJ45 overhang; holes 2.9 mm (M2.5), solid circle = 4.5 mm spacer, dashed = 3.6 mm keep-out")]
for i, (c, t) in enumerate(items):
    x = mm(eb.GetLeft()) + (i % 3) * 100
    y = ly + (i // 3) * 5
    s.append('<rect x="%.1f" y="%.1f" width="4" height="3" fill="%s" stroke="#444" stroke-width="0.1"/>'
             '<text x="%.1f" y="%.1f" font-size="2.2" fill="#111">%s</text>' % (x, y, c, x + 5.5, y + 2.5, t))
s.append('<text x="%.1f" y="%.1f" font-size="2.4" fill="#111">Robot main board V1, MainBoardPlacementFix 2026-12-28: '
         'courtyards, top view, 1:1 in mm (KiCad coordinates). Placement only, no tracks. NOT FOR FAB.</text>'
         % (mm(eb.GetLeft()), mm(eb.GetBottom()) + 18))
s.append("</svg>")
open(out, "w").write("\n".join(s))
print("wrote", out)
