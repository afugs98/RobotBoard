#!/usr/bin/env python3
"""Read the main board's mechanical facts into one JSON file. Run with KiCad's bundled Python (pcbnew):

    $KPY extract_board.py <board.kicad_pcb> <out.json>

What it writes (all in BOARD mm: origin at the board's lower-left corner, x right, y UP; KiCad's own
coordinates are kept as "kicad" where useful):
- the outline (Edge.Cuts, arcs as short segments) and the board thickness;
- every mounting hole (MountingHole footprints and H1503's five Nucleo standoff holes) with its drill;
- the Nucleo (H1503): pose, F.Fab outline, the RJ45 and ST-LINK USB boxes, with the direction their cables leave;
- every Zio socket pad (J1502-J1505): socket name (CN7...), pin number, position;
- every connector (ref J...), fuse holder and part taller than 4.5 mm: courtyard outline, height and where the height
  comes from, cable direction, DNP;
- for every footprint: its 3D model status (a model file KiCad finds, a model listed but not shipped, or none).

Heights and cable directions come from the board's own checker, <board dir>/Scripts/check_placement.py
(part_height, cable_dir), so they match the placement report. If that file is missing, heights come from the 3D
models only and cable directions from the nearest edge.
"""
import json
import math
import os
import re
import sys

import pcbnew as p

MODELS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels"
TALL = 4.5          # mm: parts taller than this go on the print, with every connector


