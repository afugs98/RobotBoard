# Main board V1: the checker's fixes on 4082091 (MainBoardRouteSmall 19–22, 2026-12-30/31)

*ElectricalTeam board builder. Not checked yet. Answers the checker's verdict on 4082091 ("OK with fixes, as an unfinished snapshot"), items A–E, and the RouteAB checker's side find on 3V3_PERIPH and PF_DIR_R. Coordinates are board mm (KiCad = board + 50).*

**Routing is still not finished. Not for fab.**

- **Every check hole the checker found is closed.** Each has a test case that fails on 81924ee's real copper, as it must (section 2). **[Corrected in section 10: not so. The new unit cut lent a 1.0 mm joint the width of 2.0 mm copper it touched, so A2 wasn't closed, and cases 29–32 are plants in memory, not copper that was on 81924ee.]**
- **Widths:** WIDTH finds 0 tracks and 0 via groups below their current on the 77 nets with a floor, under the stricter rules.
- **Joins:** 169 stuck islands on 113 nets, against 210 on 131 at 81924ee. DRC lists 230 unconnected, against 271. **[Section 10: the unrouted length fell only 6 % (9,152 → 8,569 mm); see its length table before reading progress from the island count.]**
- **Joined now:** WS1–4_FB, BRAKE2_G, BRAKE3_G, GATE_12V, USB_VBUS (both islands), 3V3_PERIPH, PERIPH_EN, TRK_VCC, WS2_LDO, CHG_INH_N, K1_Q4, CON_AUX_RAW, ONB_OK, PS_G, SW_ON_K and PF_DIR_R. **[Section 10: TRK_VCC, WS2_LDO and PF_DIR_R weren't open on 81924ee. This round's own moves opened TRK_VCC and WS2_LDO, and PF_DIR_R's opening came from the RouteAB branch.]**
- **Still open on the power and safety list:** NUC_VIN's socket anchor, PUMP_ON, and 21 safety-path nets (section 6). 14 of them were open on 03c9070 too. **[Corrected in section 10: 32 nets in all. 9 were joined on 03c9070 and 23 were already open there.]**
- **One DRC error is left:** R1001 and R1002 sit 0.105 mm (courtyard to courtyard) from Q1001, a TDSON, and the DRU's SON rule wants 0.50 mm. There's no room to fix it in place (section 4). **[Corrected in section 10: DRC gives 0.205 mm. Fixed in MainBoardRouteSmall 23 by moving U1001 and D1001.]**

- **Routed board:** `Hardware/V1/RobotBoardV1.kicad_pcb`, as of MainBoardRouteSmall 22. **[Since MainBoardRouteSmall 23 it's cff772c's board.]**
- **Copper drawing:** `2026-12-31-MainBoardRoutingSmall3.svg`, next to this report: F.Cu, B.Cu and the outline, top view.
- **Exports:** `Hardware/V1/Exports/RobotBoardV1-MainBoardRouteSmall3-2026-12-31-{check_routing.txt, drc.rpt, erc.rpt, stuck.txt, stuck.tsv, stats.txt}` and `.net` (the schematic as of 5970907). **[For MainBoardRouteSmall 23: `RobotBoardV1-MainBoardRouteSmall4-2026-12-31-*`, with every test log.]**

## 1. Commits

| Commit | What |
|---|---|
| 3b6b0f9 | 19: the width rules (A1–A6: SW pin current, necks judged by the touched pad, whole-unit cuts and the loop floor, via-only cuts, the wider FLOOR, VIP cells). Also the B model fixes, the JOINED and PUMPG checks, and test_route_rules cases 27–32. |
| 5970907 | 20: weld detection ~5.2 s worst case (EST) to BUS_GOOD_FAST's 11.6 V, with the coasting caveat (README and design.py; schematic rebuilt, ERC, netlist). Also corrections section 11 of the last report, and the README test command. |
| 0359ad9 | 21: router: WSn_FB and BRAKEn_G go before GND, and switch nodes stay on one layer (NOVIA). Also board_route_move.py, and the hand-step scripts in Scripts/hand. |
| f854033 | 22: router `--fixw`, and fix_widths puts copper back when its re-route fails. Hand scripts: localrip.sh, rip.py `--thin`, sw_pour.py `--box` (and its argument fix), run_fixes2.sh. The silk text move. |
| eddf104 | 22: the routed board and its exports. |
| (this commit) | 22: this report, its copper drawing, and the README section. |

## 2. A: the check holes, each with a case that fails on real copper

The fixes are in `Scripts/route_width.py` and `Scripts/route_rules.py`. Each has a test_route_rules case on 81924ee's own copper that must fail, and does. **[Corrected in section 10: 27 and 28 are 81924ee's copper, but 29–32 are plants in memory. Case 29 failed on the loop floor either way; it's rebuilt as a 3V3 plant in section 10.]**

| Item | The fix | Case: what it catches on 81924ee |
|---|---|---|
| A1 SW pin current | A switch-node pin's cut carries the full inductor current, not a share. | 27: TRK_SW's vias at (190.38, 102.78) and (191.38, 106.78), rated 1.5 A against 2.5 A. |
| A2 necks | Judged by the pad the neck touches. Fine pitch means the pad is clearly narrower than the need (NECK_FINE 0.85). No neck is allowed on a trunk segment. | 28: BRAKE_PWR at 0.55 mm against 1.82 mm, at (30.2, 37.0)-(30.2, 35.9), a trunk segment. |
| A3 overlapping copies | Same-layer copies lying on top of each other are cut together, and a loop has its own floor (loop_floor). | 29: P7b, two 0.20 mm copies at (32.3, 68.4)-(45.5, 61.8), 14.7 mm long. |
| A4 via-only cuts | The minimum via cut is found over the whole net, with no 3 mm limit. | 30: PACK_PROT, a 0.45 + 0.45 pair at (149.68, 88.82), 4.9 mm apart: 2.0 A against 4.3 A. |
| A5 FLOOR | Now also covers the Power class, relay contacts (G5V-2 pins 1 and 16), power connector pins, VCC and ON pins, and GND. | 31: catches CHAIN_K, STOP_RET, CON2_HI, MOD_3V3, BUCK_VCC, TRK_VCC, PERIPH_EN and GND. |
| A6 VIP | Every covered cell is checked, and a non-thermal hit wins. | 32: one via touching by a diagonal cell, and one thermal via with a neighbor. |

Two older cases changed with the model fixes:
- **Case 24** now expects eight failing 0.8/0.4 vias (a new pair at (17.42, 15.72)).
- **Case 25** expects 6, because U401 and R781 are no longer failures.

## 3. B: model fixes

- **Light now:** R1004; Q906 (its drain feeds 4.7k, so at most 2.6 mA); R781.
- **U401:** 0.5 A.
- **PUMP_G, PUMP_GH, PUMP_GL:** in NET_AMPS at 1.0 A, BASE 0.4 mm. A new check, PUMPG, holds each to at most 15 mm and one via. On this board: 6.3 mm, 7.3 mm and 1.4 mm, no vias.
- **GATE_12V:** BASE stays 0.4 mm, so the local loop is 0.4 mm. Its feed is 0.2 mm because the pads it touches are light.

## 4. C: placement moves

`Scripts/board_route_move.py`. check_placement PASS. Only these ten parts differ from 81924ee (positions and heights.json).

| Part | Old (anchor, rotation) | New |
|---|---|---|
| U1001 | (146.00, 73.59) 90° | (39.75, 64.59) −90° |
| C1001 | (142.90, 79.09) −90° | (43.35, 66.64) −90° |
| C1002 | (148.78, 77.03) 0° | (43.23, 63.28) 0° |
| D1001 | (141.79, 72.80) 90° | (46.99, 66.05) 90° |
| R1001 | (146.03, 77.78) −90° | (34.78, 63.88) −90° |
| R1002 | (149.78, 74.78) 0° | (36.63, 63.88) −90° |
| L1101 | (191.79, 113.80) 0° | (192.39, 109.24) 0° |
| R1101 | (188.28, 107.78) 90° | (187.68, 107.78) 90° |
| R1102 | (191.78, 105.78) 0° | (187.68, 111.03) 90° |
| C1104 | (191.78, 103.78) 0° | (192.38, 103.78) 0° |

**Open, a placement call: R1001 and R1002 against Q1001 (DRC: 2 courtyards_overlap errors).**
- Their courtyards are 0.105 mm from Q1001's. Q1001 is a TDSON, so the DRU's QFN/DFN/SON rule wants 0.50 mm. **[Corrected: DRC gives 0.205 mm; 0.105 was my bounding-box reading. Moved in section 10.]**
- Moved 0.40 mm down, they overlap F901's courtyard (its top is at y 65.50). That was tried and put back.
- The 3.25 mm between Q1001 and F901 can't hold a vertical 0603 pair with that gap.
- **Options:**
  - Turn R1001 sideways and move R1003 0.2 mm left, which is very tight.
  - Move U1001 right to make room.
  - Or put R1001/R1002 right of U1001, within PUMPG's 15 mm.
- check_placement doesn't test the DRU's courtyard rules, so it passes.

**Two more costs of the moves:**
- **PUMP_ON**, the ESP32's pump enable (U401.8 and R405.1 at about (150, 16)), now runs about 110 mm to U1001.6 instead of about 57 mm. It isn't joined (section 6).
- **Silk:** L1101 now sits where "3V3: J1 SHORTED" was. The text moved right of J1901's lower end, to (200.75, 112.75) (`board_display_silk.py`).

## 5. D: routing

### The regressions (WS1–4_FB, BRAKE2_G, BRAKE3_G): cause

Checked stage by stage: none of the six is joined on any board from the raw full route (`routed_raw`) to the final one. So route_repair's stub removal (bb23313) didn't take them out, and neither did the WS1_LDO 1.0 mm track as such.

- **The FB nets:** WSn_LDO, now sized by the whole net, put vias and B.Cu track at U200x's pins. WS1_FB is also boxed in by H7_HB (guarded, F.Cu only) and by U2001's thermal pad.
- **The brake gates:** GND's new floor at Q902/Q903's source pins, with its vias off the pads, made a 0.4 mm GND track loop round pin 4.
- **The fix:** the router now routes WSn_FB and BRAKEn_G before GND (group 0.8), and WS1_FB has a hand stub. All six are joined.

### BRAKE_PWR's trunk

- **Narrowest:** 2.00 mm. There are no necks on the trunk, and WIDTH passes it. **[Corrected in section 10: not true. Three 1.00 × 1.03 mm B.Cu joints out of J902.1, J903.1 and J904.1 were trunk necks, and WIDTH's unit merge hid them. They're now 1.90–2.00 mm.]**
- **The cost:** GATE_12V's straight 0.2 mm F.Cu feed to R912.1 (x 42.12, y 28–46) went down to B.Cu under BRAKE_PWR's way, through two 0.6/0.3 vias, before BRAKE_PWR would join again.

### The switch nodes

- **On one layer:** TRK_SW, BUCK_SW, NVB_SW and AUX_SW are on F.Cu only, with no vias (router NOVIA).
- **Pours:** each pin-to-inductor link is a small F.Cu pour (`hand/sw_pour.py`, 0.70 mm wide, priority 20). WIDTH counts the tracks inside it as the pour's. **[Corrected in section 10: WIDTH now cuts the pour with its tracks and judges the pour's narrowest section. These fills measure 0.70 mm.]**
- **Moves:** L1101 moved under U1101, so TRK_SW is short.

