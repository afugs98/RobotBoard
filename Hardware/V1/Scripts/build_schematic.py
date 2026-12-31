#!/usr/bin/env python3
"""Generate the Robot main board V1 DRAFT schematic from design.py (headless, no KiCad GUI).

Writes into Hardware/V1/:
  RobotBoardV1.kicad_pro, RobotBoardV1.kicad_sch (root), one <Block>.kicad_sch per block,
  RobotBoardV1.kicad_sym (project symbols), sym-lib-table.

Method: every symbol pin gets a short wire stub ending in a net label (local label if
the net lives on one sheet, global label otherwise); "NC" pins get a no-connect flag.
Library symbols are copied (flattened) from KiCad's stock libraries into each sheet.
Run with any Python 3 (KiCad's bundled one is fine):  python3 Scripts/build_schematic.py
"""
import json
import os
import sys
import uuid as uuidlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import parse, dump, find, findall, Sym  # noqa: E402
import design  # noqa: E402

OUT = os.path.dirname(HERE)  # Hardware/V1
PROJECT = "RobotBoardV1"
SYMDIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
FPDIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
TITLE = "Robot main board V1 \u2014 DRAFT, not for fab"
DATE = "2026-12-28"
REV = "MainBoardPlacementFix"
GRID = 1.27
STUB = 2.54
FONT = 1.27
CHAR_W = 1.0  # approx. text width per character at 1.27 mm
PAPERS = [("A4", 297, 210), ("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)]
NS = uuidlib.UUID("6f1c2a3e-0000-4000-8000-526f626f7431")


def uid(*parts):
    """Deterministic UUIDs so re-runs give identical files."""
    return str(uuidlib.uuid5(NS, "/".join(str(p) for p in parts)))


def snap(v, g=GRID):
    return round(round(v / g) * g, 4)


# ------------------------------------------------------------------ library access
_libcache = {}


def lib_symbols_of(lib):
    if lib not in _libcache:
        path = os.path.join(OUT, PROJECT + ".kicad_sym") if lib == PROJECT else os.path.join(SYMDIR, lib + ".kicad_sym")
        root = parse(open(path).read())[0]
        _libcache[lib] = {s[1]: s for s in findall(root, "symbol")}
    return _libcache[lib]


def flatten(lib_id):
    """Return a schematic-embeddable copy of a library symbol (extends resolved), named lib_id."""
    lib, name = lib_id.split(":", 1)
    syms = lib_symbols_of(lib)
    sym = syms[name]
    ext = find(sym, "extends")
    if ext:
        parent = flatten(lib + ":" + ext[1])
        child_props = [e for e in sym if isinstance(e, list) and e[0] == "property"]
        child_names = {e[1] for e in child_props}
        # KiCad keeps the parent's properties that the child doesn't override (e.g. Sim.*)
        props = child_props + [e for e in parent if isinstance(e, list) and e[0] == "property"
                               and e[1] not in child_names]
        out = [Sym("symbol"), lib_id]
        for e in parent[2:]:
            if isinstance(e, list) and e[0] == "property":
                continue
            if isinstance(e, list) and e[0] == "symbol":
                e = [e[0], e[1].replace(ext[1] + "_", name + "_", 1)] + e[2:]
            out.append(e)
        # put the child's properties before the sub-symbols
        idx = next(i for i, e in enumerate(out) if isinstance(e, list) and e[0] == "symbol")
        out[idx:idx] = props
        return out
    out = [Sym("symbol"), lib_id] + [e for e in sym[2:]]
    return out


def unit_pins(lib_id):
    """{unit: [(number, name, type, x, y, angle, hidden)]}; unit 0 = common to all units."""
    sym = flatten(lib_id)
    units = {}
    for sub in findall(sym, "symbol"):
        bits = sub[1].rsplit("_", 2)
        unit = int(bits[-2])
        for p in findall(sub, "pin"):
            at = find(p, "at")
            hidden = any(isinstance(e, list) and e[0] == "hide" and e[1] == "yes" for e in p) or "hide" in p[1:]
            units.setdefault(unit, []).append((find(p, "number")[1], find(p, "name")[1], str(p[1]),
                                               float(at[1]), float(at[2]), float(at[3]), hidden))
    if 0 in units and len(units) > 1:
        common = units.pop(0)
        for u in units:
            units[u] = units[u] + common
    return units


def sym_graphic_bbox(lib_id):
    """Rough body bbox (lib coords) from rectangles/polylines/circles."""
    sym = flatten(lib_id)
    xs, ys = [], []
    for sub in findall(sym, "symbol"):
        for g in sub:
            if not isinstance(g, list):
                continue
            if g[0] == "rectangle":
                for k in ("start", "end"):
                    e = find(g, k)
                    xs.append(float(e[1])); ys.append(float(e[2]))
            elif g[0] == "polyline":
                pts = find(g, "pts")
                for xy in findall(pts, "xy"):
                    xs.append(float(xy[1])); ys.append(float(xy[2]))
            elif g[0] == "circle":
                c = find(g, "center"); r = float(find(g, "radius")[1])
                xs += [float(c[1]) - r, float(c[1]) + r]; ys += [float(c[2]) - r, float(c[2]) + r]
    if not xs:
        return (-1, -1, 1, 1)
    return (min(xs), min(ys), max(xs), max(ys))


def fp_exists(fp):
    lib, name = fp.split(":", 1)
    if lib == PROJECT:   # MainBoardNucleo fix pass: project footprints (RobotBoardV1.pretty, fp-lib-table)
        return os.path.exists(os.path.join(OUT, PROJECT + ".pretty", name + ".kicad_mod"))
    return os.path.exists(os.path.join(FPDIR, lib + ".pretty", name + ".kicad_mod"))


# ------------------------------------------------------------------ project symbols
def make_ic_symbol(name, value, desc, datasheet, fp, pins, width=15.24):
    """pins: list of (number, name, type, side) with side in L/R/T/B, placed in order."""
    sides = {"L": [], "R": [], "T": [], "B": []}
    for p in pins:
        sides[p[3]].append(p)
    rows = max(len(sides["L"]), len(sides["R"]), 1)
    h = (rows + 1) * 2.54
    top, bot = h / 2, -h / 2
    top = snap(top, 2.54); bot = -top
    body = [Sym("rectangle"), [Sym("start"), -width / 2, top], [Sym("end"), width / 2, bot],
            [Sym("stroke"), [Sym("width"), 0.254], [Sym("type"), Sym("default")]],
            [Sym("fill"), [Sym("type"), Sym("background")]]]
    pin_items = []

    def pin(num, nm, typ, x, y, ang):
        pin_items.append([Sym("pin"), Sym(typ), Sym("line"), [Sym("at"), x, y, ang], [Sym("length"), 2.54],
                          [Sym("name"), nm, [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]]]],
                          [Sym("number"), num, [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]]]]])
    for i, p in enumerate(sides["L"]):
        pin(p[0], p[1], p[2], -width / 2 - 2.54, top - 2.54 * (i + 1), 0)
    for i, p in enumerate(sides["R"]):
        pin(p[0], p[1], p[2], width / 2 + 2.54, top - 2.54 * (i + 1), 180)
    for i, p in enumerate(sides["T"]):
        pin(p[0], p[1], p[2], -2.54 * (len(sides["T"]) - 1) / 2 + 2.54 * i, top + 2.54, 270)
    for i, p in enumerate(sides["B"]):
        pin(p[0], p[1], p[2], -2.54 * (len(sides["B"]) - 1) / 2 + 2.54 * i, bot - 2.54, 90)

    def prop(k, v, x, y, hide=False):
        e = [Sym("property"), k, v, [Sym("at"), x, y, 0]]
        if hide:
            e.append([Sym("hide"), Sym("yes")])
        e.append([Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]]])
        return e
    return [Sym("symbol"), name, [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("yes")],
            [Sym("on_board"), Sym("yes")],
            prop("Reference", "U", 0, top + 1.27), prop("Value", value, 0, bot - 1.27),
            prop("Footprint", fp, 0, 0, True), prop("Datasheet", datasheet, 0, 0, True),
            prop("Description", desc, 0, 0, True),
            [Sym("symbol"), name + "_0_1", body], [Sym("symbol"), name + "_1_1"] + pin_items]


