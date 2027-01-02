#!/usr/bin/env python3
"""RAILGAP (MainBoardMerge5 step 4, job 0; CheckStep3 nit 1, CheckStep4Plan MUSTs 3-5): rail copper kept 0.3 mm
from the safety nets, so a field short (moisture, dirt) can't hold one stuck. KiCad's bundled Python.

- STUCK HIGH: no copper of a rail (RAILS) within GAP (edge to edge) of a SAFE_HIGH net's copper. K1_HOLD and
  K1_COIL_HI (K1's high side) are checked against the rails above a logic level only (RAILS_PP: the Power-class,
  Field24, pack, 24 V and 12 V nets): they sit at 24 V when K1 is on, so a short to a logic rail can't energize K1; a
  pack or 24 V net there feeds the coil round the e-stop loop.
- STUCK LOW: no GND copper within GAP of a SAFE_LOW net (K1's low-side chain, which a GND short bypasses; the charger
  and e-stop readings, which a GND short makes read "safe").
- Copper: pads, tracks, vias and zone fills, on every copper layer (the inner layers cost nothing: their pours keep
  0.5 mm). On an inner layer the rail side is its pours and tracks only: two vias or through-hole pads near each
  other are the same gap on every layer, so they count once, on the outer layers.
- Waiver, pin pitch only (job 0b, CheckStep4V2 MUST 3): a point of a run is waived only where it lies within WAIVE_R
  of the safety net's own pad and the rail's point within WAIVE_R of the rail's own pad, those two pads are neighbors
  on one part (adjacent pins) whose own edge gap is under GAP, and the gap there is no less than the pads' own gap
  (less 0.005 mm). Every run is judged along its length (points STEP apart), so only the part inside the zone is
  waived. A part's pinout isn't a routing choice; anything closer than the pins is. Waived points make "waived
  spots", which the gate holds like spots. They are the likeliest solder bridges.
- Count gate: each spot is a (safety net, rail net, layer) cluster of hits within 2 mm; waived spots likewise. check_routing
  fails if any spot or waived spot isn't in the committed baseline (railgap_baseline.tsv), if there are more than
  the baseline has, or (job 0b, CheckStep4V2 MUST 4) if a matched one got worse: its gap shrank by more than
  0.005 mm, it has more hits, or its box grew by more than 1 mm on a side. A
  job that clears spots writes a new, shorter baseline (reviewed in its diff).
Lists: SAFE_HIGH, SAFE_LOW, RAILS, RAILS_PP and EXEMPT are reviewed by hand. test_railgap.py fails if a supply net in
the netlist (a power_in or power_out pin, or a fuse's pad) or a Power-class or Field24 net is on neither RAILS nor
EXEMPT, or if a listed name isn't on the board. Job 0b (CheckStep4V2 MUST 2) widens it: any net on a regulator's SW
or BOOT pin, and any net joined to a listed rail through a zener or a resistor of 100k or less, must be listed,
exempt by name (EXEMPT, with its reason) or a logic-rail pull-up (LOGIC_PULL_EXEMPT); see netlist_check.
"""
import math
import os
import re

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
BASELINE = os.path.join(HERE, "railgap_baseline.tsv")
GAP = 0.30            # mm, edge to edge
WAIVE_R = 0.40        # mm round each net's own pad where a pin-pitch meeting is waived (R5's GUARD_ESC)
CLUSTER = 2.0         # mm: hits of one (safety, rail, layer) closer than this are one spot
MATCH = 1.0           # mm: a spot matches a baseline spot of the same pair and layer within this of its hits

# R5's 12 guarded nets, HOLD_IN and HOLD_CH (step 4 plan), the checker's CheckStep4Plan MUST 3 list, and DRV_RUN (lead)
SAFE_HIGH = {
    "M_HB", "H7_HB", "HEARTBEAT_SEL", "WDT_AC", "WDT_B", "M_NRST", "H7_NRST", "NRST_PULL", "M_K1_ALLOW", "K1A_H7",
    "K1_ALLOW", "K_BUF",
    "HOLD_IN", "HOLD_CH",
    "DRV_HELD", "HOLD_RC", "MB_SEL", "ESTOP_OK",                    # the hold chain
    "WDT_OK", "STR_OK", "STR_Q", "STR_IN",                          # the coil-chain FET gates
    "K_SCH", "K1_ON", "K1_ON_N", "ARMED_L",                         # U717's inputs
    "START_PULSE", "START_GATE", "START_GATE_N", "QST_G",           # Start
    "K1_HOLD", "K1_COIL_HI",                                        # K1's high side (RAILS_PP only)
    "M_KBUF", "KBUF_B",                                             # the PE6 line
    "DRV_RUN",
}
SAFE_PP = {"K1_HOLD", "K1_COIL_HI"}
SAFE_LOW = {"K1_COIL_LO", "K1_Q2", "K1_Q3", "K1_Q4", "CHARGER_PRESENT", "ESTOP_SENSE"}
LOW_RAILS = {"GND"}

