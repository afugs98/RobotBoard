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
    if same_node(s, r):
        return None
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
                sg = _poly_segs(pd.GetEffectivePolygon(layer, PAD_ERR))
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
        cache[k] = _poly_segs(pd.GetEffectivePolygon(layer, PAD_ERR))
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
# Job 0d.3b (the lead, from the single-short screen of fb4ab96): the gap is exact, not sampled. Each (safety segment,
# other segment) pair's exact closest points join the sample points, so the minimum is the true edge-to-edge distance
# of the two outlines (a 0.2981 mm gap that points 0.05 mm apart read as 0.300 is a spot). Pad outlines are taken with
# the arc error outside the pad (PAD_ERR), so a rounded pad is never read smaller than it is (KiCad's own collide on
# the same pair agrees to a few um; test_railgap checks it).
PAD_ERR = p.ERROR_OUTSIDE
EXACT = True    # (test_railgap's mutant turns it off)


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
                    cands = []
                    for (x, y, r) in _samples(sg):
                        best = None
                        for rs in rss:
                            d, ps, pr = _closest((x, y, x, y, r), rs)
                            if best is None or d < best[0]:
                                best = (d, ps, pr)
                        cands.append(best)
                    for rs in (rss if EXACT else ()):     # job 0d.3b: each segment pair's exact closest points
                        cands.append(_closest(sg, rs))    # centerline points, as the samples
                    for d, ps, pr in cands:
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
WIDE_WAIVED_OK = {
    ("K1_Q3", "K1_Q4", "JP701"),            # job 0d.3b: the fallback pair at JP701's own pads (1.3 mm pitch, 0.30 mm)
    # job 0d.3b, the pin-pitch waivers listed for Wags (report, "Waivers"): 0.5 mm pitch, 0.15 mm pad to pad.
    ("K1_ON", "ARMED_L", "U719"),           # U719.6-5
    ("K1_ON", "START_GATE_N", "U719"),      # U719.6-7
    ("START_GATE_N", "K1_ON", "U719"),      # U719.7-6 (the same pins, G class both ways)
    ("STR_CX", "STR_Q", "U602"),            # U602.5-6
    ("STR_RC", "3V3", "U602"),              # U602.7-8
    ("CHG_E", "GND", "U1502"),              # U1502.9-10, 0.25 mm (already in the pack's waived list)
    # job 0d.3c, class C at a part's own pins (0.65 mm pitch, 0.25 mm pad to pad; none of our copper in the gaps):
    ("CHG_E", "CHG_B", "U1502"),            # U1502.9-8, 3A-3Y: latches at power-up; CH6 backstop
    ("CHARGER_PRESENT", "MODEM_PWRKEY", "U504"),    # U504.15-14 (P14 to P13): report, "Pin-pitch spots"
    ("CHARGER_PRESENT", "CHG_WIRE_OK", "U504"),     # U504.15-16 (P14 to P15): fails closed alone (report)
}


# job 0d.3b: plus the Start gate (the screen), and START_GATE_N and K1_ON (CheckJob0d3 SHOULD 4: push-pull against
# push-pull beside the Start and coil-drive nets)
G_NETS = ["WDT_OK", "STR_OK", "K1_ALLOW", "START_GATE", "START_PULSE", "START_GATE_N", "K1_ON"]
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
    """pushpull_nets.txt as a set. Job 0d.3b (CheckJob0d3 SHOULD 2): a missing file is an error, not an empty set
    (class G would pass silently)."""
    if not os.path.exists(path):
        raise FileNotFoundError("rail_rule: %s is missing; write it with pushpull_from_netlist()" % path)
    return {ln.strip() for ln in open(path) if ln.strip() and not ln.startswith("#")}