def write_project_library():
    """Project symbols: LMR36520ADDAR (copy of stock LMR36510ADDA, pin order confirmed Draft7), TCA4307 and
    (Draft7) DAC7574."""
    stock = flatten("Regulator_Switching:LMR36510ADDA")
    lmr = [Sym("symbol"), "LMR36520ADDAR"]
    for e in stock[2:]:
        if isinstance(e, list) and e[0] == "property":
            e = list(e)
            if e[1] == "Value":
                e[2] = "LMR36520ADDAR"
            elif e[1] == "Description":
                e[2] = ("65 V 2 A synchronous buck, HSOIC-8. Pin order copied from KiCad's LMR36510ADDA (same "
                        "family/package); Draft7: confirmed against the LMR36520 datasheet (1 PGND, 2 VIN, 3 EN, "
                        "4 PG, 5 FB, 6 VCC, 7 BOOT, 8 SW).")
            elif e[1] == "Datasheet":
                e[2] = "https://www.ti.com/lit/ds/symlink/lmr36520.pdf"
        elif isinstance(e, list) and e[0] == "symbol":
            e = [e[0], e[1].replace("LMR36510ADDA_", "LMR36520ADDAR_", 1)] + e[2:]
        lmr.append(e)
    tca = make_ic_symbol(
        "TCA4307", "TCA4307",
        "Hot-swap I2C buffer with stuck-bus recovery. Draft7: pinout confirmed against the TCA4307 datasheet "
        "(DGK: 1 EN, 2 SCLOUT, 3 SCLIN, 4 GND, 5 READY, 6 SDAIN, 7 SDAOUT, 8 VCC).",
        "https://www.ti.com/lit/ds/symlink/tca4307.pdf", "Package_SO:VSSOP-8_3x3mm_P0.65mm",
        [("1", "EN", "input", "L"), ("3", "SCLIN", "bidirectional", "L"), ("6", "SDAIN", "bidirectional", "L"),
         ("2", "SCLOUT", "bidirectional", "R"), ("7", "SDAOUT", "bidirectional", "R"),
         ("5", "READY", "open_collector", "R"), ("8", "VCC", "power_in", "T"), ("4", "GND", "power_in", "B")])
    dac = make_ic_symbol(
        "DAC7574", "DAC7574",
        "Quad 12-bit I2C DAC, power-on reset to zero scale, 2.7-5.5 V, MSOP-10. Pins from TI SLAS375 "
        "(1 VOUTA, 2 VOUTB, 3 GND, 4 VOUTC, 5 VOUTD, 6 SCL, 7 SDA, 8 VDD, 9 A0, 10 A1).",
        "https://www.ti.com/lit/ds/symlink/dac7574.pdf", "Package_SO:MSOP-10_3x3mm_P0.5mm",
        [("7", "SDA", "bidirectional", "L"), ("6", "SCL", "input", "L"), ("9", "A0", "input", "L"),
         ("10", "A1", "input", "L"), ("1", "VOUTA", "output", "R"), ("2", "VOUTB", "output", "R"),
         ("4", "VOUTC", "output", "R"), ("5", "VOUTD", "output", "R"), ("8", "VDD", "power_in", "T"),
         ("3", "GND", "power_in", "B")])
    # Draft11: V10P10 in TO-277A, copied from KiCad's Fuxinsemi_PDS760 (TO-277: 1, 2 anode, 3 cathode = tab),
    # which is the Vishay V10P10 pinout (datasheet p1)
    stock = flatten("Diode:Fuxinsemi_PDS760")
    v10 = [Sym("symbol"), "V10P10"]
    for e in stock[2:]:
        if isinstance(e, list) and e[0] == "property":
            e = list(e)
            if e[1] == "Value":
                e[2] = "V10P10"
            elif e[1] == "Footprint":
                e[2] = "Package_TO_SOT_SMD:TO-277A"
            elif e[1] == "Description":
                e[2] = ("10 A 100 V Schottky, TO-277A. Pins 1 and 2 anode, 3 (tab) cathode, per Vishay V10P10 p1. "
                        "Copied from KiCad's Fuxinsemi_PDS760 (same TO-277 pinout). Draft11.")
            elif e[1] == "Datasheet":
                e[2] = "https://www.vishay.com/docs/89006/v10p10.pdf"
            elif e[1] == "ki_fp_filters":
                e[2] = "*TO?277*"
        elif isinstance(e, list) and e[0] == "symbol":
            e = [e[0], e[1].replace("Fuxinsemi_PDS760_", "V10P10_", 1)] + e[2:]
        v10.append(e)
    # MainBoardNucleo fix pass: the 3-pad A/B mode link (one 0603 across 1-2 = A or 2-3 = B)
    ml3 = make_ic_symbol(
        "ModeLink3", "0R",
        "A/B mode link: one 0603 across pads 1-2 (A) or 2-3 (B), never both (shared 3-pad footprint). The Fit field "
        "says which; the footprint follows it (ModeLink_3Pad_0603_FitA / _FitB: same copper, paste and origin on the "
        "fitted position).", "", design.MODELINK_FP,
        [("1", "A", "passive", "L"), ("3", "B", "passive", "R"), ("2", "C", "passive", "B")], width=7.62)
    libtxt = dump([Sym("kicad_symbol_lib"), [Sym("version"), 20251024], [Sym("generator"), "robotboard_build"],
                   [Sym("generator_version"), "10.0"], lmr, tca, dac, v10, ml3]) + "\n"
    open(os.path.join(OUT, PROJECT + ".kicad_sym"), "w").write(libtxt)
    _libcache.pop(PROJECT, None)
    open(os.path.join(OUT, "sym-lib-table"), "w").write(
        '(sym_lib_table\n\t(version 7)\n\t(lib (name "%s") (type "KiCad") (uri "${KIPRJMOD}/%s.kicad_sym") '
        '(options "") (descr "Robot board V1 project symbols"))\n)\n' % (PROJECT, PROJECT))


