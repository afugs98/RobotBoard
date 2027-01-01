#!/usr/bin/env python3
"""MainBoardMerge5 job 0d (CheckJob0b MUST B1, option c, with option a), hand step, KiCad's bundled Python, in place:

    job0d_board.py <board> <schematic>

- adds Q730 (Q_KB_ARM, SOT-23) and R782 (R_KB_ARM_PD, 0603) at SPOTS (KiCad mm), top side;
- moves Q723 pad 2 from GND to KB_S and U722 pad 6 from 3V3 to K1_ON, and takes out the old net's stub and via at
  each (named below, KiCad mm; each must be found, and each via must join nothing else);
- sets every part's value, fields, path and pad nets from the schematic's netlist, and fails if any pad other than
  the four named changes would change net.
Routing KB_S and the K1_ON branch is route_board's job (--only), after this.
"""
import math
import os
import shutil
import subprocess
import sys
import tempfile

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import sexpr  # noqa: E402

KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
FPLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
BOARD, SCH = sys.argv[1], sys.argv[2]
# KiCad mm, degrees: job 0d's scan (scan3): every new pad >= 0.3 mm from other nets' copper, and the K1_ON pads >= 1.0 mm
# from Power-class copper (K1_ON, with R782's 1M, is a high-Z net for R3). Earlier tries: (147.25, 167.25) east of
# Q723 was boxed in; (126.00, 148.25) at 180 deg put K1_ON 0.3-0.5 mm from SW_24V, and at 0 deg put Q730's GND pad
# 0.084 mm from K1_COIL_LO.
SPOTS = {"Q730": (126.50, 147.75, 0.0), "R782": (126.50, 145.00, 0.0)}
PAD_MOVES = {("Q723", "2"): ("GND", "KB_S"), ("U722", "6"): ("3V3", "K1_ON")}
STUBS = {   # (ref, pad): (old net, [track x0,y0,x1,y1], via x,y), KiCad mm
    ("Q723", "2"): ("GND", [(144.725, 164.525, 145.075, 164.525)], (145.075, 164.525)),
    ("U722", "6"): ("3V3", [(138.325, 163.125, 138.075, 163.075)], (138.075, 163.075)),
}
mm, MM = p.ToMM, p.FromMM


def short(n):
    return n.split("/")[-1]


def read_netlist():
    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, "n.net")
    subprocess.run([KCLI, "sch", "export", "netlist", "-o", out, SCH], check=True, capture_output=True)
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
                          no_bom="exclude_from_bom" in props, fp=sexpr.find(c, "footprint")[1])
    for n in sexpr.findall(sexpr.find(root, "nets"), "net"):
        name = sexpr.find(n, "name")[1]
        for nd in sexpr.findall(n, "node"):
            padnet[(sexpr.find(nd, "ref")[1], sexpr.find(nd, "pin")[1])] = name
    return comps, padnet


p.KIID.SeedGenerator(20270101)
COMPS, PADNET = read_netlist()
b = p.LoadBoard(BOARD)
nets = {ni.GetNetname(): ni for ni in b.GetNetsByNetcode().values()}


def net(name):
    if name not in nets:
        n = p.NETINFO_ITEM(b, name)
        b.Add(n)
        nets[name] = n
    return nets[name]


fps = {f.GetReference(): f for f in b.GetFootprints()}
new = sorted(r for r in COMPS if r not in fps)
if new != sorted(SPOTS):
    raise SystemExit("new parts in the netlist: %s, expected %s" % (new, sorted(SPOTS)))
# every pad's net change, read before anything changes: only the two named
changes = []
for r, f in fps.items():
    if r not in COMPS:
        continue
    for pd in f.Pads():
        want = PADNET.get((r, pd.GetNumber()), "")
        old = pd.GetNetname()
        if pd.GetNumber() and short(want) != short(old) and not (old.startswith("unconnected") and
                                                                (not want or want.startswith("unconnected"))):
            changes.append(((r, pd.GetNumber()), short(old), short(want)))
if sorted(changes) != sorted((k, a, c) for k, (a, c) in PAD_MOVES.items()):
    raise SystemExit("pad net changes %s, expected only %s" % (changes, PAD_MOVES))


def near(a, x, y):
    return math.hypot(mm(a.x) - x, mm(a.y) - y) < 0.02