POWER_CLASS = {
    "BRAKE1_LO", "BRAKE2_LO", "BRAKE3_LO", "BRAKE4_LO", "BRAKE_PWR", "CHAIN_K", "CON_LO", "DIS_D", "DIS_PTC",
    "MOTOR_BUS", "MOTOR_BUS_IN", "PACK_FUSED", "PACK_IN", "PACK_PROT", "PRE_IN", "PRE_R", "PRE_R2", "PRE_SW", "PRE_TCO",
    "PUMP_LO", "PUMP_PWR", "SAFETY_24V", "STOP_RET", "SW_24V", "SW_PRE",
}
FIELD24 = {
    "AUX_SUP", "BMP1_LED_A", "BMP2_LED_A", "BUMP1_IN", "BUMP2_IN", "CON_AUX_RAW", "ESTOP_SNS_RAW", "ES_LED_A",
    "SS_LED_A", "START_SUP", "START_SUP2", "ST_LED_A",
}
SUPPLIES = POWER_CLASS | FIELD24 | {
    # logic and module supplies
    "3V3", "3V3_BUCK", "3V3_MOTOR", "3V3_PERIPH", "3V3M_ESR", "5V_AUX", "5V_DISP", "5V_EXP", "5V_RLY", "EXP_3V3",
    "MOD_VIN", "MOD_3V3", "MOD_FUSED", "NUC_VIN", "USB_VBUS", "USB_3V3",
    # the traction/aux buck and the sensor feed (CheckStep4Plan MUST 4; SENS_VIN and SENS_FUSED traced to the pack,
    # CheckStep4V2 section 2)
    "TRK_FUSED", "TRK_VIN", "TRK_VCC", "TRK_5V", "TRK_3V3", "SENS_VIN", "SENS_FUSED",
    "G12_IN", "GATE_12V",
    # wheel-sensor supplies
    "WS1_PWR", "WS2_PWR", "WS3_PWR", "WS4_PWR", "WS1_LDO", "WS2_LDO", "WS3_LDO", "WS4_LDO",
    # regulator bias pins and RC-fed supply pins (PW_VCC and RDY_VCC are fed from K_BUF through 10k, R763/R771)
    "AUX_VCC", "BUCK_VCC", "NVB_VCC", "PW_VCC", "RDY_VCC",
}
# Job 0b (CheckStep4V2 MUST 2): nodes that aren't supplies but are as stiff as one once shorted to a logic net.
NODES = {
    # P-FET gates clamped to a pack, 24 V or 12 V rail by a 15 V zener: pulled to 3.3 V, the zener conducts hard and
    # the node is a stiff source at about rail - 15 V (up to 14.4 V)
    "MOD_PG", "CON_PG", "SW_G", "PS_G", "RP_GATE", "PRE_G", "TRK_PG", "SV_G", "BRK_PG",
    # coil clamp nodes, a 15 V zener from BRAKE_PWR / CHAIN_K: the same as the gates
    "BRAKE1_CL", "BRAKE2_CL", "BRAKE3_CL", "BRAKE4_CL", "CON_CL",
    # the buck switch and boot nodes (the SW pins are typed "output"; BOOT = SW + 5 V)
    "BUCK_SW", "TRK_SW", "AUX_SW", "NVB_SW", "BUCK_BOOT", "TRK_BOOT", "AUX_BOOT", "NVB_BOOT",
    # the gate drivers' drain nodes, 47k from the clamped gates (up to about 14 V behind 47k)
    "MOD_DRV", "CON_PGD", "PRE_DRV", "SW_DRV", "TRK_DRV",
    # 10k from a 24 V rail (to an LED): enough to pull a high-Z logic net high; 24 V if the LED opens
    "ARM_A", "TRIP_A",
    # FET gate dividers, 100k from CHAIN_K, not clamped (about 12 V)
    "PRE_ON", "SW_ON_K",
    # the wheel LDOs' feedback tops (0R to WSn_LDO: the same node) and the sensor signals (10k from WSn_PWR)
    "WS1_FBT", "WS2_FBT", "WS3_FBT", "WS4_FBT", "WS1_SIG", "WS2_SIG", "WS3_SIG", "WS4_SIG",
    # job 0c (CheckJob0b MUST A1): behind a FET channel, an LED or an opto LED, or fed from a 24 V guarded net
    "CON_GH",       # Q722's drain, CHAIN_K while the contactor is on
    "CON_G",        # Q706's gate: 10k (R758) from CON_GH, clamped by D722 (12 V); 3.3 V on it closes the contactor
    "BRK_HSD",      # Q906's drain, from GATE_12V (12 V, stiff)
    "BRAKE_G12",    # 4.7k (R914) from BRK_HSD
    "BRAKE1_G", "BRAKE2_G", "BRAKE3_G", "BRAKE4_G",  # the brake FETs' gates, 100R from BRAKE_G12 (12 V when on)
    "PS_TOP",       # Q401's drain, PACK_PROT while sensing
    "PRE_DRV2", "SW_DRV2",  # the middle of the series gate-driver FETs (up to ~14 V behind 47k)
    "QST_DRV",      # 47k (R706) from QST_G, which sits at STOP_RET
    "TRIP_K",       # the TRIPPED LED's cathode, ~22 V behind TRIP_A's 10k and the LED
    "OPT_A",        # 10k (R751) from K1_COIL_HI into U709's LED
    "OPT_B",        # between U709's and U715's LEDs, ~1.2 V above K1_COIL_LO
    # logic-level nodes stiff enough to be rails (through 1k or less, or a FET channel, from a logic rail)
    "PERIPH_QOD",   # 100R (R205) from 3V3_PERIPH
    "TFT_BL_OUT",   # Q1902's drain, switched 3V3_PERIPH
    "BMP1_LED_D", "BMP2_LED_D", "ES_LED_D", "SS_LED_D", "ST_LED_D",  # 330R from 3V3 / MOD_3V3 / 3V3_PERIPH
}
RAILS = SUPPLIES | NODES
# the rails at a logic level (5.5 V or less); every other rail is RAILS_PP, held from K1's high side too
LOGIC_RAILS = {"3V3", "3V3_BUCK", "3V3_MOTOR", "3V3_PERIPH", "3V3M_ESR", "5V_AUX", "5V_DISP", "5V_EXP", "5V_RLY",
               "EXP_3V3", "MOD_3V3", "USB_VBUS", "USB_3V3", "TRK_5V", "TRK_3V3", "PW_VCC", "RDY_VCC",
               "AUX_VCC", "BUCK_VCC", "NVB_VCC", "TRK_VCC",
               "PERIPH_QOD", "TFT_BL_OUT", "BMP1_LED_D", "BMP2_LED_D", "ES_LED_D", "SS_LED_D", "ST_LED_D"}
