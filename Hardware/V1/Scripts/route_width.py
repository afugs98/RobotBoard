"""Track-width floors for the power, motor, supply and safety-current nets (MainBoardRouteSmall, 2026-12-30).

The lead (for Wags), after the checker's review of d18acdb: every power, motor, supply and safety-current net gets a
minimum width set from its fuse or design current, and the router never necks below it. Only signal nets may go to
0.15 mm (--small).

How a floor is worked out for one connection (a track joining two islands of a net, or one track segment in the
check): each pad is given the current it can carry (pad_amps below). The current through the connection is at most
the smaller of the two sides' sums, min(sum A, sum B): a branch to a single fuse carries that fuse's rating, a
branch to a divider resistor carries nothing to speak of. The width for that current is IPC-2221's external-layer
formula (the same stand-in design_calcs.py layout1() uses): I = 0.048 * dT^0.44 * A^0.725, A in mil^2, 1 oz =
1.378 mil, dT = 20 C. Then:
- a connection whose smaller side is only light pads (resistors >= 1k, capacitors <= 1 uF, small-signal diodes,
  logic and controller ICs, DNP parts) needs LIGHT_FLOOR (0.2 mm): never the 0.15 mm signal width;
- any other connection needs max(IPC width, the net's BASE floor).
If no track class is that wide, the connection can't be a track: it has to be a pour (PACK_*, SW_*, PUMP_*).

Both route_board.py (choosing the class) and check_routing.py (WIDTH) use this module, so they agree.
"""
import re

IPC_DT = 20.0                    # C rise
OZ_MIL = 1.378                   # 1 oz outer copper (35 um), JLC04161H-7628
LIGHT_FLOOR = 0.20               # mm: power-net links that carry no real current
LIGHT_AMPS = 0.01                # A given to a light pad
NECK_LEN = 1.0                   # mm from a pad's outline: a track may neck to LIGHT_FLOOR there when the pad itself
                                 # is narrower than the width the current needs (fine-pitch pins; ASSUMED fine for
                                 # a 1 mm neck next to the pad, which sinks its heat; TO CHECK by the checker)
# MainBoardRouteSmall fixes (checker on 03c9070, finding 1: 1.15 mm necks at 0.15 mm on the buck switch nodes): a
# neck is no narrower than the pad allows. Its floor is the widest of these steps that fits the net's narrowest
# fine pad (narrower than the need) and the need: a 0.6 mm SOIC pin's neck is 0.55 mm, a 0.3 mm QFN pin's 0.2 mm. The router's neck classes are the same widths (s2 / s4 / s6, p02 / p04 / p06).
NECK_STEPS = (0.20, 0.40, 0.55, 1.00)
# MainBoardRouteSmall fixes 2 (checker on 81924ee, finding 2): a pad counts as fine pitch only if it is clearly
# narrower than the need (a 1.80 mm diode pad against BRAKE_PWR's 1.82 mm is not), and a neck's floor is taken from
# the pad it touches. 1.00 mm (w10 / p10) joins the steps, so a 1.5 mm connector pad's neck is 1.0 mm, not 0.55 mm.
NECK_FINE = 0.85                 # a pad is fine pitch if its narrow side is under NECK_FINE x the need

# MainBoardMerge5 1b: the fuses' trip currents (A) and where each comes from. A fuse's pads carry this (pad_amps),
# not the hold in its value string.
F102_SRC = ("F102 LUTE 2512L100/60QR (C41414038): 1.00 A hold, 1.80 A trip at 25 C "
            "(Datasheets/LUTE-2512L-viaLCSC.pdf, p.1 table)")
F103_SRC = ("F103 Bel 0679L2000-01: 2 A fast-acting one-time fuse, carries 100 % for >= 4 h and opens at 200 % in <= 5 s "
            "(Datasheets/BelFuse-0679L-Series.pdf p.1-2); sized at its 2 A rating, the most it passes for long")
