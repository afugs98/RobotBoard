# MainBoardMerge5, step 4: the plan, V2 (2027-01-01)

*Board builder, for the ElectricalTeam lead. V2 of `2027-01-01-MainBoardMerge5-Step4Plan.md` (V1, b9fc6b2), after
the checker's "OK with fixes" (`Jobs/2026-12-RobotBoard/Reports/2027-01-01-CheckStep4Plan.md`). V1 stays as it was;
this file replaces it. Jobs 0 and 1 are done (section 8); nothing after them has started, and no part has moved.
Coordinates are KiCad mm (board mm + 50) unless marked board mm. EST marks estimates, ASSUMED marks guesses.*

## 1. What changed from V1

| Checker item | V2 |
|---|---|
| MUST 1 (PE6 text) | Fixed in 908829e and ec71f3d (with Firmware's fb32fe3 status), and 2e764e9 (K1 still drops; the timer cost) |
| MUST 2 (MOTOR_BUS, MOTOR_BUS_IN, TRK_FUSED) | A stated rule (section 2) and a gate: PROTECTED in check_routing, byte-identical copper |
| MUST 3 (guarded list) | 35 nets held against rails, 6 against GND (section 3), built into RAILGAP |
| MUST 4 (rail set) | An explicit list, with a test that fails on any unlisted supply net (section 3) |
| MUST 5 (gates) | A per-job gate table with 0846f3d baselines; RAILGAP is a count gate (section 4). The 1.0 mm lane is dropped as a promise; decoupling within 1.5 mm gets a check |
| MUST 6 (lane) | Counts and crossings corrected; the K1 cluster nets aren't ripped; two bends compared (section 6) |
| NIT 1 (length) | The union figure: 60.5 mm on V1's list (the checker's), 82.5 mm on the checker's final list, 100.0 mm on V2's (section 5) |
| NIT 2 (inner layers) | Counted (0 spots there today) |
| NIT 3 (waiver) | Closest point and adjacent pins only, with test cases; the waived pairs listed in the README |
| NIT 5, 6 | README: test 49 is a design proof; the pack-voltage spots named, and fixed first (section 5) |
| NIT 7 | 52 stuck islands in the three areas, not 50 (27 + 5 + 11 + 9) |
| NIT 8 | U504 is in job 4 only (it's beside the ESP32); job 2's table drops it |
| NIT 9 | Courtyard gaps by polygon, stated (section 7) |
| NIT 10 | FANOUT is in every job's gate, job 6's included |
| NIT 11 | The GND check for K1_COIL_LO, K1_Q2, K1_Q3, K1_Q4, CHARGER_PRESENT and ESTOP_SENSE, in RAILGAP |
| NIT 12 | DRV_RUN added to the guarded list; its pack-voltage spots fixed first |
| NIT 13 | EST 20–25 h (section 9) |

## 2. The standing rule for the protected nets (MUST 2)

**MOTOR_BUS, MOTOR_BUS_IN and TRK_FUSED don't change in step 4.**
- They're on no `--only` list and no rip list, and no hand script edits them.
- **Gate:** check_routing's PROTECTED (`Scripts/protected_copper.py`) compares every segment, arc, via and zone of
  the three nets, the zone fills included, and the position of each footprint with its pads on them, byte for byte,
  with `Scripts/protected_copper_base.txt` (written from 0846f3d's board; f2429f9 gives the same). Any change fails.
  A fill change fails too: another net's new copper cutting a MOTOR_BUS pour is MOTOR_BUS changing.
- **The lane** (job 5) crosses MOTOR_BUS only by a layer change on the lane's own net.
- **The HOLD_CH–MOTOR_BUS spot** (0.288 mm at (183.47, 121.53), F.Cu) is fixed by moving HOLD_CH's via.
- **Next door:** TRK_FUSED runs at board x 161.7–173.8, y 106.9–122.5, about 2 mm south of job 2's box, with Q1101 at
  board (169.5, 102.3); MOTOR_BUS spans job 3's area. A move that would need either to shift stops and comes to you.

## 3. The rail-gap rule, as built (job 0, MUSTs 3 and 4)

`Scripts/rail_rule.py`; in check_routing as RAILGAP; in route_board as a hard band; self-test
`Scripts/test_railgap.py` (24 of 24).

- **Stuck high:** no copper of a rail within 0.3 mm (edge to edge) of these 35 nets' copper:
  - R5's 12 guarded nets: M_HB, H7_HB, HEARTBEAT_SEL, WDT_AC, WDT_B, M_NRST, H7_NRST, NRST_PULL, M_K1_ALLOW, K1A_H7,
    K1_ALLOW, K_BUF;
  - HOLD_IN and HOLD_CH;
  - the checker's 20: DRV_HELD, HOLD_RC, MB_SEL, ESTOP_OK (the hold chain); WDT_OK, STR_OK, STR_Q, STR_IN (the coil
    chain's FET gates); K_SCH, K1_ON, K1_ON_N, ARMED_L (U717's inputs); START_PULSE, START_GATE, START_GATE_N, QST_G
    (Start); K1_HOLD, K1_COIL_HI (K1's high side); M_KBUF, KBUF_B (the PE6 line);
  - DRV_RUN (NIT 12).
  - K1_HOLD and K1_COIL_HI are held against the Power-class and Field24 rails only: they sit at 24 V when K1 is on,
    so a logic rail can't energize the coil, but a pack or 24 V net feeds it round the e-stop loop.
- **Stuck low:** no GND copper within 0.3 mm of K1_COIL_LO, K1_Q2, K1_Q3, K1_Q4 (a GND short bypasses the FETs below
  it), CHARGER_PRESENT and ESTOP_SENSE (a GND short reads "safe").
- **The rails, an explicit list:** the 25 Power-class nets and 12 Field24 nets (checked against the board's classes
  by the test); 3V3, 3V3_BUCK, 3V3_MOTOR, 3V3_PERIPH, 3V3M_ESR, 5V_AUX, 5V_DISP, 5V_EXP, 5V_RLY, EXP_3V3, MOD_VIN,
  MOD_3V3, MOD_FUSED, NUC_VIN, USB_VBUS, USB_3V3; TRK_FUSED, TRK_VIN, TRK_VCC, TRK_5V, TRK_3V3, SENS_VIN, SENS_FUSED,
  G12_IN, GATE_12V; WS1–4_PWR, WS1–4_LDO; AUX_VCC, BUCK_VCC, NVB_VCC, PW_VCC, RDY_VCC. Exempt: GND (the stuck-low
  check covers it). **[Added 2027-01-01, job 0b (c0190a3), CheckStep4V2 MUST 2]** Plus the nodes as stiff as a rail
  once shorted: the zener-clamped P-FET gates (MOD_PG, CON_PG, SW_G, PS_G, RP_GATE, PRE_G, TRK_PG, SV_G, BRK_PG) and
  their drivers' drain nodes (MOD_DRV, CON_PGD, PRE_DRV, SW_DRV, TRK_DRV, 47k from the gates), the coil clamp nodes
  (BRAKE1–4_CL, CON_CL), the buck SW and BOOT nodes, ARM_A and TRIP_A (10k from 24 V), PRE_ON, SW_ON_K, WS1–4_FBT and
  WS1–4_SIG. K1_HOLD and K1_COIL_HI are held against every rail above a logic level.
- **The list test (test_railgap case 22):** it exports the schematic's netlist and fails if any net with a power_in or
  power_out pin, any net on a fuse's pad (F parts), or any Power or Field24 net on the board is on neither list.
  Today: 50 supply nets in the netlist, 73 nets checked, none missing. Case 23 fails on a listed name that isn't a
  board net, or a net on two sides. **[Added 2027-01-01, job 0b]** `rail_rule.netlist_check` also fails on any net on a
  regulator's SW or BOOT pin, and any net joined to a listed rail through a zener or a resistor of 100k or less,
  unless it's listed or exempt by name with a reason in the file. 141 nets flagged, none missing. 64 logic-rail
  pull-ups are exempt by one written rule (LOGIC_PULL_EXEMPT), **a decision for you**. Cases 25 and 26 take names
  off the lists and expect the test to name them.
- **Copper:** pads, tracks, vias and zone fills on all four layers. On an inner layer only the rail's pours and
  tracks count: two vias near each other are the same gap on every layer, so they count once, on the outer layers.
  Inner layers give 0 spots today (the In1/In2 pours keep 0.5 mm).
- **Waiver:** only where the point of closest approach lies within 0.4 mm of the safety net's own pad and of the
  rail's own pad, and those two pads are adjacent pins of one part (centers within 1.25 × the pad's nearest
  neighbor). 28 hits are waived today, on 11 pairs (listed in the README). A track running past a non-adjacent
  rail pin isn't waived (test cases 9–11). **[Corrected 2027-01-01, job 0b (32024e2), CheckStep4V2 MUST 3]** That
  waived too much. Now a waiver needs the two pads' own edge gap under 0.3 mm, waives only down to that gap, and
  judges each run along its length (0.05 mm steps), so only the part inside the zone is waived. Waived spots are
  gated like spots. 3 are left (U601, U602, U719, at 0.150 mm); JP801, U717, U710, U703, U1702, U1706 and R613 are
  spots now.
- **Count gate:** a spot is one (safety net, rail, layer) cluster of hits within 2 mm. check_routing fails if a spot
  isn't in `Scripts/railgap_baseline.tsv` (same pair and layer, within 1 mm of the baseline spot's box) or if there
  are more spots than the baseline has. A job that clears spots writes a shorter baseline, reviewed in its diff.
  **[Added 2027-01-01, job 0b (dc31f18), CheckStep4V2 MUST 4]** A matched spot also fails if its gap shrinks by more
  than 0.005 mm, it gains hits, or its box grows by more than 1 mm on a side.
