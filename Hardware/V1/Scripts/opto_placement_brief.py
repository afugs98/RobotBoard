#!/usr/bin/env python3
"""MainBoardOptoInputs (2026-12-31): a placement brief for the routing builder. READ-ONLY: it never writes the board.

For each opto channel it reads the connector's position and the courtyards around it from the .kicad_pcb, and suggests
the nearest free rectangle on the top side big enough for the channel's new parts (opto SMDIP-4 + BAS416 SOD-323 +
100 nF 0603, beside the two repurposed 0603 resistors). It also lists where today's parts of that channel sit.

Usage: python3 Scripts/opto_placement_brief.py RobotBoardV1.kicad_pcb
Plain python3 (no pcbnew): footprints are read block by block with sexpr.py, so memory stays small.
Courtyards are taken as axis-aligned boxes after rotation; THT parts block both sides; footprint keep-outs block both.
"""
import math
import os
import re
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import parse, find, findall  # noqa: E402
import design  # noqa: E402

BOARD = sys.argv[1]
GRID = 0.5           # mm
EDGE = 1.0           # mm kept clear of the board edge
GAP = 0.5            # mm kept clear of any other courtyard
CLUSTER = (15.0, 10.0)   # mm: opto courtyard 12.04 x 5.58 + SOD-323 + 0603 beside it, with room to route (EST)
OPTO_ONLY = (13.0, 6.5)  # mm: the opto's courtyard alone plus the gap (the small parts then go where they fit)
REACH = 35.0         # mm search radius from the connector's cable pin

# channel: (connector role, cable pin, today's parts by role or ref that stay with it, new parts)
ROLE = {p["role"]: p["ref"] for p in design.PARTS if p["role"]}
BYREF = {p["ref"]: p for p in design.PARTS}
CHANNELS = [
    ("ESTOP_SENSE", "J_STOP", "5", ["R_ES_LED", "R_ES_PU"], ["U_ES_OPTO", "D_ES_RV", "C_ES_ESD"]),
    ("Start", "J_STOP", "8", ["R_ST_LED", "R_ST_PD"], ["U_ST_OPTO", "D_ST_RV", "C_ST_ESD"]),
    ("Start sense", "J_START_SENSE", "1", ["R_SS_LED", "R_SS_PD"], ["U_SS_OPTO", "D_SS_RV", "C_SS_ESD"]),
    ("bumper 1", "J_BUMP1", "1", ["R_BUMP1_LED", "R_BUMP1_PU"], ["U_BUMP1_OPTO", "D_BUMP1_RV", "C_BUMP1_ESD"]),
    ("bumper 2", "J_BUMP2", "1", ["R_BUMP2_LED", "R_BUMP2_PU"], ["U_BUMP2_OPTO", "D_BUMP2_RV", "C_BUMP2_ESD"]),
]
REMOVED = ["D720", "D2102", "D2103"]
# parts near a channel's connector that aren't on its cable net and may move to make room (beyond its own resistors)
EXTRA_MOVABLE = {"ESTOP_SENSE": ["R715", "D725", "R701", "R702"], "Start": ["R715", "D725", "R713"]}   # gone from the schematic; their footprints are still on the board
OUTPUT_NETS = {"ESTOP_SENSE": ["C705 (ESTOP_SENSE 100 nF, stays)", "R1703 (to U1701)", "U501 pin 5"],
               "Start": ["R703 (START_RAW -> START_DB)", "D725 (D_RS)"],
               "Start sense": ["R412 (START_RAW2 -> START_SENSE)"],
               "bumper 1": ["C2119 (N_BUMP1 100 nF, stays)", "J1504 pin 14 (CN9)"],
               "bumper 2": ["C2120 (N_BUMP2 100 nF, stays)", "J1502 pin 7 (CN7)"]}


def rot(x, y, a):
    """KiCad rotation (y down): a in degrees, counter-clockwise as drawn."""
    t = math.radians(a)
    return x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t)


def blocks(text):
    """Top-level (footprint ...) and (zone ...) blocks, by bracket depth."""
    for m in re.finditer(r"\n\t\((footprint|zone|gr_rect|gr_line|gr_arc)\b", text):
        i = m.start() + 2
        depth = 0
        j = i
        while True:
            c = text[j]
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
            elif c == '"':
                j = text.index('"', j + 1)
                while text[j - 1] == "\\":
                    j = text.index('"', j + 1)
            j += 1
        yield m.group(1), text[i:j + 1]


