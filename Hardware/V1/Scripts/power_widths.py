#!/usr/bin/env python3
"""MainBoardFreeroute (2026-12-30): the narrowest track of every Power, supply and plane net against its minimum.

    power_widths.py <board.kicad_pcb>          (KiCad's bundled Python; reads only)

The minimum is the IPC-2221 external-layer width for the net's design current at a 20 C rise in 1 oz copper (the
fuse that feeds the tracks, or the design current in design_calcs.py), never above the class width. Where the net's
current goes through a pour and its tracks only reach small loads (SW_24V: the LM74700's sense pin U708.4 and a 100k
sense resistor), the minimum is that branch's, and the line says so. Exit 1 if any net is below its minimum.
"""
import collections
import os
import sys

BOARD = sys.argv[1]
sys.argv = [sys.argv[0], "--board=" + BOARD]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbnew as p          # noqa: E402
import route_board as RB    # noqa: E402


def ipc_w(amps):
    """IPC-2221 external conductor, 1 oz (1.378 mil), 20 C rise: width in mm."""
    area = (amps / (0.048 * 20 ** 0.44)) ** (1 / 0.725)          # mil^2
    return area / 1.378 * 0.0254


# net: (design current A, source). Tracks only; the pours carry the main currents (design_calcs.py "copper width").
CURRENT = {
    "PACK_PROT": (3.0, "largest track-fed fuse F1101 3 A (F102 2 A, F701 2 A, F1501 1 A, F2001 1.1 A PTC; the 15 A "
                       "path is the pour)"),
    "MOTOR_BUS_IN": (2.0, "F103 2 A"), "MOTOR_BUS": (2.0, "F103 2 A"),
    "SAFETY_24V": (2.0, "F102 2 A"), "PRE_IN": (2.0, "F701 2 A"), "PRE_R": (2.0, "F701 2 A"),
    "PRE_R2": (2.0, "F701 2 A"), "PRE_SW": (2.0, "F701 2 A"), "PRE_TCO": (2.0, "F701 2 A"),
    "BRAKE_PWR": (5.0, "F901 5 A"),
    "SW_24V": (0.01, "tracks reach only U708.4 (LM74700 sense) and the 100k sense divider; the 12 A path is the pour"),
    "WS1_LDO": (0.09, "PTC F2002 trip 90 mA"), "WS2_LDO": (0.09, "PTC F2003 trip 90 mA"),
    "WS3_LDO": (0.09, "PTC F2004 trip 90 mA"), "WS4_LDO": (0.09, "PTC F2005 trip 90 mA"),
    "USB_3V3": (0.6, "AP2112K-3.3 U302, 600 mA rating"), "3V3_BUCK": (2.8, "LMR36520 current limit 2.8 A max"),
    "3V3": (2.8, "fed by the 3V3_BUCK (2.8 A limit) through U202"), "MOD_3V3": (1.0, "F1501 1 A upstream"),
    "SENS_VIN": (1.0, "F_SENS 1 A"), "MOD_VIN": (1.0, "F_MOD 1 A"),
}
b = p.LoadBoard(BOARD)
segs = collections.defaultdict(list)
for t in b.GetTracks():
    if t.Type() == p.PCB_TRACE_T:
        segs[t.GetNetname()].append(t)
bad = 0
print("%-14s %-5s %6s %9s %9s %10s  %s" % ("net", "class", "class", "narrowest", "minimum", "below cls", "minimum from"))
for full, ts in sorted(segs.items(), key=lambda kv: RB.short(kv[0])):
    c = RB.wclass(full)
    s = RB.short(full)
    if c in ("sig", "hz") and s not in CURRENT:
        continue
    cw = RB.CLASSES[c][0]
    nar = min(p.ToMM(t.GetWidth()) for t in ts)
    below = sum(p.ToMM(t.GetLength()) for t in ts if p.ToMM(t.GetWidth()) < cw - 1e-6)
    if s in CURRENT:
        a, why = CURRENT[s]
        mn = min(max(0.15, ipc_w(a)), cw)
        why = "%.2f A: %s" % (a, why)
    else:
        mn, why = cw, "no lower design current on file: the class width"
    flag = "" if nar >= mn - 1e-6 else "  BELOW"
    bad += bool(flag)
    print("%-14s %-5s %6.2f %9.2f %9.2f %8.1fmm  %s%s" % (s, c, cw, nar, mn, below, why, flag))
print("nets below their minimum: %d" % bad)
sys.exit(1 if bad else 0)
