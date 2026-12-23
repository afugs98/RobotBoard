#!/usr/bin/env python3
"""Check the power board's KiCad netlist export (kicadsexpr) against design.py and the drive-port rules.

Usage: python3 Hardware/V1/PowerBoard/Scripts/check_netlist.py <netlist.net>

Checks (exit 0 only if all pass):
  A. every pin in design.py is on the net the design says (or unconnected for NC);
  B. J_PORT matches the drive-port table in Hardware/V1/DesignSpec-V1-Draft.md ("Draft 7 changes"), pin by pin,
     read from that file (GND rows on GND, BOARD_PRESENT_N tied to GND, MDDS_TX unconnected);
  C. every port input (Dir "out" in the table) lands on exactly one series resistor, with a pull-down resistor
     to GND (chip side; port side allowed for the analog VREF), and reaches the right DRV8701 pin;
  D. every DRV8701 nSLEEP, EN and PH pin has a pull-down resistor to GND (10k for nSLEEP and EN);
  E. every open-drain port output (NFAULT_N, SHORT_N, REGEN_N) connects only to open-drain output pins of
     parts whose Ioff is SPECIFIED in their datasheet (Draft4, lead: the SN74LVC1G07 only; the TLV7021's was only
     inferred), with no pull-up on this board; every analog port output connects only through one
     series resistor of at least 4.7k, and its source impedance (series R plus the resistors behind it; an NTC is not counted, so this is the
     cold-NTC maximum) is 9-20k
     (Draft2, checker S7: a powered power board can't push more than ~0.2 mA into a parked main board's ADC);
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

SPEC = os.path.join(HERE, "..", "..", "DesignSpec-V1-Draft.md")
# Parts whose Ioff is SPECIFIED: SN74LVC1G07 (p1 features, p6 Ioff +-10 uA at VCC = 0). Draft4 (lead): the TLV7021
# is no longer accepted here; its Ioff was only inferred (SLVSDM5F p5 abs max, sect. 7.4).
IOFF_SPEC = ("SN74LVC1G07",)

root = parse(open(sys.argv[1]).read())[0]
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
txt = open(SPEC).read()
sec = txt[txt.index("## Draft 7 changes"):]
sec = sec[sec.index("**Drive-port pinout"):]
table = {}
for line in sec.splitlines()[1:]:
    m = re.match(r"\|\s*(\d+)\s*\|\s*([A-Z0-9_]+)\s*\|\s*(out|in)?\s*\|", line)
    if m:
        table[m.group(1)] = (m.group(2), m.group(3) or "")
    elif table and not line.startswith("|"):
        break
if len(table) != 24:
    fail("B: read %d rows from the spec's drive-port table, expected 24" % len(table))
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

print("RESULT: %d problems" % len(bad))
sys.exit(1 if bad else 0)
