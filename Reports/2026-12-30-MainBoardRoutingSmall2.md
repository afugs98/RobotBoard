# Main board V1: routing fixes after the checker's review of 03c9070 (MainBoardRouteSmall 11–17, 2026-12-30)

*ElectricalTeam board builder. Not checked yet. It follows `2026-12-30-MainBoardRoutingSmall.md` (03c9070) and answers `Jobs/2026-12-RobotBoard/Reports/2026-12-30-CheckRouteSmall.md` (findings 1–13), Wags's test cases (a)–(c), the PACK_PROT settlement, and the Freerouting check's via item (`2026-12-30-CheckFreeroute.md`). Coordinates are board mm (KiCad = board + 50).*

**Routing is still not finished. Not for fab.** The board was re-routed from 089ce85's placement with the fixed width rules.

- **Widths are now right:** WIDTH finds 0 tracks and 0 via groups below their current on the 71 nets with a floor.
- **Vias are off the pads:** 0 vias in or touching an SMD pad. 03c9070 had 844 in and 207 touching. The 60 thermal-pad vias are allowed.
- **The cost is more stuck copper:** **210 stuck islands on 131 nets**, against 180 on 117 at 03c9070, plus the 61 Zio socket stubs that wait on purpose. DRC lists **271 unconnected**, against 241.
- **Five nets with a floor are still open:** GATE_12V (5 islands), USB_VBUS (2), 3V3_PERIPH (1), PERIPH_EN (1) and NUC_VIN's socket anchor (1).

- **Routed board:** `Hardware/V1/RobotBoardV1.kicad_pcb`, as of MainBoardRouteSmall 17 (81924ee).
- **Copper drawing:** `2026-12-30-MainBoardRoutingSmall2.svg`, next to this report: F.Cu, B.Cu and the outline, top view.
- **Exports:** `Hardware/V1/Exports/RobotBoardV1-MainBoardRouteSmall2-2026-12-30-{route.log, check_routing.txt, drc.rpt, erc.rpt, stuck.txt, stuck.tsv, stats.txt}` and `.net`.

## 1. Commits

| Commit | What |
|---|---|
| 172098e | MainBoardRouteSmall 10: "5V: J1 OPEN" moved to J2105's far side; README pointer. |
| 9bf1be8 | 11: width rules fixed: floors, classes, net graph, via groups; the FLOOR, CLASS and VIP checks; test_route_rules cases 13–23. |
| d753a1e | 12: the router sizes joins by the whole net, keeps vias off its own SMD pads, gives PACK_PROT paired 1.2/0.6 vias, and re-checks each floored net's widths after routing it (fix_widths). |
| 8b346a4 | 13: route_repair's current check and protected nets; test_r5's fixture. |
| bda8944 | 14: via cases for 5 A and 2 A nets (24–26), after the Freerouting check. |
| a8b80e9 | 15: the router sizes a join both ways round, as WIDTH cuts it. |
| bb23313 | 16: route_repair takes dangling stubs of any length (away from the sockets). |
| 81924ee | 17: the re-routed board and its exports. |
| (this commit) | 18: README, this report, and the Corrections section of the first report. |

## 2. The checker's findings, one by one

1. **Width classes and floors (findings 1–3 and 6).** Every switch node, fused feed and rail named in the brief now has a floor in `route_width.NET_AMPS` with its source:
   - BUCK_SW, TRK_SW, NVB_SW, AUX_SW: 2.5 A EST, with a 0.55 mm base.
   - TRK_FUSED 3 A, MOD_FUSED 1 A, SENS_FUSED 1.1 A.
   - 5V_AUX 2 A, NUC_VIN 0.45 A, 5V_DISP / 5V_EXP / 5V_RLY 0.5 A, EXP_3V3 0.6 A, TRK_3V3 0.6 A, GATE_12V 0.5 A EST.
   - CON2_HI / CON2_LO / CON2_CL 2 A, sized as if fitted. CON_CL 2 A, BRAKEn_CL 1 A.

   `wclass` tests the guarded class before high-Z, so K_BUF keeps R5's 0.2 mm and 0.6/0.3 vias (`hzg` / `hzgvia`). No floored, power, supply or plane net can be high-Z.

   Two new checks run in check_routing:
   - **FLOOR:** every net on an inductor, a fuse, a regulator power pin, a rated FET channel or a rated diode has a floor. 63 such nets, 0 missing.
   - **CLASS:** every net that carries current, every switch node, fused feed and rail, and every guarded net is off "sig" and off high-Z. 83 audited, 0 bad.