RAILS_PP = RAILS - LOGIC_RAILS
# named exemptions, each with its reason (the list test names anything else it finds)
EXEMPT = {
    "GND": "the ground: SAFE_LOW's stuck-low check covers it",
    "K1_SENSE": "100k from CHAIN_K into a clamped divider (the K1 contact sense): weak (CheckStep4V2 MUST 2)",
    "SW24_SENSE": "100k from SW_24V into a clamped divider: weak (CheckStep4V2 MUST 2)",
    "BRAKE1_SNS": "100k from BRAKE1_LO into a clamped divider: weak (CheckStep4V2 MUST 2)",
    "BRAKE2_SNS": "100k from BRAKE2_LO into a clamped divider: weak (CheckStep4V2 MUST 2)",
    "BRAKE3_SNS": "100k from BRAKE3_LO into a clamped divider: weak (CheckStep4V2 MUST 2)",
    "BRAKE4_SNS": "100k from BRAKE4_LO into a clamped divider: weak (CheckStep4V2 MUST 2)",
    "TMR_HI": "an RC timer node; its feed is DNP (CheckStep4V2 MUST 2)",
    "CON_AUX": "its feed is DNP (CheckStep4V2 MUST 2)",
    "NVB_FB": "NVB's feedback divider, 100k from NUC_VIN: about 0.8 V, can't pull a logic net high",
    "WS1_FB": "U2001's feedback divider, 68k from WS1_FBT: about 1.2 V (ASSUMED TPS7A4001 Vref)",
    "WS2_FB": "U2003's feedback divider, 68k from WS2_FBT: about 1.2 V (ASSUMED TPS7A4001 Vref)",
    "WS3_FB": "U2005's feedback divider, 68k from WS3_FBT: about 1.2 V (ASSUMED TPS7A4001 Vref)",
    "WS4_FB": "U2007's feedback divider, 68k from WS4_FBT: about 1.2 V (ASSUMED TPS7A4001 Vref)",
    "WS1_F": "clamped to 5.1 V by D2002 (BZT52C5V1), 20k from WS1_PWR: a logic-level input",
    "WS2_F": "clamped to 5.1 V by its BZT52C5V1, 20k from WS2_PWR: a logic-level input",
    "WS3_F": "clamped to 5.1 V by its BZT52C5V1, 20k from WS3_PWR: a logic-level input",
    "WS4_F": "clamped to 5.1 V by its BZT52C5V1, 20k from WS4_PWR: a logic-level input",
}
# Rule exemption, named here so the test can apply it: a net whose only link to a rail is a resistor (no zener) from
# a LOGIC_RAILS rail is a pull-up or a divider on a signal. A short to it can pull a high-Z safety input high only
# through that resistor, to no more than a logic high. Holding every one of them (about 75) 0.3 mm off the safety
# nets would close the board. DECISION for the lead (CheckStep4V2 MUST 2): ASSUMED acceptable; the test lists them.
LOGIC_PULL_EXEMPT = True
# Job 0c (CheckJob0b NIT 5): the exemption holds for safety nets driven push-pull (a pull of 4.7k or more can't beat
# an LVC or MCU output). It doesn't for the nets whose safe state is held by a resistor: K1_ALLOW, K1A_H7 and
# M_K1_ALLOW (R779 100k makes "an open or unpowered line drops K1"), HOLD_RC and HOLD_CH (an RC hold node) and MB_SEL
# (if R745 is open). Those are held against the logic-rail pull-ups too, named here so the board check can use them
# without the netlist; test_railgap fails if this list and netlist_check's differ.
PULL_HELD = {"K1_ALLOW", "K1A_H7", "M_K1_ALLOW", "HOLD_RC", "HOLD_CH", "MB_SEL"}
LOGIC_PULLS = {
    "AUX_FB", "BL_PG", "CHG_E", "CHG_INH_N", "CHG_OVR_N", "CS_E", "DISP_MISO", "ESP_EN", "ESP_IO0", "EXP_ENC1_A",
    "EXP_ENC1_B", "EXP_ENC2_A", "EXP_ENC2_B", "EXP_UARTA_RX", "EXP_UARTA_TX", "EXP_UARTB_RX", "EXP_UARTB_TX",
    "H7_STRAP", "K1_COIL_SENSE", "KB_N", "MDDS_OE_N", "MDD_N", "M_CHG", "N_BUMP1", "N_BUMP2", "N_CAN_TX", "N_DISP_CS",
    "N_I2C2_SCL", "N_I2C2_SDA", "N_I2C4_SCL", "N_I2C4_SDA", "N_PA15", "N_PB15", "N_UARTA_TX", "N_UARTB_TX", "OLED_SCL",
    "OLED_SDA", "ONB_N", "PERIPH_OK", "PF_AT_LIM_N", "PF_BOARD_PRESENT_N", "PF_NFAULT_N", "PF_REGEN_N", "PF_SHORT_N",
    "POR_OK", "PR_AT_LIM_N", "PR_BOARD_PRESENT_N", "PR_NFAULT_N", "PR_REGEN_N", "PR_SHORT_N", "SCL", "SDA", "ST_RC",
    "TRIP_G", "TRK_FB", "U0RXD", "USB_OE_N", "WDT_R150",
}


def short(n):
    return n.split("/")[-1]


# ---- the list test's netlist reading (job 0b, CheckStep4V2 MUST 2) ----
SWPIN_RE = re.compile(r"^(SW|BOOT|BST|LX|PH|CB)(_|\d|$)")


def r_ohms(value):
    """A resistor's value in ohms from the schematic's value field ('10k 0.25W', '4.7k', '0R', '1M'), or None
    (DNP, or unreadable)."""
    if "DNP" in value or not value.strip():
        return None
    v = value.strip().split()[0].replace("Ω", "")
    m = re.match(r"^(\d+)([RkKM])(\d+)$", v) or re.match(r"^(\d*\.?\d+)([RkKM]?)$", v)
    if not m:
        return None
    g = m.groups()
    num = float(g[0] + ("." + g[2] if len(g) > 2 and g[2] else ""))
    return num * {"R": 1, "": 1, "k": 1e3, "K": 1e3, "M": 1e6}[g[1]]