F701_SRC = ("F701 LUTE 1812L100/60GRW (C56705121): 1.00 A hold, 1.80 A trip at 25 C "
            "(Datasheets/LUTE-1812L-viaLCSC.pdf, p.1 table)")
F702_SRC = ("F702 LUTE 1812L020/60GR (C20608683): 0.20 A hold, 0.40 A trip at 25 C "
            "(Datasheets/LUTE-1812L020-viaLCSC.pdf, p.2 table)")
F1101_SRC = ("F1101 LUTE 2920L200/60GR (C49326266): 2.00 A hold, 4.00 A trip at 25 C "
             "(Datasheets/LUTE-2920L-viaLCSC.pdf, table)")
FUSE_TRIP = {"F102": (1.8, F102_SRC), "F103": (2.0, F103_SRC), "F701": (1.8, F701_SRC), "F702": (0.4, F702_SRC),
             "F1101": (4.0, F1101_SRC)}

# Design current per net (A) and its source. The default current of a pad on the net; fuses and the parts listed
# in PART_AMPS carry their own.
NET_AMPS = {
    "PACK_IN": (15.0, "F101 15 A ATO"), "PACK_FUSED": (15.0, "F101 15 A ATO"), "PACK_PROT": (15.0, "F101 15 A ATO"),
    "SW_PRE": (12.0, "SW_24V budget <= 12 A (F1001 note)"), "SW_24V": (12.0, "SW_24V budget <= 12 A (F1001 note)"),
    "PUMP_PWR": (10.0, "F1001 10 A ATO"), "PUMP_LO": (10.0, "F1001 10 A ATO"),
    "BRAKE_PWR": (5.0, "F901 5 A"),
    # MainBoardMerge5 1b (checker on 62900ae, finding 5): the fuses of MainBoardOptoInputs, each at its TRIP current
    # from the datasheet on file (Jobs/2026-12-RobotBoard/Datasheets), not its hold: FUSE_TRIP below
    "SAFETY_24V": (1.8, F102_SRC), "STOP_RET": (1.8, F102_SRC), "CHAIN_K": (1.8, F102_SRC),
    "CON_LO": (1.8, F102_SRC),
    "PRE_IN": (1.8, F701_SRC), "PRE_SW": (1.8, F701_SRC), "PRE_TCO": (1.8, F701_SRC),
    "PRE_R": (1.8, F701_SRC), "PRE_R2": (1.8, F701_SRC),
    "MOTOR_BUS_IN": (2.0, F103_SRC), "MOTOR_BUS": (2.0, F103_SRC),
    "DIS_D": (0.4, F702_SRC), "DIS_PTC": (0.4, F702_SRC),
    "USB_VBUS": (0.5, "USB 2.0 port, 500 mA"), "USB_3V3": (0.6, "AP2112 600 mA"),
    "3V3_BUCK": (2.0, "LMR36520 2 A"), "3V3": (2.0, "3V3_BUCK, LMR36520 2 A"),
    "3V3_PERIPH": (1.0, "TPS22917 load switch, ASSUMED 1 A"),
    "MOD_VIN": (1.0, "F1501 1 A"), "MOD_3V3": (0.3, "Nucleo 3V3 out to logic, ASSUMED 0.3 A"),
    "TRK_VIN": (4.0, F1101_SRC), "TRK_5V": (2.0, "LMR36520 2 A"),
    "SENS_VIN": (1.1, "F2001 PTC 1.1 A"), "3V3_MOTOR": (0.05, "LM2936 50 mA"),
    "BUCK_VCC": (0.05, "LMR36520 VCC pin"), "TRK_VCC": (0.05, "LMR36520 VCC pin"),
    "PERIPH_EN": (0.05, "enable and gate line"),
    # MainBoardRouteSmall fixes 2: the nets FLOOR's wider audit found with no floor (checker on 81924ee, finding 10)
    "NVB_VCC": (0.05, "LMR36520 VCC pin"), "AUX_VCC": (0.05, "LMR36520 VCC pin"),
    "K1_HOLD": (0.03, "K1 hold contact: the coil current, ~21 mA"),
    "GND": (1.0, "per pad, ASSUMED 1 A (plane via stubs)"),
    # MainBoardRouteSmall fixes (checker on 03c9070, findings 1-3): the switch nodes, the fused feeds and the rails
    # that had no floor and went to 0.15 mm
    "BUCK_SW": (2.5, "LMR36520 2 A out + ripple, inductor peak EST"),
    "TRK_SW": (2.5, "LMR36520 2 A out + ripple, inductor peak EST"),
    "NVB_SW": (2.5, "LMR36520 2 A out + ripple, inductor peak EST"),
    "AUX_SW": (2.5, "LMR36520 2 A out + ripple, inductor peak EST"),
    "TRK_FUSED": (4.0, F1101_SRC), "MOD_FUSED": (1.0, "F1501 1 A"), "SENS_FUSED": (1.1, "F2001 PTC 1.1 A"),
    "5V_AUX": (2.0, "U2102 LMR36520 2 A (load 1.22 A EST)"),
    "NUC_VIN": (0.45, "Nucleo VIN budget 450 mA (UM2408 Table 5)"),
    "5V_DISP": (0.5, "F2103 PTC 0.5 A hold"), "5V_EXP": (0.5, "F2101 PTC 0.5 A hold"),
    "5V_RLY": (0.5, "F2104 PTC 0.5 A hold"),
    "EXP_3V3": (0.6, "U2107 AP2112 600 mA (budget 100 mA)"), "TRK_3V3": (0.6, "U1102 AP2112 600 mA"),
    "GATE_12V": (0.5, "UCC27511 VDD: gate-drive peaks from C1001 / C1002, EST"),
    "CON2_HI": (1.8, "F102 1.8 A trip, as CON_LO (second contactor, DNP: sized as if fitted)"),
    "CON2_LO": (1.8, "F102 1.8 A trip, as CON_LO (second contactor, DNP: sized as if fitted)"),
    "CON_CL": (1.8, "contactor coil flyback through D704, as CON_LO"),
    "CON2_CL": (1.8, "contactor coil flyback through D706, as CON_LO (DNP: sized as if fitted)"),
    # MainBoardRouteSmall fixes 2 (lead, on the checker's finding 9): the pump gate drive, 0.4 mm as hygiene only;
    # the peak is about 1 A through 10R (12 V / ~11 R), the RMS about 0.07 A (EST). route_rules.pumpg_rule: each net
    # at most PUMPG_MAX_MM long, with at most one via.
    "PUMP_G": (1.0, "UCC27511 gate drive through 10R, peak ~1 A EST (hygiene class, lead 2026-12-30)"),
    "PUMP_GH": (1.0, "UCC27511 gate drive through 10R, peak ~1 A EST (hygiene class, lead 2026-12-30)"),
    "PUMP_GL": (1.0, "UCC27511 gate drive through 10R, peak ~1 A EST (hygiene class, lead 2026-12-30)"),
}
# PACK_PROT (lead with the checker, on Wags's word, 2026-12-30): its rule basis is the real load plus one fault, in
# place of the sum of the fuses it feeds. Floor 1.0 mm, wider where there's room; every layer change needs vias rated
# together for the basis (two 1.2/0.6 mm vias, 3 A each EST, give 6 A).
# MainBoardMerge5 1b: the one fault is now F1101 just under its 4.00 A trip (was "just under 3 A"): F_MOD 0.70 +
# sensors 0.15 + the safety loop ~0.38 (F102's load, design.py) + F1101 4.0 = ~5.3 A (EST; was 4.3 A). F701 (1.8 A
# trip) carries only the precharge pulse and F102 (1.8 A trip) the safety loop, both under F1101's fault.
NET_AMPS["PACK_PROT"] = (5.3, "real load + one fault (F1101 just under its 4 A trip), EST (MainBoardMerge5 1b; "
                              "4.3 A by the lead and checker, Wags 2026-12-30)")