- **Router:** route_board closes the band both ways, for tracks (grown by the net's own half-width, so a 1.0 mm
  Power track keeps the gap as well as a 0.2 mm one) and vias, with a 0.4 mm own-pad waiver for tracks only. So no
  run in step 4 can add a spot except inside that waiver, where the check's count gate still catches it.
  **[Corrected 2027-01-01, job 0b, CheckStep4V2 MUST 3]** The count gate didn't catch it: the router's allowance
  (any own pad) was wider than the check's. Now the router waives only the pads the check waives, and there only
  down to the pads' own gap (test_railgap case 32), and waived spots are gated too.
  `--norailgap` turns it off; the replay scripts in `Scripts/hand/` now carry it, so they replay the copper they made.
- **Spots today (0846f3d):** 99, 88 stuck high and 11 stuck low. The checker counted 84 stuck high without DRV_RUN
  (my 81 without its 7), and 17 stuck low (my 11): the clusters differ (mine are per layer, 2 mm) and JP801's
  CHARGER_PRESENT/GND pins are waived as adjacent pins (the designed override). Listing:
  `Exports/RobotBoardV1-MainBoardMerge5-Step4-2027-01-01-railgap.tsv`. **[Added 2027-01-01, job 0b]** The baseline is
  now 120 spots (108 stuck high, 12 stuck low) plus 3 waived spots: 123 rows, same file. The 17 from the wider rail
  list are MOD_PG 9 (all in job 2's area: DRV_RUN, ESTOP_OK, H7_NRST 3, HOLD_CH 2, K_BUF, NRST_PULL), ARM_A 2, SW_G 2,
  WS2_FBT 2, TRIP_A 1 and CON_PG 1; the tighter waiver adds 4 (DRV_RUN/3V3_PERIPH at U1706, K_SCH/3V3 at U703,
  STR_IN/MOD_3V3 at R613, CHARGER_PRESENT/GND at JP801).

## 4. The per-job gate table (MUST 5)

Each job is one commit and runs `chk8.sh <job> <previous board>` (scratch; the same checks as step 3's chk6/chk7,
plus RAILGAP and PROTECTED). A job keeps its result only if every gate holds; otherwise it stops and comes to you.
**[Added 2027-01-01, job 0b, CheckStep4V2 MUST 5]** The table is now a file, `Scripts/gate_baseline.tsv`, and
`Scripts/gate_check.py <log prefix> [--full]` checks every row against the job's logs and exits 1 on any miss (a
failed gate, a missing log or an unknown row); chk8.sh ends with it. The copper diff is `Scripts/copper_diff.py`
(tracks, arcs, vias, pads, footprint position/rotation/side/library id, zone outlines and stored fills), failing on
any net outside `--allow` or any moved part. `Scripts/test_gates.py` shows a moved part, a new spot and a worse spot
each fail. RAILGAP's row is now 123 (120 + 3 waived), test_railgap's 38.