PUSH_PULL = read_pushpull()
# Job 0d.3b (CheckJob0d3 SHOULD 2): a net fed from a push-pull output through a series resistor of SERIES_MAX or
# less drives nearly as hard (330R: 10 mA), so it is a push-pull net too (H7_HB from M_HB through R1506, K1A_H7 from
# M_K1_ALLOW through R1568). SERIES is that list as built, (driver, driven net, ref); test_railgap checks it against
# series_from_netlist() both ways. SERIES_NOT: driven nets that aren't push-pull for all that, each with its reason.
SERIES_MAX = 1000.0
SERIES_NOT = {
    "H7_NRST": "the H7's NRST pin is open-drain with a pull-up (M_NRST is the socket pin, not a driver)",
}
SERIES = [
    ("PUMP_GH", "PUMP_G", "R1001"), ("PUMP_GL", "PUMP_G", "R1002"), ("TRK_PWR_EN", "TRK_ENG", "R1103"),
    ("MODEM_TX_B", "MODEM_TX_O", "R1105"), ("MODEM_RX", "MODEM_RX_I", "R1106"), ("GPS_TX_B", "GPS_TX_O", "R1107"),
    ("GPS_RX", "GPS_RX_I", "R1108"), ("MDDS_F_BUF", "PF_AT_LIM_N", "R1209"), ("MDDS_R_BUF", "PR_AT_LIM_N", "R1210"),
    ("M_PWM_L", "H7_PWM_L", "R1504"), ("M_PWM_R", "H7_PWM_R", "R1505"), ("M_HB", "H7_HB", "R1506"),
    ("M_SCL", "H7_SCL", "R1509"), ("M_STRAP", "H7_STRAP", "R1510"), ("M_MB", "MB_M", "R1521"),
    ("M_PACK", "PACK_M", "R1522"), ("M_K1_ALLOW", "K1A_H7", "R1568"), ("HOLD_IN", "HOLD_CH", "R1704"),
    ("PF_PWML_G", "PF_PWM_L", "R1806"), ("PF_PWMR_G", "PF_PWM_R", "R1807"), ("PF_DIRL_G", "PF_DIR_L", "R1808"),
    ("PF_DIRR_G", "PF_DIR_R", "R1809"), ("PF_DSE_G", "PF_DRV_SLEEP_EN", "R1810"), ("PR_PWML_G", "PR_PWM_L", "R1816"),
    ("PR_PWMR_G", "PR_PWM_R", "R1817"), ("PR_DIRL_G", "PR_DIR_L", "R1818"), ("PR_DIRR_G", "PR_DIR_R", "R1819"),
    ("PR_DSE_G", "PR_DRV_SLEEP_EN", "R1820"), ("WS3", "WS3_E", "R2028"), ("WS4", "WS4_E", "R2037"),
    ("UARTA_TX_B", "EXP_UARTA_TX", "R2121"), ("UARTB_TX_B", "EXP_UARTB_TX", "R2122"), ("PWM1_B", "EXP_PWM1", "R2123"),
    ("PWM2_B", "EXP_PWM2", "R2124"), ("PWM3_B", "EXP_PWM3", "R2125"), ("PWM4_B", "EXP_PWM4", "R2126"),
    ("N_RELAY_EN", "RELAY_EN_O", "R2127"), ("N_DISP_SCK", "DISP_SCK", "R2140"), ("N_DISP_MOSI", "DISP_MOSI", "R2141"),
    ("N_DISP_CS", "DISP_CS", "R2142"), ("N_DISP_DC", "DISP_DC", "R2143"), ("N_DISP_RST", "DISP_RST", "R2144"),
    ("N_DISP_BL", "DISP_BL", "R2145"), ("N_SD_CS", "SD_CS", "R2146"), ("CHAINOK_B", "CHAIN_OK", "R2147"),
    ("N_I2C4_SCL", "EXP_I2C4_SCL", "R2161"), ("N_I2C4_SDA", "EXP_I2C4_SDA", "R2162"), ("CH_TXD", "CH_TXD_R", "R303"),
    ("CH_TXB", "CH_RXD", "R304"), ("CON_EN", "CON_LSG", "R735"), ("K_BUF", "CON_RST", "R753"),
    ("PRE_DONE", "SW_RST", "R754"), ("K_BUF", "PW_RST", "R766"), ("REMOTE_START", "RS_D", "R769"),
]


