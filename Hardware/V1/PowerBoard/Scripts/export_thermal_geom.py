#!/usr/bin/env python3
"""Export a filled board's copper, vias, pads and bottom mask openings to the JSON the checker's thermal model reads
(Tools/Thermal/thermal-2026-12-23.py, copied here as thermal_model.py).

Run with KiCad's bundled Python (pcbnew), headless:
  .../Python.framework/Versions/Current/bin/python3 export_thermal_geom.py PowerBoardV1.kicad_pcb geom.json [--no-pads]

copper: every filled zone polygon (with its holes) per copper layer, then every SMD pad's copper on its layer (so the
FET pads are copper even where a zone doesn't flow over them; --no-pads leaves them out). Net names are the short
names ("VBUS", "SH1_L"), as the model expects.
"""
import json
import sys

import pcbnew as p

LAYERS = {p.F_Cu: "F", p.In1_Cu: "In1", p.In2_Cu: "In2", p.B_Cu: "B"}
mm = p.ToMM


def short(n):
    return n.lstrip("/").split("/")[-1]


def polys(sps):
    out = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        outer = [[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())]
        holes = []
        for j in range(sps.HoleCount(i)):
            h = sps.Hole(i, j)
            holes.append([[mm(h.CPoint(k).x), mm(h.CPoint(k).y)] for k in range(h.PointCount())])
        out.append((outer, holes))
    return out


def main():
    b = p.LoadBoard(sys.argv[1])
    with_pads = "--no-pads" not in sys.argv
    copper, vias, pads, mask = [], [], [], []
    for z in b.Zones():
        if z.GetIsRuleArea():
            continue
        for lay, ln in LAYERS.items():
            if not z.IsOnLayer(lay):
                continue
            for outer, holes in polys(z.GetFilledPolysList(lay)):
                copper.append(dict(layer=ln, net=short(z.GetNetname()), outer=outer, holes=holes))
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            vias.append([mm(t.GetPosition().x), mm(t.GetPosition().y), short(t.GetNetname()), mm(t.GetDrillValue())])
        elif t.GetLayer() in LAYERS:
            sps = p.SHAPE_POLY_SET()
            t.TransformShapeToPolygon(sps, t.GetLayer(), 0, 10000, p.ERROR_INSIDE)
            for outer, holes in polys(sps):
                copper.append(dict(layer=LAYERS[t.GetLayer()], net=short(t.GetNetname()), outer=outer, holes=holes))
    for f in b.GetFootprints():
        for pd in f.Pads():
            bb = pd.GetBoundingBox()
            smd = pd.GetAttribute() == p.PAD_ATTRIB_SMD
            drill = mm(pd.GetDrillSize().x) if pd.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH) else 0.0
            pads.append(dict(ref=f.GetReference(), num=pd.GetNumber(), net=short(pd.GetNetname()), smd=smd,
                             drill=drill, box=[mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())],
                             area=mm(bb.GetWidth()) * mm(bb.GetHeight())))
            if with_pads and smd and pd.GetNetname():
                for lay, ln in LAYERS.items():
                    if pd.IsOnLayer(lay):
                        sps = p.SHAPE_POLY_SET()
                        pd.TransformShapeToPolygon(sps, lay, 0, 10000, p.ERROR_INSIDE)
                        for outer, holes in polys(sps):
                            copper.append(dict(layer=ln, net=short(pd.GetNetname()), outer=outer, holes=holes))
    for d in b.GetDrawings():
        if d.GetLayer() == p.B_Mask and d.GetShape() == p.SHAPE_T_POLY:
            # Draft6 openings are polygons with small tented holes around foreign vias: their bounding box is used
            # (the holes are < 2 % of the area; the model treats the opening as bare)
            bb = d.GetBoundingBox()
            mask.append([mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())])
        if d.GetLayer() == p.B_Mask and d.GetShape() == p.SHAPE_T_RECT:
            s, e = d.GetStart(), d.GetEnd()
            mask.append([min(mm(s.x), mm(e.x)), min(mm(s.y), mm(e.y)), max(mm(s.x), mm(e.x)), max(mm(s.y), mm(e.y))])
    json.dump(dict(copper=copper, vias=vias, pads=pads, mask=mask), open(sys.argv[2], "w"))
    print("copper polygons %d, vias %d, pads %d, mask openings %d" % (len(copper), len(vias), len(pads), len(mask)))


main()
