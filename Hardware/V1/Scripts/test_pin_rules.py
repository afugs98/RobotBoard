#!/usr/bin/env python3
"""Prove check_netlist.py's Draft11 rules (pads, pin-map audit, and the AT_LIMIT_N / wheel-sensor rules) catch what
they are for: break a good netlist on purpose, one fault
per copy, and expect check_netlist.py to fail with the right message.  The good netlist must pass.

Usage: python3 Scripts/test_pin_rules.py <good netlist.net> <scratch dir> [case numbers, comma-separated: a partial run]
Full run (no case list), the gate: exit 0 when the good netlist passes and every broken copy fails with its expected
message, else 1; the last line is "rule tests: N of N as expected".
Partial run (a case list): never the gate. It prints "PARTIAL RUN, NOT THE GATE" before its count line, and exits 3
when the good netlist and every selected case pass, else 1. An unknown or malformed case number: error, exit 2,
nothing run.
"""
import os
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import parse, dump, find, findall, Sym  # noqa: E402
import design  # noqa: E402
ROLE = {p["role"]: p["ref"] for p in design.PARTS if p["role"]}

GOOD, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def load():
    return parse(open(GOOD).read())[0]


def nets(root):
    return findall(find(root, "nets"), "net")


def node(root, ref, pin):
    for n in nets(root):
        for nd in findall(n, "node"):
            if find(nd, "ref")[1] == ref and find(nd, "pin")[1] == pin:
                return n, nd
    raise KeyError((ref, pin))


def net_named(root, short):
    for n in nets(root):
        if find(n, "name")[1].split("/")[-1] == short:
            return n
    raise KeyError(short)


def move(root, ref, pin, to_net):
    n, nd = node(root, ref, pin)
    n.remove(nd)
    net_named(root, to_net).append(nd)


def bypass(root, ref, a, b):
    """Short a two-pin part out: every node of net b joins net a, so the part has both pins on a."""
    na, nb = net_named(root, a), net_named(root, b)
    for nd in findall(nb, "node"):
        nb.remove(nd)
        na.append(nd)


def set_field(root, ref, pin, key, value):
    _, nd = node(root, ref, pin)
    f = find(nd, key)
    if f:
        f[1] = value
    else:
        nd.insert(3, [Sym(key), value])


def set_value(root, ref, value):
    for c in findall(find(root, "components"), "comp"):
        if find(c, "ref")[1] == ref:
            find(c, "value")[1] = value
            return
    raise KeyError(ref)


def new_unconnected(root, ref, pin, name):
    n, nd = node(root, ref, pin)
    n.remove(nd)
    find(root, "nets").append([Sym("net"), [Sym("code"), "9999"], [Sym("name"), name], nd])


def new_net(root, name, pins):
    """ChargerSoftware: move (ref, pin) nodes onto a new net of their own."""
    net = [Sym("net"), [Sym("code"), "9998"], [Sym("name"), name]]
    for ref, pin in pins:
        n, nd = node(root, ref, pin)
        n.remove(nd)
        net.append(nd)
    find(root, "nets").append(net)


def set_fitted(root, ref):
    """ChargerFallback: fit a DNP part (drop the netlist's dnp property)."""
    for c in findall(find(root, "components"), "comp"):
        if find(c, "ref")[1] == ref:
            for pr in findall(c, "property"):
                if find(pr, "name")[1] == "dnp":
                    c.remove(pr)
            v = find(c, "value")
            v[1] = v[1].replace(" (DNP)", "")
            return
    raise KeyError(ref)


def set_footprint(root, ref, fp):
    for c in findall(find(root, "components"), "comp"):
        if find(c, "ref")[1] == ref:
            find(c, "footprint")[1] = fp
            return
    raise KeyError(ref)


def set_dnp(root, ref):
    """Checker re-check fix 6: show a fitted part as DNP, as KiCad exports one (dnp flag + ' (DNP)' value suffix)."""
    for c in findall(find(root, "components"), "comp"):
        if find(c, "ref")[1] == ref:
            c.append([Sym("property"), [Sym("name"), "dnp"]])
            find(c, "value")[1] += " (DNP)"
            return
    raise KeyError(ref)


def set_comp_field(root, ref, key, value):
    for c in findall(find(root, "components"), "comp"):
        if find(c, "ref")[1] == ref:
            for f in findall(find(c, "fields"), "field"):
                if find(f, "name")[1] == key:
                    f[2:] = [value]
                    return
    raise KeyError((ref, key))


def d1002_draft10(r):
    """D1002 as Draft10 had it: 2-pin diode symbol, pad 1 = K on PUMP_PWR, pad 2 = A on PUMP_LO, pad 3 nothing."""
    n3, nd3 = node(r, "D1002", "3")
    n3.remove(nd3)
    move(r, "D1002", "1", "PUMP_PWR")
    set_field(r, "D1002", "1", "pinfunction", "K_1")


def stale_nc(r):
    move(r, "U202", "8", "GND")            # TPS2116 ST now on a net: its NC-list entry matches nothing


def fet_symbol(r):
    set_field(r, "Q101", "2", "pinfunction", "S_2")   # a G-S-D symbol on the G-D-S DPAK
    set_field(r, "Q101", "3", "pinfunction", "D_3")


def _r_between(a, b):
    for p in design.PARTS:
        if p["lib"] == "Device:R" and set(p["pins"].values()) == {a, b}:
            return p["ref"]
    raise KeyError((a, b))


def _tvs_on(net):
    for p in design.PARTS:
        if p["lib"] == "Device:D_TVS" and p["pins"]["1"] == net:
            return p["ref"]
    raise KeyError(net)


def _enc_bypass(r):
    return _r_between("ENC1A_B", "N_ENC1_A")   # the 330R; its pin 1 then moves onto the header net