def series_from_netlist(path, pp=None):
    """The (driver, driven, ref) series links of a kicad-cli netlist: a fitted two-pin resistor of 1 ohm to
    SERIES_MAX from a push-pull net (pp, default PUSH_PULL) to a net that isn't push-pull, a rail, GND or in
    SERIES_NOT. One step, as built (a chain of two would show as a new driver after a rerun)."""
    nets, comps = read_netlist(path)
    pp = PUSH_PULL if pp is None else pp
    pins = {}
    for n_, nodes in nets.items():
        for ref, pin, _, _ in nodes:
            pins.setdefault(ref, {})[pin] = n_
    out = set()
    for ref, (val, _) in comps.items():
        pr = pins.get(ref, {})
        if not ref.startswith("R") or "DNP" in val or len(pr) != 2:
            continue
        o = r_ohms(val)
        if o is None or o == 0 or o > SERIES_MAX:
            continue
        a_, b_ = pr.values()
        for x, y in ((a_, b_), (b_, a_)):
            if x in pp and y not in pp and y not in RAILS and y not in LOGIC_RAILS and y != "GND" and \
                    not y.startswith("unconnected") and y not in SERIES_NOT:
                out.add((x, y, ref))
    return sorted(out)


def _series_close():
    PUSH_PULL.update(y for _, y, _ in SERIES if y not in SERIES_NOT)


# ---- job 0d.3b (the lead, from the single-short screen of fb4ab96): links, and five more WIDEGAP classes ----
# LINKS: the as-built links that make two net names one node: 0R resistors, solder jumpers bridged by copper, and the
# 0R mode links as fitted (mode B: pads 2-3). Every list below is closed over them at import (close_lists), so a net
# that is a rail, a safety net or a push-pull output through a link is one too (START_CHG_SEL is 3V3 through JP702;
# STR_IN is H7_NRST through R1557), and two names of one node are never a spot. test_railgap checks this list against
# the netlist (links_from_netlist), both ways.
LINKS = [
    ("K1_Q3", "K1_Q4", "JP701"), ("3V3", "START_CHG_SEL", "JP702"),
    ("H7_PWM_L", "PWM_L", "R1533"), ("H7_PWM_R", "PWM_R", "R1535"), ("H7_SDA", "SAFE_SDA", "R1537"),
    ("H7_SCL", "SAFE_SCL", "R1539"), ("ESP25", "SCK_E", "R1544"), ("ESP33", "MOSI_E", "R1545"),
    ("ESP4", "H7_MISO", "R1546"), ("CS_E", "ESP14", "R1548"), ("MODE_E", "ONB_SNS", "R1550"),
    ("START_E", "START_SENSE", "R1551"), ("CHARGER_PRESENT", "CHG_E", "R1552"), ("MB_M", "MOTOR_POWER_SENSE", "R1553"),
    ("PACK_M", "PACK_SENSE", "R1554"), ("PWM_L", "RBL_E", "R1555"), ("PWM_R", "RBR_E", "R1556"),
    ("H7_NRST", "STR_IN", "R1557"), ("WS1_FBT", "WS1_LDO", "R2004"), ("WS2_FBT", "WS2_LDO", "R2013"),
    ("WS3_FBT", "WS3_LDO", "R2022"), ("WS4_FBT", "WS4_LDO", "R2031"), ("DISP_MISO", "DISP_MISO_L", "R2163"),
    ("H7_HB", "HEARTBEAT_SEL", "R602"), ("MB_CMP", "MB_SEL", "R745"), ("K1_ALLOW", "K1A_H7", "R781"),
]
_GROUP = {}


def _build_groups():
    _GROUP.clear()
    for a_, b_, _ in LINKS:
        ga, gb = _GROUP.get(a_, {a_}), _GROUP.get(b_, {b_})
        g = ga | gb
        for n_ in g:
            _GROUP[n_] = g


def node(n):
    """Every name of net n's node (n alone if it has no link)."""
    return _GROUP.get(n, {n})


def same_node(a, b):
    return a == b or b in _GROUP.get(a, ())


def _close(st):
    add = set()
    for n_ in st:
        add |= node(n_)
    st |= add


