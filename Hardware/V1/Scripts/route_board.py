#!/usr/bin/env python3
"""Robot main board V1, stage 2 routing: a grid maze router for the placed board (Layout2 placement).

Adapted from the power board's router (Hardware/V1/PowerBoard/Scripts/route_board.py and route_lib.py, branch
PowerBoardRouting at 4b916e7, written by the power board builder). The search (A* with a coarse corridor pass, 45-degree
moves and vias), the occupancy model (every item grown by clearance + half the track width), the island-by-island
joining and the line-of-sight smoothing are theirs. What changed for this board (README "Routing plan"):
- 300 x 160 mm (MainBoardPlacement; 200 x 160 before) with build_layout.py's page offset; two routing layers (F.Cu, B.Cu); In1 (GND) and In2 (3V3 /
  3V3_PERIPH / GND) are planes and carry no tracks.
- Net classes: Default 0.15 mm clearance, Power 0.25 mm (wherever a Power-class net is involved); track widths by
  class (0.2 signal, 0.4 supply, 1.0 Power, 2.0 BRAKE_PWR), necking down only where the wide track can't get through.
- Plane nets (GND, 3V3, 3V3_PERIPH): each pad gets its own via to its plane region, beside the pad.
- Switching nodes (BUCK_SW, TRK_SW): a hard keep-out band for other nets' tracks and vias, and a cost for safety and
  analog nets further out (also round the PUMP_LO pour). Analog nets prefer F.Cu (over In1 GND). Fast clocks pay a
  cost beside analog tracks. The REGEN / REF_SENSE pairs are drawn together.
- Order: power, planes and supplies, safety, analog, digital.
- The checker's rules R2 and R3 (README "Routing plan"), both hard: SPI, I2C-clock and analog nets never run on B.Cu
  across an In2 split or void (B.Cu's return current is in In2); the high-impedance nodes (resistors >= 470k, and
  0.1 % taps >= 50k) keep 1.0 mm from Power-class (24-29 V) copper.
- R5 (MainBoardPlacement fix pass, lead, mandatory): the guarded nets (GUARDED: the M4 heartbeat into the watchdog,
  the H7 reset and its pull FET, the K1 allow line) run on F.Cu only, the layer next to In1 GND, with no vias; and a
  hard band keeps them GUARD_GAP beyond the normal clearance from the aggressors (aggressor(): PWM and PWM-readback
  lines, buck switch and boot nodes, the pump's switch node and gates, wheel and encoder pulses, SPI and I2C clocks,
  ESP4), pads, tracks, vias and pours, both ways, except within GUARD_ESC of a net's own pads. Guarded nets route
  first of all, before the power nets, plane vias, supplies and aggressors (group -0.5; K1A_H7 first, -0.6). Fix pass 2 adds K_BUF (the
  K1 state into the drive enables) to the guarded nets, in GUARDED_2L: it keeps the band on both layers, vias
  included, but may use B.Cu and vias (19 pads over the safety sheets; on F.Cu alone it left 3 islands).
- R2 (fix pass 2): In2's antipads count as voids: round every through-hole pad and NPTH hole at build time, and
  round each via as it's committed.

Run with KiCad's bundled Python, after build_layout.py:
    route_board.py [--board=RobotBoardV1.kicad_pcb] [--passes=3] [--png=DIR] [--only=NET,NET] [--verbose]
                   [--fixw]   (with --only: fix_widths on each listed net with a floor, joined or not)
                   [--ripold=MM] (with --only: rip up other nets' copper already on the board within MM of an
                   open island and route again; see ripold(). --passes=0 skips the ordinary pass;
                   [--ripmax=3] chains per island, [--norip=A,B] beside Scripts/ripold_norip.txt)
It routes every unconnected pad with tracks and vias, refills the zones and saves the board in place. Nothing is
installed: pcbnew for the geometry, numpy (bundled with KiCad) for the grid. DRC (kicad-cli) is the final check.
"""
import array
import heapq
import json
import math
import os
import re
import sys
import time

import numpy as np
import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import route_lib as R      # noqa: E402
import design              # noqa: E402
import route_width as W    # noqa: E402

RES, NX, NY, OX, OY = R.RES, R.NX, R.NY, R.OX, R.OY
OPT = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[1:] if a.startswith("--"))
BOARD = OPT.get("board", os.path.join(HERE, "..", "RobotBoardV1.kicad_pcb"))
PRO = os.path.join(os.path.dirname(os.path.abspath(BOARD)), "RobotBoardV1.kicad_pro")
PASSES = int(OPT.get("passes", "3"))
PNG = OPT.get("png")
ONLY = set(OPT["only"].split(",")) if "only" in OPT else None
# --skip=NETS: nets left unrouted on purpose (MainBoardRouteSmall, 12-30: the lead holds N_DISP_RST and N_DISP_DC,
# whose Nucleo pins Firmware withdrew); their islands stay open and the checks list them
SKIP = set(OPT["skip"].split(",")) if "skip" in OPT else set()
# --first=<file>: nets (one per line, # comments) that failed in an earlier run. Each goes first within its group,
# and a signal net in groups 2-4 moves up to group 1.9, after the supplies and before the other signals. This is the
# retry option for nets the first-come order starves (routing stage); committed lists: Scripts/route_first_*.txt.
FIRST = set()
if "first" in OPT:
    for _ln in open(OPT["first"]):
        _ln = _ln.split("#")[0].strip()
        if _ln:
            FIRST.add(_ln)


def order_key(full):
    s = short(full)
    g = group(full)
    if s in FIRST and g >= 2:
        g = 1.9
    if g < 0:                         # R5's guarded nets and WSn_PWR keep their own order
        return (g, 1, s)
    return (g, 0 if s in FIRST else 1, s)
VERBOSE = "verbose" in OPT
MARGINS = tuple(float(m) for m in OPT.get("margins", "3,8,25").split(","))

LAYS = [p.F_Cu, p.B_Cu]
LNAME = ["F", "B"]
LCOST = [1.0, 1.3]                # per mm: top preferred
LCOST_ANALOG = [1.0, 4.0]         # analog lines stay over In1 (GND) on F.Cu where they can
EDGE = 0.30                       # JLC board-edge clearance
M_ = 0.03                         # modelled margin for the 0.05 mm raster (routing stage: was 0.02; DRC found
                                  # tracks 0.011-0.018 mm inside clearance at pads in the first full route)
ESCAPE = 1.5                      # mm round a net's own pads where a foreign outer pour may be crossed
SW_KEEP = 1.0                     # mm hard keep-out round switching-node copper, for every other net
SW_COST_R = 6.0                   # mm round switching nodes / PUMP_LO where safety and analog nets pay SW_COST
SW_COST = 4.0
ANA_NEAR = 0.8                    # mm round analog tracks where fast clocks pay ANA_COST
ANA_COST = 3.0
PIN_NEAR = 0.8                    # routing stage: mm round other nets' pads where every track pays PIN_COST, so
PIN_COST = 1.6                    # tracks don't hug pin rows and close the pins' way out (first full route:
                                  # supply tracks along U1601's pins left BRAKE4_SNS and SAFE_SCL no escape)
# class: (track or via diameter, clearance, is_via, drill)
CLASSES = {"sig": (0.20, 0.15, False, 0), "s4": (0.40, 0.15, False, 0),
           "p02": (0.20, 0.25, False, 0), "p04": (0.40, 0.25, False, 0),
           "p10": (1.00, 0.25, False, 0), "p20": (2.00, 0.25, False, 0),
           "via": (0.60, 0.15, True, 0.30), "pvia": (0.80, 0.25, True, 0.40),
           "hz": (0.20, 0.15, False, 0), "hzvia": (0.60, 0.15, True, 0.30),   # high-Z nets (R3)
           "w10": (1.00, 0.15, False, 0),     # R4: the wheel LDO outputs to their PTCs, 1.0 mm (Default clearance)
           "s2": (0.20, 0.15, False, 0),      # MainBoardRouteSmall: a supply net's light link (route_width)
           "sv": (0.60, 0.15, True, 0.30),    # MainBoardRouteSmall: signal nets' via (0.45/0.2 with --small)
           "hvia": (1.20, 0.25, True, 0.60),
           "s6": (0.55, 0.15, False, 0),      # MainBoardRouteSmall: 2 A at IPC-2221 20 C rise, 1 oz (0.51 mm), so a
           "p06": (0.55, 0.25, False, 0),
           # MainBoardRouteSmall fixes (checker on 03c9070, finding 6): an R5 guarded net that is also high-Z
           # (K_BUF) keeps 0.2 mm and 0.6/0.3 mm vias under --small, and R3's 1 mm from Power-class copper
           "hzg": (0.20, 0.15, False, 0), "hzgvia": (0.60, 0.15, True, 0.30),
           # MainBoardMerge5 1b: TRK_FUSED at F1101's 4 A trip needs 1.34 mm (route_width): a 1.4 mm plain class
           "w14": (1.40, 0.15, False, 0),
           # MainBoardMerge5 1b (the coordinator, on the checker's finding 8): the off-board 24 V field inputs
           # (the .kicad_pro's Field24 netclass) keep their width and 0.25 mm from every other net
           "f2": (0.20, 0.25, False, 0), "fvia": (0.60, 0.25, True, 0.30)}     # 2 A supply doesn't jump to 1.0 mm round fine-pitch parts  # MainBoardRouteSmall: one via for a 2-3 A connection (F1101's 3 A)
SMALL = "small" in OPT
if SMALL:
    # MainBoardRouteSmall (Wags's call, 2026-12-30): signal nets only, 0.15 mm tracks and 0.45/0.2 mm vias, JLC's
    # standard (no extra cost) limits: tracks and gaps 0.15 mm fine; a via hole under 0.3 mm needs >= 0.45 mm
    # (JLCPCB-2026-12-23-V3.kicad_dru: via_diameter min 0.45 for holes < 0.3, hole 0.20 min). Clearances unchanged.
    # Power, supply and plane nets keep 0.6/0.3 or 0.8/0.4 vias and never go below their route_width floor.
    CLASSES.update({"sig": (0.15, 0.15, False, 0), "hz": (0.15, 0.15, False, 0),
                    "sv": (0.45, 0.15, True, 0.20), "hzvia": (0.45, 0.15, True, 0.20),
                    "f2": (0.15, 0.25, False, 0), "fvia": (0.45, 0.25, True, 0.20)})   # Field24: as sig / sv
# A via's own current (EST, 20 um plating: barrel area as an equivalent 1 oz track, then route_width.ipc_w); a
# connection carrying more is routed on one layer, with no via (route_net).
VIA_AMPS = {"pvia": 2.0, "via": 1.5, "sv": 1.0 if SMALL else 1.5, "hzvia": 1.0 if SMALL else 1.5, "hvia": 3.0,
            "hzgvia": 1.5, "fvia": 1.0 if SMALL else 1.5}
FAMILY = {"power": ["p02", "p04", "p06", "p10", "p20"], "plain": ["sig", "s2", "s4", "s6", "w10", "w14"],
          "hz": ["hz", "hzg"]}
HV_CLR = 1.0                      # R3: mm from a high-Z net to Power-class copper
SPLIT_GUARD = 0.25                # R2: mm kept between a B.Cu track's edge and an In2 split or void
IN2_SLIVER = 0.30                 # R2 (fix pass 3): In2 web kept round a split net's via antipad (zone min width 0.25)
THERM_EXT = 0.40                  # MainBoardRouteSmall: mm of free pour kept beyond a thermal gap for the spokes
THERM_MIN_A = 1.0                 # outer-pour spoke keep-outs only for nets of at least this design current
IN2_CLR = 0.50                    # R2 (fix pass 2): In2's zone clearance, the antipad round other nets' holes
SPLIT_VIA_GAP = 2 * (0.30 + IN2_CLR) + IN2_SLIVER + 0.05   # R2 (routing stage): min spacing of a split net's own vias
FALLBACK = {"hz": ["hz"], "hzg": ["hzg"], "s2": ["s2"], "f2": ["f2"], "w10": ["w10", "s4", "sig"], "p20": ["p20", "p10", "p04", "p02"], "p10": ["p10", "p04", "p02"], "s4": ["s4", "sig"],
            "sig": ["sig"]}       # signal nets only since MainBoardRouteSmall; floored nets use width_classes()
PLANE_NETS = {"GND": ("In1", "GND"), "3V3": ("In2", "3V3"), "3V3_PERIPH": ("In2", "3V3_PERIPH")}
SUPPLY = {"MOD_3V3", "USB_3V3", "3V3_MOTOR", "3V3_BUCK", "TRK_5V", "SENS_VIN", "MOD_VIN", "USB_VBUS", "TRK_VIN",
          "BUCK_VCC", "TRK_VCC", "PERIPH_EN"} | {"WS%d_LDO" % n for n in (1, 2, 3, 4)} | \
         {"WS%d_PWR" % n for n in (1, 2, 3, 4)}
SW_NETS = ("BUCK_SW", "TRK_SW", "NVB_SW", "AUX_SW")   # MainBoardPlacement: + the expansion bucks U2101 / U2102
NOISY_POUR = ("PUMP_LO",)
ANALOG_RE = re.compile(r"^(DAC_(FL|FR|RL|RR)|(ISF|ISR)_[LR]_A|TEMP_[FR]_A|CHG3_A|REGEN_[FR]_A|REFS_[FR]_A|ADC[12]_REF|"
                       r"P[FR]_(ISENSE_[LR]|TEMP|REGEN_I|REGEN_N|REF_SENSE|VREF_[LR])|VREF09|WS[1-4]_F|PACK_SENSE|"
                       r"MOTOR_POWER_SENSE|M_MB|M_PACK)$")
FAST_CLK = {"M_SCK", "SCK_B", "SCK_E", "TFT_SCK", "TFT_SCK_E", "SAFE_SCL", "DAC_SCL", "M_SCL", "H7_SCL", "ISO_SCL", "OLED_SCL", "SCL"}
SPI_RE = re.compile(r"^(M_(SCK|MISO|MOSI|CS)|H7_MISO|(MOSI|SCK|CS)_[BE]|TFT_(CS|MOSI|SCK)(_E)?)$")
SAFETY_SHEETS = {"p6", "p7", "p8", "p9", "p17"}
# R5 (fix pass): a coupled glitch on these would fake a heartbeat, reset the H7 or briefly allow K1 (report, "Long MCU
# nets"). Both sides of each series resistor are listed.
GUARDED = {"M_HB", "H7_HB", "HEARTBEAT_SEL", "WDT_AC", "WDT_B", "M_NRST", "H7_NRST", "NRST_PULL", "M_K1_ALLOW", "K1A_H7",
           "K1_ALLOW",
           "K_BUF"}             # fix pass 2 (checker should-fix 3): its long branches U1706 -> U1505 -> U2106
# Guarded nets that keep the band but may use B.Cu and vias (fix pass 2): K_BUF, 19 pads over the safety sheets,
# doesn't route on F.Cu alone with no vias (scratch route). Its vias keep the band too (abandv).
GUARDED_2L = {"K_BUF"}
AGGRESSOR_RE = re.compile(r"^(.*PWM.*|M_RB_[LR]|RB[LR]_[BE]|.*SCK.*|.*SCL"
                          r"|PUMP_(LO|G|GH|GL)"                       # fix pass 2: the pump's 24 V switch node, gates
                          r"|(BUCK|TRK|NVB|AUX)_BOOT"                 # the bucks' boot nodes (switch-node swing)
                          r"|(M_)?WS[1-4](_SIG|_F|_E|_B)?"            # wheel pulses
                          r"|N_ENC[12]_[AB]|ENC[12][AB]_B|EXP_ENC[12]_[AB]"   # encoder pulses
                          r"|ESP4)$")                                 # the mode-B MISO stub at R602
# + SW_NETS (in aggressor())
GUARD_GAP = 0.50                  # R5: mm added to the clearance between a guarded net and an aggressor (edge to edge
                                  # 0.65 mm, over 3x the 0.2 mm track width)
GUARD_ESC = 0.40                  # R5: mm round a net's own pads where the band is waived (the pin pitch sets the gap)
# MainBoardMerge5 step 4, job 0 (CheckStep4Plan MUSTs 3-5): RAILGAP, rail_rule.py's rule as a hard band. No copper of
# a rail within rail_rule.GAP (0.3 mm edge to edge) of a safety net's copper, and no GND copper within it of a
# stuck-low net's, both ways, on the outer layers (the inner layers are pours only; check_routing counts them).
# Job 0b (CheckStep4V2 MUST 3): waived as the check waives, within rail_rule.WAIVE_R of a net's own pads that have a
# pin-pitch waiver (rail_rule.waiver_pairs), and there only down to those pads' own gap; tracks only, no via waiver. --norailgap turns it off, for the
# replays of copper routed before it (Scripts/hand/*.sh).
RAILGAP = "norailgap" not in OPT
import rail_rule as RG  # noqa: E402


# Routing stage (the lead, for Wags): the Zio socket fan-out waits until the real Nucleo is checked against the print.
# Each socket gets a fan-out zone: its body (pad rows +-1.27 mm, ASSUMED as in placement) + FANOUT_MARGIN. No track or
# via of any net may enter it, and the stubs from the socket pads are not routed. Each socket net is routed up to an
# end point just outside the zone: the nearest pad of its own (the series 330R or the first part) if it lies within
# FANOUT_END of the zone, else an anchor via placed just outside. The margin is 1.2 mm, not 3-4: placement is final
# and put the series 330Rs' socket-side pads 1.34-1.6 mm from the bodies, so a wider zone would swallow them and the
# interface block between the columns. 1.2 mm still covers a socket moving by up to 1 mm.
FANOUT_SOCKETS = ("J1502", "J1503", "J1504", "J1505")
# MainBoardMerge5 step 2: the fan-out is released (the Owner laid the real Nucleo on the 1:1 print and it lines up,
# 2026-12-31, via Wags; the lead's go for the Zio --only run). --fanout: no fan-out keep-out zones, and a group of
# socket pads alone is an island to route like any other, not a deferred stub. Without it, nothing changes. ripold
# still keeps off chains by the old zones (ripable), so it can't take out the anchors or the stubs it has just drawn.
FANOUT_RELEASED = "fanout" in OPT
if FANOUT_RELEASED and "anchors" in OPT:          # MainBoardMerge5 step 3 (CheckZio nit 6): with the zones gone,
    sys.exit("route_board: --anchors does nothing with --fanout (the fan-out zones are released); give one or the other")
FANOUT_BODY = 1.27                # mm beyond the pad rows: the socket body (ASSUMED, placement report section 4)
FANOUT_MARGIN = 1.2               # mm beyond the body
FANOUT_END = 1.0                  # mm: a socket net's own pad this close to the zone is its end point
ANCHOR_REACH = 2.5                # mm: anchor vias go no farther than this outside the zone
FANOUT_NEAR = 5.0                 # mm (routing stage): an end point serves a socket pad only within this of the pad,
                                  # outside that pad's own socket zone (M_KBUF's J1505.4 had taken R1570.1, by J1504)