2. **The net graph (finding 4).** It's now an overlap graph, so T-joins and overlapping corners count as joined. On 03c9070's copper, TRK_5V (0.40 < 0.45 mm), TRK_VIN (0.55 < 0.63 mm) and the two TRK_5V 0.6/0.3 vias (1.83 and 1.82 A against 1.5 A) now fail. Cases 14, 15, 18 and 19 cover them.
3. **PACK_PROT (finding 5).** It feeds four fuses: F102, F1101, F1501 and F2001. On Wags's word, the basis is now real load plus one fault, about 4.3 A EST, in place of the fuse sum.
   - Floor 1.0 mm, wider where there's room.
   - Every layer change has vias rated together for at least 4.3 A.
   - Cases 16 and 17 fail below 1.0 mm or below the 4.3 A via rating.
4. **Re-route (findings 4–5, option 3).** Re-routed from 089ce85's placement.
   - **Whole-net sizing:** each join is sized by its island against every other pad of the net, joined yet or not.
   - **Both ways round (15):** also by the main island against the rest, as WIDTH cuts it.
   - **fix_widths:** after each floored net is routed, any track below its need is widened in place, or taken out and routed again. Under-rated via groups are taken out the same way.
5. **Via-in-pad (finding 9).** The A* router never places a via whose pad touches an SMD pad of its own net, and `double_vias` doesn't either. **Result: 0 in an SMD pad, 0 touching one.** The 60 allowed thermal-pad vias are on pad "", on the largest pad (at least 3× the median), or on a pad number shared by 4 or more pads.
6. **The rest (findings 10, 12, 13).**
   - route_repair's via and stub deletions skip R5's guarded and WSn_PWR nets. They're put back if the unconnected count changes or the net's WIDTH failures go up.
   - test_r5's fixture takes the test nets' real copper out in memory, so it works on a routed board: 12 of 12 on 03c9070, 089ce85 and this board.
   - The report text: see the Corrections section added to the first report.
   - **GATE_12V, EXP_3V3 and the USB pair:**
     - EXP_3V3 is joined, U2107.5 included.
     - USB_DP and USB_DM are joined. USB_VBUS's 0.4 mm track under J301's pin row had walled D+ in, so VBUS is now routed after the pair.
     - GATE_12V is not joined (section 5).

## 3. Vias rated for current (the Freerouting check's item)

The check had found BRAKE_PWR's 7 single 0.8/0.4 vias at 5 A, and 3V3 / 3V3_BUCK's 0.6/0.3 vias at 2 A, in d18acdb's copper. 9bf1be8's WIDTH already flags them on d18acdb.

Cases that must fail:
- 24: BRAKE_PWR's 7 vias.
- 25: the 8 3V3 / 3V3_BUCK vias and their tracks under 0.51 mm.
- 26: a made-up case on 03c9070's board, in memory. A 5 A BRAKE_PWR segment moves to B.Cu through one 0.8/0.4 via at each end, and both vias are flagged.

How the router picks a via for a join, by its current:
- Up to the via class's rating: the class's own via.
- 1.5 to 3 A: a 1.2/0.6 via.
- Over 3 A: no via, one layer.
- PACK_PROT is the exception: 1.2/0.6 vias, with more added beside each until they carry 4.3 A together.

On this board:

| Net | Current | Layer changes that carry it |
|---|---|---|
| BRAKE_PWR | 5 A | None. Its one 0.8/0.4 via is on a 0.01 A branch. 2.0 mm for 164.5 mm, 0.55 mm necks (12.6 mm) at 11 fine-pitch pads. |
| 3V3_BUCK | 2 A | 1.2/0.6 at (49.88, 21.38) and (74.72, 11.27), 3.0 A each. |
| 3V3 | 2 A | 1.2/0.6 at (56.67, 23.38) and (67.67, 23.38), 3.0 A each. 0.8/0.4 at (105.68, 73.42) and (150.07, 8.52), 2.0 A each against 2.00 A: **they pass at zero margin.** |
| TRK_5V | 1.83 A | 1.2/0.6 at (192.28, 110.47) and (186.47, 99.62). |
| CON_CL, CON2_CL | 2 A | 1.2/0.6, two each. |
| USB_VBUS | 0.5 A | 0.6/0.3, four. |

**What the via check doesn't catch.** A lone via that runs in parallel with other copper of its net (removing it alone splits nothing), with no other parallel via within 3 mm, isn't rated. The current is taken to share the other path. That is a loop, held like a track loop to the base floor, and it's not checked yet against the real current split.

## 4. PACK_PROT, its real numbers

- **Tracks:** 2.0 mm for 318.9 mm, 1.0 mm for 113.6 mm, and 1.7 mm of 0.4 mm. The 0.4 mm is two necks at U201.2 and U201.3, which are 0.5 mm-wide pins; NECK_STEPS allows 0.4 mm at a 0.5 mm pad. **Narrowest outside a neck: 1.00 mm against the 1.0 mm floor.**
- **Layer changes:** five, each two 1.2/0.6 vias, rated 6.0 A EST together against 4.3 A. They're at (89.62, 133.38), (149.68, 88.82), (66.53, 116.47), (162.72, 41.28) and (169.97, 115.88). The route changed, so 03c9070's single via at (163.47, 117.18) is gone.
- **0.8/0.4 vias:** 20.
  - 19 are 089ce85's pour stitching vias, in parallel with the pours.
  - 1 is at (146.57, 19.58), on a 0.03 A branch.
- **WIDTH:** passes. Test case 23 passes on this board.

## 5. What's stuck, and where

210 islands on 131 nets; `stuck.tsv` lists them all.
- **By router group:** 1: 4, 2: 57, 3: 28, 4: 121.
- **By sheet:** p15 63, p16 45, p18 43, p5 28, p4 25, p21 25, and the rest under 22.

Nets with a floor that aren't joined:

| Net | Island | Why, as far as I can tell |
|---|---|---|
| GATE_12V | U1001.1, D1001.1, C1001.1, C1002.1 (around 141–148, 73–78); R912.1 (41.9, 27.5) | Its source, R1004 / Q906, is at (15, 100), about 130 mm from U1001. Each island must reach it at 0.4 mm, and no path was found in two tries (the full route and the first `--only` run). The earlier full route (rs/full4, before these fixes) failed the same 5. Placement call for the lead: move the 12 V gate supply nearer U1001, or run a pour. |
| USB_VBUS | J301.A9/B4, U301.5 | The A4/B9 pair is joined. A9/B4 sits between the CC pin and the D+/D- fan-out. **VBUS reaches the port through one pin pair only.** |
| 3V3_PERIPH | U1605.3 | Failed in every run; not looked into. |
| PERIPH_EN | U501.4 | 0.05 A enable line, failed in the full route; not re-tried. |
| NUC_VIN | its J1503.15 anchor via (285.98, 77.83) | 70 mm from the buck at 0.4 mm; every try failed. The buck side is joined, with 0 WIDTH failures. |

PADLESS 4 and FANOUT 4 are the same four anchors: NUC_VIN, N_SPI3_MISO, N_UARTA_RX and N_UARTB_RX. At 03c9070 there were 2.