# ------------------------------------------------------------------ geometry
def rot_vec(x, y, rot):
    """Rotate a schematic-space vector (y down) counter-clockwise on screen by rot degrees."""
    for _ in range((rot // 90) % 4):
        x, y = y, -x
    return x, y


def pin_geom(p, rot):
    """Pin connection point offset (schematic space) and outward unit vector."""
    _, _, _, px, py, ang, _ = p
    ox, oy = rot_vec(px, -py, rot)
    import math
    a = math.radians(ang)
    dx, dy = -round(math.cos(a)), round(math.sin(a))  # outward, schematic space (y down)
    dx, dy = rot_vec(dx, dy, rot)
    return ox, oy, dx, dy


TWO_PIN_VERTICAL = {"Device:R", "Device:C", "Device:C_Polarized", "Device:L", "Device:Fuse",
                    "Device:Polyfuse", "Device:FerriteBead"}


# ------------------------------------------------------------------ build
def font(size=FONT):
    return [Sym("font"), [Sym("size"), size, size]]


def effects(justify=None, hide=False, size=FONT):
    e = [Sym("effects"), font(size)]
    if justify:
        e.append([Sym("justify")] + [Sym(j) for j in justify])
    return e


def prop(name, value, x, y, ang=0, hide=False, justify=None, size=FONT):
    e = [Sym("property"), name, value, [Sym("at"), x, y, ang]]
    if hide:
        e.append([Sym("hide"), Sym("yes")])
    e.append(effects(justify, size=size))
    return e


def main():
    write_project_library()
    parts = design.PARTS
    errors = []

    # --- net -> sheets, and checks
    net_sheets = {}
    refs = {}
    for p in parts:
        key = (p["ref"])
        if key in refs:
            errors.append("duplicate ref %s" % key)
        refs[key] = p
        units = unit_pins(p["lib"])
        allpins = {q[0] for u in units.values() for q in u}
        missing = allpins - set(p["pins"])
        extra = set(p["pins"]) - allpins
        if missing:
            errors.append("%s (%s): pins without a net: %s" % (p["ref"], p["lib"], sorted(missing)))
        if extra:
            errors.append("%s (%s): unknown pins: %s" % (p["ref"], p["lib"], sorted(extra)))
        if not fp_exists(p["fp"]):
            errors.append("%s: footprint not in stock libs: %s" % (p["ref"], p["fp"]))
        for net in p["pins"].values():
            if net != "NC":
                net_sheets.setdefault(net, set()).add(p["sheet"])
    for sk, nets in design.PWR_FLAGS.items():
        for n in nets:
            net_sheets.setdefault(n, set()).add(sk)
    if errors:
        print("DESIGN ERRORS:\n  " + "\n  ".join(errors))
        sys.exit(1)

    root_uuid = uid("root")
    sheet_meta = []
    for i, (key, stem, title) in enumerate(design.SHEETS):
        sheet_meta.append(dict(key=key, stem=stem, title=title, uuid=uid("sheet", key),
                               file_uuid=uid("sheetfile", key), page=str(i + 2)))

    pwr_count = [0]
    for sm in sheet_meta:
        build_sheet(sm, [p for p in parts if p["sheet"] == sm["key"]], net_sheets, root_uuid, pwr_count)
    build_root(sheet_meta, root_uuid)
    write_project(sheet_meta, root_uuid)
    nets = sorted(net_sheets)
    print("Parts: %d (DNP %d), nets: %d, sheets: %d" % (len(parts), sum(p["dnp"] for p in parts), len(nets),
                                                        len(sheet_meta)))


def label_len(net, is_global):
    return len(net) * CHAR_W + (4.0 if is_global else 1.0)


def build_sheet(sm, parts, net_sheets, root_uuid, pwr_count):
    key = sm["key"]
    path = "/%s/%s" % (root_uuid, sm["uuid"])
    items = []
    lib_ids = []
    cells = []  # (w, h, draw_fn)

    def need(lib_id):
        if lib_id not in lib_ids:
            lib_ids.append(lib_id)

    # ---- build a cell per (part, unit)
    for p in parts:
        need(p["lib"])
        units = unit_pins(p["lib"])
        rot = 90 if p["lib"] in TWO_PIN_VERTICAL else 0
        gb = sym_graphic_bbox(p["lib"])
        for unit in sorted(units):
            pins = units[unit]
            geo = []
            xs, ys = [], []
            # body bbox in sch space
            c = [rot_vec(gb[0], -gb[1], rot), rot_vec(gb[2], -gb[3], rot)]
            bx0, bx1 = min(c[0][0], c[1][0]), max(c[0][0], c[1][0])
            by0, by1 = min(c[0][1], c[1][1]), max(c[0][1], c[1][1])
            xs += [bx0, bx1]; ys += [by0, by1]
            for q in pins:
                ox, oy, dx, dy = pin_geom(q, rot)
                net = p["pins"][q[0]]
                isg = net != "NC" and len(net_sheets.get(net, ())) > 1
                ll = 0 if net == "NC" else STUB + label_len(net, isg)
                ex, ey = ox + dx * ll, oy + dy * ll
                xs += [ox, ex]; ys += [oy, ey]
                if dx == 0:  # vertical label: some horizontal room for the text height
                    xs += [ox - 1.5, ox + 1.5]
                geo.append((q, ox, oy, dx, dy, net, isg))
            minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
            text_h = (9.0 if p.get("role") else 6.5) + (2.2 if p.get("fit") else 0)   # fix 2 (N2): a Fit line
            val_txt = p["value"] + (" (DNP)" if p["dnp"] else "")
            w = max(maxx - minx, len(val_txt) * 1.35, len(p["ref"]) * 1.35 + 2) + 6
            h = maxy - miny + text_h + 5
            cells.append(dict(w=w, h=h, part=p, unit=unit, rot=rot, geo=geo, minx=minx, miny=miny,
                              maxx=maxx, maxy=maxy, text_h=text_h, multi=len(units) > 1))
    # power flags as tiny cells
    for net in design.PWR_FLAGS.get(key, []):
        need("power:PWR_FLAG")
        cells.append(dict(w=label_len(net, True) + 12, h=16, pwr=net))

    # ---- choose paper and pack (shelf packing, in design order)
    notes = design.NOTES.get(key, [])
    head_h = 32 + 5.5 * len(notes)
    margin_l, margin_r, margin_b = 16, 16, 45  # leave the title block clear
    for paper, PW, PH in PAPERS:
        x, y, rowh = margin_l, head_h, 0
        placed = []
        ok = True
        for c in cells:
            if x + c["w"] > PW - margin_r and x > margin_l:
                x = margin_l; y += rowh; rowh = 0
            if c["w"] > PW - margin_l - margin_r:
                ok = False
                break
            placed.append((c, x, y))
            x += c["w"]; rowh = max(rowh, c["h"])
        if ok and y + rowh <= PH - margin_b:
            break
    sm["paper"] = paper
    frame_bottom = y + rowh

    # ---- emit
    for c, x0, y0 in placed:
        if "pwr" in c:
            net = c["pwr"]
            pwr_count[0] += 1
            ref = "#FLG%03d" % pwr_count[0]
            sx, sy = snap(x0 + 4), snap(y0 + 8)
            items.append([Sym("symbol"), [Sym("lib_id"), "power:PWR_FLAG"], [Sym("at"), sx, sy, 0],
                          [Sym("unit"), 1], [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("no")],
                          [Sym("on_board"), Sym("yes")], [Sym("dnp"), Sym("no")], [Sym("uuid"), uid(key, ref)],
                          prop("Reference", ref, sx, sy - 6, hide=True),
                          prop("Value", "PWR_FLAG", sx, sy - 3.5),
                          prop("Footprint", "", sx, sy, hide=True), prop("Datasheet", "", sx, sy, hide=True),
                          prop("Description", "", sx, sy, hide=True),
                          [Sym("pin"), "1", [Sym("uuid"), uid(key, ref, "pin")]],
                          [Sym("instances"), [Sym("project"), PROJECT,
                                              [Sym("path"), path, [Sym("reference"), ref], [Sym("unit"), 1]]]]])
            ex, ey = sx, snap(sy + STUB)
            items.append(wire(sx, sy, ex, ey, uid(key, ref, "w")))
            items.append(label(net, ex, ey, 1, 0, len(net_sheets.get(net, ())) > 1, uid(key, ref, "l")))
            continue
        p = c["part"]
        sx = snap(x0 + 3 - c["minx"])
        sy = snap(y0 + c["text_h"] - c["miny"])
        ref = p["ref"]
        val = p["value"] + (" (DNP)" if p["dnp"] else "")   # fix 2 (N2): the build mode is its own Fit field
        unit = c["unit"]
        tx = snap(sx + c["minx"] + 0.5)
        ty_top = sy + c["miny"]
        fa = c["rot"]  # field angles are stored relative to the symbol: undo its rotation
        # KiCad mirrors a field's justification on a symbol rotated by 90: ask for "right" to show it left-aligned
        fj = ["right"] if c["rot"] in (90, 270) else ["left"]
        props = [prop("Reference", ref, tx, ty_top - c["text_h"] + 1.8, fa, justify=fj),
                 prop("Value", val, tx, ty_top - c["text_h"] + 4.2, fa, justify=fj)]
        fy = ty_top - c["text_h"] + 6.4
        props.append(prop("Footprint", p["fp"], tx, fy, hide=True, justify=["left"]))
        props.append(prop("Datasheet", "", tx, fy, hide=True))
        props.append(prop("Description", "", tx, fy, hide=True))
        if p.get("role"):
            props.append(prop("Role", p["role"], tx, fy, fa, justify=fj, size=1.0))
        if p.get("fit"):
            props.append(prop("Fit", "%s (pads %s)" % (p["fit"], "1-2" if p["fit"] == "A" else "2-3"), tx, fy + 2.2, fa,
                              justify=fj, size=1.0))
        props.append(prop("LCSC", p["lcsc"], tx, fy, hide=True))
        if p.get("note"):
            props.append(prop("Notes", p["note"], tx, fy, hide=True))
        pin_entries = [[Sym("pin"), q[0][0], [Sym("uuid"), uid(key, ref, unit, "pin", q[0][0])]] for q in c["geo"]]
        items.append([Sym("symbol"), [Sym("lib_id"), p["lib"]], [Sym("at"), sx, sy, c["rot"]],
                      [Sym("unit"), unit], [Sym("exclude_from_sim"), Sym("no")],
                      [Sym("in_bom"), Sym("no") if p.get("nobom") else Sym("yes")],   # ChargerSoftware: solder jumpers
                      [Sym("on_board"), Sym("yes")], [Sym("dnp"), Sym("yes") if p["dnp"] else Sym("no")],
                      [Sym("uuid"), uid(key, ref, unit)]] + props + pin_entries +
                     [[Sym("instances"), [Sym("project"), PROJECT,
                                          [Sym("path"), path, [Sym("reference"), ref], [Sym("unit"), unit]]]]])
        seen_points = set()
        for (q, ox, oy, dx, dy, net, isg) in c["geo"]:
            px, py = snap(sx + ox), snap(sy + oy)
            if (px, py) in seen_points:  # stacked pins at one point (e.g. VOUT x2): one stub is enough
                continue
            seen_points.add((px, py))
            if net == "NC":
                items.append([Sym("no_connect"), [Sym("at"), px, py], [Sym("uuid"), uid(key, ref, unit, "nc", q[0])]])
                continue
            ex, ey = snap(px + dx * STUB), snap(py + dy * STUB)
            items.append(wire(px, py, ex, ey, uid(key, ref, unit, "w", q[0])))
            items.append(label(net, ex, ey, dx, dy, isg, uid(key, ref, unit, "l", q[0])))

    # ---- title, notes, frame
    PW, PH = dict((a, (b, c)) for a, b, c in PAPERS)[paper]
    items.append(text(sm["title"], margin_l, 22, 3.0, uid(key, "title"), bold=True))
    for i, n in enumerate(notes):
        items.append(text(n, margin_l, 29 + 5.5 * i, 2.0, uid(key, "note", i), bold=n.isupper() or "UNCONFIRMED" in n or n.startswith("ASSUMED")
                          or "PRECONDITION" in n or "BENCH ONLY" in n))
    items.append(rect(margin_l - 2, 14, PW - margin_r + 2, max(frame_bottom + 3, head_h + 10), uid(key, "frame")))

    lib_syms = [flatten(l) for l in lib_ids]
    sch = [Sym("kicad_sch"), [Sym("version"), 20250114], [Sym("generator"), "eeschema"],
           [Sym("generator_version"), "9.0"], [Sym("uuid"), sm["file_uuid"]], [Sym("paper"), paper],
           title_block(sm["title"]), [Sym("lib_symbols")] + lib_syms] + items
    open(os.path.join(OUT, sm["stem"] + ".kicad_sch"), "w").write(dump(sch) + "\n")


def wire(x1, y1, x2, y2, u):
    return [Sym("wire"), [Sym("pts"), [Sym("xy"), x1, y1], [Sym("xy"), x2, y2]],
            [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]], [Sym("uuid"), u]]


def label(net, x, y, dx, dy, is_global, u):
    if dx == 1:
        ang, just = 0, ["left", "bottom"]
    elif dx == -1:
        ang, just = 180, ["right", "bottom"]
    elif dy == -1:
        ang, just = 90, ["left", "bottom"]
    else:
        ang, just = 270, ["right", "bottom"]
    if is_global:
        gj = [just[0]]
        return [Sym("global_label"), net, [Sym("shape"), Sym("passive")], [Sym("at"), x, y, ang],
                [Sym("fields_autoplaced"), Sym("yes")], effects(gj), [Sym("uuid"), u],
                prop("Intersheetrefs", "${INTERSHEET_REFS}", x, y, ang, hide=True, justify=gj)]
    return [Sym("label"), net, [Sym("at"), x, y, ang], [Sym("fields_autoplaced"), Sym("yes")],
            effects(just), [Sym("uuid"), u]]


def text(s, x, y, size, u, bold=False):
    f = [Sym("font"), [Sym("size"), size, size]]
    if bold:
        f.append([Sym("bold"), Sym("yes")])
    return [Sym("text"), s, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), x, y, 0],
            [Sym("effects"), f, [Sym("justify"), Sym("left"), Sym("bottom")]], [Sym("uuid"), u]]