### Steps

All the steps are in `Scripts/hand/run_fixes2.sh`, in order, from 81924ee's board with the moves. The counts are the router's ("unconnected before / after"); DRC's on the final board agrees, 230.

1. **r1:**
   - Taken out: the moved parts' nets, copper under the new courtyards, BRAKE_PWR (re-sized) and the lost nets.
   - Routed again in group order, with hand steps for PUMP_GH (7.3 mm on F.Cu, no vias) and a WS1_FB stub.
   - 336 → 262 unconnected (the router's own count, from r1.log, as for every step here).
2. **r2:**
   - TRK_VCC by hand: TRK_SW, on one layer, now runs between U1101.6 and C1104, so VCC goes under it on B.Cu.
   - GATE_12V's B.Cu dip; BRAKE_PWR whole again; WS2_LDO before WS2_FB.
   - TFT_MOSI, after TFT_BL_OUT was taken out and routed again.
   - 270 → 257 (r2 starts at 270, after the rip-outs for these steps).
3. **r3:** the safety-chain and power nets in one `--only` run: 257 → 248.
4. **Local rip-up** (`hand/localrip.sh`, new):
   - For one open island: take out other nets' thin copper within 1 mm, route the open net, then the nets taken out.
   - It keeps the result only if the unconnected count went down.
   - Joined 3V3_PERIPH and both USB_VBUS islands: 248 → 242.
   - At 4–5 minutes an island it would have taken 3 hours for the whole list, so it was stopped there.
5. **Hand joins inside each net's local cluster**, then one more run:
   - The router only joins an island to the rest of its net, so three bare pads of one net side by side stay apart when the long leg fails.
   - The hand joins were PS_G, ONB_SNS and MDD_N. Then one `--only --ripup=2` run: 242 → 235.
6. **r4:** the other nets joined on 03c9070 (signals): 235 → 231.
7. **A wide local rip-up**, which also takes out floored copper except the trunks and planes, on five safety nets that were joined on 03c9070. SW_ON_K joined: 231 → 230.
8. **finish:** DRC and route_repair, the switch-node pours, and WIDTH fixes on copper from before the new rules:
   - `--fixw` on 3V3, 3V3_BUCK, AUX_VCC, K1_HOLD, NVB_VCC and TRK_VIN.
   - A 0.2 mm leg for U202.3, where that re-route failed.
   - A small 3V3 pour at U202's 0.5 mm-pitch output pins (`sw_pour --box`), where a 0.51 mm track can't reach.
   - The silk move, then a refill.
   - The `--fixw` run went 230 → 231 (U202.3); the hand leg brought it back to 230.

### The RouteAB checker's side find

- **3V3_PERIPH at U1605.3: confirmed, and it's the router's model, not the cleanup.**
  - **What happened:**
    - The router put U1605.3's via at (149.43, 134.18), 0.65 mm from a DAC_SDA via and 0.64 mm from a GND via in the same row.
    - Their In2 clearances leave no room for 3V3_PERIPH's fill, so the via sits in a pocket the fill never reaches. Filling routed_raw shows the fill no closer than 0.5 mm.
    - DRC flags the via via_dangling, and route_repair takes it out as joining nothing, which is true.
  - **The cause:** the router counts a via inside a plane's outline as joined to the plane.
  - **On this board:** the local rip-up joined it. The thin copper round it came out and was routed again.
  - **Not fixed in the router:** it should test that the fill can reach a plane via. Until then ISLANDS and JOINED catch it.
- **PF_DIR_R at R1809.2: a different cause.** Its B.Cu track from the via at (147.93, 138.22) to (146.12, 140.18) broke clearance to a DIR_L via, so route_repair took the track out as a clearance error. That's route_repair doing its job. The re-route joined PF_DIR_R another way; it's joined on this board.

### Router and script fixes found on the way

- **fix_widths:**
  - When its re-route failed, it left the net open: 3V3_BUCK at U202.3 in the `--fixw` run. A second round then crashed on a stale track.
  - It now puts back what the round took out and stops.
  - Tested on the step-7 board with `--fixw --only=3V3_BUCK,3V3`: it put back 6 items and stopped, with unconnected unchanged (section 7).
- **sw_pour.py:**
  - It ignored its net and option arguments: the import of route_width reset sys.argv first. So far that only ever gave the default four nets.
  - Replacing an existing pour broke the board's track list; it now deletes the old zone instead.
- **A DRC in a scratch folder misses the `.kicad_dru` rules,** the courtyard and JLC rules among them. The DRCs that count here ran in `Hardware/V1`.
- **Netclasses:** a board saved by a script that loaded a copy with no project file beside it again wrote empty netclasses into the scratch project. Caught by checking the patterns (25) after every save. The project file was put back, and the step was done again. The repo's `.kicad_pro` is unchanged.

## 6. Nets still open

**Power and safety, open now** (from `stuck.tsv`; "03c" means it was open on 03c9070 too):

| Net | Open island(s) | Why, where known |
|---|---|---|
| NUC_VIN | the J1503 anchor via at (285.98, 77.83) | ~70 mm power run from L2101/C2105 (x ~218) to the socket anchor. J1503.15 waits as a socket stub. |
| PUMP_ON | U1001.6 | ~110 mm since U1001 moved by Q1001. It must cross the PACK_PROT and BRAKE_PWR strip and In2's GND/3V3 split at x 63.6 (B.Cu can't cross it, by R2). A hand exit to (52.0, 61.5) didn't help the router, and its B.Cu leg crossed a GND via, so it came out. |
| SW_DRV2 | Q712.3 | Joined on 03c9070. |
| TRIP_CLR_N | U1721.4 | Joined on 03c9070. |
| HOLD_IN | R1704.1 | Joined on 03c9070. MOD_VIN's floored track and its via wall off U1702.4 from R1704.1 on both layers. |
| NF_OK | U1715.4 | Joined on 03c9070. |
| BRAKE4_SNS | R922.2 | Joined on 03c9070. The 100k at the brake output is ~120 mm from U1601. |
| BRAKE1_SNS, BRAKE2_SNS, BRAKE3_SNS | R916.2, R918.2, R920.2 | 03c. As BRAKE4_SNS. |
| SAFE_SCL | R1539.2, U1603.14, U1602.14, R1543.2, U1601.22, U501.14 | 03c. Almost unrouted. |
| SAFE_SDA | U1601.23 | 03c |
| PRE_G | R720.1 | 03c |
| QST_G | D701.2, Q702.1, R707.1 | 03c. A GND blob and a diagonal wall off the local cluster. |
| BRAKE_RELEASE | U1601.7 | 03c |
| START_RAW | R703.1 | 03c |
| START_RAW2, START_SUP2 | J402.2, J402.1 | 03c |
| SW24_BUF | U903.3, J905.1 | 03c |
| TRIP_A | R733.2 | 03c |
| SHORT_OK | U904.1 | 03c |
| ONB_SNS | R1550.1 | 03c. The local pair is joined; the far pad isn't. |
| MDD | U1722.4 | 03c |
| MDD_N | U1722.2, U1601.9 | 03c. Two of its five islands are joined. |
| PR_NFAULT_N | U1714.1 | 03c |