def read_netlist(path):
    """({net: [(ref, pin, pinfunction, pintype)]}, {ref: (value, lib part)}) from a kicad-cli netlist."""
    s = open(path).read()
    comps = {}
    for m in re.finditer(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\)(.*?)\(sheetpath', s, re.S):
        part = re.search(r'\(part "([^"]*)"\)', m.group(3))
        comps[m.group(1)] = (m.group(2), part.group(1) if part else "")
    nets = {}
    for blk in re.split(r"\(net\s*\(code", s)[1:]:
        name = short(re.search(r'\(name "([^"]*)"', blk).group(1))
        nets[name] = [(ref, pin, fn or "", pt) for ref, pin, fn, pt in re.findall(
            r'\(ref "([^"]+)"\)\s*\(pin "([^"]*)"\)\s*(?:\(pinfunction "([^"]*)"\)\s*)?\(pintype "([a-z_]+)"\)', blk)]
    return nets, comps


# Job 0c (CheckJob0b MUST A1): guarded nets that themselves carry 24 V; the list test starts from them as from a rail
HOT_GUARDED = {"QST_G", "K1_COIL_HI", "K1_HOLD"}
PULL_MAX_LOGIC = 1e3    # ohms: a logic rail through this or less is a rail, not a pull-up
OPTO_RE = re.compile(r"LTV-?817|PC817|TLP2|EL817")


def _links(ref, val, part, ps):
    """The conducting links of one part, as [(net a, net b, kind, ohms)]: a resistor (ohms), a zener, any other diode
    or LED (each pin pair of a dual), a FET's drain-source or a BJT's collector-emitter, an opto's LED (pins 1-2).
    ps: [(pin, pinfunction, net)]."""
    if "DNP" in val:
        return []
    out = []
    byp = {p_: (f_, n_) for p_, f_, n_ in ps}
    nets_ = sorted({n_ for _, _, n_ in ps})
    if ref.startswith("R") and len(byp) == 2 and len(nets_) == 2:
        o = r_ohms(val)
        if o is not None:
            out.append((nets_[0], nets_[1], "R " + val.split()[0], o))
    elif ref.startswith("D") and 2 <= len(byp) <= 3:
        zen = "Zener" in part or val.startswith(("BZT", "MMSZ"))
        kind = "zener" if zen else ("LED" if part == "LED" or "LED" in val else "diode")
        an = [n_ for f_, n_ in byp.values() if f_.startswith("A_")]
        ca = [n_ for f_, n_ in byp.values() if f_.startswith("K_")]
        co = [n_ for f_, n_ in byp.values() if f_.startswith("COM")]
        if zen or not (an and ca):
            # a zener conducts both ways (forward, and reverse at Vz); so do a bidirectional TVS and a diode whose
            # pins aren't named
            for i in range(len(nets_)):
                for j in range(i + 1, len(nets_)):
                    out.append((nets_[i], nets_[j], kind, None))
        else:
            # forward only: anode to cathode (a series dual: anode to COM, COM to cathode)
            for x in an:
                for y in (co or ca):
                    out.append((x, y, kind + " (forward)", "fwd"))
            for x in co:
                for y in ca:
                    out.append((x, y, kind + " (forward)", "fwd"))
    elif ref.startswith("Q"):
        d = {n_ for f_, n_ in byp.values() if f_.startswith(("D_", "C_"))}
        so = {n_ for f_, n_ in byp.values() if f_.startswith(("S_", "E_"))}
        for x in d:
            for y in so:
                if x != y:
                    out.append((x, y, "FET/BJT channel", None))
    elif ref.startswith("U") and OPTO_RE.search(val + " " + part) and "1" in byp and "2" in byp:
        if byp["1"][1] != byp["2"][1]:
            out.append((byp["1"][1], byp["2"][1], "opto LED", None))
    return out


def netlist_check(path, rails=None, exempt=None):
    """The list test. Returns (found, missing, logic_pull): found = {net: reasons} for every net that must be
    classified; missing = those on no list and not exempt; logic_pull = those exempt only as a logic-rail pull-up.
    A net must be classified if it has a power_in/power_out pin, an F part's pad or a regulator's SW/BOOT pin, or if
    it is joined to a listed rail (not GND) or a HOT_GUARDED net by a resistor of 100k or less, a zener or any other
    diode or LED, a FET's or BJT's channel, or an opto's LED (job 0c, CheckJob0b MUST A1). A logic-rail pull-up is a
    net joined only by resistors over PULL_MAX_LOGIC from LOGIC_RAILS; through 1k or less it's a rail."""
    rails = RAILS if rails is None else rails
    exempt = EXEMPT if exempt is None else exempt
    nets, comps = read_netlist(path)
    found = {}
    pins = {}
    for n, nodes in nets.items():
        for ref, pin, fn, pt in nodes:
            pins.setdefault(ref, []).append((pin, fn, n))
            if pt in ("power_in", "power_out"):
                found.setdefault(n, set()).add(pt)
            if re.match(r"^F\d", ref):
                found.setdefault(n, set()).add("fuse " + ref)
            if ref.startswith("U") and SWPIN_RE.match(fn):
                found.setdefault(n, set()).add("%s pin %s (%s)" % (ref, pin, fn))
    src = (rails - LOW_RAILS) | HOT_GUARDED
    via_logic_only = {}
    for ref, (val, part) in comps.items():
        for a, b_, kind, ohm in _links(ref, val, part, pins.get(ref, [])):
            fwd = ohm == "fwd"
            ohm = None if fwd else ohm
            if ohm is not None and ohm > 100e3:
                continue
            for x, y in (((a, b_),) if fwd else ((a, b_), (b_, a))):
                if x in src and y not in rails and not y.startswith("unconnected"):
                    found.setdefault(y, set()).add("%s %s from %s" % (ref, kind, x))
                    lo = ohm is not None and ohm > PULL_MAX_LOGIC and x in LOGIC_RAILS
                    via_logic_only[y] = via_logic_only.get(y, True) and lo
    known = rails | LOW_RAILS | set(exempt) | SAFE_HIGH | SAFE_LOW
    logic_pull = sorted(n for n in found if n not in known and LOGIC_PULL_EXEMPT and via_logic_only.get(n)
                        and not any(r_.startswith(("power", "fuse")) or " pin " in r_ for r_ in found[n]))
    missing = sorted(n for n in found if n not in known and n not in logic_pull)
    return found, missing, logic_pull


def pair_kind(s, r):
    """'H' if rail net r is checked against safety net s (stuck high), 'L' for stuck low, else None."""
    if s in SAFE_HIGH:
        if r in (RAILS_PP if s in SAFE_PP else RAILS):
            return "H"
        if s in PULL_HELD and r in LOGIC_PULLS:
            return "H"
    if s in SAFE_LOW and r in LOW_RAILS:
        return "L"
    return None


# ---- geometry: items as lists of segments (x0, y0, x1, y1, radius), mm ----
def _poly_segs(ps):
    out = []
    for i in range(ps.OutlineCount()):
        chains = [ps.Outline(i)] + [ps.Hole(i, h) for h in range(ps.HoleCount(i))]
        for ch in chains:
            n = ch.PointCount()
            for k in range(n):
                a, c = ch.CPoint(k), ch.CPoint((k + 1) % n)
                out.append((p.ToMM(a.x), p.ToMM(a.y), p.ToMM(c.x), p.ToMM(c.y), 0.0))
    return out


def _closest(a, c):
    """Closest points of two segments a, c (each x0, y0, x1, y1, r): (edge gap, point on a, point on c)."""
    ax, ay, bx, by = a[0], a[1], a[2], a[3]
    cx, cy, dx, dy = c[0], c[1], c[2], c[3]

    def proj(px, py, sx, sy, ex, ey):
        vx, vy = ex - sx, ey - sy
        L = vx * vx + vy * vy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - sx) * vx + (py - sy) * vy) / L))
        return sx + t * vx, sy + t * vy
    best = None
    for (px, py), (sx, sy, ex, ey), on_a in (((ax, ay), (cx, cy, dx, dy), True), ((bx, by), (cx, cy, dx, dy), True),
                                             ((cx, cy), (ax, ay, bx, by), False), ((dx, dy), (ax, ay, bx, by), False)):
        qx, qy = proj(px, py, sx, sy, ex, ey)
        d = math.hypot(qx - px, qy - py)
        if best is None or d < best[0]:
            best = (d, (px, py), (qx, qy)) if on_a else (d, (qx, qy), (px, py))
    # a proper crossing: distance 0 at the intersection
    den = (bx - ax) * (dy - cy) - (by - ay) * (dx - cx)
    if den != 0:
        t = ((cx - ax) * (dy - cy) - (cy - ay) * (dx - cx)) / den
        u = ((cx - ax) * (by - ay) - (cy - ay) * (bx - ax)) / den
        if 0 <= t <= 1 and 0 <= u <= 1:
            ix, iy = ax + t * (bx - ax), ay + t * (by - ay)
            best = (0.0, (ix, iy), (ix, iy))
    return best[0] - a[4] - c[4], best[1], best[2]