| Gate | 0846f3d baseline | Rule for every job |
|---|---|---|
| DRC errors | 0 | 0 |
| DRC unconnected | 144 | no more |
| DRC via_dangling | 5 | no more (job 1 takes it to 3) |
| ISLANDS (stuck connections) | 144 on 96 nets | no more |
| JOINED | 21 | no more, and no new name |
| PADLESS / ONE / VIP / R3 / R5 / WIDTH | 0 each | 0 |
| FANOUT (released) | 61 of 61 joined, 0 open | 0 open |
| RAILGAP | 99 spots | no new spot; count no higher (the baseline file only shrinks) |
| PROTECTED | MOTOR_BUS 215 items, MOTOR_BUS_IN 37, TRK_FUSED 40, hashes in the base file | byte-identical |
| check_placement | PASS | PASS |
| check_ripold (the 8 earlier runs, `--fanout`) | PASS | PASS |
| test_railgap / test_r5 | 24 / 12 | all |
| test_route_rules / test_ripold / test_fixwidths | 41 / 14 / 3 | all (run when route_board or the rules change) |
| Canary | PASS | PASS |
| Copper diff against the previous job | — | only the job's nets changed |
| **Spread (jobs 2–4, new):** check_spread.py | written in job 2, before any move | decoupling: see below |