**JOINED** fails on 28 nets that were joined on 03c9070 and aren't now. JOINED_EXCEPT is left empty on purpose, so the check keeps failing until they're joined:
- **Power and safety:** BRAKE4_SNS, HOLD_IN, NF_OK, NUC_VIN, PUMP_ON, SW_DRV2 and TRIP_CLR_N.
- **Signals:** CHG_OK_BUF, DISP_SCK, ESP33, EXP3_P15, EXP3_P17, EXP_ENC2_A, EXP_PWM1, GPS_TX_O, H7_PWM_L, ISF_L_A, ISR_R_A, MB_DIV, N_SPI3_MISO, N_UARTA_RX, PR_DIR_L, PR_DIR_R, RBR_E, TFT_SCK, TFT_SCK_E, WS4_B and WS4_E.

**What I'd do next:** a full re-route from 89ce85-style placement with this router, or Freerouting on this copper. **[Corrected in section 10: weigh this against the six-layer trial's result. On Wags's word, a full four-layer re-route followed, on branch MainBoardReroute4.]** The local tools here have reached their limit: each island costs 4–5 minutes, and most of what's left is long runs through the power strip and over In2's splits.

## 7. Checks (on this commit's board, zones refilled, run in Hardware/V1)

| Check | Result |
|---|---|
| check_routing | **Passes:** R2 0, R3 0, R4 and R4I (all four), R5 0, WSn_PWR 0, ONE 0, WIDTH 0 (77 nets with a floor), FLOOR 0 missing (74), CLASS 0 (89), VIP 0, PUMPG. **Fails:** ISLANDS 169 on 113 nets, PADLESS 4, FANOUT 4 (the anchors, as before), JOINED 28. |
| DRC (`--refill-zones --severity-all --schematic-parity`) | 0 parity, 0 clearance, 0 shorts, 0 track_dangling. 230 unconnected. **2 courtyards_overlap errors** (R1001 and R1002 against Q1001, section 4). 18 via_dangling: the fan-out anchors, by design. 19 lib_footprint_mismatch: deliberate, as before. |
| test_route_rules (d18acdb, 03c9070 refilled, this board, 81924ee filled) | 32 of 32 |
| test_r5 (this board) | 12 of 12 |
| check_netlist | 0 problems (1,002 parts, 572 nets) |
| test_pin_rules | 49 of 49 |
| ERC | 1: the U302 / U303 power-output tie, as before |
| check_placement | PASS |
| JLCPCB rules canary (RunTest-V3) | PASS |
| fix_widths put-back (a `--fixw` run on 3V3_BUCK and 3V3 from the step-7 board) | Works: 3V3_BUCK's re-route left U202.3 open, so its 6 tracks and vias were put back, and the round stopped. Unconnected 230 → 230, no crash. WIDTH LEFT still lists 3V3_BUCK's 0.40 mm piece, which is the hand leg's job. (`rs/fw/fw.log`, scratch) |