**Why the count went up (EST, not measured net by net).** Each via now needs a dog-bone beside its pad instead of sitting on it. Power copper is also wider: SW nodes at 0.55 mm, fused feeds and rails at 0.4 mm, PACK_PROT at up to 2.0 mm with paired vias. Both take room. 30 more connections failed in the full pass (216 against 186). The nets that lost most are signal nets in the dense p15, p16 and p18 areas, such as PS_G, EXP_PWM1, DISP_SCK and ESP_IO0.

## 6. Every power net's narrowest track against its floor

Taken from check_routing's WIDTH table. The columns:
- **Narrowest:** the narrowest track that is not a neck.
- **Needs there:** the floor for the current at that track's cut. It's 0.20 mm where that track only feeds a light pad, such as a divider or an LED.
- **Base:** the net's own floor.

Necks at fine-pitch pads are allowed; each is at least the NECK_STEPS width that fits the pad.

| Net | Narrowest (mm) | Needs there (mm) | Base (mm) | Current (A) | Necks |
|---|---|---|---|---|---|
| 3V3 | 0.20 | 0.20 | 0.40 | 2.0 | 7 necks at fine-pitch pads |
| 3V3_BUCK | 0.40 | 0.40 | 0.40 | 2.0 | 9 necks at fine-pitch pads |
| 3V3_MOTOR | 0.40 | 0.20 | 0.20 | 0.05 |  |
| 3V3_PERIPH | 0.20 | 0.20 | 0.40 | 1.0 |  |
| 5V_AUX | 0.20 | 0.20 | 0.40 | 2.0 |  |
| 5V_DISP | 0.40 | 0.40 | 0.40 | 0.5 |  |
| 5V_EXP | 0.40 | 0.40 | 0.40 | 0.5 |  |
| 5V_RLY | 0.40 | 0.40 | 0.40 | 0.5 |  |
| AUX_SW | 0.20 | 0.20 | 0.55 | 2.5 | 1 neck at fine-pitch pads |
| BRAKE1_CL | 0.20 | 0.20 | 0.20 | 1.0 |  |
| BRAKE1_LO | 1.00 | 0.20 | 0.20 | 1.0 |  |
| BRAKE2_CL | 0.20 | 0.20 | 0.20 | 1.0 |  |
| BRAKE2_LO | 1.00 | 0.20 | 0.20 | 1.0 |  |
| BRAKE3_CL | 0.20 | 0.20 | 0.20 | 1.0 |  |
| BRAKE3_LO | 1.00 | 0.20 | 0.20 | 1.0 |  |
| BRAKE4_CL | 0.20 | 0.20 | 0.20 | 1.0 |  |
| BRAKE4_LO | 1.00 | 0.20 | 0.20 | 1.0 |  |
| BRAKE_PWR | 0.55 | 0.20 | 0.20 | 5.0 | 11 necks at fine-pitch pads |
| BUCK_SW | 0.20 | 0.20 | 0.55 | 2.5 | 1 neck at fine-pitch pads |
| BUCK_VCC | 0.40 | 0.20 | 0.20 | 0.05 |  |
| CHAIN_K | 1.00 | 0.51 | 0.20 | 2.0 |  |
| CON2_CL | 0.55 | 0.51 | 0.20 | 2.0 |  |
| CON2_HI | 0.55 | 0.51 | 0.20 | 2.0 |  |
| CON2_LO | 0.55 | 0.51 | 0.20 | 2.0 |  |
| CON_CL | 0.55 | 0.51 | 0.20 | 2.0 |  |
| CON_LO | 1.00 | 0.51 | 0.20 | 2.0 |  |
| DIS_D | 1.00 | 0.20 | 0.20 | 0.1 |  |
| DIS_PTC | 1.00 | 0.20 | 0.20 | 0.1 |  |
| EXP_3V3 | 0.20 | 0.20 | 0.40 | 0.6 |  |
| GATE_12V | 0.40 | 0.40 | 0.40 | 0.5 |  |
| GND | 0.20 | 0.20 | 0.40 | 1.0 |  |
| MOD_3V3 | 0.40 | 0.40 | 0.40 | 0.3 |  |
| MOD_FUSED | 0.20 | 0.20 | 0.40 | 1.0 |  |
| MOD_VIN | 0.40 | 0.40 | 0.40 | 1.0 |  |
| MOTOR_BUS | 1.00 | 0.51 | 0.20 | 2.0 |  |
| MOTOR_BUS_IN | 1.00 | 0.51 | 0.20 | 2.0 |  |
| NUC_VIN | 0.40 | 0.40 | 0.40 | 0.45 |  |
| NVB_SW | 0.20 | 0.20 | 0.55 | 2.5 | 1 neck at fine-pitch pads |
| PACK_FUSED | pours and pads only | | | 15.0 | |
| PACK_IN | pours and pads only | | | 15.0 | |
| PACK_PROT | 1.00 | 1.00 | 1.00 | 4.3 | 2 necks at fine-pitch pads (U201.2, U201.3) |
| PERIPH_EN | 0.40 | 0.20 | 0.20 | 0.05 |  |
| PRE_IN | 1.00 | 0.51 | 0.20 | 2.0 |  |
| PRE_R | 1.00 | 0.51 | 0.20 | 2.0 |  |
| PRE_R2 | 1.00 | 0.51 | 0.20 | 2.0 |  |
| PRE_SW | 0.55 | 0.20 | 0.20 | 2.0 |  |
| PRE_TCO | 1.00 | 0.20 | 0.20 | 2.0 |  |
| PUMP_LO | pours and pads only | | | 10.0 | |
| PUMP_PWR | pours and pads only | | | 10.0 | |
| SAFETY_24V | 1.00 | 0.51 | 0.20 | 2.0 |  |
| SENS_FUSED | 0.20 | 0.20 | 0.40 | 1.1 |  |
| SENS_VIN | 0.20 | 0.20 | 0.40 | 1.1 |  |
| STOP_RET | 1.00 | 0.51 | 0.20 | 2.0 |  |
| SW_24V | 1.00 | 0.51 | 0.20 | 12.0 |  |
| SW_PRE | 1.00 | 0.20 | 0.20 | 12.0 |  |
| TRK_3V3 | 0.20 | 0.20 | 0.40 | 0.6 |  |
| TRK_5V | 0.40 | 0.40 | 0.40 | 2.0 |  |
| TRK_FUSED | 0.20 | 0.20 | 0.40 | 3.0 |  |
| TRK_SW | 0.20 | 0.20 | 0.55 | 2.5 | 1 neck at fine-pitch pads |
| TRK_VCC | 0.40 | 0.20 | 0.20 | 0.05 |  |
| TRK_VIN | 0.40 | 0.40 | 0.40 | 3.0 | 2 necks at fine-pitch pads |
| USB_3V3 | 0.40 | 0.40 | 0.40 | 0.6 | 1 neck at fine-pitch pads |
| USB_VBUS | 0.40 | 0.40 | 0.40 | 0.5 |  |
| WS1_LDO | 0.55 | 0.40 | 0.40 | 0.03 |  |
| WS1_PWR | 0.40 | 0.20 | 0.20 | 0.03 |  |
| WS2_LDO | 0.40 | 0.40 | 0.40 | 0.03 |  |
| WS2_PWR | 0.40 | 0.20 | 0.20 | 0.03 |  |
| WS3_LDO | 1.00 | 0.40 | 0.40 | 0.03 |  |
| WS3_PWR | 0.40 | 0.20 | 0.20 | 0.03 |  |
| WS4_LDO | 1.00 | 0.40 | 0.40 | 0.03 |  |
| WS4_PWR | 0.40 | 0.20 | 0.20 | 0.03 |  |