def _inside(ps_segs, x, y):
    """Even-odd point-in-polygon on a pad's outline segments."""
    ins = False
    for (x0, y0, x1, y1, _) in ps_segs:
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            ins = not ins
    return ins


class Item:
    __slots__ = ("net", "kind", "ref", "segs", "bb", "fp", "pad")

    def __init__(self, net, kind, ref, segs, fp=None, pad=None):
        self.net, self.kind, self.ref, self.segs, self.fp, self.pad = net, kind, ref, segs, fp, pad
        xs = [v for s in segs for v in (s[0], s[2])]
        ys = [v for s in segs for v in (s[1], s[3])]
        r = max(s[4] for s in segs)
        self.bb = (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)


def items(b, nets, layer, zones):
    out = []
    for t in b.GetTracks():
        n = short(t.GetNetname())
        if n not in nets:
            continue
        if t.Type() == p.PCB_VIA_T:
            if t.IsOnLayer(layer) and t.FlashLayer(layer):
                q = t.GetPosition()
                x, y = p.ToMM(q.x), p.ToMM(q.y)
                out.append(Item(n, "via", "via (%.3f, %.3f)" % (x, y), [(x, y, x, y, p.ToMM(t.GetWidth(layer)) / 2)]))
        elif t.GetLayer() == layer:
            s, e = t.GetStart(), t.GetEnd()
            out.append(Item(n, "trk", "track", [(p.ToMM(s.x), p.ToMM(s.y), p.ToMM(e.x), p.ToMM(e.y),
                                                 p.ToMM(t.GetWidth()) / 2)]))
    for f in b.GetFootprints():
        for pd in f.Pads():
            n = short(pd.GetNetname())
            if n in nets and pd.IsOnLayer(layer) and pd.FlashLayer(layer):
                sg = _poly_segs(pd.GetEffectivePolygon(layer, p.ERROR_INSIDE))
                if sg:
                    out.append(Item(n, "pad", "%s.%s" % (f.GetReference(), pd.GetNumber()), sg, f, pd))
    if zones:
        for z in b.Zones():
            n = short(z.GetNetname())
            if n in nets and not z.GetIsRuleArea() and z.IsOnLayer(layer):
                sg = _poly_segs(z.GetFilledPolysList(layer))
                if sg:
                    out.append(Item(n, "pour", "pour", sg))
    return out


class Grid:
    def __init__(self, cell=1.0):
        self.c, self.g = cell, {}

    def add(self, seg, it):
        c = self.c
        r = seg[4]
        for gx in range(int(math.floor((min(seg[0], seg[2]) - r) / c)), int(math.floor((max(seg[0], seg[2]) + r) / c)) + 1):
            for gy in range(int(math.floor((min(seg[1], seg[3]) - r) / c)), int(math.floor((max(seg[1], seg[3]) + r) / c)) + 1):
                self.g.setdefault((gx, gy), []).append((seg, it))

    def near(self, seg, m):
        c = self.c
        r = seg[4] + m
        seen = set()
        for gx in range(int(math.floor((min(seg[0], seg[2]) - r) / c)), int(math.floor((max(seg[0], seg[2]) + r) / c)) + 1):
            for gy in range(int(math.floor((min(seg[1], seg[3]) - r) / c)), int(math.floor((max(seg[1], seg[3]) + r) / c)) + 1):
                for e in self.g.get((gx, gy), ()):
                    k = id(e[0])
                    if k not in seen:
                        seen.add(k)
                        yield e


# ---- the waiver ----
def _neighbors(fp):
    """For each pad number of a part, the set of pad numbers next to it: centers within 1.25x the pad's nearest."""
    pads = [(pd.GetNumber(), p.ToMM(pd.GetPosition().x), p.ToMM(pd.GetPosition().y)) for pd in fp.Pads()]
    nb = {}
    for n1, x1, y1 in pads:
        ds = [(math.hypot(x2 - x1, y2 - y1), n2) for n2, x2, y2 in pads if (n2, x2, y2) != (n1, x1, y1)]
        if not ds:
            continue
        dmin = min(d for d, _ in ds)
        nb.setdefault(n1, set()).update(n2 for d, n2 in ds if d <= 1.25 * dmin + 0.01 and n2 != n1)
    return nb


def _pad_segs(pd, layer, cache):
    # keyed by names and position, not id(): SWIG proxies are temporary and their ids get reused
    k = (pd.GetParentFootprint().GetReference(), pd.GetNumber(), pd.GetPosition().x, pd.GetPosition().y, layer)
    if k not in cache:
        cache[k] = _poly_segs(pd.GetEffectivePolygon(layer, p.ERROR_INSIDE))
    return cache[k]


def _seg_gap(A, B):
    """Edge gap between two lists of segments (polygons: radius 0)."""
    return min(_closest(a, c)[0] for a in A for c in B)


