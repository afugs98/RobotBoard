# Main board V1: routing with the small geometry (MainBoardRouteSmall, 2026-12-30)

*ElectricalTeam board builder. Not checked yet.*

**Routing is not finished. Not for fab.** **180 stuck islands on 117 nets** remain, counted the corrected way (pad-less anchor vias included), plus the **61 Zio socket stubs** that wait on purpose. DRC lists **241 unconnected items**. For comparison, d18acdb (MainBoardRoute) had 247 stuck on 169 nets and 308 unconnected.

What is done:
- Every power and supply net with a current floor is joined: no stuck island in groups 0–1.
- R5's guarded nets and the WSn_PWR nets are one island each.
- DRC: **0 clearance, 0 starved thermals, 0 hole-to-hole, 0 parity**.

check_routing still fails four rules:

| Rule | Count | What it is |
|---|---|---|
| ISLANDS | 180 | The stuck islands above. |
| PADLESS | 2 | Two anchor vias not joined to their nets. |
| FANOUT | 2 | The same two anchors, so those stubs have no end point. |
| WIDTH | 14 | **PACK_PROT:** 14 segments at 1.0 mm where the cut current needs 1.39 mm (section 4). |

Real islands remain, so I stopped here as the brief says. **Freerouting was not started.**

- **Branch:** `MainBoardRouteSmall`. Worktree `/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardRouteSmall`, started from d18acdb.
- **Routed board:** `Hardware/V1/RobotBoardV1.kicad_pcb`, in the commit that adds this report. The placed, unrouted board with the display/SD change is at 089ce85.
- **Copper drawing:** `2026-12-30-MainBoardRoutingSmall.svg`, next to this report. It shows F.Cu and B.Cu with the outline, top view.
- **Coordinates** are board mm (KiCad = board + 50).

## 1. Commits on the branch

| Commit | What |
|---|---|
| 2167440 | Tool fixes and new checks: island count with pad-less anchors, width floors (`route_width.py`), check_routing ISLANDS / PADLESS / R4I / ONE / WIDTH, `route_repair.py` protects guarded nets, `test_route_rules.py` (12 cases, each new rule fails on d18acdb). |
| 2e2ad4f | Display/SD schematic change: J2105 1×9, SD header J2107, PC11 = SPI3_MISO, PG6 = SD CS, H7_BOOT0 → U504_P02_SPARE. The checker passed it with fixes and nothing blocking. |
| 96c15ac | `route_widen.py`; routing order GND 0.85 and USB_3V3 0.9; a small via for light plane stubs; `--nothermal`. |
| cd38d45 | Nets with no floor keep the old island order (fixed H7_HB at R1506.2); `--skip=NETS`. |
| d1448fe | Under `--small`, R5's guarded nets keep 0.2 mm tracks and 0.6/0.3 vias. Spoke keep-outs only on outer pours of nets with ≥ 1 A design current: the 30 mA wheel-LDO pours' keep-outs had closed H7_HB's only way past U2001. |
| 089ce85 | Display RST/DC off port E (DC = PF11, RST = PC7; the Owner via Wags); ESD D2125–D2127 moved to their headers; J1 warning; back-feed note; new netlist rules; R780 → R781 in the README. |
| (this commit) | The routed board; `route_repair.py` also handles a same-net via pair too close hole to hole, and dangling copper; this report; Exports; README. |

## 2. The checker's findings on d18acdb

| # | Finding | State |
|---|---|---|
| 1 | islands_of missed pad-less anchor vias | Done (2167440). The corrected count is used everywhere: 180 stuck now. |
| 2 | PACK_PROT feed to F1101 needs ≥ 1.0 mm | **Partly.** It's 1.0 mm now (d18acdb had 0.4 mm). My own floor rule wants 1.39 mm on 14 segments, so WIDTH fails (section 4). |
| 3 | Unjoined power pads | Done. U202.1 GND, U708.4 SW_24V, WS1–4_LDO, all three 3V3_MOTOR pads, MOD_3V3, F1501.1 PACK_PROT, U501.4 PERIPH_EN and J102.1 MOTOR_BUS_IN are all joined. None is in the stuck list. |
| 4 | R4 hole: LDO OUT and its PTC on one island | Done. R4I passes for all four (WS2/WS3 after the `--only` re-route). |
| 5 | route_repair must protect guarded nets | Done (2167440). test_route_rules cases 8–9. |
| 6 | Starved thermals (J1001.2 PUMP_LO, J2104.12/.15) | Done: DRC finds 0 starved thermals. |
| 7 | USB_3V3 0.2 mm neck; 2 vias on 3V3_BUCK | Done. USB_3V3's narrowest track is 0.40 mm. 3V3_BUCK has 3 vias round U202 (0.6 and 1.2 mm) and a 4th at (75.2, 10.8). |