FIXED_W = {"PACK_PROT": 1.0}     # mm for any connection that carries real current (not IPC of the basis)
VIA_GROUP_AMPS = {"PACK_PROT": 5.3}   # A: what the vias at any one layer change must be rated for together
# MainBoardMerge5 1b: TRK_FUSED at F1101's 4.00 A trip is more than one 1.2/0.6 via carries (3 A EST): its layer
# changes take vias rated together for 4 A (two 1.2/0.6 vias), as PACK_PROT's do
VIA_GROUP_AMPS["TRK_FUSED"] = 4.0
SIZE_IF_FITTED = {"CON2_HI", "CON2_LO", "CON2_CL"}   # DNP pads on these count as fitted
for _n in (1, 2, 3, 4):
    NET_AMPS["BRAKE%d_LO" % _n] = (1.0, "brakes 4 x 1 A (F1001 note)")
    NET_AMPS["WS%d_LDO" % _n] = (0.03, "F%d PTC 30 mA hold" % (2001 + _n))
    NET_AMPS["WS%d_PWR" % _n] = (0.03, "F%d PTC 30 mA hold" % (2001 + _n))
    NET_AMPS["BRAKE%d_CL" % _n] = (1.0, "brake coil flyback through D%d, as BRAKE%d_LO" % (899 + 2 * _n, _n))