def links_from_netlist(path):
    """The fitted links of a kicad-cli netlist, as sorted [(net, net, ref)]: 0R two-pin resistors, fitted 0R mode links
    (footprint ..._FitB: pads 2-3; _FitA: pads 1-2), and SolderJumper footprints bridged by copper (check_netlist's
    rule: _Bridged12 / _Bridged_ pads 1-2, _Bridged23 pads 2-3, _Bridged123 all). DNP parts are skipped."""
    s_ = open(path).read()
    fps = {}
    for m in re.finditer(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\)(.*?)\(sheetpath', s_, re.S):
        f_ = re.search(r'\(footprint "([^"]*)"\)', m.group(3))
        fps[m.group(1)] = (m.group(2), f_.group(1) if f_ else "")
    pins = {}
    nets, _ = read_netlist(path)
    for n_, nodes in nets.items():
        for ref, pin, _, _ in nodes:
            pins.setdefault(ref, {})[pin] = n_
    out = set()
    for ref, (val, fp_) in fps.items():
        pp = pins.get(ref, {})
        if "DNP" in val:
            continue
        name_ = fp_.split(":")[-1]
        pairs = []
        if name_.startswith("SolderJumper-") and "_Bridged" in name_:
            if "Bridged123" in name_ or "Bridged2Bar123" in name_:
                pairs = [("1", "2"), ("2", "3")]
            elif "Bridged23" in name_:
                pairs = [("2", "3")]
            else:
                pairs = [("1", "2")]
        elif ref.startswith("R") and r_ohms(val) == 0:
            if "ModeLink" in name_:
                pairs = [("2", "3")] if name_.endswith("FitB") else [("1", "2")]
            elif len(pp) == 2:
                pairs = [tuple(sorted(pp))]
        for a_, b_ in pairs:
            na, nb = pp.get(a_), pp.get(b_)
            if na and nb and na != nb and not na.startswith("unconnected") and not nb.startswith("unconnected"):
                out.add(tuple(sorted((na, nb))) + (ref,))
    return sorted(out)


# A (allow): K1_ALLOW's node (K1_ALLOW, K1A_H7) and M_K1_ALLOW against every net but GND and RAILGAP's rails and
# pull-ups. R779's 100k holds Q729 off only while PE0 drives or floats: any neighbor that can put 1 V on the node
# (a divider, a bus line, a heartbeat, an LDO feedback node), or that drives harder than PE0's 330R, holds K1
# allowed (the screen's K1A_H7-H7_HB run, -CANL, -K_BUF, -EXP_I2C4_SDA, -WS1_FB).
A_NETS = {"K1_ALLOW", "K1A_H7", "M_K1_ALLOW"}
A_EXEMPT = {
    "TMR_RC": "2 uF through 1M: PE0 low wins in ~2 ms; with PE0 Hi-Z it leaves ~3 V decaying over 0.2 s, a delay only "
              "(the stretch drops K1 at once). The screen: not real",
}
# P (coil high side): K1_COIL_HI and K1_HOLD against every net but GND, RAILGAP's RAILS_PP and the coil chain
# (WIDEGAP S). The coil is 1152 ohm and must release under 1.2 V: a logic output (2-3 V through under 2 kohm) holds
# K1 in through an e-stop press, and a logic part on the coil takes ~60 mA (the screen's CMP_ON, K1_ON, PWM_L and
# the damage paths DRV_RUN, PR_PWML_G, PR_PWM_R, SW_EN).
P_NETS = {"K1_COIL_HI", "K1_HOLD"}
P_EXEMPT = {
    "CHAIN_K": "fed only from STOP_RET through K1 pole B: no source past the e-stop loop (the screen: not a hold)",
}
# Q (Q702's gate): QST_G and QST_DRV against every net but RAILS_PP. Anything that pulls the gate a few volts under
# STOP_RET turns Q702 on: the Start held (the screen's K1_COIL_HI-QST_G gate-drain short).
Q_NETS = {"QST_G", "QST_DRV"}
Q_EXEMPT = {
    "STOP_RET": "R707 100k's other end: a short only holds Q702 off (no Start)",
}
# T (Start input): START_DB and START_RAW against every net but GND and the always-on logic rails. A net that rises
# on its own is a Start press: a rising bus (back-EMF, the robot pushed) or a logic output (the screen's
# START_DB-3V3_MOTOR, -BUS_GOOD_BRK, START_RAW-MOTOR_BUS_IN). A DC level gives one attempt only, by design.
T_NETS = {"START_DB", "START_RAW"}
T_STATIC = {"3V3", "MOD_3V3", "3V3_PERIPH", "3V3_BUCK", "EXP_3V3", "TRK_3V3", "USB_3V3", "START_CHG_SEL"}
T_EXEMPT = {}
# R (one-shot timing): the RCext nodes. WDT_RC (U601, with J601's WDT_R150 / WDT_R250) and ST_RC (U701) held low
# stretch the pulse forever (WDT_OK stuck high); held high they only shorten it (fails safe), so the rails are exempt.
# STR_RC and STR_CX (U602's pins 7 and 6) held anywhere end the NRST stretch at once; only GND (Cext's return, EST)
# is exempt. The timing capacitor's own two nets are exempt (a shorted cap shortens the pulse).
R_LO_NETS = {"WDT_RC", "WDT_R150", "WDT_R250", "ST_RC"}
R_HI_NETS = {"STR_RC", "STR_CX"}
R_EXEMPT = {
    ("WDT_RC", "WDT_CX"): "U601's timing cap (C602, C604, C605): a short shortens the pulse, WDT_OK low (fails safe)",
    ("WDT_R150", "WDT_CX"): "as WDT_RC-WDT_CX", ("WDT_R250", "WDT_CX"): "as WDT_RC-WDT_CX",
    ("ST_RC", "ST_CX"): "U701's timing cap (C702): a short shortens the Start pulse (no Start: fails safe)",
}
# N (NRST): H7_NRST's node (STR_IN) against the push-pull outputs. A driven-high net holds NRST up through R1511's
# 100R, so U602 never sees an H7 reset (the NRST stretch lost; K1_ALLOW still drops). RAILGAP holds it from the rails.
N_NETS = {"H7_NRST", "STR_IN"}
N_EXEMPT = {}
# X (CheckJob0d3's SHOULDs 5-7 and CHARGER_PRESENT, the lead's call): four more single-short holds.
# - STOP_RET (the e-stop loop's return, K1's only feed) against every net but GND: a short feeds the net from past
#   the e-stop (STOP_RET-CON_LSG closes the contactor with no CON_EN or precharge; -SAFETY_24V bypasses the loop).
# - CHARGER_PRESENT's node (with CHG_E) against GND: a short reads "no charger" (firmware's lockout is the only one
#   as built, Q704 DNP), so the robot arms with a charger in.
# - KB_S against the rails and push-pull outputs: armed it is GND through Q730, so a short overloads the driver.
# - K1_Q3 against K1_Q4 (the fallback build: JP701 cut, Q704 fitted): one short bypasses Q704, the hardware charger
#   lockout. Held here though JP701 makes them one node as built; JP701's own pads are waived (WIDE_WAIVED_OK).
X_STOP = {"STOP_RET"}
X_CHG = {"CHARGER_PRESENT"}
X_KBS = {"KB_S"}
X_FALLBACK = ("K1_Q3", "K1_Q4")
X_EXEMPT = {
    ("STOP_RET", "QST_G"): "R707 100k's other end: a short only holds Q702 off (no Start)",
    ("STOP_RET", "QST_DRV"): "Q702's gate drive: as QST_G, a short holds Q702 off",
}
# C (job 0d.3c, the screen of dde0e62): the charger line. The charger lockout holds K1_ALLOW low with a charger in,
# so a short that hides the charger lets the robot arm with one plugged in. A driven net does what a GND short does:
# - C_ANALOG, the raw inhibit line and its filtered copy (J801 -> R801 -> C801, into U802/U803's window), against every
#   net but GND, each other (R801 between them: a short only bypasses the input resistor) and the 3.3 V logic rails.
#   A mid-level source (an LED node, a divider, a filtered PWM) sits inside the "no charger" window (0.94-2.36 V) and
#   fools every copy, CH6 included (the screen's tier 1: ES_LED_D, PF_VREF_R). A 0 V level reads "charger" and a 3.3 V
#   level reads "open wire" (CHG_WIRE_OK low, so CHG_OK low, so CHARGER_PRESENT high): both refuse the arm.
# - C_LOGIC, the window's outputs down to CHARGER_PRESENT (with CHG_E, R1552), against the rails and the push-pull
#   outputs (the screen's tier 2: both CHARGER_PRESENT copies fooled, only the CH6 backstop left). 3V3 itself is exempt
#   on the nodes where high means "charger" (CHG_INV, CHARGER_PRESENT): it never drops while the board runs.
#   A push-pull output beats any divider or pull, so RAILS and PUSH_PULL are the aggressors that matter for CHG_NOT_IN
#   and CHG_OK (a low there reads "charger": GND and open-drain pulls fail closed).
# - C_LOW (CheckJob0d3b MUST 4: class X held CHARGER_PRESENT only from GND), the nodes a low fools, against every net
#   (GND, push-pull outputs, dividers, pulls and switched rails that sit low when off) but their own node and 3V3:
#   CHG_INV (U801's output: a low out-fights nothing less stiff than GND, but GND and outputs win), CHARGER_PRESENT and
#   CHG_E (R803's 10k node: anything stiffer wins), and CHG_VLO (the window's low threshold, a 1M divider node: any net
#   below 0.4 V drags it under the "charger" level, so CHG_NOT_IN stays high). CHARGER_PRESENT-GND stays class X.
C_ANALOG = {"CHG_INH_RAW", "CHG_INH_N"}
C_LOGIC = {"CHG_VLO", "CHG_NOT_IN", "CHG_OK", "CHG_INV", "CHARGER_PRESENT"}
C_LOW_NODE = {"CHG_INV", "CHARGER_PRESENT"}     # one node through R803 (and R1552's CHG_E, by closure)
C_VLO = {"CHG_VLO"}
C_RAILS_OK = {"3V3", "3V3_PERIPH", "MOD_3V3", "3V3_MOTOR", "TRK_3V3", "EXP_3V3", "USB_3V3", "3V3_BUCK"}
C_EXEMPT = {
    ("CHG_INV", "3V3"): "high is 'charger' here (U801's output into R803): a short reads a charger in (refuses)",
    ("CHARGER_PRESENT", "3V3"): "high is 'charger': a short reads a charger in (fails closed)",
    ("CHG_E", "3V3"): "CHARGER_PRESENT's copy (R1552): as CHARGER_PRESENT-3V3",
    ("CHG_VLO", "3V3"): "a 3.3 V low threshold puts the unplugged level (1.8 V) under it: reads 'charger'",
    ("CHG_VLO", "CHG_VHI"): "R805's other end: the window collapses to one 1.65 V level, so no input passes both "
                            "comparators (CHG_OK low, fails closed)",
}
WIDE_KINDS = "SDGAPQTRNXC"


def wide_exempt(k, s, r):
    """The reason a WIDEGAP class k pair (s, r) is exempt by name, or None."""
    if k == "A":
        return A_EXEMPT.get(r)
    if k == "P":
        return P_EXEMPT.get(r)
    if k == "Q":
        return Q_EXEMPT.get(r)
    if k == "T":
        return T_EXEMPT.get(r)
    if k == "R":
        return R_EXEMPT.get((s, r))
    if k == "N":
        return N_EXEMPT.get(r)
    if k == "X":
        return X_EXEMPT.get((s, r))
    if k == "G":
        return G_EXEMPT.get((s, r))
    if k == "C":
        return C_EXEMPT.get((s, r))
    return None


G_EXEMPT = {}


def _other(r):
    return r and not r.startswith("unconnected")


def is_data(n):
    return n not in DATA_NOT and n not in HB_NETS and bool(DATA_RE.match(n))


def wide_kind(s, r):
    """The WIDEGAP class ('S', 'D', 'G', 'A', 'P', 'Q', 'T', 'R', 'N', 'X', 'C') holding net r from net s, or None."""
    if (s, r) == X_FALLBACK:
        return "X"      # one node as built (JP701), held for the fallback build
    k = _wide_kind(s, r)
    if k is None or same_node(s, r) or wide_exempt(k, s, r):
        return None
    return k


# the job 0d.3b classes "against every net but ...": (victims, is r excluded as an aggressor for them). route_board
# draws each as a band pair from this table (pair-keyed exemptions aside, so the router is the stricter).
VS_ALL = {
    "A": (A_NETS, lambda r: r in A_NETS or r == "GND" or r in RAILS or r in LOGIC_PULLS or r in A_EXEMPT),
    "P": (P_NETS, lambda r: r in P_NETS or r == "GND" or r in RAILS_PP or r in COIL_CHAIN or r in P_EXEMPT),
    "Q": (Q_NETS, lambda r: r in Q_NETS or r in RAILS_PP or r in Q_EXEMPT),
    "T": (T_NETS, lambda r: r in T_NETS or r == "GND" or r in T_STATIC or r in T_EXEMPT),
    "RL": (R_LO_NETS, lambda r: r in R_LO_NETS or r in RAILS),
    "RH": (R_HI_NETS, lambda r: r in R_HI_NETS or r == "GND"),
    "XS": (X_STOP, lambda r: r in X_STOP or r == "GND" or ("STOP_RET", r) in X_EXEMPT),
    "XC": (X_CHG, lambda r: r != "GND"),
    "XK": (X_KBS, lambda r: r in X_KBS or not (r in RAILS or r in LOGIC_RAILS or r in PUSH_PULL)),
    "CA": (C_ANALOG, lambda r: r in C_ANALOG or r == "GND" or r in C_RAILS_OK),
    "CL": (C_LOGIC, lambda r: r in C_LOGIC or not (r in RAILS or r in PUSH_PULL)),
    "CW": (C_LOW_NODE, lambda r: r in C_LOW_NODE or r == "GND"),
    "CV": (C_VLO, lambda r: r in C_VLO),
}


def _wide_kind(s, r):
    if not _other(r):
        return None
    if s in A_NETS and r not in A_NETS and r != "GND" and r not in RAILS and r not in LOGIC_PULLS:
        return "A"
    if s in P_NETS and r not in P_NETS and r != "GND" and r not in RAILS_PP and r not in COIL_CHAIN:
        return "P"
    if s in Q_NETS and r not in Q_NETS and r not in RAILS_PP:
        return "Q"
    if s in T_NETS and r not in T_NETS and r != "GND" and r not in T_STATIC:
        return "T"
    if s in R_LO_NETS and r not in R_LO_NETS and r not in RAILS:
        return "R"
    if s in R_HI_NETS and r not in R_HI_NETS and r != "GND":
        return "R"
    if s in N_NETS and r in PUSH_PULL and r not in N_NETS:
        return "N"
    if s in X_STOP and r not in X_STOP and r != "GND":
        return "X"
    if s in X_CHG and r == "GND":
        return "X"
    if s in X_KBS and r not in X_KBS and (r in RAILS or r in LOGIC_RAILS or r in PUSH_PULL):
        return "X"
    if s in C_ANALOG and r not in C_ANALOG and r != "GND" and r not in C_RAILS_OK:
        return "C"
    if s in C_LOW_NODE and r not in C_LOW_NODE:
        return "C"
    if s in C_VLO and r not in C_VLO:
        return "C"
    if s in C_LOGIC and (r in RAILS or r in PUSH_PULL) and not (s in C_LOW_NODE and r in C_LOW_NODE):
        return "C"      # (R803's two ends are one node: a short only bypasses the 10k)
    return _wide_kind0(s, r)


def _wide_kind0(s, r):
    """Job 0d.3's classes S, D and G."""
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


def wide_safe():
    """Every net WIDEGAP holds other nets from."""
    return (set(COIL_CHAIN) | HB_NETS | set(G_NETS) | A_NETS | P_NETS | Q_NETS | T_NETS | R_LO_NETS | R_HI_NETS
            | N_NETS | X_STOP | X_CHG | X_KBS | {X_FALLBACK[0]} | C_ANALOG | C_LOGIC | C_LOW_NODE | C_VLO)


def wide_spots(b, gap=GAP):
    """WIDEGAP's (spots, waived spots), as spots()."""
    names = {short(ni.GetNetname()) for ni in b.GetNetsByNetcode().values()}
    return spots(b, gap, True, wide_kind, wide_safe(), names)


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


def close_lists():
    """Close every list over LINKS, in place (job 0d.3b)."""
    global RAILS_PP
    _build_groups()
    _series_close()
    for st in (SAFE_HIGH, SAFE_LOW, SAFE_PP, RAILS, LOGIC_RAILS, LOGIC_PULLS, PULL_HELD, HB_NETS, PUSH_PULL, A_NETS,
               P_NETS, Q_NETS, T_NETS, T_STATIC, R_LO_NETS, R_HI_NETS, N_NETS, X_STOP, X_CHG, X_KBS, C_ANALOG,
               C_LOGIC, C_LOW_NODE, C_VLO, C_RAILS_OK):
        _close(st)
    RAILS_PP.clear()
    RAILS_PP |= RAILS - LOGIC_RAILS


close_lists()
