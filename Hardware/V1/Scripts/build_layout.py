"""Main board V1 layout, stage 1: board file, placement, outline, holes, planes and pours. Repeatable.

Run from Hardware/V1 with KiCad 10's bundled Python (it has pcbnew), after build_schematic.py:
    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 Scripts/build_layout.py

Reads Scripts/design.py (parts, footprints, pin -> net) and the schematic's netlist (exported here with kicad-cli,
for the symbol paths that tie each footprint to its symbol). Writes RobotBoardV1.kicad_pcb, the board settings in
RobotBoardV1.kicad_pro (merged; build_schematic.py keeps them) and RobotBoardV1.kicad_dru (an identical copy of
the team's JLCPCB V3 1 oz rules). Stage 1 has no tracks: DRC's unconnected items are the routing still to do.

Everything that depends on an Owner answer (A1-A9) or on a guess is marked ASSUMED on the F.Fab note and in the
README ("Layout stage 1").
"""
import json, math, os, re, shutil, subprocess, sys, tempfile, collections
import numpy as np
import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
V1 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import design  # noqa: E402

PROJECT = "RobotBoardV1"
KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
FPLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
LAYOUT_REV = "MainBoardPlacementFix-2026-12-28"   # export name for this stage's proximity report: change it each stage
DRU_MASTER = "/Users/afuglem/Initiatives/Projects/ElectricalTeam/Tools/JlcpcbRules/JLCPCB-2026-12-23-V3.kicad_dru"

p.KIID.SeedGenerator(20261223)          # deterministic UUIDs: same inputs, same board file
mm = p.FromMM
def V(x, y): return p.VECTOR2I(mm(x), mm(y))

# ------------------------------------------------------------------ board size and frame (mm)
OX, OY = 50.0, 50.0                      # board origin on the page
W, H = 300.0, 160.0                      # MainBoardPlacement: 300 x 160 (the Owner's yes, 2026-12-26; was 200 x 160)
GAP = 0.20                               # courtyard to courtyard, at least (courtyards already add 0.25 mm round the pads)
GAP_SON = 0.55                           # QFN/DFN/SON-named footprints: the V3 rules want 0.50 between courtyards
EDGE = 0.40                              # courtyard to board edge (parts >= 0.3 mm from the edge, JLCPCB checklist)
GRID = 0.25

board = p.BOARD()
board.SetCopperLayerCount(4)
nets = {}
def net(name):
    if name not in nets:
        n = p.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]

# ------------------------------------------------------------------ the schematic's netlist: paths, values, fields, nets
import sexpr  # noqa: E402