def main(board_path, out_path):
    board_path = os.path.abspath(board_path)
    sys.path.insert(0, os.path.join(os.path.dirname(board_path), "Scripts"))
    try:
        import check_placement as cp
    except Exception as e:                               # noqa: BLE001
        print("note: no check_placement.py next to the board (%s); heights from 3D models only" % e)
        cp = None

    b = p.LoadBoard(board_path)
    eb = b.GetBoardEdgesBoundingBox()

    # ---- outline, first in KiCad mm; the board origin is the outline's own extent (not counting the line width)
    kraw = []
    for d in b.GetDrawings():
        if d.GetLayer() != p.Edge_Cuts:
            continue
        st = d.GetShape()
        if st == p.SHAPE_T_SEGMENT:
            kraw.append([_mm(d.GetStart()), _mm(d.GetEnd())])
        elif st == p.SHAPE_T_ARC:
            c = _mm(d.GetCenter()); r = p.ToMM(d.GetRadius())
            a0 = math.radians(d.GetArcAngleStart().AsDegrees()); sweep = math.radians(d.GetArcAngle().AsDegrees())
            n = max(4, int(abs(sweep) / math.radians(10)))
            kraw.append([(c[0] + r * math.cos(a0 + sweep * i / n), c[1] + r * math.sin(a0 + sweep * i / n))
                         for i in range(n + 1)])
        elif st == p.SHAPE_T_RECT:
            a, c = _mm(d.GetStart()), _mm(d.GetEnd())
            kraw.append([a, (c[0], a[1]), c, (a[0], c[1]), a])
        elif st == p.SHAPE_T_CIRCLE:
            c = _mm(d.GetCenter()); r = p.ToMM(d.GetRadius())
            kraw.append([(c[0] + r * math.cos(t / 36 * 2 * math.pi), c[1] + r * math.sin(t / 36 * 2 * math.pi))
                         for t in range(37)])
    allx = [q[0] for pl in kraw for q in pl]; ally = [q[1] for pl in kraw for q in pl]
    X0, Y1 = min(allx), max(ally)                                # KiCad x of the left edge, y of the bottom edge
    W, H = max(allx) - X0, Y1 - min(ally)

    def bxy(kx, ky):                                             # KiCad mm -> board mm, y up
        return round(kx - X0, 4), round(Y1 - ky, 4)

    def vxy(v):
        return bxy(p.ToMM(v.x), p.ToMM(v.y))

    outline = [[bxy(*q) for q in pl] for pl in kraw]

    fps = {f.GetReference(): f for f in b.GetFootprints()}

    def courtyard_pts(fp):
        cy = fp.GetCourtyard(p.F_CrtYd)
        if cy.OutlineCount():
            ol = cy.Outline(0)
            return [vxy(ol.CPoint(i)) for i in range(ol.PointCount())]
        bb = fp.GetBoundingBox(False)
        return [bxy(p.ToMM(x), p.ToMM(y)) for x, y in ((bb.GetLeft(), bb.GetTop()), (bb.GetRight(), bb.GetTop()),
                                                        (bb.GetRight(), bb.GetBottom()), (bb.GetLeft(), bb.GetBottom()))]

    # ---- 3D models
    def model_status(fp):
        ms = [m for m in fp.Models()]
        if not ms:
            return "none", []
        files = []
        found = False
        for m in ms:
            fn = m.m_Filename
            res = re.sub(r"\$\{KICAD\d*_3DMODEL_DIR\}", MODELS, fn)
            res = res.replace("${KIPRJMOD}", os.path.dirname(board_path))
            ok = os.path.exists(res) or os.path.exists(os.path.splitext(res)[0] + ".step")
            found = found or (ok and m.m_Show)
            files.append(dict(file=fn, found=ok, shown=bool(m.m_Show)))
        return ("model" if found else "missing"), files

    # ---- holes
    holes = []
    for r, f in sorted(fps.items()):
        name = str(f.GetFPID().GetLibItemName())
        if "MountingHole" in name or r == "H1503":
            for pd in f.Pads():
                if pd.GetDrillSizeX() <= 0:
                    continue
                x, y = vxy(pd.GetPosition())
                holes.append(dict(ref=r, x=x, y=y, drill=round(p.ToMM(pd.GetDrillSizeX()), 3),
                                  plated=pd.GetAttribute() != p.PAD_ATTRIB_NPTH, fp=name,
                                  kicad=[round(p.ToMM(pd.GetPosition().x), 3), round(p.ToMM(pd.GetPosition().y), 3)],
                                  use="Nucleo standoff (M2.5)" if r == "H1503" else "main-board mounting"))

    # ---- the Nucleo (H1503)
    nuc = None
    h = fps.get("H1503")
    if h is not None:
        segs, texts = [], []
        for g in h.GraphicalItems():
            if g.GetLayer() != p.F_Fab:
                continue
            if isinstance(g, p.PCB_TEXT) or g.GetClass() in ("PCB_TEXT", "FP_TEXT", "MGRAPHIC_TEXT"):
                try:
                    texts.append((g.GetText(), vxy(g.GetPosition())))
                except Exception:                         # noqa: BLE001
                    pass
            elif g.GetShape() == p.SHAPE_T_SEGMENT:
                segs.append((vxy(g.GetStart()), vxy(g.GetEnd())))
        # group connected axis-aligned segments into rectangles
        groups = []
        for s_ in segs:
            hit = [g_ for g_ in groups if any(_near(q, e) for e in s_ for seg in g_ for q in seg)]
            new = [s_]
            for g_ in hit:
                new += g_; groups.remove(g_)
            groups.append(new)
        rects = []
        for g_ in groups:
            xs = [q[0] for seg in g_ for q in seg]; ys = [q[1] for seg in g_ for q in seg]
            rects.append([min(xs), min(ys), max(xs), max(ys)])
        rects.sort(key=lambda r_: -(r_[2] - r_[0]) * (r_[3] - r_[1]))
        outline_r = rects[0] if rects else None
        boxes = {}
        for t, (tx, ty) in texts:
            for r_ in rects[1:]:
                if r_[0] <= tx <= r_[2] and r_[1] <= ty <= r_[3]:
                    boxes[t] = r_
        cx, cy = (outline_r[0] + outline_r[2]) / 2, (outline_r[1] + outline_r[3]) / 2
        feats = {}
        for t, r_ in boxes.items():
            mx, my = (r_[0] + r_[2]) / 2, (r_[1] + r_[3]) / 2
            dx, dy = mx - cx, my - cy                      # cable leaves away from the Nucleo's middle
            d = (1 if dx > 0 else -1, 0) if abs(dx) > abs(dy) else (0, 1 if dy > 0 else -1)
            feats[t] = dict(box=[round(v, 3) for v in r_], dir=d)
        nuc = dict(ref="H1503", pos=vxy(h.GetPosition()), rot=h.GetOrientationDegrees(), flipped=h.IsFlipped(),
                   outline=[round(v, 3) for v in outline_r], features=feats,
                   local_outline=None)

    # ---- Zio socket pads
    zio = []
    for r, f in sorted(fps.items()):
        name = str(f.GetFPID().GetLibItemName())
        if not name.startswith("NucleoZio_Socket"):
            continue
        m = re.search(r"(CN\d+)", f.GetValue())
        cn = m.group(1) if m else r
        for pd in f.Pads():
            x, y = vxy(pd.GetPosition())
            zio.append(dict(ref=r, cn=cn, pin=int(pd.GetNumber()), x=x, y=y))

    # ---- parts: connectors, fuse holders, tall parts; and every part's model status
    parts, models = [], []
    for r, f in sorted(fps.items()):
        name = str(f.GetFPID().GetLibItemName())
        st, files = model_status(f)
        if cp is not None:
            hgt, src = cp.part_height(f)
            cable = cp.cable_dir(f, r, eb)
        else:
            hgt, src, cable = None, "unknown", ""
        models.append(dict(ref=r, fp=name, lib=str(f.GetFPID().GetLibNickname()), status=st, files=files,
                           height=None if hgt is None else round(hgt, 2), height_src=src, dnp=f.IsDNP(),
                           value=f.GetValue()))
        keep = r.startswith("J") or "Fuseholder" in name or (hgt is not None and hgt > TALL)
        if not keep:
            continue
        x, y = vxy(f.GetPosition())
        parts.append(dict(ref=r, fp=name, value=f.GetValue(), x=x, y=y, rot=f.GetOrientationDegrees(),
                          courtyard=courtyard_pts(f), height=None if hgt is None else round(hgt, 2), height_src=src,
                          cable=cable, dnp=f.IsDNP(), zio=name.startswith("NucleoZio_Socket"),
                          kicad=[round(p.ToMM(f.GetPosition().x), 3), round(p.ToMM(f.GetPosition().y), 3)]))

    out = dict(board=board_path, width=round(W, 3), height=round(H, 3), kicad_origin=[X0, Y1],
               thickness=round(p.ToMM(b.GetDesignSettings().GetBoardThickness()), 3),
               outline=outline, holes=holes, nucleo=nuc, zio=zio, parts=parts, models=models)
    json.dump(out, open(out_path, "w"), indent=1)
    print("extract_board: %.1f x %.1f mm, %d holes, %d Zio pads, %d connectors/tall parts, %d footprints -> %s"
          % (W, H, len(holes), len(zio), len(parts), len(models), out_path))


def _mm(v):
    return p.ToMM(v.x), p.ToMM(v.y)


def _near(a, b, tol=1e-3):
    return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