Where the narrowest track (0.20 mm) is under the base floor, WIDTH's cut puts only light pads on one side of it (route_width.pad_amps: a resistor, an LED, a small capacitor), so it needs only 0.20 mm. WIDTH cuts each segment and sizes it by the worst side, the model the checker read for 03c9070. **Which pad each of those legs feeds is not checked yet by hand.**

**Nets still on "sig"** (the audit list the brief asked for). The CLASS audit covers 83 nets. The low-current nets left on "sig" that touch a transistor, diode, relay, inductor, fuse or connector:
- K1_COIL_HI, K1_COIL_LO, K1_HOLD: about 21 mA.
- TFT_BL_OUT, DISP_BL: backlight, under 0.1 A EST.
- G12_IN: about 4.4 mA.
- PUMP_G, PUMP_GH, PUMP_GL: gate-drive peaks through 10 Ω. **No floor; for the lead.**
- IDL_G, BRAKE_G12.

## 7. Checks (all on this commit's board, zones refilled)

| Check | Result |
|---|---|
| check_routing | **Passes:** R2 0, R3 0, R4 and R4I (all four), R5 0, WSn_PWR 0, ONE 0, WIDTH 0, FLOOR 0 missing, CLASS 0, VIP 0. **Fails:** ISLANDS 210, PADLESS 4, FANOUT 4. |
| DRC (`--refill-zones --severity-all --schematic-parity`) | 0 parity, 0 clearance, 0 hole clearance, 0 track_dangling. 271 unconnected. 18 via_dangling: the fan-out anchors, by design. 19 lib_footprint_mismatch: deliberate, as before. |
| test_route_rules (d18acdb, 03c9070 refilled, this board) | 26 of 26 |
| test_r5 (this board) | 12 of 12 |
| check_netlist | 0 problems (1,002 parts, 572 nets) |
| test_pin_rules | 49 of 49 |
| ERC | 1: the U302 / U303 power-output tie, as before |
| check_placement | PASS (placement as 089ce85) |
| JLCPCB rules canary (RunTest-V3) | PASS |