# The net's floor for a connection that carries real current (mm).
BASE = {n: 0.40 for n in ("USB_VBUS", "USB_3V3", "3V3_BUCK", "3V3", "3V3_PERIPH", "MOD_VIN", "MOD_3V3", "TRK_VIN",
                         "TRK_5V", "SENS_VIN", "GND", "WS1_LDO", "WS2_LDO", "WS3_LDO", "WS4_LDO",
                         # MainBoardRouteSmall fixes: the fused feeds and rails above
                         "TRK_FUSED", "MOD_FUSED", "SENS_FUSED", "5V_AUX", "NUC_VIN", "5V_DISP", "5V_EXP", "5V_RLY",
                         "EXP_3V3", "TRK_3V3", "GATE_12V", "PUMP_G", "PUMP_GH", "PUMP_GL")}
BASE.update({n: 0.55 for n in ("BUCK_SW", "TRK_SW", "NVB_SW", "AUX_SW")})
# MainBoardMerge5 1b (the coordinator, on the checker's finding 1): the motor-bus trunk through F103 stays at the
# Power class's 1.0 mm, not the 0.51 mm its 2 A needs (8e4ecd2 had 1.0 mm; F103's pads also get Bel's 5 mm pours)
BASE.update({n: 1.00 for n in ("MOTOR_BUS_IN", "MOTOR_BUS")})