text = open(BOARD).read()
fps = {}
keepouts = []
edge_pts = []
for kind, blk in blocks(text):
    node = parse(blk)[0]
    if kind == "footprint":
        at = find(node, "at")
        x0, y0 = float(at[1]), float(at[2])
        a = float(at[3]) if len(at) > 3 else 0.0
        layer = find(node, "layer")[1]
        ref = None
        for pr in findall(node, "property"):
            if pr[1] == "Reference":
                ref = pr[2]
        pts = []
        for tag in ("fp_line", "fp_rect", "fp_poly", "fp_circle", "fp_arc"):
            for g in findall(node, tag):
                lay = find(g, "layer")
                if not lay or not str(lay[1]).endswith("CrtYd"):
                    continue
                for sub in ("start", "end", "mid", "center"):
                    s_ = find(g, sub)
                    if s_:
                        pts.append((float(s_[1]), float(s_[2])))
                pl = find(g, "pts")
                if pl:
                    pts += [(float(q[1]), float(q[2])) for q in findall(pl, "xy")]
        pads = {}
        nets = set()
        tht = False
        for pd in findall(node, "pad"):
            pat = find(pd, "at")
            px, py = rot(float(pat[1]), float(pat[2]), a)
            pads.setdefault(str(pd[1]), (round(x0 + px, 2), round(y0 + py, 2)))
            pn = find(pd, "net")
            if pn and len(pn) > 1:
                nets.add(str(pn[-1]).rsplit("/", 1)[-1])   # "(net 12 \"/7. Safety chain/STOP_RET\")" or "(net \"STOP_RET\")"
            if pd[2] in ("thru_hole", "np_thru_hole"):
                tht = True
            if not pts:
                sz = find(pd, "size")
                w, h = float(sz[1]) / 2, float(sz[2]) / 2
                pts += [(float(pat[1]) + dx, float(pat[2]) + dy) for dx in (-w, w) for dy in (-h, h)]
        g = [rot(px, py, a) for px, py in pts]
        if g:
            box = (x0 + min(p[0] for p in g), y0 + min(p[1] for p in g), x0 + max(p[0] for p in g),
                   y0 + max(p[1] for p in g))
        else:
            box = (x0, y0, x0, y0)
        fps[ref] = dict(at=(x0, y0, a), layer=layer, box=box, tht=tht, pads=pads, nets=nets)
    elif kind == "zone":
        ko = find(node, "keepout")
        if ko and find(ko, "footprints") and find(ko, "footprints")[1] == "not_allowed":
            pl = find(find(node, "polygon"), "pts")
            xs = [float(q[1]) for q in findall(pl, "xy")]
            ys = [float(q[2]) for q in findall(pl, "xy")]
            keepouts.append((min(xs), min(ys), max(xs), max(ys)))
    else:
        if find(node, "layer") and find(node, "layer")[1] == "Edge.Cuts":
            for sub in ("start", "end"):
                s_ = find(node, sub)
                edge_pts.append((float(s_[1]), float(s_[2])))

bx0, by0 = min(p[0] for p in edge_pts), min(p[1] for p in edge_pts)
bx1, by1 = max(p[0] for p in edge_pts), max(p[1] for p in edge_pts)
# cell i covers x bx0 + i*GRID .. + GRID; exactly the board, so the EDGE cells at either end are a full EDGE wide
# (the check of 01c8447 found the old "+ 1" left only 0.5 mm at the far edges)
nx, ny = int(round((bx1 - bx0) / GRID)), int(round((by1 - by0) / GRID))
removed_refs = set(REMOVED)


def grid(exclude=()):
    """Summed-area table of the busy cells; parts in `exclude` (and the removed ones) count as free."""
    busy = [[False] * nx for _ in range(ny)]

    def mark(b, gap):
        i0, i1 = max(0, int((b[0] - gap - bx0) / GRID)), min(nx - 1, int(math.ceil((b[2] + gap - bx0) / GRID)))
        j0, j1 = max(0, int((b[1] - gap - by0) / GRID)), min(ny - 1, int(math.ceil((b[3] + gap - by0) / GRID)))
        for j in range(j0, j1 + 1):
            row = busy[j]
            for i in range(i0, i1 + 1):
                row[i] = True

    for ref, f in fps.items():
        if ref in removed_refs or ref in exclude:
            continue          # removed: their footprints go when the board is updated from the schematic
        if f["layer"] == "F.Cu" or f["tht"]:
            mark(f["box"], GAP)
    for b in keepouts:
        mark(b, 0)
    e = int(round(EDGE / GRID))
    for j in range(ny):
        for i in range(nx):
            if i < e or j < e or i >= nx - e or j >= ny - e:
                busy[j][i] = True
    S = [[0] * (nx + 1) for _ in range(ny + 1)]
    for j in range(ny):
        acc = 0
        for i in range(nx):
            acc += busy[j][i]
            S[j + 1][i + 1] = S[j][i + 1] + acc
    return S