## 3. Rules used (`--small`)

- **Signal nets:** 0.15 mm tracks and 0.45/0.2 mm vias.
- **R5's guarded nets:** keep 0.2 mm tracks and 0.6/0.3 vias, and keep the R5 band.
- **Power and supply nets:** never below their `route_width.py` floor. That's IPC-2221 external, 1 oz, 20 °C rise. The current at a cut is min(each side's pad currents, the net's design current). A track may neck to 0.2 mm within 1.0 mm of a fine-pitch pad of its own net.
- **Clearances:** unchanged.
- **Via current:** a connection carrying more than its via's current (pvia 2 A, via 1.5 A, small via 1 A, hvia 1.2/0.6 mm 3 A, all EST) is routed with no via.
- **JLC sizes,** against `Tools/JlcpcbRules/JLCPCB-2026-12-23-V3.kicad_dru`. `RobotBoardV1.kicad_dru` is that file with no rule changed.

| Item | On the board | JLC rule (V3) |
|---|---|---|
| Track widths | 0.15 (13,033 segments), 0.2 (614), 0.4 (1,881), 0.55 (68), 1.0 (760), 2.0 (219) mm | ≥ 0.10 mm |
| Small signal vias | 1,939 at 0.45/0.2 | 0.2 mm hole needs ≥ 0.45 mm, exactly on the line |
| Other vias | 219 at 0.6/0.3, 115 at 0.8/0.4, 6 at 1.2/0.6 | |
| Vias placed before routing | 24 at 0.5/0.2, 12 at 0.6/0.2, 24 at 0.63/0.2 | |
| Hole to hole | DRC 0 | 0.20 mm |
| Canary | PASS | `zsh Tools/JlcpcbRules/test/RunTest-V3.sh` |

## 4. Narrowest track per power net, against its minimum

From check_routing WIDTH (`Exports/…-check_routing.txt`).

- **Narrowest** is the narrowest segment of the net.
- **Need there** is what the current through that segment needs.
- **Base** is the net's floor away from light pads.

A net passes when every segment is at or above what it needs, so a 0.2 mm link to a light pad (a divider or sense pin) passes on a 12 A net.

