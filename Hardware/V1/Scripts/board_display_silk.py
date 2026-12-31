#!/usr/bin/env python3
"""MainBoardRouteSmall (2026-12-30, after 03c9070): non-copper changes only, on the routed board. KiCad's bundled Python:

    board_display_silk.py <board in> <board out>

- Copies every symbol field (value, LCSC, Notes, ...) from the schematic's netlist onto the board's footprints, as
  board_display_move.py does, but never a pad net, a position or a footprint: J1901's BOM line (a 1x8 male pin header,
  cable only) and the J1901 / J2105 notes.
- Adds the J1 warning on F.Silkscreen beside each display header (checker 12-30, display pins item 5): "5V: J1 OPEN"
  level with J2105 pin 1, the 5 V pin, on its far side from J2107 (re-checks of 969a54b and 662099f) and "3V3: J1 SHORTED" beside J1901 (right of its lower end since L1101 moved, MainBoardRouteSmall fixes 2): the header's
  supply and the module's J1 setting. "3V3 IN: J1 SHORTED" (15.7 mm) doesn't fit between Q1902 and L1101. Reading
  bottom to top, 1.0 mm high, 0.15 mm stroke (JLC's minimum text). Run twice, it replaces its own two texts.
- Fails if any track, via or zone would change (it doesn't touch them) or a text would sit on a pad.
"""
import os
import shutil
import subprocess
import sys
import tempfile

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
V1 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sexpr  # noqa: E402

KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
OX = OY = 50.0
SRC, DST = sys.argv[1], sys.argv[2]
# board mm: text centre, rotation; the text's long axis runs along y
TEXTS = [("5V: J1 OPEN", 199.50, 64.11, 90.0),       # level with J2105 pin 1, on its far side from J2107: C2016 / R2034 end x 198.55, J2105 from x 200.5
         ("3V3: J1 SHORTED", 200.75, 112.75, 90.0)]  # MainBoardRouteSmall fixes 2: L1101 moved up to y 106-112.5, so
                                                      # the old spot left of J1901 (194.60, 102.60) is gone; now right
                                                      # of J1901's lower end (J1901 x 196.0-199.6, y 89.0-110.4)
MINE = {t[0] for t in TEXTS}
BOARD_ONLY = ("H1503", "MH", "FID")


def read_netlist():
    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, "n.net")
    subprocess.run([KCLI, "sch", "export", "netlist", "-o", out, os.path.join(V1, "RobotBoardV1.kicad_sch")],
                   check=True, capture_output=True)
    root = sexpr.parse(open(out).read())[0]
    shutil.rmtree(tmp)
    comps = {}
    for c in sexpr.findall(sexpr.find(root, "components"), "comp"):
        fields = {}
        fl = sexpr.find(c, "fields")
        for f in (sexpr.findall(fl, "field") if fl else []):
            nm = sexpr.find(f, "name")[1]
            if len(f) > 2 and nm not in ("Footprint", "Datasheet", "Description"):
                fields[nm] = f[2]
        comps[sexpr.find(c, "ref")[1]] = dict(value=sexpr.find(c, "value")[1], fields=fields)
    return comps


def copper(b):
    out = []
    for t in b.GetTracks():
        out.append((t.GetClass(), t.GetNetname(), t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x,
                    t.GetEnd().y, t.GetWidth() if t.Type() != p.PCB_VIA_T else t.GetBoundingBox().GetWidth()))
    for z in b.Zones():
        out.append(("ZONE", z.GetNetname(), z.GetLayerSet().FmtHex(), z.Outline().Format()))
    return sorted(out, key=str)


COMPS = read_netlist()
b = p.LoadBoard(SRC)
before = copper(b)
fps = {f.GetReference(): f for f in b.GetFootprints()}
changed = []
for r, c in sorted(COMPS.items()):
    fp = fps[r]
    old = (fp.GetValue(), {f_.GetName(): f_.GetText() for f_ in fp.GetFields()})
    fp.SetValue(c["value"])
    for k_, v_ in c["fields"].items():
        new_f = k_ not in {f_.GetName() for f_ in fp.GetFields()}
        fp.SetField(k_, v_)
        if new_f:
            fp.GetField(k_).SetVisible(False)
            fp.GetField(k_).SetLayer(p.F_Fab)
    if old != (fp.GetValue(), {f_.GetName(): f_.GetText() for f_ in fp.GetFields()}):
        changed.append(r)

pads = [pd for f in b.GetFootprints() for pd in f.Pads() if pd.IsOnLayer(p.F_Cu)]
for d in [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetText() in MINE]:
    b.Delete(d)  # on a re-run: replace this script's own texts (pads listed first: SWIG trips after a Remove)
for text, x, y, rot in TEXTS:
    t = p.PCB_TEXT(b)
    t.SetText(text)
    t.SetLayer(p.F_SilkS)
    t.SetTextSize(p.VECTOR2I(p.FromMM(1.0), p.FromMM(1.0)))
    t.SetTextThickness(p.FromMM(0.15))
    t.SetTextAngleDegrees(rot)
    t.SetPosition(p.VECTOR2I(p.FromMM(x + OX), p.FromMM(y + OY)))
    b.Add(t)
    bb = t.GetBoundingBox()
    box = [round(p.ToMM(v) - 50, 2) for v in (bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom())]
    grown = p.BOX2I(bb.GetPosition(), bb.GetSize())
    grown.Inflate(p.FromMM(0.15))
    hit = [pd.GetParentFootprint().GetReference() + "." + pd.GetNumber() for pd in pads
           if grown.Intersects(pd.GetBoundingBox())]
    print("silk %r at (%.2f, %.2f) rot %.0f, box %s%s" % (text, x, y, rot, box, ("; NEAR PADS " + ", ".join(hit)) if hit else ""))
    if hit:
        raise SystemExit("text within 0.15 mm of a pad: not saved")
if copper(b) != before:
    raise SystemExit("copper changed: not saved")
b.Save(DST)
print("fields changed on: %s" % " ".join(changed))
print("tracks, vias and zones unchanged; saved %s" % DST)