S0 = grid()


def empty(S, i, j, w, h):
    if i < 0 or j < 0 or i + w > nx or j + h > ny:
        return False
    return S[j + h][i + w] - S[j][i + w] - S[j + h][i] + S[j][i] == 0


def best_spot(px, py, size, reach=REACH, S=None):
    S = S or S0
    best = None
    for (wmm, hmm) in (size, size[::-1]):
        w, h = int(math.ceil(wmm / GRID)), int(math.ceil(hmm / GRID))
        r = int(reach / GRID)
        ci, cj = int((px - bx0) / GRID), int((py - by0) / GRID)
        for j in range(cj - r, cj + r):
            for i in range(ci - r, ci + r):
                if empty(S, i, j, w, h):
                    cx, cy = bx0 + (i + w / 2) * GRID, by0 + (j + h / 2) * GRID
                    # distance from the cable pin to the nearest point of the rectangle
                    dx = max(bx0 + i * GRID - px, 0, px - (bx0 + (i + w) * GRID))
                    dy = max(by0 + j * GRID - py, 0, py - (by0 + (j + h) * GRID))
                    d = math.hypot(dx, dy)
                    if best is None or d < best[0] - 1e-9:
                        best = (d, (bx0 + i * GRID, by0 + j * GRID, bx0 + (i + w) * GRID, by0 + (j + h) * GRID),
                                (cx, cy), (wmm, hmm))
    return best


def fmt_box(b):
    return "x %.1f..%.1f, y %.1f..%.1f" % (b[0], b[2], b[1], b[3])


print("Bottom-side footprints on the board: %d (the brief places on the top side)"
      % sum(1 for f in fps.values() if f["layer"] == "B.Cu"))
print("Board %s: outline x %.1f..%.1f, y %.1f..%.1f mm; %d footprints read; %d footprint keep-outs"
      % (os.path.basename(BOARD), bx0, bx1, by0, by1, len(fps), len(keepouts)))
print("Free = no top-side or THT courtyard within %.1f mm, %.1f mm from the edge, outside footprint keep-outs. "
      "Cluster %.0f x %.0f mm (either way round) = opto + BAS416 + 100 nF with routing room (EST). The footprints of "
      "D720, D2102, D2103 (removed) count as free.\n" % (GAP, EDGE, CLUSTER[0], CLUSTER[1]))