**The 1.0 mm escape lane is dropped as a promise.** It becomes an aim: job 2 adds `check_spread.py`, which reports
each listed IC's courtyard gap to each neighbor (courtyard polygons from pcbnew's GetCourtyard, edge to edge), and the
gate is only that no gap in the job's area gets smaller than at 0846f3d and none falls under 0.25 mm (check_placement
keeps the 0.3 mm board-edge rule and courtyard overlap). V1's "the 0.5 mm spacing" was wrong: check_placement has no
such rule, and the DRU's 0.5 mm courtyard rule is for QFN, DFN and SON parts only.

**Decoupling within 1.5 mm is kept, with a check.** check_spread.py finds each capacitor with one pad on a listed IC's
supply pin net and the other on GND, within 3 mm of that pin today, and measures pad edge to pin pad edge. Gate: no
more than 1.5 mm, or no worse than at 0846f3d where it's already over (listed, not hidden).

## 5. The spots, and which job fixes each

99 spots, grouped by area (the listing has every one). **Pack-voltage and 24 V spots come first** in each job:

**[Added 2027-01-01, job 0c, CheckJob0b MUST A1] First on the list, before the rows below:**

| Spot | Gap (mm) | Where | Job |
|---|---|---|---|
| **K_BUF–CON_G** | 0.214 | F.Cu, track to via, (147.80, 181.61) | **first**: a short closes the contactor whenever K_BUF is high. Outside job 2's area; a small job of its own before job 2's moves, or job 2's first step: **the lead's call** |
| DRV_HELD–TRIP_K | 0.188, 0.284 | D714.1 (177.43, 112.62); Q715.3 (177.24, 116.74) | 2 (the middle box) |
| K_BUF–OPT_B | 0.185 | R763.1, (132.67, 145.58) | 6 (the K1 cluster), unless the lead brings it forward |
| DRV_RUN–OPT_B | 0.222 | B.Cu, (141.62, 154.78) | 6 |

