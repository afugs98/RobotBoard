#!/usr/bin/env python3
"""MainBoardMerge5 step 1b, fix 1 (the coordinator, on CheckMerge5's finding 1): the motor-bus copper at F103 back at
the Power class's width. KiCad's bundled Python; KiCad mm throughout:

    merge5_fix1b_power.py <in.kicad_pcb> <out.kicad_pcb> <8e4ecd2.kicad_pcb> <u724_3v3.uuids>

1. F103 (the Bel 0679L 2410) goes back to its own spot from 8e4ecd2, horizontal at (66.0, 138.0) rot 0: pad 1
   (MOTOR_BUS_IN) at x 63.545 sits on the old trunk's end, pad 2 (MOTOR_BUS) at x 68.455 on MOTOR_BUS's old 0.8 mm
   via and its 1.0 mm B.Cu trunk. The Merge5 update had turned it 90 degrees at (62.25, 136.0), which left only
   0.55 mm paths to both trunks.
2. MOTOR_BUS_IN: its Merge5 copper (84 mm of 0.55 mm from F103.1 to J102.1) comes out, and 8e4ecd2's trunk goes back
   exactly (31 tracks at 1.0 mm on F.Cu, one 0.8/0.4 via, B.Cu to J102.1, all of it MOTOR_BUS_IN's own copper on that
   board). R772's 1.0 mm F.Cu link to the trunk stays; its via and B.Cu stub go (the trunk is on F.Cu there).
3. MOTOR_BUS: the six 0.55 mm tracks and the 0.8 mm via between the turned F103.2 and the trunk come out.
4. 3V3: U724's 65 mm spur from the plane_reach step (the walked items in u724_3v3.uuids, found with
   rs/m5/chain.py, but not the U724.4 to R701.1 link) comes out: it lay in MOTOR_BUS_IN's old corridor. U724 draws
   <= 0.33 mA from it (route_width: LTV-817S); plane_reach lays it again, thin, afterwards.
5. F103's pads get Bel's copper (Datasheets/BelFuse-0679L-Series.pdf p.2: rated on 1 oz copper 5 mm wide; the
   footprint's note): an F.Cu pour on each pad, solid pad connection, 0.25 mm clearance (Power), priority 7.
   Pad 1: x 59.0-64.6, y 134.0-139.6 (5.6 x 5.6 mm). Pad 2: x 66.6-69.8, y 132.0-140.5 (3.2 x 8.5 mm: BRK_PG on the
   left and GATE_12V on the right leave 3.2 mm; the pour runs 8.5 mm along the pad instead).
"""
import sys

import pcbnew as p

IN, OUT, F4, UU = sys.argv[1:5]
b = p.LoadBoard(IN)
f4 = p.LoadBoard(F4)
F, mm = p.FromMM, p.ToMM


def short(n):
    return n.split("/")[-1]


def netcode(board, name):
    return [n for n in board.GetNetsByNetcode().values() if short(n.GetNetname()) == name][0].GetNetCode()


log = []
trash = []                        # removed items stay referenced until the save (SWIG frees them otherwise)
# 1. F103
fp = b.FindFootprintByReference("F103")
old = (mm(fp.GetPosition().x), mm(fp.GetPosition().y), fp.GetOrientationDegrees())
fp.SetOrientationDegrees(0)
fp.SetPosition(p.VECTOR2I(F(66.0), F(138.0)))
log.append("F103 (%.2f, %.2f) rot %g -> (66.00, 138.00) rot 0; pads %s" % (old + (
    ", ".join("%s (%.3f, %.3f)" % (pd.GetNumber(), mm(pd.GetPosition().x), mm(pd.GetPosition().y)) for pd in fp.Pads()),)))
# 2. MOTOR_BUS_IN
mbi = netcode(b, "MOTOR_BUS_IN")
keep_link = lambda t: (t.Type() == p.PCB_TRACE_T and t.GetLayer() == p.F_Cu and abs(mm(t.GetWidth()) - 1.0) < 1e-3
                       and {(round(mm(t.GetStart().x), 2), round(mm(t.GetStart().y), 2)),
                            (round(mm(t.GetEnd().x), 2), round(mm(t.GetEnd().y), 2))} ==
                       {(98.88, 194.18), (97.47, 195.68)})