for name, jrole, pin, keep, new in CHANNELS:
    jref = ROLE[jrole]
    f = fps[jref]
    px, py = f["pads"][pin]
    print("== %s: %s pin %s at (%.2f, %.2f); %s at (%.2f, %.2f) rot %.0f, %s, courtyard %s"
          % (name, jref, pin, px, py, jref, f["at"][0], f["at"][1], f["at"][2], f["layer"], fmt_box(f["box"])))
    cable = design.PARTS[[p["ref"] for p in design.PARTS].index(ROLE[new[0]])]["pins"]["2"]   # the LED cathode net
    movable = []
    for role in keep:
        r = ROLE[role]
        g = fps.get(r)
        nets = set(design.PARTS[[p["ref"] for p in design.PARTS].index(r)]["pins"].values())
        tag = "ON THE CABLE NET %s" % cable if cable in nets else "not on a cable net: free to move"
        if cable not in nets:
            movable.append(r)
        print("   today %-6s (%s, %s) at (%.2f, %.2f) rot %.0f %s, %.1f mm from the pin" % (
            r, role, tag, g["at"][0], g["at"][1], g["at"][2], g["layer"], math.hypot(g["at"][0] - px, g["at"][1] - py))
              if g else "   today %s (%s): NOT ON THE BOARD" % (r, role))
    movable += EXTRA_MOVABLE.get(name, [])
    for o in OUTPUT_NETS[name]:
        r = o.split()[0]
        g = fps.get(r)
        if g:
            print("   output side: %s at (%.2f, %.2f), %.1f mm from the pin" % (o, g["at"][0], g["at"][1],
                                                                             math.hypot(g["at"][0] - px, g["at"][1] - py)))
    newrefs = ", ".join("%s (%s)" % (ROLE[r], r) for r in new)
    print("   NEW %s:" % newrefs)
    for label, size in (("whole cluster", CLUSTER), ("opto alone", OPTO_ONLY)):
        b = best_spot(px, py, size)
        if not b and label == "whole cluster":
            near = sorted((math.hypot(g["at"][0] - px, g["at"][1] - py), r) for r, g in fps.items()
                          if r not in removed_refs and r != jref)
            sheet = {p["ref"]: p["sheet"] for p in design.PARTS}
            print("     crowded: the parts within 15 mm of the pin: " + ", ".join(
                "%s (%s, %.0f mm)" % (r, sheet.get(r, "?"), d) for d, r in near if d <= 15))
        if not b:
            print("     %s: no free %.1f x %.1f mm area within %.0f mm; widening to %.0f mm"
                  % (label, size[0], size[1], REACH, 2.5 * REACH))
            b = best_spot(px, py, size, 2.5 * REACH)
        if b:
            print("     %s: nearest free %.1f x %.1f mm area %s (centre %.1f, %.1f), %.1f mm from the pin"
                  % (label, b[3][0], b[3][1], fmt_box(b[1]), b[2][0], b[2][1], b[0]))
        else:
            print("     %s: no free %.1f x %.1f mm area within %.0f mm" % (label, size[0], size[1], REACH))
        if b and b[0] > 15 and movable:
            bm = best_spot(px, py, size, REACH, grid(set(movable)))
            if bm:
                print("     %s, if %s move away: free %.1f x %.1f mm area %s (centre %.1f, %.1f), %.1f mm from the pin"
                      % (label, ", ".join(movable), bm[3][0], bm[3][1], fmt_box(bm[1]), bm[2][0], bm[2][1], bm[0]))
            else:
                print("     %s, if %s move away: still none within %.0f mm" % (label, ", ".join(movable), REACH))
    print()
# The coordinator's call on the re-check of a0b9da1: no safety-chain part moves and no new BOM line, so the two J701
# optos split. U723 (e-stop sense) takes the one free slot by J701; U724 (Start) goes ~57 mm away on the bottom edge,
# with C743 kept at J701-8.
SAFETY_NETS = {"SAFETY_24V", "STOP_RET", "CHAIN_K", "K1_COIL_HI", "K1_COIL_LO", "K1_HOLD", "PACK_PROT", "TRIP_A",
               "ARM_A", "QST_G", "CON_PG", "CON_GH"}
ASSIGN = [("U723", "U_ES_OPTO", "ESTOP_SENSE", "5", (112.5, 191.5, 125.5, 198.0), ["D_ES_RV", "R_ES_LED"],
           "by J701: the cable net ESTOP_SNS_RAW stays a few mm long"),
          ("U724", "U_ST_OPTO", "Start", "8", (51.5, 191.5, 64.5, 198.0), ["D_ST_RV", "R_ST_LED", "R_ST_PD"],
           "on the bottom edge, ~57 mm from J701-8: START_SUP runs along the edge to its LED cathode (pin 2)")]


def overlaps(b, c, gap=GAP):
    return not (c[2] + gap <= b[0] or c[0] - gap >= b[2] or c[3] + gap <= b[1] or c[1] - gap >= b[3])


print("Assignment at J701 (the coordinator's call after the re-check of a0b9da1): no safety-chain part moves, no new "
      "BOM line.")
jf = fps[ROLE["J_STOP"]]
for ref, role, name, pin, box, follow, why in ASSIGN:
    px, py = jf["pads"][pin]
    dx = max(box[0] - px, 0, px - box[2])
    dy = max(box[1] - py, 0, py - box[3])
    print("- %s (%s, %s): %s, %s; nearest edge %.1f mm from J701-%s at (%.2f, %.2f)"
          % (ref, role, name, fmt_box(box), why, math.hypot(dx, dy), pin, px, py))
    hit = sorted(r for r, f in fps.items() if r not in removed_refs and r != ref and (f["layer"] == "F.Cu" or f["tht"])
                 and overlaps(box, f["box"]))
    for r in hit:
        f = fps[r]
        sc = sorted(f["nets"] & SAFETY_NETS)
        print("    in the way today: %s at (%.2f, %.2f), board nets %s%s" % (
            r, f["at"][0], f["at"][1], ", ".join(sorted(n for n in f["nets"] if not n.startswith("unconnected"))) or "-",
            ("  ** SAFETY-CHAIN NET %s: must not move **" % ", ".join(sc)) if sc else ": not safety chain, moves"))
    if not hit:
        print("    free today")
    print("    goes with it: %s" % ", ".join("%s (%s)" % (ROLE[r_], r_) for r_ in follow))