| Net | Narrowest (mm) | Need there (mm) | Base (mm) | Design current (A) | Note |
|---|---|---|---|---|---|
| **PACK_PROT** | **1.00** | **1.39** | 0.20 | 15.0 (F101 15 A) | **14 segments below: FAIL** |
| 3V3 | 0.20 | 0.20 | 0.40 | 2.0 (LMR36520) | 7 necks at fine-pitch pads |
| 3V3_BUCK | 0.20 | 0.20 | 0.40 | 2.0 (LMR36520) | 8 necks |
| 3V3_MOTOR | 0.40 | 0.20 | 0.20 | 0.05 (LM2936) | |
| 3V3_PERIPH | 0.20 | 0.20 | 0.40 | 1.0 (TPS22917, ASSUMED) | |
| BRAKE1–4_LO | 1.00 | 0.20 | 0.20 | 1.0 each | |
| BRAKE_PWR | 0.20 | 0.20 | 0.20 | 5.0 (F901) | 2 necks; two 0.2 mm segments widened to 2.0 mm |
| BUCK_VCC | 0.40 | 0.20 | 0.20 | 0.05 | |
| CHAIN_K, CON_LO, SAFETY_24V, STOP_RET | 1.00 | 0.51 | 0.20 | 2.0 (F102) | |
| DIS_D, DIS_PTC | 1.00 | 0.20 | 0.20 | 0.1 (F702) | |
| GND | 0.40 | 0.40 | 0.40 | 1.0 per pad (ASSUMED) | 1 neck |
| MOD_3V3 | 0.40 | 0.20 | 0.40 | 0.3 (ASSUMED) | |
| MOD_VIN | 0.40 | 0.40 | 0.40 | 1.0 (F1501) | |
| MOTOR_BUS | 1.00 | 0.51 | 0.20 | 2.0 (F103) | |
| MOTOR_BUS_IN | 1.00 | 0.20 | 0.20 | 2.0 (F103) | |
| PERIPH_EN | 0.40 | 0.20 | 0.20 | 0.05 | |
| PRE_IN, PRE_R, PRE_R2 | 1.00 | 0.51 | 0.20 | 2.0 (F701) | |
| PRE_SW | 0.55 | 0.20 | 0.20 | 2.0 (F701) | |
| PRE_TCO | 1.00 | 0.20 | 0.20 | 2.0 (F701) | |
| SENS_VIN | 0.40 | 0.40 | 0.40 | 1.1 (F2001) | |
| SW_24V | 0.20 | 0.20 | 0.20 | 12.0 (budget) | its pours carry the current |
| SW_PRE | 1.00 | 0.20 | 0.20 | 12.0 (budget) | |
| TRK_5V | 0.40 | 0.40 | 0.40 | 2.0 (LMR36520) | |
| TRK_VCC | 0.20 | 0.20 | 0.20 | 0.05 | |
| TRK_VIN | 0.20 | 0.20 | 0.40 | 3.0 (F1101) | |
| USB_3V3 | 0.40 | 0.40 | 0.40 | 0.6 (AP2112) | 1 neck |
| USB_VBUS | 0.40 | 0.40 | 0.40 | 0.5 | |
| WS1_LDO | 0.55 | 0.40 | 0.40 | 0.03 | |
| WS2_LDO | 0.55 | 0.20 | 0.40 | 0.03 | |
| WS3_LDO, WS4_LDO | 1.00 | 0.40 | 0.40 | 0.03 | |
| WS1–4_PWR | 0.40 | 0.20 | 0.20 | 0.03 | |

**PACK_PROT, the one failure.**

*Where it is:*
- The feed from the pack side to the F1101 / F1501 / F2001 island is a 1.0 mm track.
- It runs on B.Cu from (44.0, 125.8) through (61.5, 117.7) to (163.5, 117.2), then on F.Cu to (170.1, 114.8).
- 1.0 mm is what the checker asked for: F1101's 3 A at IPC-2221.
- My cut rule adds the other fuses on that side (F1101 3 A, F1501 1 A, F2001 1.1 A). That gives 4.11 A (EST), which needs 1.39 mm.

*Why it happened:* the router sizes each join by the pads on each side at the moment it joins. F1501 and F2001 joined that island later, through this link, so the link was never resized.

*What I tried:*
- `route_widen.py` couldn't widen it in place.
- Re-routing it at 2.0 mm, and with a test 1.4 mm class, failed. A 100 mm, 4 A path with no via can't cross the routed board.
- So I put the 1.0 mm run back rather than leave PACK_PROT split.

