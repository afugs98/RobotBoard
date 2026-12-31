# MainBoardReroute4: a full four-layer re-route (2026-12-31)

*Board builder, branch MainBoardReroute4 (from cff772c). On Wags's word, option (a). Times are Mountain.*

## 1. Verdict

**It ends worse than cff772c, so cff772c stays the line.** On these measures the re-route is worse:

| | cff772c | Reroute4 |
|---|---|---|
| Stuck islands | 169 on 113 nets | **192 on 133 nets** |
| DRC unconnected | 230 | **253** |
| JOINED (nets joined on 03c9070 and now open) | 28 | **48** |
| Floored power nets open | 1 (NUC_VIN) | **6**: GATE_12V, MOD_3V3, PERIPH_EN, SW_24V, TRK_VCC, WS2_LDO |
| R4I | pass | **fails: WS2_LDO** (U2003.1 and F2003.1 on different islands) |
| Nets that changed state against cff772c | | **60 opened, 40 joined** |

It is better on these:

| | cff772c | Reroute4 |
|---|---|---|
| Power and safety list (32 nets) open | 32 | **18** |
| Unrouted straight-line length | 8,569 mm (8,267 without the Zio sockets) | **8,367 mm (8,132)** |

The `--first` order did what it was meant to. 14 of the 32 nets joined, including 7 of the 9 regressions since 03c9070. But the nets routed after them lost more than the first ones gained.

**[Added after the check of e9b5283]** The 32-net list was taken from the nets open on cff772c, so against cff772c it can only improve. The fair count is the churn: this route opened 60 nets that are joined on cff772c, and joined 40 that are open there. Several of the 60 are on the safety path, though not on the list:
- ESTOP_SENSE (3 islands: R1703.1, R713.2, R715.2);
- DRIVE_EN (R1603.1, U1710.3);
- BRK_PG (R912.2, Q905.3);
- SHORT_TRIP, TRIP_SET_N, BUS_GOOD_BRK, POR_OK, PR_SHORT_N, and MOTOR_POWER_SENSE (5 islands).

The safety-list gain doesn't change the verdict. With these added, it strengthens it.

**[Added]** 77c3427's tightened WIDTH code is only on this branch so far. It goes onto MainBoardFinish4 (from cff772c), where WIDTH and test_route_rules are re-run on cff772c's own board.

MainBoardRouteSmall is untouched at cff772c.

## 2. What was done

`Hardware/V1/Scripts/hand/run_reroute4.sh` lists each step. Every step ran at nice 20, one heavy job at a time. Free memory stayed between 34 and 50 %, and the 8 % stop never fired.

1. **Strip** cff772c's copper (`hand/strip.py`): 17,102 tracks, 2,162 vias and the 5 SWPOUR zones. The 116 placement-era vias from 089ce85 and the 29 other zones stay.
2. **One full pass** with the router at the branch head: `--passes=1 --small --first=Scripts/route_first_reroute4.txt`. It took 7,279 s and left 261 unconnected.
   - The first list has 51 nets: JOINED's 28 and the safety list.
   - No other full run was made.
3. **DRC and route_repair.** It took out a dangling 3V3 stub and one 3V3 piece too close to U202.
4. **One `--only` run** on 73 stuck nets: those on the first list, in joined_base.txt, or floored (`hand/stucknets.py`). It took 1,943 s: 261 → 253 unconnected, 9 islands joined.
   - `--ripup` wasn't used. It only rips copper drawn in the same run, so it does nothing on a routed board. (r3e on MainBoardRouteSmall found the same.)
5. **The switch-node pours** (BUCK_SW, TRK_SW, NVB_SW, AUX_SW), as in run_fixes2.
6. **fix_widths** on WIDTH's two failing nets.
   - 3V3_BUCK is fixed.
   - GATE_12V's re-route was put back, so step 7 fixes it.
7. **Hand step, GATE_12V.**
   - The router's 0.20 mm feed from Q906.2 to the via at (33.93, 71.83) was made of stair-step pieces that overlapped into small loops. WIDTH holds loops to 0.40 mm.
   - Widening that feed to 0.40 mm breaks clearance in 23 places: Q906.3, F1001, and the SW_24V and PUMP_PWR pours.
   - So it was drawn again as one clean 0.20 mm polyline on the same vertices, with one segment on the pad.
8. **Hand step, 3V3.** The B.Cu trunk from U202 ended 0.2 mm short of C213.1 with no via. I added the via cff772c had there (0.45/0.20) and a 0.40 mm F.Cu leg.
9. **Hand step, PUMP_GH.** It came out with 2 vias, and PUMPG allows 1. I drew it as cff772c had it: run_fixes3 step 3, 0.40 mm on F.Cu, 7.8 mm long, no via. The pump parts are where cff772c put them.

**Not replayed from run_fixes2/3:** the draws tied to cff772c's own copper. These are the BRAKE_PWR joints, PS_G, MDD_N, PUMP_ON, TRK_VCC, the U202 3V3 box pour and the USB_3V3 via move. This route's copper is elsewhere, and WIDTH and DRC pass without them. localrip.sh was not run either: it takes 4–5 min an island.