def read_netlist():
    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, "n.net")
    subprocess.run([KCLI, "sch", "export", "netlist", "-o", out, os.path.join(V1, PROJECT + ".kicad_sch")],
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

COMPS, PADNET = read_netlist()
FULL = {}                                   # design.py net name -> the schematic's full net name
for full in set(PADNET.values()):
    if not full.startswith("unconnected-"):
        short = full.split("/")[-1]
        if short in FULL and FULL[short] != full:
            raise SystemExit("two schematic nets share the name %s" % short)
        FULL[short] = full
_net = net
def net(name):                              # zones and vias name nets as design.py does
    return _net(FULL.get(name, name))

# ------------------------------------------------------------------ footprints
def load_fp(fpid):
    lib, name = fpid.split(":")
    d = os.path.join(FPLIB, lib + ".pretty")
    if not os.path.isdir(d):
        d = os.path.join(V1, lib + ".pretty")
    fp = p.FootprintLoad(d, name)
    if fp is None:
        raise SystemExit("footprint not found: " + fpid)
    fp.SetFPID(p.LIB_ID(lib, name))
    return fp

def pin_pads(pin):
    """design.py pin keys: '5' or a stacked '[1,15,38,39]'."""
    return pin.strip("[]").split(",") if pin.startswith("[") else [pin]

FPS = {}
PART = {q["ref"]: q for q in design.PARTS}
pad_grown = []
thermal_vias = []          # (ref, local x, y, net): library thermal-via pads replaced by real vias
for q in design.PARTS:
    fp = load_fp(q["fp"])
    fp.SetReference(q["ref"])
    c = COMPS[q["ref"]]
    fp.SetValue(c["value"])
    fp.SetPath(p.KIID_PATH(c["path"]))
    for k_, v_ in c["fields"].items():
        fp.SetField(k_, v_); fp.GetField(k_).SetVisible(False); fp.GetField(k_).SetLayer(p.F_Fab)
    fp.SetDNP(c["dnp"])
    fp.SetExcludedFromBOM(c["no_bom"])          # as the symbol says (some library footprints set it)
    want = {}
    for k, n in q["pins"].items():
        for pad in pin_pads(k):
            want[pad] = n
    for pad in list(fp.Pads()):
        n = want.get(pad.GetNumber())
        if pad.GetAttribute() == p.PAD_ATTRIB_PTH and pad.GetDrillSize().x < mm(0.35) and \
                any(o.GetNumber() == pad.GetNumber() and o.GetAttribute() == p.PAD_ATTRIB_SMD for o in fp.Pads()):
            # thermal-via pads in a library footprint (ESP32 GND, HTSOP exposed pad): JLCPCB's PTH-pad rules want
            # 0.35 mm holes, so they become real vias (0.2 / 0.45 mm or larger, allowed). Same net, same place.
            pos = pad.GetFPRelativePosition()
            thermal_vias.append((q["ref"], p.ToMM(pos.x), p.ToMM(pos.y), p.ToMM(pad.GetSize().x), n))
            fp.Remove(pad)
            continue
        full = PADNET.get((q["ref"], pad.GetNumber()))
        if full:
            if n and n != "NC" and full.split("/")[-1] != n:
                raise SystemExit("%s pad %s: schematic net %s, design.py %s" % (q["ref"], pad.GetNumber(), full, n))
            pad.SetNet(_net(full))
        if pad.GetAttribute() == p.PAD_ATTRIB_PTH and not pad.GetNumber():
            ring = (min(pad.GetSize().x, pad.GetSize().y) - pad.GetDrillSize().x) / 2
            if ring < mm(0.2):          # unnumbered retention pads (XT60): JLCPCB wants a 0.2 mm PTH ring
                grow = 2 * (mm(0.2) - ring)
                pad.SetSize(p.VECTOR2I(int(pad.GetSize().x + grow), int(pad.GetSize().y + grow)))
                pad_grown.append(q["ref"])
    ref = fp.Reference()            # designators on F.Fab for now; silk designators are a later stage
    ref.SetLayer(p.F_Fab)
    ref.SetTextSize(V(0.8, 0.8)); ref.SetTextThickness(mm(0.12))
    fp.Value().SetVisible(False)
    FPS[q["ref"]] = fp

# MainBoardPlacement fix pass 2 (checker nit 11): the Nucleo's holes and outline, board-only like the MH and FID parts
# (no symbol, no pins, no parity warning). layout_placement.py places it like any other part.
_h1503 = load_fp("RobotBoardV1:NucleoH755ZIQ_Holes_M2.5")
_h1503.SetReference("H1503"); _h1503.SetValue("NUCLEO-H755ZI-Q")
_h1503.SetBoardOnly(True); _h1503.SetExcludedFromBOM(True); _h1503.SetExcludedFromPosFiles(True)
_h1503.Reference().SetLayer(p.F_Fab); _h1503.Value().SetVisible(False)
FPS["H1503"] = _h1503

# ------------------------------------------------------------------ occupancy grid
NX, NY = int(round(W / GRID)), int(round(H / GRID))
occ = np.zeros((NY, NX), dtype=np.int16)       # > 0 = taken (courtyard + half gap); a count, so parts can be lifted
module_area = np.zeros((NY, NX), dtype=bool)   # under the H7 module: only small sheet-15 SMT parts go there

def g(v): return int(math.floor(v / GRID + 1e-6))
def gc(v): return int(math.ceil(v / GRID - 1e-6))

def court_bbox(fp):
    cy = fp.GetCourtyard(p.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
    return (p.ToMM(bb.GetLeft()) - OX, p.ToMM(bb.GetTop()) - OY, p.ToMM(bb.GetRight()) - OX, p.ToMM(bb.GetBottom()) - OY)

def gap_of(ref):
    lib = PART[ref]["fp"].upper() if ref in PART else ""
    return GAP_SON if any(k in lib for k in ("QFN", "DFN", "SON-")) else GAP

def mark(box, gap, arr=None, delta=1):
    x0, y0, x1, y1 = box
    sl = (slice(max(0, g(y0 - gap / 2)), min(NY, gc(y1 + gap / 2))), slice(max(0, g(x0 - gap / 2)), min(NX, gc(x1 + gap / 2))))
    if arr is None:
        occ[sl] += delta
    else:
        arr[sl] = True

PLACED = {}
PGAP = {}
def set_pose(ref, x, y, rot):
    fp = FPS[ref]
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(V(OX + x, OY + y))

def place_bbox(ref, x, y, rot=0, gap=None):
    """Put the courtyard's top-left corner at board (x, y), at rotation rot."""
    fp = FPS[ref]
    set_pose(ref, 0, 0, rot)
    x0, y0, _, _ = court_bbox(fp)
    set_pose(ref, x - x0, y - y0, rot)
    box = court_bbox(fp)
    if box[0] < EDGE - 1e-6 or box[1] < EDGE - 1e-6 or box[2] > W - EDGE + 1e-6 or box[3] > H - EDGE + 1e-6:
        raise SystemExit("%s off the board: %s" % (ref, ["%.2f" % v for v in box]))
    if occ[g(box[1]) + 1:gc(box[3]) - 1, g(box[0]) + 1:gc(box[2]) - 1].any():
        raise SystemExit("%s overlaps a placed part: %s" % (ref, ["%.2f" % v for v in box]))
    PLACED[ref] = box
    PGAP[ref] = gap if gap is not None else gap_of(ref)
    mark(box, PGAP[ref])
    return box

def lift(ref):
    mark(PLACED.pop(ref), PGAP.pop(ref), delta=-1)

def size_at(ref, rot):
    set_pose(ref, 0, 0, rot)
    x0, y0, x1, y1 = court_bbox(FPS[ref])
    return x1 - x0, y1 - y0

# mating face at rotation 0 (from the footprints' courtyards: the body runs past the pins on that side)
MATE = {"J101": "-y", "J301": "+y", "J1001": "-y"}
def mate(ref):
    if ref in MATE: return MATE[ref]
    return "-y" if "Micro-Fit" in PART[ref]["fp"] else None
ROT_FOR = {("-y", "top"): 0, ("-y", "left"): 90, ("-y", "bottom"): 180, ("-y", "right"): 270,
           ("+y", "top"): 180, ("+y", "left"): 270, ("+y", "bottom"): 0, ("+y", "right"): 90}

def edge(ref, side, along, inset=EDGE):
    """A connector on a board edge, mating face outward, its courtyard starting `along` mm along that edge."""
    m = mate(ref)
    rot = ROT_FOR[(m, side)] if m else (0 if side in ("left", "right") else 90)
    w, h = size_at(ref, rot)
    if side == "left":   return place_bbox(ref, inset, along, rot)
    if side == "right":  return place_bbox(ref, W - inset - w, along, rot)
    if side == "top":    return place_bbox(ref, along, inset, rot)
    return place_bbox(ref, along, H - inset - h, rot)

def text(s, x, y, size=1.2, layer=p.F_SilkS, thick=0.18):
    t = p.PCB_TEXT(board); t.SetText(s); t.SetPosition(V(OX + x, OY + y)); t.SetLayer(layer)
    t.SetTextSize(V(size, size)); t.SetTextThickness(mm(thick))
    t.SetHorizJustify(p.GR_TEXT_H_ALIGN_LEFT)
    board.Add(t); return t

exec(open(os.path.join(HERE, "layout_placement.py")).read())   # FIXED placements, zones, pours (the plan)
for s_, x_, y_ in SILK_NOTES:                                   # silk notes: keep parts out from under them
    bb_ = text(s_, x_, y_, 1.0, p.F_SilkS, 0.15).GetBoundingBox()
    mark((p.ToMM(bb_.GetLeft()) - OX, p.ToMM(bb_.GetTop()) - OY, p.ToMM(bb_.GetRight()) - OX, p.ToMM(bb_.GetBottom()) - OY), 0.6)

def board_only(fpid, ref, x, y, value):
    fp = load_fp(fpid); fp.SetReference(ref); fp.SetValue(value)
    fp.SetBoardOnly(True); fp.SetExcludedFromBOM(True)
    if not ref.startswith("FID"):
        fp.SetExcludedFromPosFiles(True)
    fp.SetPosition(V(OX + x, OY + y)); fp.Reference().SetLayer(p.F_Fab); fp.Value().SetVisible(False)
    box = court_bbox(fp)
    if occ[g(box[1]):gc(box[3]), g(box[0]):gc(box[2])].any():
        raise SystemExit("%s overlaps a placed part" % ref)
    board.Add(fp); PLACED[ref] = box; mark(box, GAP)
    return fp
for i, (x, y) in enumerate(HOLES):
    board_only("MountingHole:MountingHole_3.2mm_M3", "MH%d" % (i + 1), x, y, "M3")
for i, (x, y) in enumerate(FIDS):
    board_only("Fiducial:Fiducial_1mm_Mask2mm", "FID%d" % (i + 1), x, y, "Fiducial")
for box_, gap_ in NUC_KEEP:              # MainBoardPlacement: nothing of ours under the Nucleo, in the ST-LINK plug
    mark(box_, gap_)                     # corridor or under the RJ45 overhang (after the holes: MH5 sits 2 mm off it)

# ------------------------------------------------------------------ who serves whom (support parts and their pins)
# A support part is any two-pin part. It "serves" an anchor (a part with 3+ pins: IC, transistor, connector):
#  - direct:    it shares a local net (<= 12 pins, not GND) with the anchor's pin;
#  - decoupler: a two-pin part from a rail to GND; it serves the nearest IC before it on its sheet (design.py order:
#               every decoupling cap follows its IC there) that has a pin on that rail, else the next one after it;
#  - chain:     it shares a local net only with other support parts (e.g. an RC filter's first R); it serves the
#               neighbour on that net.
# The check: the part's pad on the served net within LIMIT mm (centre to centre) of the pin / pad it serves.
# Default 5 mm; per-part exceptions with reasons in layout_placement.py (PROX_LIMIT).
NETPINS = collections.Counter(n for q in design.PARTS for n in set(q["pins"].values()))
GLOBAL = {n for n, c in NETPINS.items() if c > 12} | {"NC", "GND"} | set(POWER_PATH)
ORDER = {q["ref"]: i for i, q in enumerate(design.PARTS)}
NET_REFS = collections.defaultdict(set)
for q in design.PARTS:
    for n_ in q["pins"].values():
        NET_REFS[n_].add(q["ref"])
def padnums(ref, netname):
    return [pp for k, n in PART[ref]["pins"].items() if n == netname for pp in pin_pads(k)]
def is_link3(ref):            # MainBoardPlacement: a 3-pad mode link is a 0603 on a 3-pad footprint: a support part
    return PART[ref]["fp"].split(":")[-1].startswith("ModeLink_3Pad")
ANCH = [q["ref"] for q in design.PARTS if len(set(k for k in q["pins"])) >= 3 and not q["ref"].startswith(("H", "TP"))
        and not is_link3(q["ref"])]
ANCH_SET = set(ANCH)
def _tht(ref): return any(pd.GetAttribute() == p.PAD_ATTRIB_PTH for pd in FPS[ref].Pads())
# support parts: two-pin SMT parts (connectors, switches, test points and the THT power parts are not support parts)
SUPPORT = [q["ref"] for q in design.PARTS if (len(q["pins"]) == 2 or is_link3(q["ref"])) and q["ref"] not in ANCH_SET
           and not q["ref"].startswith(("J", "SW", "TP", "H", "K")) and not _tht(q["ref"])]
ANCH_ON = collections.defaultdict(list)
for r_ in ANCH:
    for n_ in sorted(set(PART[r_]["pins"].values())):
        ANCH_ON[n_].append(r_)
def is_ic(r): return r[0] == "U"
SERVE = {}            # ref -> (kind, [(my pad, other ref, other pads)], home anchor)
for r_ in SUPPORT:
    q = PART[r_]; nets_ = set(q["pins"].values())
    direct = [(n_, A) for n_ in sorted(nets_ - GLOBAL) for A in ANCH_ON[n_]]
    if direct:
        tg = [(padnums(r_, n_)[0], A, padnums(A, n_)) for n_, A in direct]
        same = [A for _, A in direct if PART[A]["sheet"] == q["sheet"]]
        pref = sorted(set(same or [A for _, A in direct]), key=lambda A: (not is_ic(A), A.startswith("J"), abs(ORDER[A] - ORDER[r_]), A))
        SERVE[r_] = ("direct", tg, pref[0])
        continue
    if "GND" in nets_ and len(nets_) == 2:
        rail = sorted(nets_ - {"GND"})[0]
        cands = [A for A in ANCH if PART[A]["sheet"] == q["sheet"] and rail in PART[A]["pins"].values() and is_ic(A)] or \
                [A for A in ANCH if PART[A]["sheet"] == q["sheet"] and rail in PART[A]["pins"].values()]
        before = [A for A in cands if ORDER[A] < ORDER[r_]]
        after = [A for A in cands if ORDER[A] > ORDER[r_]]
        home = before[-1] if before else (after[0] if after else None)
        if home:
            SERVE[r_] = ("decoupler", [(padnums(r_, rail)[0], home, padnums(home, rail))], home)
            continue
for _ in range(4):                                     # chains: follow support neighbours already resolved
    for r_ in SUPPORT:
        if r_ in SERVE:
            continue
        for n_ in sorted(set(PART[r_]["pins"].values()) - GLOBAL):
            nb = [o for o in SUPPORT if o != r_ and o in SERVE and n_ in PART[o]["pins"].values()]
            if nb:
                o = min(nb, key=lambda o: abs(ORDER[o] - ORDER[r_]))
                SERVE[r_] = ("chain", [(padnums(r_, n_)[0], o, padnums(o, n_))], SERVE[o][2])
                break
for r_, (n_, A_, pads_) in sorted(SERVE_OVERRIDE.items()):    # stage 2: parts re-placed against a named pad
    SERVE[r_] = ("direct", [(padnums(r_, n_)[0], A_, pads_)], A_)
_DEFAULT = float(os.environ.get("LAYOUT_PROX_DEFAULT", "5.0"))   # only for testing that the check bites
LIMIT = collections.defaultdict(lambda: _DEFAULT)
for r_, (kind_, tg_, home_) in SERVE.items():
    if any(A.startswith("J") for _, A, _ in tg_):
        LIMIT[r_] = CLASS_LIMIT["connector"]
    elif kind_ == "direct" and home_ in EXPANDERS:
        LIMIT[r_] = CLASS_LIMIT["expander"]
    elif kind_ == "chain":
        LIMIT[r_] = CLASS_LIMIT["chain"]
LIMIT.update(PROX_LIMIT)

def pad_xy(ref, num):
    for pd in FPS[ref].Pads():
        if pd.GetNumber() == num:
            c = pd.GetPosition(); return p.ToMM(c.x) - OX, p.ToMM(c.y) - OY
    raise KeyError((ref, num))

def prox(ref):
    """Distance (mm) from the part's served pad to the nearest pad it serves; None if it serves nothing."""
    if ref not in SERVE: return None
    best = None
    for mine, other, theirs in SERVE[ref][1]:
        if other not in PLACED: continue
        mx, my = pad_xy(ref, mine)
        for t_ in theirs:
            ox, oy = pad_xy(other, t_)
            d = math.hypot(mx - ox, my - oy)
            best = d if best is None or d < best else best
    return best

# ------------------------------------------------------------------ placement search (vectorised)
edge_mask = np.zeros((NY, NX), dtype=bool)
ge = gc(EDGE); edge_mask[:ge, :] = True; edge_mask[-ge:, :] = True; edge_mask[:, :ge] = True; edge_mask[:, -ge:] = True
claimed = np.zeros((NY, NX), dtype=bool)        # cluster areas reserved by anchors (other anchors keep out)

def integ(m):
    s_ = np.zeros((m.shape[0] + 1, m.shape[1] + 1), dtype=np.int32)
    s_[1:, 1:] = np.cumsum(np.cumsum(m, 0), 1)
    return s_

def free_tl(mask_pad, mask_box, gw, gh, pd):
    """Boolean array over top-left cells (Y, X): box (gw x gh) clear of mask_box and box+pd clear of mask_pad."""
    Ip, Ib = integ(mask_pad), integ(mask_box)
    Y = np.arange(NY)[:, None]; X = np.arange(NX)[None, :]
    ok = (Y + gh <= NY) & (X + gw <= NX)
    y0 = np.clip(Y - pd, 0, NY); y1 = np.clip(Y + gh + pd, 0, NY)
    x0 = np.clip(X - pd, 0, NX); x1 = np.clip(X + gw + pd, 0, NX)
    sp = Ip[y1, x1] - Ip[y0, x1] - Ip[y1, x0] + Ip[y0, x0]
    yb1 = np.clip(Y + gh, 0, NY); xb1 = np.clip(X + gw, 0, NX)
    sb = Ib[yb1, xb1] - Ib[Y.clip(0, NY), xb1] - Ib[yb1, X.clip(0, NX)] + Ib[Y.clip(0, NY), X.clip(0, NX)]
    return ok & (sp == 0) & (sb == 0)

_GEOM = {}
def geom(ref, rot):
    """Courtyard size and each pad's offset from the courtyard's top-left, at rotation rot (cached)."""
    if (ref, rot) not in _GEOM:
        _GEOM[(ref, rot)] = _geom(ref, rot)
    return _GEOM[(ref, rot)]

def _geom(ref, rot):
    set_pose(ref, 0, 0, rot)
    x0, y0, x1, y1 = court_bbox(FPS[ref])
    pads = {}
    for pd in FPS[ref].Pads():
        c = pd.GetPosition(); pads.setdefault(pd.GetNumber(), (p.ToMM(c.x) - OX - x0, p.ToMM(c.y) - OY - y0))
    return x1 - x0, y1 - y0, pads

def small_smt(ref):
    """MainBoardPlacement: may sit under the Nucleo (module_area): only parts <= 1.2 mm (layout_placement.py
    LOW_UNDER_NUCLEO: 0402-0805 R/C, SOD-323/523, the 3-pad links, and since the fix pass TSSOP and 3-pin SOT-23).
    No 1206+, no SOIC, no SOT-23-5/6 (the old H7-module rule allowed any small SMT)."""
    name = PART[ref]["fp"].split(":")[-1]
    return all(pd.GetAttribute() == p.PAD_ATTRIB_SMD for pd in FPS[ref].Pads()) and \
        (name.startswith(LOW_UNDER_NUCLEO) or name in LOW_UNDER_NUCLEO_EXACT)

def place_near(ref, allow_module=True, radius=None):
    """Put a support part where its served pad lands closest to the pad it serves."""
    targets = []
    for mine, other, theirs in SERVE[ref][1]:
        if other in PLACED:
            for t_ in theirs:
                targets.append((mine, pad_xy(other, t_)))
    if not targets:
        return False
    mpad = (occ > 0) | (module_area if not allow_module else False)
    best = None
    for rot in (0, 90, 180, 270):
        w, h, pads = geom(ref, rot)
        gw, gh = gc(w), gc(h); pd = gc(gap_of(ref) / 2)
        ok = free_tl(mpad, edge_mask, gw, gh, pd)
        Ys, Xs = np.nonzero(ok)
        if not len(Ys): continue
        for mine, (tx, ty) in targets:
            dx, dy = pads[mine]
            d = np.hypot(Xs * GRID + dx - tx, Ys * GRID + dy - ty)
            i = int(np.argmin(d))
            if best is None or d[i] < best[0] - 1e-9:
                best = (float(d[i]), int(Ys[i]), int(Xs[i]), rot)
    if best is None or (radius is not None and best[0] > radius):
        return False
    _, Y, X, rot = best
    place_bbox(ref, X * GRID, Y * GRID, rot)
    return True

def place_in_zone(ref, zone, allow_module, extra=0.0, mark_claim=False):
    """First fit (row by row) inside zone; extra = margin kept round the part for its support parts."""
    x0, y0, x1, y1 = zone
    zm = np.ones((NY, NX), dtype=bool); zm[g(y0):gc(y1), g(x0):gc(x1)] = False
    mpad = (occ > 0) | (module_area if not allow_module else False)
    for rot in (0, 90):
        w, h, _ = geom(ref, rot)
        e = gc(extra)
        gw, gh = gc(w) + 2 * e, gc(h) + 2 * e; pd = gc(gap_of(ref) / 2)
        ok = free_tl(mpad | claimed, edge_mask | zm, gw, gh, pd)
        Ys, Xs = np.nonzero(ok)
        if len(Ys):
            Y, X = int(Ys[0]), int(Xs[0])
            place_bbox(ref, (X + e) * GRID, (Y + e) * GRID, rot)
            if mark_claim:
                claimed[Y:Y + gh, X:X + gw] = True
            return True
    return False

def anchor_target(A):
    """Where A's already-placed partners are: the mean of their pads on the local nets A shares with them."""
    pts = []
    for n_ in sorted(set(PART[A]["pins"].values()) - GLOBAL):
        for B in ANCH_ON[n_]:
            if B != A and B in PLACED:
                pts += [pad_xy(B, t_) for t_ in padnums(B, n_)]
    if not pts:
        return None
    return sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)

def place_anchor_near(A, zones, allow_module, extra, target):
    """Like place_in_zone, but the free spot (with its margin) nearest the target, inside any of the zones."""
    zm = np.ones((NY, NX), dtype=bool)
    for x0, y0, x1, y1 in zones:
        zm[g(y0):gc(y1), g(x0):gc(x1)] = False
    mpad = (occ > 0) | (module_area if not allow_module else False)
    best = None
    for rot in (0, 90):
        w, h, _ = geom(A, rot)
        e = gc(extra)
        gw, gh = gc(w) + 2 * e, gc(h) + 2 * e; pd = gc(gap_of(A) / 2)
        ok = free_tl(mpad | claimed, edge_mask | zm, gw, gh, pd)
        Ys, Xs = np.nonzero(ok)
        if not len(Ys): continue
        d = np.hypot((Xs + gw / 2) * GRID - target[0], (Ys + gh / 2) * GRID - target[1])
        i = int(np.argmin(d))
        if best is None or d[i] < best[0]:
            best = (float(d[i]), int(Ys[i]), int(Xs[i]), rot, e, gw, gh)
    if best is None:
        return False
    _, Y, X, rot, e, gw, gh = best
    place_bbox(A, (X + e) * GRID, (Y + e) * GRID, rot)
    claimed[Y:Y + gh, X:X + gw] = True
    return True

def sheet_anchor_order(s):
    """The sheet's anchors, each followed by the anchors it shares local nets with (connected groups together)."""
    rest = [r for r in ANCH if PART[r]["sheet"] == s and r not in PLACED]
    out = []
    while rest:
        frontier = [rest.pop(0)]
        while frontier:
            a_ = frontier.pop(0); out.append(a_)
            na = set(PART[a_]["pins"].values()) - GLOBAL
            for b_ in [r for r in rest if na & set(PART[r]["pins"].values())]:
                rest.remove(b_); frontier.append(b_)
    return out

def sats_of(A):
    """Support parts whose home is A: decoupling caps first, then direct parts, then chains."""
    out = [r for r in SUPPORT if r in SERVE and SERVE[r][2] == A and r not in PLACED]
    def private(r):      # the part's own net joins only it and A (bootstrap, charge pump, timing, compensation)
        return all(NET_REFS[n_] <= {r, A} for n_ in set(PART[r]["pins"].values()) - GLOBAL)
    return sorted(out, key=lambda r: (0 if SERVE[r][0] == "direct" and private(r) else
                                      {"decoupler": 1, "direct": 2, "chain": 3}[SERVE[r][0]], ORDER[r]))

def place_sats(A, allow_module):
    todo = sats_of(A)
    for _ in range(3):                                  # chains need their neighbour placed first
        left = []
        for r in todo:
            if not place_near(r, allow_module and small_smt(r)):
                left.append(r)
        todo = left
        if not todo: break
    return todo

def cluster_margin(A):
    w, h, _ = geom(A, 0)
    area = sum((geom(r, 0)[0] + GAP) * (geom(r, 0)[1] + GAP) for r in sats_of(A))
    m = 0.0
    while (w + 2 * m) * (h + 2 * m) < w * h + 2.2 * area and m < 9.0:
        m += 0.25
    return m

def zone_chain(s):
    z, seen = s, []
    while z and z not in seen:
        seen.append(z); z = OVERFLOW.get(z)
    return seen

FIXED_AT_START = list(PLACED)
# 1) support parts of the anchors already placed (edge connectors, the power chain, the module socket ...)
for A in ANCH:
    if A in PLACED:
        place_sats(A, True)
# 2) each sheet: anchors with room kept round them, each followed at once by its support parts
failed = []
for s in sorted(ZONES, key=lambda k: (int(re.sub(r"\D", "", k)), k)):   # "p21b" is an overflow zone, no sheet
    for A in sheet_anchor_order(s):
        allow = small_smt(A)
        m = cluster_margin(A); ok = False
        tgt = ANCHOR_TARGET.get(A) or anchor_target(A)
        zboxes = ANCHOR_ZONES.get(A) or [ZONES[z] for z in zone_chain(s)]   # fix pass: per-anchor zones
        if tgt is not None:
            for mm_ in (m, m * 0.6, 0.0):
                if place_anchor_near(A, zboxes, allow, mm_, tgt):
                    ok = True; break
        for zb in ([] if ok else zboxes):
            for mm_ in (m, m * 0.6, 0.0):
                if place_in_zone(A, zb, allow, mm_, True):
                    ok = True; break
            if ok: break
        if not ok:                                   # last resort: anywhere on the board, near its partners
            ok = place_anchor_near(A, [(0.0, 0.0, W, H)], allow, 0.0, tgt or (W / 2, H / 2))
        if not ok:
            failed.append((s, A)); continue
        place_sats(A, True)
# 3) whatever is left (support parts that serve nothing, or whose home is elsewhere): near their target if any,
#    else first fit in the sheet's zone
for q in design.PARTS:
    r = q["ref"]
    if r in PLACED: continue
    allow = small_smt(r)
    if r in SERVE and place_near(r, allow):
        continue
    if not any(place_in_zone(r, ZONES[z], allow) for z in zone_chain(q["sheet"])):
        failed.append((q["sheet"], r))
if failed:
    print("COULD NOT PLACE %d parts: %s" % (len(failed), failed[:60]))
    raise SystemExit(1)

# ------------------------------------------------------------------ repair: re-place, then swap, parts that are too far
FIXED_REFS = set(FIXED_AT_START)
# Stage 2: the parts re-placed against a named pad (SERVE_OVERRIDE) may evict seeded support parts that have
# slack and sit within 9 mm of that pad; every evicted part must land back within its own limit, or nothing moves.
_OV_T = [pad_xy(A_, pads_[0]) for (_n, A_, pads_) in SERVE_OVERRIDE.values() if A_ in PLACED and A_.startswith("J")]   # connector side only
OV_MOVABLE = {r for r in FIXED_REFS if r in SUPPORT and r in SERVE and r in PLACED and not r.startswith("F") and
              any(math.hypot((PLACED[r][0] + PLACED[r][2]) / 2 - x_, (PLACED[r][1] + PLACED[r][3]) / 2 - y_) < 9.0
                  for x_, y_ in _OV_T)}
OV_START = {r: tuple(PLACED[r]) for r in OV_MOVABLE}
FIXED_REFS -= OV_MOVABLE
def rot_of(ref):
    return int(round(FPS[ref].GetOrientationDegrees())) % 360

def dist_at(ref, x, y, rot):
    """prox() if ref's courtyard top-left were at (x, y) with rotation rot."""
    _, _, pads = geom(ref, rot)
    best = None
    for mine, other, theirs in SERVE[ref][1]:
        if other not in PLACED: continue
        mx, my = x + pads[mine][0], y + pads[mine][1]
        for t_ in theirs:
            ox, oy = pad_xy(other, t_)
            d = math.hypot(mx - ox, my - oy)
            best = d if best is None or d < best else best
    return best

def excess(r):
    d = prox(r)
    return 0.0 if d is None else d - LIMIT[r]

for _pass in range(4):
    far = sorted((r for r in SUPPORT if excess(r) > 1e-6 and r not in FIXED_REFS), key=lambda r: -excess(r))
    if not far: break
    for X in far:
        if excess(X) <= 1e-6: continue
        # 1) lift it and put it back at the nearest free spot
        box, rot = PLACED[X], rot_of(X); before = prox(X)
        lift(X)
        if not place_near(X, small_smt(X)) or prox(X) > before:
            if X in PLACED: lift(X)
            place_bbox(X, box[0], box[1], rot)
        if excess(X) <= 1e-6: continue
        # 2) swap with a same-size support part near the target that stays within its own limit afterwards
        wX, hX, _ = geom(X, 0)
        tx, ty = pad_xy(SERVE[X][1][0][1], SERVE[X][1][0][2][0])
        cands = []
        for Y in SUPPORT:
            if Y == X or Y in FIXED_REFS or Y not in PLACED or Y not in SERVE: continue
            wY, hY, _ = geom(Y, 0)
            if abs(wY - wX) > 0.05 or abs(hY - hX) > 0.05: continue
            bY = PLACED[Y]
            cands.append((math.hypot((bY[0] + bY[2]) / 2 - tx, (bY[1] + bY[3]) / 2 - ty), Y))
        for _, Y in sorted(cands)[:25]:
            bX, bY, rX, rY = PLACED[X], PLACED[Y], rot_of(X), rot_of(Y)
            fx = [r_ for r_ in ((rY, (rY + 180) % 360)) ]
            fy = [r_ for r_ in ((rX, (rX + 180) % 360)) ]
            dX = min((dist_at(X, bY[0], bY[1], r_), r_) for r_ in fx)
            dY = min((dist_at(Y, bX[0], bX[1], r_), r_) for r_ in fy)
            if dX[0] is None or dY[0] is None: continue
            if dX[0] <= LIMIT[X] + 1e-6 and dY[0] <= LIMIT[Y] + 1e-6:
                lift(X); lift(Y)
                place_bbox(X, bY[0], bY[1], dX[1]); place_bbox(Y, bX[0], bX[1], dY[1])
                break

# 3) evict: lift X and up to four nearby support parts that have slack, put X back first, then the others
def pose(r): return (PLACED[r][0], PLACED[r][1], rot_of(r))
for _pass in range(3):
    far = sorted((r for r in SUPPORT if excess(r) > 1e-6 and r not in FIXED_REFS), key=lambda r: -excess(r))
    if not far: break
    for X in far:
        if excess(X) <= 1e-6: continue
        tx, ty = pad_xy(SERVE[X][1][0][1], SERVE[X][1][0][2][0])
        near = sorted((math.hypot((PLACED[Y][0] + PLACED[Y][2]) / 2 - tx, (PLACED[Y][1] + PLACED[Y][3]) / 2 - ty), Y)
                      for Y in SUPPORT if Y != X and Y in PLACED and Y not in FIXED_REFS and excess(Y) < -1.0)
        group = [Y for d_, Y in near[:4] if d_ < 6.0]
        if not group: continue
        saved = {r: pose(r) for r in [X] + group}
        for r in [X] + group: lift(r)
        ok = place_near(X, small_smt(X)) and excess(X) <= 1e-6
        if ok:
            for Y in group:
                if not place_near(Y, small_smt(Y)) or excess(Y) > 1e-6:
                    ok = False; break
        if not ok:                                   # put everything back as it was
            for r in [X] + group:
                if r in PLACED: lift(r)
            for r in [X] + group:
                place_bbox(r, saved[r][0], saved[r][1], saved[r][2])

# 4) Draft11 (Layout1b): a wider evict for what is still too far: up to six nearby support parts with any slack,
#    within 9 mm of the pin; X goes back first, then each of them, all within their limits, or nothing changes
for _pass in range(2):
    far = sorted((r for r in SUPPORT if excess(r) > 1e-6 and r not in FIXED_REFS), key=lambda r: -excess(r))
    if not far: break
    for X in far:
        if excess(X) <= 1e-6: continue
        tx, ty = pad_xy(SERVE[X][1][0][1], SERVE[X][1][0][2][0])
        near = sorted((math.hypot((PLACED[Y][0] + PLACED[Y][2]) / 2 - tx, (PLACED[Y][1] + PLACED[Y][3]) / 2 - ty), Y)
                      for Y in SUPPORT if Y != X and Y in PLACED and Y not in FIXED_REFS and excess(Y) < -0.2)
        for n_ in (2, 4, 6):
            group = [Y for d_, Y in near[:n_] if d_ < 9.0]
            if not group: break
            saved = {r: pose(r) for r in [X] + group}
            for r in [X] + group: lift(r)
            ok = place_near(X, small_smt(X)) and excess(X) <= 1e-6
            if ok:
                for Y in sorted(group, key=lambda r: LIMIT[r]):
                    if not place_near(Y, small_smt(Y)) or excess(Y) > 1e-6:
                        ok = False; break
            if ok: break
            for r in [X] + group:
                if r in PLACED: lift(r)
            for r in [X] + group:
                place_bbox(r, saved[r][0], saved[r][1], saved[r][2])

OV_MOVED = sorted(r for r in OV_MOVABLE if r in PLACED and tuple(PLACED[r]) != OV_START[r])
print("stage 2: %d seeded support parts could make room near the re-placed parts; moved: %s" % (len(OV_MOVABLE), OV_MOVED))
# ------------------------------------------------------------------ proximity check (fails the build)
kinds = collections.Counter(v[0] for v in SERVE.values())
too_far = []
for r in SUPPORT:
    d = prox(r)
    if d is not None and d > LIMIT[r] + 1e-6:
        too_far.append((r, SERVE[r][0], SERVE[r][1][0][1], round(d, 2), LIMIT[r]))
worst = sorted(((prox(r), r) for r in SUPPORT if prox(r) is not None), reverse=True)[:5]
PROX_REPORT = ("proximity check: %d support parts (%s), %d not serving an anchor; limit 5 mm, %d per-part exceptions; "
               "worst %s; %d too far" % (len(SERVE), dict(kinds), len(SUPPORT) - len(SERVE), len(PROX_LIMIT),
                                         ", ".join("%s %.1f" % (r, d) for d, r in worst), len(too_far)))
print(PROX_REPORT)
if too_far:
    for t_ in sorted(too_far, key=lambda t: -t[3])[:80]:
        print("  TOO FAR %s (%s of %s): %.2f mm > %.1f" % t_)
    if not os.environ.get("LAYOUT_ALLOW_FAR"):
        raise SystemExit("proximity check failed: %d support parts too far from the pin they serve" % len(too_far))
# matched pairs: each pair's two channel cells must be the same parts in the same columns and orientations
sym_lines = []
for (n1, c1, b1, t1), (n2, c2, b2, t2) in ((MATCHED[0], MATCHED[1]), (MATCHED[2], MATCHED[3])):
    for a_, b_ in ((c1, c2), (b1, b2), (t1, t2)):
        if abs(PLACED[a_][0] - PLACED[b_][0]) > 1e-3 or rot_of(a_) != rot_of(b_) or \
                abs((PLACED[a_][2] - PLACED[a_][0]) - (PLACED[b_][2] - PLACED[b_][0])) > 1e-3:
            raise SystemExit("matched pair %s / %s: %s and %s are not placed alike" % (n1, n2, a_, b_))
    d1 = [round(prox(r), 2) for r in (c1, b1, t1)]; d2 = [round(prox(r), 2) for r in (c2, b2, t2)]
    sym_lines.append("%s %s/%s/%s %s mm vs %s %s/%s/%s %s mm" % (n1, c1, b1, t1, d1, n2, c2, b2, t2, d2))
MATCH_REPORT = "matched pairs: same columns and orientations, rows 1.9 mm apart: " + "; ".join(sym_lines)
print(MATCH_REPORT)
json.dump({r: {"kind": SERVE[r][0], "serves": SERVE[r][1][0][1], "mm": round(prox(r), 2), "limit": LIMIT[r]}
           for r in SUPPORT if prox(r) is not None},
          open(os.path.join(V1, "Exports", "RobotBoardV1-%s-proximity.json" % LAYOUT_REV), "w"), indent=1, sort_keys=True)

for ref, fp in FPS.items():
    board.Add(fp)

# thermal vias from library pads -> real vias (same net and place)
for ref, lx, ly, size, n in thermal_vias:
    fp = FPS[ref]
    pos = fp.GetPosition(); ang = fp.GetOrientation().AsRadians()
    x = lx * math.cos(ang) + ly * math.sin(ang); y = -lx * math.sin(ang) + ly * math.cos(ang)
    v = p.PCB_VIA(board)
    v.SetPosition(p.VECTOR2I(pos.x + mm(x), pos.y + mm(y)))
    v.SetWidth(mm(max(0.45, size))); v.SetDrill(mm(0.2))
    if n: v.SetNet(net(n))
    board.Add(v)

# ------------------------------------------------------------------ outline, holes, fiducials
def seg(x0, y0, x1, y1, layer=p.Edge_Cuts, width=0.10):
    s = p.PCB_SHAPE(board); s.SetShape(p.SHAPE_T_SEGMENT)
    s.SetStart(V(OX + x0, OY + y0)); s.SetEnd(V(OX + x1, OY + y1)); s.SetLayer(layer); s.SetWidth(mm(width))
    board.Add(s)
RC = 2.0                                                 # corner radius
for (a, b, c, d) in ((RC, 0, W - RC, 0), (W, RC, W, H - RC), (W - RC, H, RC, H), (0, H - RC, 0, RC)):
    seg(a, b, c, d)
for cx, cy, a0 in ((RC, RC, 180), (W - RC, RC, 270), (W - RC, H - RC, 0), (RC, H - RC, 90)):
    arc = p.PCB_SHAPE(board); arc.SetShape(p.SHAPE_T_ARC); arc.SetLayer(p.Edge_Cuts); arc.SetWidth(mm(0.1))
    arc.SetCenter(V(OX + cx, OY + cy))
    arc.SetStart(V(OX + cx + RC * math.cos(math.radians(a0)), OY + cy + RC * math.sin(math.radians(a0))))
    arc.SetArcAngleAndEnd(p.EDA_ANGLE(90, p.DEGREES_T), True)
    board.Add(arc)

# ------------------------------------------------------------------ planes and pours
def zone(netname, layer, pts, prio=0, name="", min_w=0.25, thermal=True):
    z = p.ZONE(board); z.SetLayer(layer)
    if netname: z.SetNet(net(netname))
    ps = p.SHAPE_POLY_SET()
    for poly in pts:                                   # a list of rectangles: their union is the outline
        one = p.SHAPE_POLY_SET(); one.NewOutline()
        for x, y in poly: one.Append(mm(OX + x), mm(OY + y))
        ps.BooleanAdd(one)
    ps.Simplify()
    z.Outline().RemoveAllContours()
    for i_ in range(ps.OutlineCount()):
        z.Outline().AddOutline(ps.Outline(i_))
    z.SetAssignedPriority(prio); z.SetMinThickness(mm(min_w))
    z.SetPadConnection(p.ZONE_CONNECTION_THT_THERMAL if thermal else p.ZONE_CONNECTION_FULL)   # SMD solid, PTH relieved
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.5))
    z.SetZoneName(name)
    if layer in (p.In1_Cu, p.In2_Cu):          # planes: drop slivers (e.g. between socket pins) under 5 mm^2
        z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_AREA); z.SetMinIslandArea(int(5e12))
    board.Add(z); return z

