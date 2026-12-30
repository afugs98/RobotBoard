#!/usr/bin/env python3
"""MainBoardRouteSmall (2026-12-30): put the display / SD change (Wags, Owner approved; Firmware agreed) on the PLACED
board without re-running build_layout.py, so every other part keeps its checked spot. KiCad's bundled Python:

    board_display_change.py <placed board in> <board out>

- Reads the schematic's netlist (kicad-cli, as build_layout.py does) and sets every pad's net, every value, field and
  symbol path from it, so renamed nets (H7_BOOT0 -> U504_P02_SPARE) and moved pins follow the schematic.
- J2105: the 2x7 box header becomes a 1x9 pin header. J1901 keeps its 1x8 footprint and spot (new pin order only; a
  1x9 would overlap J1101 by 0.66 mm: J1902 above and J1101 below leave 23.29 mm, a 1x9 courtyard is 23.95). New: J2107 (SD header, 1x5) beside
  J2105 and R2163 (the 0R MISO link) next to J2105 pin 9. All inside J2105's old courtyard (x 200.5-210.49,
  y 61.0-87.53), so nothing else has to move. D2128 (DISP_TRST's ESD footprint) is gone.
- Prints old and new positions. Fails if a part named here isn't where it expects, or if the board and the netlist
  disagree on any other part.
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

import design  # noqa: E402

KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
FPLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
OX = OY = 50.0
SRC, DST = sys.argv[1], sys.argv[2]

# board mm (KiCad = board + 50): pin 1 position and rotation of each swapped or new part
POSE = {
    "J2105": (202.32, 64.105, 0.0),   # 1x9, pins down; centred on the old 2x7's pin rows (y 66.645-81.885)
    "J2107": (207.40, 64.105, 0.0),   # 1x5 beside J2105, same top, same direction (cable up)
    "R2163": (207.40, 84.425, 0.0),   # 0603 level with J2105 pin 9 (y 84.425)
}
REMOVE = {"D2128"}
BOARD_ONLY = ("H1503", "MH", "FID")   # build_layout.py's board-only footprints (no symbol)


def mm(v):
    return p.FromMM(v)


def read_netlist():
    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, "n.net")
    subprocess.run([KCLI, "sch", "export", "netlist", "-o", out, os.path.join(V1, "RobotBoardV1.kicad_sch")],
                   check=True, capture_output=True)
    root = sexpr.parse(open(out).read())[0]
    shutil.rmtree(tmp)
    comps, padnet = {}, {}
    for c in sexpr.findall(sexpr.find(root, "components"), "comp"):
        ref = sexpr.find(c, "ref")[1]
        sp = sexpr.find(c, "sheetpath")
        fields = {}
        fl = sexpr.find(c, "fields")
        for f in (sexpr.findall(fl, "field") if fl else []):
            nm = sexpr.find(f, "name")[1]
            if len(f) > 2 and nm not in ("Footprint", "Datasheet", "Description"):
                fields[nm] = f[2]
        props = {sexpr.find(pr, "name")[1] for pr in sexpr.findall(c, "property")}
        comps[ref] = dict(path=sexpr.find(sp, "tstamps")[1] + sexpr.find(c, "tstamps")[1],
                          value=sexpr.find(c, "value")[1], fields=fields, dnp="dnp" in props,
                          no_bom="exclude_from_bom" in props)
    for n in sexpr.findall(sexpr.find(root, "nets"), "net"):
        name = sexpr.find(n, "name")[1]
        for nd in sexpr.findall(n, "node"):
            padnet[(sexpr.find(nd, "ref")[1], sexpr.find(nd, "pin")[1])] = name
    return comps, padnet


p.KIID.SeedGenerator(20261230)          # deterministic UUIDs, as build_layout.py
COMPS, PADNET = read_netlist()
PART = {q["ref"]: q for q in design.PARTS}
b = p.LoadBoard(SRC)
nets = {ni.GetNetname(): ni for ni in b.GetNetsByNetcode().values()}


def net(name):
    if name not in nets:
        n = p.NETINFO_ITEM(b, name)
        b.Add(n)
        nets[name] = n
    return nets[name]


def load_fp(fpid):
    lib, name = fpid.split(":")
    d = os.path.join(FPLIB, lib + ".pretty")
    if not os.path.isdir(d):
        d = os.path.join(V1, lib + ".pretty")
    fp = p.PCB_IO_KICAD_SEXPR().FootprintLoad(d, name)
    if fp is None:
        raise SystemExit("footprint not found: " + fpid)
    fp.SetFPID(p.LIB_ID(lib, name))
    return fp


def pin1(fp):
    q = [pd for pd in fp.Pads() if pd.GetNumber() == "1"][0].GetPosition()
    return round(p.ToMM(q.x) - OX, 3), round(p.ToMM(q.y) - OY, 3)


def crt(fp):
    c = fp.GetCourtyard(p.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else fp.GetBoundingBox()
    return tuple(round(v, 2) for v in (p.ToMM(bb.GetX()) - OX, p.ToMM(bb.GetY()) - OY,
                                       p.ToMM(bb.GetRight()) - OX, p.ToMM(bb.GetBottom()) - OY))


def place(fp, x, y, rot):
    """Pin 1 at board (x, y), rotation rot."""
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(p.VECTOR2I(mm(x + OX), mm(y + OY)))
    px, py = pin1(fp)
    fp.Move(p.VECTOR2I(mm(x - px), mm(y - py)))


fps = {f.GetReference(): f for f in b.GetFootprints()}
old = {r: (pin1(fps[r]), fps[r].GetOrientationDegrees(), crt(fps[r])) for r in ("J2105", "J1901", "D2128")}
if crt(fps["J2105"]) != (200.5, 61.0, 210.49, 87.53) or old["J1901"][0] != (197.785, 90.815):
    raise SystemExit("J2105 or J1901 isn't at its checked spot: %s" % old)

# load the new footprints first (a footprint loaded after b.Remove() came back untyped from SWIG), then remove, swap, add
NEW = {r: load_fp(PART[r]["fp"]) for r in ("J2105", "J2107", "R2163")}
GONE = [fps.pop(r) for r in sorted(REMOVE | {"J2105"})]   # taken off the board just before the save
for r in ("J2105", "J2107", "R2163"):
    fp = NEW[r]
    fp.SetReference(r)
    fp.SetLayer(p.F_Cu)
    place(fp, *POSE[r])
    b.Add(fp)
    ref = fp.Reference()            # as build_layout.py: designators on F.Fab
    ref.SetLayer(p.F_Fab)
    ref.SetTextSize(p.VECTOR2I(mm(0.8), mm(0.8)))
    ref.SetTextThickness(mm(0.12))
    fp.Value().SetVisible(False)
    fps[r] = fp

# every symbol part: value, fields, path, DNP, pad nets from the netlist
sym = set(COMPS)
board_refs = {r for r in fps if not r.startswith(BOARD_ONLY)}
if board_refs != sym:
    raise SystemExit("board and netlist differ: board only %s, netlist only %s" % (
        sorted(board_refs - sym), sorted(sym - board_refs)))
changed = []
for r in sorted(sym):
    fp, c = fps[r], COMPS[r]
    before = (fp.GetValue(), {pd.GetNumber(): pd.GetNetname() for pd in fp.Pads()})
    fp.SetValue(c["value"])
    fp.SetPath(p.KIID_PATH(c["path"]))
    for k_, v_ in c["fields"].items():
        new_f = k_ not in {f_.GetName() for f_ in fp.GetFields()}
        fp.SetField(k_, v_)
        if new_f:
            fp.GetField(k_).SetVisible(False)
            fp.GetField(k_).SetLayer(p.F_Fab)
    fp.SetDNP(c["dnp"])
    fp.SetExcludedFromBOM(c["no_bom"])
    for pd in fp.Pads():
        full = PADNET.get((r, pd.GetNumber()))
        if full:
            pd.SetNet(net(full))
        elif pd.GetNumber():
            pd.SetNetCode(0)
    after = (fp.GetValue(), {pd.GetNumber(): pd.GetNetname() for pd in fp.Pads()})
    if before != after:
        changed.append(r)

for fp in GONE:
    b.Remove(fp)
# drop nets nothing uses any more
used = {pd.GetNetname() for f in b.GetFootprints() for pd in f.Pads()} | {z.GetNetname() for z in b.Zones()} | \
       {t.GetNetname() for t in b.GetTracks()}
gone = sorted(n for n in nets if n and n not in used)
for n in gone:
    b.RemoveNative(nets[n]) if hasattr(b, "RemoveNative") else b.Remove(nets[n])
b.Save(DST)
print("removed: %s" % sorted(REMOVE))
for r in ("J2105", "J1901", "D2128"):
    print("old %s: pin 1 %s, rot %.0f, courtyard %s" % ((r,) + old[r]))
for r in ("J2105", "J1901", "J2107", "R2163"):
    print("new %s: pin 1 %s, rot %.0f, courtyard %s, %s" % (r, pin1(fps[r]), fps[r].GetOrientationDegrees(),
                                                            crt(fps[r]), PART[r]["fp"].split(":")[1]))
print("parts whose value or pad nets changed: %d: %s" % (len(changed), " ".join(changed)))
print("nets removed (no pad left): %s" % ", ".join(n.split("/")[-1] for n in gone))
print("saved %s" % DST)