**Vias:** 2,279 in all.
- 1,835 × 0.45/0.2 or 0.50/0.2 (route_stats rounds both to 0.5/0.2).
- 36 × 0.6/0.2 (thermal; that's 12 × 0.60/0.2 plus 24 × 0.63/0.2), 272 × 0.6/0.3, 107 × 0.8/0.4, 29 × 1.2/0.6.

**Tracks:** F.Cu 10,352 mm, B.Cu 7,782 mm.

## 8. E: text, scripts and reproducibility

- **Report corrections:** section 11 of `2026-12-30-MainBoardRoutingSmall2.md`, now also in the Jobs copy.
- **Hand scripts in the repo:** `Hardware/V1/Scripts/hand/` holds rip.py, draw.py, sw_pour.py, localrip.sh, run_fixes2.sh and the small helpers. `run_fixes2.sh` lists every step in order, the hand draws with their coordinates and the runs that were stopped.
- **Reproducing:** the steps are in order, but the board wasn't rebuilt from 81924ee in one go to prove the same output (about 4 hours). The two stopped local rip-ups are noted where they stopped.
- **Weld detection:** ~5.2 s worst case (EST) in README rule 12's copies, Firmware question 3 and design.py, with the working and the coasting-wheels caveat (5970907).
- **The welded-contactor row (README, "The arming interlocks" table): held, not changed.** The coordinator asked that lines on the charger lockout and the safety table be left alone while ChargerSoftware changes them.
- **A/B run: not run here.** A separate helper runs it on MainBoardRouteAB.

## 9. ASSUMED and EST

- **EST, the via ratings,** as before: 0.45/0.2 1.0 A, 0.6/0.3 1.5 A, 0.8/0.4 2.0 A, 1.2/0.6 3.0 A.
- **EST, weld detection 5.2 s,** until the bus capacitance ("Values to verify", item 14) is measured.
- **ASSUMED, the SON spacing rule:** the DRU calls JLC's measurement method "guidance". R1001/R1002 against Q1001 is still a DRC error until the placement is fixed or the Owner waives it.

## 10. Fixes after the check of 377dc68 (MainBoardRouteSmall 23, 2026-12-31)

*The checker's verdict on 377dc68 was "OK with fixes, for a snapshot" (`2026-12-31-CheckRouteSmall3.md`). These are the fixes, made by hand at nice 20 with no router run. Not checked yet. The board and every log are in `Hardware/V1/Exports/RobotBoardV1-MainBoardRouteSmall4-2026-12-31-*`. The steps are in `Scripts/hand/run_fixes3.sh`.*

### Progress, measured two ways (finding 2)

| | 81924ee | 377dc68 | Now (MainBoardRouteSmall 23) | Six-layer trial (MainBoardSixLayerTrial 2abd147) |
|---|---|---|---|---|
| Stuck islands | 210 on 131 nets | 169 on 113 | 169 on 113 | 73 on 55 |
| DRC unconnected | 271 | 230 | 230 | n/a |
| Unrouted length, straight line | 9,152 mm | 8,565 mm | 8,569 mm | 3,456 mm |
| The same without the Zio socket pairs | 8,850 mm | 8,263 mm | 8,267 mm | 3,221 mm |

- **What the numbers say:** the islands fell 20 %, but the unrouted length fell only 6 %. The hand steps closed many short local islands. The long runs through the power strip and over In2's splits are almost all still there.
  - The lengths come from the DRC report's unconnected pairs, using the checker's `unrouted.py`. It gives 9,152 / 8,850 mm on 81924ee, the same as the six-layer report.
  - Since 377dc68, PUMP_ON's open pair grew 4 mm, because U1001 moved.
- **The two routes aren't like for like:**
  - The six-layer trial started from 4082091's board and width rules (before A1–A6). It had no placement moves and no hand steps.
  - This board has the stricter rules and about a day of hand steps on four layers.
  - Neither has a four-layer control run.
  - So the gap (3,456 mm against 8,569 mm) points to six layers, but it doesn't measure what the layers alone are worth.
- **This changes my "next step" line in section 6:** a full four-layer re-route or Freerouting should be weighed against the six-layer result, not chosen alone.

### WIDTH: the unit merge's hole (finding 1)

**The hole:**
- `_inside` tested only centre lines.
- `_units` gave a unit the width of its widest member.
- So a 1.00 mm joint whose centre line touched 2.00 mm stair-step copper was judged at 2.00 mm.

**The fix, in `route_rules.py`:**
- **Merging:**
  - Segments of the same width merge by centre line (`_near`, as before), so stair-step chains are still cut together.
  - Segments of different widths merge only when one's copper lies inside the other's (`_inside`: centre-line distance ≤ (w_t − w_u)/2).
- **A unit's width** (`_unit_width`) is the narrowest member that adds copper of its own. A member adds none if it is a copy or piece inside a wider member, or if its copper lies inside the copper around it (`_redundant`: under 0.002 mm² outside).
- **Necks:** the neck test (`is_neck`) judges the members at that width, not the whole unit. So PACK_PROT's second 0.40 mm neck at U201.3 is now counted as a neck, not as 2.00 mm.
- **Stair-step corner pieces** lying wholly inside the copper around them are skipped as loops.
  - These are the pieces the stricter merge would otherwise flag.
  - My first version merged by copper only, at any width, with no skip. It failed 71 such pieces on 5 nets (GATE_12V 39, SW_24V 11, 5V_AUX 11, TRK_5V 7, TRK_VIN 3), each a short piece "in a loop" with its neighbors. The same-width centre-line merge and the skip remove those.

**The result on 377dc68's copper:** WIDTH failed exactly the three BRAKE_PWR joints the checker found, and nothing else:
- BRAKE_PWR 1.00 mm < 1.82 mm (5.00 A), B.Cu, at J902.1 (10.8, 26.3), J903.1 (10.8, 37.9) and J904.1 (10.8, 49.5).
- Each is "not a neck: a trunk".

**The copper:**
- The J903 and J904 joints are now 2.00 mm.
- The J902 joint is 1.90 mm: at 2.00 mm it came 0.25 mm from a GND via at (12.33, 26.88), which is just under the Power class's 0.25 mm clearance.
- **BRAKE_PWR's narrowest is now 1.90 mm, against its 1.82 mm floor.**

**The new must-fail case, 33:** on this board, in memory, the three joints are put back to 377dc68's 1.00 mm. All three fail.

### Pours (finding 3)

**The check:**
- A unit under a same-net fill is no longer skipped as "the pour's".
- It is cut together with the fill, and judged at the copper's narrowest cross-section (`_pour_section`).
  - Sample points are 0.05 mm apart along each segment, skipping points inside a same-net pad.
  - At each point, rays go both ways square to the segment, to the fill's first gap.
- A section 0.01 mm under the need passes (SECT_TOL), for the fill's arc error. BUCK_SW, NVB_SW and AUX_SW's fills measure 0.70 mm, against the 2.5 A link's 0.70 mm.

**The accepted neck:**
- `POUR_NECK_OK` lists the accepted pour necks, which WIDTH prints as "excepted" lines, not failures. There is one: 3V3 at U202 pin 7.
- **Cheap fix first:** I moved USB_3V3's via from (48.28, 19.62) to (48.43, 19.85) and widened the pour band to 0.80 mm.
- **3V3 at U202 is now 0.33 mm for 0.36 mm,** from pin 7's end to x 48.28, and 0.60 mm or more beyond that. Before, it was 0.26–0.38 mm for about 1 mm.
- **Why it can't go wider:** the last 0.36 mm sits between pin 8's and pin 6's clearances at 0.5 mm pitch.
- It's a trunk neck: the rail's only exit. Accepted for now, as the checker and the coordinator said.

**The new must-fail cases:**
- 34: the U202 neck fails once its exception is taken out.
- 35: AUX_SW's tracks set to 0.20 mm under a fill cut to a 0.25 mm band, in memory. It fails, 0.25 mm < 0.70 mm.

### Case 29 (finding 4)

- **The old case:** a 0.20 mm BRAKE_PWR pair. It failed on the loop floor whether or not the copies merged, so it didn't test the merge.
- **The new case:** a 3V3 trunk segment carrying at least 1.5 A, on 81924ee's copper, set to 0.40 mm with an identical copy, in memory.
  - Merged, it must fail as one unit: "0.40 mm < 0.51 mm (2.00 A) x2".
  - With the units split, it must pass: each copy is then a loop held to 3V3's BASE 0.40 mm.
  - Both hold, so it's the merge that catches the copy.
- **What test_route_rules covers now:**
  - 27 and 28 are 81924ee's own copper.
  - 29–32 are plants in memory (my section 2 said "on 81924ee's own copper": wrong for these).
  - 33–35 are on this board, in memory.

### The pump driver's placement (findings 6 and 7; the coordinator's call)

**The gap:** DRC gave 0.205 mm for R1001/R1002 against Q1001, not 0.105 mm. My 0.105 was a bounding-box reading.

**The moves** (`board_route_move.py`'s NEW table and `Scripts/hand/run_fixes3.sh`):

| Part | Was (fixes 2) | Now |
|---|---|---|
| R1001 | (34.78, 63.88) −90° | (35.15, 63.55) 180° |
| R1002 | (36.63, 63.88) −90° | (38.22, 63.55) 180° |
| U1001 | (39.75, 64.59) −90° | (41.55, 64.59) −90° |
| C1002 | (43.23, 63.28) 0° | (44.85, 63.28) 0° |
| C1001 | (43.35, 66.64) −90° | (45.00, 66.64) −90° |
| D1001 | (46.99, 66.05) 90° | (43.50, 70.85) 0°, below C1001 |

**The result:**
- **Courtyards:** the two resistors now lie in one row, 0.525 mm below Q1001's courtyard (bounding box). DRC has no courtyard errors.
  - R1001's courtyard is 0.025 mm from R1003's.
  - R1002's is 0.06 mm from U1001's.
  - No DRU rule covers those pairs. Both are tight for assembly (EST).
  - **[Corrected (checker's re-check of cff772c): those two figures came from bounding boxes.** The courtyard polygons are 0.165 mm apart (R1001 to R1003) and 0.150 mm (R1002 to U1001). That's about 0.6–0.7 mm pad to pad (EST): normal 0603 packing, not tight. Also 0.110 mm R1001 to R1002, 0.120 mm U1001 to C1002, and 0.160 mm C1001 to D1001. Q1001 to R1001/R1002 is 0.615 mm, against the SON rule's 0.50.]
  - **The pump block's new edge:** U1001, C1001, C1002 and D1001 now sit wholly or mostly in the unassigned strip at x 40–47, outside p10 (x ≤ 40). So the pump group's block now runs to x 47.
- **The gate loop** (PUMPG passes; all three 0.40 mm on F.Cu, no vias):
  - PUMP_G is 10.5 mm (was 6.3 mm), joining R1001.2 and R1002.2 under the row.
  - PUMP_GH is 7.8 mm, running over the row.
  - PUMP_GL is 1.6 mm.
- **GATE_12V:**
  - U1001.1, C1002.1 and C1001.1 are joined at 0.40 mm, so C1002's 0.20 mm leg (the checker's nit) is gone.
  - C1001.1 reaches D1001.1 by a 0.40 mm F.Cu path at x 43.2.
  - The 0.20 mm feed from the west now ends on D1001.1.
- **GND:** two new 0.6/0.3 vias under U1001.4/.5, and one by C1001.2, which D1001.2 shares.
- **PUMP_ON** stays open: U1001.6 moved 1.8 mm farther from U401, and its DRC pair grew 4 mm.

**PACK_PROT's dip** (finding 7; it's from the first pump move in fixes 2, not this one):
- PACK_PROT drops to B.Cu and back near C1001/C1002/D1001.
- It does so through two more 1.2/0.6 pairs, at (49.03, 65.22) + (49.38, 63.88) and (49.38, 69.22) + (49.03, 70.58).
- Each pair is rated 6.0 A (EST) against 4.3 A. That makes 7 pairs on PACK_PROT's path in all.
- My section 4 should have said so.

### Section 6, corrected (finding 5)

**The counts:** the table lists NUC_VIN, PUMP_ON and 23 safety-path nets (25 in all).
- 18 of the 23 were open on 03c9070 too, not 14 of 21.
- The checker found seven more safety-chain nets that are open; I'd filed them under "signals" or left them out:

| Net | Open island(s) | Sheet | On 03c9070 |
|---|---|---|---|
| MB_DIV (the contactor-closed comparator's motor-bus divider) | R741.1, R740.2, C714.1, U711.3 | p7 | joined: **a regression** |
| CHG_OK_BUF (the charger lockout into the Start AND gate) | U702.6 | p7 | joined: **a regression** |
| SHF_S (short-trip latch) | U1713.4 | p17 | open |
| MB_SEL | U1702.3 | p7, p17 | open |
| DSE_INT | U1806.1, R1714.1, R1715.1, U1711.4, U1803.1 | p17, p18 | open |
| CK_DIV | C715.1, U707.4, R742.1 | p7 | open |
| RS_D | R769.2 | p7 | open |

**So the power and safety list has 32 nets:**
- **9 were joined on 03c9070 and are open now:** BRAKE4_SNS, HOLD_IN, NF_OK, NUC_VIN, PUMP_ON, SW_DRV2, TRIP_CLR_N, MB_DIV and CHG_OK_BUF.
- **23 were open on 03c9070 too.**

None of the 32 was joined on 81924ee, so none is a regression of this round. CHG_OK_BUF is on the ChargerSoftware branch's charger lockout; I didn't route it specially (as asked).

### Checks (MainBoardRouteSmall 23, run in Hardware/V1 with the repo's `.kicad_dru`; every log in Exports)

| Check | Result | Log |
|---|---|---|
| check_routing | **Passes:** R2, R3, R4/R4I, R5, WSn_PWR, ONE, WIDTH 0 (77 nets with a floor; 1 excepted pour neck), FLOOR, CLASS, VIP, PUMPG. **Fails:** ISLANDS 169 on 113 nets, PADLESS 4, FANOUT 4, JOINED 28. | `-check_routing.txt` |
| DRC (`--refill-zones --severity-all --schematic-parity`) | 0 errors. 0 clearance, 0 courtyard, 0 shorts, 0 parity, 0 track_dangling. 230 unconnected. 18 via_dangling: the fan-out anchors. 19 lib_footprint_mismatch: deliberate. | `-drc.rpt` |
| test_route_rules (d18acdb, 03c9070 refilled, this board, 81924ee filled) | 35 of 35 | `-test_route_rules.txt` |
| test_r5 | 12 of 12 | `-test_r5.txt` |
| check_netlist | 0 problems (1,002 parts, 572 nets) | `-check_netlist.txt` |
| test_pin_rules | 49 of 49 | `-test_pin_rules.txt` |
| ERC | 1: the U302/U303 tie, as before | `-erc.rpt` |
| check_placement | PASS | `-check_placement.txt` |
| JLCPCB rules canary (RunTest-V3) | PASS | `-canary.txt` |

**Vias:** 2,278 in all. 1,834 are 0.45/0.2 or 0.50/0.2; 36 are 0.6/0.2 (12 × 0.60 plus 24 × 0.63, thermal); 272 are 0.6/0.3; 107 are 0.8/0.4; 29 are 1.2/0.6.

**Tracks:** F.Cu 10,361 mm, B.Cu 7,782 mm.

**Not done:**
- The checker's other notes: the via_cuts limit on big nets, and RATED_FET / LIGHT_DIODES. They're unchanged.
- L1101's tight courtyard: 0.125 mm to J1101 and J1901, with no DRU rule. Unchanged.