gone = [t for t in b.GetTracks() if t.GetNetCode() == mbi and not keep_link(t)]
kept = [t for t in b.GetTracks() if t.GetNetCode() == mbi and keep_link(t)]
assert len(kept) == 1, "R772's link not found"
for t in gone:
    b.Remove(t)
    trash.append(t)
log.append("MOTOR_BUS_IN: %d items out (%.1f mm of track), R772's 1.0 mm link kept" % (
    len(gone), sum(mm(t.GetLength()) for t in gone if t.Type() == p.PCB_TRACE_T)))
n_add, L_add = 0, 0.0
m4 = netcode(f4, "MOTOR_BUS_IN")
for t in f4.GetTracks():
    if t.GetNetCode() != m4:
        continue
    if t.Type() == p.PCB_VIA_T:
        v = p.PCB_VIA(b)
        v.SetPosition(t.GetPosition())
        v.SetWidth(t.GetWidth(p.F_Cu))
        v.SetDrill(t.GetDrillValue())
        v.SetLayerPair(p.F_Cu, p.B_Cu)
        v.SetViaType(p.VIATYPE_THROUGH)
        v.SetNetCode(mbi)
        b.Add(v)
    else:
        n = p.PCB_TRACK(b)
        n.SetStart(t.GetStart())
        n.SetEnd(t.GetEnd())
        n.SetWidth(t.GetWidth())
        n.SetLayer(t.GetLayer())
        n.SetNetCode(mbi)
        b.Add(n)
        L_add += mm(t.GetLength())
    n_add += 1
log.append("MOTOR_BUS_IN: 8e4ecd2's trunk back: %d items, %.1f mm of track" % (n_add, L_add))
# 3. MOTOR_BUS
mb = netcode(b, "MOTOR_BUS")
gone = [t for t in b.GetTracks() if t.GetNetCode() == mb and (
    (t.Type() == p.PCB_TRACE_T and abs(mm(t.GetWidth()) - 0.55) < 1e-3) or
    (t.Type() == p.PCB_VIA_T and abs(mm(t.GetPosition().x) - 64.72) < 0.02 and abs(mm(t.GetPosition().y) - 140.62) < 0.02))]
assert len(gone) == 7, len(gone)
for t in gone:
    b.Remove(t)
    trash.append(t)
log.append("MOTOR_BUS: %d items out (%.1f mm of 0.55 mm track and the via at (64.72, 140.62))" % (
    len(gone), sum(mm(t.GetLength()) for t in gone if t.Type() == p.PCB_TRACE_T)))
# 4. the 3V3 spur
uu = set(open(UU).read().split())
gone = [t for t in b.GetTracks() if t.m_Uuid.AsString() in uu and
        not (mm(t.GetBoundingBox().GetRight()) < 63.0)]              # the U724.4 to R701.1 link stays
for t in gone:
    b.Remove(t)
    trash.append(t)
log.append("3V3: U724's spur, %d items out (%.1f mm of track, %d vias); %d item(s) of the U724.4-R701.1 link kept" % (
    len(gone), sum(mm(t.GetLength()) for t in gone if t.Type() == p.PCB_TRACE_T),
    sum(1 for t in gone if t.Type() == p.PCB_VIA_T), len(uu) - len(gone)))
# 5. F103's pours
for name, (x0, y0, x1, y1) in (("MOTOR_BUS_IN", (59.0, 134.0, 64.6, 139.6)), ("MOTOR_BUS", (66.6, 132.0, 69.8, 140.5))):
    z = p.ZONE(b)
    z.SetLayer(p.F_Cu)
    z.SetNetCode(netcode(b, name))
    z.SetZoneName("F103 %s copper (Bel 0679L: 5 mm)" % name)
    z.SetAssignedPriority(7)
    z.SetLocalClearance(F(0.25))
    z.SetMinThickness(F(0.25))
    z.SetPadConnection(p.ZONE_CONNECTION_FULL)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(F(x), F(y))
    b.Add(z)
    log.append("pour %s: F.Cu x %.1f-%.1f, y %.1f-%.1f, priority 7, 0.25 mm clearance, solid pads" % (name, x0, x1, y0, y1))
p.ZONE_FILLER(b).Fill(b.Zones())
b.Save(OUT)
print("\n".join(log))
