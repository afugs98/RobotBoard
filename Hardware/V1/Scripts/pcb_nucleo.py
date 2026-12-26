"""MainBoardNucleo: board outline 300 x 160 mm (x 50-350, y 50-210) and the Nucleo footprint in the new strip.
Nothing else is moved or routed. Run with KiCad's bundled Python, headless.
Fix pass (checker N8): safe to re-run. The outline is stretched only if its right edge is still at x = 250, and the
Nucleo is added only if H1503 isn't on the board yet. build_layout.py does NOT know about either: fold this in before
the next layout run, or run this script after it."""
import sys
import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
mm = pcbnew.FromMM
moved = 0
edge_x = [pcbnew.ToMM(p.x) for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts
          for p in (d.GetStart(), d.GetEnd())]
stretch = max(edge_x) < 251          # still the 200 x 160 board: stretch it once
for d in (b.GetDrawings() if stretch else []):
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    pts = [d.GetStart(), d.GetEnd()]
    if d.GetShape() == pcbnew.SHAPE_T_ARC:
        pts.append(d.GetArcMid())
    xs = [pcbnew.ToMM(p.x) for p in pts]
    if all(x >= 247.9 for x in xs):                       # right-hand corner arcs and the right edge: +100 mm
        d.Move(pcbnew.VECTOR2I(mm(100), 0))
        moved += 1
    elif d.GetShape() == pcbnew.SHAPE_T_SEGMENT and max(xs) > 247.9:   # top and bottom edges: stretch the right end
        s, e = d.GetStart(), d.GetEnd()
        if pcbnew.ToMM(s.x) > 247.9:
            d.SetStart(pcbnew.VECTOR2I(s.x + mm(100), s.y))
        else:
            d.SetEnd(pcbnew.VECTOR2I(e.x + mm(100), e.y))
        moved += 1
print("edge items changed:", moved, "" if stretch else "(outline already %.0f mm wide: left alone)" % (max(edge_x) - 50))
if b.FindFootprintByReference("H1503"):
    print("H1503 already on the board: left alone")
    b.Save(path)
    sys.exit(0)
fp = pcbnew.FootprintLoad("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Module.pretty",
                          "ST_Morpho_Connector_144_STLink_MountingHoles")
fp.SetReference("H1503")
fp.SetValue("NUCLEO-H755ZI-Q (MB1363) outline and 5 holes")
fp.SetFPID(pcbnew.LIB_ID("Module", "ST_Morpho_Connector_144_STLink_MountingHoles"))
fp.SetPath(pcbnew.KIID_PATH("/b35e8831-d64b-5a6a-adde-fc1bf149d039/0cf85434-534e-5c28-8f0a-054a38929154"))
b.Add(fp)
fp.SetOrientationDegrees(180)
# UM2408 frame X = x + 3.25, Y = 101.6 - y; placement study: board x = 344 - X, y = 54 + Y (rotated 180)
fp.SetPosition(pcbnew.VECTOR2I(mm(340.75), mm(155.6)))
for p in fp.Pads():
    if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
        print("hole at %.2f, %.2f" % (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)))
bb = fp.GetBoundingBox(False, False)
print("footprint box x %.2f-%.2f y %.2f-%.2f" % (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetRight()),
                                                pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetBottom())))
b.Save(path)
print("saved")