def fanout_zones(board):
    """[(socket ref, x0, y0, x1, y1)] in board mm (page offset removed)."""
    out = []
    for fp in board.GetFootprints():
        if fp.GetReference() in FANOUT_SOCKETS:
            xs = [p.ToMM(q.GetPosition().x) - OX for q in fp.Pads()]
            ys = [p.ToMM(q.GetPosition().y) - OY for q in fp.Pads()]
            g = FANOUT_BODY + FANOUT_MARGIN
            out.append((fp.GetReference(), min(xs) - g, min(ys) - g, max(xs) + g, max(ys) + g))
    return sorted(out)


def zone_dist(x, y, zones):
    return min(math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) for _, x0, y0, x1, y1 in zones)


def is_socket_pad(it):
    return it.Type() == p.PCB_PAD_T and it.GetParentFootprint().GetReference() in FANOUT_SOCKETS


def aggressor(s):
    return (s in SW_NETS or bool(AGGRESSOR_RE.match(s))) and s not in GUARDED
PAIRS = [("REGEN_F_A", "REFS_F_A"), ("REGEN_R_A", "REFS_R_A"), ("PF_REGEN_I", "PF_REF_SENSE"),
         ("PR_REGEN_I", "PR_REF_SENSE")]


def short(n):
    return n.split("/")[-1]


# net classes from the project file (patterns are full net names)
_PRO = json.load(open(PRO))
POWER_FULL = {d["pattern"] for d in _PRO["net_settings"].get("netclass_patterns", []) if d["netclass"] == "Power"}
# MainBoardMerge5 1b: the off-board 24 V field inputs (cable pins and the LED anodes behind them), 0.25 mm clearance
FIELD_FULL = {d["pattern"] for d in _PRO["net_settings"].get("netclass_patterns", []) if d["netclass"] == "Field24"}
FIELD_CLR = next((c["clearance"] for c in _PRO["net_settings"]["classes"] if c["name"] == "Field24"), 0.25)


def is_field(full):
    return full in FIELD_FULL or short(full) in FIELD_FULL
NET_SHEETS = {}
for _q in design.PARTS:
    for _n in _q["pins"].values():
        NET_SHEETS.setdefault(_n, set()).add(_q["sheet"])


def _ohms(v):
    m = re.match(r"^\s*([0-9.]+)\s*([kKM]?)", v or "")
    if not m or not m.group(1).replace(".", "").isdigit():
        return None
    return float(m.group(1)) * {"": 1, "k": 1e3, "K": 1e3, "M": 1e6}[m.group(2)]


HIGHZ = set()                      # R3: nets on a resistor >= 470k, or on a 0.1 % resistor >= 50k
for _q in design.PARTS:
    if not _q["ref"].startswith("R") or len(_q["pins"]) != 2:
        continue
    _v = str(_q.get("value", ""))
    _o = _ohms(_v)
    if _o is not None and (_o >= 470e3 or ("0.1%" in _v and _o >= 50e3)):
        HIGHZ |= set(_q["pins"].values())


def is_highz(full):
    """R3's high-Z nets: on a resistor >= 470k (or a 0.1 % one >= 50k), and not a power, supply, plane or floored
    net (MainBoardRouteSmall fixes: SENS_FUSED, on R2001 1M, is a 24 V feed, not a high-Z node)."""
    s = short(full)
    return s in HIGHZ and not (full in POWER_FULL or s in POWER_FULL or s in SUPPLY or s in PLANE_NETS
                               or W.has_floor(s))


def wclass(full):
    s = short(full)
    if s in GUARDED or s in GUARDED_2L:   # MainBoardRouteSmall fixes (checker on 03c9070, finding 6): R5's guarded
        return "hzg" if is_highz(full) else "s2"   # nets first: K_BUF (high-Z too) had gone to 0.15 mm as "hz"
    if is_highz(full):
        return "hz"
    if is_field(full):                    # MainBoardMerge5 1b: the Field24 netclass (no floor on these nets)
        return "f2"
    if re.match(r"^WS[1-4]_LDO$", s):
        return "w10"
    if s == "BRAKE_PWR":
        return "p20"
    if full in POWER_FULL or s in POWER_FULL:
        return "p10"
    if s in SUPPLY or s in PLANE_NETS:
        return "s4"
    if W.has_floor(s):                    # MainBoardRouteSmall fixes (findings 1-3): a net with a current floor never
        return "s2"                       # takes the 0.15 mm signal class; width_classes widens it to its need
    return "sig"


def via_class_of(full):
    """The via class route_board gives a net (via_class, by name)."""
    s = short(full)
    c = wclass(full)
    if c in ("p10", "p20"):
        return "pvia"
    if c == "hzg":
        return "hzgvia"
    if c == "f2":
        return "fvia"
    if s in GUARDED or W.has_floor(s) or s in PLANE_NETS:
        return "via"                      # guarded: R5's via band (abandv) is sized for 0.6 mm
    if c == "hz":
        return "hzvia"
    return "sv"


SHORT_GUARDED = {"WDT_AC", "WDT_B", "HEARTBEAT_SEL", "NRST_PULL", "K1_ALLOW", "M_HB", "M_K1_ALLOW", "M_NRST"}


def group(full):
    """Routing order: R5's guarded nets, power, planes and supplies, safety, analog, digital.
    Routing stage: the guarded nets go first. They may not use vias, and every other net may. Routed after the plane
    and supply vias (the lead's order), K1A_H7, H7_HB, H7_NRST (2 islands) and K_BUF failed even on the fresh-model
    retry; routed after the power tracks alone, K1A_H7, H7_HB and H7_NRST still failed (full routes 1 and 2,
    2026-12-28). On the otherwise empty board they all join."""
    s = short(full)
    if s == "K1A_H7":                 # R5, fix pass 2: before H7_HB. H7_HB runs east-west across K1A_H7's way (R781
        return -0.6                   # at y 71 to R1568 at y 38); with no vias, the later one must go round an end
    if s in SHORT_GUARDED:            # R5's short local nets before the long ones: routed after H7_HB, WDT_AC
        return -0.65                  # (4 mm of tree) went 19.7 mm round H7_HB, which ran between R604 and C601
    if s in GUARDED:                  # R5: first of all, so they take the clean F.Cu path
        return -0.5
    if re.match(r"^WS[1-4]_PWR$", s):  # F.Cu only, no vias, and short: first of all. Routed after the power tracks
        return -0.7                   # or after R5's guarded nets, 2-3 of the 4 failed; first, all join and the
                                      # guarded nets still go round them (test route, 2026-12-28)
    if wclass(full) in ("p10", "p20"):
        return 0
    if s == "USB_3V3":                # MainBoardRouteSmall: U302 -> U202's only feed, ~40 mm at 0.4 mm now; routed after
        return 0.9                    # 3V3, 3V3_BUCK and GND (the same 0.5 mm-pitch U202), it failed (test, 12-30)
    if re.match(r"^(WS[1-4]_FB|BRAKE[1-4]_G)$", s):
        return 0.8                    # MainBoardRouteSmall fixes 2 (checker on 81924ee, finding 5): joined on 03c9070,
                                      # lost on 81924ee: WSn_LDO's vias and B.Cu took WSn_FB's way out of U200x.2, and a
                                      # 0.4 mm GND track from Q902/Q903's source pins round to its vias closed the gate
                                      # pin in. Short local pin nets, so before GND and the supplies.
    if s == "GND":                    # ... and with USB_3V3 first, U202.1's GND via had no room: the plane stubs
        return 0.85                   # (short, local) go first of the three (test, 12-30)
    if s in PLANE_NETS or s in SUPPLY or s in SW_NETS:
        return 1
    if ANALOG_RE.match(s):
        return 3
    if NET_SHEETS.get(s, set()) & SAFETY_SHEETS:
        return 2
    return 4


def mmv(x, y):
    return p.VECTOR2I(p.FromMM(x + OX), p.FromMM(y + OY))


def cell_xy(j, i):
    return ((i + 0.5) * RES, (j + 0.5) * RES)


# ------------------------------------------------------------------ rasterising into local windows
def local_mask(rings):
    """(j0, i0, bool mask) covering the rings, even-odd filled at cell centres (vectorised scanline)."""
    if not rings:
        return None
    allr = []
    for o, hs in rings:
        allr.append(o)
        allr.extend(hs)
    allr = [r for r in allr if len(r) >= 3]
    if not allr:
        return None
    pts = np.concatenate(allr)
    x0, y0 = pts.min(0)
    x1, y1 = pts.max(0)
    j0, j1 = max(int(y0 / RES) - 1, 0), min(int(y1 / RES) + 2, NY)
    i0, i1 = max(int(x0 / RES) - 1, 0), min(int(x1 / RES) + 2, NX)
    if j1 <= j0 or i1 <= i0:
        return None
    h, w = j1 - j0, i1 - i0
    E = np.concatenate([np.hstack([r, np.roll(r, -1, axis=0)]) for r in allr])
    E = E[E[:, 1] != E[:, 3]]
    ya = np.minimum(E[:, 1], E[:, 3])
    yb = np.maximum(E[:, 1], E[:, 3])
    ra = np.maximum(np.ceil(ya / RES - 0.5).astype(int), j0)
    rb = np.minimum(np.ceil(yb / RES - 0.5).astype(int) - 1, j1 - 1)
    cnt = np.maximum(rb - ra + 1, 0)
    if cnt.sum() == 0:
        return j0, i0, np.zeros((h, w), bool)
    ei = np.repeat(np.arange(len(E)), cnt)
    off = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    rows = ra[ei] + off
    yc = (rows + 0.5) * RES
    e = E[ei]
    xs = e[:, 0] + (yc - e[:, 1]) * (e[:, 2] - e[:, 0]) / (e[:, 3] - e[:, 1])
    o = np.lexsort((xs, rows))
    rows, xs = rows[o], xs[o]
    a = np.clip(np.ceil(xs[0::2] / RES - 0.5).astype(int), i0, i1)
    b = np.clip(np.floor(xs[1::2] / RES - 0.5).astype(int), i0 - 1, i1 - 1)
    r = rows[0::2]
    keep = b >= a
    diff = np.zeros((h, w + 1), np.int32)
    np.add.at(diff, (r[keep] - j0, a[keep] - i0), 1)
    np.add.at(diff, (r[keep] - j0, b[keep] - i0 + 1), -1)
    return j0, i0, np.cumsum(diff[:, :w], axis=1) > 0


def item_rings(item, layer, grow):
    return R.poly_rings(R.shape_poly(item, layer, grow))


def disc_rings(x, y, r):
    pts = np.array([[x + r * math.cos(2 * math.pi * k / 32), y + r * math.sin(2 * math.pi * k / 32)]
                    for k in range(32)])
    return [(pts, [])]


def _or_grown(arr, lm, k):
    """arr |= the local mask lm grown by k cells (square), clipped to the board (fix pass 2: aggressor pours)."""
    if lm is None:
        return
    j0, i0, m = lm
    big = np.zeros((m.shape[0] + 2 * k, m.shape[1] + 2 * k), bool)
    big[k:k + m.shape[0], k:k + m.shape[1]] = m
    big = _dilate(big, k)
    ja, ia = j0 - k, i0 - k
    jb, ib = max(ja, 0), max(ia, 0)
    je, ie = min(ja + big.shape[0], arr.shape[0]), min(ia + big.shape[1], arr.shape[1])
    if je > jb and ie > ib:
        arr[jb:je, ib:ie] |= big[jb - ja:je - ja, ib - ia:ie - ia]


def or_mask(arr, lm, value=True):
    if lm is None:
        return
    j0, i0, m = lm
    arr[j0:j0 + m.shape[0], i0:i0 + m.shape[1]] |= m


def win_paste(dst, lm, win):
    """dst (h, w) bool in window coords |= the local mask lm (global coords)."""
    if lm is None:
        return
    j0, j1, i0, i1 = win
    h, w = j1 - j0, i1 - i0
    a, b, m = lm
    ja, ia = a - j0, b - i0
    jb, ib = ja + m.shape[0], ia + m.shape[1]
    ca, cb = max(ja, 0), max(ia, 0)
    cc, cd = min(jb, h), min(ib, w)
    if cc > ca and cd > cb:
        dst[ca:cc, cb:cd] |= m[ca - ja:cc - ja, cb - ia:cd - ia]