for n, layer, pts, pr, name, minw in ZONE_LIST:
    zone(n, layer, pts, pr, name, minw)

ka = p.ZONE(board); ka.SetIsRuleArea(True)                   # ESP32 antenna keep-out, all copper layers
ka.SetLayerSet(p.LSET.AllCuMask())
for f in (ka.SetDoNotAllowTracks, ka.SetDoNotAllowVias, ka.SetDoNotAllowPads, ka.SetDoNotAllowZoneFills):
    f(True)
ka.SetDoNotAllowFootprints(False)
o = ka.Outline(); o.NewOutline()
for x, y in rect(*ANT_KEEPOUT): o.Append(mm(OX + x), mm(OY + y))
ka.SetZoneName("ESP32 antenna keep-out")
board.Add(ka)

# Stage 2 (Layout2, stage-2 item 1): no In2 fill over J1501's two pin rows, so no 3V3 slivers form between the pins.
# MainBoardPlacement: J1501 is gone; the same rule covers each Zio socket's pin rows. Fix pass: H1503 has no pads now
# (holes only), so its morpho rule areas are gone; the box headers J2104, J2105 and the ESP-Prog header J1902 get the
# rule too (checker should-fix 5: the In2 3V3 islands between their pin rows were the isolated_copper items).
def _no_in2_fill(pads, name):
    kj = p.ZONE(board); kj.SetIsRuleArea(True); kj.SetLayer(p.In2_Cu)
    kj.SetDoNotAllowZoneFills(True)
    for f in (kj.SetDoNotAllowTracks, kj.SetDoNotAllowVias, kj.SetDoNotAllowPads, kj.SetDoNotAllowFootprints):
        f(False)
    _jp = [pd.GetPosition() for pd in pads]
    _jx0, _jx1 = min(p.ToMM(c.x) for c in _jp) - 1.6, max(p.ToMM(c.x) for c in _jp) + 1.6
    _jy0, _jy1 = min(p.ToMM(c.y) for c in _jp) - 1.6, max(p.ToMM(c.y) for c in _jp) + 1.6
    o = kj.Outline(); o.NewOutline()
    for x, y in ((_jx0, _jy0), (_jx1, _jy0), (_jx1, _jy1), (_jx0, _jy1)): o.Append(mm(x), mm(y))
    kj.SetZoneName(name)
    board.Add(kj)