| Spot | Gap (mm) | Where | Job |
|---|---|---|---|
| HOLD_IN–MOD_VIN | 0.155 | R1704.1, (204.65, 143.10) | 2 |
| ESTOP_OK–MOD_VIN | 0.190 | (200.13, 142.78) | 2 |
| K_BUF–MOD_VIN | 0.183 | (196.28, 141.90) | 2 |
| DRV_RUN–MOD_VIN (2), –MOD_FUSED (2) | 0.181–0.191 | (187.7–198.8, 142.1–143.5) | 2 |
| H7_NRST–MOD_VIN | 0.200 | Q1501.3, (190.58, 136.23) | 2 |
| HOLD_CH–MOTOR_BUS | 0.288 | (183.48, 121.53); HOLD_CH's via moves | 2 |
| K1_HOLD–PACK_PROT | 0.292 | K1.8, B.Cu, (117.20, 168.71) | 6 |
| H7_HB–SENS_FUSED, K1A_H7–SENS_VIN | 0.187, 0.188 | F2001.2; (202.31, 88.70) | 4 |
| DRV_RUN–CON_AUX_RAW (2), STR_OK–CHAIN_K | 0.281, 0.282, 0.281 | (142.9–146.3, 148.5–152.9); (132.58, 117.13) | 6 |

SENS_VIN and SENS_FUSED at pack voltage: ASSUMED from "the 100 V-rated sensor feed" (checker); I haven't traced them.
**[Corrected 2027-01-01, CheckStep4V2]** Not assumed: the checker traced both to pack voltage. They stay on the list.

| Area (KiCad mm box) | Spots (low) | Job |
|---|---|---|
| DriveEnable (x 200–250, y 120–155) | 12 (2) | 2 |
| The middle (x 150–200, y 112–150): DRV_RUN's pack spots, HOLD_CH, K_BUF's B.Cu run, DRV_HELD | 18 (2) | 2 for the pack spots and HOLD_CH; 6 for the rest |
| SafetyBus (x 150–200, y 150–190): ESTOP_SENSE/GND | 3 (3) | 3 |
| ESP32 (x 200–250, y 50–95) | 4 (0) | 4 |
| The K1 cluster (x 120–150, y 125–175) | 18 (1) | 6 |
| The watchdog and reset area (x 113–141, y 95–118) | 19 (0) | 6 |
| The H7 socket side (x 250–340, y 75–160) | 15 (0) | 6 |
| Elsewhere (ESTOP_SENSE, WS1_LDO beside H7_HB/K1A_H7, MB_SEL, QST_G, K1_HOLD) | 10 (3) | 6 |

**Length (NIT 1):** the union of safety track inside 0.3 mm of a rail was 60.5 mm on V1's list (the checker's
figure; V1's "about 70 mm" double-counted), and 82.5 mm on the checker's final list. On V2's 35 nets and V2's rails,
by the checker's `rail_gap_union.py` (no waiver; it holds K1_HOLD and K1_COIL_HI against every rail, so a little
high): **100.0 mm**, after job 1 (job 1 changed no spot). The stuck-low spots aren't in that figure.

If a spot can't be fixed without breaking another rule, I list it with the reason and it stays in the baseline.

## 6. The BRAKEn_SNS lane (job 5), corrected (MUST 6)

The checker's measurements (the straight line from board (15.8, 24.4) to R917 (137.0, 123.5), a 4 mm band):
- **Length** 157 mm.
- **Nets in the band:** 50 on F.Cu; 40 on B.Cu with vias counted (V1 said 34).
- **Power crossings, in order (nine):** F BRAKE_PWR, F PACK_PROT, B MOTOR_BUS, B CHAIN_K, B DIS_D, B CON_AUX_RAW,
  B SW_24V, F MOTOR_BUS, B PACK_PROT. V1 left out PACK_PROT (on both layers), SW_24V and CON_AUX_RAW. With F.Cu pads
  at both ends that needs exactly 4 vias per net: the whole budget, no slack.