def _bump_pu(k):
    return _r_between("N_BUMP%d" % k, "MOD_3V3")   # MainBoardOptoInputs: the pull-up is on the opto's collector


CASES = [
    ("D1002 Draft10 pin map", d1002_draft10,
     ["PAD: D1002 pad 3 (TO-277A) has no net", "AUDIT: D1002 pad 1 is symbol pin 'K', datasheet says A"]),
    ("pad with no net (U202 GND node dropped)",
     lambda r: node(r, "U202", "1")[0].remove(node(r, "U202", "1")[1]),
     ["PAD: U202 pad 1 (SOT-583-8) has no net"]),
    ("no-connect not on the NC list (U303 TXD left open)",
     lambda r: new_unconnected(r, "U303", "2", "unconnected-(U303-TXD-Pad2)"),
     ["PAD: U303 pad 2 (SOIC-16_3.9x9.9mm_P1.27mm) has no net and isn't in the NC list"]),
    ("stale NC-list entry", stale_nc, ["matches no unconnected pad (stale)"]),
    ("wrong FET symbol on Q101", fet_symbol, ["AUDIT: Q101 pad 2 is symbol pin 'S', datasheet says D"]),
    ("gate symbol pin type (U304 Y as an input)",
     lambda r: set_field(r, "U304", "4", "pintype", "input"), ["AUDIT: U304 pad 4 is a input pin"]),
    ("relay hold on the NC contact (K1 6/8 swapped)",
     lambda r: (new_unconnected(r, "K1", "8", "unconnected-(K1-Pad8)"), move(r, "K1", "6", "K1_HOLD")),
     ["AUDIT: K1 pad 8 is on unconnected-(K1-Pad8), datasheet table says K1_HOLD"]),
    ("D1002 on a 2-pad footprint", lambda r: set_footprint(r, "D1002", "Diode_SMD:D_SMC"),
     ["AUDIT: D1002 footprint D_SMC", "PAD: D1002 pin 3 has no pad"]),
    ("D709 (ES2D, was S2M) back on SMA", lambda r: set_footprint(r, "D709", "Diode_SMD:D_SMA"),
     ["AUDIT: D709 footprint D_SMA, the SMB package needs D_SMB"]),
    ("wheel sensor 1 swapped onto GPIO15 (a strapping pin)",
     lambda r: (move(r, ROLE["U_ESP32"], "12", "TFT_CS_E"), move(r, ROLE["U_ESP32"], "23", "WS1_E")),
     ["WS1 is not on GPIO27", "a wheel sensor on a strapping pin (module pin 23)"]),
    ("AT_LIMIT_N front pulled up to always-on 3V3", lambda r: move(r, ROLE["R_PF_ATL_PU"], "2", "3V3"),
     ["PF_AT_LIM_N must pull up to 3V3_MOTOR only"]),
    ("MDDS buffer enabled with a rear power board present (interlock FET gate to 3V3_PERIPH)",
     lambda r: move(r, ROLE["Q_MDDS_OE2"], "1", "3V3_PERIPH"),
     ["MDDS_OE_N is not pulled low through Q_MDDS_OE1"]),
    ("wheel sensor 2 pulled up to 3V3_PERIPH", lambda r: move(r, ROLE["R_WS2_PU"], "2", "3V3_PERIPH"),
     ["ties the sensor line to a logic rail"]),
    ("Draft12: wheel LDO 1 Schottky reversed", lambda r: (move(r, ROLE["D_WS1_RV"], "1", "WS1_LDO"),
                                                     move(r, ROLE["D_WS1_RV"], "2", "SENS_VIN")),
     ["D_WS1_RV: anode WS1_LDO, cathode SENS_VIN"]),
    ("Draft12: wheel port 3 fed straight from its LDO (PTC bypassed)", lambda r: move(r, ROLE["J_WS3"], "1", "WS3_LDO"),
     ["WS3_LDO: only the LDO", "J_WS3 pinout"]),
    ("H7Main: front MDDS30 buffer fed from the ESP32 (LNK_PWML_B moved to GPIO25)",
     lambda r: move(r, ROLE["LNK3_PWML"], "3", "ESP25"),
     ["front MDDS30 buffer is not fed from J1501 pin 13 through LNK_PWML_B"]),
    ("H7Main: safety-bus SDA pull-up to always-on 3V3 in mode B", lambda r: move(r, ROLE["LNK3_SDAPU"], "3", "3V3"),
     ["safety-bus pull-ups must be to MOD_3V3 only in mode B"]),
    ("H7Main: PERIPH_OK buffer channel left disabled (OE high)", lambda r: move(r, ROLE["U_MODBUF4"], "13", "MOD_3V3"),
     ["M_PERIPH_OK: PERIPH_OK -> U_MODBUF4 ch4"]),
    ("H7Main: K1_ALLOW pulled to 'allow' (pull-down moved to 3V3)", lambda r: move(r, ROLE["R_K1_ALLOW_PD"], "2", "3V3"),
     ["K1_ALLOW: J1501 39 -> 330R -> K1_ALLOW with a pull-down"]),
    ("H7Main: Q_K1_ALLOW bypassed (Q_STR source on GND)", lambda r: move(r, ROLE["Q_STR"], "2", "GND"),
     ["Q_STR is not in series K1_Q2 -> K1_Q3"]),
    # ChargerSoftware (Owner, 2026-12-30): the charger lockout is firmware-only
    ("ChargerSoftware: CHG_OK back on the Start AND's third input",
     lambda r: move(r, ROLE["U_AND"], "6", "CHG_OK"),
     ["a charger signal reaches K1's coil chain or the Start logic", "CHG_OK may hold only U_CHG_OK's output",
      "Start path: START_RAW"]),
    ("ChargerFallback: JP_CHG_AND's outer pads swapped (the bridge ties U_AND to CHG_OK_BUF as built)",
     lambda r: (move(r, ROLE["JP_CHG_AND"], "1", "CHG_OK_BUF"), move(r, ROLE["JP_CHG_AND"], "3", "3V3")),
     ["a charger signal reaches K1's coil chain or the Start logic", "as built CHG_OK_BUF may reach only",
      "JP_CHG_AND: a 3-pad solder jumper BRIDGED 1-2"]),
    ("ChargerSoftware: CHG_OK on Q_WDT's gate (a hardware charger lockout in K1's coil chain again)",
     lambda r: move(r, ROLE["Q_WDT"], "1", "CHG_OK"),
     ["a charger signal reaches K1's coil chain or the Start logic", "CHG_OK may hold only U_CHG_OK's output"]),
    ("ChargerSoftware: CHARGER_PRESENT on Q_K1_ALLOW's gate",
     lambda r: move(r, ROLE["Q_K1_ALLOW"], "1", "CHARGER_PRESENT"),
     ["a charger signal reaches K1's coil chain or the Start logic", "Q_K1_ALLOW is not K1_Q3 -> GND",
      "a firmware-facing charger input is not downstream of JP_CHG_OVR"]),
    ("ChargerFallback: Q704 fitted as built (the hardware charger gate back, bridged or not)",
     lambda r: set_fitted(r, ROLE["Q_CHG"]),
     ["Q_CHG / K1_Q4 are back in K1's coil chain as built", "K1_Q3 shares a part with a charger net"]),
    ("ChargerFallback: JP_CHG_Q an OPEN jumper with Q704 and R708 fitted (the old hardware gate as built)",
     lambda r: (set_footprint(r, ROLE["JP_CHG_Q"], "Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm"),
                set_fitted(r, ROLE["Q_CHG"]), set_fitted(r, ROLE["R_CHG_PD"])),
     ["Q_CHG / K1_Q4 are back in K1's coil chain as built", "JP_CHG_Q: a normally BRIDGED 2-pad solder jumper",
      "Q_K1_ALLOW is not K1_Q3 -> GND"]),
    ("ChargerSoftware: U504 P12 read upstream of the jumper (on U801's output, CHG_INV)",
     lambda r: move(r, ROLE["U_EXP3"], "15", "CHG_INV"),
     ["a firmware-facing charger input is not downstream of JP_CHG_OVR: CHARGER_PRESENT may hold only",
      "U504 pin 15 is not CHARGER_PRESENT"]),
    ("ChargerSoftware: the M4's copy taken upstream of the jumper (LNK_CHG_B from CHG_INV)",
     lambda r: move(r, ROLE["LNK_CHG_B"], "1", "CHG_INV"),
     ["a firmware-facing charger input is not downstream of JP_CHG_OVR: the M4's copy",
      "a firmware-facing charger input is not downstream of JP_CHG_OVR: CHARGER_PRESENT may hold only"]),
    ("ChargerSoftware: the M4's buffer fed from CHG_OK, not CHARGER_PRESENT",
     lambda r: move(r, ROLE["U_MODBUF2"], "9", "CHG_OK"),
     ["a firmware-facing charger input is not downstream of JP_CHG_OVR: the M4's copy",
      "CHG_OK may hold only U_CHG_OK's output"]),
    ("ChargerSoftware: R803 bypassed (U801 straight onto CHARGER_PRESENT: the jumper would short a push-pull output)",
     lambda r: bypass(r, "R803", "CHARGER_PRESENT", "CHG_INV"),
     ["a firmware-facing charger input is not downstream of JP_CHG_OVR: CHARGER_PRESENT may hold only"]),
    ("ChargerSoftware: JP_CHG_OVR's pad 1 on CHG_INV (U801's output) instead of CHARGER_PRESENT",
     lambda r: move(r, ROLE["JP_CHG_OVR"], "1", "CHG_INV"),
     ["JP_CHG_OVR: an open 3-pad solder jumper", "a firmware-facing charger input is not downstream of JP_CHG_OVR"]),
    ("ChargerSoftware (a): override-sense pull-up removed (U504 P14 floats with the jumper open)",
     lambda r: new_net(r, "unconnected-(R518-Pad1)", [(ROLE["R_CHG_OVR_PU"], "1")]),
     ["the override-sense pin floats or moved"]),
    ("ChargerSoftware (a): override-sense pull-up turned back into a pull-down (always reads 'override on')",
     lambda r: move(r, ROLE["R_CHG_OVR_PU"], "2", "GND"), ["the override-sense pin floats or moved"]),
    ("ChargerSoftware (a): jumper pad 3 left off U504 P14 (firmware can't see the override)",
     lambda r: new_net(r, "unconnected-(JP801-B-Pad3)", [(ROLE["JP_CHG_OVR"], "3")]),
     ["the override-sense pin floats or moved"]),
    # ChargerFallback (Owner via Wags, 2026-12-30): the bridged jumpers are shorts as built; the fallback build must be the
    # old design's chain exactly
    ("ChargerFallback: JP_CHG_Q left open (Q704 DNP: K1's coil chain broken as built)",
     lambda r: set_footprint(r, ROLE["JP_CHG_Q"], "Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm"),
     ["JP_CHG_Q: a normally BRIDGED 2-pad solder jumper", "Q_CHG / K1_Q4 are back in K1's coil chain as built"]),
    ("ChargerFallback: JP_CHG_AND an open jumper (U_AND's third input floats as built)",
     lambda r: set_footprint(r, ROLE["JP_CHG_AND"], "Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm"),
     ["JP_CHG_AND: a 3-pad solder jumper BRIDGED 1-2", "U_AND's third input must be on 3V3",
      "Start path: START_RAW"]),
    ("ChargerFallback: JP_CHG_AND a Bridged123 (3V3 shorted onto U_SCHMITT B's output as built)",
     lambda r: set_footprint(r, ROLE["JP_CHG_AND"], "Jumper:SolderJumper-3_P1.3mm_Bridged123_Pad1.0x1.5mm"),
     ["JP_CHG_AND: a 3-pad solder jumper BRIDGED 1-2", "as built CHG_OK_BUF may reach only"]),
    ("ChargerFallback: Q704's gate on CHARGER_PRESENT (the fallback would not be the old gate)",
     lambda r: move(r, ROLE["Q_CHG"], "1", "CHARGER_PRESENT"),
     ["the fallback build (JP_CHG_Q cut, Q704 + R708 fitted, JP_CHG_AND bridged 2-3) is not the old design's chain"]),
    ("ChargerFallback: R708 a pull-UP (fitted, Q704 would hold the coil on with CHG_OK floating)",
     lambda r: move(r, ROLE["R_CHG_PD"], "2", "3V3"),
     ["the fallback build (JP_CHG_Q cut, Q704 + R708 fitted, JP_CHG_AND bridged 2-3) is not the old design's chain"]),
    ("ChargerFallback: JP_CHG_AND pad 3 on CHG_OK (U_SCHMITT B skipped)",
     lambda r: move(r, ROLE["JP_CHG_AND"], "3", "CHG_OK"),
     ["the fallback build (JP_CHG_Q cut, Q704 + R708 fitted, JP_CHG_AND bridged 2-3) is not the old design's chain",
      "JP_CHG_AND: a 3-pad solder jumper BRIDGED 1-2"]),
    ("ChargerFallback: U_SCHMITT B's input tied low (CHG_OK_BUF dead: the fallback's Start AND never allows)",
     lambda r: move(r, ROLE["U_SCHMITT"], "3", "GND"),
     ["the fallback build (JP_CHG_Q cut, Q704 + R708 fitted, JP_CHG_AND bridged 2-3) is not the old design's chain",
      "CHG_OK may hold only U_CHG_OK's output"]),
    ("ChargerFallback: Q704 and Q729 swapped in the stack (Q729 drain on K1_Q3, Q704 source on GND)",
     lambda r: (move(r, ROLE["Q_K1_ALLOW"], "3", "K1_Q3"), move(r, ROLE["Q_CHG"], "2", "GND")),
     ["the fallback build (JP_CHG_Q cut, Q704 + R708 fitted, JP_CHG_AND bridged 2-3) is not the old design's chain"]),
    # Checker fix 12 (2026-12-31): part values and footprints must be design.py's. The checker planted F801 -> 0R and
    # D804 -> 1N4148W on the opto build; in this (software-only) build the equivalents are the inhibit input's series
    # R801 and its zener D802
    ("Checker fix 12: R801 (the inhibit input's 10k series R) changed to 0R",
     lambda r: set_value(r, "R801", "0R"), ["VALUE R801: design '10k', netlist '0R'"]),
    ("Checker fix 12: D802 (the inhibit input's zener) changed to a 1N4148W",
     lambda r: set_value(r, "D802", "1N4148W"), ["VALUE D802: design 'BZT52C6V2', netlist '1N4148W'"]),
    ("Checker fix 12: Q703 (Q_WDT) on a smaller SOT-323 footprint",
     lambda r: set_footprint(r, ROLE["Q_WDT"], "Package_TO_SOT_SMD:SOT-323_SC-70"),
     ["FOOTPRINT %s: design Package_TO_SOT_SMD:SOT-23, netlist Package_TO_SOT_SMD:SOT-323_SC-70" % ROLE["Q_WDT"]]),
    ("Checker fix 12: DNP Q704 (Q_CHG, the fallback gate) changed to a 2N7002",
     lambda r: set_value(r, ROLE["Q_CHG"], "2N7002 (DNP)"),
     ["VALUE %s: design " % ROLE["Q_CHG"]]),
    ("H7Main fix 1: R778 renumbered (the 150k 0.1 % tap's designator given to another part)",
     lambda r: set_value(r, "R778", "100k"), ["precision part R778 must stay 150k 0.1%"]),
    ("H7Main fix 2: MODE_E pull-down back to 100k", lambda r: set_value(r, ROLE["R_MODE_E_PD"], "100k"),
     ["MODE_E pull-down must be one 1M"]),
    ("H7Main fix 5: LM2936 output cap straight on 3V3_MOTOR", lambda r: move(r, "C1202", "1", "3V3_MOTOR"),
     ["U1201 LM2936 output: two 22 uF behind R_3V3M_ESR 1R"]),
    ("MainBoardNucleo: the Nucleo's 5V pin (CN8-9) tied to 5V_AUX", lambda r: move(r, ROLE["J_CN8"], "9", "5V_AUX"),
     ["CN8-9 (5V) unconnected"]),
    ("MainBoardNucleo: NUC_VIN moved to a signal contact (CN8-15 -> CN8-16)",
     lambda r: (move(r, ROLE["J_CN8"], "15", "unconnected-(J1503-Pin_16-Pad16)"), move(r, ROLE["J_CN8"], "16", "NUC_VIN")),
     ["Nucleo power: MOD_3V3 on CN8-7 and NUC_VIN on CN8-15 only"]),
    ("MainBoardNucleo: K1_ALLOW 3-pad's A pad moved onto K1_Q3 (a bypass path; K1_Q3 holds K1_Q4 as built, through JP_CHG_Q)",
     lambda r: move(r, ROLE["LNK3_KALLOW"], "1", "K1_Q3"),
     ["K1_Q3 has extra members", "K1_ALLOW links: A (3V3 -> gate)"]),
    ("MainBoardNucleo: encoder 1 A buffer bypassed (header straight to the 330R)",
     lambda r: move(r, _enc_bypass(r), "1", "EXP_ENC1_A"),
     ["N_ENC1_A is not driven by an Ioff buffer on MOD_3V3"]),
    ("MainBoardNucleo: PWM 2 pull-down removed", lambda r: move(r, ROLE["R_PWM2_PD"], "2", "N_PWM2"),
     ["expansion PWM 2 has no pull-down"]),
    ("MainBoardNucleo: bumper 1 pull-up to always-on 3V3", lambda r: move(r, _bump_pu(1), "2", "3V3"),
     ["bumper 1: pull-up to MOD_3V3 only"]),
    ("MainBoardNucleo: CAN transceiver VIO on 5V_AUX (RXD at 5 V into the Nucleo)",
     lambda r: move(r, ROLE["U_CAN"], "5", "5V_AUX"), ["CAN: MCP2562FD VIO on MOD_3V3"]),
    ("Fix pass: K1_ALLOW link back to a plain 0603 (both modes could be fitted)",
     lambda r: set_footprint(r, ROLE["LNK3_KALLOW"], "Resistor_SMD:R_0603_1608Metric"),
     ["an A/B mode-link pair must be one 3-pad footprint"]),
    ("Fix pass: EXP_3V3 fed from the Nucleo's 3V3 again", lambda r: move(r, ROLE["U_EXP_LDO"], "5", "MOD_3V3"),
     ["EXP_3V3: AP2112K on 5V_AUX straight to EXP_3V3"]),
    ("Fix 2: a 3-pad link on the other mode's footprint variant (paste on the wrong pads)",
     lambda r: set_footprint(r, ROLE["LNK3_HB"], design.MODELINK_FPS["A" if design.BUILD_MODE == "B" else "B"]),
     ["an A/B mode-link pair must be one 3-pad footprint, the mode-"]),
    ("Fix 2: a fitted 3-pad link loses its LCSC code", lambda r: set_comp_field(r, ROLE["LNK3_SDAPU"], "LCSC", "unknown"),
     ["fitted with an unknown LCSC code, and not on the known still-to-find list"]),
    ("Fix pass: PWM 3 buffer bypassed (Nucleo pin straight to the 330R)",
     lambda r: move(r, _r_between("PWM3_B", "EXP_PWM3"), "1", "N_PWM3"),
     ["EXP_PWM3 is not driven by an Ioff buffer on MOD_3V3"]),
    ("Fix pass: an ESD part's ground pin on MOD_3V3 (a rail clamp: back-feed path)",
     lambda r: move(r, _tvs_on("EXP_I2C4_SDA"), "2", "MOD_3V3"),
     ["an ESD part must sit line-to-GND, no rail pin", "J_EXP pin 14 (EXP_I2C4_SDA) has no ESD footprint"]),
    ("2026-12-30: PC11 (CN8-8) off SPI3 MISO (back to unconnected, as before the display change)",
     lambda r: move(r, ROLE["J_CN8"], "8", "GND"), ["PC11 (CN8-8) must be N_SPI3_MISO"]),
    ("2026-12-30: PG6 (CN10-13) off the SD card CS (as before: the touch RST)",
     lambda r: move(r, ROLE["J_CN10"], "13", "GND"), ["PG6 (CN10-13) must be N_SD_CS"]),
    ("2026-12-30: display MISO link bypassed (J2105 pin 9 straight on the shared MISO)",
     lambda r: move(r, ROLE["J_DISP"], "9", "DISP_MISO"), ["PC11 (CN8-8) must be N_SPI3_MISO",
                                                          "J_DISP must be the 1x9 generic SPI display order"]),
    # 2026-12-30 (Owner via Wags, 12:36): display DC/RST off port E, onto PF11/PC7
    # V2.4 (MainBoardPinSwap): display DC on PB1 (CN9-7), M_PACK on PF11 (CN9-11)
    ("V2.4: PB1 (CN9-7) off the display DC", lambda r: move(r, ROLE["J_CN9"], "7", "GND"),
     ["PB1 (CN9-7) must be N_DISP_DC"]),
    ("2026-12-30: PC7 (CN7-11) off the display RST", lambda r: move(r, ROLE["J_CN7"], "11", "GND"),
     ["PC7 (CN7-11) must be N_DISP_RST"]),
    ("2026-12-30: display RST back on PE3 (CN9-22) as well", lambda r: move(r, ROLE["J_CN9"], "22", "N_DISP_RST"),
     ["PE4 (CN9-16) and PE3 (CN9-22) must be NC", "CN9-22 (PE3) carries N_DISP_RST: no display or SD line on port E"]),
    ("2026-12-30: display DC back on PE4 (CN9-16) as well", lambda r: move(r, ROLE["J_CN9"], "16", "N_DISP_DC"),
     ["PE4 (CN9-16) and PE3 (CN9-22) must be NC", "CN9-16 (PE4) carries N_DISP_DC: no display or SD line on port E"]),
    ("2026-12-30: SD card CS on a free port-E pin (PE15, CN10-30) as well",
     lambda r: move(r, ROLE["J_CN10"], "30", "N_SD_CS"), ["CN10-30 (PE15) carries N_SD_CS: no display or SD line on port E"]),
    # checker 12-30 (display pins, item 9): the DC and RST series 100R each proved by a bypass
    ("V2.4: display DC 100R (R2143) bypassed: J2105 pin 5 straight on PB1",
     lambda r: bypass(r, _r_between("N_DISP_DC", "DISP_DC"), "N_DISP_DC", "DISP_DC"),
     ["PB1 (CN9-7) must be N_DISP_DC, 100R to DISP_DC on J_DISP pin 5"]),
    ("V2.4: M_PACK back on PB1 (a TT pin: the pre-swap map, CN9-7 and CN9-11 swapped back)",
     lambda r: (move(r, ROLE["J_CN9"], "7", "M_PACK"), move(r, ROLE["J_CN9"], "11", "N_DISP_DC")),
     ["M_PACK must land only on FT ADC pins (no diode to VDD): it's on CN9-7 (PB1, TT_a)",
      "PB1 (CN9-7) must be N_DISP_DC"]),
    ("V2.4: M_MB on PC3_C as well (CN9-5, a TT pin)", lambda r: move(r, ROLE["J_CN9"], "5", "M_MB"),
     ["M_MB must land only on FT ADC pins (no diode to VDD): it's on CN9-3 (PC0, FT_a), CN9-5 (PC3_C, TT_a)"]),
    ("2026-12-30: display RST 100R (R2144) bypassed: J2105 pin 4 straight on PC7",
     lambda r: bypass(r, _r_between("N_DISP_RST", "DISP_RST"), "N_DISP_RST", "DISP_RST"),
     ["PC7 (CN7-11) must be N_DISP_RST, 100R to DISP_RST on J_DISP pin 4"]),
    ("2026-12-30 (checker item 6): SD header MOSI and SCK swapped",
     lambda r: (move(r, ROLE["J_SD"], "2", "DISP_SCK"), move(r, ROLE["J_SD"], "4", "DISP_MOSI")),
     ["J_SD must be the 1x5 SD order"]),
    # Checker re-check fix 6 (2026-12-31): a part's DNP state must be design.py's, both ways
    ("Checker re-check fix 6: DNP Q704 (Q_CHG) shown fitted (dnp flag and ' (DNP)' suffix dropped)",
     lambda r: set_fitted(r, ROLE["Q_CHG"]),
     ["DNP %s: design DNP, netlist fitted (dnp flag)" % ROLE["Q_CHG"],
      "DNP %s: design DNP, netlist value has no ' (DNP)'" % ROLE["Q_CHG"]]),
    ("Checker re-check fix 6: fitted R803 (CHARGER_PRESENT's 10k) shown DNP",
     lambda r: set_dnp(r, "R803"),
     ["DNP R803: design fitted, netlist DNP (dnp flag)", "DNP R803: design fitted, netlist value ends ' (DNP)'"]),
    ("MainBoardChargerSW 2: charger clamp D802 back to BZT52C5V6 (no IR limit at the node's 3.4 V)",
     lambda r: set_value(r, "D802", "BZT52C5V6"), ["CHG CLAMP D802 BZT52C5V6: IR is specified only up to 2.0 V"]),
    ("MainBoardChargerSW 2: charger clamp D802 as BZT52C8V2 (on the BOM, low IR, but clamps above 7 V)",
     lambda r: set_value(r, "D802", "BZT52C8V2"), ["CHG CLAMP D802 BZT52C8V2: VZ up to 8.98 V at 70 C"]),
    ("MainBoardChargerSW 2: charger clamp D802 as a part with no datasheet limits on file",
     lambda r: set_value(r, "D802", "MMSZ5V6"), ["CHG CLAMP D802: 'MMSZ5V6' has no datasheet limits"]),
    # MainBoardOptoInputs (2026-12-31): one must-fail case per channel for the fail-safe direction (the output's pull
    # flipped, so a dead LED / worn CTR / open wire would read the UNSAFE state), and one more fault per channel
    ("Opto: ESTOP_SENSE pull-up flipped to GND (a dead opto would read released)",
     lambda r: move(r, ROLE["R_ES_PU"], "2", "GND"),
     ["ESTOP_SENSE: with no LED current (dead LED, worn CTR, open wire) ESTOP_SENSE reads LOW; it must read HIGH"]),
    ("Opto: Start pull-down flipped to 3V3 (a dead opto would read Start)",
     lambda r: move(r, ROLE["R_ST_PD"], "2", "3V3"),
     ["Start: with no LED current (dead LED, worn CTR, open wire) START_RAW reads HIGH; it must read LOW"]),
    ("Opto: Start sense pull-down flipped to 3V3 (a dead opto would read Start)",
     lambda r: move(r, ROLE["R_SS_PD"], "2", "3V3"),
     ["Start sense: with no LED current (dead LED, worn CTR, open wire) START_RAW2 reads HIGH; it must read LOW"]),
    ("Opto: bumper 1 pull-up flipped to GND (a dead opto would read not hit)",
     lambda r: move(r, ROLE["R_BUMP1_PU"], "2", "GND"),
     ["bumper 1: with no LED current (dead LED, worn CTR, open wire) N_BUMP1 reads LOW; it must read HIGH"]),
    ("Opto: bumper 2 pull-up flipped to GND (a dead opto would read not hit)",
     lambda r: move(r, ROLE["R_BUMP2_PU"], "2", "GND"),
     ["bumper 2: with no LED current (dead LED, worn CTR, open wire) N_BUMP2 reads LOW; it must read HIGH"]),
    ("Opto: ESTOP_SENSE LED fed from always-on 3V3 (draws parked)",
     lambda r: move(r, ROLE["R_ES_LED"], "1", "3V3"),
     ["ESTOP_SENSE: the LED must be fed 3V3_PERIPH -> 330R -> BAS416"]),
    ("Opto: Start reverse guard (BAS416) bypassed (24 V on J701-8 would reverse the LED)",
     lambda r: bypass(r, ROLE["D_ST_RV"], "ST_LED_D", "ST_LED_A"),
     ["Start: the LED must be fed 3V3 -> 330R -> BAS416"]),
    ("Opto: Start sense pull-down back to 100k (hot dark current could lift START_RAW2)",
     lambda r: set_value(r, ROLE["R_SS_PD"], "100k"),
     ["Start sense: the output needs one 10k pull resistor"]),
    ("Opto: bumper 1 cable pin's 100 nF removed (no ESD part at J2102-1)",
     lambda r: move(r, ROLE["C_BUMP1_ESD"], "1", "GND"),
     ["bumper 1: the cable pin BUMP1_IN must carry only the LED, the connector and a 100 nF / ESD part to GND"]),
    ("Opto: bumper 2 pull-up moved onto the cable pin (bypasses the opto)",
     lambda r: move(r, ROLE["R_BUMP2_PU"], "1", "BUMP2_IN"),
     ["bumper 2: the cable pin BUMP2_IN must carry only the LED", "bumper 2: with no LED current"]),
    # the check of 01c8447 (Should fix 1): REMOTE_START must reach U_START's VIH at worst case
    ("Opto check: R_RS (R769) at 4.7k (REMOTE_START worst case below U_START's VIH)",
     lambda r: set_value(r, ROLE["R_RS"], "4.7k"),
     ["REMOTE_START worst case: START_RAW 1.53 V is below 2.10 V"]),
    # the re-check of a0b9da1: the RC is read from the netlist, with margin (>= 2.10 V, <= 80 ms); the old 1k fails
    ("Opto re-check: R_RS (R769) back at the old 1k (2.06 V, ~93 ms: under the 2.10 V / 80 ms margin)",
     lambda r: set_value(r, ROLE["R_RS"], "1k"),
     ["REMOTE_START worst case: START_RAW 2.06 V is below 2.10 V",
      "REMOTE_START worst case: START_DB crosses VIH after 93 ms, past 80 ms"]),
    ("Opto re-check: C701 (START_DB) at 4.7 uF (timing branch: VIH after ~129 ms)",
     lambda r: set_value(r, "C701", "4.7uF X7R 10V"),
     ["REMOTE_START worst case: START_DB crosses VIH after 129 ms, past 80 ms"]),
    ("Re-check: F_SAFETY (F102) back on the 30 V PTC C960026",
     lambda r: set_comp_field(r, ROLE["F_SAFETY"], "LCSC", "C960026 (BHFUSE BSMD1812-200-30V)"),
     ["F_SAFETY F102 (C960026): rated 30 V, must be >= 60 V"]),
    ("Re-check: F_SAFETY (F102) on a PTC with no rating on file",
     lambda r: set_comp_field(r, ROLE["F_SAFETY"], "LCSC", "C123456 (some PTC)"),
     ["F_SAFETY F102 (C123456): rated None V, must be >= 60 V"]),
    # follow-up: F_PRE (F701, on PACK_PROT) is held to 60 V too
    ("Follow-up: F_PRE (F701) back on the 30 V PTC C960026",
     lambda r: set_comp_field(r, ROLE["F_PRE"], "LCSC", "C960026 (BHFUSE BSMD1812-200-30V)"),
     ["F_PRE F701 (C960026): rated 30 V, must be >= 60 V"]),
    # MainBoardOptoInputs 5 (the lead's calls): F102's fault rating, F103 and F702 at 60 V, BUS_RDY on the real bus
    ("Lead: F_SAFETY (F102) back on the 10 A-fault 1812 part C56705121",
     lambda r: set_comp_field(r, ROLE["F_SAFETY"], "LCSC", "C56705121 (LUTE 1812L100/60GRW, 1.0 A hold, 60 V)"),
     ["F_SAFETY F102 (C56705121): max fault current 10 A, must be >= 40 A"]),
    ("Lead: F_MBUS (F103) back on the 30 V PTC C960026",
     lambda r: set_comp_field(r, ROLE["F_MBUS"], "LCSC", "C960026 (BHFUSE BSMD1812-200-30V)"),
     ["F_MBUS F103 (C960026): rated 30 V, must be >= 60 V"]),
    ("Lead: PTC_DIS (F702) back to no code (the old 0.1 A 35 V TO SIZE)",
     lambda r: set_comp_field(r, ROLE["PTC_DIS"], "LCSC", "unknown"),
     ["PTC_DIS F702 (unknown): rated None V, must be >= 60 V"]),
    ("Lead: BUS_RDY tap (R_RDY_MB_TOP) back on the board-side MOTOR_BUS",
     lambda r: move(r, ROLE["R_RDY_MB_TOP"], "1", "MOTOR_BUS"),
     ["BUS_RDY tap: R_RDY_MB_TOP must run from MOTOR_BUS_IN"]),
    # MainBoardOptoInputs 6 (re-check of 7732b9b): the PTC rule finds its fuses by net; the Power netclass check
    ("Re-check: F_TRK (F1101) back on the 30 V PTC C48985875",
     lambda r: set_comp_field(r, ROLE["F_TRK"], "LCSC", "C48985875 (LUTE 1812L300/30GR)"),
     ["F_TRK F1101 (C48985875): rated 30 V, must be >= 60 V"]),
    ("Re-check: F_SENS (F2001) on a 30 V PTC, under its 41 V floor",
     lambda r: set_comp_field(r, ROLE["F_SENS"], "LCSC", "C960026 (BHFUSE BSMD1812-200-30V)"),
     ["F_SENS F2001 (C960026): rated 30 V, must be >= 41 V"]),
    ("Re-check: a fuse not on any list (F_WS1) moved onto PACK_PROT is found by net",
     lambda r: move(r, ROLE["F_WS1"], "1", "PACK_PROT"),
     ["F_WS1 %s (C3762327): rated None V, must be >= 60 V" % ROLE["F_WS1"]]),
    ("Re-check: MOTOR_BUS_IN back to a sheet-local name the Power pattern doesn't match",
     lambda r: find(net_named(r, "MOTOR_BUS_IN"), "name").__setitem__(1, "/1. Pack input and protection/MOTOR_BUS_IN"),
     ["NETCLASS: MOTOR_BUS_IN (netlist name '/1. Pack input and protection/MOTOR_BUS_IN') matches no Power pattern"]),
    ("Re-check: MOTOR_BUS_IN exported in the Default class (7732b9b's state)",
     lambda r: find(net_named(r, "MOTOR_BUS_IN"), "class").__setitem__(1, "Default"),
     ["NETCLASS: MOTOR_BUS_IN exports as class 'Default', not Power"]),
    # MainBoardOptoInputs 7 (the lead's call on item 72): F103 is a one-time fuse with >= 1 kA DC breaking capacity
    ("Lead: F_MBUS (F103) back on the 60 V PTC C49326266 (40 A fault rating, no breaking capacity)",
     lambda r: set_comp_field(r, ROLE["F_MBUS"], "LCSC", "C49326266 (LUTE 2920L200/60GR, 2.0 A hold, 60 V, 40 A)"),
     ["F_MBUS F103 (C49326266): breaking capacity None A DC, must be >= 1000 A DC"]),
    # MainBoardMerge5 1c (CheckH7ShimAnswers, board problem 1): CHG_E's 100k is a pull-up to always-on 3V3
    ("1c: R_CHG_E_PU (R1528) back to GND (an open R803 or LNK_CHG_B reads 'no charger' on PD1, unseen)",
     lambda r: move(r, ROLE["R_CHG_E_PU"], "2", "GND"),
     ["CHG_E must have exactly one 100k pull-up to always-on 3V3"]),
    ("1c: R_CHG_E_PU (R1528) on MOD_3V3 (back-feeds an unpowered Nucleo with a charger in)",
     lambda r: move(r, ROLE["R_CHG_E_PU"], "2", "MOD_3V3"),
     ["CHG_E must have exactly one 100k pull-up to always-on 3V3"]),
    # Job 0d (CheckJob0b MUST B1, option c): the series FET in Q_KB_INV's source, and U_CON_AND's K1_ON input
    ("0d: Q_KB_ARM bypassed (drain-source shorted: KB_S on GND)",
     lambda r: bypass(r, ROLE["Q_KB_ARM"], "GND", "KB_S"),
     ["Q_KB_INV: gate K_BUF, drain KB_N, source KB_S", "KB_S must be only Q_KB_INV's source and Q_KB_ARM's drain"]),
    ("0d: Q_KB_INV's source back on GND (Q_KB_ARM left on its own)",
     lambda r: move(r, ROLE["Q_KB_INV"], "2", "GND"),
     ["Q_KB_INV: gate K_BUF, drain KB_N, source KB_S"]),
    ("0d: Q_KB_ARM's gate on K_BUF (the wrong net: a stuck K_BUF holds it on)",
     lambda r: move(r, ROLE["Q_KB_ARM"], "1", "K_BUF"),
     ["Q_KB_ARM: gate K1_ON, drain KB_S, source GND"]),
    ("0d: Q_KB_ARM's gate on K1_ON_N (the opto side, inverted)",
     lambda r: move(r, ROLE["Q_KB_ARM"], "1", "K1_ON_N"),
     ["Q_KB_ARM: gate K1_ON, drain KB_S, source GND"]),
    ("0d: R_KB_ARM_PD missing (its GND end open)",
     lambda r: new_unconnected(r, ROLE["R_KB_ARM_PD"], "2", "unconnected-(%s-Pad2)" % ROLE["R_KB_ARM_PD"]),
     ["K1_ON needs exactly one 1M pull-down to GND"]),
    ("0d: U_CON_AND's third input back on 3V3",
     lambda r: move(r, ROLE["U_CON_AND"], "6", "3V3"),
     ["CON_EN is not CON_PRE AND RDY_OR AND K1_ON"]),
]


