#!/usr/bin/env python3
"""MainBoardRouteSmall (2026-12-30, second step): display RST/DC off port E, and the display / SD ESD parts next to their
headers, on the PLACED board (unrouted), without re-running build_layout.py. KiCad's bundled Python:

    board_display_move.py <placed board in> <board out>

- Reads the schematic's netlist (kicad-cli) and sets every pad's net, value, field and symbol path from it, as
  board_display_change.py does: N_DISP_DC moves to J1504 pin 11 (CN9-11, PF11) and N_DISP_RST to J1502 pin 11
  (CN7-11, PC7); J1504 pins 16 (PE4) and 22 (PE3) go back to unconnected (the Owner via Wags, 12:36).
- Moves the two 100R series parts next to their new socket pins, on the socket's outer side like the other odd-row
  pins' series parts (R2133, R2138): R2143 (DC) beside CN9-11, R2144 (RST) beside CN7-11. Their old spots were
  7.7 mm and ~40 mm from the new pins.
- Moves the ESD footprints of the new display / SD lines next to their header pins (checker, 2026-12-30 item 2; they
  sat 38-56 mm away, where the old I2C2 and touch diodes were): D2125 (DISP_MISO) beside J2107 pin 3, D2127 (SD_CS)
  beside J2107 pin 1, D2126 (DISP_MISO_L) below J2105 pin 9.
- Prints old and new positions. Fails if a part named here isn't where it expects, or if the board and the netlist
  disagree on any part.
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

# board mm (KiCad = board + 50): footprint anchor (centre) and rotation; OLD is the checked spot it must start from
OLD = {"R2143": (276.525, 54.775, 180.0), "R2144": (276.525, 47.275, 180.0), "D2125": (231.745, 40.295, -90.0),
       "D2126": (231.495, 36.295, 90.0), "D2127": (216.495, 14.295, -90.0)}
NEW = {
    "R2143": (287.025, 59.875, 0.0),   # pad 1 (N_DISP_DC) at x 286.2, level with CN9-11 (283.13, 59.88), as R2133
    "R2144": (241.275, 91.875, 0.0),   # pad 1 (N_DISP_RST) at x 240.45, level with CN7-11 (237.41, 91.88), as R2138
    "D2125": (212.295, 68.900, 0.0),   # right of J2107 pin 3 (207.40, 69.19), between R2105 and D2120
    "D2127": (212.295, 63.300, 0.0),   # right of J2107 pin 1 (207.40, 64.11), above R2105
    "D2126": (202.300, 88.000, 0.0),   # below J2105 pin 9 (202.32, 84.43), above C2108
}
BOARD_ONLY = ("H1503", "MH", "FID")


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


def pose(fp):
    q = fp.GetPosition()
    return round(p.ToMM(q.x) - OX, 3), round(p.ToMM(q.y) - OY, 3), fp.GetOrientationDegrees()


def crt(fp):
    c = fp.GetCourtyard(p.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else fp.GetBoundingBox()
    return tuple(round(v, 2) for v in (p.ToMM(bb.GetX()) - OX, p.ToMM(bb.GetY()) - OY,
                                       p.ToMM(bb.GetRight()) - OX, p.ToMM(bb.GetBottom()) - OY))


COMPS, PADNET = read_netlist()
b = p.LoadBoard(SRC)
if any(t.Type() != p.PCB_VIA_T for t in b.GetTracks()):   # the placed board's own vias (thermal vias) are fine
    raise SystemExit("the board has tracks: this step is for the placed, unrouted board")
nets = {ni.GetNetname(): ni for ni in b.GetNetsByNetcode().values()}


def net(name):
    if name not in nets:
        n = p.NETINFO_ITEM(b, name)
        b.Add(n)
        nets[name] = n
    return nets[name]


fps = {f.GetReference(): f for f in b.GetFootprints()}
for r, (x, y, a) in OLD.items():
    got = pose(fps[r])
    if abs(got[0] - x) > 0.002 or abs(got[1] - y) > 0.002 or abs(((got[2] - a) + 180) % 360 - 180) > 0.01:
        raise SystemExit("%s isn't at its checked spot: %s" % (r, got))
old = {r: (pose(fps[r]), crt(fps[r])) for r in NEW}
for r, (x, y, a) in NEW.items():
    fp = fps[r]
    fp.SetOrientationDegrees(a)
    fp.SetPosition(p.VECTOR2I(mm(x + OX), mm(y + OY)))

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
        changed.append((r, sorted(k for k in after[1] if after[1][k] != before[1].get(k))))

used = {pd.GetNetname() for f in b.GetFootprints() for pd in f.Pads()} | {z.GetNetname() for z in b.Zones()} | \
       {t.GetNetname() for t in b.GetTracks()}
gone = sorted(n for n in nets if n and n not in used)
for n in gone:
    b.RemoveNative(nets[n]) if hasattr(b, "RemoveNative") else b.Remove(nets[n])
b.Save(DST)
for r in NEW:
    print("%s: old %s courtyard %s -> new %s courtyard %s" % (r, old[r][0], old[r][1], pose(fps[r]), crt(fps[r])))
print("parts whose value or pad nets changed: %d: %s" % (
    len(changed), "; ".join("%s pads %s" % (r, ",".join(k)) for r, k in changed)))
print("nets removed (no pad left): %s" % ", ".join(n.split("/")[-1] for n in gone))
print("saved %s" % DST)