for _role in ("J_CN7", "J_CN8", "J_CN9", "J_CN10"):
    _no_in2_fill(list(FPS[_BYROLE[_role]].Pads()), "No In2 fill over %s's pins (%s)" % (_BYROLE[_role], _role[2:]))
for _r in ("J2104", "J2105", "J1902"):
    _no_in2_fill([pd for pd in FPS[_r].Pads() if pd.GetNumber()], "No In2 fill over %s's pins" % _r)

# Stage 2 (checker R4, lead 2026-12-23): each wheel PTC sits next to its LDO (S2's thermal coupling), its LDO-side pad on a
# short F.Cu WSn_LDO pour joined to the LDO's OUT pin: the convex hull of the two pads, grown by 0.2 mm
def _hull(pts):
    pts = sorted(set(pts))
    def half(ps):
        h = []
        for q in ps:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h
    lo, hi = half(pts), half(pts[::-1])
    return lo[:-1] + hi[:-1]
LDO_POURS = {}
for n_ in (1, 2, 3, 4):
    w_ = "WS%d" % n_
    U_, F_ = _BYROLE["U_%s_LDO" % w_], _BYROLE["F_" + w_]
    corners = []
    for r_ in (U_, F_):
        for pd in FPS[r_].Pads():
            if pd.GetNetname().split("/")[-1] != w_ + "_LDO":
                continue
            bb = pd.GetBoundingBox()
            x0, y0 = p.ToMM(bb.GetX()) - OX - 0.2, p.ToMM(bb.GetY()) - OY - 0.2
            x1, y1 = x0 + p.ToMM(bb.GetWidth()) + 0.4, y0 + p.ToMM(bb.GetHeight()) + 0.4
            corners += [(round(x0, 4), round(y0, 4)), (round(x1, 4), round(y0, 4)), (round(x1, 4), round(y1, 4)), (round(x0, 4), round(y1, 4))]
    LDO_POURS[w_] = zone(w_ + "_LDO", p.F_Cu, [_hull(corners)], 5, w_ + "_LDO pour (LDO OUT to PTC)", 0.25)