## 3. Checks

DRC used the repo's .kicad_dru, run in Hardware/V1. Each log is in `Hardware/V1/Exports/RobotBoardV1-MainBoardReroute4-2026-12-31-*`, plus `-route_full.log` and `-route_only.log`.

| Check | cff772c | Reroute4 |
|---|---|---|
| DRC errors | 0 | 0 |
| DRC unconnected | 230 | 253 |
| DRC via_dangling | 18 | 18 |
| DRC lib_footprint_mismatch | 19 | 19 |
| DRC schematic parity | 0 | 0 |
| ISLANDS | 169 / 113 | 192 / 133 |
| JOINED | 28 | 48 |
| WIDTH | 0 (1 excepted neck, 3V3 at U202) | 0 (none excepted: no U202 pour on this route) |
| PUMPG (G / GH / GL) | 10.5 / 7.8 / 1.6 mm | 7.9 / 7.8 / 0.9 mm, 0 vias |
| R4I | pass | **WS2_LDO fails**: U2003.1 and F2003.1 are on different islands |
| FANOUT | 4 | 2 |
| PADLESS | 4 | 2 |
| R3, R2, R4, R5, FLOOR, CLASS, VIP, ONE | pass | pass |
| test_route_rules | 35/35 | 37/37 (with cff772c's board as the 6th argument) |
| test_r5 | 12/12 | 12/12 |
| check_netlist | 0 | 0 |
| test_pin_rules | 49/49 | 49/49 |
| ERC | 1 (the U302/U303 tie) | 1 (the same) |
| check_placement | PASS | PASS |
| canary | PASS | PASS |
| Vias | 2,278 | 2,316 |
| F.Cu / B.Cu track | 10,361 / 7,782 mm | 10,730 / 7,802 mm |

## 4. The power and safety list

These are the 32 nets on the list.

**Joined now (14):**
- NF_OK, NUC_VIN, PUMP_ON, SW_DRV2, TRIP_CLR_N, MB_DIV, CHG_OK_BUF (7 of the 9 regressions);
- QST_G, SW24_BUF, TRIP_A, MDD, MDD_N, PR_NFAULT_N, SHF_S.

**Still open (18):**
- BRAKE1–4_SNS (R916/R918/R920/R922 pin 2, all at x 15–16);
- HOLD_IN (R1704.1);
- SAFE_SCL and SAFE_SDA (U1601.22/23);
- PRE_G (R720.1);
- BRAKE_RELEASE (U1601.7);
- START_RAW (R703.1), START_RAW2 and START_SUP2 (J402.2 and J402.1);
- SHORT_OK (U904.1), ONB_SNS, MB_SEL (U1702.3), DSE_INT (U1806.1), CK_DIV, RS_D (R769.2).

All 32 were open on cff772c, so nothing on this list got worse. What got worse is JOINED and the floored power nets (section 1). **[Corrected: that's true by construction, since the list is cff772c's open nets. Section 1 now names the safety-path nets this route opened: ESTOP_SENSE, DRIVE_EN, BRK_PG, SHORT_TRIP, TRIP_SET_N, BUS_GOOD_BRK, POR_OK, PR_SHORT_N, MOTOR_POWER_SENSE.]**

## 5. The checker's light edits (re-check of cff772c), folded in

These are in commit 77c3427.

1. **WIDTH's `_redundant` skip** now applies only off a pour (`sect is None`), for both the loop skip and the unit-width drop. New must-fail case 36: AUX_SW's 0.25 mm pour band with a 0.20 mm path 1 mm off, so the pour is in a loop. It fails at the loop floor as it should.
2. **POUR_NECK_OK**:
   - The entry now holds a minimum (0.30 mm) and a reason.
   - `_pour_ok` checks the minimum and every segment of the unit.
   - The comment starts "Until 2027-01-31:".
   - New must-fail case 37 raises the minimum to 0.40 mm, so the 0.33 mm neck fails.
3. **Under cff772c's route_rules, cases 36 and 37 both pass.** So each catches the hole it was written for.
4. **A bug in my own edit, found and fixed before the commit.** The 6th argument was read after the test resets `sys.argv` for route_board's import. So cases 33–37 first ran on the re-routed board and gave 34/37. The argument is now read with the others, and the result is 37/37.
5. **Report 3** (`2026-12-31-MainBoardRoutingSmall3.md`):
   - correction markers on the Joins headline, the routed-board and exports names, section 5's pour line and section 6's next-step line;
   - the pump block's new edge (x 40–47);
   - the real courtyard gaps (0.165 and 0.150 mm, normal).

## 6. What it would take to finish four layers from here

**Where the stuck nets are.** Nearly every stuck island is one pad (190 of 192): a pin the router couldn't get out of, not a long run it couldn't find. 61 of them are IC pins. The Zio sockets add 61 deferred stubs, as on cff772c.

By area (50 × 35 mm cells; board mm, EST from the stuck boxes):

| Area | Islands | What's there | Likely move |
|---|---|---|---|
| x 100–150, y 105–140 | 23 | SafetyBus: U1601 (TCA9535: 8 pins, including SAFE_SCL/SDA and BRAKE_RELEASE), U501 (PERIPH_EN), R16xx | Placement: open a 1 mm escape lane on U1601's pin rows and move the R16xx pull-ups off them. Then hand escapes (stub plus via, as WS1_FB had). |
| x 150–200, y 70–105 | 20 | J1902, R1803 (ONB_SNS), R1704 (HOLD_IN), U1702 (MB_SEL), U1715, R1711 | Placement: spread the DriveEnable resistor rows by 0.5 mm. Hand joins for HOLD_IN, which on cff772c was walled off by MOD_VIN's floored track. |
| x 150–200, y 105–140 | 19 | R1537, R1618, R1624, U1604, U1802, R1703 | Finishing pass (below) |
| x 150–200, y 0–35 | 12 | U401, the ESP32 (7 pins), U2008 | Hand escapes. U401's pin row is boxed by its own fan-out. |
| x 100–150, y 140+ and x 150–200, y 140+ | 20 | J1802, J1803, J402 (START_RAW2, START_SUP2), U1806 (DSE_INT) | Connector pins: short hand routes to the nearest via; START_RAW2 and START_SUP2 first. |
| x 0–50, y 0–70 **[corrected: was y 0–50; two cells, 7 + 1]** | 8 | R912 (GATE_12V; BRK_PG at R912.2 and Q905.3), R916/R918/R920/R922 (BRAKE1–4_SNS), U904 (SHORT_OK) | Hand routes. GATE_12V at R912.1 is the same problem run_fixes2 r2 solved on cff772c (a B.Cu drop under BRAKE_PWR); redo it on this copper. The BRAKEn_SNS pins sit in one column at x 15–16 against BRAKE_PWR's 2 mm trunk: a B.Cu lane beside the trunk would take all four. |
| x 150–200, y 35–70 | 11 | The WS2_LDO block: U2003, C2007, R2012, R2013, D2007 are 5 separate islands; U502, U504 | The 5 islands are a local cluster cut apart. Short hand joins inside it first (as PS_G on cff772c), then one leg out. |
| Elsewhere | 79 | Small groups: the Zio socket rows, J2104/J2105, the H7 and Nucleo I/O | Finishing pass |

**The power nets first.** Each of the six floored nets open here is a single cut-off pad, so each is a short hand route. **[Corrected: five are single pads. WS2_LDO is 5 islands (U2003.1, C2007.1, R2012.1, R2013.1, D2007.2), with pours and pads only.]**

| Net | Pad |
|---|---|
| SW_24V | R910.1 |
| TRK_VCC | U1101.6 |
| GATE_12V | R912.1 |
| MOD_3V3 | R613.3 |
| PERIPH_EN | U501.4 |
| WS2_LDO | U2003.1 and its cluster |

TRK_VCC's way on cff772c (run_fixes2 r2: B.Cu under TRK_SW between U1101 pins 6 and 5) may apply directly, because the placement is the same. Those six would bring the floored count back to cff772c's level. **[Corrected: with all six fixed, this board would have 0 floored nets open, against cff772c's 1. On cff772c itself only NUC_VIN is floored and open, so the six hand routes apply to this board, not to the line.]** EST: 1–2 h of hand steps with DRC after each.

**A finishing pass.** The router today can't rip copper that was on the board before the run. That's why `--ripup` and the replay `--only` run did little: 9 islands for 73 nets.
- The change: let an `--only` run rip up any other net's signal copper within 1–2 mm of an open pad, then route the open pad first and the ripped net after it. It would keep the round only if the unconnected count goes down, as `ripup` does now.
- That is a code change to route_board.py, then one `--only` run of about 1–2 h (EST).
- It would work on cff772c's board as well as this one.

**Placement.** The three dense areas (SafetyBus, DriveEnable, the ESP32) hold 55 islands. A 0.5–1 mm spread of their resistor rows is the move most likely to stop the same pins sticking again on any later route. That's a placement change, and it needs a new full pass after it (about 2 h), so I'm asking first.

**Suggested order:** first the hand routes for the six power nets, on whichever board stays the line. Then the finishing-pass code, run on cff772c's board. **[Superseded: the finishing pass runs first, from cff772c, on MainBoardFinish4. Its keep rule: nothing floored, on the safety list, already joined on cff772c, or failing a check may get worse. Hand routes come after it.]** A placement spread and a third full pass should come only if those two leave more than about 100 islands (EST).

## 7. Files

- Branch MainBoardReroute4:
  - 77c3427: the light edits and the first list;
  - c4b0a3b: the board, every log, and the scripts;
  - this report and the README pointer, in the commit after them.
- `Hardware/V1/Scripts/hand/run_reroute4.sh`, `strip.py`, `stucknets.py`, `cmp_stuck.py` (the cff772c comparison).
- `Hardware/V1/Exports/RobotBoardV1-MainBoardReroute4-2026-12-31-*`