# ------------------------------------------------------------------ the board model
class Model:
    def __init__(self, board):
        self.b = board
        self.nets, self.full = {}, {}
        for nc, ni in board.GetNetsByNetcode().items():
            if nc > 0:
                self.full[nc] = ni.GetNetname()
                self.nets[nc] = short(ni.GetNetname())
        self.code = {v: k for k, v in self.nets.items()}
        self.powercls = {nc for nc, f in self.full.items() if wclass(f) in ("p10", "p20")}
        self.fieldcls = {nc for nc, f in self.full.items() if is_field(f)}     # MainBoardMerge5 1b: Field24
        self.highz = {nc for nc, f in self.full.items() if wclass(f) in ("hz", "hzg")}
        self.hzx = [np.full((NY, NX), -1, np.int16) for _ in LAYS]   # R3 bands of high-Z pads on power parts
        self.hzx_sets = []
        self.hzx_idx = {}
        self.analog = {nc for nc, s in self.nets.items() if ANALOG_RE.match(s)}
        t0 = time.time()
        self.occ = {c: [np.full((NY, NX), -1, np.int16) for _ in LAYS] for c in CLASSES}
        self.kt = [np.zeros((NY, NX), bool) for _ in LAYS]        # track keep-out (rule areas, edge)
        self.kv = np.zeros((NY, NX), bool)                         # via keep-out
        self.hole = np.zeros((NY, NX), bool)                       # via centres too near a drill
        self.eff = [np.zeros((NY, NX), np.int16) for _ in range(4)]   # pour net per cell: F, B, In1, In2
        self.mine = [np.zeros((NY, NX), np.int16) for _ in LAYS]   # tracks this script drew (net), for pairs
        self.ana = [np.zeros((NY, NX), bool) for _ in LAYS]        # near analog tracks
        self.swk = [np.zeros((NY, NX), bool) for _ in LAYS]        # switching-node keep-out (per SW net below)
        self.swk_net = [np.zeros((NY, NX), np.int16) for _ in LAYS]
        self.swc = np.zeros((NY, NX), bool)                        # switching-node cost band
        self.pin = [np.full((NY, NX), -1, np.int16) for _ in LAYS]  # PIN_NEAR band round pads (pad net, -2 = many)
        self._edges()
        self._keepouts()
        self.fz_real = fanout_zones(board)
        self.fz = [] if FANOUT_RELEASED else self.fz_real
        self._fanout()
        self._pours()
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                self.add_item(pad, pad.GetNetCode())
                for li, L in enumerate(LAYS):
                    if pad.IsOnLayer(L) and pad.FlashLayer(L):
                        self._mark(self.pin[li], local_mask(item_rings(pad, L, PIN_NEAR)),
                                   pad.GetNetCode() if pad.GetNetCode() > 0 else -2)
        for t in board.GetTracks():
            self.add_item(t, t.GetNetCode())
            if t.Type() == p.PCB_TRACE_T and t.GetNetCode() in self.analog:
                li = LAYS.index(t.GetLayer()) if t.GetLayer() in LAYS else None
                if li is not None:
                    or_mask(self.ana[li], local_mask(item_rings(t, LAYS[li], ANA_NEAR)))
        self._switching()
        if "nothermal" not in OPT:
            self._thermals()
        else:
            self.n_thermal = 0
        self._hv_and_split()
        print("model: %.1f s; In2 antipads %d; thermal-spoke keep-outs %d" % (time.time() - t0, self.n_antipads,
                                                                          self.n_thermal), flush=True)

    def clr_of(self, net):
        return 0.25 if net in self.powercls else (max(FIELD_CLR, 0.15) if net in self.fieldcls else 0.15)

    def _mark_hzx(self, li, lm, pw):
        """R3 band of a high-Z pad on a power part: each cell keeps the set of Power-class nets exempt there. Where
        two parts' bands overlap, only the nets both parts carry stay exempt (routing stage: an overlap used to
        become -2 with own-pad relief, and a MOTOR_BUS via got 0.5 mm from R774's RDY_CK pad)."""
        if lm is None:
            return
        j0, i0, m = lm
        w = self.hzx[li][j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
        cur = w[m]
        out = cur.copy()
        for u in np.unique(cur):
            s_ = pw if u == -1 else (self.hzx_sets[u] & pw)
            if s_ not in self.hzx_idx:
                self.hzx_idx[s_] = len(self.hzx_sets)
                self.hzx_sets.append(s_)
            out[cur == u] = self.hzx_idx[s_]
        w[m] = out

    def _mark(self, arr, lm, net):
        if lm is None:
            return
        j0, i0, m = lm
        w = arr[j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
        cur = w[m]
        w[m] = np.where(cur == -1, net, np.where(cur == net, net, -2)).astype(np.int16)

    def add_item(self, item, net):
        net = net if net > 0 else -2
        is_via = item.Type() == p.PCB_VIA_T
        is_pad = item.Type() == p.PCB_PAD_T
        ic = self.clr_of(net)
        for li, L in enumerate(LAYS):
            if not item.IsOnLayer(L):
                continue
            if is_pad and not item.FlashLayer(L):
                continue
            cache = {}
            # R3, the other way round (routing stage): high-Z copper keeps Power-class tracks and vias HV_CLR away,
            # as check_routing measures it. A high-Z pad on a part that also carries a Power-class net (a divider's
            # top resistor) is exempt, as in the check. First full route: 15 high-Z nets had a power track within
            # 1 mm of a pad, because the power nets route first.
            part_pw = set()
            if is_pad and net in self.highz:
                part_pw = {q.GetNetCode() for q in item.GetParentFootprint().Pads()} & self.powercls
            hz_far = net in self.highz and not part_pw
            if part_pw:
                # exempt only for the Power-class nets this part carries, as the check does: the others are kept
                # HV_CLR away through hzx (routing stage: with a blanket exemption, PACK_PROT passed 0.5 mm from
                # R413's high-Z pad, whose part carries MOTOR_BUS)
                self._mark_hzx(li, local_mask(item_rings(item, L, HV_CLR + 1.0 + M_)), frozenset(part_pw))
            for c, (wd, cc, _, _) in CLASSES.items():
                rad = round(max(cc, ic) + wd / 2 + M_, 3)
                if c in ("hz", "hzvia", "hzg", "hzgvia") and net in self.powercls:
                    rad = round(HV_CLR + wd / 2 + M_, 3)
                if hz_far and c in ("p02", "p04", "p06", "p10", "p20", "pvia", "hvia"):
                    rad = round(HV_CLR + wd / 2 + M_, 3)
                if rad not in cache:
                    cache[rad] = local_mask(item_rings(item, L, rad))
                self._mark(self.occ[c][li], cache[rad], net)
        if is_via or (is_pad and item.GetDrillSize().x > 0):
            pos = item.GetPosition()
            x, y = p.ToMM(pos.x) - OX, p.ToMM(pos.y) - OY
            r = p.ToMM(item.GetDrillSize().x if is_pad else item.GetDrillValue()) / 2
            gap = 0.47 if is_pad else 0.22
            if is_pad and item.GetAttribute() == p.PAD_ATTRIB_NPTH:
                for li in range(len(LAYS)):          # JLC hole to copper 0.2 mm (+ margin)
                    for c, (wd, cc, _, _) in CLASSES.items():
                        self._mark(self.occ[c][li], local_mask(disc_rings(x, y, r + 0.22 + wd / 2)), -2)
            or_mask(self.hole, local_mask(disc_rings(x, y, r + gap + 0.20)))   # 0.4 mm drill at most

    def _thermals(self):
        """MainBoardRouteSmall (checker, d18acdb: 3 starved thermal reliefs, none at placement). Round each pad that
        joins a zone of its own net through thermal spokes, keep other nets' copper off where the spokes run:
        - outer pours (F.Cu, B.Cu): other nets' tracks and vias, within the pad outline grown by the zone's
          thermal gap + THERM_EXT + clearance (PUMP_LO at J1001.2 had 1 spoke of 2);
        - inner planes (In1 GND, In2 3V3 / 3V3_PERIPH), through-hole pads: other nets' vias, whose antipads would cut
          the plane web round the pad (In1 GND at J2104.12 and .15 went to a cut-off island)."""
        n = 0
        zl = [(z, L) for z in self.b.Zones() if not z.GetIsRuleArea() and z.GetNetCode() > 0
              for L in (p.F_Cu, p.B_Cu, p.In1_Cu, p.In2_Cu) if z.IsOnLayer(L)]
        for fp in self.b.GetFootprints():
            for pad in fp.Pads():
                net = pad.GetNetCode()
                if net <= 0:
                    continue
                c = pad.GetPosition()
                for z, L in zl:
                    if z.GetNetCode() != net or not z.Outline().Contains(c) or not pad.IsOnLayer(L):
                        continue
                    inner = L in (p.In1_Cu, p.In2_Cu)
                    if inner and pad.GetDrillSize().x == 0:
                        continue
                    if not inner and (self.nets[net] in PLANE_NETS
                                      or W.NET_AMPS.get(self.nets[net], (0.0,))[0] < THERM_MIN_A):
                        # outer pours: only where the spokes carry real current (PUMP_LO's was starved). Round the
                        # wheel LDOs' pours (30 mA) the keep-out closed H7_HB's way past U2001 (guarded test, 12-30)
                        continue
                    gap = p.ToMM(z.GetThermalReliefGap())
                    for cname, (wd, cc, is_via, _) in CLASSES.items():
                        if inner and not is_via:
                            continue
                        grow = gap + THERM_EXT + (IN2_CLR if inner else max(cc, self.clr_of(net))) + wd / 2 + M_
                        lm = local_mask(item_rings(pad, p.F_Cu if inner else L, grow))
                        if lm is None:
                            continue
                        j0, i0, m = lm
                        for li, LL in enumerate(LAYS):
                            if inner or LL == L:
                                # only free cells: another net's own pad clearance stays its way out
                                w_ = self.occ[cname][li][j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
                                w_[m & (w_ == -1)] = net
                    n += 1
        self.n_thermal = n

    def _edges(self):
        for c, (wd, cc, _, _) in CLASSES.items():
            k = int(math.ceil((EDGE + wd / 2 + M_) / RES))
            for a in self.occ[c]:
                a[:k, :] = -2
                a[-k:, :] = -2
                a[:, :k] = -2
                a[:, -k:] = -2

    def _keepouts(self):
        """Rule areas (the antenna keep-out is a rectangle): tracks and vias kept out, grown by the widest track's
        half-width or the via radius."""
        for z in self.b.Zones():
            if not z.GetIsRuleArea():
                continue
            bb = z.GetBoundingBox()
            x0, y0 = p.ToMM(bb.GetX()) - OX, p.ToMM(bb.GetY()) - OY
            x1, y1 = p.ToMM(bb.GetRight()) - OX, p.ToMM(bb.GetBottom()) - OY

            def box(grow):
                return (slice(max(int((y0 - grow) / RES), 0), min(int(math.ceil((y1 + grow) / RES)), NY)),
                        slice(max(int((x0 - grow) / RES), 0), min(int(math.ceil((x1 + grow) / RES)), NX)))
            for li, L in enumerate(LAYS):
                if z.IsOnLayer(L) and z.GetDoNotAllowTracks():
                    self.kt[li][box(1.0 + M_)] = True
            if z.GetDoNotAllowVias() and (z.IsOnLayer(p.F_Cu) or z.IsOnLayer(p.B_Cu)):
                self.kv[box(0.4 + M_)] = True

    def _fanout(self):
        """The socket fan-out zones: closed to every track and via, grown by each class's half-width (or via
        radius) + margin, as the board edge is."""
        for c, (wd, cc, _, _) in CLASSES.items():
            g = wd / 2 + M_
            for _, x0, y0, x1, y1 in self.fz:
                sl = (slice(max(int((y0 - g) / RES), 0), min(int(math.ceil((y1 + g) / RES)), NY)),
                      slice(max(int((x0 - g) / RES), 0), min(int(math.ceil((x1 + g) / RES)), NX)))
                for a in self.occ[c]:
                    a[sl] = -2

    def _pours(self):
        """Pour net per cell from the zone OUTLINES in priority order, less the no-fill rule areas."""
        for li, L in enumerate([p.F_Cu, p.B_Cu, p.In1_Cu, p.In2_Cu]):
            tgt = self.eff[li]
            zs = sorted([z for z in self.b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(L)],
                        key=lambda z: z.GetAssignedPriority())
            for z in zs:
                lm = local_mask(R.poly_rings(z.Outline()))
                if lm:
                    j0, i0, m = lm
                    tgt[j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] = z.GetNetCode()
            for z in self.b.Zones():
                if z.GetIsRuleArea() and z.GetDoNotAllowZoneFills() and z.IsOnLayer(L):
                    lm = local_mask(R.poly_rings(z.Outline()))
                    if lm:
                        j0, i0, m = lm
                        tgt[j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] = 0

    def _hv_and_split(self):
        """R3: per outer layer, the cells within HV_CLR of a Power-class pour. R2: the cells where In2 is one net, not
        a void, for a B.Cu track's full width plus SPLIT_GUARD."""
        self.split = {nc for nc, s in self.nets.items() if ANALOG_RE.match(s) or s in FAST_CLK or SPI_RE.match(s)
                      or s in GUARDED_2L}    # fix pass 3: K_BUF's B.Cu runs reference In2 too
        # job 0d.3: RB_ONELAYER=NET,NET (environment) routes those nets on F.Cu only too, for one run (K1's coil chain,
        # so other nets can cross it on B.Cu inside WIDEGAP's band)
        _one = set(filter(None, os.environ.get("RB_ONELAYER", "").split(",")))
        self.onelayer = {nc for nc, s in self.nets.items() if re.match(r"^WS[1-4]_PWR$", s) or (s in GUARDED and s not in GUARDED_2L)
                         or s in _one}
        # R5: bands round the guarded nets' copper (closed to aggressors) and round the aggressors' (closed to guarded)
        self.guarded = {nc for nc, s in self.nets.items() if s in GUARDED}
        self.aggr = {nc for nc, s in self.nets.items() if aggressor(s)}
        self.gband = [np.zeros((NY, NX), bool) for _ in LAYS]
        self.gbandv = [np.zeros((NY, NX), bool) for _ in LAYS]   # the same for a 0.6 mm via centre
        self.aband = [np.zeros((NY, NX), bool) for _ in LAYS]
        self.abandv = [np.zeros((NY, NX), bool) for _ in LAYS]   # the same for a 0.6 mm via centre (GUARDED_2L)
        for fp in self.b.GetFootprints():
            for pd in fp.Pads():
                self.band_add(pd, pd.GetNetCode())
        for t in self.b.GetTracks():
            self.band_add(t, t.GetNetCode())
        for z in self.b.Zones():                                   # fix pass 2: aggressor pours (PUMP_LO) too
            if not z.GetIsRuleArea() and z.GetNetCode() in self.aggr:
                for li, L in enumerate(LAYS):
                    if z.IsOnLayer(L):
                        for tgt, half in ((self.aband, 0.10), (self.abandv, 0.30)):
                            k_ = int(math.ceil((0.15 + GUARD_GAP + half + M_) / RES))
                            _or_grown(tgt[li], local_mask(R.poly_rings(z.GetFilledPolysList(L))), k_)
        self._railgap()
        self.highz = {nc for nc, f in self.full.items() if wclass(f) in ("hz", "hzg")}
        pw = np.array(sorted(self.powercls), dtype=np.int16)
        self.hv = []
        for li in range(len(LAYS)):
            m = np.isin(self.eff[li], pw)
            self.hv.append(_dilate(m, int(math.ceil((HV_CLR + 0.10 + M_) / RES))))
        e2 = self.eff[3].copy()
        # fix pass 2 (checker should-fix 7): In2's antipads are voids too (check_routing reads the fill): round every
        # through-hole pad and NPTH hole, the pad (or hole) radius + In2's 0.5 mm zone clearance (and its 0.3 mm
        # thermal gap for its own net)
        n_ap = 0
        for fp in self.b.GetFootprints():
            for pd in fp.Pads():
                if pd.GetAttribute() not in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH):
                    continue
                if pd.GetAttribute() == p.PAD_ATTRIB_NPTH:
                    r_ = p.ToMM(max(pd.GetDrillSize().x, pd.GetDrillSize().y)) / 2
                else:
                    r_ = p.ToMM(max(pd.GetSize().x, pd.GetSize().y)) / 2
                c_ = pd.GetPosition()
                lm = local_mask(disc_rings(p.ToMM(c_.x) - OX, p.ToMM(c_.y) - OY, r_ + IN2_CLR))
                if lm:
                    j0, i0, m = lm
                    e2[j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] = 0
                    n_ap += 1
        # ... and round the vias already on the board (stitching, thermal, earlier passes), except In2's own nets'
        in2nets = {self.code[n] for n, v in PLANE_NETS.items() if v[0] == "In2" and n in self.code}
        self.svia = np.full((NY, NX), -1, np.int32)        # R2: no via whose antipad would reach a split-net B.Cu track
        for t in self.b.GetTracks():
            if t.Type() == p.PCB_VIA_T and t.GetNetCode() not in in2nets:
                c_ = t.GetPosition()
                lm = local_mask(disc_rings(p.ToMM(c_.x) - OX, p.ToMM(c_.y) - OY,
                                           p.ToMM(t.GetWidth(p.F_Cu)) / 2 + IN2_CLR))
                if lm:
                    j0, i0, m = lm
                    e2[j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] = 0
                    n_ap += 1
            elif t.Type() == p.PCB_TRACE_T and t.GetLayer() == p.B_Cu and t.GetNetCode() in self.split:
                self.split_track_add(t, t.GetNetCode())
            if t.Type() == p.PCB_VIA_T and t.GetNetCode() in self.split:
                self.split_via_ring(t, p.ToMM(t.GetWidth(p.F_Cu)), t.GetNetCode())
        self.in2_k = k = int(math.ceil((0.30 + SPLIT_GUARD + M_) / RES))   # half of a 0.6 mm via, the widest item
        lo, hi = _minmax(e2, k)                                            # these nets use
        self.in2ok = (lo == hi) & (lo != 0)
        # fix pass 3: a split net's via also needs In2 copper at least IN2_SLIVER wide all round its own antipad, or
        # its antipad merges with a neighbour's into one void (the fill drops the thin web between them)
        self.in2_kv = kv = int(math.ceil((0.30 + IN2_CLR + IN2_SLIVER + M_) / RES))
        lo, hi = _minmax(e2, kv)
        self.in2vok = (lo == hi) & (lo != 0)
        self.n_antipads = n_ap

    def split_track_add(self, t, net):
        """R2 (fix pass 2): a split net's B.Cu track closes the cells where another net's via antipad (In2's 0.5 mm
        clearance round the via) would come within SPLIT_GUARD of it. -2: two split nets' zones overlap. Routing
        stage: sized for the biggest via, the 0.8 mm power via (was the 0.6 mm one: a MOTOR_BUS via's antipad
        reached K_BUF's B.Cu track in the first full route)."""
        lm = local_mask(item_rings(t, p.B_Cu, round(0.40 + IN2_CLR + SPLIT_GUARD + M_, 3)))
        if lm:
            j0, i0, m = lm
            sub = self.svia[j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
            sub[m & (sub != -1) & (sub != net)] = -2
            sub[m & (sub == -1)] = net

    def split_via_ring(self, v, d, net):
        """R2 (routing stage, checker carry-over): an IN2_SLIVER web round a split net's via antipad, closed to other
        nets' vias, so their antipads can't merge with it into one void. Radius: this antipad + IN2_SLIVER + the
        largest other antipad (a 0.8 mm power via + IN2_CLR). Closed to the net's own vias too (-2): two of its own
        vias 1.6 mm apart left a web too thin to fill, a void under the B.Cu track between them (first full route:
        VREF09, PF_VREF_R, WS4_F)."""
        c_ = v.GetPosition()
        r_ = d / 2 + IN2_CLR + IN2_SLIVER + 0.40 + IN2_CLR + M_
        lm = local_mask(disc_rings(p.ToMM(c_.x) - OX, p.ToMM(c_.y) - OY, r_))
        if lm:
            j0, i0, m = lm
            sub = self.svia[j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
            sub[m] = -2

    def in2_via(self, v, d):
        """R2 (fix pass 2): a committed via's In2 antipad is a void: not OK for B.Cu split-net tracks or their vias."""
        c_ = v.GetPosition()
        r_ = d / 2 + IN2_CLR + self.in2_k * RES
        lm = local_mask(disc_rings(p.ToMM(c_.x) - OX, p.ToMM(c_.y) - OY, r_))
        if lm:
            j0, i0, m = lm
            self.in2ok[j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] = False
        lm = local_mask(disc_rings(p.ToMM(c_.x) - OX, p.ToMM(c_.y) - OY, d / 2 + IN2_CLR + self.in2_kv * RES))
        if lm:
            j0, i0, m = lm
            self.in2vok[j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] = False

    def _railgap(self):
        """RAILGAP: per outer layer, a uint8 map of the copper of each side (bits, RG_OWN), and for each net the bits
        it must keep rail_rule.GAP from (RG_AVOID). The band itself is grown per call, by the net's own half-width
        (_rg_block), so it holds for a 1.0 mm Power track as well as a 0.2 mm one."""
        self.rg = [np.zeros((NY, NX), np.uint64) for _ in LAYS]     # job 0d.3c: 40 bits (WIDEGAP's classes, C)
        self.rg_own, self.rg_avoid, self.rg_padw = {}, {}, {}
        if not RAILGAP:
            return
        # job 0b (CheckStep4V2 MUST 3): the pads with a pin-pitch waiver, the same pairs rail_rule waives, and the
        # smallest gap the waiver allows there (the pads' own edge gap)
        wps = [RG.waiver_pairs(self.b), RG.waiver_pairs(self.b, None, RG.wide_kind, RG.wide_safe())]
        for L_, lst in [kv for wp_ in wps for kv in wp_.items()]:
            for ref, _, _, g, _, _, a_, c_ in lst:
                for k_ in ((ref, a_), (ref, c_)):
                    self.rg_padw[k_] = max(self.rg_padw.get(k_, 0.0), g)
        for nc, s_ in self.nets.items():
            o = rg_bits(s_)
            if o:
                self.rg_own[nc], self.rg_avoid[nc] = o
        for fp in self.b.GetFootprints():
            for pd in fp.Pads():
                self.rail_add(pd, pd.GetNetCode())
        for t in self.b.GetTracks():
            self.rail_add(t, t.GetNetCode())
        for z in self.b.Zones():
            nc = z.GetNetCode()
            if not z.GetIsRuleArea() and nc in self.rg_own:
                for li, L in enumerate(LAYS):
                    if z.IsOnLayer(L):
                        lm = local_mask(R.poly_rings(z.GetFilledPolysList(L)))
                        if lm:
                            j0, i0, m = lm
                            self.rg[li][j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] |= self.rg_own[nc]

    def rail_add(self, it, net):
        """RAILGAP: mark an item's copper (not grown) in its side's bit."""
        if not RAILGAP or net not in getattr(self, "rg_own", ()):   # (R5's first pass runs before _railgap)
            return
        for li, L in enumerate(LAYS):
            if it.IsOnLayer(L) and (it.Type() not in (p.PCB_PAD_T, p.PCB_VIA_T) or it.FlashLayer(L)):
                lm = local_mask(item_rings(it, L, 0))
                if lm:
                    j0, i0, m = lm
                    self.rg[li][j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] |= self.rg_own[net]

    def band_add(self, it, net):
        """R5: an item's band, the room a track of the other side may not use: clearance + GUARD_GAP + half a 0.2 mm
        track. Guarded nets are drawn with sig/hz (0.2 mm); aggressors may be wider, but their band is drawn from
        their own copper, so it holds for any width. (Step 4: also RAILGAP's copper map, rail_add.)"""
        self.rail_add(it, net)
        if net in self.guarded:
            tgts = ((self.gband, 0.10), (self.gbandv, 0.30))
        elif net in self.aggr:
            tgts = ((self.aband, 0.10), (self.abandv, 0.30))
        else:
            return
        for li, L in enumerate(LAYS):
            if it.IsOnLayer(L) and (it.Type() != p.PCB_PAD_T or it.FlashLayer(L)):
                for tgt, half in tgts:
                    or_mask(tgt[li], local_mask(item_rings(it, L, round(0.15 + GUARD_GAP + half + M_, 3))))

    def _switching(self):
        """Keep-out band round the switching-node copper (pads, and tracks of those nets), on both outer layers."""
        sw = {self.code[n] for n in SW_NETS if n in self.code}
        items = [pd for fp in self.b.GetFootprints() for pd in fp.Pads() if pd.GetNetCode() in sw]
        items += [t for t in self.b.GetTracks() if t.GetNetCode() in sw]
        for it in items:
            for li, L in enumerate(LAYS):
                if it.IsOnLayer(L):
                    lm = local_mask(item_rings(it, L, SW_KEEP))
                    if lm:
                        j0, i0, m = lm
                        self.swk[li][j0:j0 + m.shape[0], i0:i0 + m.shape[1]] |= m
                        self.swk_net[li][j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] = it.GetNetCode()
            lm = local_mask(item_rings(it, p.F_Cu if it.IsOnLayer(p.F_Cu) else p.B_Cu, SW_COST_R))
            or_mask(self.swc, lm)
        for z in self.b.Zones():
            if not z.GetIsRuleArea() and short(z.GetNetname()) in NOISY_POUR:
                or_mask(self.swc, local_mask(R.poly_rings(z.Outline())))   # the pour itself (+ the band below)
                bb = z.GetBoundingBox()
                x0, y0 = p.ToMM(bb.GetX()) - OX - SW_COST_R, p.ToMM(bb.GetY()) - OY - SW_COST_R
                x1, y1 = p.ToMM(bb.GetRight()) - OX + SW_COST_R, p.ToMM(bb.GetBottom()) - OY + SW_COST_R
                self.swc[max(int(y0 / RES), 0):int(y1 / RES), max(int(x0 / RES), 0):int(x1 / RES)] = True


def _shifts(k):
    for d in range(1, k + 1):
        yield (slice(d, None), slice(None, -d))
        yield (slice(None, -d), slice(d, None))


def _dilate(m, k):
    """Square dilation by k cells (separable)."""
    out = m.copy()
    for ax in (0, 1):
        acc = out.copy()
        for dst, src in _shifts(k):
            ix_d = (dst, slice(None)) if ax == 0 else (slice(None), dst)
            ix_s = (src, slice(None)) if ax == 0 else (slice(None), src)
            acc[ix_d] |= out[ix_s]
        out = acc
    return out


# RAILGAP bits: each side's copper, and what it keeps GAP from. Job 0d.3: RG_PH / RG_LP model rail_rule's PULL_HELD
# pairs (a pull-held safety net and a logic pull-up net, e.g. K1_ALLOW and MDDS_OE_N), which the band used to miss
RG_SH, RG_PP, RG_RL, RG_RP, RG_LO, RG_GND, RG_PH, RG_LP = 1, 2, 4, 8, 16, 32, 64, 128
# job 0d.3, WIDEGAP (rail_rule.wide_kind): K1's coil chain against every other net but SINK_EXEMPT, the heartbeat
# nets against the data lines. (Chain net against chain net isn't modeled: those meet at the chain FETs' own pins.)
RG_CH, RG_AN, RG_HB, RG_DT = 256, 512, 1024, 2048
RG_GV, RG_PPO = 4096, 8192          # WIDEGAP G: the coil-path gates against the push-pull output nets
# job 0d.3b: the classes held from every net but a few (rail_rule.VS_ALL): a victim bit and an aggressor bit each
RG_VS = {k: (1 << (14 + 2 * i), 1 << (15 + 2 * i))
         for i, k in enumerate(("A", "P", "Q", "T", "RL", "RH", "XS", "XC", "XK", "CA", "CL", "CW", "CV"))}    # bits 14-39 (job 0d.3c: C)


def rg_bits(name):
    """(own bits, bits to avoid) for a net name, or None. Job 0d.3: plus the PULL_HELD pairs (rail_rule.pair_kind)."""
    o = _rg_bits0(name)
    own, avoid = o if o else (0, 0)
    if name in RG.PULL_HELD and name in RG.SAFE_HIGH:
        own, avoid = own | RG_PH, avoid | RG_LP
    if name in RG.LOGIC_PULLS:
        own, avoid = own | RG_LP, avoid | RG_PH
    if name in RG.COIL_CHAIN:
        own, avoid = own | RG_CH, avoid | RG_AN
    elif name and name not in RG.SINK_EXEMPT and not name.startswith("unconnected"):
        own, avoid = own | RG_AN, avoid | RG_CH
    if name in RG.HB_NETS:
        own, avoid = own | RG_HB, avoid | RG_DT
    elif RG.is_data(name):
        own, avoid = own | RG_DT, avoid | RG_HB
    if name in RG.G_NETS or name in RG.N_NETS:      # job 0d.3b: N (H7_NRST's node) is held from them too
        own, avoid = own | RG_GV, avoid | RG_PPO
    if name in RG.PUSH_PULL:        # job 0d.3b: a G net that is push-pull (START_GATE) is also an aggressor to the rest
        own, avoid = own | RG_PPO, avoid | RG_GV
    if name and not name.startswith("unconnected"):
        for k_, (vic, excl) in RG.VS_ALL.items():
            bv, ba = RG_VS[k_]
            if name in vic:
                own, avoid = own | bv, avoid | ba
            elif not excl(name):
                own, avoid = own | ba, avoid | bv
    return (own, avoid) if own else None


def _rg_bits0(name):
    """(own bit, bits to avoid) for a net name, or None (before job 0d.3's pull-held bits)."""
    if name in RG.SAFE_PP:
        return RG_PP, RG_RP
    if name in RG.SAFE_HIGH:
        return RG_SH, RG_RL | RG_RP
    if name in RG.RAILS_PP:
        return RG_RP, RG_SH | RG_PP
    if name in RG.RAILS:
        return RG_RL, RG_SH
    if name in RG.SAFE_LOW:
        return RG_LO, RG_GND
    if name in RG.LOW_RAILS:
        return RG_GND, RG_LO
    return None


def rg_k(half, gap=None):
    """Cells to grow the other side's copper for a centre line of this half-width: gap (default GAP) + half + M_,
    plus one cell for the raster (square growth: it closes a little more on diagonals, never less)."""
    return int(math.ceil(((RG.GAP if gap is None else gap) + half + M_) / RES)) + 1


def _box_any(m, k):
    """Square dilation by k cells, in O(cells) (integral image)."""
    h, w = m.shape
    S = np.zeros((h + 2 * k + 1, w + 2 * k + 1), np.int32)
    S[1:, 1:] = np.pad(m, k).astype(np.int32).cumsum(0).cumsum(1)
    n = 2 * k + 1
    return (S[n:n + h, n:n + w] - S[:h, n:n + w] - S[n:n + h, :w] + S[:h, :w]) > 0


def _rg_block(M, li, win, bits, k):
    """RAILGAP: the cells of window win (j0, j1, i0, i1) closed to a centre line that keeps k cells from copper
    with any of bits on layer li."""
    j0, j1, i0, i1 = win
    a0, a1, b0, b1 = max(j0 - k, 0), min(j1 + k, NY), max(i0 - k, 0), min(i1 + k, NX)
    core = (M.rg[li][a0:a1, b0:b1] & bits) != 0
    if not core.any():
        return np.zeros((j1 - j0, i1 - i0), bool)
    return _box_any(core, k)[j0 - a0:j1 - a0, i0 - b0:i1 - b0]


def _minmax(e, k):
    """Min and max of e over a (2k+1)-cell square round each cell (separable)."""
    lo, hi = e.copy(), e.copy()
    for ax in (0, 1):
        l2, h2 = lo.copy(), hi.copy()
        for dst, src in _shifts(k):
            ix_d = (dst, slice(None)) if ax == 0 else (slice(None), dst)
            ix_s = (src, slice(None)) if ax == 0 else (slice(None), src)
            np.minimum(l2[ix_d], lo[ix_s], out=l2[ix_d])
            np.maximum(h2[ix_d], hi[ix_s], out=h2[ix_d])
        lo, hi = l2, h2
    return lo, hi


# ------------------------------------------------------------------ the search
STATS = []
DIRS = [(0, 1, 1.0), (0, -1, 1.0), (1, 0, 1.0), (-1, 0, 1.0),
        (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2))]
NL = len(LAYS)


def astar(M, net, cls, vcls, win, src, tgt_mask, own_pads, partner, via_target=None):
    """src: list of (li, j, i) global; tgt_mask: (NL, h, w) bool in window coords; returns list of (li, j, i)."""
    j0, j1, i0, i1 = win
    h, w = j1 - j0, i1 - i0
    N = h * w
    sl = (slice(j0, j1), slice(i0, i1))
    esc = np.zeros((h, w), bool)
    escb = np.zeros((h, w), bool)                         # R5: the band's smaller waiver round own pads
    escr = np.zeros((h, w), bool)                         # RAILGAP: its waiver round own pads (tracks only)
    escr_g = None                                         # ... down to the pads' own gap there (job 0b)
    rgb = M.rg_avoid.get(net) if RAILGAP else None
    nvip = np.zeros((h, w), bool)                         # MainBoardRouteSmall fixes (checker on 03c9070, finding 9):
    vrad = CLASSES[vcls][0] / 2 + 0.02                    # no via centre where the via would touch an own SMD pad
    for (x, y, rr, pd_) in own_pads:
        if i0 * RES - 5 <= x <= i1 * RES + 5 and j0 * RES - 5 <= y <= j1 * RES + 5:
            win_paste(esc, local_mask(disc_rings(x, y, rr + ESCAPE)), win)
            if pd_.GetAttribute() == p.PAD_ATTRIB_SMD:
                lay_ = p.F_Cu if pd_.IsOnLayer(p.F_Cu) else p.B_Cu
                win_paste(nvip, local_mask(item_rings(pd_, lay_, vrad)), win)
            if net in M.guarded or net in M.aggr:
                # fix pass 3 (nit 4): GUARD_ESC round the pad's own outline, as r5_rule checks it (was a disc of
                # half the pad's bounding box + GUARD_ESC, which waived more at the pad's sides)
                lay_ = p.F_Cu if pd_.IsOnLayer(p.F_Cu) else p.B_Cu
                win_paste(escb, local_mask(item_rings(pd_, lay_, GUARD_ESC)), win)
            g_ = M.rg_padw.get((pd_.GetParentFootprint().GetReference(), pd_.GetNumber())) if rgb else None
            if g_ is not None:                            # job 0b: only pads with a pin-pitch waiver, as the check
                lay_ = p.F_Cu if pd_.IsOnLayer(p.F_Cu) else p.B_Cu
                win_paste(escr, local_mask(item_rings(pd_, lay_, RG.WAIVE_R)), win)
                escr_g = g_ if escr_g is None else max(escr_g, g_)
    free, cost = [], []
    free_w = []
    for li in range(NL):
        o = M.occ[cls][li][sl]
        f = ((o == -1) | (o == net)) & ~M.kt[li][sl]
        fw = None
        if NECK[0] is not None:                           # MainBoardRouteSmall: the narrow neck at fine-pitch pads
            ncls, nm = NECK[0]
            on = M.occ[ncls][li][sl]
            fw = f.copy()
            f |= ((on == -1) | (on == net)) & nm[li][sl] & ~M.kt[li][sl]
        e = M.eff[li][sl]
        foreign = (e != 0) & (e != net)                   # another net's outer pour: closed, except at own pads
        f &= ~foreign | esc
        sk = M.swk[li][sl] & (M.swk_net[li][sl] != net)
        f &= ~sk | esc
        if net in M.powercls:                             # R3 the other way: high-Z pads on power parts
            hx = M.hzx[li][sl]
            ok_ = np.array([net in s_ for s_ in M.hzx_sets] + [False], bool)
            blk = (hx != -1) & ~ok_[np.where(hx >= 0, hx, len(M.hzx_sets))]
            f &= ~blk                                     # no own-pad relief (b51fc5d)
            if li == 0:
                hzv = blk.copy()
            else:
                hzv |= blk
        if net in M.highz:                                # R3, hard: 1 mm from Power-class pours
            f &= ~M.hv[li][sl] | esc
        if net in M.split and LAYS[li] == p.B_Cu:         # R2, hard: no B.Cu over an In2 split or void
            f &= M.in2ok[sl]
        if net in M.onelayer and LAYS[li] == p.B_Cu:      # WSn_PWR and R5's guarded nets: F.Cu only, no vias
            f[...] = False
        if net in M.guarded:                              # R5, hard: GUARD_GAP from aggressor copper
            f &= ~M.aband[li][sl] | escb
        elif net in M.aggr:                               # R5, hard, the other way round
            f &= ~M.gband[li][sl] | escb
        if rgb:                                           # RAILGAP, hard, both ways
            blk_ = _rg_block(M, li, win, rgb, rg_k(CLASSES[cls][0] / 2))
            if escr_g is not None:                        # in the waiver zone, the pads' own gap (less 0.005 mm)
                blk_ = (blk_ & ~escr) | (_rg_block(M, li, win, rgb, rg_k(CLASSES[cls][0] / 2, escr_g - 0.005)) & escr)
            f &= ~blk_
        free.append(f)
        free_w.append(f & (fw if fw is not None else True))
        c = np.zeros((h, w), np.uint8)
        if net in M.analog or group(M.full[net]) == 2:
            c[M.swc[sl] & ~esc] = 1
        if M.nets[net] in FAST_CLK:
            c[M.ana[li][sl]] = 2
        pn = M.pin[li][sl]
        c[(c == 0) & (pn != -1) & (pn != net) & ~esc] = 3
        cost.append(c)
    ov = [M.occ[vcls][li][sl] for li in range(NL)]
    vf = ~M.hole[sl] & ~M.kv[sl]
    for li in range(NL):
        vf &= (ov[li] == -1) | (ov[li] == net)
        e = M.eff[li][sl]
        vf &= ~((e != 0) & (e != net)) | esc
        vf &= ~(M.swk[li][sl] & (M.swk_net[li][sl] != net))
        if net in M.highz:
            vf &= ~M.hv[li][sl] | esc
        if net in M.aggr:                                 # R5: no aggressor via in a guarded net's band
            vf &= ~M.gbandv[li][sl]
        if net in M.guarded:                              # R5: a GUARDED_2L via keeps the band too
            vf &= ~M.abandv[li][sl]
        if rgb:                                           # RAILGAP: vias too, no waiver
            vf &= ~_rg_block(M, li, win, rgb, rg_k(CLASSES[vcls][0] / 2))
    if net in M.split:
        vf &= M.in2vok[sl]
    if net in M.powercls:
        vf &= ~hzv
    vf &= ~nvip                                           # vias sit beside the pad, joined by a short track
    if VBLOCK[0] is not None:                             # R2: a retry's closed via cells (route_net)
        vf &= ~VBLOCK[0][sl]
    sv = M.svia[sl]                                       # R2: no via antipad onto another net's split B.Cu track
    vf &= (sv == -1) | (sv == net)
    if net in M.onelayer or NOVIA[0]:
        vf[...] = False
    cheap = None
    if partner is not None:
        cheap = np.zeros((NL, h, w), bool)
        k = int(0.8 / RES)
        for li in range(NL):
            cm = M.mine[li][sl] == partner
            if cm.any():
                for dj in range(-k, k + 1, 2):
                    for di in range(-k, k + 1, 2):
                        cheap[li] |= np.roll(np.roll(cm, dj, 0), di, 1)
    free = np.array(free)
    cost = np.array(cost)
    vt = (via_target & vf) if via_target is not None else None
    srcl = []
    for (li, j, i) in src:
        jj, ii = j - j0, i - i0
        if 0 <= jj < h and 0 <= ii < w and free[li, jj, ii]:
            srcl.append((li, jj, ii))
    if not srcl:
        STATS.append((N, 0, False))
        return None
    lcost = LCOST_ANALOG if net in M.analog else LCOST
    via_cost = (1.6 if net not in M.analog else 4.0) / RES
    if M.nets[net] in W.VIA_GROUP_AMPS:                   # MainBoardRouteSmall fixes: each PACK_PROT layer change needs
        via_cost = VIA_COST_GROUP / RES                   # a second 1.2/0.6 via beside it
    F = 4
    hc, wc = (h + F - 1) // F, (w + F - 1) // F

    def coarse(a):
        pad = np.zeros(a.shape[:-2] + (hc * F, wc * F), bool)
        pad[..., :h, :w] = a
        return pad.reshape(a.shape[:-2] + (hc, F, wc, F)).any(axis=(-3, -1))
    cfree = coarse(free)
    ctgt = coarse(tgt_mask & free)
    cvf = coarse(vf)
    cvt = coarse(vt) if vt is not None else None
    csrc = list({(li, jj // F, ii // F) for (li, jj, ii) in srcl})
    # MainBoardPlacement: the 300 mm board's long nets (140-220 mm) need a bigger coarse budget (was 400000)
    cpath = search(cfree, cvf, ctgt, cvt, csrc, None, via_cost / F, 2000000, None, lcost)
    found = None
    # fix pass 2: a one-layer net (R5's guarded nets, WSn_PWR) can't hop a via round a block, so its long detours
    # ran out of the 1.5M fine budget (H7_HB, 185 mm, in the scratch route); half the layers, so 4M costs the same
    # routing stage: Power-class nets too (MOTOR_BUS_IN's 1 mm track ran out of 1.5M on the empty board and necked)
    fb = 4000000 if (net in M.onelayer or net in M.powercls) else 1500000
    if cpath is not None:
        corr = np.zeros((hc, wc), bool)
        for (li, jj, ii) in cpath:
            corr[max(jj - 3, 0):jj + 4, max(ii - 3, 0):ii + 4] = True
        cf = np.repeat(np.repeat(corr, F, 0), F, 1)[:h, :w]
        found = search(free & cf, vf & cf, tgt_mask, vt, srcl, cheap, via_cost, fb, cost, lcost)
    if found is None:
        found = search(free, vf, tgt_mask, vt, srcl, cheap, via_cost, fb,
                       cost, lcost)
    STATS.append((N, LAST_EXP[0], found is not None))
    if found is None:
        return None
    LAST_NARROW[0] = set()
    if NECK[0] is None:
        found = smooth(found, free, cost)
    else:
        # split at the neck's edge: the pieces in the neck are smoothed (and drawn) narrow, the rest wide, smoothed
        # only through cells that are free for the wide class; the shared cell at each edge is a wide-free one
        nm_l = NECK[0][1][:, sl[0], sl[1]]
        fw_a = np.array(free_w)
        pieces, cur = [], [found[0]]
        kind = bool(nm_l[found[0][0], found[0][1], found[0][2]])
        for c in found[1:]:
            k_ = bool(nm_l[c[0], c[1], c[2]])
            if k_ == kind:
                cur.append(c)
            elif kind:                                    # neck -> wide: the neck piece ends at the wide cell
                cur.append(c)
                pieces.append((kind, cur))
                cur, kind = [c], k_
            else:                                         # wide -> neck: the neck piece starts at the wide cell
                pieces.append((kind, cur))
                cur, kind = [cur[-1], c], k_
        pieces.append((kind, cur))
        out = []
        for kind, pc in pieces:
            sm = smooth(pc, free if kind else fw_a, cost) if len(pc) > 1 else pc
            if out and out[-1] == sm[0]:
                sm = sm[1:]
            for c in sm:
                if out and kind:
                    LAST_NARROW[0].add(len(out) - 1)      # the segment that ends at this cell is narrow
                out.append(c)
        found = out
    return [(li, jj + j0, ii + i0) for (li, jj, ii) in found]


def smooth(path, free, cost):
    """Greedy line-of-sight pulling on each layer run (from the power board's router)."""
    def los(a, b, budget):
        li, ja, ia = a
        _, jb, ib = b
        n = int(max(abs(jb - ja), abs(ib - ia)) * 4) + 1   # routing stage: was * 2 (corner cutting near pads)
        js = np.rint(np.linspace(ja, jb, n)).astype(int)
        is_ = np.rint(np.linspace(ia, ib, n)).astype(int)
        if not free[li, js, is_].all():
            return False
        return (cost[li, js, is_] > 0).sum() <= budget
    out = [path[0]]
    i = 0
    L = len(path)
    while i < L - 1:
        if path[i + 1][0] != path[i][0]:
            out.append(path[i + 1])
            i += 1
            continue
        end = i + 1
        while end + 1 < L and path[end + 1][0] == path[i][0]:
            end += 1
        best = i + 1
        k = i + 1
        while k <= end:
            seg = path[i:k + 1]
            budget = sum(1 for c in seg if cost[c[0], c[1], c[2]] > 0) * 2
            if los(path[i], path[k], budget):
                best = k
                k += 1 if k - i < 8 else 4
            else:
                break
        if best < end and k > end:
            best = end
        out.append(path[best])
        i = best
    return out


LAST_EXP = [0]
VBLOCK = [None]
VIA_COST_GROUP = 12.0             # MainBoardRouteSmall fixes: mm-equivalent cost of a PACK_PROT via
NOVIA = [False]                   # MainBoardRouteSmall: this connection carries more than a via (VIA_AMPS)
NECK = [None]                     # MainBoardRouteSmall: (narrow class, mask) round fine-pitch own pads
LAST_NARROW = [set()]             # indices k of astar's last path whose segment k -> k + 1 is drawn narrow
COSTF = (1.0, SW_COST, ANA_COST, PIN_COST)


def search(free, vf, tgt, vt, src, cheap, via_cost, cap, cost, lcost):
    """A* on (NL, h, w) bool maps; src (li, j, i) local; returns the local path or None."""
    _, h, w = free.shape
    N = h * w
    freeb = [bytearray(free[li].astype(np.uint8).tobytes()) for li in range(NL)]
    vfb = bytearray(vf.astype(np.uint8).tobytes())
    tb = [bytearray((tgt[li] & free[li]).astype(np.uint8).tobytes()) for li in range(NL)]
    vtb = bytearray(vt.astype(np.uint8).tobytes()) if vt is not None else None
    chb = [bytearray(cheap[li].astype(np.uint8).tobytes()) for li in range(NL)] if cheap is not None else None
    cob = [bytes(cost[li].astype(np.uint8).tobytes()) for li in range(NL)] if cost is not None else None
    anyt = np.any(tgt & free, axis=0)
    if vt is not None:
        anyt = anyt | vt
    tj, ti = np.nonzero(anyt)
    if len(tj) == 0:
        LAST_EXP[0] = 0
        return None
    tj0, tj1, ti0, ti1 = int(tj.min()), int(tj.max()), int(ti.min()), int(ti.max())
    INF = float("inf")
    g = [array.array("d", [INF]) * N for _ in range(NL)]
    par = [array.array("i", [-1]) * N for _ in range(NL)]
    pq = []
    for (li, jj, ii) in src:
        k = jj * w + ii
        if freeb[li][k] and g[li][k] > 0:
            g[li][k] = 0.0
            pq.append((0.0, 0.0, li, k))
    heapq.heapify(pq)
    sq2 = math.sqrt(2)
    WT = 1.4
    found = None
    nexp = 0
    while pq:
        f_, gc, li, k = heapq.heappop(pq)
        if gc > g[li][k]:
            continue
        nexp += 1
        if nexp > cap:
            break
        if tb[li][k] or (vtb is not None and vtb[k]):
            found = (li, k)
            break
        jj, ii = divmod(k, w)
        lc = lcost[li]
        fb = freeb[li]
        gl = g[li]
        pl = par[li]
        ch = chb[li] if chb is not None else None
        co = cob[li] if cob is not None else None
        for dj, di, st in DIRS:
            nj = jj + dj
            ni = ii + di
            if nj < 0 or nj >= h or ni < 0 or ni >= w:
                continue
            nk = nj * w + ni
            if not fb[nk]:
                continue
            c = st * lc
            if ch is not None and ch[nk]:
                c *= 0.55
            if co is not None and co[nk]:
                c *= COSTF[co[nk]]
            ng = gc + c
            if ng < gl[nk]:
                gl[nk] = ng
                pl[nk] = li * N + k
                dy = tj0 - nj if nj < tj0 else (nj - tj1 if nj > tj1 else 0)
                dx = ti0 - ni if ni < ti0 else (ni - ti1 if ni > ti1 else 0)
                hh = (dx + (sq2 - 1) * dy if dx > dy else dy + (sq2 - 1) * dx) * WT
                heapq.heappush(pq, (ng + hh, ng, li, nk))
        if vfb[k]:
            for l2 in range(NL):
                if l2 != li and freeb[l2][k]:
                    ng = gc + via_cost
                    if ng < g[l2][k]:
                        g[l2][k] = ng
                        par[l2][k] = li * N + k
                        heapq.heappush(pq, (ng + (f_ - gc), ng, l2, k))
    LAST_EXP[0] = nexp
    if found is None:
        return None
    path = []
    li, k = found
    while True:
        jj, ii = divmod(k, w)
        path.append((li, jj, ii))
        pk = par[li][k]
        if pk < 0:
            break
        li, k = divmod(pk, N)
    path.reverse()
    return path


# ------------------------------------------------------------------ islands
def island_rings(items, layer):
    out = []
    for it in items:
        if not it.IsOnLayer(layer):
            continue
        if it.Type() == p.PCB_ZONE_T:
            out.extend(R.poly_rings(it.GetFilledPolysList(layer)))
        elif it.Type() == p.PCB_PAD_T and not it.FlashLayer(layer):
            continue
        else:
            out.extend(item_rings(it, layer, 0))
    return out


class ZonePart:
    """The fill islands of one zone that one group of items actually touches (MainBoardRouteSmall). Before, the whole
    zone was one item of every group touching it: a pad on a cut-off fill island (F2002.1 on the WS1_LDO pour)
    looked reached, since its group held the zone, and R4 passed with the LDO and the PTC on two islands."""

    def __init__(self, z, polys, main):
        self.z = z
        self.polys = polys                 # {layer: SHAPE_POLY_SET of the touched outlines}
        self.main = main                   # {layer: True if the zone's largest outline on that layer is among them}
        self.m_Uuid = z.m_Uuid

    def Type(self):
        return p.PCB_ZONE_T

    def IsOnLayer(self, L):
        return L in self.polys

    def GetFilledPolysList(self, L):
        return self.polys[L]

    def GetNetCode(self):
        return self.z.GetNetCode()

    def GetNetname(self):
        return self.z.GetNetname()

    def GetZoneName(self):
        return self.z.GetZoneName()


def _item_shape(it, L):
    if it.Type() == p.PCB_PAD_T and not it.FlashLayer(L):
        return None
    if not it.IsOnLayer(L):
        return None
    return it.GetEffectiveShape(L)


def split_zones(items):
    """items of one KiCad cluster -> the same items with each zone replaced by a ZonePart of the fill outlines that
    some other item of the cluster touches."""
    plain = [it for it in items if it.Type() != p.PCB_ZONE_T]
    out = list(plain)
    for z in [it for it in items if it.Type() == p.PCB_ZONE_T]:
        polys, main = {}, {}
        for L in z.GetLayerSet().Seq():
            if not z.IsOnLayer(L) or L not in (p.F_Cu, p.B_Cu, p.In1_Cu, p.In2_Cu):
                continue
            fp_ = z.GetFilledPolysList(L)
            n = fp_.OutlineCount()
            if n == 0:
                continue
            areas = [fp_.UnitSet(k).Area() for k in range(n)]
            big = max(range(n), key=lambda k: areas[k])
            keep = []
            for k in range(n):
                u = fp_.UnitSet(k)
                ub = u.BBox()
                for it in plain:
                    if not ub.Intersects(it.GetBoundingBox()):
                        continue
                    sh = _item_shape(it, L)
                    if sh is not None and u.Collide(sh, 0):
                        keep.append(k)
                        break
            if keep:
                ps = p.SHAPE_POLY_SET()
                for k in keep:
                    ps.Append(fp_.UnitSet(k))
                polys[L] = ps
                main[L] = big in keep
        if polys:
            out.append(ZonePart(z, polys, main))
    return out


def islands_of(M, net):
    """Groups of connected items of a net (KiCad connectivity, zone fills included). MainBoardRouteSmall (checker,
    d18acdb): seeded from tracks and vias too, so an island with no pad (an anchor via joined to nothing) is a group;
    and each zone counts only with the fill islands the group touches (ZonePart)."""
    conn = M.b.GetConnectivity()
    seeds = [pd for fp in M.b.GetFootprints() for pd in fp.Pads() if pd.GetNetCode() == net]
    seeds += [t for t in M.b.GetTracks() if t.GetNetCode() == net]
    seen = set()
    groups = []
    for sd in seeds:
        if sd.m_Uuid.AsString() in seen:
            continue
        items = [sd] + list(conn.GetConnectedItems(sd))
        ids, keep = set(), []
        for it in items:
            if it.GetNetCode() != net:
                continue
            u = it.m_Uuid.AsString()
            if u in ids:
                continue
            ids.add(u)
            keep.append(it)
        for it in keep:
            if it.Type() != p.PCB_ZONE_T:
                seen.add(it.m_Uuid.AsString())
        groups.append(split_zones(keep))
    return groups


def n_pads(g):
    return sum(1 for it in g if it.Type() == p.PCB_PAD_T)


def group_amps(M, g):
    """[(amps, light)] for the pads of a group (route_width.pad_amps)."""
    out = []
    for it in g:
        if it.Type() != p.PCB_PAD_T:
            continue
        fp = it.GetParentFootprint()
        dnp = fp.IsDNP() if hasattr(fp, "IsDNP") else False
        out.append(W.pad_amps(fp.GetReference(), fp.GetValue(), M.nets[it.GetNetCode()], dnp))
    return out


def width_classes(M, net, cls0, w_req):
    """Track classes to try for a connection that needs w_req mm: the net's own class if wide enough, then its
    narrower fall-backs down to w_req; if the own class is too narrow, the next wider classes of its family."""
    if not W.has_floor(M.nets[net]) or cls0 in ("hz", "hzg"):
        return FALLBACK[cls0]
    fam = FAMILY["power"] if cls0 in FAMILY["power"] else FAMILY["plain"]
    ok = [c for c in fam if CLASSES[c][0] >= w_req - 1e-6 and c != "sig"]   # floored nets: s2, never sig
    w0 = CLASSES[cls0][0]
    if w0 >= w_req - 1e-6:
        return [cls0] + sorted([c for c in ok if CLASSES[c][0] < w0], key=lambda c: -CLASSES[c][0])
    return sorted([c for c in ok if CLASSES[c][0] > w0], key=lambda c: CLASSES[c][0])


def heavy_targets(M, main, w_req, i_cut):
    """The part of the main island a connection that needs w_req may end on (MainBoardRouteSmall): pours, vias that
    carry i_cut, tracks at least w_req wide, and pads that aren't light. A heavy island joined to a thin track or a
    divider's pad would push its current through copper sized for a trickle (first test route: 3V3 at U202)."""
    if w_req <= W.LIGHT_FLOOR + 1e-6:
        return main
    out = []
    for it in main:
        ty = it.Type()
        if ty == p.PCB_ZONE_T:
            out.append(it)
        elif ty == p.PCB_VIA_T:
            d = p.ToMM(it.GetBoundingBox().GetWidth())    # via diameter (GetWidth() without a layer asserts)
            cap = VIA_AMPS["hvia"] if d >= 1.19 else VIA_AMPS["pvia"] if d >= 0.79 else (VIA_AMPS["via"] if d >= 0.59 else VIA_AMPS["sv"])
            if cap >= i_cut:
                out.append(it)
        elif ty == p.PCB_TRACE_T:
            if p.ToMM(it.GetWidth()) >= w_req - 1e-6:
                out.append(it)
        elif ty == p.PCB_PAD_T:
            fp = it.GetParentFootprint()
            if not W.pad_amps(fp.GetReference(), fp.GetValue(), M.nets[it.GetNetCode()])[1]:
                out.append(it)
    return out if any(it.Type() != p.PCB_ZONE_T for it in out) or any(it.Type() == p.PCB_ZONE_T for it in out) \
        else main


def neck_for(M, net, cls0, pads, w_req):
    """(narrow class, mask) for the neck: within W.NECK_LEN of an own pad narrower than w_req, the track may be
    LIGHT_FLOOR wide, so a wide supply track can leave a fine-pitch pin (U202, TPS2116 at 0.5 mm pitch: every pin
    failed at 0.5-1.0 mm in the first test route). None if no pad needs it."""
    if not W.has_floor(M.nets[net]) or w_req <= W.LIGHT_FLOOR + 1e-6:
        return None
    # MainBoardRouteSmall fixes 2 (checker on 81924ee, finding 2): a pad is fine pitch only if clearly narrower than
    # the need (route_width.is_fine), and pads a trunk neck failed at (NO_NECK, from fix_widths) get none. The neck
    # is as wide as the pads it serves allow (route_width.neck_floor, as route_rules.is_neck checks): the mask holds
    # only the fine pads of the narrowest neck class, so a neck never ends at a pad that allows a wider one.
    def nar(pd):
        return min(p.ToMM(pd.GetSize().x), p.ToMM(pd.GetSize().y))
    fine = [pd for (_, _, _, pd) in pads if W.is_fine(nar(pd), w_req)
            and (pd.GetParentFootprint().GetReference(), pd.GetNumber()) not in NO_NECK]
    if not fine:
        return None
    fam = ("p02", "p04", "p06", "p10") if cls0 in FAMILY["power"] else ("s2", "s4", "s6", "w10")

    def ncls_of(pd):
        nf = W.neck_floor(nar(pd), w_req)
        return [c for c in fam if CLASSES[c][0] <= nf + 1e-6][-1]
    ncls = min((ncls_of(pd) for pd in fine), key=lambda c: CLASSES[c][0])
    fine = [pd for pd in fine if ncls_of(pd) == ncls]
    mask = None
    for pd in fine:
        if mask is None:
            mask = np.zeros((NL, NY, NX), bool)
        for li, L in enumerate(LAYS):
            if pd.IsOnLayer(L) and pd.FlashLayer(L):
                or_mask(mask[li], local_mask(item_rings(pd, L, W.NECK_LEN)))
    return (ncls, mask) if mask is not None else None


def via_class(M, net):
    return via_class_of(M.full[net])


def cells_of(items, win):
    j0, j1, i0, i1 = win
    h, w = j1 - j0, i1 - i0
    t = np.zeros((NL, h, w), bool)
    for li in range(NL):
        for ring in island_rings(items, LAYS[li]):
            win_paste(t[li], local_mask([ring]), win)
    return t


def bbox_items(items):
    xs, ys = [], []
    for it in items:
        if it.Type() == p.PCB_ZONE_T:
            continue
        bb = it.GetBoundingBox()
        xs += [p.ToMM(bb.GetX()) - OX, p.ToMM(bb.GetRight()) - OX]
        ys += [p.ToMM(bb.GetY()) - OY, p.ToMM(bb.GetBottom()) - OY]
    return min(xs), min(ys), max(xs), max(ys)


def window(x0, y0, x1, y1, margin):
    return (max(int((y0 - margin) / RES), 0), min(int((y1 + margin) / RES) + 1, NY),
            max(int((x0 - margin) / RES), 0), min(int((x1 + margin) / RES) + 1, NX))


# ------------------------------------------------------------------ committing a path
NEW_VIAS = set()
COMMITTED = []                    # every path this run drew: [net, items, on the board]; rip-up takes whole paths


def make_via(M, net, vcls, j, i):
    d, _, _, drill = CLASSES[vcls]
    v = p.PCB_VIA(M.b)
    NEW_VIAS.add(v.m_Uuid.AsString())
    v.SetPosition(mmv(*cell_xy(j, i)))
    v.SetDrill(p.FromMM(drill))
    v.SetWidth(p.FromMM(d))
    v.SetLayerPair(p.F_Cu, p.B_Cu)
    v.SetViaType(p.VIATYPE_THROUGH)
    v.SetNetCode(net)
    M.b.Add(v)
    M.add_item(v, net)
    M.band_add(v, net)
    M.in2_via(v, d)
    if net in M.split:
        M.split_via_ring(v, d, net)
    return v


def commit(M, net, cls, vcls, path, narrow=None, ncls=None):
    """Turn the cell path into tracks and vias on the board and in the model. narrow: indices k whose segment
    k -> k + 1 is drawn in ncls (the neck at fine-pitch pads, MainBoardRouteSmall)."""
    narrow = narrow or set()
    new = []
    state = {"n": False}

    def seg(a, b, li):
        if a == b:
            return
        wd = CLASSES[ncls if state["n"] else cls][0]
        t = p.PCB_TRACK(M.b)
        t.SetStart(mmv(*cell_xy(*a)))
        t.SetEnd(mmv(*cell_xy(*b)))
        t.SetWidth(p.FromMM(wd))
        t.SetLayer(LAYS[li])
        t.SetNetCode(net)
        M.b.Add(t)
        new.append((t, li))

    run_start = path[0]
    prev = path[0]
    d_prev = None
    state["n"] = 0 in narrow
    for k, cur in enumerate(path[1:]):
        nk = k in narrow                                  # segment path[k] -> path[k + 1] = prev -> cur
        if cur[0] != prev[0]:
            seg((run_start[1], run_start[2]), (prev[1], prev[2]), prev[0])
            new.append((make_via(M, net, vcls, prev[1], prev[2]), None))
            run_start = cur
            d_prev = None
            state["n"] = (k + 1) in narrow
        else:
            d = (cur[1] - prev[1], cur[2] - prev[2])
            if (d_prev is not None and d != d_prev) or nk != state["n"]:
                seg((run_start[1], run_start[2]), (prev[1], prev[2]), prev[0])
                run_start = prev
                state["n"] = nk
            d_prev = d
        prev = cur
    seg((run_start[1], run_start[2]), (prev[1], prev[2]), prev[0])
    COMMITTED.append([net, [it for it, _ in new], True])
    for it, li in new:
        if li is None:
            continue
        M.add_item(it, net)
        lm = local_mask(item_rings(it, LAYS[li], 0))
        if lm:
            j0, i0, m = lm
            M.mine[li][j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] = net
        if net in M.split and LAYS[li] == p.B_Cu:         # R2: keep other nets' vias off it
            M.split_track_add(it, net)
        if net in M.analog:
            or_mask(M.ana[li], local_mask(item_rings(it, LAYS[li], ANA_NEAR)))
        M.band_add(it, net)
    return new


# ------------------------------------------------------------------ routing a net
def own_pads(M, net):
    out = []
    for fp in M.b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() == net:
                bb = pd.GetBoundingBox()
                r = max(p.ToMM(bb.GetWidth()), p.ToMM(bb.GetHeight())) / 2
                out.append((p.ToMM(pd.GetPosition().x) - OX, p.ToMM(pd.GetPosition().y) - OY, r, pd))
    return out


def fmt_bbox(g):
    x0, y0, x1, y1 = bbox_items(g)
    refs = sorted({it.GetParentFootprint().GetReference() + "." + it.GetNumber() for it in g
                   if it.Type() == p.PCB_PAD_T})
    return "(%.1f, %.1f)-(%.1f, %.1f) %s" % (x0, y0, x1, y1, " ".join(refs[:6]))


def on_plane(M, net, g):
    """True if the island already reaches its plane: the main (largest) fill island of that net's zone on the plane
    layer (MainBoardRouteSmall: a cut-off plane island, In1 GND at J2104, isn't the plane)."""
    lay = {"In1": p.In1_Cu, "In2": p.In2_Cu}[PLANE_NETS[M.nets[net]][0]]
    return any(it.Type() == p.PCB_ZONE_T and it.IsOnLayer(lay) and it.GetNetCode() == net
               and getattr(it, "main", {}).get(lay, True) for it in g)


def route_to_plane(M, net, g, log):
    """Join an island to its plane through one via beside it, where the plane is this net."""
    name = M.nets[net]
    lay = PLANE_NETS[name][0]
    eff = M.eff[2] if lay == "In1" else M.eff[3]
    x0, y0, x1, y1 = bbox_items(g)
    pads = own_pads(M, net)
    for margin in (1.5, 3.0, 6.0):
        win = window(x0, y0, x1, y1, margin)
        sl = (slice(win[0], win[1]), slice(win[2], win[3]))
        src = np.argwhere(cells_of(g, win))
        src = [(int(a), int(b) + win[0], int(c) + win[2]) for a, b, c in src]
        e_ = eff[sl] == net
        k = int(0.6 / RES)                                 # keep 0.6 mm inside the plane region (split edges)
        vt = e_.copy()
        for dj, di in ((k, 0), (-k, 0), (0, k), (0, -k), (k, k), (-k, -k), (k, -k), (-k, k)):
            vt &= np.roll(np.roll(e_, dj, 0), di, 1)
        tgt = np.zeros((NL,) + vt.shape, bool)
        w_req, i_ = W.need_width(name, group_amps(M, g), [(99.0, False)])
        pv = "via" if i_ <= VIA_AMPS["via"] else "pvia"     # MainBoardRouteSmall: the stub's via carries it all
        if w_req <= W.LIGHT_FLOOR + 1e-6 and i_ <= VIA_AMPS["sv"]:
            pv = "sv"                                     # a light pad (U202's GND pin): the small via fits
        for cls in width_classes(M, net, "s4", w_req):
            NECK[0] = neck_for(M, net, "s4", pads, w_req)
            path = astar(M, net, cls, pv, win, src, tgt, pads, None, via_target=vt)
            nk = (LAST_NARROW[0], NECK[0][0]) if (path and NECK[0] is not None) else (None, None)
            NECK[0] = None
            if path:
                commit(M, net, cls, pv, path, nk[0], nk[1])
                make_via(M, net, pv, path[-1][1], path[-1][2])
                return True
    return False


def route_net(M, net, log):
    name = M.nets[net]
    full = M.full[net]
    cls0 = wclass(full)
    vcls = via_class(M, net)
    groups = islands_of(M, net)
    if name not in PLANE_NETS and not FANOUT_RELEASED:
        # the socket fan-out waits: a group of socket pads alone is a deferred stub, not routed
        keep = []
        for g in groups:
            if n_pads(g) and all(is_socket_pad(it) for it in g):
                for it in g:
                    DEFERRED.add((name, it.GetParentFootprint().GetReference() + "." + it.GetNumber()))
            else:
                keep.append(g)
        groups = keep
    if len(groups) <= 1:
        return 0, 0
    ok = fail = 0
    if name in PLANE_NETS:
        rest = []
        for g in groups:
            if on_plane(M, net, g):
                continue
            if route_to_plane(M, net, g, log):
                ok += 1
            else:
                rest.append(g)
        if not rest:
            return ok, fail
        M.b.BuildConnectivity()
        groups = islands_of(M, net)                      # what is left joins the nearest same-net copper
        if len(groups) <= 1:
            return ok, fail
    partner = None
    for a, b_ in PAIRS:
        if name == b_ and a in M.code:
            partner = M.code[a]
        if name == a and b_ in M.code:
            partner = M.code[b_]
    has_zone = any(it.Type() == p.PCB_ZONE_T for g in groups for it in g)
    floored = W.has_floor(name)

    def heavy(g):                                         # amps on the group's pads that aren't light
        return round(sum(a for a, lt in group_amps(M, g) if not lt), 2) if floored else 0
    # MainBoardRouteSmall: a floored net starts from its heaviest island and joins the heavy ones first, so the
    # trunk is drawn for the current and the light branches hang off it (a heavy island joined late to a thin
    # branch pushed its current through it)
    if floored:
        groups.sort(key=lambda g: (-heavy(g), -n_pads(g), -(any(it.Type() == p.PCB_ZONE_T for it in g)), -len(g)))
    else:                                                 # as before MainBoardRouteSmall (H7_HB failed with the
        groups.sort(key=lambda g: (-(any(it.Type() == p.PCB_ZONE_T for it in g)), -len(g)))   # pad-count order)
    main = list(groups[0])
    rest = groups[1:]
    pads = own_pads(M, net)
    while rest:
        def dist(g):
            x0, y0, x1, y1 = bbox_items(g)
            if any(it.Type() != p.PCB_ZONE_T for it in main):
                mx0, my0, mx1, my1 = bbox_items(main)
            else:
                mx0, my0, mx1, my1 = x0, y0, x1, y1
            return max(mx0 - x1, x0 - mx1, 0) + max(my0 - y1, y0 - my1, 0)
        rest.sort(key=(lambda g: (-heavy(g), dist(g))) if floored else dist)
        g = rest.pop(0)
        path = None
        gx0, gy0, gx1, gy1 = bbox_items(g)
        # MainBoardRouteSmall fixes (checker on 03c9070, findings 4-5, option 3): the join is sized by the whole net:
        # its far side is every pad of the net not in the island, joined yet or not (was the main island so far, so
        # a heavy island joined later pushed its current through a join sized before it)
        if W.has_floor(name):
            def key_(it):
                return it.GetParentFootprint().GetReference(), it.GetNumber()
            ing = {key_(it) for it in g if it.Type() == p.PCB_PAD_T}
            far = group_amps(M, [pd for (_, _, _, pd) in pads if key_(pd) not in ing])
            w_req, i_cut = W.need_width(name, group_amps(M, g), far)
            # and the other way round, as route_rules.width_rule cuts it: the main island's pads against this island
            # plus the pads not joined yet (one may later join on this island's side: NUC_VIN's R2101 leg, 0.2 mm,
            # with J1503.15 still open)
            inm = {key_(it) for it in main if it.Type() == p.PCB_PAD_T}
            if inm:
                w2, i2 = W.need_width(name, group_amps(M, main),
                                      group_amps(M, [pd for (_, _, _, pd) in pads if key_(pd) not in inm]))
                if w2 > w_req + 1e-9:
                    w_req, i_cut = w2, i2
        else:
            w_req, i_cut = 0, 0
        tmain = heavy_targets(M, main, w_req, i_cut)
        if has_zone or len(main) > 12:
            # aim at the nearest copper of the main island, not all of it
            big = window(gx0, gy0, gx1, gy1, 25.0)
            tb = np.argwhere(np.any(cells_of(tmain, big), axis=0))
            use_main_bbox = False
            if len(tb):
                cx, cy = (gx0 + gx1) / 2, (gy0 + gy1) / 2
                yy = (tb[:, 0] + big[0] + 0.5) * RES
                xx = (tb[:, 1] + big[2] + 0.5) * RES
                k = int(np.argmin((xx - cx) ** 2 + (yy - cy) ** 2))
                gx0, gy0, gx1, gy1 = min(gx0, xx[k]), min(gy0, yy[k]), max(gx1, xx[k]), max(gy1, yy[k])
            else:                     # MainBoardPlacement: main copper more than 25 mm away (long nets on 300 mm)
                use_main_bbox = True
        else:
            use_main_bbox = True
        use = None
        cands = width_classes(M, net, cls0, w_req)
        if name in W.FIXED_W and cands and "p20" not in cands and w_req > W.LIGHT_FLOOR + 1e-6:
            cands = ["p20"] + cands                       # PACK_PROT: 1.0 mm floor, wider where there's room
        uv = vcls
        if i_cut > VIA_AMPS[vcls] and i_cut <= VIA_AMPS["hvia"] and vcls in ("pvia", "via"):
            uv = "hvia"                                   # a bigger via for 2-3 A
        NOVIA[0] = i_cut > VIA_AMPS[uv] or name in SW_NETS   # more than one via carries: one layer, no via
        # MainBoardRouteSmall fixes 2 (the lead's C): a buck's switch node stays on one layer, with no via
        if name in W.VIA_GROUP_AMPS and i_cut > 0.05:     # MainBoardRouteSmall fixes: PACK_PROT may change layer on
            uv, NOVIA[0] = "hvia", False                  # a 1.2/0.6 via (dearly, VIA_COST_GROUP); route_vias.py
                                                          # then adds the vias it needs beside it (4.3 A together)
        NECK[0] = neck_for(M, net, cls0, pads, w_req)
        if not cands:
            fail += 1
            log.append("FAILED %s: island at %s (%.1f A needs %.2f mm: a pour, not a track)" % (
                name, fmt_bbox(g), i_cut, w_req))
            print("    " + log[-1], flush=True)
            continue
        for margin in MARGINS:
            x0, y0, x1, y1 = gx0, gy0, gx1, gy1
            if use_main_bbox and any(it.Type() != p.PCB_ZONE_T for it in tmain):
                mx0, my0, mx1, my1 = bbox_items(tmain)
                x0, y0, x1, y1 = min(x0, mx0), min(y0, my0), max(x1, mx1), max(y1, my1)
            win = window(x0, y0, x1, y1, margin)
            src = np.argwhere(cells_of(g, win))
            src = [(int(a), int(b) + win[0], int(c) + win[2]) for a, b, c in src]
            tgt = cells_of(tmain, win)
            for use in cands:
                t0 = time.time()
                path = astar(M, net, use, uv, win, src, tgt, pads, partner)
                tries = 0
                while path and net in M.split and tries < 4:
                    # R2 (routing stage): a split net's own vias closer than SPLIT_VIA_GAP leave an In2 web too thin
                    # to fill, a void under the B.Cu run between them. The A* can't see its own path's first via, so
                    # close the cells round the pair and search again.
                    vs = [(j, i) for k, (li, j, i) in enumerate(path[1:], 1) if li != path[k - 1][0]]
                    bad = [(a, b_) for n_, a in enumerate(vs) for b_ in vs[n_ + 1:]
                           if 0 < math.hypot(a[0] - b_[0], a[1] - b_[1]) * RES < SPLIT_VIA_GAP]
                    if not bad:
                        break
                    if VBLOCK[0] is None:
                        VBLOCK[0] = np.zeros((NY, NX), bool)
                    for a, b_ in bad:
                        for (j, i) in (a, b_):
                            or_mask(VBLOCK[0], local_mask(disc_rings(i * RES + RES / 2, j * RES + RES / 2, 0.5)))
                    tries += 1
                    path = astar(M, net, use, uv, win, src, tgt, pads, partner)
                if tries and path and net in M.split:
                    vs = [(j, i) for k, (li, j, i) in enumerate(path[1:], 1) if li != path[k - 1][0]]
                    if any(0 < math.hypot(a[0] - b_[0], a[1] - b_[1]) * RES < SPLIT_VIA_GAP
                           for n_, a in enumerate(vs) for b_ in vs[n_ + 1:]):
                        path = None
                VBLOCK[0] = None
                if VERBOSE:
                    print("  %-16s %-4s margin %4.1f win %dx%d src %d exp %s %.1f s %s" % (
                        name, use, margin, win[1] - win[0], win[3] - win[2], len(src),
                        STATS[-1][1] if STATS else "-", time.time() - t0, "ok" if path else "no"), flush=True)
                if path:
                    break
            if path:
                break
        NOVIA[0] = False
        nk = (LAST_NARROW[0], NECK[0][0]) if (path and NECK[0] is not None) else (None, None)
        NECK[0] = None
        if path is None:
            fail += 1
            log.append("FAILED %s: island at %s" % (name, fmt_bbox(g)))
            print("    " + log[-1], flush=True)
            continue
        new = commit(M, net, use, uv, path, nk[0], nk[1])
        main += g + [it for it, _ in new]
        if use != cls0:
            NECKED.append((name, use, cls0))
        ok += 1
    return ok, fail


def _cell_ok(M, net, cls, li, j, i):
    """A cell is free for net's copper of class cls on layer li (the A*'s own tests, for one cell)."""
    if not (0 <= j < NY and 0 <= i < NX):
        return False
    o = M.occ[cls][li][j, i]
    if o not in (-1, net) or M.kt[li][j, i]:
        return False
    if M.eff[li][j, i] not in (0, net):
        return False
    if M.swk[li][j, i] and M.swk_net[li][j, i] != net:
        return False
    if net in M.powercls:
        hx = M.hzx[li][j, i]
        if hx != -1 and net not in M.hzx_sets[hx]:
            return False
    if RAILGAP and net in M.rg_avoid:                      # RAILGAP (no own-pad waiver here)
        k = rg_k(CLASSES[cls][0] / 2)
        if (M.rg[li][max(j - k, 0):j + k + 1, max(i - k, 0):i + k + 1] & M.rg_avoid[net]).any():
            return False
    return True


def double_vias(M, net, log):
    """MainBoardRouteSmall fixes (PACK_PROT, Wags 2026-12-30): every layer change of a net in
    route_width.VIA_GROUP_AMPS needs vias rated together for that current. For each group route_rules.width_rule
    finds short, add 1.2/0.6 vias beside it (1.4-2.8 mm off), each joined to the
    group's biggest via by a straight 1.0 mm track on F.Cu and on B.Cu, where every cell is free under the router's
    own rules. Returns (vias added, groups still short)."""
    import route_rules as RR
    name = M.nets[net]
    M.b.BuildConnectivity()
    RR.width_rule(M.b, {name})
    added, short_ = 0, []
    pads = own_pads(M, net)
    for _, vias, want, rated in list(RR.LAST_VIAS):
        a = max(vias, key=lambda v: v.GetBoundingBox().GetWidth())
        ax, ay = p.ToMM(a.GetPosition().x) - OX, p.ToMM(a.GetPosition().y) - OY
        ja, ia = int(ay / RES), int(ax / RES)
        placed = []
        r_need = math.ceil((want - rated) / VIA_AMPS["hvia"] - 1e-9)
        smd = [pd for (_, _, _, pd) in pads if pd.GetAttribute() == p.PAD_ATTRIB_SMD]
        for dist in (1.4, 1.7, 2.0, 2.4, 2.8):
            for k in range(24):
                if len(placed) >= r_need:
                    break
                ang = 2 * math.pi * k / 24
                x, y = ax + dist * math.cos(ang), ay + dist * math.sin(ang)
                j, i = int(y / RES), int(x / RES)
                if not (0 <= j < NY and 0 <= i < NX) or M.hole[j, i] or M.kv[j, i]:
                    continue
                if M.svia[j, i] not in (-1, net):
                    continue
                if any(math.hypot(x - px, y - py) < 1.4 for px, py in placed):
                    continue
                pos = mmv(*cell_xy(j, i))
                if any(pd.GetEffectiveShape(p.F_Cu if pd.IsOnLayer(p.F_Cu) else p.B_Cu).Collide(
                        pos, p.FromMM(CLASSES["hvia"][0] / 2 + 0.05)) for pd in smd):
                    continue                              # never a via in or touching an own SMD pad
                ok = all(_cell_ok(M, net, "hvia", li, j, i) for li in range(NL))
                n_ = int(max(abs(j - ja), abs(i - ia)) * 2) + 1
                js = np.rint(np.linspace(ja, j, n_)).astype(int)
                is_ = np.rint(np.linspace(ia, i, n_)).astype(int)
                ok = ok and all(_cell_ok(M, net, "p10", li, jj, ii) for li in range(NL) for jj, ii in zip(js, is_))
                if not ok:
                    continue
                commit(M, net, "p10", "hvia", [(0, ja, ia), (0, j, i), (1, j, i), (1, ja, ia)])
                placed.append((x, y))
                added += 1
        if len(placed) < r_need:
            short_.append("%s via group at (%.2f, %.2f): %.1f A rated, %.1f A needed; %d of %d extra 1.2/0.6 vias "
                          "placed" % (name, ax, ay, rated, want, len(placed), r_need))
        else:
            log.append("%s: %d 1.2/0.6 vias added beside (%.2f, %.2f)" % (name, len(placed), ax, ay))
    for s_ in short_:
        log.append("VIAS SHORT " + s_)
        print("    " + log[-1], flush=True)
    return added, short_


def fix_widths(M, net, log, rounds=2):
    """MainBoardRouteSmall fixes (checker on 03c9070, findings 4-5): after a floored net is routed, check it as
    route_rules.width_rule does, over the whole net. A join sized for its own two sides can later carry more, when a
    heavy island lands on a pad that hangs off it (TRK_5V, TRK_VIN in the first test). Each track below its need is
    widened in place if every cell under the wider track is free; else it, and every via group rated below its
    current, is taken out and the net routed again (sized by the whole net). Returns the WIDTH failures left."""
    import route_rules as RR
    name = M.nets[net]
    left = []
    for rnd in range(rounds + 1):
        M.b.BuildConnectivity()
        RR.width_rule(M.b, {name})
        bad = [(t, need) for n_, t, need in RR.LAST_BAD]
        vbad = [(vs, want, rated) for _, vs, want, rated in RR.LAST_VIAS]
        NO_NECK.update(RR.LAST_NECKPADS)
        left = ["%s %.2f mm < %.2f mm" % (name, p.ToMM(t.GetWidth()), need) for t, need in bad] + \
               ["%s vias %.1f A < %.1f A" % (name, rated, want) for _, want, rated in vbad]
        if not left or rnd == rounds:
            break
        fam = FAMILY["power"] if wclass(M.full[net]) in FAMILY["power"] else FAMILY["plain"]
        cut = 0
        removed = []
        for t, need in bad:
            cls = min([c for c in fam if CLASSES[c][0] >= need - 1e-6] or [fam[-1]], key=lambda c: CLASSES[c][0])
            li = LAYS.index(t.GetLayer()) if t.GetLayer() in LAYS else None
            if li is None:
                continue
            a = (p.ToMM(t.GetStart().y) - OY, p.ToMM(t.GetStart().x) - OX)
            c = (p.ToMM(t.GetEnd().y) - OY, p.ToMM(t.GetEnd().x) - OX)
            n_ = int(max(abs(c[0] - a[0]), abs(c[1] - a[1])) / RES * 2) + 2
            js = np.rint(np.linspace(a[0], c[0], n_) / RES - 0.5).astype(int)
            is_ = np.rint(np.linspace(a[1], c[1], n_) / RES - 0.5).astype(int)
            if all(_cell_ok(M, net, cls, li, j, i) for j, i in zip(js, is_)):
                t.SetWidth(p.FromMM(CLASSES[cls][0]))
                M.add_item(t, net)
                M.band_add(t, net)
            elif all(t is not r for r in removed):    # (a track can be listed twice: overlapping copies)
                M.b.Remove(t)
                removed.append(t)
                cut += 1
        for vs, want, rated in vbad:
            if name in W.VIA_GROUP_AMPS:
                continue                                  # double_vias adds beside them
            for v in vs:
                if all(v is not r for r in removed):
                    M.b.Remove(v)
                    removed.append(v)
                    cut += 1
        log.append("%s: width check round %d: %d tracks widened in place, %d tracks and vias taken out" % (
            name, rnd + 1, len(bad) - min(cut, len(bad)), cut))
        print("    " + log[-1], flush=True)
        if cut:
            M.b.BuildConnectivity()
            before = {t.m_Uuid.AsString() for t in M.b.GetTracks() if t.GetNetCode() == net}
            ok_, fail_ = route_net(M, net, log)
            if fail_:
                # MainBoardRouteSmall fixes 2: the re-route left an island open (3V3_BUCK at U202.3 in a --fixw run):
                # put back what this round took out, so a width fix never opens a net, and stop. (Going on to a
                # second round here also crashed on a stale track.)
                # MainBoardMerge5: and take out what the failed re-route added first. Before, it stayed beside the
                # put-back copper: 3V3 in the first Merge5 run kept ~430 extra items, overlapping copies of the old
                # route, and check_routing's WIDTH then failed on 3V3 (25 tracks, 3 via groups). The model still
                # marks the new copper's cells as taken, which only makes the rest of this run more careful.
                new_ = [t for t in M.b.GetTracks() if t.GetNetCode() == net and t.m_Uuid.AsString() not in before]
                for t in new_:
                    M.b.Remove(t)
                log.append("%s: width check round %d: the failed re-route's %d new items taken out" % (
                    name, rnd + 1, len(new_)))
                print("    " + log[-1], flush=True)
                for x in removed:
                    M.b.Add(x)
                    M.add_item(x, net)
                M.b.BuildConnectivity()
                RR.width_rule(M.b, {name})
                left = ["%s %.2f mm < %.2f mm" % (name, p.ToMM(t.GetWidth()), need) for n_, t, need in RR.LAST_BAD] + \
                       ["%s vias %.1f A < %.1f A" % (name, rated, want) for _, vs, want, rated in RR.LAST_VIAS]
                log.append("%s: width check round %d: re-route left %d islands open; the %d items put back" % (
                    name, rnd + 1, fail_, len(removed)))
                print("    " + log[-1], flush=True)
                break
            if name in W.VIA_GROUP_AMPS:
                double_vias(M, net, log)
    for s_ in left:
        log.append("WIDTH LEFT " + s_)
    return left


NECKED = []
DEFERRED = set()
NO_NECK = set()                   # (ref, pad) where a neck made a trunk too thin (fix_widths); no neck there again


def open_islands(M, net):
    """The islands of a net still to join (deferred socket stubs and plane-connected ones left out)."""
    gs = [g for g in islands_of(M, net)
          if FANOUT_RELEASED or not (n_pads(g) and all(is_socket_pad(it) for it in g))]
    if M.nets[net] in PLANE_NETS:
        gs = [g for g in gs if not on_plane(M, net, g)]
        return gs
    gs.sort(key=lambda g: -n_pads(g))
    return gs[1:] if len(gs) > 1 else []


def ripup(board, filler, rounds, rip, log):
    """Rip-up and retry (routing stage), in rounds. Each round: for every island still open, take out the whole
    paths this run drew for other nets that pass within `rip` mm of it (never R5's guarded nets, the one-layer
    nets, Power-class nets, the plane nets, the fan-out anchors or anything on the board before this run); rebuild
    the model once; route the open nets first, then the nets taken out. The round is kept only if the board's
    unconnected count went down; otherwise everything it did is undone and rip-up stops."""
    for rd in range(rounds):
        filler.Fill(board.Zones())
        board.BuildConnectivity()
        u0 = unconnected(board)
        M = Model(board)
        todo = []
        for net in sorted(M.nets, key=lambda n: (group(M.full[n]), M.nets[n])):
            if ONLY and M.nets[net] not in ONLY:
                continue
            for g in open_islands(M, net):
                todo.append((net, bbox_items(g)))
        if not todo:
            return
        boxes = [(net, p.BOX2I(mmv(x0 - rip, y0 - rip), p.VECTOR2L(p.FromMM(x1 - x0 + 2 * rip),
                                                                     p.FromMM(y1 - y0 + 2 * rip))))
                 for net, (x0, y0, x1, y1) in todo]
        keep_out = M.guarded | M.onelayer | M.powercls | {M.code[s] for s in PLANE_NETS if s in M.code}
        ripped = []
        for k, (net, items, on) in enumerate(COMMITTED):
            if not on or net in keep_out:
                continue
            hit = False
            for it in items:                  # (the fan-out anchors aren't paths, so they stay)
                bb = it.GetBoundingBox()
                if any(n2 != net and bb.Intersects(bx) for n2, bx in boxes):
                    hit = True
            if hit:
                ripped.append(k)
        open_nets = []
        for net, _ in todo:
            if net not in open_nets:
                open_nets.append(net)
        vnets = []
        for k in ripped:
            n2 = COMMITTED[k][0]
            if n2 not in open_nets and n2 not in vnets:
                vnets.append(n2)
            for it in COMMITTED[k][1]:
                board.Remove(it)
            COMMITTED[k][2] = False
        print("rip-up round %d: %d islands open on %d nets; took out %d paths of %d other nets" % (
            rd + 1, len(todo), len(open_nets), len(ripped), len(vnets)), flush=True)
        if not ripped:
            return
        mark = len(COMMITTED)
        board.BuildConnectivity()
        M = Model(board)
        t0 = time.time()
        for n in open_nets + sorted(vnets, key=lambda n: (group(M.full[n]), M.nets[n])):
            ok, fail = route_net(M, n, log)
            if ok or fail:
                board.BuildConnectivity()
        filler.Fill(board.Zones())
        board.BuildConnectivity()
        u1 = unconnected(board)
        print("rip-up round %d: unconnected %d -> %d, %.0f s" % (rd + 1, u0, u1, time.time() - t0), flush=True)
        if u1 < u0:
            continue
        for net, items, on in COMMITTED[mark:]:
            for it in items:
                board.Remove(it)
        del COMMITTED[mark:]
        for k in ripped:
            for it in COMMITTED[k][1]:
                board.Add(it)
            COMMITTED[k][2] = True
        filler.Fill(board.Zones())
        board.BuildConnectivity()
        print("rip-up round %d undone; unconnected %d" % (rd + 1, unconnected(board)), flush=True)
        return



# ------------------------------------------------------------------ MainBoardFinish4: rip up copper already on the board
RIPOLD_LOG = []                   # (net, open / ripped, kept?, why) of the last ripold run, for the report
RIPOLD_RIPPED = set()             # short names of the ripped nets whose new copper was kept
RIPOLD_CLR = 0.30                 # mm: re-added copper this close (edge to edge) to a kept unit's new copper undoes it
RIPOLD_MAX = 3                    # chains ripped per open island at most (--ripmax), the nearest first
RIPOLD_NEAR = 2.0                 # mm: a check failure this close to a unit's new copper undoes the unit
RIPOLD_SIG_W = 0.20               # mm: only signal copper is ripped: tracks up to this wide ...
RIPOLD_SIG_VIA = 0.50             # ... and vias up to this diameter
NORIP_FILE = os.path.join(HERE, "ripold_norip.txt")   # nets never ripped (copper drawn by hand), one per line


def _pt(v):
    return (int(round(p.ToMM(v.x) * 1000)), int(round(p.ToMM(v.y) * 1000)))


def old_chains(board, code, pads):
    """The net's copper on the board as chains: runs of tracks (and the vias inside them) between two nodes that are
    a pad, a via joining more or fewer than two tracks, a branch point or an open end. [(items, (x0, y0, x1, y1))]."""
    tr = [t for t in board.GetTracks() if t.GetNetCode() == code]
    vias = {_pt(v.GetPosition()): v for v in tr if v.Type() == p.PCB_VIA_T}
    adj = {}
    edges = []
    for t in tr:
        if t.Type() != p.PCB_TRACE_T:
            continue
        a, b = _pt(t.GetStart()), _pt(t.GetEnd())
        ka = a if a in vias else (a, t.GetLayer())
        kb = b if b in vias else (b, t.GetLayer())
        k = len(edges)
        edges.append((t, ka, kb))
        adj.setdefault(ka, []).append(k)
        adj.setdefault(kb, []).append(k)

    def terminal(node):
        if len(adj.get(node, [])) != 2:
            return True
        xy = node if node in vias else node[0]
        v = p.VECTOR2I(xy[0] * 1000, xy[1] * 1000)                 # um -> nm
        lays = [p.F_Cu, p.B_Cu] if node in vias else [node[1]]
        return any(pd.HitTest(v) and any(pd.IsOnLayer(L) for L in lays) for pd in pads)

    seen = set()
    chains = []
    for k0 in range(len(edges)):
        if k0 in seen:
            continue
        items, stack = [], [k0]
        seen.add(k0)
        while stack:
            k = stack.pop()
            t, ka, kb = edges[k]
            items.append(t)
            for nd in (ka, kb):
                if terminal(nd):
                    continue
                if nd in vias and vias[nd] not in items:
                    items.append(vias[nd])
                for k2 in adj[nd]:
                    if k2 not in seen:
                        seen.add(k2)
                        stack.append(k2)
        chains.append((items, bbox_items(items)))
    return chains


def _boxes_hit(a, b, m):
    return a[0] - m <= b[2] and b[0] - m <= a[2] and a[1] - m <= b[3] and b[1] - m <= a[3]


def _seg(it):
    """(x0, y0, x1, y1, half width, layers) in mm: a track, or a via as a zero-length segment on both layers."""
    if it.Type() == p.PCB_VIA_T:
        q = it.GetPosition()
        x, y = p.ToMM(q.x), p.ToMM(q.y)
        return x, y, x, y, p.ToMM(it.GetWidth()) / 2, (p.F_Cu, p.B_Cu)
    a, b = it.GetStart(), it.GetEnd()
    return p.ToMM(a.x), p.ToMM(a.y), p.ToMM(b.x), p.ToMM(b.y), p.ToMM(it.GetWidth()) / 2, (it.GetLayer(),)


def _pt_seg(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L2))
    return math.hypot(px - x0 - t * dx, py - y0 - t * dy)


def copper_gap(a, b):
    """Edge-to-edge distance in mm between two tracks or vias (inf when they share no layer)."""
    sa, sb = _seg(a), _seg(b)
    if not set(sa[5]) & set(sb[5]):
        return float("inf")
    x0, y0, x1, y1 = sa[:4]
    u0, v0, u1, v1 = sb[:4]
    d = min(_pt_seg(x0, y0, u0, v0, u1, v1), _pt_seg(x1, y1, u0, v0, u1, v1),
            _pt_seg(u0, v0, x0, y0, x1, y1), _pt_seg(u1, v1, x0, y0, x1, y1))
    def side(ax, ay, bx, by, cx, cy):
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    if side(x0, y0, x1, y1, u0, v0) * side(x0, y0, x1, y1, u1, v1) < 0 and \
            side(u0, v0, u1, v1, x0, y0) * side(u0, v0, u1, v1, x1, y1) < 0:
        d = 0.0                                     # they cross
    return d - sa[4] - sb[4]


def norip_nets():
    """The hand-drawn nets (ripold_norip.txt, '#' comments) and --norip=A,B."""
    out = set(OPT["norip"].split(",")) if "norip" in OPT else set()
    if os.path.exists(NORIP_FILE):
        out |= {l.split("#")[0].strip() for l in open(NORIP_FILE) if l.split("#")[0].strip()}
    return out


def ripold_keep_out(M):
    """Net codes ripold never rips: R5's guarded nets, the one-layer nets, Power-class nets, the plane nets, the
    switch nodes, every net with a width floor (route_width.has_floor) and the hand-drawn nets (norip_nets)."""
    hand = norip_nets()
    return M.guarded | M.onelayer | M.powercls | {M.code[s] for s in PLANE_NETS if s in M.code} | \
        {M.code[s] for s in SW_NETS if s in M.code} | \
        {c for c, s in M.nets.items() if W.has_floor(s) or s in hand}


def ripable(items, fz):
    """A chain ripold may take out: signal copper only (tracks up to RIPOLD_SIG_W, vias up to RIPOLD_SIG_VIA), and
    nothing by the fan-out zones (the socket stubs and anchors)."""
    for it in items:
        if it.Type() == p.PCB_VIA_T:
            if p.ToMM(it.GetWidth()) > RIPOLD_SIG_VIA + 1e-6:
                return False
        elif p.ToMM(it.GetWidth()) > RIPOLD_SIG_W + 1e-6:
            return False
        for q in ((it.GetStart(), it.GetEnd()) if it.Type() == p.PCB_TRACE_T else (it.GetPosition(),)):
            if zone_dist(p.ToMM(q.x) - OX, p.ToMM(q.y) - OY, fz) <= ANCHOR_REACH + 0.5:
                return False
    return True


def ripold_plan(board, M, rip):
    """(todo, units): the open islands of the --only nets (floored nets left out: ripold never routes or rips
    them) as (net, box), and the units: {"open": nets, "ripped": {net: [items]}}, where an island and the chains it
    rips, and islands that rip the same net, make one unit."""
    keep_out = ripold_keep_out(M)
    todo = []
    for net in sorted(M.nets, key=lambda n: order_key(M.full[n])):
        if ONLY and M.nets[net] not in ONLY:
            continue
        if W.has_floor(M.nets[net]) or M.nets[net] in PLANE_NETS:
            continue
        for g in open_islands(M, net):
            todo.append((net, bbox_items(g)))
    cand = set()
    for t in board.GetTracks():
        c = t.GetNetCode()
        if c <= 0 or c in keep_out or c in cand:
            continue
        bb = bbox_items([t])
        if any(c != n and _boxes_hit(bb, bx, rip) for n, bx in todo):
            cand.add(c)
    pads_of = {}
    for fp in board.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() in cand:
                pads_of.setdefault(pd.GetNetCode(), []).append(pd)
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    cap = int(OPT.get("ripmax", RIPOLD_MAX))
    chains = []                                     # (net, items, box) of the ripable chains near any island
    for c in sorted(cand, key=lambda c: M.nets[c]):
        for items, bb in old_chains(board, c, pads_of.get(c, [])):
            if any(n != c and _boxes_hit(bb, bx, rip) for n, bx in todo) and ripable(items, M.fz_real):
                chains.append((c, items, bb))

    def gap_box(bb, bx):
        return math.hypot(max(bx[0] - bb[2], bb[0] - bx[2], 0.0), max(bx[1] - bb[3], bb[1] - bx[3], 0.0))

    pick = {}                                       # chain index -> the islands it serves
    for ti, (n, bx) in enumerate(todo):
        near = []
        for k, ch in enumerate(chains):
            if ch[0] == n or not _boxes_hit(ch[2], bx, rip):
                continue
            d = min(gap_box(bbox_items([it]), bx) for it in ch[1])   # the chain's nearest piece, not its box
            if d <= rip:
                near.append((d, k))
        near.sort()
        for _, k in near[:cap]:
            pick.setdefault(k, []).append(n)
    rips = []
    for k in sorted(pick):
        c, items, _ = chains[k]
        rips.append((c, items))
        for n in pick[k]:
            parent[find(n)] = find(c)
    units = {}
    for c, items in rips:
        units.setdefault(find(c), {"open": set(), "ripped": {}, "new": []})["ripped"].setdefault(c, []).extend(items)
    for n, _ in todo:
        units.setdefault(find(n), {"open": set(), "ripped": {}, "new": []})["open"].add(n)
    units = [u for u in units.values() if u["ripped"] and u["open"]]
    for u in units:
        u["nets"] = u["open"] | set(u["ripped"])
    return todo, units


def ripold_verdict(n, is_open, is_ripped, cnt0, cnt, names):
    """(keep?, why) for one net of a ripold run: a ripped net may not end with more open islands than before (one
    that was joined and is left open fails here); an open net is kept only if it ends with fewer (its new copper is
    no use otherwise), ripped or not. [Changed after the first run: an open net that another island's plan also
    ripped was kept at no gain (BRAKE3_SNS, BRAKE4_SNS, DISP_MOSI 1 -> 1), and the BRAKEn_SNS vias it moved cut
    3V3 at U1601.21 off its pour.]"""
    if cnt[n] > cnt0[n]:
        return False, "worse: %d -> %d open islands" % (cnt0[n], cnt[n])
    if is_open and cnt[n] >= cnt0[n]:
        return False, "no better: %d -> %d open islands" % (cnt0[n], cnt[n])
    return True, "%d -> %d open islands" % (cnt0[n], cnt[n])


def _check_fails(board, tag):
    """check_routing.py's FAILS list on a saved copy of the board (next to it, so the .kicad_pro is the same).
    None if check_routing gave no FAILS line (it crashed, or the board didn't load): see _new_failures."""
    tmp = os.path.join(os.path.dirname(os.path.abspath(BOARD)), "ripold_%s.kicad_pcb" % tag)
    p.SaveBoard(tmp, board)
    try:
        return _check_fails_file(tmp)
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def _check_fails_file(path):
    """check_routing.py's FAILS list for a board file; None when there's no FAILS line."""
    import ast
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(HERE, "check_routing.py"), path] +
                       (["--fanout"] if FANOUT_RELEASED else []), capture_output=True, text=True)
    m = re.findall(r"^FAILS: (.*)$", r.stdout, re.M)
    if not m:
        return None
    return [] if m[-1].strip() == "none" else ast.literal_eval(m[-1])


def _new_failures(fails0, fails1, skip=()):
    """[(check, net or None)]: what check_routing fails on the board after and didn't before (a count check, if
    its number went up). MainBoardMerge5 (check of Finish4, should fix 1): no FAILS line (None) on either board is a
    failure itself, ("CHECK_ROUTING", None): a crashed check must never read as a pass."""
    if fails0 is None or fails1 is None:
        return [("CHECK_ROUTING", None)]
    f0, f1 = _fail_keys(fails0), _fail_keys(fails1)
    out = []
    for k, v in sorted(f1.items()):
        if k in skip:
            continue
        w = f0.get(k)
        if isinstance(v, int):
            if v > (w if isinstance(w, int) else 0):
                out.append((k, None))
        else:
            out += [(k, nn) for nn in sorted(v - (w if isinstance(w, set) else set()))]
    return out


def _fail_keys(fails):
    """{check: set of names or a count}: WIDTH / R4I / PUMPG / ONE ... by net; the count checks by their number."""
    out = {}
    for f in fails or []:
        k, _, rest = f.partition(":")
        rest = rest.strip()
        if re.match(r"^\d+$", rest):
            out[k] = int(rest)
        else:
            # a name may start with a digit (3V3, 3V3_PERIPH): the first run's 3V3 on JOINED was missed by ^[A-Z]
            out[k] = {x for x in re.split(r"[ ,]+", rest) if re.match(r"^[A-Z0-9][A-Z0-9_]*[A-Z_][A-Z0-9_]*$", x)}
    return out


def ripold(board, filler, rip, log):
    """MainBoardFinish4 (coordinator, cff772c; check of e9b5283): rip up copper that was on the board before this
    run. For every open island of the --only nets (not floored ones), take out the chains (old_chains) of other nets
    that pass within `rip` mm of it: signal copper only (ripable), never of the nets in ripold_keep_out (guarded,
    one-layer, Power-class, plane, switch-node, floored or hand-drawn nets), at most --ripmax chains an island, the
    nearest first. One model is built after the rip; the open nets route first (in --first order), then the
    ripped nets. Judged net by net, kept only if nothing gets worse:
    - ripold_verdict: a ripped net may not end with more open islands (one joined before and left open is undone);
      an open net is kept only if it ends with fewer;
    - every other net on the board: none ends with more open islands than before (a pour cut apart, say); the
      plane nets aren't counted here, so check_routing's JOINED list below covers them;
    - every check of check_routing.py: no failure that the board before didn't have (WIDTH, R4I, ONE, PUMPG, R2,
      R3, R5 ...), and no count check (FANOUT, PADLESS) higher; the nets whose new copper is near the net named
      are undone;
    - then the unconnected count must fall, or the whole run is undone.
    An undone net's new copper comes out and its old copper goes back; any kept net whose new copper that old
    copper would now touch (edge to edge, RIPOLD_CLR) is undone too. Repeated until nothing changes (8 rounds)."""
    filler.Fill(board.Zones())
    board.BuildConnectivity()
    u0 = unconnected(board)
    M = Model(board)
    names = dict(M.nets)
    todo, units = ripold_plan(board, M, rip)
    if not units:
        print("ripold: nothing to take out within %.1f mm of %d open islands" % (rip, len(todo)), flush=True)
        return
    every = [c for c in M.nets if M.nets[c] not in PLANE_NETS and not M.nets[c].startswith("unconnected")]
    all0 = {n: len(open_islands(M, n)) for n in every}
    fails0 = _check_fails(board, "before")
    if fails0 is None:
        print("RIPOLD NOT RUN: check_routing gave no FAILS line on the board before (it crashed?): nothing to judge "
              "against", flush=True)
        return
    print("ripold: checks before: %s" % sorted(_fail_keys(fails0)), flush=True)
    nrip = 0
    for u in units:
        for c, items in u["ripped"].items():
            for it in items:
                board.Remove(it)
                nrip += 1
    print("ripold: %d open islands on %d nets; %d units; took out %d items of %d other nets (within %.1f mm)" % (
        len(todo), len({n for n, _ in todo}), len(units), nrip, len({c for u in units for c in u["ripped"]}), rip),
        flush=True)
    filler.Fill(board.Zones())
    board.BuildConnectivity()
    M = Model(board)
    mark = len(COMMITTED)
    t0 = time.time()
    opens = {n for u in units for n in u["open"]}
    order = sorted(opens, key=lambda n: order_key(M.full[n])) + \
        sorted({c for u in units for c in u["ripped"]} - opens, key=lambda n: order_key(M.full[n]))
    for n in order:
        tn = time.time()
        ok, fail = route_net(M, n, log)
        if ok or fail:
            board.BuildConnectivity()
        if time.time() - tn > 5:
            print("    %-18s %d joined, %d failed, %.0f s (ripold)" % (M.nets[n], ok, fail, time.time() - tn), flush=True)
    print("ripold: routed %d nets, %.0f s" % (len(order), time.time() - t0), flush=True)
    # MainBoardFinish4: judged and undone net by net (a unit is too coarse: one net left worse would undo the rest)
    ripped_nets = {c for u in units for c in u["ripped"]}
    old = {c: items for u in units for c, items in u["ripped"].items()}
    new = {}
    for net, items, on in COMMITTED[mark:]:
        new.setdefault(net, []).extend(items)
    kept = {n: True for n in order}
    why = {}

    def undo(n, reason, bad):
        """Take n's new copper out and put its old copper back; any kept net whose new copper the old copper now
        touches goes on the bad list too."""
        if not kept.get(n):
            return
        for it in new.get(n, []):
            board.Remove(it)
        new[n] = []
        for it in old.get(n, []):
            board.Add(it)
        kept[n] = False
        why[n] = reason
        back = [(it, bbox_items([it])) for it in old.get(n, [])]
        if not back:
            return
        for m in order:
            if kept.get(m) and m != n and any(_boxes_hit(bbox_items([it]), bb, RIPOLD_CLR) and
                                              copper_gap(it, ob) < RIPOLD_CLR
                                              for it in new.get(m, []) for ob, bb in back):
                bad.append((m, "undone: its new copper meets %s's copper put back" % names[n]))

    def cascade(bad):
        while bad:
            n, r = bad.pop()
            undo(n, r, bad)

    def near_net(n, code):
        boxes = [bbox_items([it]) for it in M.b.GetTracks() if it.GetNetCode() == code]
        boxes += [bbox_items([pd]) for fp in M.b.GetFootprints() for pd in fp.Pads() if pd.GetNetCode() == code]
        for z in M.b.Zones():
            if z.GetNetCode() == code:
                bb = z.GetBoundingBox()
                boxes.append((p.ToMM(bb.GetX()) - OX, p.ToMM(bb.GetY()) - OY, p.ToMM(bb.GetRight()) - OX,
                              p.ToMM(bb.GetBottom()) - OY))
        return any(_boxes_hit(bbox_items([it]), bb, RIPOLD_NEAR) for it in new.get(n, []) for bb in boxes)

    stable = False
    for rd in range(8):
        filler.Fill(board.Zones())
        board.BuildConnectivity()
        cnt = {n: len(open_islands(M, n)) for n in every}
        bad = []
        for n in order:
            if kept[n]:
                ok, r = ripold_verdict(n, n in opens, n in ripped_nets, all0, cnt, names)
                why[n] = r
                if not ok:
                    bad.append((n, r))
        for c in every:                             # nets the run didn't touch: a pour cut apart, say
            if c not in kept and cnt[c] > all0[c]:
                hit = [n for n in order if kept[n] and near_net(n, c)] or [n for n in order if kept[n]]
                bad += [(n, "undone: %s ended worse nearby" % names[c]) for n in hit]
        if bad:
            cascade(bad)
            continue
        # ISLANDS is judged by net, above. JOINED stays in: the plane nets (3V3, GND, 3V3_PERIPH) aren't in the
        # per-net count above, and the first run left 3V3 at U1601.21 cut off from its In2 pour (MainBoardFinish4,
        # kept BRAKE3/4_SNS vias). A crashed check (no FAILS line) is a new failure that undoes every kept net.
        newf = _new_failures(fails0, _check_fails(board, "after%d" % rd), skip=("ISLANDS",))
        if not newf:
            stable = True
            break
        print("ripold: new check failures: %s" % newf, flush=True)
        for k, nn in newf:
            code = M.code.get(nn) if nn else None
            hit = ([n for n in order if kept[n] and (n == code or near_net(n, code))] if code is not None else []) or \
                [n for n in order if kept[n]]
            bad += [(n, "undone: new %s failure%s" % (k, (" on " + nn) if nn else "")) for n in hit]
        cascade(bad)
    filler.Fill(board.Zones())
    board.BuildConnectivity()
    u1 = unconnected(board)
    if not stable or u1 >= u0:
        cascade([(n, "undone: the run as a whole (%s)" % ("not stable" if not stable else
                                                           "unconnected %d -> %d" % (u0, u1)))
                 for n in order if kept[n]])
        filler.Fill(board.Zones())
        board.BuildConnectivity()
        print("RIPOLD UNDONE: %s; unconnected now %d" % ("not stable after 8 rounds" if not stable else
                                                         "unconnected didn't fall", unconnected(board)), flush=True)
    for n in order:
        RIPOLD_LOG.append((names[n], "open" if n in opens else "ripped", kept[n], why.get(n, "")))
        if kept[n] and n in ripped_nets:
            RIPOLD_RIPPED.add(names[n])
    nk = sum(1 for n in order if kept[n])
    print("ripold: %d of %d nets kept (%d open nets kept), unconnected %d -> %d, %.0f s" % (
        nk, len(order), sum(1 for n in opens if kept[n]), u0, unconnected(board), time.time() - t0), flush=True)
    for name, kind, k, r in RIPOLD_LOG:
        print("  ripold %-6s %-7s %-18s %s" % (kind, "kept" if k else "undone", name, r), flush=True)
    print("ripold ripped nets (kept units): %s" % ",".join(sorted(RIPOLD_RIPPED)), flush=True)


def place_anchors(M):
    """An anchor via just outside the fan-out zone for each socket net whose own pads are all farther than
    FANOUT_END from it. Placed once, before routing; skipped where the net already has a via that close."""
    zones = M.fz
    socket_pads = {}
    for fp in M.b.GetFootprints():
        if fp.GetReference() in FANOUT_SOCKETS:
            for q in fp.Pads():
                if q.GetNetCode() > 0 and M.nets[q.GetNetCode()] not in PLANE_NETS:
                    socket_pads.setdefault(q.GetNetCode(), []).append(q)
    placed, failed = [], []
    for net, sp in sorted(((n, q) for n, qs in socket_pads.items() for q in qs),
                          key=lambda nq: (M.nets[nq[0]], nq[1].GetNumber())):
        name = M.nets[net]
        if name.startswith("unconnected") or name in SKIP:
            continue
        px, py = p.ToMM(sp.GetPosition().x) - OX, p.ToMM(sp.GetPosition().y) - OY
        zones = [z for z in M.fz if z[0] == sp.GetParentFootprint().GetReference()]   # this pad's own socket
        others = [(p.ToMM(q.GetPosition().x) - OX, p.ToMM(q.GetPosition().y) - OY)
                  for fp in M.b.GetFootprints() if fp.GetReference() not in FANOUT_SOCKETS
                  for q in fp.Pads() if q.GetNetCode() == net]
        vias = [(p.ToMM(v.GetPosition().x) - OX, p.ToMM(v.GetPosition().y) - OY)
                for v in M.b.GetTracks() if v.Type() == p.PCB_VIA_T and v.GetNetCode() == net]
        if any(zone_dist(x, y, zones) <= FANOUT_END and math.hypot(x - px, y - py) <= FANOUT_NEAR
               for x, y in others) or \
                any(zone_dist(x, y, zones) <= ANCHOR_REACH and math.hypot(x - px, y - py) <= FANOUT_NEAR
                    for x, y in vias):
            continue
        vcls = via_class(M, net)
        r = CLASSES[vcls][0] / 2
        win = window(px, py, px, py, 8.0)
        j0, j1, i0, i1 = win
        sl = (slice(j0, j1), slice(i0, i1))
        ok = ~M.hole[sl] & ~M.kv[sl]
        for li in range(NL):
            ok &= M.occ[vcls][li][sl] == -1
            e = M.eff[li][sl]
            ok &= (e == 0) | (e == net)
            ok &= ~M.swk[li][sl]
            if net in M.aggr:
                ok &= ~M.gbandv[li][sl]
            if net in M.guarded:
                ok &= ~M.abandv[li][sl]
            if RAILGAP and net in M.rg_avoid:
                ok &= ~_rg_block(M, li, win, M.rg_avoid[net], rg_k(r))
            if net in M.highz:
                ok &= ~M.hv[li][sl]
        sv = M.svia[sl]
        ok &= (sv == -1) | (sv == net)
        if net in M.split:
            ok &= M.in2vok[sl]
        jj, ii = np.nonzero(ok)
        if len(jj) == 0:
            failed.append(name)
            continue
        ys = (jj + j0 + 0.5) * RES
        xs = (ii + i0 + 0.5) * RES
        dz = np.array([zone_dist(x, y, M.fz) for x, y in zip(xs, ys)])
        near = (dz >= r + M_) & (dz <= ANCHOR_REACH)
        if not near.any():
            failed.append(name)
            continue
        ox = np.array([o[0] for o in others] or [px])
        oy = np.array([o[1] for o in others] or [py])
        dother = np.min(np.hypot(xs[:, None] - ox[None, :], ys[:, None] - oy[None, :]), axis=1)
        cost = np.hypot(xs - px, ys - py) + 0.25 * dother + 2.0 * dz
        cost[~near] = np.inf
        k = int(np.argmin(cost))
        make_via(M, net, vcls, int(jj[k] + j0), int(ii[k] + i0))
        placed.append("%s (%.2f, %.2f)" % (name, xs[k], ys[k]))
    print("fan-out anchors: %d placed%s%s" % (len(placed), (": " + ", ".join(placed)) if placed else "",
                                             ("; NO ROOM: " + ", ".join(failed)) if failed else ""), flush=True)


# ------------------------------------------------------------------ debug picture
def png(M, path):
    img = np.full((NY, NX, 3), 255, np.uint8)
    img[(M.eff[0] != 0)] = (255, 215, 215)
    img[M.occ["sig"][0] != -1] = (200, 200, 200)
    img[M.swk[0]] = (240, 220, 120)
    for li, colr in ((1, (40, 90, 230)), (0, (220, 40, 40))):
        img[M.mine[li] > 0] = colr
    R.write_png(path, img[::2, ::2])


# ------------------------------------------------------------------ main
def unconnected(board):
    board.BuildConnectivity()
    return board.GetConnectivity().GetUnconnectedCount(True)


def main():
    t_all = time.time()
    board = p.LoadBoard(BOARD)
    filler = p.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    print("unconnected before: %d" % unconnected(board), flush=True)
    M = Model(board)
    print("fan-out zones (margin %.1f mm): %s" % (FANOUT_MARGIN, "; ".join(
        "%s x %.2f-%.2f y %.2f-%.2f" % (r, x0, x1, y0, y1) for r, x0, y0, x1, y1 in M.fz)), flush=True)
    if not ONLY or "anchors" in OPT:
        place_anchors(M)
        # refill before connectivity: with the old fill under them, KiCad joins the lone anchor vias to the In1 GND
        # pour and hands them its net
        filler.Fill(board.Zones())
        board.BuildConnectivity()
    log = []
    for ps in range(PASSES):
        board.BuildConnectivity()
        nets = sorted(M.nets, key=lambda n: order_key(M.full[n]))
        if ONLY:
            nets = [n for n in nets if M.nets[n] in ONLY]
        nets = [n for n in nets if M.nets[n] not in SKIP]
        tok = tfail = 0
        t0 = time.time()
        last_g = None
        gfail = []
        for n in nets + [None]:
            gname = order_key(M.full[n])[0] if n is not None else 99
            if gfail and gname > -0.5:
                # fix pass 2: R5's guarded nets get one retry on a fresh model before any aggressor routes. The model
                # marks a committed track's cells conservatively; read back from the board, the gaps round the
                # first guarded tracks are exact, and H7_HB finds its way round K1A_H7's end (scratch route).
                filler.Fill(board.Zones())
                M = Model(board)
                print("  guarded retry on a fresh model: %s" % ", ".join(M.nets[g] for g in gfail), flush=True)
                for g in gfail:
                    ok, fail = route_net(M, g, log)
                    print("    %-18s %d joined, %d failed (retry)" % (M.nets[g], ok, fail), flush=True)
                    tok += ok
                    tfail += fail
                    if ok or fail:
                        board.BuildConnectivity()
                gfail = []
            if n is None:
                break
            if gname != last_g:
                print("  group %s (%.0f s)" % (gname, time.time() - t0), flush=True)
                last_g = gname
            tn = time.time()
            ok, fail = route_net(M, n, log)
            if M.nets[n] in W.VIA_GROUP_AMPS and ok:
                nv_, sv_ = double_vias(M, n, log)
                print("    %-18s %d vias added beside its layer changes, %d groups still short" % (
                    M.nets[n], nv_, len(sv_)), flush=True)
            if W.has_floor(M.nets[n]) and ok and "nofixw" not in OPT:
                lw = fix_widths(M, n, log)
                if lw:
                    print("    %-18s %d WIDTH failures left: %s" % (M.nets[n], len(lw), "; ".join(lw[:3])), flush=True)
            if time.time() - tn > 5:
                print("    %-18s %d joined, %d failed, %.0f s" % (M.nets[n], ok, fail, time.time() - tn), flush=True)
            tok += ok
            tfail += fail
            if fail and n in M.guarded:
                gfail.append(n)
                tfail -= fail                             # counted again by the retry
            if ok or fail:
                board.BuildConnectivity()
        filler.Fill(board.Zones())
        u = unconnected(board)
        if "save_passes" in OPT:
            p.SaveBoard(BOARD + ".pass%d" % (ps + 1), board)
        print("pass %d: %d joined, %d failed, %.0f s; unconnected now %d" % (ps + 1, tok, tfail, time.time() - t0, u),
              flush=True)
        if u == 0 or tok == 0:
            break
        if ps + 1 < PASSES:
            M = Model(board)
    if "ripup" in OPT:
        ripup(board, filler, int(OPT["ripup"]), float(OPT.get("rip", "2.0")), log)
    if "ripold" in OPT and ONLY:
        ripold(board, filler, float(OPT["ripold"]), log)
    if "fixw" in OPT and ONLY:
        # MainBoardRouteSmall fixes 2: fix_widths on each --only net with a floor even when it had nothing to join
        # (copper routed before the width rules changed: the trunk, VCC-pin and loop floors of 3b6b0f9)
        M = Model(board)
        for n in sorted(M.nets, key=lambda n: order_key(M.full[n])):
            if M.nets[n] in ONLY and W.has_floor(M.nets[n]):
                lw = fix_widths(M, n, log)
                print("    %-18s fixw: %d WIDTH failures left%s" % (M.nets[n], len(lw), (": " + "; ".join(lw[:3])) if lw else ""),
                      flush=True)
                board.BuildConnectivity()
    print("vias added %d" % len(NEW_VIAS))
    real = sorted((d for d in DEFERRED if not d[0].startswith("unconnected-")), key=lambda d: d[1])
    print("deferred socket stubs (fan-out waits): %d: %s" % (len(real), ", ".join("%s %s" % d for d in real)))
    filler.Fill(board.Zones())
    print("unconnected after: %d" % unconnected(board))
    for line in log[-200:]:
        print(line)
    if NECKED:
        print("necked down (net, width class used, wanted): %s" % sorted(set(NECKED)))
    if PNG:
        png(M, os.path.join(PNG, "routed.png"))
    p.SaveBoard(BOARD, board)
    print("saved %s; tracks %d; %.0f s" % (BOARD, len([t for t in board.GetTracks() if t.Type() == p.PCB_TRACE_T]),
                                           time.time() - t_all))


if __name__ == "__main__":
    main()