**Vias:** 2,186 in all.
- 1,765 × 0.45/0.2 (route_stats prints 0.5/0.2; it rounds).
- 36 × 0.6/0.2, 256 × 0.6/0.3, 107 × 0.8/0.4, 22 × 1.2/0.6.

**Tracks:** F.Cu 10,001 mm, B.Cu 7,506 mm.

## 8. Reproduce

From `Hardware/V1`, on a copy, because the router saves the board in place. **Always keep the repo's `.kicad_pro` next to the board copy.** A board loaded without it gets KiCad's default netclasses, and the router reads the Power class patterns from it (section 9).

```sh
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
git show 089ce85:Hardware/V1/RobotBoardV1.kicad_pcb > <s>/RobotBoardV1.kicad_pcb; cp RobotBoardV1.kicad_pro <s>/
nice -n 20 $PY Scripts/route_board.py --board=<s>/RobotBoardV1.kicad_pcb --passes=1 --small        # 8,228 s here
$K pcb drc --format json --severity-all -o <s>/drc.json <s>/RobotBoardV1.kicad_pcb
$PY Scripts/route_repair.py <s>/RobotBoardV1.kicad_pcb <s>/drc.json
nice -n 20 $PY Scripts/route_board.py --board=<s>/RobotBoardV1.kicad_pcb --passes=1 --small \
  --only=NUC_VIN,GATE_12V,3V3_PERIPH,TRK_VCC,WS2_LDO,USB_DP,USB_DM,GND,PF_DIR_R,CON_AUX_RAW,PUMP_G
# then, one net at a time: NUC_VIN's 12 tracks under 0.40 mm taken out and NUC_VIN re-routed;
# USB_DM, USB_DP and USB_VBUS copper taken out, then --only=USB_DP, --only=USB_DM, --only=USB_VBUS;
# TRK_SW's copper taken out, then --only=TRK_VCC, --only=TRK_SW
# DRC json and route_repair again (one NUC_VIN segment), --only=NUC_VIN,
# then one NVB_FB via at (210.27, 101.53) moved 0.035 mm left (0.125 mm to NUC_VIN's new 0.4 mm track)
# DRC json and route_repair, repeated until it takes nothing
$PY Scripts/board_display_silk.py <s>/RobotBoardV1.kicad_pcb <s>/silk.kicad_pcb
# refill the zones (pcbnew ZONE_FILLER) with the project file beside the board, then copy the board only
```

