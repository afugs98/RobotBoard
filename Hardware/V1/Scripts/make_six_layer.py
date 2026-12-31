#!/usr/bin/env python3
"""MainBoardSixLayerTrial (2026-12-31, exploratory, not the base board): turn the four-layer board into six layers.

    make_six_layer.py <in.kicad_pcb> <out.kicad_pcb>      # KiCad's bundled Python

- Copper layers 4 -> 6. The two existing inner planes keep their nets and zones: In1 GND stays on In1.Cu; the
  In2 planes (3V3, 3V3_PERIPH, GND) move to In4.Cu. In2.Cu and In3.Cu are the two new signal layers, between them.
- The two keep-out rule areas that covered every copper layer (the ESP32 antenna keep-out on the board and the one
  inside the ESP32-WROOM-32E footprint) are extended to all six copper layers.
- Stackup: JLCPCB's standard six-layer JLC06161H-7628 (1.6 mm, 1 oz outer, 0.5 oz inner), read 2026-12-30 at
  https://jlcpcb.com/impedance (also in Tools/JlcpcbRules/sources/Impedance.txt, saved 2026-12-23):
  F.Cu 0.035 / 7628 prepreg 0.2104 / In1 0.0152 / core 0.4 / In2 0.0152 / 7628 prepreg 0.2028 / In3 0.0152 /
  core 0.4 / In4 0.0152 / 7628 prepreg 0.2104 / B.Cu 0.035. Dielectric constants kept as the four-layer board's
  (7628 prepreg 4.4, core 4.6): the page lists no Er per layer (ASSUMED).
Nothing else changes: no part, pad, track, via, net or rule.
"""
import re
import sys

import pcbnew as p

src, dst = sys.argv[1], sys.argv[2]
b = p.LoadBoard(src)
b.SetCopperLayerCount(6)
moved = ko = 0
all_cu = p.LSET.AllCuMask(6)
zones = list(b.Zones())
for fp in b.GetFootprints():
    zones += list(fp.Zones())
for z in zones:
    if z.GetIsRuleArea():
        ls = z.GetLayerSet()
        if ls.Contains(p.In1_Cu) and ls.Contains(p.In2_Cu) and ls.Contains(p.F_Cu) and ls.Contains(p.B_Cu):
            z.SetLayerSet(all_cu)
            ko += 1
        continue
    if z.IsOnLayer(p.In2_Cu):
        if z.GetLayerSet().CuStack().size() != 1:
            sys.exit("zone %s on several layers incl. In2: not handled" % z.GetNetname())
        z.SetLayer(p.In4_Cu)
        moved += 1
p.SaveBoard(dst, b)

STACK = """		(stackup
			(layer "F.SilkS"
				(type "Top Silk Screen")
			)
			(layer "F.Paste"
				(type "Top Solder Paste")
			)
			(layer "F.Mask"
				(type "Top Solder Mask")
				(thickness 0.01)
			)
			(layer "F.Cu"
				(type "copper")
				(thickness 0.035)
			)
			(layer "dielectric 1"
				(type "prepreg")
				(thickness 0.2104)
				(material "7628")
				(epsilon_r 4.4)
				(loss_tangent 0.02)
			)
			(layer "In1.Cu"
				(type "copper")
				(thickness 0.0152)
			)
			(layer "dielectric 2"
				(type "core")
				(thickness 0.4)
				(material "FR4")
				(epsilon_r 4.6)
				(loss_tangent 0.02)
			)
			(layer "In2.Cu"
				(type "copper")
				(thickness 0.0152)
			)
			(layer "dielectric 3"
				(type "prepreg")
				(thickness 0.2028)
				(material "7628")
				(epsilon_r 4.4)
				(loss_tangent 0.02)
			)
			(layer "In3.Cu"
				(type "copper")
				(thickness 0.0152)
			)
			(layer "dielectric 4"
				(type "core")
				(thickness 0.4)
				(material "FR4")
				(epsilon_r 4.6)
				(loss_tangent 0.02)
			)
			(layer "In4.Cu"
				(type "copper")
				(thickness 0.0152)
			)
			(layer "dielectric 5"
				(type "prepreg")
				(thickness 0.2104)
				(material "7628")
				(epsilon_r 4.4)
				(loss_tangent 0.02)
			)
			(layer "B.Cu"
				(type "copper")
				(thickness 0.035)
			)
			(layer "B.Mask"
				(type "Bottom Solder Mask")
				(thickness 0.01)
			)
			(layer "B.Paste"
				(type "Bottom Solder Paste")
			)
			(layer "B.SilkS"
				(type "Bottom Silk Screen")
			)
			(copper_finish "HAL lead-free")
			(dielectric_constraints no)
		)
"""
txt = open(dst).read()
a = txt.index("\t\t(stackup\n")
e = txt.index("\n\t\t)\n", txt.index("(dielectric_constraints", a)) + len("\n\t\t)\n")
txt = txt[:a] + STACK + txt[e:]
open(dst, "w").write(txt)
b2 = p.LoadBoard(dst)
print("copper layers %d; zones moved In2 -> In4: %d; keep-outs extended to 6 Cu: %d" % (
    b2.GetCopperLayerCount(), moved, ko))