def waiver_pairs(b, cache=None, kindfn=None, safe=None):
    """Job 0b (CheckStep4V2 MUST 3): the pin-pitch waivers. For each part, each pair of adjacent pads (a safety net's
    and a rail's that pair_kind holds apart) whose own edge gap is under GAP, on each copper layer both are on:
    {layer: [(ref, safety pad segs, rail pad segs, pad gap, safe net, rail net, s pad no, r pad no)]}. A pair whose
    pads are GAP or more apart gets no waiver: any hit there is a routing choice."""
    cache = {} if cache is None else cache
    kindfn = pair_kind if kindfn is None else kindfn
    safe = (SAFE_HIGH | SAFE_LOW) if safe is None else safe
    out = {}
    for fp in b.GetFootprints():
        pads = list(fp.Pads())
        if len(pads) < 2:
            continue
        nb = None
        for sp_ in pads:
            sn = short(sp_.GetNetname())
            if sn not in safe:
                continue
            for rp_ in pads:
                rn = short(rp_.GetNetname())
                if kindfn(sn, rn) is None:
                    continue
                if nb is None:
                    nb = _neighbors(fp)
                a_, c_ = sp_.GetNumber(), rp_.GetNumber()
                if c_ not in nb.get(a_, ()) and a_ not in nb.get(c_, ()):
                    continue
                for L in (p.F_Cu, p.B_Cu):
                    if not (sp_.IsOnLayer(L) and rp_.IsOnLayer(L)):
                        continue
                    S_, R_ = _pad_segs(sp_, L, cache), _pad_segs(rp_, L, cache)
                    g = _seg_gap(S_, R_)
                    if g < GAP:
                        out.setdefault(L, []).append((fp.GetReference(), S_, R_, g, sn, rn, a_, c_))
    return out


def _within(segs, x, y, r):
    return _inside(segs, x, y) or min(_closest((x, y, x, y, 0.0), s_)[0] for s_ in segs) <= r


def _waive_at(wp, layer, sn, rn, P, Q, d):
    """The part whose pin pitch waives a hit of gap d between P (on the safety copper) and Q (on the rail's), or
    None: P within WAIVE_R of that part's safety pad, Q within WAIVE_R of its adjacent rail pad, and d no less than
    those two pads' own gap (less 0.005 mm)."""
    for ref, S_, R_, g, sn_, rn_, _, _ in wp.get(layer, ()):
        if sn_ == sn and rn_ == rn and d >= g - 0.005 and _within(S_, P[0], P[1], WAIVE_R) and \
                _within(R_, Q[0], Q[1], WAIVE_R):
            return ref
    return None


STEP = 0.05     # mm between the sample points along a safety segment


def _samples(sg):
    x0, y0, x1, y1, r = sg
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(1, int(math.ceil(L / STEP)))
    return [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, r) for k in range(n + 1)]


def spots(b, gap=GAP, waive=True, kindfn=None, safe_set=None, rail_set=None):
    """Every hit (a safety item and a rail item closer than gap), then the spots. Returns (spots, waived spots).
    Job 0b (CheckStep4V2 MUST 3): each (safety item, rail item) pair is judged along its whole run, at points STEP
    apart on the safety copper, not at one point. Points the pin pitch waives (_waive_at) make the pair's waived
    hit; any other point makes its hit (the closest such point). So a run that hugs the next pin, or that leaves the
    waiver zone still inside gap, is a spot. A spot is a dict: safe, rail, kind, layer, gap (min), x, y (closest point
    on the safety copper, mm, KiCad coordinates), box (of the hits' points), n (hits), refs (pads involved), waived."""
    names = {short(ni.GetNetname()) for ni in b.GetNetsByNetcode().values()}
    kindfn = pair_kind if kindfn is None else kindfn
    safe = ((SAFE_HIGH | SAFE_LOW) if safe_set is None else safe_set) & names
    rails = ((RAILS | LOW_RAILS | LOGIC_PULLS) if rail_set is None else rail_set) & names
    cache = {}
    wp = waiver_pairs(b, cache, kindfn, safe) if waive else {}
    hits, whits = [], []
    for layer in b.GetEnabledLayers().CuStack():
        lname = b.GetLayerName(layer)
        S = items(b, safe, layer, False)
        if not S:
            continue
        G = Grid()
        inner = layer not in (p.F_Cu, p.B_Cu)
        for it in items(b, rails, layer, True):
            if inner and it.kind in ("via", "pad"):
                continue
            for sg in it.segs:
                G.add(sg, it)
        for si in S:
            pairs = {}
            for sg in si.segs:
                for rs, ri in G.near(sg, gap):
                    if kindfn(si.net, ri.net) is None:
                        continue
                    if _closest(sg, rs)[0] < gap:
                        pairs.setdefault(id(ri), (ri, {}))[1].setdefault(id(sg), (sg, []))[1].append(rs)
            for ri, segmap in pairs.values():
                kd = kindfn(si.net, ri.net)
                bad, ok = None, None
                for sg, rss in segmap.values():
                    for (x, y, r) in _samples(sg):
                        best = None
                        for rs in rss:
                            d, ps, pr = _closest((x, y, x, y, r), rs)
                            if best is None or d < best[0]:
                                best = (d, ps, pr)
                        d, ps, pr = best
                        if d >= gap:
                            continue
                        w = _waive_at(wp, layer, si.net, ri.net, ps, pr, d) if waive else None
                        if w:
                            if ok is None or d < ok[0]:
                                ok = (d, ps, pr, w)
                        elif bad is None or d < bad[0]:
                            bad = (d, ps, pr, None)
                for res, out in ((bad, hits), (ok, whits)):
                    if res is None:
                        continue
                    d, ps, pr, w = res
                    out.append({"safe": si.net, "rail": ri.net, "kind": kd, "layer": lname, "layer_id": layer,
                                "gap": max(d, 0.0), "sx": ps[0], "sy": ps[1], "rx": pr[0], "ry": pr[1],
                                "sref": si.ref, "rref": ri.ref, "skind": si.kind, "rkind": ri.kind,
                                "sfp": si.fp.GetReference() if si.fp else None,
                                "rfp": ri.fp.GetReference() if ri.fp else None, "waived_at": w})
    ws = cluster(whits)
    for s_ in ws:
        s_["waived"] = True
    return cluster(hits), ws