# the old stubs and vias
take = []
for (r, num), (oldnet, segs, (vx, vy)) in STUBS.items():
    for x0, y0, x1, y1 in segs:
        hit = [t for t in b.GetTracks() if t.Type() != p.PCB_VIA_T and short(t.GetNetname()) == oldnet and
               ((near(t.GetStart(), x0, y0) and near(t.GetEnd(), x1, y1)) or
                (near(t.GetStart(), x1, y1) and near(t.GetEnd(), x0, y0)))]
        if len(hit) != 1:
            raise SystemExit("%s.%s: stub %s found %d times" % (r, num, (x0, y0, x1, y1), len(hit)))
        take += hit
    via = [t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and short(t.GetNetname()) == oldnet and
           near(t.GetPosition(), vx, vy)]
    if len(via) != 1:
        raise SystemExit("%s.%s: via at %s found %d times" % (r, num, (vx, vy), len(via)))
    v = via[0]
    others = [t for t in b.GetTracks() if t.Type() != p.PCB_VIA_T and t.GetNetCode() == v.GetNetCode() and
              t not in take and (v.HitTest(t.GetStart()) or v.HitTest(t.GetEnd()))]
    if others:
        raise SystemExit("%s.%s: the via at %s also joins %d other tracks" % (r, num, (vx, vy), len(others)))
    take.append(v)
# U722.5's own 3V3 stub and via: 0.299 mm from pad 6 (K1_ON now, guarded: RAILGAP 0.3). Both move 0.275 mm south.
STUB5 = ((138.325, 164.075, 138.075, 164.025), (138.075, 164.025), (138.40, 164.30, 138.075, 164.30), (138.075, 164.30))
(sx0, sy0, sx1, sy1), (svx, svy), (nx0, ny0, nx1, ny1), (nvx, nvy) = STUB5
s5 = [t for t in b.GetTracks() if t.Type() != p.PCB_VIA_T and short(t.GetNetname()) == "3V3" and
      near(t.GetStart(), sx0, sy0) and near(t.GetEnd(), sx1, sy1)]
v5 = [t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and short(t.GetNetname()) == "3V3" and near(t.GetPosition(), svx, svy)]
if len(s5) != 1 or len(v5) != 1:
    raise SystemExit("U722.5's stub and via: found %d and %d" % (len(s5), len(v5)))
s5[0].SetStart(p.VECTOR2I(MM(nx0), MM(ny0)))
s5[0].SetEnd(p.VECTOR2I(MM(nx1), MM(ny1)))
v5[0].SetPosition(p.VECTOR2I(MM(nvx), MM(nvy)))
print("U722.5's 3V3 stub and via moved to y %.3f" % nvy)
for t in take:
    print("take out %s %s" % (short(t.GetNetname()), "via (%.3f, %.3f)" % (mm(t.GetPosition().x), mm(t.GetPosition().y))
                              if t.Type() == p.PCB_VIA_T else "track (%.3f, %.3f)-(%.3f, %.3f)" % (
                                  mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y))))
    b.Remove(t)

# the new footprints
for r in new:
    lib, name = COMPS[r]["fp"].split(":")
    fp = p.PCB_IO_KICAD_SEXPR().FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), name)
    fp.SetFPID(p.LIB_ID(lib, name))
    fp.SetReference(r)
    fp.SetLayer(p.F_Cu)
    x, y, rot = SPOTS[r]
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(p.VECTOR2I(MM(x), MM(y)))
    b.Add(fp)
    ref = fp.Reference()
    ref.SetLayer(p.F_Fab)
    ref.SetTextSize(p.VECTOR2I(MM(0.8), MM(0.8)))
    ref.SetTextThickness(MM(0.12))
    fp.Value().SetVisible(False)
    fps[r] = fp
    print("add %s %s at (%.2f, %.2f) %.0f" % (r, COMPS[r]["fp"], x, y, rot))

# values, fields, paths, DNP and pad nets from the netlist (only the new parts and the two pads change)
for r in sorted(COMPS):
    fp, c = fps[r], COMPS[r]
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
        if full and pd.GetNetname() != full:
            if r not in SPOTS and (r, pd.GetNumber()) not in PAD_MOVES:
                raise SystemExit("pad %s.%s: board net %s, netlist %s (a full-name change nobody asked for)"
                                 % (r, pd.GetNumber(), pd.GetNetname(), full))
            pd.SetNet(net(full))
            print("pad %s.%s -> %s" % (r, pd.GetNumber(), short(full)))
b.BuildConnectivity()
b.Save(BOARD)
print("saved %s" % BOARD)