# Parts whose pads carry less than their net (A), by value prefix or by role; everything else not light carries the
# net's design current. Reason with each.
VALUE_AMPS = [
    (r"^LMR36520", 1.0, "buck input pins at <= 2 A out (the SW pin carries the net's current: SW_PIN_NETS)"),
    (r"^AP2112", 0.6, "600 mA LDO"),
    (r"^TPS22917", 1.0, "load switch"),
    (r"^LM2936", 0.05, "50 mA LDO"),
    (r"^TPS7A4001", 0.05, "wheel-sensor LDO, 30 mA PTC after it"),
    (r"^LM74700", 0.01, "ideal-diode controller pins"),
    # MainBoardMerge5 1b (the coordinator, on the checker's finding 1): the opto outputs. LTV-817S collector current
    # 50 mA absolute maximum (Datasheets/LiteOn-LTV-817S-viaLCSC.pdf, absolute maximum ratings); in circuit each
    # output runs into a 10k (<= 0.33 mA at 3.3 V; design.py OPTO_NOTE), and the coordinator's bound is <= 7 mA. So a
    # thin track serves U724's 3V3 pin: before this, its pad counted as the 3V3 net's 2 A and took 0.55 mm for 65 mm
    (r"^LTV-817", 0.05, "opto output: 50 mA abs max (LTV-817S datasheet), <= 0.33 mA into its 10k"),
    (r"^(SN74|TCA95|CH340|MCP2562|USBLC6|ADS78|DAC75|TLV70|TPS38)", 0.01, "logic and interface ICs"),
]
REF_AMPS = {
    # MainBoardRouteSmall fixes 2 (lead, on the checker's findings 8 and 12)
    "R1004": (0.01, "680R GATE_12V feed: <= 25 mA (4.4 mA at 16 V, 0.40 W at 29.4 V; design.py R1004 note)"),
    "Q906": (0.01, "BSS84 brake high-side switch: its drain feeds the 4.7k R_BRK_CLAMP, <= ~2.6 mA (design.py)"),
    "U401": (0.5, "ESP32-WROOM-32E: a supply of >= 0.5 A (Espressif datasheet)"),
    "R781": (0.01, "0R strap 3V3 -> K1_ALLOW, a logic net (mA)"),
    "Q401": (0.01, "Q_PS, the divider's top switch"),
    "Q702": (0.05, "Q_START, start logic"),
    "Q303": (0.01, "Q_USB_OE gate on USB_3V3"),
    # MainBoardMerge5 1b: the opto LED feeds, 330R from a 3.3 V rail: at most 3.3 V / 330R = 10 mA even with the LED
    # shorted (design.py OPTO_NOTE: ~4.5 mA). Before this they counted as the rail's full current (3V3: 2 A), so
    # U724's 3V3 (with R701.1 on the same island) needed 0.55 mm and the router ran it 166 mm round the trunk
    "R701": (0.01, "330R LED feed (U_ST_OPTO) from 3V3: <= 10 mA"),
    "R410": (0.01, "330R LED feed (U_SS_OPTO) from 3V3: <= 10 mA"),
    "R713": (0.01, "330R LED feed (U_ES_OPTO) from 3V3_PERIPH: <= 10 mA"),
    "R2149": (0.01, "330R LED feed (U_BUMP1_OPTO) from MOD_3V3: <= 10 mA"),
    "R2151": (0.01, "330R LED feed (U_BUMP2_OPTO) from MOD_3V3: <= 10 mA"),
}
LIGHT_DIODES = re.compile(r"^(BZT52|BAS|BAT)")
# MainBoardRouteSmall: linear regulators, load switches, the power mux and the ideal-diode controller pass their load
# current from IN to OUT; their GND pin carries the quiescent current only (uA to mA; AP2112 55 uA typ, TPS2116 and
# TPS22917 uA class, LM2936 and TPS7A4001 well under 1 mA: datasheet front pages, EST). Bucks (LMR36520) are not here.
GND_LIGHT = re.compile(r"^(TPS2116|AP2112|TPS22917|LM2936|TPS7A4|LM74700)")


SW_PIN_NETS = {"BUCK_SW", "TRK_SW", "NVB_SW", "AUX_SW"}
# Copper in a loop (a segment whose removal splits nothing) is held to loop_floor: the net's BASE, and for a net of
# 1 A or more at least the IPC width of its design current (checker on 81924ee, finding 3: overlapping copies of a
# thin trunk segment each sit "in a loop"). The planes' nets share current through the plane and keep BASE.
LOOP_PLANE_NETS = {"GND", "3V3", "3V3_PERIPH"}


def loop_floor(net):
    if net in FIXED_W:
        return FIXED_W[net]
    b = BASE.get(net, LIGHT_FLOOR)
    a = NET_AMPS.get(net, (0.0,))[0]
    if a >= 1.0 and net not in LOOP_PLANE_NETS:
        b = max(b, ipc_w(a))
    return b


def ipc_w(amps):
    """mm of 1 oz outer track for amps at IPC_DT rise (IPC-2221 external formula)."""
    if amps <= 0:
        return 0.0
    area = (amps / (0.048 * IPC_DT ** 0.44)) ** (1 / 0.725)
    return area / OZ_MIL * 0.0254


