#!/usr/bin/env python3
"""Bus-neck widths and rise (checker S5/S7), measured on the FILLED copper of the routed board.

Run with KiCad's bundled Python:  neck_widths.py <board.kicad_pcb> [out.txt]
For each path, every horizontal cut (0.05 mm apart) inside its window counts the net's filled copper per layer
(zone fills and the net's own pads). The narrowest cut is reported per layer and for the layers together, then:
  IPC-2221 (sect. 6.2 curve fit; design_calcs.rise_for): the rise of a LONG conductor of that cross-section;
  short-neck conduction: dT = J^2 rho L^2 / (8 k) above the copper at its ends (plane wall with uniform heat
    generation, e.g. Incropera sect. 3.5), with L the length over which the section stays within 1.5x its minimum;
  adiabatic bound: J^2 rho t / (rho_m c) for t = 2 s, no conduction at all.
All estimates. Copper 35 um per oz (EST), rho 1.72e-8 ohm m at 20 C, k 390 W/m K, 8960 kg/m^3, 385 J/kg K.
"""
import os
import sys

import numpy as np
import pcbnew as p

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_lib as R          # noqa: E402
import design_calcs as dc      # noqa: E402

RHO, K_CU, DEN, CP = 1.72e-8, 390.0, 8960.0, 385.0
LAYERS = ((p.F_Cu, "F", 2), (p.In1_Cu, "In1", 1), (p.In2_Cu, "In2", 1), (p.B_Cu, "B", 2))
# path: net, window (x0, x1), cut range (y0, y1), currents (continuous, peak)
PATHS = [("VBUS: BUS+ terminal up the column", "VBUS", (36.0, 62.0), (61.5, 84.5), (70, 120)),
         ("BUS-: BUS- terminal to the three shunts", "BUS_NEG", (47.0, 63.0), (79.0, 85.5), (70, 120))]


def net_mask(board, netshort, layer):
    m = np.zeros((R.NY, R.NX), bool)
    for z in board.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(layer) or z.GetNetname().split("/")[-1] != netshort:
            continue
        R.fill_rings(m, R.poly_rings(z.GetFilledPolysList(layer)))
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.IsOnLayer(layer) and pad.GetNetname().split("/")[-1] == netshort:
                R.fill_rings(m, R.poly_rings(R.shape_poly(pad, layer, 0)))
    return m


def main():
    board = p.LoadBoard(sys.argv[1])
    out = []
    pr = out.append
    pr("Bus necks (checker S5/S7), measured on the filled copper of %s" % os.path.basename(sys.argv[1]))
    pr("Method and constants: see the docstring of Scripts/neck_widths.py. All figures are estimates.")
    for title, net, (x0, x1), (y0, y1), (ic, ip) in PATHS:
        i0, i1 = int(x0 / R.RES), int(x1 / R.RES)
        j0, j1 = int(y0 / R.RES), int(y1 / R.RES)
        widths = {}
        for layer, nm, oz in LAYERS:
            m = net_mask(board, net, layer)
            widths[nm] = m[j0:j1, i0:i1].sum(axis=1) * R.RES
        area = sum(widths[nm] * oz * dc.CU_OZ_UM * 1e-3 for _, nm, oz in LAYERS)      # mm^2 per cut
        jmin = int(np.argmin(area))
        amin = area[jmin]
        ok = area <= 1.5 * amin
        # length of the contiguous run around the minimum within 1.5x
        a = b = jmin
        while a > 0 and ok[a - 1]:
            a -= 1
        while b < len(ok) - 1 and ok[b + 1]:
            b += 1
        length = (b - a + 1) * R.RES
        lay = [(nm, float(widths[nm][jmin]), oz) for _, nm, oz in LAYERS if widths[nm][jmin] > 0]
        pr("")
        pr("%s (net %s; cuts y %.1f-%.1f, x %.1f-%.1f)" % (title, net, y0, y1, x0, x1))
        pr("  narrowest cut at y %.2f: %s = %.2f mm^2 of copper" % (
            y0 + jmin * R.RES, ", ".join("%s %.1f mm (%d oz)" % t for t in lay), amin))
        pr("  per layer, narrowest anywhere in the range: %s" % ", ".join(
            "%s %.1f mm" % (nm, widths[nm].min()) for _, nm, _ in LAYERS if widths[nm].max() > 0))
        pr("  the section stays within 1.5x of that minimum for %.1f mm (y %.1f-%.1f)" % (
            length, y0 + a * R.RES, y0 + b * R.RES))
        for i in (ic, ip):
            jd = i / (amin * 1e-6)
            short = jd ** 2 * RHO * (length * 1e-3) ** 2 / (8 * K_CU)
            adia = jd ** 2 * RHO * 2.0 / (DEN * CP)
            pr("  %3d A: J %.0f A/mm^2 | IPC-2221 long conductor %.0f K | short neck %.1f K above its ends | "
               "adiabatic 2 s %.0f K" % (i, jd * 1e-6, dc.rise_for(i, lay), short, adia))
        tau = (length * 1e-3) ** 2 / (np.pi ** 2 * K_CU / (DEN * CP))
        pr("  neck time constant L^2/(pi^2 alpha) = %.2f s: a 2 s peak reaches the short-neck figure" % tau)
    txt = "\n".join(out)
    print(txt)
    if len(sys.argv) > 2:
        open(sys.argv[2], "w").write(txt + "\n")


if __name__ == "__main__":
    main()