# ---- WIDEGAP (job 0d.3: CheckJob0c0d MUST 2, and the lead's heartbeat decision) ----
# S, coil sink: K1's coil low side (K1_COIL_LO, K1_Q2, K1_Q3, K1_Q4) held GAP from every net that can sink the coil
# current, not only GND. K1 holds while its coil sees more than 1.2 V, so anything under about 27 kohm to a low node
# (a logic rail, a push-pull output, a FET-switched node) keeps K1 on past the chain FETs it bypasses. Every net on
# the board is an aggressor except SINK_EXEMPT (each with its reason) and GND (RAILGAP's stuck-low row holds it).
# Two chain nets are held from each other too (a short bypasses the FETs between them), except one node.
# D, heartbeat data: the heartbeat nets held GAP from every clock and data line (DATA_RE). A short to a toggling line
# feeds U601 edges through C601 while the M4 is hung, so the watchdog layer is lost.
# G, gate hold (the lead's call on CheckJob0c0d's screen): the coil-path gates WDT_OK (Q703), STR_OK (Q727) and
# K1_ALLOW (Q729) held GAP from every push-pull output net (PUSH_PULL): a driven-high net shorted to one holds that
# layer allowed (MUST 3's class). PUSH_PULL is pushpull_nets.txt, written by pushpull_from_netlist() and checked
# against the netlist by test_railgap: nets with an output or tri-state pin, the GPIO pins of the ESP32 and the I/O
# expanders (their bidirectional pins), and the H7's socket pins; less the rails (RAILGAP's).
# Same copper, sampling and pin-pitch waiver as RAILGAP. Gate: no spot at all; waived spots only as listed in
# WIDE_WAIVED_OK (pin pitch, a part's own pins). check_routing prints the WIDEGAP line.
COIL_CHAIN = ["K1_COIL_LO", "K1_Q2", "K1_Q3", "K1_Q4"]      # coil end first: Q703, Q727, JP701 (Q_CHG DNP), Q729
CHAIN_SAME = {frozenset(("K1_Q3", "K1_Q4"))}               # JP701 is bridged as built: one node
SINK_EXEMPT = {
    "GND": "RAILGAP's stuck-low rows hold it",
    "OPT_B": "U715's LED node: a short only darkens U715, so K1_ON stays low and nothing arms (CheckJob0c0d MUST 2)",
}
HB_NETS = {"H7_HB", "HEARTBEAT_SEL", "WDT_B", "WDT_AC", "M_HB"}
DATA_RE = re.compile(r"^(.*(^|_)(TXD?|RXD?|TXB|TX_[A-Z]|RX_[A-Z]|SCK|SCL|SDA|MOSI|MISO|CS|DC|NSS)(_[A-Z0-9]+)?"
                     r"|.*(^|_)(TX|RX|SCK|SCL|SDA|MOSI|MISO|CS|DC)[A-Z0-9]?(_[A-Z0-9]+)?"
                     r"|CANH|CANL|N_CAN_(RX|TX)|U0(RX|TX)D|CH_(RXD|TXD|TXD_R|TXB)"
                     r"|.*PWM.*|(M_)?WS[1-4](_SIG|_F|_E|_B)?|N_ENC[12]_[AB]|ENC[12][AB]_B|EXP_ENC[12]_[AB]|ESP4)$")
DATA_NOT = {"SS_LED_A", "SS_LED_D", "CAN_TERM"}
# Waived spots the gate accepts (pin pitch): (safe, rail, part). Each is a part's own adjacent pins.
WIDE_WAIVED_OK = set()


G_NETS = ["WDT_OK", "STR_OK", "K1_ALLOW"]
PP_PARTS = {"U401", "U501", "U504", "U1601"}          # ESP32, TCA9534, TCA9535 x2: GPIO pins drive push-pull
PP_SOCKETS = {"J1501", "J1502", "J1503", "J1504", "J1505"}   # the H7's Zio / ST morpho sockets
PP_FILE = os.path.join(HERE, "pushpull_nets.txt")


def pushpull_from_netlist(path):
    """The push-pull output nets of a kicad-cli netlist (see G above), sorted."""
    nets, _ = read_netlist(path)
    out = set()
    for n, nodes in nets.items():
        if n.startswith("unconnected") or n in RAILS or n in LOW_RAILS or n in LOGIC_RAILS or n in EXEMPT:
            continue
        for ref, pin, fn, pt in nodes:
            if pt in ("output", "tri_state") or (pt == "bidirectional" and ref in PP_PARTS) or ref in PP_SOCKETS:
                out.add(n)
    return sorted(out)


def read_pushpull(path=PP_FILE):
    if not os.path.exists(path):
        return set()
    return {ln.strip() for ln in open(path) if ln.strip() and not ln.startswith("#")}


PUSH_PULL = read_pushpull()


def is_data(n):
    return n not in DATA_NOT and n not in HB_NETS and bool(DATA_RE.match(n))


def wide_kind(s, r):
    """'S' if net r is held from coil-chain net s, 'D' if data line r is held from heartbeat net s, else None."""
    if s in COIL_CHAIN:
        if r in COIL_CHAIN:
            if COIL_CHAIN.index(s) < COIL_CHAIN.index(r) and frozenset((s, r)) not in CHAIN_SAME:
                return "S"
            return None
        if r in SINK_EXEMPT or r.startswith("unconnected") or r == "":
            return None
        return "S"
    if s in HB_NETS and is_data(r):
        return "D"
    if s in G_NETS and r in PUSH_PULL and r != s:
        return "G"
    return None


def wide_spots(b, gap=GAP):
    """WIDEGAP's (spots, waived spots), as spots()."""
    names = {short(ni.GetNetname()) for ni in b.GetNetsByNetcode().values()}
    return spots(b, gap, True, wide_kind, set(COIL_CHAIN) | HB_NETS | set(G_NETS), names)


def wide_gate(sp, ws):
    """WIDEGAP's failures: every spot, and every waived spot not in WIDE_WAIVED_OK."""
    return list(sp) + [w for w in ws if not any((w["safe"], w["rail"], r_) in WIDE_WAIVED_OK for r_ in w["at"])]


