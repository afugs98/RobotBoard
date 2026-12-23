#!/usr/bin/env python3
"""Check the power board's KiCad netlist export (kicadsexpr) against design.py and the drive-port rules.

Usage: python3 Hardware/V1/PowerBoard/Scripts/check_netlist.py <netlist.net>

Checks (exit 0 only if all pass):
  A. every pin in design.py is on the net the design says (or unconnected for NC);
  B. J_PORT matches the drive-port table, pin by pin (GND rows on GND, BOARD_PRESENT_N tied to GND). Draft6: read
     from the power board's copy, Hardware/V1/PowerBoard/DrivePortTable.md (pin 22 = AT_LIMIT_N, lead + Firmware),
     and every row compared with the main spec's table (Hardware/V1/DesignSpec-V1-Draft.md, "Draft 7 changes"):
     differences are printed as NOTES for the main board, not failures;
  C. every port input (Dir "out" in the table) lands on exactly one series resistor, with a pull-down resistor
     to GND (chip side; port side allowed for the analog VREF), and reaches the right DRV8701 pin;
  D. every DRV8701 nSLEEP, EN and PH pin has a pull-down resistor to GND (10k for nSLEEP and EN);
  E. every open-drain port output (NFAULT_N, SHORT_N, REGEN_N) connects only to open-drain output pins of
     parts whose Ioff is SPECIFIED in their datasheet (Draft4, lead: the SN74LVC1G07 only; the TLV7021's was only
     inferred), with no pull-up on this board; every analog port output connects only through one
     series resistor of at least 4.7k, and its source impedance (series R plus the resistors behind it; an NTC is not counted, so this is the
     cold-NTC maximum) is 9-20k
     (Draft2, checker S7: a powered power board can't push more than ~0.2 mA into a parked main board's ADC);
  G. (Draft6, lead) every numbered footprint pad is on a real net, unless pinmap_audit.NC_OK lists it with a reason;
     and every symbol pin has a pad in its footprint (footprints read from the project library and KiCad's own);
  H. (Draft6, lead) each audited part's symbol-to-pad map matches pinmap_audit.PARTS (the README's "Pin-map audit"
     table): the symbol's pin names by number, and where the footprint puts each numbered pad, against the
     datasheet's pinout (page cited there). Option --fp-dir=DIR replaces the project footprint folder (mutation tests).
  F. (Draft2) the bus-shunt Kelvin taps are averaged: BSNS_P sees three equal resistors from GND, BSNS_N three from
     BUS_NEG, and nothing else but the INA240; REF_SENSE (port pin 24) comes from a divider of two equal resistors
     across the INA240's own supply (3V3_PB to GND).
     Draft4: each of the six averaging resistors reaches its rail only through its own net tie (checker R1), and
     REF_SENSE's source impedance equals REGEN_I's within 0.1 %, built from 0.1 % resistors (lead).
Adapted from Hardware/V1/Scripts/check_netlist.py (main board).
"""
import os
import re
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import parse, find, findall  # noqa: E402
import design  # noqa: E402

