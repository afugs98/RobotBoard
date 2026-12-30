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

# Design current per net (A) and its source. The default current of a pad on the net; fuses and the parts listed
# in PART_AMPS carry their own.
NET_AMPS = {
    "PACK_IN": (15.0, "F101 15 A ATO"), "PACK_FUSED": (15.0, "F101 15 A ATO"), "PACK_PROT": (15.0, "F101 15 A ATO"),
    "SW_PRE": (12.0, "SW_24V budget <= 12 A (F1001 note)"), "SW_24V": (12.0, "SW_24V budget <= 12 A (F1001 note)"),
    "PUMP_PWR": (10.0, "F1001 10 A ATO"), "PUMP_LO": (10.0, "F1001 10 A ATO"),
    "BRAKE_PWR": (5.0, "F901 5 A"),
    "SAFETY_24V": (2.0, "F102 2 A"), "STOP_RET": (2.0, "F102 2 A"), "CHAIN_K": (2.0, "F102 2 A"),
    "CON_LO": (2.0, "F102 2 A"),
    "PRE_IN": (2.0, "F701 2 A"), "PRE_SW": (2.0, "F701 2 A"), "PRE_TCO": (2.0, "F701 2 A"),
    "PRE_R": (2.0, "F701 2 A"), "PRE_R2": (2.0, "F701 2 A"),
    "MOTOR_BUS_IN": (2.0, "F103 2 A"), "MOTOR_BUS": (2.0, "F103 2 A"),
    "DIS_D": (0.1, "F702 PTC 0.1 A"), "DIS_PTC": (0.1, "F702 PTC 0.1 A"),
    "USB_VBUS": (0.5, "USB 2.0 port, 500 mA"), "USB_3V3": (0.6, "AP2112 600 mA"),
    "3V3_BUCK": (2.0, "LMR36520 2 A"), "3V3": (2.0, "3V3_BUCK, LMR36520 2 A"),
    "3V3_PERIPH": (1.0, "TPS22917 load switch, ASSUMED 1 A"),
    "MOD_VIN": (1.0, "F1501 1 A"), "MOD_3V3": (0.3, "Nucleo 3V3 out to logic, ASSUMED 0.3 A"),
    "TRK_VIN": (3.0, "F1101 3 A"), "TRK_5V": (2.0, "LMR36520 2 A"),
    "SENS_VIN": (1.1, "F2001 PTC 1.1 A"), "3V3_MOTOR": (0.05, "LM2936 50 mA"),
    "BUCK_VCC": (0.05, "LMR36520 VCC pin"), "TRK_VCC": (0.05, "LMR36520 VCC pin"),
    "PERIPH_EN": (0.05, "enable and gate line"),
    "GND": (1.0, "per pad, ASSUMED 1 A (plane via stubs)"),
}
for _n in (1, 2, 3, 4):
    NET_AMPS["BRAKE%d_LO" % _n] = (1.0, "brakes 4 x 1 A (F1001 note)")
    NET_AMPS["WS%d_LDO" % _n] = (0.03, "F%d PTC 30 mA hold" % (2001 + _n))
    NET_AMPS["WS%d_PWR" % _n] = (0.03, "F%d PTC 30 mA hold" % (2001 + _n))

# The net's floor for a connection that carries real current (mm).
BASE = {n: 0.40 for n in ("USB_VBUS", "USB_3V3", "3V3_BUCK", "3V3", "3V3_PERIPH", "MOD_VIN", "MOD_3V3", "TRK_VIN",
                         "TRK_5V", "SENS_VIN", "GND", "WS1_LDO", "WS2_LDO", "WS3_LDO", "WS4_LDO")}

# Parts whose pads carry less than their net (A), by value prefix or by role; everything else not light carries the
# net's design current. Reason with each.
VALUE_AMPS = [
    (r"^LMR36520", 1.0, "buck input or switch pins at <= 2 A out"),
    (r"^AP2112", 0.6, "600 mA LDO"),
    (r"^TPS22917", 1.0, "load switch"),
    (r"^LM2936", 0.05, "50 mA LDO"),
    (r"^TPS7A4001", 0.05, "wheel-sensor LDO, 30 mA PTC after it"),
    (r"^LM74700", 0.01, "ideal-diode controller pins"),
    (r"^(SN74|TCA95|CH340|MCP2562|USBLC6|ADS78|DAC75|TLV70|TPS38)", 0.01, "logic and interface ICs"),
]
REF_AMPS = {
    "Q401": (0.01, "Q_PS, the divider's top switch"),
    "Q702": (0.05, "Q_START, start logic"),
    "Q303": (0.01, "Q_USB_OE gate on USB_3V3"),
}
LIGHT_DIODES = re.compile(r"^(BZT52|BAS|BAT)")
# MainBoardRouteSmall: linear regulators, load switches, the power mux and the ideal-diode controller pass their load
# current from IN to OUT; their GND pin carries the quiescent current only (uA to mA; AP2112 55 uA typ, TPS2116 and
# TPS22917 uA class, LM2936 and TPS7A4001 well under 1 mA: datasheet front pages, EST). Bucks (LMR36520) are not here.
GND_LIGHT = re.compile(r"^(TPS2116|AP2112|TPS22917|LM2936|TPS7A4|LM74700)")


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
    if dnp or "(DNP)" in v:
        return LIGHT_AMPS, True
    if ref in REF_AMPS:
        a = REF_AMPS[ref][0]
        return a, a <= LIGHT_AMPS * 5
    k = re.match(r"^[A-Z]+", ref).group(0)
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
    return max(ipc_w(i), BASE.get(net, LIGHT_FLOOR)), i


def has_floor(net):
    return net in NET_AMPS