def run(path):
    p = subprocess.run([sys.executable, os.path.join(HERE, "check_netlist.py"), path],
                       capture_output=True, text=True)
    return p.returncode, p.stdout


# Checker re-check fix 5 (2026-12-31): a partial run must never pass for the gate. Unknown case numbers are refused
# before anything runs (exit 2); a partial run prints PARTIAL RUN before its count line and exits 3 even when every
# selected case passed. The full run's output and exit code are unchanged.
ONLY = None   # quick check of some cases only
if len(sys.argv) > 3:
    try:
        ONLY = {int(x) for x in sys.argv[3].split(",")}
    except ValueError:
        print("ERROR: case list %r is not comma-separated case numbers 1-%d; nothing run" % (sys.argv[3], len(CASES)))
        sys.exit(2)
    unknown = sorted(i for i in ONLY if not 1 <= i <= len(CASES))
    if unknown:
        print("ERROR: no such case %s (cases are 1-%d); nothing run" % (unknown, len(CASES)))
        sys.exit(2)
bad = 0
code, out = run(GOOD)
print("good netlist: exit %d (%s)" % (code, out.strip().splitlines()[-1]))
bad += code != 0
for i, (name, mutate, expect) in enumerate(CASES, 1):
    if ONLY is not None and i not in ONLY:
        continue
    r = load()
    mutate(r)
    path = os.path.join(OUT, "broken%d.net" % i)
    open(path, "w").write(dump(r) + "\n")
    code, out = run(path)
    missing = [m for m in expect if m not in out]
    ok = code == 1 and not missing
    bad += not ok
    print("%-4s %d. %s: exit %d%s" % ("ok" if ok else "FAIL", i, name, code,
                                       "" if ok else "; missing " + repr(missing)))
    for line in out.splitlines():
        if any(m in line for m in expect):
            print("        " + line)
if ONLY is None:
    print("rule tests: %d of %d as expected" % (len(CASES) + 1 - bad, len(CASES) + 1))
    sys.exit(1 if bad else 0)
print("PARTIAL RUN, NOT THE GATE: cases %s only (of %d); run with no case list for the gate" % (sorted(ONLY), len(CASES)))
print("partial rule tests: %d of %d selected (the good netlist + %d cases) passed" % (len(ONLY) + 1 - bad, len(ONLY) + 1,
                                                                                   len(ONLY)))
sys.exit(1 if bad else 3)