# C742 and C743 stay at their cable pins, C743 even with U724 57 mm away (ESD and noise at the connector)
movers = [r for r, f in fps.items() if overlaps(ASSIGN[0][4], f["box"]) and not (f["nets"] & SAFETY_NETS)]
n_ko = len(keepouts)
keepouts.append(tuple(ASSIGN[0][4]))   # U723's slot is taken: the caps go outside it
for cref, crole, cpin in ((ROLE["C_ES_ESD"], "C_ES_ESD", "5"), (ROLE["C_ST_ESD"], "C_ST_ESD", "8")):
    px, py = jf["pads"][cpin]
    b = best_spot(px, py, (2.6, 1.9), S=grid(exclude=movers))
    if b:
        print("- %s (%s, 100 nF 0603) at J701-%s: nearest free 2.6 x 1.9 mm (0603 + gap) %s, %.1f mm from the pin%s"
              % (cref, crole, cpin, fmt_box(b[1]), b[0],
                 "; START_SUP leaves J701-8 for U724 only after this cap" if cpin == "8" else ""))
        keepouts.append(b[1])   # taken
    else:
        print("- %s (%s): NO free 0603 spot within %.0f mm of J701-%s" % (cref, crole, REACH, cpin))
del keepouts[n_ko:]   # back to the board's own keep-outs
print("- START_SUP (24 V on a miswire, LED current ~6 mA) runs ~57 mm along the bottom edge: 24 V-class clearance, away "
      "from the 3.3 V logic it passes, and not under the J701 flex zone. Its far end has no cap of its own; the LED's "
      "BAS416 and 330R sit at U724.")
print("- %s (F_PRE) and %s (PTC_DIS) keep their F1812 footprint (the 60 V parts are 1812 too)."
      % (ROLE["F_PRE"], ROLE["PTC_DIS"]))
# MainBoardOptoInputs 5 (the lead's calls): F102 becomes a 2512 and F103 a 2920, each in its own spot. Courtyards from
# KiCad's Fuse_2512_6332Metric / Fuse_2920_7451Metric pads + 0.25 mm (the grid already keeps GAP around the others).
# MainBoardOptoInputs 6 (re-check of 7732b9b): F1101 (F_TRK) moves to the 60 V 2920. MainBoardOptoInputs 7: F103
# becomes a 2410 one-time fuse (courtyard from Bel's pad layout + 0.25 mm). The new fuse spots
# are kept out of R772's search below.
_new_fuse_boxes = []
for role_, fpn, size in (("F_SAFETY", "2512 (C41414038 LUTE 2512L100/60QR)", (7.7, 3.9)),
                         ("F_MBUS", "2410 one-time fuse (Bel 0679L2000-01, not at LCSC: project footprint "
                                    "Fuse_BelFuse_0679L_2410_6125Metric; give its pads 5 mm of 1 oz copper, Bel's test "
                                    "board)", (7.4, 3.7)),
                         ("F_TRK", "2920 (C49326266 LUTE 2920L200/60GR)", (9.2, 6.0))):
    ref_ = ROLE[role_]
    f_ = fps[ref_]
    b_ = best_spot(f_["at"][0], f_["at"][1], size, reach=20, S=grid(exclude=[ref_]))
    if b_:
        _new_fuse_boxes.append(b_[1])
        print("- FOOTPRINT CHANGE: %s (%s) is now a %s, courtyard ~%.1f x %.1f mm: free %s, %.1f mm from today's centre "
              "(%.2f, %.2f; 0 = it covers today's spot). Re-place it there; the 1812 footprint goes"
              % (ref_, role_, fpn, size[0], size[1], fmt_box(b_[1]), b_[0], f_["at"][0], f_["at"][1]))
    else:
        print("- FOOTPRINT CHANGE: %s (%s) is now a %s: NO free %.1f x %.1f mm within 20 mm of today's spot"
              % (ref_, role_, fpn, size[0], size[1]))