# ------------------------------------------------------------------ notes
for i, s in enumerate(FAB_NOTES):
    text(s, 0.0, H + 4.0 + i * 2.0, 1.2, p.F_Fab, 0.15)

# ------------------------------------------------------------------ library silk closer than 0.15 mm to a pad
# JLCPCB clips silk within 0.15 mm of pads anyway (BoardSetup V2); removing those strokes keeps DRC quiet.
silk_cut = 0
for fp in board.GetFootprints():
    pads = [pd.GetEffectiveShape(p.F_Cu) for pd in fp.Pads() if pd.IsOnLayer(p.F_Cu)]
    for it in list(fp.GraphicalItems()):
        if it.GetLayer() != p.F_SilkS or not isinstance(it, p.PCB_SHAPE):
            continue
        sh = it.GetEffectiveShape(p.F_SilkS)
        if any(sh.Collide(ps, mm(0.16)) for ps in pads):
            fp.Remove(it); silk_cut += 1

# ------------------------------------------------------------------ fix pass (checker nit): the 3-pad links' "B" label
# The footprint puts "B" 1.75 mm right of pad 2-3's centre; where that lands on a neighbour's pad or silk, try above or
# below the fitted 0603 instead (same footprint, label moved on this board only). JLC clips silk on pads anyway.
_PADSH = [(pd.GetEffectiveShape(p.F_Cu), fp_.GetReference(), pd.GetNumber()) for fp_ in board.GetFootprints()
          for pd in fp_.Pads() if pd.IsOnLayer(p.F_Cu)]