def rect(x1, y1, x2, y2, u):
    return [Sym("rectangle"), [Sym("start"), x1, y1], [Sym("end"), x2, y2],
            [Sym("stroke"), [Sym("width"), 0.3], [Sym("type"), Sym("dash")]],
            [Sym("fill"), [Sym("type"), Sym("none")]], [Sym("uuid"), u]]


def title_block(sheet_title):
    return [Sym("title_block"), [Sym("title"), TITLE], [Sym("date"), DATE], [Sym("rev"), REV],
            [Sym("company"), "ElectricalTeam"],
            [Sym("comment"), 1, sheet_title],
            [Sym("comment"), 2, "Pins: Firmware's 2026-12-23 plan; assumptions A1-A9 pending the Owner (README)."],
            [Sym("comment"), 3, "Generated by Hardware/V1/Scripts/build_schematic.py from Scripts/design.py"]]


def build_root(sheet_meta, root_uuid):
    items = []
    notes = design.NOTES["root"]
    items.append(text("Robot main board V1 \u2014 DRAFT, not for fab (rev " + REV + ", " + DATE + ")", 15, 14, 3.5,
                      uid("root", "t"), bold=True))
    for i, n in enumerate(notes):
        items.append(text(n, 15, 22 + 5.5 * i, 2.0, uid("root", "n", i), bold=True))
    y0 = 22 + 5.5 * len(notes) + 8
    w, h, gapx, gapy = 120, 14, 12, 12
    cols = 3
    for i, sm in enumerate(sheet_meta):
        x = 15 + (i % cols) * (w + gapx)
        y = y0 + (i // cols) * (h + gapy)
        items.append([Sym("sheet"), [Sym("at"), x, y], [Sym("size"), w, h],
                      [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("yes")], [Sym("on_board"), Sym("yes")],
                      [Sym("dnp"), Sym("no")], [Sym("fields_autoplaced"), Sym("yes")],
                      [Sym("stroke"), [Sym("width"), 0.1524], [Sym("type"), Sym("solid")]],
                      [Sym("fill"), [Sym("color"), 0, 0, 0, 0.0]], [Sym("uuid"), sm["uuid"]],
                      prop("Sheetname", sm["title"], x, y - 0.7, justify=["left", "bottom"]),
                      prop("Sheetfile", sm["stem"] + ".kicad_sch", x, y + h + 0.6, justify=["left", "top"]),
                      [Sym("instances"), [Sym("project"), PROJECT,
                                          [Sym("path"), "/" + root_uuid, [Sym("page"), sm["page"]]]]]])
    sch = [Sym("kicad_sch"), [Sym("version"), 20250114], [Sym("generator"), "eeschema"],
           [Sym("generator_version"), "9.0"], [Sym("uuid"), root_uuid], [Sym("paper"), "A3"],
           title_block("Root: block index and notes"), [Sym("lib_symbols")]] + items + \
          [[Sym("sheet_instances"), [Sym("path"), "/", [Sym("page"), "1"]]]]
    open(os.path.join(OUT, PROJECT + ".kicad_sch"), "w").write(dump(sch) + "\n")


def write_project(sheet_meta, root_uuid):
    pro = {
        "meta": {"filename": PROJECT + ".kicad_pro", "version": 3},
        "schematic": {"drawing": {"default_text_size": 50.0}, "legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[root_uuid, "Root"]] + [[sm["uuid"], sm["stem"]] for sm in sheet_meta],
        "text_variables": {},
    }
    # Layout stage 1: keep the board settings build_layout.py wrote (design rules, net classes)
    path = os.path.join(OUT, PROJECT + ".kicad_pro")
    if os.path.exists(path):
        old = json.load(open(path))
        for k, v in old.items():
            if k not in pro:
                pro[k] = v
    open(path, "w").write(json.dumps(pro, indent=2) + "\n")


if __name__ == "__main__":
    main()