def cluster(hits):
    cl = []
    for h in sorted(hits, key=lambda h: h["gap"]):
        for c in cl:
            c0 = c[0]
            if (c0["safe"], c0["rail"], c0["layer"]) == (h["safe"], h["rail"], h["layer"]) and \
                    any(math.hypot(x["sx"] - h["sx"], x["sy"] - h["sy"]) < CLUSTER for x in c):
                c.append(h)
                break
        else:
            cl.append([h])
    out = []
    for c in cl:
        h = c[0]
        refs = sorted({x["sref"] for x in c if x["skind"] == "pad"} | {x["rref"] for x in c if x["rkind"] == "pad"})
        out.append({"safe": h["safe"], "rail": h["rail"], "kind": h["kind"], "layer": h["layer"], "gap": h["gap"],
                    "x": h["sx"], "y": h["sy"], "n": len(c), "refs": refs,
                    "box": (min(x["sx"] for x in c), min(x["sy"] for x in c), max(x["sx"] for x in c),
                            max(x["sy"] for x in c)),
                    "what": sorted({"%s-%s" % (x["skind"], x["rkind"]) for x in c}), "waived": False,
                    "at": sorted({x["waived_at"] for x in c if x.get("waived_at")})})
    out.sort(key=lambda s: (s["kind"], s["safe"], s["rail"], s["layer"], s["x"], s["y"]))
    return out


# ---- baseline and count gate ----
HEAD = "safe\trail\tkind\tlayer\tgap_mm\tx\ty\tbox_x0\tbox_y0\tbox_x1\tbox_y1\thits\tpads\twhat\twaived"


def write_tsv(path, sp):
    with open(path, "w") as f:
        f.write(HEAD + "\n")
        for s in sp:
            f.write("%s\t%s\t%s\t%s\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%d\t%s\t%s\t%s\n" % (
                s["safe"], s["rail"], s["kind"], s["layer"], s["gap"], s["x"], s["y"], s["box"][0], s["box"][1],
                s["box"][2], s["box"][3], s["n"], " ".join(s["refs"]) or "-", ",".join(s["what"]),
                ("waived at " + " ".join(s.get("at", []))) if s.get("waived") else "-"))


def read_tsv(path):
    out = []
    if not os.path.exists(path):
        return None
    for ln in open(path).read().splitlines()[1:]:
        c = ln.split("\t")
        if len(c) < 12:
            continue
        out.append({"safe": c[0], "rail": c[1], "kind": c[2], "layer": c[3], "gap": float(c[4]),
                    "x": float(c[5]), "y": float(c[6]), "box": tuple(float(v) for v in c[7:11]), "n": int(c[11]),
                    "waived": len(c) > 14 and c[14].startswith("waived")})
    return out


def _match_key(s, bsp):
    """(box distance, box shape difference) if baseline spot bsp can match s (same pair, layer and waived or not,
    within MATCH of its box), else None."""
    if (bsp["safe"], bsp["rail"], bsp["layer"], bsp.get("waived", False)) != \
            (s["safe"], s["rail"], s["layer"], s.get("waived", False)):
        return None
    x0, y0, x1, y1 = bsp["box"]
    sx0, sy0, sx1, sy1 = s["box"]
    d = math.hypot(max(0.0, x0 - sx1, sx0 - x1), max(0.0, y0 - sy1, sy0 - y1))
    if d > MATCH:
        return None
    return (d, max(abs(x0 - sx0), abs(y0 - sy0), abs(x1 - sx1), abs(y1 - sy1)))


def assign(sp, base):
    """Job 0c (CheckJob0b MUST A2): one-to-one matching. Every candidate (spot, baseline spot) pair, nearest first,
    is taken if neither side is taken yet, so each baseline spot matches at most one spot. Returns {index in sp:
    baseline spot}."""
    cand = []
    for i, s in enumerate(sp):
        for j, bsp in enumerate(base):
            k = _match_key(s, bsp)
            if k is not None:
                cand.append((k, i, j))
    cand.sort()
    got, used = {}, set()
    for k, i, j in cand:
        if i not in got and j not in used:
            got[i] = base[j]
            used.add(j)
    return got


def matches(s, base):
    """The nearest baseline spot s could match, or None (no one-to-one constraint: use assign() for the gate)."""
    best = None
    for bsp in base:
        k = _match_key(s, bsp)
        if k is not None and (best is None or k < best[0]):
            best = (k, bsp)
    return best[1] if best else None


GAP_TOL = 0.005     # mm a matched spot's gap may shrink (the file's rounding)
BOX_TOL = 1.0       # mm a matched spot's box may grow on any side


def worse(s, bsp):
    """Job 0b (CheckStep4V2 MUST 4): why the matched spot s is worse than its baseline bsp, or "" if it isn't: its
    gap shrank by more than GAP_TOL, it has more hits, or its box grew by more than BOX_TOL on a side."""
    why = []
    if s["gap"] < bsp["gap"] - GAP_TOL:
        why.append("gap %.3f < %.3f" % (s["gap"], bsp["gap"]))
    if "n" in bsp and s["n"] > bsp["n"]:
        why.append("hits %d > %d" % (s["n"], bsp["n"]))
    x0, y0, x1, y1 = bsp["box"]
    sx0, sy0, sx1, sy1 = s["box"]
    grow = max(x0 - sx0, y0 - sy0, sx1 - x1, sy1 - y1)
    if grow > BOX_TOL:
        why.append("box grew %.2f mm" % grow)
    return ", ".join(why)


def gate(sp, base):
    """(new or worse spots, baseline count). check_routing fails if the list is non-empty or len(sp) > len(base).
    Matching is one-to-one (assign). A spot with no baseline match is new; a matched one is listed if worse() says
    so (its "why" is set)."""
    if base is None:
        return list(sp), None
    out = []
    got = assign(sp, base)
    for i, s in enumerate(sp):
        m = got.get(i)
        if m is None:
            s["why"] = "new"
            out.append(s)
        else:
            w = worse(s, m)
            if w:
                s["why"] = "worse: " + w
                out.append(s)
    return out, len(base)


def fmt(s):
    return "%-13s %-11s %s %-6s %.3f mm at (%.2f, %.2f)%s; %s%s" % (
        s["safe"], s["rail"], s["kind"], s["layer"], s["gap"], s["x"], s["y"],
        (" " + " ".join(s["refs"])) if s["refs"] else "", ",".join(s["what"]),
        ("; WAIVED at " + " ".join(s.get("at", []))) if s.get("waived") else "") + \
        ((" [" + s["why"] + "]") if s.get("why") else "")