_SILKSH = [(it.GetEffectiveShape(p.F_SilkS), fp_.GetReference()) for fp_ in board.GetFootprints()
           for it in fp_.GraphicalItems() if it.GetLayer() == p.F_SilkS and isinstance(it, p.PCB_SHAPE)]
LINK_LABELS = []
for fp_ in board.GetFootprints():
    if not str(fp_.GetFPID().GetLibItemName()).startswith("ModeLink_3Pad"):
        continue
    tb_ = [it for it in fp_.GraphicalItems() if isinstance(it, p.PCB_TEXT) and it.GetText() == "B"
           and it.GetLayer() == p.F_SilkS]
    if not tb_:
        continue
    tb_ = tb_[0]
    me_ = fp_.GetReference()
    def _clear():          # no pad within 0.16 mm (JLC 0.15; own pads 0.1), no other part's silk stroke crossed
        sh_ = tb_.GetEffectiveShape(p.F_SilkS)
        return not any(sh_.Collide(ps_, mm(0.1 if r_ == me_ else 0.16)) for ps_, r_, n_ in _PADSH) and \
            not any(sh_.Collide(ss_, 0) for ss_, r_ in _SILKSH if r_ != me_)
    if _clear():
        continue
    for x_, y_ in ((0.625, -1.45), (0.625, 1.45), (2.0, 0.0), (-0.6, -1.45), (-0.6, 1.45)):
        tb_.SetFPRelativePosition(p.VECTOR2I(mm(x_), mm(y_)))
        if _clear():
            LINK_LABELS.append("%s (%.2f, %.2f)" % (me_, x_, y_))
            break
    else:
        tb_.SetFPRelativePosition(p.VECTOR2I(mm(1.75), 0))
        LINK_LABELS.append("%s (no clear spot: left at 1.75, 0)" % me_)