- **Safety nets in the band:** it clips the north edge of the K1 logic cluster: ARMED_L, K1_COIL_LO, K1_ON, K1_Q2,
  K1_Q4, K_BUF, K_SCH, START_GATE, START_GATE_N and WDT_OK on F.Cu. **These aren't ripped.** The lane crosses them on
  the other layer (B.Cu there), and RAILGAP's band doesn't apply to it (BRAKEn_SNS isn't a rail).
- **MOTOR_BUS** is crossed only by a layer change (section 2); PACK_PROT, CHAIN_K and the rest aren't ripped either:
  only signal copper inside the corridor is.

**The corridor study compares three corridors** (scratch, light, route_dial with the nets forced into a 6 mm band),
scored on length, Power crossings, vias, and safety nets touched:

| Corridor | Length | Power crossings | Vias | Safety nets touched | Other |
|---|---|---|---|---|---|
| Straight line | 157 mm | 9 | 4 (no slack) | the K1 cluster's north edge (10 nets) | — |
| Bend via board (100, 70) | 161 mm | 7 | EST 4 | passes the watchdog nets (WDT_*, H7_HB area) | — |
| Bend via board (50, 95) | 170 mm | not counted yet (40 nets in the band on F.Cu, 31 on B.Cu) **[Corrected, job 0b: 15 crossing events, PUMP_LO on both layers]** | EST 4 **[Corrected: ≥ 8 layer changes]** | only K_BUF and K1_COIL_HI | the pump pours to cross |

My lean (EST, before the study): the (50, 95) bend. It's 13 mm longer but still under 180 mm, and it touches the
fewest safety nets. The pump pours (PUMP_LO, PUMP_PWR) are Power copper, so each is a layer change, and the study
has to show it fits 4 vias. If no corridor meets 180 mm and 4 vias, I stop and bring the numbers.

**[Corrected 2027-01-01, job 0b, CheckStep4V2 MUST 6] The lean is the (100, 70) bend, not (50, 95).** The checker's
count along each path (`corridor_seq2.py`, F.Cu ends, on cae9a4b): straight 156.6 mm, 9 Power crossings, 3 greedy
layer changes plus the ends; (100, 70) 160.8 mm, 7 crossings, 3 plus the ends; (50, 95) 170.0 mm, 15 crossing
events, **at least 8 layer changes**. The (50, 95) route crosses the PUMP_LO pour on **both** F.Cu and B.Cu (31–39 mm
along the path), which no layer change gets past, and there are no inner tracks, so its "EST 4 vias" was wrong.
(100, 70)'s cost is the watchdog nets (WDT_*, the H7_HB area), crossed on the other layer, not ripped. The study
still runs before job 5 and decides; if (100, 70) doesn't meet 180 mm and 4 vias, I stop and bring the numbers.

## 7. The spread (jobs 2–4)

As V1 section 3, with these changes:
- **NIT 7:** the three areas hold 52 of the 144 stuck islands (SafetyBus 27, DriveEnable 5 plus 11 next door, ESP32 9).
- **NIT 8:** U504 and its row (R407, R408, R513, C504, R1903, R510, R512, R518–R521) move in job 4 only.
- **NIT 9, the method:** V1 didn't state how it measured courtyard gaps (ASSUMED: to the outer edge of the courtyard
  lines, so the line width on each side), and its figures run about 0.10 mm smaller than the checker's polygon gaps (U1702–R1704 0.51 against
  0.61). From job 2, every gap is by polygon (pcbnew GetCourtyard, edge to edge), in check_spread.py.
- **Job 2 first brings you the scratch result** (the DriveEnable moves and their `--only` run) before anything is
  applied, since it's the first part move on this branch.
- **Job 2's pack-voltage spots first** (section 5): the U1702 group moves out of the pocket between MOD_VIN's run and
  PACK_PROT's band, and DRV_RUN's run along MOD_VIN/MOD_FUSED is re-routed 0.3 mm off. MOD_VIN and PACK_PROT don't
  move; HOLD_CH's via does.

## 8. Jobs 0 and 1: done

