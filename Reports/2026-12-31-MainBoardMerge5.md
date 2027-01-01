# MainBoardMerge5: the charger and opto changes on the board (2026-12-31)

*Board builder, ElectricalTeam. Branch MainBoardMerge5, from MainBoardFinish4 8e4ecd2 (the line). Step 1 of the
coordinator's four. Times are Mountain. Not checked yet.*

## 1. Verdict

**Both schematic branches are on the board, routed, and no count is worse than 8e4ecd2's.** Every new and changed
connection is joined except three that were open on 8e4ecd2 too (section 4). CHG_OVR_N now passes JOINED, as
MainBoardChargerSW expected. The board isn't finished: the 8e4ecd2 opens are still open.

| | 8e4ecd2 (Finish4, the line) | **Merge5** |
|---|---|---|
| Parts on the netlist | 1,005 (ChargerSW: 1,005; Finish4's board: 1,002) | **1,017 (DNP 53), 583 nets** |
| Stuck islands (check_routing) | 167 on 112 nets | **166 on 111 nets** |
| DRC unconnected | 228 | **227** |
| DRC errors / parity | 0 / 0 | **0 / 0** |
| via_dangling (the fan-out anchors) | 18 | **18, the same vias** |
| lib_footprint_mismatch (deliberate) | 19 | **19, the same parts** |
| JOINED (joined on 03c9070, stuck now) | 28 | **28, the same nets** (CHG_OVR_N and the new START_CHG_SEL pass) |
| Floored power nets open | 1 (NUC_VIN) | **1 (NUC_VIN)** |
| WIDTH failures | 0 | **0** |
| Power and safety list (32 nets), open | 32 | **31**: START_SUP2 is joined, as a new circuit (section 4) |
| Unrouted, straight line (without the Zio sockets) | 8,545 (8,242) mm | **8,395 (8,092) mm** |

## 2. What was done

**Commits:**
- `ef3756a` merges MainBoardChargerSW 9266fed. Conflicts: this README (both sections kept) and `test_route_rules.py`
  (ChargerSW's cases 36–37 renumbered 40–41).
- `f81c9e9` merges MainBoardOptoInputs 663ff86 and regenerates the schematic and netlist. The F103 note in
  `design.py` now uses the 663ff86 README wording. The old note said F103 "keeps the contactor open". The new one
  says a blown F103 stops precharge reaching the motor bus, the contactor may close onto a bus that is still charged
  (harmless), SW_24V and the drivers stay off, and the bleed and weld detection are blind. The same wording went into
  R772's note and the comments in check_netlist and design_calcs.
- `23b8a73` folds in the check of Finish4's two should-fixes:
  - a crashed check_routing now reads as a failure, with 3 must-fail tests (`test_ripold.py` 14 of 14);
  - Finish4's report and README now say 9 nets changed, not 16.
- `515feb8`: the board, the tools and the logs. The next commit: this report and the README section.

**The board update** (`Scripts/board_merge5_update.py`, from 8e4ecd2's board):
- **Renamed nets, keeping their copper:**
  - EXP3_P14 → CHG_OVR_N;
  - the sheet-local MOTOR_BUS_IN → MOTOR_BUS_IN (the Power-class name).
- **New parts:**
  - the opto inputs: U723, U724, U402, U2110, U2111, with their LED diodes D726, D727, D404, D2132, D2133 and their
    caps C742, C743, C406, C2125, C2126;
  - the jumpers JP701, JP702, JP801.
- **Removed:** D720, D2102, D2103.
- **New footprints:** F102 2512, F103 2410 (the RobotBoardV1 library part), F1101 2920.
- **Values, DNP and pad nets:** 44 parts. Q704 and R708 are DNP. D802 takes its new value. R518.2's stub and via
  are now 3V3.
- **Copper taken out:** 296 items on 17 nets, all signal copper at changed pads, plus copper in the way of new pads.
  The update would have stopped if any of it was plane, norip, guarded, floored or power copper; none was.
  ESTOP_SENSE lost the most, 117 items: D720 is gone, R713.2 moved to ES_LED_D, and its track crossed F102.1.
  **[Corrected 2026-12-31, step 1b]** That guard claim was wrong. The guard covered only *other* nets' copper in a
  new pad's way. The copper at changed pads was taken out whatever it was, and it included **109 plane, floored and
  Power items**: 3V3 13, GND 8, MOD_3V3 26, MOTOR_BUS 4, MOTOR_BUS_IN 32, PACK_PROT 1, SAFETY_24V 19, TRK_FUSED 6.
  Each was re-laid: on 62900ae and on the 1b/1c board, all eight nets are joined (no stuck island, and no DRC
  unconnected item except MOD_3V3's three deferred socket stubs, the same as 8e4ecd2), and WIDTH passes. But
  MOTOR_BUS_IN, MOTOR_BUS and TRK_FUSED came back at 0.55 mm; step 1b put them back at 1.0 mm or more. Also, the
  update log's total is 296, but its per-net lines add up to 303: the 7 orphan vias are counted per net but not in
  the total.

**Placement.** `Scripts/hand/merge5_spots.py` is read-only. It searched each brief's box for the spot with the least
copper in the way. Spots in KiCad coordinates:

| Part | Spot | Note |
|---|---|---|
| U723, C742, D726 | (112.00, 190.75) r90; (128, 197); (123.5, 191.5) | the e-stop opto by J701-5 |
| U724, D727, C743 | (58, 194.75); (65.5, 192) r90; (127, 192.5) | the Start opto on the bottom edge; C743 stays at J701-8 |
| R701, R702, D725, R713 | (62.5, 190.75); (59, 190.75); (118.75, 190.5); (131.5, 196.5) | J701's neighbors, moved out of U723's slot |
| U402, C406, D404, R410 | (249.75, 190.25); (245, 194.25); (252, 185); (254.75, 183) r90 | the Start sense by J402; R410 is now the 330R |
| **U2110**, C2125, D2132 | **(308.75, 191.65) r0**; (309.5, 195.75) r180; (314, 185) r90 | bumper 1, see below |
| U2111, C2126, D2133 | (336, 202); (323, 197.25); (330.25, 197.75) | bumper 2 |
| **JP701** | **(135.25, 127.00) r90** | see below |
| JP702, JP801 | (116.75, 121.25); (215.75, 105.5) | ChargerSW's spots; JP801 gets a 0.5 mm courtyard gap for hand bridging |
| F102, F103, F1101 | (143, 195.25); (62.25, 136) r90; (209, 176.75) r90 | F1101 is 19 mm from its old spot: the old spot sat on NFF_S and ESTOP_SENSE |
| **R772** | **(100.00, 193.75)** | see below |

No safety-chain part moved. J701's neighbors moved (R701, R702, D725, R713), as the go allowed.
**[Corrected 2026-12-31, step 1b]** Wrong: **R772** (in the table above, moved 2 mm for R3) and R410 moved.

**Three spots moved after routing showed a problem:**
- **U2110 was under the Nucleo.** The opto brief's box (y 181–196) runs into the Nucleo keep-out (y ≤ 187.39).
  U2110 is 3.7 mm tall and the limit under the Nucleo is 1.25 mm, so check_placement failed. It moved 3.2 mm to
  (308.75, 191.65) rot 0, with its courtyard from y 188.81.
  *The brief's tool should check the Nucleo keep-out. I didn't change it.*
- **JP701 moved 15 mm from ChargerSW's spot (149.97, 131.5).** K1_Q3 and K1_Q4 meet only at Q704. From the old spot,
  K1_Q3 had to cross BUS_GOOD_BRK's long route, with B.Cu blocked by CHAIN_K, DIS_D and SW_24V. I tried ripping
  BUS_GOOD_BRK twice, at 1 mm and at 2 mm; both times BUS_GOOD_BRK couldn't route again. South of Q704, MOD_3V3's
  floored track left room for only one of the two nets. West of Q704, both route.
  *JP701 is 5.8 mm from Q704, closer than ChargerSW's 9.7 mm.*
- **R772 moved 2 mm up.** At (100, 195.75), RDY_MB (high-Z) came within 0.5 mm of CON_LO (Power), and R3 failed.
  At (100, 193.75), R772's pads are 2.3 mm from CON_LO.

**Routing:**
1. **3V3 first, by a new hand tool** (`Scripts/hand/plane_reach.py`). U724's 3V3 (U724.4, R701.1) and U402's
   (U402.4, R410.1) sit outside the In2 3V3 pour. West of x 114, In2 is GND; U402 is 17 mm below the pour's edge.
   The router looks for a plane via only 1.5–6 mm away, and then joins the nearest same-net copper however far it
   is. The tool runs the router's own route_net with wider search windows for the pads named.
   - U724.4 joins the pour at its corner (114, 173): **65 mm of 0.55 mm track**. It's long because the brief put
     U724 57 mm from J701 on purpose.
   - U402.4 joins the pour 17 mm north.
   - R701.1, R410.1 and JP702.1 join the nearest copper.
   - In all: 84 mm of new 3V3 track and 7 vias.
   - *[First try, not kept:] with only U724.4 named, U402's 3V3 ran 160 mm along the bottom edge to U724's track.*
2. **One `--only` run** on the 35 nets the update touched, plus GND and 3V3_PERIPH (`--anchors --ripold=1.0
   --ripmax=2`).
   - Pass 1 joined 61 islands and failed 5.
   - Its ripold took out 236 items of 7 nets. It kept ESTOP_SENSE (its last island, at R1703.1) by routing
     EN_PULSE, ESOK_IN, PW_END, SHORT_TRIP, STR_OK and SW_RST again, all joined.
   - It undid RDY_MB: RDY_MB's new copper met START_RAW's.
   - Necks at pads: MOTOR_BUS and MOTOR_BUS_IN at p06 where p10 was wanted. WIDTH still passes, because a neck
     carries only its own pad's current.
     **[Corrected 2026-12-31, step 1b]** Not just necks: MOTOR_BUS_IN's J102.1 → F103.1 trunk was about 84 mm of
     0.55 mm, and MOTOR_BUS had about 10 mm of 0.55 mm at F103.2. WIDTH passed because 0.55 mm carries F103's 2 A
     (it needs 0.51 mm); WIDTH doesn't enforce the Power class's 1.0 mm. Step 1b put both back at 1.0 mm.
3. **RDY_MB alone** (`--passes=0 --only=RDY_MB --ripold=1.0`) joined by taking out 38 items of START_RAW and
   routing them again. START_RAW's one old open (R703.1) is unchanged.
4. **The Nucleo JP2 text** ("NUCLEO JP2 ON 3-4 (VIN)") moved from x 302 to x 281 (y 189.6). It was on U2110's silk
   and pad 1.

**A router bug, found and fixed** (`route_board.py`, `fix_widths`). When a width round's re-route left an island
open, the router put the old copper back but kept the failed re-route's copper too.
- In the first Merge5 run, that left about 430 extra 3V3 items overlapping the old route. check_routing then failed
  WIDTH on 3V3: 25 tracks and 3 via groups.
- The put-back now takes the new copper out first, and logs it.
- The board in this commit never met the bug: 3V3 was joined before the run, so its width round never ran.
- *No unit test. It takes a router run; the log line is the check.*

## 3. Checks (this commit's board, run in Hardware/V1, zones refilled; logs `Exports/RobotBoardV1-MainBoardMerge5-2026-12-31-*`)

| Check | Result |
|---|---|
| check_routing | **Passes:** R3 0, R5 0, ONE 0, WIDTH 0 (77 floored nets), PUMPG. **Fails, as on 8e4ecd2:** ISLANDS 166 on 111 nets, PADLESS 4, FANOUT 4, JOINED 28 (the same 28 nets as 8e4ecd2) |
| DRC (`--refill-zones --severity-all --schematic-parity`) | 0 errors, 0 parity, 0 silk. 227 unconnected. 18 via_dangling: the same anchor vias as 8e4ecd2. 19 lib_footprint_mismatch: the same parts. |
| check_netlist | 0 problems (1,017 parts, 583 nets) |
| test_pin_rules | 105 of 105 as expected |
| ERC | 1 error, the known U302/U303 tie |
| safety_diagram | 0 problems; `-SafetyChain.svg` |
| check_placement | PASS (it failed on U2110 under the Nucleo before the move) |
| test_route_rules | 41 of 41 as expected (cases 40–41 are ChargerSW's JOINED cases) |
| test_r5 | 12 of 12 |
| test_ripold | 14 of 14 (at 23b8a73) |
| check_ripold, the refactor on Finish4's boards | Finish4's first board: **FAIL** (JOINED: 3V3), as it must. fix1: **PASS** |
| check_ripold, this run | the main run: **PASS**, both selftests ok, 0 nets worse (islands 216 before the run, 166 after). The RDY_MB run: **PASS** (167 → 166) |
| JLCPCB rules canary | PASS |

- **R518:** its via is inside the In2 3V3 pour, and 3V3 has no stuck island, so R518.2 is on 3V3.
- **J701.7:** now GND, and GND has no stuck island.
- **START_CHG_SEL** went into `Scripts/joined_base.txt` once routed (U702.6 to JP702.2), as ChargerSW's report asked.
  The header notes the hand edit.

**Safety.** This step changes copper, not circuits. The circuits are the two merged branches, each checked.
- **Safety nets routed again:**
  - ESTOP_SENSE (117 items taken out by the update, then routed again);
  - by ripold: SHORT_TRIP, ESOK_IN, EN_PULSE, PW_END and SW_RST;
  - the charger nets K1_Q3 and K1_Q4 (to JP701), CHG_OVR_N and START_CHG_SEL.
- **What the checks catch:** every one of these nets is a single joined island. There are no clearance errors, and
  R5 (the 12 guarded nets, against 98 aggressors) and ONE show 0 problems.
- **What they don't catch:** timing or noise coupling on the unguarded nets beyond R3 and R5's rules, and whether
  JP701 at its new spot is easy to cut by hand. It's 1.3 mm pitch, 5.8 mm west of Q704, with nothing over it.
  **[Corrected 2026-12-31, step 1b]** Not quite: CON_DLY runs under JP701 on B.Cu. A cut on F.Cu doesn't reach it
  through the board, but the bring-up notes should say so.

## 4. What's still open on the new and changed nets

| Net | Open at | On 8e4ecd2 |
|---|---|---|
| CHG_OK_BUF | JP702.3 | open at U702.6. JP702 now sits between them. It's the same connection, on the JOINED list both times |
| START_RAW | R703.1 | open, the same pad |
| START_RAW2 | U402.3 | open at J402.2. The opto now sits between them |
| N_BUMP1, N_BUMP2, MOD_3V3 | the socket stubs J1504.14, J1502.7, J1503.7 | deferred stubs, for step 2 |

- **START_SUP2** was open at J402.1 on 8e4ecd2. It's now J402.1 to the new opto LED (C406, D404) and it's joined.
- **Copper changed against 8e4ecd2:** 40 nets (`allnet` diff of 8e4ecd2's board and this one):
  - 34 are nets the update touched;
  - EXP3_P14 is renamed CHG_OVR_N;
  - 5 more were taken out and routed again by ripold: EN_PULSE, ESOK_IN, PW_END, SHORT_TRIP and SW_RST. STR_OK
    was taken out too, and came back identical.

## 5. Next

Step 2 (the Zio socket stubs and the H7 I/O behind them, one `--only` run on Merge5) waits for your answer.

## 6. Files

- `Hardware/V1/Scripts/board_merge5_update.py`: the board update.
- `Hardware/V1/Scripts/hand/merge5_spots.py`: the spot finder. `--redo=REF:box:target[:weight[:gap]]` looks again for
  one part on the current board.
- `Hardware/V1/Scripts/hand/plane_reach.py`: the far plane joins.
- `Hardware/V1/Scripts/hand/move_part.py`: move a part and take out its chains (used on trial copies).
- `Hardware/V1/Scripts/hand/rmvia.py`: take out a via that joins nothing across layers (used on trial copies).
- `Hardware/V1/Scripts/route_board.py`: the put-back fix.
- `Hardware/V1/Scripts/joined_base.txt`: START_CHG_SEL.
- Logs: `Hardware/V1/Exports/RobotBoardV1-MainBoardMerge5-2026-12-31-*`, including the router log `-route_ripold.log`
  and the spots `-spots.json`.