print("3-pad 'B' labels moved: %s" % (LINK_LABELS or "none"))

# ------------------------------------------------------------------ stitching vias in the outer pours
keep = np.zeros((NY, NX), dtype=bool)       # True = no via here (near any pad, hole or the antenna keep-out)
for fp in board.GetFootprints():
    for pd in fp.Pads():
        b_ = pd.GetBoundingBox()
        mark((p.ToMM(b_.GetLeft()) - OX, p.ToMM(b_.GetTop()) - OY, p.ToMM(b_.GetRight()) - OX,
              p.ToMM(b_.GetBottom()) - OY), 2 * 0.85, keep)
for t_ in board.GetTracks():
    c_ = t_.GetPosition(); x_, y_ = p.ToMM(c_.x) - OX, p.ToMM(c_.y) - OY
    mark((x_, y_, x_, y_), 2 * 1.2, keep)
mark(ANT_KEEPOUT, 2.0, keep)
n_stitch = collections.Counter()
STITCH_PITCH = {"PACK_PROT": 1.5, "SW_24V": 1.5}   # stage 2 (stage-2 item 2): more stitching where they are narrowest
for n, (x0, y0, x1, y1), pr in POURS:
    others = [r for m, r, _ in POURS if m != n]
    y = y0 + 1.0
    while y <= y1 - 1.0:
        x = x0 + 1.0
        while x <= x1 - 1.0:
            inside_other = any(r[0] - 0.8 <= x <= r[2] + 0.8 and r[1] - 0.8 <= y <= r[3] + 0.8 for r in others)
            if not inside_other and not keep[g(y - 0.8):gc(y + 0.8), g(x - 0.8):gc(x + 0.8)].any():
                v = p.PCB_VIA(board); v.SetPosition(V(OX + x, OY + y)); v.SetWidth(mm(0.8)); v.SetDrill(mm(0.4))
                v.SetNet(net(n)); board.Add(v); n_stitch[n] += 1
                mark((x, y, x, y), 2 * (0.65 if n in STITCH_PITCH else 1.2), keep)
            x += STITCH_PITCH.get(n, 2.0)
        y += STITCH_PITCH.get(n, 2.0)