_r = ROLE["R_RDY_MB_TOP"]
if _r in fps:
    # MainBoardOptoInputs 6 (re-check of 7732b9b, should-fix 2): R772 goes AT the MOTOR_BUS_IN copper, so the only
    # unfused-bus copper it adds is a pad-length stub; the long run is RDY_MB, behind the 1M (a short there draws
    # ~30 uA). C738 stays at U720.
    _j = fps[ROLE["J_MOTOR_BUS"]]["pads"]["1"]
    _fp1 = fps[ROLE["F_MBUS"]]["pads"]["1"]
    _u = ROLE["U_BUS_RDY"]
    _upin = [k for k, v in BYREF[_u]["pins"].items() if v == "RDY_MB"][0]
    _up = fps[_u]["pads"][_upin]
    print("- NET CHANGE: %s (R_RDY_MB_TOP, 1M) pin 1 moves from MOTOR_BUS to MOTOR_BUS_IN (J102 side of F103). Today it "
          "sits at (%.2f, %.2f), by U720; J102-1 is at (%.2f, %.2f) and F103-1 at (%.2f, %.2f), ~%.0f / ~%.0f mm away. "
          "Don't run MOTOR_BUS_IN (no fuse on this board) out to it. Move %s to the MOTOR_BUS_IN copper instead:"
          % (_r, fps[_r]["at"][0], fps[_r]["at"][1], _j[0], _j[1], _fp1[0], _fp1[1],
             math.hypot(fps[_r]["at"][0] - _j[0], fps[_r]["at"][1] - _j[1]),
             math.hypot(fps[_r]["at"][0] - _fp1[0], fps[_r]["at"][1] - _fp1[1]), _r))
    _n_ko = len(keepouts)
    keepouts.extend(_new_fuse_boxes)
    _S = grid(exclude=[_r])
    del keepouts[_n_ko:]
    for _lbl, _pt in (("J102-1", _j), ("F103-1", _fp1)):
        _b = best_spot(_pt[0], _pt[1], (3.0, 1.5), reach=8, S=_S)
        if _b:
            print("    near %s: free 0603 spot %s (centre %.1f, %.1f), %.1f mm from the pad; RDY_MB from there to "
                  "U720-%s at (%.2f, %.2f) is ~%.0f mm straight-line"
                  % (_lbl, fmt_box(_b[1]), _b[2][0], _b[2][1], _b[0], _upin, _up[0], _up[1],
                     math.hypot(_b[2][0] - _up[0], _b[2][1] - _up[1])))
        else:
            print("    near %s: no free 0603 spot within 8 mm" % _lbl)
    print("    Pick the one nearer U720 (or wherever the MOTOR_BUS_IN copper runs once it's routed): pin 1 on that "
          "copper with a short stub, 24 V-class clearance. Route RDY_MB (the divided node, 61k source, ~30 uA into a "
          "short) to U720 away from switch nodes; C738 (10 nF) and R773 stay at U720, so the long trace is filtered "
          "at the comparator.")
print()
print("Layout notes (the check of 01c8447):")
print("- Keep each opto by its connector. The cable nets (ESTOP_SNS_RAW, START_SUP, START_SUP2, BUMP1_IN, BUMP2_IN) can")
print("  carry 24 V on a miswire: keep them short, with 24 V-class clearance. The output nets are 3.3 V logic on a 10k.")
print("- Put each cable-pin 100 nF at its pin, but out of the connector's flex zone, long axis parallel to the board edge")
print("  (mating forces crack MLCCs, and a shorted cap reads released / not hit, or a stuck Start / wake).")
print("- Tie J701-7 (now GND, the Start return) into the GND pour as solidly as pins 2, 4 and 6: a 24 V fault on it")
print("  carries F102's fault current or another harness's fuse current. F102 (2512L100/60QR) trips at 1.8 A, in <= 0.5 s")
print("  at 8 A, rated for 50 A of fault current; a hard short from the pack can be ~250 A prospective (loop ~0.11 R,")
print("  EST; F101, the 15 A ATO, is the backstop). J701-7's pad, its vias and the GND pour must carry that pulse.")
print("- A smaller opto package (SO-4, ~half the area) would help at J701: a new BOM line, not checked.\n")
for r in REMOVED:
    g = fps.get(r)
    if g:
        print("removed from the schematic: %s at (%.2f, %.2f) %s, courtyard %s: delete when the board is updated"
              % (r, g["at"][0], g["at"][1], g["layer"], fmt_box(g["box"])))