*Options (Wags's call):*
1. Accept 1.0 mm. That's the checker's figure for F1101 alone. Ask whether F1501 and F2001 really add to it.
2. A B.Cu PACK_PROT pour along y ≈ 117.
3. Fix the router so it sizes a join by the whole net's cut. It needs a full re-route.

## 5. What's stuck, and where

From `route_stuck.py` (`Exports/RobotBoardV1-MainBoardRouteSmall-2026-12-30-stuck.tsv`, one line per island).

- **By group:** power and supplies 0; safety sheets 52; analog 30; the rest 98.
- **By sheet:** an island counts once for each sheet its net touches.

  | Sheet | Islands |
  |---|---|
  | p15 Nucleo and sockets | 54 |
  | p16 safety I²C | 42 |
  | p18 drive ports | 36 |
  | p5 I/O expanders | 31 |
  | p7 safety chain | 24 |
  | p17 driver enable | 21 |
  | p21 Nucleo power and I/O | 19 |
  | p4 ESP32 | 15 |
  | p9 brakes | 12 |
  | p12 | 10 |
  | p20 wheel speed | 8 |
  | p3 | 7 |
  | p10 | 7 |
  | p19 | 4 |
  | p11 | 2 |

- **Where** (50 × 40 mm cells):

  | Area (x, y) | Islands |
  |---|---|
  | 100–150, 120–160 | 32 (the safety I²C and expander block) |
  | 150–200, 120–160 | 17 |
  | 250–300, 40–80 | 15 |
  | 200–250, 40–80 | 13 |
  | 100–150, 80–120 | 13 |
  | 50–100, 120–160 | 10 |
  | 100–150, 40–80 | 10 |
  | 50–100, 0–40 | 10 |
  | 150–200, 40–80 | 8 |

  Same pattern as d18acdb, smaller: the dense blocks along the bottom and the strip between the Zio sockets and the display headers.

- **Nets with the most:** SAFE_SCL 6, K1_SENSE 5, GATE_12V 5, USB_DP 4, SCL 4. Then 3 each: TEMP_R_A, TEMP_F_A, REGEN_R_A, QST_G, PR_ATL, PF_AT_LIM_N, PERIPH_OK, MDDS_OE_N, ISR_L_A, EXP_3V3, CK_DIV. The other 101 nets have 1–2 each.
- **EXP_3V3** (the 100 mA expansion LDO output, no width floor) has 3 islands.
- **New display/SD lines:** DISP_DC (J2105.5 and D2122.1), DISP_BL, DISP_MOSI and SD_CS are stuck between the Nucleo-side 100R parts and J2105/J2107. DISP_RST is joined.
- **Two anchor vias not joined:** N_UARTB_RX at (277.82, 82.22) and N_I2C2_SDA at (232.07, 36.33). These are the PADLESS and FANOUT failures.

**Why it doesn't close:** the same capacity limit as d18acdb (report 2026-12-28, section 5). The smaller geometry joined 67 more islands. Two signal layers still don't carry this many connections through those blocks.

## 6. DRC

`kicad-cli pcb drc --refill-zones --severity-all --schematic-parity` (`Exports/…-drc.rpt`):

| Item | Count | What it is |
|---|---|---|
| unconnected_items | 241 | The stuck islands and the deferred stubs. |
| via_dangling | 19 | The 19 fan-out anchor vias (d18acdb had 17: N_TOUCH_INT is gone; N_SPI3_MISO, N_I2C2_SCL and N_I2C2_SDA are new). By design until the stubs are drawn. |
| lib_footprint_mismatch | 19 | Deliberate, unchanged since placement. |
| clearance, starved_thermal, hole_to_hole, shorts | 0 | |
| schematic parity | 0 | |

## 7. Other checks

| Check | Result |
|---|---|
| check_routing (R2, R3, R4, R4I, R5, WSn_PWR, ONE) | All 0 / pass. |
| check_routing (ISLANDS, PADLESS, FANOUT, WIDTH) | Fail, as above. |
| test_route_rules (on d18acdb) | 12 of 12 |
| test_r5 (on 089ce85's placed board) | 12 of 12 |
| check_netlist | 0 problems (1002 parts, 572 nets) |
| test_pin_rules | 47 of 47 |
| ERC | 1 (the known U302/U303 tie) |
| Canary | PASS |
| check_placement (089ce85's board) | PASS |
| Placement, routed board vs 089ce85 | Identical. |
| Placement vs 2e2ad4f | Only D2125, D2126, D2127, R2143 and R2144 moved (section 8). |

**Lengths and vias:**
- F.Cu 10,362 mm of track, B.Cu 7,649 mm; 2,339 vias.
- Guarded nets: K_BUF 423.5 mm (tree 401.6, 10 vias, allowed); H7_NRST 247.2 (220.4); H7_HB 221.2 (185.1); K1A_H7 164.0 (141.3). The short ones are at or under their trees.
- M_HB, M_K1_ALLOW and M_NRST are socket stubs only.

## 8. The display/SD change and the RST/DC move

**Deviations, both approved by Wags (via the lead):**
- **J1901 stays 1×8,** with the new order: 3V3_PERIPH, GND, CS, RST, DC, MOSI, SCK, BL.
  - A 1×9 courtyard (23.95 mm) doesn't fit the 23.29 mm between J1902 and J1101.
  - The checker notes two open mechanical points. Plugging the module straight on needs a female 1×8 socket in the BOM. The module's board may sit over J1902/J1101 (no module outline to check).
- **The SD header is J2107,** because J2106 is the relay connector. The lead's notes (`OwnerDecisions.md`, `Status.md`) still say J2106 and "J1901 1×9".

**RST/DC (Owner via Wags, 12:36):**
- DC = PF11 (CN9-11), RST = PC7 (CN7-11, D21).
- PE4 (CN9-16) and PE3 (CN9-22) are NC, with the note "port E is reserved for the M4 and the safety lines".
- Same 100R parts.
- New netlist rules: PF11/PC7 each with one 100R, PE3/PE4 NC, no display or SD net on any of the 17 port-E Zio contacts (UM2408 Rev 6), and J2107's full order. Six new test cases.

**J1 warning,** in design.py (J1901, J2105, sheets 19 and 21) and in the README:
- J2105 feeds 5 V, so an MSP2202-type module's J1 must be open.
- J1901 feeds 3.3 V, so J1 must be shorted.
- A module set up for one header must not go on the other.
- No power wiring changed. I see no reason to change it.

**Back-feed note:** the display module's own LDO (on 5V_DISP) feeds the Nucleo pins through its 10k pull-ups (R1–R3) and our 100R. That's PG6, PB2 and PC10 as well as CS and RST, ~0.3 mA each. The same R1 holds SD_CS high through a Nucleo reset, which mostly answers V2.2's "SD_CS has no pull-up" for this module.

**Positions (board mm):**

| Part | Before | After |
|---|---|---|
| J2105 | 2×7 IDC, pin 1 (204.225, 66.645) | 1×9, pin 1 (202.32, 64.105), rot 0 (2e2ad4f) |
| J2107 (new) | — | 1×5, pin 1 (207.40, 64.105) (2e2ad4f) |
| R2163 (new, 0R) | — | pin 1 (207.40, 84.425) (2e2ad4f) |
| D2128 | (212.295, 81.995) | removed (2e2ad4f) |
| R2143 (DC 100R) | (276.525, 54.775), rot 180 | (287.025, 59.875), rot 0: pad 1 level with CN9-11, as R2133 (089ce85) |
| R2144 (RST 100R) | (276.525, 47.275), rot 180 | (241.275, 91.875), rot 0: pad 1 level with CN7-11, as R2138 (089ce85) |
| D2125 (DISP_MISO) | (231.745, 40.295) | (212.295, 68.900), right of J2107 pin 3 (089ce85) |
| D2127 (SD_CS) | (216.495, 14.295) | (212.295, 63.300), right of J2107 pin 1 (089ce85) |
| D2126 (DISP_MISO_L) | (231.495, 36.295) | (202.300, 88.000), below J2105 pin 9 (089ce85) |

**From the checker's 2e2ad4f report:**

| # | Item | State |
|---|---|---|
| 1 | J1 note | Done. |
| 2 | ESD parts at the headers | Done. |
| 3 | RST/DC wording | Done, with the move itself. |
| 4 | "Plugs straight on" | Open, for the lead: a female socket in the BOM, and the module's outline. |
| 5 | Back-feed note | Done. |
| 6 | J_SD order check | Done. |
| 7 | The lead's own notes | For the lead. |

## 9. Reproduce

From `Hardware/V1`, on a copy (the router saves the board in place):

```sh
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
git show 089ce85:Hardware/V1/RobotBoardV1.kicad_pcb > <scratch>/RobotBoardV1.kicad_pcb; cp RobotBoardV1.kicad_pro <scratch>/
nice -n 20 $PY Scripts/route_board.py --board=<scratch>/RobotBoardV1.kicad_pcb --passes=1 --small     # 10,422 s here
$K pcb drc --format json --severity-error -o <scratch>/drc.json <scratch>/RobotBoardV1.kicad_pcb
$PY Scripts/route_repair.py <scratch>/RobotBoardV1.kicad_pcb <scratch>/drc.json                     # one same-net via pair
$PY Scripts/route_widen.py <scratch>/RobotBoardV1.kicad_pcb 3V3_BUCK,BRAKE_PWR,TRK_VIN                 # widened 5, cut 3
nice -n 20 $PY Scripts/route_board.py --board=<scratch>/RobotBoardV1.kicad_pcb --passes=1 --small \
  --only=3V3_BUCK,TRK_VIN,MOD_VIN,PERIPH_EN,WS2_LDO,WS3_LDO,NUC_VIN,N_I2C2_SDA,N_UARTB_RX,DISP_RST,DISP_DC,DISP_BL,N_DISP_RST,N_DISP_DC
$K pcb drc --format json --severity-all -o <scratch>/drc2.json <scratch>/RobotBoardV1.kicad_pcb
$PY Scripts/route_repair.py <scratch>/RobotBoardV1.kicad_pcb <scratch>/drc2.json                    # dangling via and stub
$PY Scripts/check_routing.py <scratch>/RobotBoardV1.kicad_pcb
```

Notes:
- PACK_PROT was left out of `route_widen` on purpose (section 4).
- The `--only` re-route ran with an extra 1.4 mm power class in the script. It was used by none of those nets and was taken out again. So the committed scripts should give the same board, EST: not proven with a second run.
- The full route's script copy is `Scripts` at 089ce85, the same as this commit's route_board.py.

## 10. ASSUMED and EST

- **EST:** via currents (section 3); PACK_PROT's 4.11 A cut current.
- **ASSUMED:** from route_width.py, 3V3_PERIPH 1 A, MOD_3V3 0.3 A and GND 1 A per pad.
- **Reproducibility:** no random choices in the router; not proven with a second run.
- **ASSUMED** (V2.2, unchanged): SPI3_MISO is AF6 on PC11.

## Corrections (added 2026-12-30, after the checker's review of 03c9070)

*Added after the fact; the text above is left as it was. The checker's report is `Jobs/2026-12-RobotBoard/Reports/2026-12-30-CheckRouteSmall.md` (finding 13). The fixes are on the branch from MainBoardRouteSmall 11 on, and in `2026-12-30-MainBoardRoutingSmall2.md`.*

- **Section 4, "F1101 3 A + F1501 1 A + F2001 1.1 A = 4.11 A": wrong.** The PACK_PROT run feeds four fuses: F102 (2 A), F1501 (1 A), F2001 (1.1 A) and F1101 (3 A). By the fuse sum that's 7.1 A from the pack to F102's T-join and 5.1 A after it, not 4.11 A. The 4.11 A that check_routing printed came from a WIDTH graph bug (T-joins split the net), which lost F1501 and F102. The basis is now real load plus one fault, about 4.3 A EST (lead with the checker, on Wags's word): a 1.0 mm floor, and vias rated 4.3 A together at every layer change. Section 10's "4.11 A cut current" is replaced by that.
- **Section 3 and the README, "signal nets only" and "R5's guarded nets stay 0.2 mm with 0.6/0.3 vias": not true on 03c9070.** The switch nodes (BUCK_SW, TRK_SW, NVB_SW, AUX_SW), the fused feeds (TRK_FUSED, MOD_FUSED, SENS_FUSED), several rails (5V_AUX, NUC_VIN, 5V_DISP, 5V_EXP, 5V_RLY, EXP_3V3, GATE_12V, CON2_HI/LO) and K_BUF went to 0.15 mm. They had no floor, or, for K_BUF, the high-Z class was tested before the guarded one.
- **"Every power and supply net with a current floor is joined":** true as worded, but EXP_3V3 and GATE_12V are supplies, had no floor, and were stuck.
- **Section 5, "EXP_3V3 (the 100 mA expansion LDO output)":** it's a 600 mA AP2112 with a 100 mA budget.
- **stats.txt, "0.5/0.2 mm: 1963":** that rounds 1,939 0.45/0.2 mm vias in with 24 0.5/0.2 mm ones.
- **Sections 8 and the open points (item 4, "a female socket in the BOM"):** closed. J1901 is cable-only, with a male 1×8 pin header (662099f).
- **Not in this report, found later (the Freerouting check, `2026-12-30-CheckFreeroute.md`):** in d18acdb's copper, which this branch started from, BRAKE_PWR changed layer through 7 single 0.8/0.4 vias, each carrying 5 A against its 2.0 A (EST). 3V3 and 3V3_BUCK had 0.6/0.3 vias at 2 A against 1.5 A, and tracks under 0.51 mm. No check before 9bf1be8 rated vias, so none of them was flagged. test_route_rules cases 24–26 now cover them. The re-routed board has no layer change on BRAKE_PWR's 5 A path (`2026-12-30-MainBoardRoutingSmall2.md`, section 3).