**Job 0 (62fb652, logs 26eb225):** rail_rule.py, RAILGAP and PROTECTED in check_routing, the band in route_board,
test_railgap.py (24 of 24), `--norailgap` in the replays, the README's rule notes. No copper changed; every gate at
its 0846f3d baseline, test_route_rules 41/41, test_ripold 14/14 and test_fixwidths 3/3 with the band on.

**Job 1 (pruning), changed from V1 after a scratch trial:**
- N_UARTB_RX's spare anchor via (327.825, 132.225): `prune_dangling.py`, as planned (1 via out, 2 short links to its
  old centre, where its two tracks still meet).
- N_UARTA_RX's (327.825, 119.575): **not** prune_dangling. Its track runs through J1504.4's pad, so prune_dangling
  took the whole 35 mm branch in scratch and opened J1504.4. `Scripts/hand/merge5_step4_uarta.py` takes the via and
  moves the track's west end 2.5 mm east, to inside the pad.
- **The MOD_3V3 "stub" stays: V1 was wrong.** Its via at (299.775, 132.575) touches U1505.14's F.Cu track
  mid-segment, so it's a real layer change and the only joint for 31 of MOD_3V3's 39 pads. prune_dangling only
  looks at track ends, so in scratch it split the net (unconnected 144 → 146). The tool now carries a warning.
- DRC via_dangling 5 → 3. N_PWM4, N_CAN_RX and N_ENC1_B are left, as on f2429f9: not in job 1, not looked at.
- Replay: `Scripts/hand/run_merge5_step4.sh`.

**The gates after jobs 0 and 1** (logs `Hardware/V1/Exports/RobotBoardV1-MainBoardMerge5-Step4-2027-01-01-Job0-*`
and `-Job1-*`):

| Gate | 0846f3d | Job 0 | Job 1 |
|---|---|---|---|
| DRC errors / unconnected | 0 / 144 | 0 / 144 | 0 / 144 |
| DRC via_dangling | 5 | 5 | 3 |
| Unrouted length (DRC ratsnest) | 7,385 mm (step 3's figure) | 7,382 mm | 7,383 mm |
| ISLANDS / JOINED | 144 on 96 / 21 | 144 on 96 / 21 | 144 on 96 / 21 |
| PADLESS, ONE, VIP, R3, R5, WIDTH | 0 | 0 | 0 |
| FANOUT | 61 of 61, 0 open | same | same |
| RAILGAP | (99, the baseline) | 99, new 0 | 99, new 0 |
| PROTECTED | base | unchanged | unchanged |
| check_placement / canary | PASS / PASS | PASS / PASS | PASS / PASS |
| check_ripold (8) | PASS | PASS | PASS |
| test_railgap / test_r5 | — / 12 | 24 / 12 | 24 / 12 |
| test_route_rules / test_ripold / test_fixwidths | 41 / 14 / 3 | 41 / 14 / 3 | not rerun (no code change) |
| ERC / check_netlist / test_pin_rules | 1 / 0 / 107 | 1 / 0 / 107 | not rerun (no schematic change) |
| Copper diff | — | 0 nets | N_UARTA_RX, N_UARTB_RX only |

The 7,382 against step 3's 7,385 mm on the same copper is a measuring difference (step 3's figure came from another
run of the script, ASSUMED a different ratsnest pairing); job 1 adds 1 mm (ASSUMED: J1504.4's ratsnest line starts from the
trimmed track: a guess, not traced).

## 9. Jobs and estimate