SPEC = os.path.join(HERE, "..", "DrivePortTable.md")              # Draft6: the power board's copy
MAIN_SPEC = os.path.join(HERE, "..", "..", "DesignSpec-V1-Draft.md")
# Parts whose Ioff is SPECIFIED: SN74LVC1G07 (p1 features, p6 Ioff +-10 uA at VCC = 0). Draft4 (lead): the TLV7021
# is no longer accepted here; its Ioff was only inferred (SLVSDM5F p5 abs max, sect. 7.4).
IOFF_SPEC = ("SN74LVC1G07", "SN74LVC1G06")   # Draft6: the 1G06 (inverting twin), Ioff SCES295AB p6

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OPTS = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
FP_PROJECT = OPTS.get("fp-dir", os.path.join(HERE, "..", "PowerBoardV1.pretty"))
FP_KICAD = os.environ.get("KICAD_FOOTPRINTS", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
root = parse(open(ARGS[0]).read())[0]
got = {}        # (ref, pin) -> net
pintype = {}    # (ref, pin) -> type
nets = {}       # net -> [(ref, pin)]
for net in findall(find(root, "nets"), "net"):
    name = find(net, "name")[1].lstrip("/").split("/")[-1]
    for node in findall(net, "node"):
        key = (find(node, "ref")[1], find(node, "pin")[1])
        got[key] = name
        pt = find(node, "pintype")
        pintype[key] = pt[1] if pt else ""
        nets.setdefault(name, []).append(key)
parts = {p["ref"]: p for p in design.PARTS}
bad = []


def fail(msg):
    bad.append(msg)
    print("FAIL " + msg)


# ---------------------------------------------------------------- A. design vs netlist
for p in design.PARTS:
    for pin, net in p["pins"].items():
        g = got.get((p["ref"], pin))
        if net == "NC":
            if g and not g.startswith("unconnected-") and not g.startswith("Net-("):
                fail("A: NC pin on a net: %s.%s -> %s" % (p["ref"], pin, g))
            continue
        if g != net:
            fail("A: %s.%s: design %s, netlist %s" % (p["ref"], pin, net, g))
print("A. design vs netlist: %d parts checked" % len(design.PARTS))

# ---------------------------------------------------------------- B. port table from the main spec
def read_port_table(path):
    txt = open(path).read()
    if "## Draft 7 changes" in txt:
        txt = txt[txt.index("## Draft 7 changes"):]
    sec = txt[txt.index("**Drive-port pinout"):]
    tab = {}
    for line in sec.splitlines()[1:]:
        m = re.match(r"\|\s*(\d+)\s*\|\s*([A-Z0-9_]+)[^|]*\|\s*(out|in)?\s*\|", line)
        if m:
            tab[m.group(1)] = (m.group(2), m.group(3) or "")
        elif tab and not line.startswith("|"):
            break
    return tab


table = read_port_table(SPEC)
if len(table) != 24:
    fail("B: read %d rows from the drive-port table, expected 24" % len(table))
main_table = read_port_table(MAIN_SPEC)
for pin in sorted(table, key=int):
    if main_table.get(pin) != table[pin]:
        print("B. NOTE pin %s: power board %s, main spec %s (main spec to update)" % (pin, table[pin], main_table.get(pin)))
port = next(p["ref"] for p in design.PARTS if p["role"] == "J_PORT")
for pin, (net, d) in sorted(table.items(), key=lambda t: int(t[0])):
    g = got.get((port, pin))
    if net == "MDDS_TX":
        if g and not g.startswith("unconnected-"):
            fail("B: pin %s MDDS_TX must be NC, is on %s" % (pin, g))
        continue
    want = "GND" if net in ("GND", "BOARD_PRESENT_N") else net
    if g != want:
        fail("B: pin %s (%s): expected net %s, netlist %s" % (pin, net, want, g))
print("B. port table: %d pins from %s" % (len(table), os.path.relpath(SPEC, HERE)))


def ohms(v):
    m = re.match(r"([0-9.]+)\s*([kRmM]?)", v)
    if not m:
        return None
    x, u = float(m.group(1)), m.group(2)
    return x * {"k": 1e3, "M": 1e6, "R": 1.0, "": 1.0, "m": 1e-3}[u]


def other(ref, pin):
    """Net on the other pin of a 2-pin part."""
    o = "2" if pin == "1" else "1"
    return got.get((ref, o))


def is_r(ref):
    return parts.get(ref, {}).get("lib") == "Device:R"


def pulldowns(net):
    return [r for (r, pn) in nets.get(net, []) if is_r(r) and other(r, pn) == "GND"]


def drv_pins(net):
    return [(r, pn) for (r, pn) in nets.get(net, []) if parts.get(r, {}).get("lib") == "PowerBoardV1:DRV8701E"]


# ---------------------------------------------------------------- C. port inputs
target = {"PWM": "14", "DIR": "15", "DRV_SLEEP_EN": "13", "VREF": "6"}
for pin, (net, d) in table.items():
    if d != "out" or net == "MDDS_TX":
        continue
    nodes = [k for k in nets.get(net, []) if k[0] != port]
    series = [(r, pn) for (r, pn) in nodes if is_r(r) and other(r, pn) != "GND"]
    pd_port = [(r, pn) for (r, pn) in nodes if is_r(r) and other(r, pn) == "GND"]
    others = [k for k in nodes if k not in series and k not in pd_port]
    if len(series) != 1:
        fail("C: %s: %d series resistors (need exactly 1): %s" % (net, len(series), series))
        continue
    if others:
        fail("C: %s: port line touches more than its series R: %s" % (net, others))
    r, pn = series[0]
    chip = other(r, pn)
    pd_chip = pulldowns(chip)
    kind = "VREF" if net.startswith("VREF") else ("PWM" if net.startswith("PWM") else
                                                  ("DIR" if net.startswith("DIR") else net))
    if kind == "VREF":
        if not (pd_chip or pd_port):
            fail("C: %s: no pull-down" % net)
    elif not pd_chip:
        fail("C: %s: no pull-down on the chip side (%s)" % (net, chip))
    want_pin = target[kind]
    dp = [k for k in drv_pins(chip) if k[1] == want_pin]
    expect = 2 if kind == "DRV_SLEEP_EN" else 1
    if len(dp) != expect:
        fail("C: %s: reaches %d DRV8701 pin-%s inputs, expected %d" % (net, len(dp), want_pin, expect))
    print("C. %-13s series %s %-5s -> %-11s pull-down %s -> DRV pin %s x%d" % (
        net, r, parts[r]["value"], chip, ",".join("%s %s" % (x, parts[x]["value"]) for x in (pd_chip or
                                                    [q[0] for q in pd_port])), want_pin, len(dp)))

# ---------------------------------------------------------------- D. every DRV control input pulled down
for p in design.PARTS:
    if p["lib"] != "PowerBoardV1:DRV8701E":
        continue
    for pin, label in (("13", "nSLEEP"), ("14", "EN"), ("15", "PH")):
        net = got.get((p["ref"], pin))
        pds = pulldowns(net)
        if not pds:
            fail("D: %s %s (%s) has no pull-down" % (p["ref"], label, net))
        elif label in ("nSLEEP", "EN") and not any(parts[x]["value"].startswith("10k") for x in pds):
            fail("D: %s %s pull-down is not 10k: %s" % (p["ref"], label, pds))
print("D. DRV8701 nSLEEP/EN/PH pull-downs checked")

# ---------------------------------------------------------------- E. port outputs
src_ohms = {}   # analog port net -> (source ohms, [resistors that set it])
for pin, (net, d) in table.items():
    if d != "in" or net == "BOARD_PRESENT_N":
        continue
    nodes = [k for k in nets.get(net, []) if k[0] != port]
    if net.endswith("_N"):
        for (r, pn) in nodes:
            v = parts[r]["value"]
            if pintype.get((r, pn)) != "open_collector":
                fail("E: %s: %s.%s (%s) is not an open-drain output pin (%s)" % (net, r, pn, v, pintype.get((r, pn))))
            elif not any(v.startswith(x) for x in IOFF_SPEC):
                fail("E: %s: %s (%s) has no specified Ioff (allowed: %s)" % (net, r, v, ", ".join(IOFF_SPEC)))
        if not nodes:
            fail("E: %s: nothing drives it" % net)
        print("E. %-9s open-drain only: %s" % (net, ", ".join("%s.%s %s" % (r, pn, parts[r]["value"])
                                                               for r, pn in nodes)))
    else:
        if len(nodes) != 1 or not is_r(nodes[0][0]):
            fail("E: analog %s must connect through exactly one series R, has %s" % (net, nodes))
        else:
            r = nodes[0][0]
            src = other(r, nodes[0][1])
            rs = ohms(parts[r]["value"])
            # resistors from the source node to rails form a divider: add their parallel value (Thevenin)
            div = [ohms(parts[x]["value"]) for (x, pn) in nets.get(src, []) if x != r and is_r(x)
                   and other(x, pn) in ("GND", "3V3_PB")]
            th = rs + (1 / sum(1 / d for d in div) if div else 0)
            src_ohms[net] = (th, [r] + [x for (x, pn) in nets.get(src, []) if x != r and is_r(x)
                                       and other(x, pn) in ("GND", "3V3_PB")])
            if rs < 4.7e3 or not (9e3 <= th <= 20e3):
                fail("E: analog %s: series %s, source about %.1fk (want >= 4.7k series, 9-20k source)" %
                     (net, parts[r]["value"], th / 1e3))
            print("E. %-9s analog via %s %s from %s (source about %.1fk)" % (net, r, parts[r]["value"], src, th / 1e3))

# ---------------------------------------------------------------- F. bus-shunt Kelvin averaging, REF_SENSE
for tap, rail in (("BSNS_P", "GND"), ("BSNS_N", "BUS_NEG")):
    rs = [(r, pn) for (r, pn) in nets.get(tap, []) if is_r(r)]
    others = [(r, pn) for (r, pn) in nets.get(tap, []) if not is_r(r)]
    vals = {parts[r]["value"] for r, _ in rs}
    pads = [other(r, pn) for r, pn in rs]
    if len(rs) != 3 or len(vals) != 1 or len(set(pads)) != 3:
        fail("F: %s must see three equal resistors from three separate pad nets, has %s" % (tap, rs))
    for (r, pn), pad in zip(rs, pads):
        on_pad = [k for k in nets.get(pad, []) if k[0] != r]
        ties = [k for k in on_pad if parts[k[0]]["value"] == "NetTie"]
        if len(on_pad) != 1 or len(ties) != 1 or other(*ties[0]) != rail:
            fail("F: %s's pad net %s must reach %s through exactly one net tie, has %s" % (r, pad, rail, on_pad))
    if [parts[r]["value"].split()[0] for r, _ in others] != ["INA240A1PWR"]:
        fail("F: %s must otherwise reach only the INA240, has %s" % (tap, others))
    print("F. %s averaged: %s, each from %s through its own net tie (%s)" % (
        tap, ", ".join("%s %s" % (r, parts[r]["value"]) for r, _ in rs), rail,
        ", ".join(k[0] for pad in pads for k in nets.get(pad, []) if parts[k[0]]["value"] == "NetTie")))
rsrc = [(r, pn) for (r, pn) in nets.get("REF_SENSE", []) if r != port]
if len(rsrc) == 1:
    mid = other(*rsrc[0])
    legs = {other(r, pn): parts[r]["value"] for (r, pn) in nets.get(mid, []) if is_r(r) and r != rsrc[0][0]}
    if set(legs) != {"3V3_PB", "GND"} or len(set(legs.values())) != 1:
        fail("F: REF_SENSE source %s must be an equal divider 3V3_PB/GND, has %s" % (mid, legs))
    else:
        print("F. REF_SENSE = %s, equal divider %s from 3V3_PB and GND (the INA240's VS/2)" % (mid, legs["GND"]))
else:
    fail("F: REF_SENSE source not found: %s" % rsrc)
if "REF_SENSE" in src_ohms and "REGEN_I" in src_ohms:
    (a, ra), (b, rb) = src_ohms["REF_SENSE"], src_ohms["REGEN_I"]
    loose = [x for x in ra + rb if "0.1%" not in parts[x]["value"]]
    if abs(a - b) / b > 0.001 or loose:
        fail("F: REF_SENSE source %.4gk vs REGEN_I %.4gk (want within 0.1 %%, all 0.1 %% parts; not 0.1 %%: %s)" %
             (a / 1e3, b / 1e3, loose))
    else:
        print("F. REF_SENSE source %.4gk = REGEN_I source %.4gk nominal, all 0.1 %% parts (%s)" %
              (a / 1e3, b / 1e3, ", ".join(ra + rb)))
else:
    fail("F: source impedance of REF_SENSE or REGEN_I not computed")

# ---------------------------------------------------------------- G, H. pads and pin maps (Draft6)
import math  # noqa: E402
import pinmap_audit  # noqa: E402


def fp_pads(lib_name):
    """{pad number: (cx, cy, [bbox])} of a footprint's numbered copper pads, custom shapes included."""
    lib, name = lib_name.split(":", 1)
    path = (os.path.join(FP_PROJECT, name + ".kicad_mod") if lib == "PowerBoardV1"
            else os.path.join(FP_KICAD, lib + ".pretty", name + ".kicad_mod"))
    fp = parse(open(path).read())[0]
    boxes = {}
    for p in findall(fp, "pad"):
        num = p[1]
        lay = find(p, "layers")
        if not num or not any(str(x).endswith(".Cu") or str(x) == "*.Cu" for x in lay[1:]):
            continue
        at = find(p, "at")
        x, y = float(at[1]), float(at[2])
        ang = math.radians(float(at[3])) if len(at) > 3 else 0.0
        sz = find(p, "size")
        w, h = float(sz[1]) / 2, float(sz[2]) / 2
        pts = [(-w, -h), (w, -h), (w, h), (-w, h)]
        prim = find(p, "primitives")
        for g in (prim[1:] if prim else []):
            if g[0] == "gr_poly":
                pts += [(float(q[1]), float(q[2])) for q in findall(find(g, "pts"), "xy")]
            elif g[0] == "gr_rect":
                s, e = find(g, "start"), find(g, "end")
                pts += [(float(s[1]), float(s[2])), (float(e[1]), float(e[2]))]
        c, s_ = math.cos(ang), math.sin(ang)
        pts = [(x + u * c + v * s_, y - u * s_ + v * c) for u, v in pts]   # KiCad: y down, angle counter-clockwise
        b = boxes.setdefault(num, [1e9, -1e9, 1e9, -1e9])
        for u, v in pts:
            b[0], b[1], b[2], b[3] = min(b[0], u), max(b[1], u), min(b[2], v), max(b[3], v)
    return {n: ((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, b) for n, b in boxes.items()}, fp


comps = {}
for c in findall(find(root, "components"), "comp"):
    ls = find(c, "libsource")
    comps[find(c, "ref")[1]] = dict(fp=find(c, "footprint")[1], sym=find(ls, "lib")[1] + ":" + find(ls, "part")[1])
symnames = {}
for lpart in findall(find(root, "libparts"), "libpart"):
    pins = find(lpart, "pins")
    symnames[find(lpart, "lib")[1] + ":" + find(lpart, "part")[1]] = (
        {find(q, "num")[1]: find(q, "name")[1] for q in findall(pins, "pin")} if pins else {})
NC_OK = {(({p["role"]: p["ref"] for p in design.PARTS if p.get("role")}).get(r[5:], r) if r.startswith("ROLE:") else r,
          n): why for (r, n), why in pinmap_audit.NC_OK.items()}
pad_cache = {}
n_pads = n_nc = 0
for ref, c in sorted(comps.items()):
    if c["fp"] not in pad_cache:
        pad_cache[c["fp"]] = fp_pads(c["fp"])
    pads = pad_cache[c["fp"]][0]
    pins = {pin for (r, pin) in got if r == ref}
    for num in pads:
        n_pads += 1
        net = got.get((ref, num))
        if net and not net.startswith("unconnected-"):
            continue
        if (ref, num) in NC_OK:
            n_nc += 1
            continue
        fail("G: %s pad %s (%s) has no net%s" % (ref, num, c["fp"], "" if net else " (no symbol pin with that number)"))
    for pin in sorted(pins - set(pads)):
        fail("G: %s pin %s has no pad in %s" % (ref, pin, c["fp"]))
for (ref, num), why in NC_OK.items():
    if ref in comps and (ref, num) in got and not got[(ref, num)].startswith("unconnected-"):
        fail("G: %s pad %s is listed as NC (%s) but is on %s" % (ref, num, why, got[(ref, num)]))
print("G. pads: %d numbered pads on %d parts; %d allowed NC, each with a reason" % (n_pads, len(comps), n_nc))

ROLE_REF = {p["role"]: p["ref"] for p in design.PARTS if p.get("role")}


def refs_of(spec):
    return [ROLE_REF.get(r[5:], r) if r.startswith("ROLE:") else r for r in spec.split()]


n_rows = 0
for row in pinmap_audit.PARTS:
    for ref in refs_of(row["refs"]):
        c = comps.get(ref)
        if not c:
            fail("H: %s (%s) not in the netlist" % (ref, row["part"]))
            continue
        if c["fp"].split(":", 1)[1] != row["fp"]:
            fail("H: %s footprint %s, audited %s" % (ref, c["fp"], row["fp"]))
            continue
        names = symnames.get(c["sym"], {})
        for num, (ds, sym) in row["names"].items():
            if names.get(num) != sym:
                fail("H: %s %s pin %s: symbol calls it %r, audit expects %r (datasheet %s)" %
                     (ref, c["sym"], num, names.get(num), sym, ds))
        for num in set(names) - set(row["names"]):
            fail("H: %s pin %s not in the audit table" % (ref, num))
        pads, fpt = pad_cache.setdefault(c["fp"], fp_pads(c["fp"]))
        for num, (x0, x1, y0, y1) in row["pads"].items():
            if num not in pads:
                fail("H: %s footprint has no pad %s (datasheet %s)" % (ref, num, row["names"].get(num, ("?",))[0]))
                continue
            cx, cy, _ = pads[num]
            if not (x0 <= cx <= x1 and y0 <= cy <= y1):
                fail("H: %s pad %s (%s) at (%.2f, %.2f), datasheet position x %.2f..%.2f, y %.2f..%.2f (%s)" %
                     (ref, num, row["names"].get(num, ("?",))[0], cx, cy, x0, x1, y0, y1, row["doc"]))
        for num in set(pads) - set(row["pads"]):
            fail("H: %s pad %s not in the audit table" % (ref, num))
        if row.get("mark"):     # diode: the cathode bar must be on pad 1's side, on silk and fab
            p1x = pads["1"][0]
            for layer in ("F.SilkS", "F.Fab"):
                bars = [float(find(ln, "start")[1]) for ln in findall(fpt, "fp_line")
                        if find(ln, "layer")[1] == layer and find(ln, "start")[1] == find(ln, "end")[1]]
                near = [bx for bx in bars if bx * p1x > 0 and abs(bx) < abs(p1x) + 2]
                if layer == "F.SilkS" and not near:
                    fail("H: %s: no cathode bar on %s beside pad 1" % (ref, layer))
        n_rows += 1
print("H. pin maps: %d parts in %d audited types match the datasheet table (pinmap_audit.py)" %
      (n_rows, len(pinmap_audit.PARTS)))

print("RESULT: %d problems" % len(bad))
sys.exit(1 if bad else 0)