The scratch scripts for the hand steps (taking a net's copper out, taking the tracks WIDTH flags out, moving one via) are in `scratchpad/rs/fin2/`. They're not in the repo. The `--only` runs after the full route used a8b80e9's router; the full route ran before that change. **A second run to prove the same board wasn't done.**

## 9. What went wrong on the way, and was redone

After the first `--only` run, a helper script of mine saved the board from a copy with no project file beside it. That wrote KiCad's default netclasses into the scratch project. The router's Power class patterns came up empty, and a DRC showed 499 clearance errors.

I threw away every board from that point and redid the NUC_VIN, USB and TRK_VCC / TRK_SW runs from the last good board, with the project file checked (MD5 the same before and after). This board's DRC, above, is from the repo's own project file. Nothing from the bad runs is in any commit.

## 10. ASSUMED and EST

- **EST:** every via rating (`route_width.via_amps`: 0.45/0.2 1.0 A, 0.6/0.3 1.5 A, 0.8/0.4 2.0 A, 1.2/0.6 3.0 A; 20 µm plating).
- **EST:** the SW-node 2.5 A, GATE_12V 0.5 A and PACK_PROT's 4.3 A basis.
- **ASSUMED** (unchanged): 3V3_PERIPH 1 A, MOD_3V3 0.3 A, GND 1 A per pad.
- **Not checked yet:** this whole report. The checker hasn't seen MainBoardRouteSmall 14–17.

## 11. Corrections, later on 2026-12-30 (after the checker's review of 81924ee, `Jobs/2026-12-RobotBoard/Reports/2026-12-30-CheckRouteSmall2.md`)

The text above stays as written. These lines correct it:

- **Section 8, the NVB_FB via:** after the 0.035 mm move it is **0.160 mm** edge to edge from NUC_VIN's track (the checker's measurement), not 0.125 mm.
- **Section 7, via counts:** **1,741 × 0.45/0.2 and 24 × 0.50/0.2** (not 1,765 × 0.45/0.2). The "36 × 0.6/0.2" are **12 × 0.60/0.2 and 24 × 0.63/0.2**, all thermal vias.
- **Sections 3 and 6, BRAKE_PWR:** drop "fine-pitch". Its 0.55 mm "necks" were not at fine-pitch pads. A 1.80 mm diode pad isn't fine pitch against a 1.82 mm need, and several of the 0.55 mm pieces were trunk segments carrying the full 5 A. The width check let them through (checker's finding 2), and it now fails them: test_route_rules case 28.
- **Section 5, more unjoined nets with a floor or on the safety path:**
  - **WS1_FB, WS2_FB, WS3_FB and WS4_FB** (TPS7A4001 feedback) and **BRAKE2_G (Q902.4) and BRAKE3_G (Q903.4)**. All six were joined on 03c9070 and lost here.
  - Cause, checked stage by stage: none of the six is joined on any board from the raw full route (`routed_raw`) to the final one. So route_repair's stub removal (bb23313) didn't take them out, and neither did the WS1_LDO 1.0 mm track as such.
  - For the FB nets: WSn_LDO, now sized by the whole net, put vias and B.Cu track at U200x's pins, where 03c9070's WSn_FB had escaped by a via north of pin 2.
  - For the brake gates: GND now has a floor at Q902/Q903's source pins, and its vias sit beside the pads rather than in them. A 0.4 mm GND track ran from pins 1–3 round pin 4 to three vias south of it, closing the gate pin in.
- **Section 5, NUC_VIN:** its load end, J1503.15, isn't connected. Its "0 WIDTH failures" covers the buck side only and says nothing about the load path.
- **Section 5, USB_VBUS:** U301.5 is part of USB_VBUS's open island, together with J301.A9/B4.