no_via = {n for n, _, _ in POURS if not n_stitch[n]}
for z_ in list(board.Zones()):                      # a B.Cu pour with no stitching via would be an island
    if z_.GetLayer() == p.B_Cu and z_.GetNetname().split("/")[-1] in no_via and z_.GetZoneName().endswith("pour"):
        board.Remove(z_)

# ------------------------------------------------------------------ MainBoardPlacement: Zio pads against the table
import check_placement  # noqa: E402  (its own copy of the Zio table: fails the build if any socket pad is off)
_zio = check_placement.zio_check(board)
print(_zio[0])
if _zio[1]:
    for _l in _zio[1]:
        print("  " + _l)
    raise SystemExit("Zio socket check failed: %d problems" % len(_zio[1]))

# ------------------------------------------------------------------ fill, save, settings
board.BuildConnectivity()
p.ZONE_FILLER(board).Fill(board.Zones())
out = os.path.join(V1, PROJECT + ".kicad_pcb")
board.SetFileName(out)
p.SaveBoard(out, board)

STACKUP = """		(stackup
			(layer "F.SilkS" (type "Top Silk Screen"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
			(layer "In1.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
			(layer "In2.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen"))
			(copper_finish "HAL lead-free")
			(dielectric_constraints no)
		)
"""
t = open(out).read()
t = re.sub(r"\t\t\(stackup.*?\n\t\t\)\n", "", t, flags=re.S)
t = t.replace('(paper "A4")', '(paper "A3")', 1)        # A3: the 300 x 160 board and its notes fit the sheet
t = re.sub(r"\(pad_to_mask_clearance [^)]*\)", "(pad_to_mask_clearance 0)", t)
if "(solder_mask_min_width" in t:
    t = re.sub(r"\(solder_mask_min_width [^)]*\)", "(solder_mask_min_width 0.1)", t)
else:
    t = t.replace("(pad_to_mask_clearance 0)", "(pad_to_mask_clearance 0)\n\t\t(solder_mask_min_width 0.1)", 1)
t = t.replace("\t(setup\n", "\t(setup\n" + STACKUP, 1)
open(out, "w").write(t)

pro_path = os.path.join(V1, PROJECT + ".kicad_pro")
pro = json.load(open(pro_path))
tmpl = json.load(open(os.path.join(HERE, "layout_project_template.json")))
for k, v in tmpl.items():
    if not k.startswith("_"):
        pro[k] = v
ds = pro["board"]["design_settings"]; r = ds["rules"]
r.update(min_clearance=0.10, min_track_width=0.10, min_connection=0.0, min_copper_edge_clearance=0.30,
         min_hole_clearance=0.20, min_hole_to_hole=0.20, min_through_hole_diameter=0.20, min_via_diameter=0.40,
         min_via_annular_width=0.05, min_microvia_diameter=0.20, min_microvia_drill=0.10, min_silk_clearance=0.0,
         min_text_height=1.0, min_text_thickness=0.15, solder_mask_to_copper_clearance=0.09, min_groove_width=0.0,
         min_resolved_spokes=2)
ds["rule_severities"]["hole_to_hole"] = "error"
ns = pro["net_settings"]
dflt = next(c for c in ns["classes"] if c["name"] == "Default")
dflt.update(clearance=0.15, track_width=0.20, via_diameter=0.60, via_drill=0.30)
pw = dict(dflt); pw.update(name="Power", clearance=0.25, track_width=1.0, via_diameter=0.80, via_drill=0.40, priority=0)
# MainBoardMerge5 1b: Field24, the off-board 24 V field inputs (layout_placement.FIELD_NETS): 0.25 mm clearance
fld = dict(dflt); fld.update(name="Field24", clearance=0.25, track_width=0.20, via_diameter=0.60, via_drill=0.30,
                             priority=1)
dflt["priority"] = 2147483647
ns["classes"] = [dflt, pw, fld]
ns["netclass_patterns"] = [{"netclass": "Power", "pattern": FULL.get(n, n)} for n in POWER_NETS] + \
                          [{"netclass": "Field24", "pattern": FULL.get(n, n)} for n in FIELD_NETS]
ns["netclass_assignments"] = None
open(pro_path, "w").write(json.dumps(pro, indent=2) + "\n")

shutil.copyfile(DRU_MASTER, os.path.join(V1, PROJECT + ".kicad_dru"))   # identical copy (the canary checks it)

util = sum((b[2] - b[0]) * (b[3] - b[1]) for k, b in PLACED.items() if k in FPS) / (W * H)
print("stitching vias %s; library silk strokes removed %d; retention pads enlarged on %s" % (dict(n_stitch), silk_cut, pad_grown))
print("Board %.0f x %.0f mm; %d footprints placed (+%d board-only); %d zones; %d library thermal-via pads -> vias; "
      "courtyards cover %.0f %% of the board" % (W, H, len(FPS), len(HOLES) + len(FIDS), len(list(board.Zones())),
                                                  len(thermal_vias), 100 * util))
