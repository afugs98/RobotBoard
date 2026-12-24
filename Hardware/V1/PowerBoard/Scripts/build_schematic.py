#!/usr/bin/env python3
"""Generate the Robot power board V1 DRAFT schematic from design.py (headless, no KiCad GUI).

Copied from Hardware/V1/Scripts/build_schematic.py (main board, Draft6) and adapted for the power board.
Writes into Hardware/V1/PowerBoard/:
  PowerBoardV1.kicad_pro, PowerBoardV1.kicad_sch (root), one <Block>.kicad_sch per block,
  PowerBoardV1.kicad_sym (project symbols), sym-lib-table.

Method: every symbol pin gets a short wire stub ending in a net label (local label if
the net lives on one sheet, global label otherwise); "NC" pins get a no-connect flag.
Library symbols are copied (flattened) from KiCad's stock libraries into each sheet.
Run with any Python 3 (KiCad's bundled one is fine):  python3 Hardware/V1/PowerBoard/Scripts/build_schematic.py
"""
import json
import os
import sys
import uuid as uuidlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import parse, dump, find, findall, Sym  # noqa: E402
import design  # noqa: E402

OUT = os.path.dirname(HERE)  # Hardware/V1/PowerBoard
PROJECT = "PowerBoardV1"
SYMDIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
FPDIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
TITLE = "Robot power board V1 \u2014 DRAFT, not for fab"
DATE = "2026-12-23"
REV = "Draft8"
GRID = 1.27
STUB = 2.54
FONT = 1.27
CHAR_W = 1.0  # approx. text width per character at 1.27 mm
PAPERS = [("A4", 297, 210), ("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)]
NS = uuidlib.UUID("6f1c2a3e-0000-4000-8000-506f77657231")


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
    base = OUT if lib == PROJECT else FPDIR   # project footprints live in PowerBoardV1.pretty (written first)
    return os.path.exists(os.path.join(base, lib + ".pretty", name + ".kicad_mod"))


# ------------------------------------------------------------------ project symbols
def make_ic_symbol(name, value, desc, datasheet, fp, pins, width=15.24, pitch=2.54):
    """pins: list of (number, name, type, side) with side in L/R/T/B, placed in order."""
    sides = {"L": [], "R": [], "T": [], "B": []}
    for p in pins:
        sides[p[3]].append(p)
    rows = max(len(sides["L"]), len(sides["R"]), 1)
    h = (rows + 1) * pitch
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
        pin(p[0], p[1], p[2], -width / 2 - 2.54, top - pitch * (i + 1), 0)
    for i, p in enumerate(sides["R"]):
        pin(p[0], p[1], p[2], width / 2 + 2.54, top - pitch * (i + 1), 180)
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
    """Project symbols: DRV8701E (not in KiCad's stock libraries), pins from TI SLVSCX5B p3-4."""
    drv = make_ic_symbol(
        "DRV8701E", "DRV8701ERGER",
        "Brushed DC full-bridge gate driver, PH/EN interface, VQFN-24 RGE. Pins per TI DRV8701 datasheet "
        "SLVSCX5B p3-4 (pin table). Exposed pad (25) = GND. Footprint land TO VERIFY against TI's RGE drawing.",
        "https://www.ti.com/lit/ds/symlink/drv8701.pdf",
        "Package_DFN_QFN:Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm",
        [("1", "VM", "power_in", "L"), ("2", "VCP", "power_out", "L"), ("3", "CPH", "passive", "L"),
         ("4", "CPL", "passive", "L"), ("6", "VREF", "input", "L"), ("12", "IDRIVE", "passive", "L"),
         ("13", "nSLEEP", "input", "L"), ("14", "EN", "input", "L"), ("15", "PH", "input", "L"),
         ("7", "AVDD", "power_out", "L"), ("8", "DVDD", "power_out", "L"),
         ("9", "nFAULT", "open_collector", "L"), ("10", "SNSOUT", "open_collector", "L"),
         ("11", "SO", "output", "L"),
         ("17", "GH1", "output", "R"), ("18", "SH1", "passive", "R"), ("19", "GL1", "output", "R"),
         ("24", "GH2", "output", "R"), ("23", "SH2", "passive", "R"), ("22", "GL2", "output", "R"),
         ("21", "SP", "input", "R"), ("20", "SN", "input", "R"),
         ("5", "GND", "power_in", "B"), ("16", "GND", "power_in", "B"), ("25", "PAD", "power_in", "B")],
        width=20.32, pitch=5.08)
    libtxt = dump([Sym("kicad_symbol_lib"), [Sym("version"), 20251024], [Sym("generator"), "robotboard_build"],
                   [Sym("generator_version"), "10.0"], drv]) + "\n"
    open(os.path.join(OUT, PROJECT + ".kicad_sym"), "w").write(libtxt)
    _libcache.pop(PROJECT, None)
    open(os.path.join(OUT, "sym-lib-table"), "w").write(
        '(sym_lib_table\n\t(version 7)\n\t(lib (name "%s") (type "KiCad") (uri "${KIPRJMOD}/%s.kicad_sym") '
        '(options "") (descr "Robot power board V1 project symbols"))\n)\n' % (PROJECT, PROJECT))
    write_project_footprints()


KICAD_FP = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
VP_NAME = "CP_HybridG16_VibrationProof"  # D5: not "Panasonic": the V2 rules match *SON* case-insensitively


BOLT = {  # D5 LEAD CHANGE (JLCPCB fit): name -> (bolt, finished hole, pad dia, stitching-via ring radius, via count)
    # Holes: ISO 273 clearance, M5 5.3 mm (drilled), M6 6.4 mm: a ROUTED plated hole, since JLCPCB drills only to
    # 6.3 mm (lead, 2026-12-23: keep the standard 6.4 mm; JLCPCB routes plated holes that size as normal).
    # Plating is 18 um average (JlcpcbCapabilities-2026-12-23.md 1.4, CAP): the barrel is NOT the current path; both
    # clamped faces are, with the stitching vias to the inner layers and solid (no-relief) connections.
    # Pads: 12 / 14 mm on every copper layer, over an M5/M6 ring lug and a Nord-Lock washer (NL5 9.1 mm, NL6 10.8 mm OD,
    # estimate from Nord-Lock's size range; not downloaded). Vias: 0.4 mm drill, 0.95 mm pad (PTH ring 0.275 mm, over
    # JLCPCB's 0.254 mm 2 oz minimum), carrying current to the inner layers.
    # Draft6 (checker N2): the stitching rings sit just outside the Nord-Lock washers (NL5 r 4.55, NL6 r 5.4), so no
    # via is under the clamped hardware: M5 r 5.1 (was 4.4), M6 r 6.0 (was 5.3). Via pad edge 5.575 / 6.475 mm, inside
    # the 6 / 7 mm pad radius.
    "BoltTerminal_M5_Plated": ("M5", 5.3, 12.0, 5.1, 12),
    "BoltTerminal_M6_Plated": ("M6", 6.4, 14.0, 6.0, 16),
}


def bolt_terminals():
    import math
    out = {}
    for name, (bolt, hole, pad, rv, nv) in BOLT.items():
        r = pad / 2
        t = ['(footprint "%s"' % name, '\t(version 20260206)', '\t(generator "build_schematic.py")', '\t(layer "F.Cu")',
             '\t(descr "Bolt-through plated terminal, %s: %.1f mm plated hole, %.0f mm pad on every copper layer, %d stitching '
             'vias. LEAD CHANGE (JLCPCB fit), Draft5; rings Draft6. Generated by build_schematic.py")' % (bolt, hole, pad, nv),
             '\t(tags "bolt terminal %s")' % bolt]
        for prop, val, y, layer in (("Reference", "REF**", -r - 1.2, "F.SilkS"), ("Value", name, r + 1.2, "F.Fab")):
            t.append('\t(property "%s" "%s"\n\t\t(at 0 %.2f 0)\n\t\t(layer "%s")\n\t\t(effects\n\t\t\t(font\n'
                     '\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)' % (prop, val, y, layer))
        t.append('\t(attr through_hole exclude_from_pos_files)')
        t.append('\t(duplicate_pad_numbers_are_jumpers no)')
        for rad, width, layer in ((r + 0.25, 0.05, "F.CrtYd"), (r + 0.25, 0.05, "B.CrtYd"), (r + 0.3, 0.15, "F.SilkS"),
                                  (r, 0.1, "F.Fab")):
            t.append('\t(fp_circle\n\t\t(center 0 0)\n\t\t(end %.3f 0)\n\t\t(stroke\n\t\t\t(width %.2f)\n'
                     '\t\t\t(type solid)\n\t\t)\n\t\t(fill no)\n\t\t(layer "%s")\n\t)' % (rad, width, layer))
        pads = [(0.0, 0.0, pad, hole)]
        for k in range(nv):
            a = 2 * math.pi * (k + 0.5) / nv
            pads.append((rv * math.cos(a), rv * math.sin(a), 0.95, 0.4))
        for (x, y, size, drill) in pads:
            t.append('\t(pad "1" thru_hole circle\n\t\t(at %.4f %.4f)\n\t\t(size %.3f %.3f)\n\t\t(drill %.3f)\n'
                     '\t\t(layers "*.Cu" "*.Mask")\n\t\t(remove_unused_layers no)\n\t\t(zone_connect 2)\n\t)'
                     % (x, y, size, size, drill))
        t.append(')')
        out[name] = "\n".join(t) + "\n"
    return out


DUAL_SON = "SON5x6_DualLand_NTMFS5C628NL_CSD18540Q5B"


def dual_son_land():
    """Draft6 (ASSUMED H2b): one 5 x 6 mm power-SON land that takes either high-side part. It is the UNION of
      onsemi NTMFS5C628NL, SO-8FL CASE 488AA, "Recommended soldering footprint" (98AON14036D, datasheet p6; the same
        geometry as KiCad's ONSemi_SO-8FL_488AA): pins 1.00 x 0.75 at 1.27 pitch, drain pad with two corner tabs and
        a 5.55 mm strip on the pin side;
      TI CSD18540Q5B, SLPS488B p9 section 7.2 "Recommended PCB Pattern": pins 1.372 x 0.710, 1.100 gap to a
        4.440 x 4.520 drain with four 0.590 mm fingers (pins 5-8).
    Pins 1-3 source, 4 gate, drain = pad 5 (several overlapping pads, one number), pins at -x like KiCad's TDSON.
    Pins: x -3.456..-2.084 (TI's length covers onsemi's -3.247..-2.247), 0.75 high (onsemi's; TI 0.71). Drain: TI's
    body extended to onsemi's +-2.28 and its pin-side strip (+-2.775), TI's fingers and onsemi's corner tabs. The
    pin-to-drain gap stays TI's 1.100 mm. Paste = copper here: the drain's stencil windows are a stage-2 item (both
    makers give a windowed stencil: TI p9 7.3)."""
    pads = [("%d" % (k + 1), -2.770, y, 1.372, 0.75) for k, y in enumerate((-1.905, -0.635, 0.635, 1.905))]
    def rect(x0, y0, x1, y1):
        return ("5", (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)
    pads.append(rect(-0.984, -2.28, 2.866, 2.28))           # body: TI -0.984..2.866 x +-2.26, onsemi +-2.28
    pads.append(rect(-0.984, -2.775, 0.0475, 2.775))        # onsemi pin-side strip
    for y in (-1.905, -0.635, 0.635, 1.905):                # TI fingers (pins 5-8)
        pads.append(rect(2.866, y - 0.355, 3.456, y + 0.355))
    for s in (-1, 1):                                       # onsemi corner tabs
        y0, y1 = sorted((s * 1.53, s * 2.28))
        pads.append(rect(2.866, y0, 3.2475, y1))
    t = ['(footprint "%s"' % DUAL_SON, '\t(version 20260206)', '\t(generator "build_schematic.py")', '\t(layer "F.Cu")',
         '\t(descr "5x6 mm power SON dual land: onsemi SO-8FL 488AA (NTMFS5C628NL p6) UNION TI Q5B (CSD18540Q5B '
         'SLPS488B p9). Draft6, ASSUMED H2b. Generated by build_schematic.py")', '\t(tags "SON 5x6 SO-8FL Q5B dual")']
    for prop, val, y, layer in (("Reference", "REF**", -3.6, "F.SilkS"), ("Value", DUAL_SON, 3.6, "F.Fab")):
        t.append('\t(property "%s" "%s"\n\t\t(at 0 %.2f 0)\n\t\t(layer "%s")\n\t\t(effects\n\t\t\t(font\n'
                 '\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)' % (prop, val, y, layer))
    t.append('\t(attr smd)')
    t.append('\t(duplicate_pad_numbers_are_jumpers no)')
    def line(x0, y0, x1, y1, w, layer):
        return ('\t(fp_line\n\t\t(start %.3f %.3f)\n\t\t(end %.3f %.3f)\n\t\t(stroke\n\t\t\t(width %.2f)\n'
                '\t\t\t(type solid)\n\t\t)\n\t\t(layer "%s")\n\t)' % (x0, y0, x1, y1, w, layer))
    def box(x0, y0, x1, y1, w, layer):
        return [line(x0, y0, x1, y0, w, layer), line(x1, y0, x1, y1, w, layer), line(x1, y1, x0, y1, w, layer),
                line(x0, y1, x0, y0, w, layer)]
    t += box(-3.75, -3.05, 3.75, 3.05, 0.05, "F.CrtYd")
    t += box(-3.075, -2.575, 3.075, 2.575, 0.1, "F.Fab")     # body: onsemi 6.15 x 5.15 nom (98AON14036D)
    t.append(line(-2.0, -3.0, 3.0, -3.0, 0.12, "F.SilkS"))
    t.append(line(-2.0, 3.0, 3.0, 3.0, 0.12, "F.SilkS"))
    t.append(line(-3.6, -2.95, -2.6, -2.95, 0.12, "F.SilkS"))  # pin 1 side
    for (num, x, y, w, h) in pads:
        t.append('\t(pad "%s" smd rect\n\t\t(at %.4f %.4f)\n\t\t(size %.4f %.4f)\n'
                 '\t\t(layers "F.Cu" "F.Paste" "F.Mask")\n\t)' % (num, x, y, w, h))
    t.append(')')
    return "\n".join(t) + "\n"


def write_project_footprints():
    """The vibration-proof hybrid's own land (LEAD CHANGE, Draft3; supportive-terminal pads drawn in Draft4).
    Land: Panasonic "Conductive Polymer Hybrid Aluminum Electrolytic Capacitors, Recommended land pattern
    dimensions" (Hybrid_landP_e.pdf, p1), vibration-proof products, size code G: a 3.9 (gap between the lands),
    b 4.4 (land length), c 4.7 (width across the supportive-terminal arms), d 1.3 (arm length), e 1.2 (inner stub),
    f 1.9 (outer stub), g 1.1 (arm overhang each side), h 2.5 (main strip width). f + d + e = b and h + 2g = c.
    Each terminal's land is one cross: the supportive terminals share the main terminal's land (Panasonic draws
    one land per terminal). Drawn as two overlapping pads with the same number: the strip b x h and the bar d x c.
    TO CONFIRM with Panasonic: the sheet names size code G, not G12/G16. The ZS sheet (p1) gives G16 the same 10.3 mm
    base, 3.2 x 1.2 mm main terminals and 4.6 mm pitch; reading its drawing, the supportive terminals sit about
    3.45-4.8 mm from the centre (S 6.9 inner to inner, R 0.70, T 1.3; estimate), against this bar's 3.15-4.45 mm.
    Pad 1 (+) at -x as KiCad's CP_Elec. Outline, silk and courtyard copied from KiCad's CP_Elec_10x14.3 (the pads
    stay inside its courtyard: strip to 6.35 mm at +-1.25 mm, courtyard lobe to 6.65 mm at +-1.5 mm)."""
    a, b, c, d, e, f, h = 3.9, 4.4, 4.7, 1.3, 1.2, 1.9, 2.5
    assert abs(f + d + e - b) < 1e-9 and abs(h + 2 * 1.1 - c) < 1e-9
    src = open(os.path.join(KICAD_FP, "Capacitor_SMD.pretty", "CP_Elec_10x14.3.kicad_mod")).read()
    src = src.replace('(footprint "CP_Elec_10x14.3"', '(footprint "%s"' % VP_NAME, 1)
    src = src.replace('(property "Value" "CP_Elec_10x14.3"', '(property "Value" "%s"' % VP_NAME, 1)
    src = src.replace('(descr "SMD capacitor, aluminum electrolytic, Vishay 1014, 10.0x14.3mm, '
                      'http://www.vishay.com/docs/28395/150crz.pdf")',
                      '(descr "Panasonic conductive-polymer hybrid, vibration-proof, G16 (D10 x L16.8, base 10.3 mm; '
                      'EEHZS1H221V). Land per Panasonic Hybrid_landP_e.pdf p1, vibration-proof, size G (G vs G16 TO '
                      'CONFIRM with Panasonic). Generated by build_schematic.py")', 1)

    def pads(num, sign):
        x_strip = sign * (a / 2 + b / 2)
        x_bar = sign * (a / 2 + e + d / 2)
        out = ""
        for (x, sx, sy) in ((x_strip, b, h), (x_bar, d, c)):
            out += ('\t(pad "%s" smd rect\n\t\t(at %.3f 0)\n\t\t(size %.3f %.3f)\n'
                    '\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n\t)\n' % (num, x, sx, sy))
        return out
    k1 = src.index('\t(pad "1"')
    k2 = src.index('\t)\n', src.index('\t(pad "2"')) + 3
    assert src[k1:k2].count("(pad ") == 2
    src = src[:k1] + pads("1", -1) + pads("2", 1) + src[k2:]
    d = os.path.join(OUT, PROJECT + ".pretty")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, VP_NAME + ".kicad_mod"), "w").write(src)
    # D5: TI's DGN0008B land (TPS7A4001 SBVS162B p22, "LAND PATTERN EXAMPLE": 8X 1.4 x 0.45 mm at 0.65 mm pitch,
    # rows 4.4 mm apart). KiCad's 0.5 mm pins leave 0.15 mm, under JLCPCB's 0.16 mm for 2 oz outer copper.
    dg = open(os.path.join(KICAD_FP, "Package_SO.pretty",
                           "Texas_DGN0008B_VSSOP-8-1EP_3x3mm_P0.65mm_EP2x3mm_Mask1.88x1.98mm.kicad_mod")).read()
    dg = dg.replace('(footprint "Texas_DGN0008B_VSSOP-8-1EP_3x3mm_P0.65mm_EP2x3mm_Mask1.88x1.98mm"',
                    '(footprint "TI_DGN0008B_Land"', 1)
    n_pins = dg.count("(size 1.45 0.5)")
    assert n_pins == 8, n_pins
    dg = dg.replace("(size 1.45 0.5)", "(size 1.4 0.45)")
    open(os.path.join(d, "TI_DGN0008B_Land.kicad_mod"), "w").write(dg)
    # Draft6 (AT_LIMIT_N): TI's DCU0008A land for the SN74LVC1G123 (SCES586E p27, "LAND PATTERN EXAMPLE": 8X 0.85 x
    # 0.3 mm at 0.5 mm pitch, rows 3.1 mm apart). KiCad's VSSOP-8_2.3x2mm 0.35 mm pads leave 0.15 mm, under JLCPCB's
    # 0.16 mm for 2 oz; TI's 0.3 mm pads leave 0.20 mm.
    du = open(os.path.join(KICAD_FP, "Package_SO.pretty", "VSSOP-8_2.3x2mm_P0.5mm.kicad_mod")).read()
    du = du.replace('(footprint "VSSOP-8_2.3x2mm_P0.5mm"', '(footprint "TI_DCU0008A_Land"', 1)
    assert du.count("(size 1.25 0.35)") == 8
    du = du.replace("(size 1.25 0.35)", "(size 0.85 0.3)")
    du = du.replace("(at -1.4 ", "(at -1.55 ").replace("(at 1.4 ", "(at 1.55 ")
    assert du.count("(at -1.55 ") == 4 and du.count("(at 1.55 ") == 4, (du.count("(at -1.55 "), du.count("(at 1.55 "))
    open(os.path.join(d, "TI_DCU0008A_Land.kicad_mod"), "w").write(du)
    # D5: Micro-Fit 2x12 with 1.6 mm pads: KiCad's 1.5 mm pad on the 1.02 mm hole leaves a 0.24 mm ring, under
    # JLCPCB's 0.254 mm PTH ring for 2 oz outer copper (rules file). Hole, pitch and pegs unchanged (estimate:
    # no Molex 43045 drawing in our datasheet set; TO CONFIRM against it).
    mf = open(os.path.join(KICAD_FP, "Connector_Molex.pretty",
                           "Molex_Micro-Fit_3.0_43045-2412_2x12_P3.00mm_Vertical.kicad_mod")).read()
    mf = mf.replace('(footprint "Molex_Micro-Fit_3.0_43045-2412_2x12_P3.00mm_Vertical"',
                    '(footprint "MicroFit3_43045-2412_2x12_JLC2oz"', 1)
    assert mf.count("(size 1.5 1.5)") == 24
    mf = mf.replace("(size 1.5 1.5)", "(size 1.6 1.6)")
    open(os.path.join(d, "MicroFit3_43045-2412_2x12_JLC2oz.kicad_mod"), "w").write(mf)
    for name, txt in bolt_terminals().items():
        open(os.path.join(d, name + ".kicad_mod"), "w").write(txt)
    open(os.path.join(d, DUAL_SON + ".kicad_mod"), "w").write(dual_son_land())
    open(os.path.join(OUT, "fp-lib-table"), "w").write(
        '(fp_lib_table\n\t(version 7)\n\t(lib (name "%s") (type "KiCad") (uri "${KIPRJMOD}/%s.pretty") '
        '(options "") (descr "Robot power board V1 project footprints"))\n)\n' % (PROJECT, PROJECT))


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
        units = unit_pins(p["lib"]) or {1: []}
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
        units = unit_pins(p["lib"]) or {1: []}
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
            text_h = 9.0 if p.get("role") else 6.5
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
        val = p["value"] + (" (DNP)" if p["dnp"] else "")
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
        props.append(prop("LCSC", p["lcsc"], tx, fy, hide=True))
        if p.get("note"):
            props.append(prop("Notes", p["note"], tx, fy, hide=True))
        pin_entries = [[Sym("pin"), q[0][0], [Sym("uuid"), uid(key, ref, unit, "pin", q[0][0])]] for q in c["geo"]]
        items.append([Sym("symbol"), [Sym("lib_id"), p["lib"]], [Sym("at"), sx, sy, c["rot"]],
                      [Sym("unit"), unit], [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("yes")],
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
        items.append(text(n, margin_l, 29 + 5.5 * i, 2.0, uid(key, "note", i), bold=n.isupper() or "ASSUMED" in n
                          or "TO DECIDE" in n or "BUILDER CHANGE" in n))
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
            [Sym("comment"), 2, "ASSUMED A1-A3 (N1, H1, H2b open); A5 DECIDED (Owner, 2026-12-23). Port = Draft 7 table, pin 24 REF_SENSE."],
            [Sym("comment"), 3, "Generated by Hardware/V1/PowerBoard/Scripts/build_schematic.py from Scripts/design.py"]]


def build_root(sheet_meta, root_uuid):
    items = []
    notes = design.NOTES["root"]
    items.append(text("Robot power board V1 \u2014 DRAFT, not for fab (rev " + REV + ", " + DATE + ")", 15, 14, 3.5,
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
    open(os.path.join(OUT, PROJECT + ".kicad_pro"), "w").write(json.dumps(pro, indent=2) + "\n")


if __name__ == "__main__":
    main()