| # | Job | Board change | Heavy runs | EST |
|---|---|---|---|---|
| 0 | The rules and tests | none | none | done |
| 1 | Pruning | 2 vias out, 1 track trimmed, 2 links | none | done |
| 2 | check_spread.py; DriveEnable spread, the pack-voltage spots first; HOLD_CH's via | parts move | one `--only` run | 3.5 h |
| 3 | SafetyBus spread | parts move | one `--only` run | 3 h |
| 4 | ESP32 spread (U401's west row, U504 and its row, U2008) | parts move | one `--only` run | 2.5 h |
| 5 | The BRAKEn_SNS lane: the three-corridor study, then the lane | a corridor ripped and re-routed | the study, one `--only` run | 4 h |
| 6 | The spots left (about 60, EST), most needing your go | nudges, via moves, short re-routes | one or two `--only` runs | 5 h |
| 7 | The full suite, the report, the replay | none | the suite | 1.5 h |

Total EST 20–25 h from here, about 6 h of it heavy runs (nice 20, one at a time). Each part move, each move of
floored or guarded copper, and each `--only` run needs your go, as in V1. No wide router run.

## 10. Job 0b: done [Added 2027-01-01, after CheckStep4V2]

Code and text only; no part moved and no copper changed (copper_diff against job 1's board, c90d833: 0 nets,
0 footprints). One commit per item:

| Item | Commit | What |
|---|---|---|
| MUST 1, the PE6 text | 0331da7, 85e804d | README lines 876–930 and 1672, Step3's bullets; then Firmware's merge (bdf36b7) and the K1-drop cost corrected on the netlist |
| MUST 2, the rail list | c0190a3 | The clamped gates, drain nodes, SW/BOOT, ARM_A/TRIP_A and more; the widened list test (cases 22, 25, 26) |
| MUST 3, the waiver | 32024e2 | Pads' own gap only, the run judged along its length, the router's allowance matched, waived spots gated (cases 9–11, 27–32) |
| MUST 4, the count gate | dc31f18 | A matched spot fails on gap −0.005 mm, more hits or a box 1 mm bigger (cases 33–37); a pad-cache fix (id() of SWIG proxies) |
| MUST 5, gate enforcement | 595df00 | gate_baseline.tsv, gate_check.py, copper_diff.py, test_gates.py (10 cases) |
| MUST 6, the lane | this commit | Section 6: the lean is the (100, 70) bend; sections 3–5 marked |

**The new baseline:** 120 spots (108 stuck high, 12 stuck low) plus 3 waived spots (U601, U602, U719 at 0.150 mm),
123 rows in `Scripts/railgap_baseline.tsv`. Against the old 99: +17 from the rail list (MOD_PG 9, all in job 2's
area; ARM_A 2; SW_G 2; WS2_FBT 2; TRIP_A 1; CON_PG 1) and +4 from the tighter waiver (U1706, U703, R613, JP801).

**The gates** (`Exports/RobotBoardV1-MainBoardMerge5-Step4-2027-01-01-Job0b-*`, `gate_check --full`): PASS on all 24
rows. DRC 0 errors, 144 unconnected, 3 via_dangling; ISLANDS 144 on 96, JOINED 21, no new name; PADLESS, ONE, VIP,
R3, R5, WIDTH 0; FANOUT 0 open; RAILGAP 123, new or worse 0; PROTECTED unchanged; check_placement, the 8
check_ripold runs and the canary PASS; test_railgap 38/38, test_r5 12/12, test_route_rules 41/41, test_ripold
14/14, test_fixwidths 3/3, ERC 1, check_netlist 0, test_pin_rules 107/107, test_gates 10/10.

**Found by the new copper diff:** job 1's commit (c90d833) also changed the stored fills of the In1 GND plane and
the In2 3V3 pour (each +3.3 mm², the same on both; consistent with the removed vias' antipads filling in, ASSUMED,
not traced). **[Corrected 2027-01-01, CheckJob0b NIT 7: traced by the checker, not assumed.]** Each plane gained two
1.451 mm discs (the 0.45 mm via plus 2 × 0.5 mm zone clearance) at the two removed vias, N_UARTB_RX (327.825,
132.225) and N_UARTA_RX (327.825, 119.575): +3.318 mm² each, nothing removed. The old diff (moved.py) didn't look at fills, so section 8's "N_UARTA_RX, N_UARTB_RX only" missed them.

**Open for you:** LOGIC_PULL_EXEMPT in `rail_rule.py` (64 logic-rail pull-ups exempt from the list test by one
written rule; ASSUMED acceptable), and the WSn_FB exemption rests on an ASSUMED 1.2 V TPS7A4001 reference.
