#!/usr/bin/env python3
"""MainBoardMerge5 (coordinator, 2026-12-31): put MainBoardChargerSW (9266fed) and MainBoardOptoInputs (663ff86) on
the routed board (MainBoardFinish4, 8e4ecd2) without re-placing it, so every other part keeps its checked spot.
KiCad's bundled Python:

    board_merge5_update.py <board in> <board out> <spots.json from Scripts/hand/merge5_spots.py>

- Reads the schematic's netlist (kicad-cli, as build_layout.py does) and sets every pad's net, value, field, symbol
  path and DNP flag from it (Q704 and R708 become DNP and keep their footprints and copper; D802 BZT52C6V2).
- Adds the 18 new parts, swaps F102 (2512), F103 (Bel 2410, project library) and F1101 (2920), removes D720, D2102
  and D2103, and moves R713, R701, R702, D725, R410 and R772, each to its spot in spots.json.
- Copper: a net whose every pad moves to one new net is renamed with its copper (EXP3_P14 -> CHG_OVR_N; MOTOR_BUS_IN
  loses its sheet path). R518 pad 2's stub and via go from GND to 3V3 (MainBoardChargerSW report, section 4).
  Everything else is taken out, chain by chain (route_board.old_chains): the old net's copper at a pad whose net
  changed, the copper at the old pads of a moved, swapped or removed part, and other nets' copper closer than
  0.20 mm (edge to edge) to a new or moved pad. A via a taken-out track ended on, left with no track and no pad
  of its net, is taken out too.
  The nets touched are printed, for the --only run that routes them again.
- Fails if the board and the netlist disagree on any part it doesn't name, or if it would take out copper of a
  floored, plane or hand-drawn net by a new pad (pick another spot).
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

SRC, DST, SPOTS = (os.path.abspath(a) for a in sys.argv[1:4])
HERE = os.path.dirname(os.path.abspath(__file__))
V1 = os.path.dirname(HERE)
sys.argv = [sys.argv[0], "--board=" + SRC]
sys.path.insert(0, HERE)
import pcbnew as p  # noqa: E402

import route_board as RB  # noqa: E402
import sexpr  # noqa: E402

KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
FPLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
mm, MM = p.ToMM, p.FromMM
REMOVE = {"D720", "D2102", "D2103"}
SWAP = {"F102", "F103", "F1101"}
BOARD_ONLY = ("H1503", "MH", "FID")
CLR = 0.20
R518_STUB = ((223.425, 113.825), (223.225, 113.625))      # KiCad mm: the GND stub and via at R518 pad 2


def short(n):
    return n.split("/")[-1]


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
                          no_bom="exclude_from_bom" in props, fp=sexpr.find(c, "footprint")[1])
    for n in sexpr.findall(sexpr.find(root, "nets"), "net"):
        name = sexpr.find(n, "name")[1]
        for nd in sexpr.findall(n, "node"):
            padnet[(sexpr.find(nd, "ref")[1], sexpr.find(nd, "pin")[1])] = name
    return comps, padnet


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


p.KIID.SeedGenerator(20261231)
COMPS, PADNET = read_netlist()
spots = json.load(open(SPOTS))
b = p.LoadBoard(SRC)
nets = {ni.GetNetname(): ni for ni in b.GetNetsByNetcode().values()}


def net(name):
    if name not in nets:
        n = p.NETINFO_ITEM(b, name)
        b.Add(n)
        nets[name] = n
    return nets[name]


fps = {f.GetReference(): f for f in b.GetFootprints()}
board_refs = {r for r in fps if not r.startswith(BOARD_ONLY)}
NEW = sorted(set(COMPS) - board_refs)
if board_refs - set(COMPS) != REMOVE:
    raise SystemExit("parts on the board, not in the netlist: %s (expected %s)" % (
        sorted(board_refs - set(COMPS)), sorted(REMOVE)))
MOVED = sorted(r for r in spots if r in fps and r not in SWAP)
missing = [r for r in NEW + sorted(SWAP) if r not in spots]
if missing:
    raise SystemExit("no spot for %s" % missing)

# ---------------------------------------------------------------- what changes, read before anything moves
pad_change = []          # (ref, pad, old full net, new full net)
for r in sorted(board_refs - REMOVE):
    for pd in fps[r].Pads():
        new = PADNET.get((r, pd.GetNumber()), "")
        old = pd.GetNetname()
        if pd.GetNumber() and short(new) != short(old) and not (old.startswith("unconnected") and
                                                                 (not new or new.startswith("unconnected"))):
            pad_change.append((r, pd.GetNumber(), old, new))
# a whole-net rename: every pad of the old net goes to one new net that has no pads today
pads_of = {}
for f in b.GetFootprints():
    for pd in f.Pads():
        pads_of.setdefault(pd.GetNetname(), []).append((f.GetReference(), pd.GetNumber()))
RENAME = {}
for old, lst in pads_of.items():
    if not old or old.startswith("unconnected"):
        continue
    tgt = {PADNET.get(k, "") for k in lst}
    if len(tgt) == 1:
        new = tgt.pop()
        if new and new != old and new not in pads_of:
            RENAME[old] = new
print("renamed with their copper: %s" % ", ".join("%s -> %s" % (o, n) for o, n in sorted(RENAME.items())))

all_pads = [pd for f in b.GetFootprints() for pd in f.Pads()]
chains_cache = {}


def chains(code):
    if code not in chains_cache:
        chains_cache[code] = RB.old_chains(b, code, [pd for pd in all_pads if pd.GetNetCode() == code])
    return chains_cache[code]


def at_pad(it, pd):
    pts = [it.GetPosition()] if it.Type() == p.PCB_VIA_T else [it.GetStart(), it.GetEnd()]
    lays = [p.F_Cu, p.B_Cu, p.In1_Cu, p.In2_Cu] if it.Type() == p.PCB_VIA_T else [it.GetLayer()]
    return any(pd.HitTest(v) for v in pts) and any(pd.IsOnLayer(L) for L in lays)


take = {}                # item's uuid -> (item, why)


def key(it):
    return it.m_Uuid.AsString()


def take_chains_at(pd, why):
    code = pd.GetNetCode()
    if code <= 0:
        return
    for items, _ in chains(code):
        if any(at_pad(it, pd) for it in items):
            for it in items:
                take.setdefault(key(it), (it, why))
    for v in b.GetTracks():                      # a via in the pad with no track (not in any chain)
        if v.Type() == p.PCB_VIA_T and v.GetNetCode() == code and at_pad(v, pd):
            take.setdefault(key(v), (v, why))


renamed_codes = {nets[o].GetNetCode() for o in RENAME}
for r, num, old, new in pad_change:
    if old in RENAME or (r, num) == ("R518", "2"):
        continue
    pd = [q for q in fps[r].Pads() if q.GetNumber() == num][0]
    take_chains_at(pd, "%s.%s: %s -> %s" % (r, num, short(old), short(new) or "-"))
for r in sorted(set(MOVED) | SWAP | REMOVE):
    for pd in fps[r].Pads():
        take_chains_at(pd, "%s.%s %s: part %s" % (r, pd.GetNumber(), short(pd.GetNetname()),
                                                   "removed" if r in REMOVE else "moved" if r in MOVED else
                                                   "re-footprinted"))

# ---------------------------------------------------------------- the new and swapped footprints, the moves
loaded = {r: load_fp(COMPS[r]["fp"]) for r in NEW + sorted(SWAP)}
gone = [fps.pop(r) for r in sorted(REMOVE | SWAP)]
for r, fp in loaded.items():
    fp.SetReference(r)
    fp.SetLayer(p.F_Cu)
    s = spots[r]
    fp.SetOrientationDegrees(s["rot"])
    fp.SetPosition(p.VECTOR2I(MM(s["x"]), MM(s["y"])))
    b.Add(fp)
    ref = fp.Reference()
    ref.SetLayer(p.F_Fab)
    ref.SetTextSize(p.VECTOR2I(MM(0.8), MM(0.8)))
    ref.SetTextThickness(MM(0.12))
    fp.Value().SetVisible(False)
    fps[r] = fp
for r in MOVED:
    s = spots[r]
    fps[r].SetOrientationDegrees(s["rot"])
    fps[r].SetPosition(p.VECTOR2I(MM(s["x"]), MM(s["y"])))
for fp in gone:
    b.Remove(fp)

# ---------------------------------------------------------------- values, fields, paths, DNP, pad nets
changed = []
for r in sorted(COMPS):
    fp, c = fps[r], COMPS[r]
    before = (fp.GetValue(), fp.IsDNP(), {pd.GetNumber(): pd.GetNetname() for pd in fp.Pads()})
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
    if before != (fp.GetValue(), fp.IsDNP(), {pd.GetNumber(): pd.GetNetname() for pd in fp.Pads()}):
        changed.append(r)

# renames: the copper and zones follow
for old, new in RENAME.items():
    for t in list(b.GetTracks()):
        if t.GetNetname() == old:
            t.SetNet(net(new))
    for z in b.Zones():
        if z.GetNetname() == old:
            z.SetNet(net(new))
# R518 pad 2: its stub and via to 3V3
v3 = net([n for n in nets if short(n) == "3V3"][0])
r518 = []
for t in b.GetTracks():
    pts = [t.GetPosition()] if t.Type() == p.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
    if any(math.hypot(mm(q.x) - x, mm(q.y) - y) < 0.02 for q in pts for x, y in R518_STUB) and \
            short(t.GetNetname()) == "GND":
        t.SetNet(v3)
        r518.append(t)
if len(r518) != 2:
    raise SystemExit("R518's stub and via: found %d items, expected 2" % len(r518))

# other nets' copper by the new and moved pads
keep_out = {"GND", "3V3", "3V3_PERIPH"} | RB.norip_nets() | set(RB.GUARDED)
new_pads = [pd for r in NEW + sorted(SWAP) + MOVED for pd in fps[r].Pads()]


def pad_rect(pd):
    bb = pd.GetBoundingBox()
    return (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))


def item_gap(it, rect):
    s = RB._seg(it)
    x0, y0, x1, y1, hw = s[0], s[1], s[2], s[3], s[4]
    return _seg_rect(x0, y0, x1, y1, rect) - hw


def _pt_seg(px, py, ax, ay, bx, by):
    return RB._pt_seg(px, py, ax, ay, bx, by)


def _seg_rect(ax, ay, bx, by, r):
    x0, y0, x1, y1 = r
    if (x0 <= ax <= x1 and y0 <= ay <= y1) or (x0 <= bx <= x1 and y0 <= by <= y1):
        return 0.0

    def s(a, b_, c):
        return (b_[0] - a[0]) * (c[1] - a[1]) - (b_[1] - a[1]) * (c[0] - a[0])
    cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        q1, q2 = cs[i], cs[(i + 1) % 4]
        if s((ax, ay), (bx, by), q1) * s((ax, ay), (bx, by), q2) < 0 and \
                s(q1, q2, (ax, ay)) * s(q1, q2, (bx, by)) < 0:
            return 0.0
    d = min(_pt_seg(cx, cy, ax, ay, bx, by) for cx, cy in cs)
    for px, py in ((ax, ay), (bx, by)):
        d = min(d, math.hypot(max(x0 - px, 0, px - x1), max(y0 - py, 0, py - y1)))
    return d


blocked = []
for pd in new_pads:
    rect = pad_rect(pd)
    lays = [L for L in (p.F_Cu, p.B_Cu, p.In1_Cu, p.In2_Cu) if pd.IsOnLayer(L)]
    for t in b.GetTracks():
        if t.GetNetCode() == pd.GetNetCode() or key(t) in take:
            continue
        if t.Type() != p.PCB_VIA_T and t.GetLayer() not in lays:
            continue
        if item_gap(t, rect) >= CLR:
            continue
        n = short(t.GetNetname())
        w = mm(t.GetWidth(p.F_Cu)) if t.Type() == p.PCB_VIA_T else mm(t.GetWidth())
        if n in keep_out or RB.W.has_floor(n) or (t.Type() == p.PCB_VIA_T and w > 0.50 + 1e-6) or (t.Type() != p.PCB_VIA_T and w > 0.20 + 1e-6):
            blocked.append("%s.%s: %s %s %.2f mm" % (pd.GetParentFootprint().GetReference(), pd.GetNumber(), n,
                                                    "via" if t.Type() == p.PCB_VIA_T else "track", w))
            continue
        for items, _ in chains(t.GetNetCode()):
            if t in items:
                for it in items:
                    take.setdefault(key(it), (it, "in the way of %s.%s" % (pd.GetParentFootprint().GetReference(),
                                                                         pd.GetNumber())))
                break
        else:
            take.setdefault(key(t), (t, "in the way of %s.%s" % (pd.GetParentFootprint().GetReference(),
                                                               pd.GetNumber())))
if blocked:
    raise SystemExit("copper that may not be ripped is in the way:\n  " + "\n  ".join(blocked))

touched = {}
cut_ends = {}                                    # net code -> the ends of the tracks taken out
for it, why in take.values():
    touched.setdefault(short(it.GetNetname()), []).append(why)
    if it.Type() == p.PCB_TRACE_T:
        cut_ends.setdefault(it.GetNetCode(), []).extend([it.GetStart(), it.GetEnd()])
    b.Remove(it)
# a via that a taken-out track ended on, and that no track of its net touches any more and no pad of its net holds,
# goes too (a plane drop of a removed leg). A via joined by the middle of a track counts as touched.
pads_now = [pd for f in b.GetFootprints() for pd in f.Pads()]
segs = {}
for t in b.GetTracks():
    if t.Type() == p.PCB_TRACE_T:
        segs.setdefault(t.GetNetCode(), []).append(t)
for v in list(b.GetTracks()):
    if v.Type() != p.PCB_VIA_T or v.GetNetCode() not in cut_ends or key(v) in {key(x) for x in r518}:
        continue
    q = v.GetPosition()
    r_ = v.GetWidth(p.F_Cu) / 2
    if not any(math.hypot(e.x - q.x, e.y - q.y) <= r_ for e in cut_ends[v.GetNetCode()]):
        continue
    if any(RB._pt_seg(mm(q.x), mm(q.y), mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y))
           <= mm(r_) + mm(t.GetWidth()) / 2 for t in segs.get(v.GetNetCode(), [])):
        continue
    if any(pd.GetNetCode() == v.GetNetCode() and pd.HitTest(q) for pd in pads_now):
        continue
    touched.setdefault(short(v.GetNetname()), []).append("via left alone")
    b.Remove(v)

# nets nothing uses any more
used = {pd.GetNetname() for f in b.GetFootprints() for pd in f.Pads()} | {z.GetNetname() for z in b.Zones()} | \
       {t.GetNetname() for t in b.GetTracks()}
dead = sorted(n for n in nets if n and n not in used)
for n in dead:
    b.RemoveNative(nets[n]) if hasattr(b, "RemoveNative") else b.Remove(nets[n])
p.ZONE_FILLER(b).Fill(b.Zones())
b.Save(DST)

print("new parts: %s" % " ".join(NEW))
print("re-footprinted: %s" % " ".join("%s %s" % (r, COMPS[r]["fp"].split(":")[1]) for r in sorted(SWAP)))
print("removed: %s" % " ".join(sorted(REMOVE)))
for r in NEW + sorted(SWAP) + MOVED:
    q = fps[r].GetPosition()
    print("  %-6s at (%.2f, %.2f) rot %.0f%s" % (r, mm(q.x), mm(q.y), fps[r].GetOrientationDegrees(),
                                              " (moved)" if r in MOVED else ""))
print("parts whose value, DNP or pad nets changed: %d: %s" % (len(changed), " ".join(changed)))
print("R518 pad 2: stub and via now 3V3")
print("copper taken out: %d items on %d nets" % (len(take), len(touched)))
for n in sorted(touched):
    w = sorted(set(touched[n]))
    print("  %-16s %3d  %s" % (n, len(touched[n]), "; ".join(w[:4]) + (" ..." if len(w) > 4 else "")))
new_nets = sorted({short(PADNET[k]) for k in PADNET if k[0] in NEW} | {short(n) for _, _, _, n in pad_change if n})
print("ONLY: %s" % ",".join(sorted((set(touched) | set(new_nets)) - {"GND", "3V3", "3V3_PERIPH", ""})))
print("nets removed (no pad left): %s" % ", ".join(short(n) for n in dead))
print("saved %s" % DST)