def _value_num(v, unit):
    m = re.match(r"^\s*([0-9.]+)\s*([pnumkKM]?)" + unit, v or "")
    if not m:
        return None
    try:
        x = float(m.group(1))
    except ValueError:
        return None
    return x * {"": 1, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "K": 1e3, "M": 1e6}[m.group(2)]


def fuse_amps(value):
    m = re.search(r"([0-9.]+)\s*(m?)A", value or "")
    if not m:
        return None
    return float(m.group(1)) * (1e-3 if m.group(2) else 1.0)


def pad_amps(ref, value, net, dnp=False):
    """(amps, light?) for one pad of part ref (value) on net (short name)."""
    na = NET_AMPS.get(net, (0.0, ""))[0]
    v = value or ""
    if (dnp or "(DNP)" in v) and net not in SIZE_IF_FITTED:
        return LIGHT_AMPS, True
    if ref in REF_AMPS:
        a = REF_AMPS[ref][0]
        return a, a <= LIGHT_AMPS * 5
    k = re.match(r"^[A-Z]+", ref).group(0)
    if k == "F" and ref in FUSE_TRIP:
        return FUSE_TRIP[ref][0], False             # MainBoardMerge5 1b: its trip current, not the value's hold
    if k == "F":
        fa = fuse_amps(v)
        return (min(fa, na) if fa and na else (fa or na)), False
    if k == "R":
        o = _value_num(v, "") if not re.match(r"^\s*0R", v) else 0.0
        if o is not None and o >= 1e3:
            return LIGHT_AMPS, True
        return na, False
    if k == "C":
        c = _value_num(v, "F")
        if c is not None and c <= 1.0e-6 + 1e-12:
            return LIGHT_AMPS, True
        return min(na, 0.3), False                  # bulk caps carry no DC: ripple only, ASSUMED <= 0.3 A each
    if k == "D" and LIGHT_DIODES.match(v):
        return LIGHT_AMPS, True
    if k == "D" and fuse_amps(v):                   # a rated diode (ES2D 2 A, V10P10 10 A): its rating
        return min(fuse_amps(v), na) if na else fuse_amps(v), False
    if k == "U" and net in SW_PIN_NETS:
        return na, False                            # a buck's SW pin carries the inductor current (checker, finding 1)
    if k == "U" and net == "GND" and GND_LIGHT.match(v):
        return LIGHT_AMPS, True                     # its GND pin carries only the quiescent current
    if k == "U":
        for pat, a, _ in VALUE_AMPS:
            if re.match(pat, v):
                return min(a, na) if na else a, a <= LIGHT_AMPS * 5
    return na, False


def need_width(net, side_a, side_b):
    """Width floor (mm) for a connection between two sides, each a list of (amps, light) pads."""
    sa = sum(a for a, _ in side_a)
    sb = sum(a for a, _ in side_b)
    small = side_a if sa <= sb else side_b
    i = min(sa, sb, NET_AMPS.get(net, (99.0,))[0])     # never more than the net's design current
    if not small or all(lt for _, lt in small):
        return LIGHT_FLOOR, i
    if net in FIXED_W:
        return FIXED_W[net], i
    return max(ipc_w(i), BASE.get(net, LIGHT_FLOOR)), i


def is_fine(pad_narrow, need):
    """A pad is fine pitch for a connection that needs need mm: clearly narrower (NECK_FINE)."""
    return pad_narrow < NECK_FINE * need - 1e-6


def neck_floor(pad_narrow, need):
    """The narrowest a neck may be at a pad whose narrow side is pad_narrow mm, for a connection that needs need mm:
    the widest NECK_STEPS width that fits both."""
    st = [x for x in NECK_STEPS if x <= min(pad_narrow, need) + 1e-6] or [LIGHT_FLOOR]
    return max(st)


def via_amps(diameter):
    """A via's own current (EST, 20 um plating; route_board.VIA_AMPS by size; 0.45/0.2 mm: 1.0 A)."""
    return 3.0 if diameter >= 1.19 else 2.0 if diameter >= 0.79 else 1.5 if diameter >= 0.59 else 1.0


def has_floor(net):
    return net in NET_AMPS
