# MainBoardFreeroute2: Freerouting on the stuck signal nets (2027-01-01)

*Board builder, for the lead. A scratch experiment on branch `MainBoardFreeroute2`, from `d37f9de`. Not for merging. Times are Mountain.*

## The short version

- Freerouting 2.6.0 joined **32 of the 142 stuck joins it was given, on 25 nets**. It made no net worse, and it added no copper anywhere else.
- Stuck joins (ISLANDS) went from **144 on 96 nets to 112 on 87 nets**. DRC unconnected went from 144 to 112. The unrouted straight-line length went from **7,383 mm to 6,445 mm**.
- The cost was 350 tracks (1,833 mm) and 103 vias. Nine of the 25 nets are long or use many vias: 8 are marked review and 1 is marked hold (see the harvest list). Judge them before copying.
- **The gate suite:**
  - With the allow list of only the 25 routed nets, gate_check FAILs on two rows: copper_diff and test_gates. The other 22 of 24 rows pass.
  - copper_diff fails because six other nets' zone fills changed: 3V3, 3V3_PERIPH, GND, PUMP_LO, PUMP_PWR and SW_24V. No track, via, pad or zone outline of those nets changed. The fills changed only because new vias and tracks cut into them on refill.
  - test_gates fails only because it needs a passing log set, and copper_diff made this one fail.
  - With those six fill-only nets also allowed, as copper_diff's own notes say a refilling job must, all 24 rows PASS, including test_gates at 10 of 10.
- **One fill change is real and the gates don't catch it. It comes from PF_AT_LIM_N.** Its route crosses three power pours on B.Cu:
  - the PUMP_LO pour loses 39 of its 149 mm² (26 %);
  - the SW_24V pour splits into two islands;
  - the PUMP_PWR pour loses 3.5 mm².

  I moved PF_AT_LIM_N from the harvest list to "hold".
- The result board is not meant to go onto the main line whole. It is a **harvest list**: each net's new copper passed every gate. It can be copied net by net with `Scripts/freeroute2_harvest.py`. As a spot check, I copied PF_AT_LIM_N alone onto d37f9de's board with that script. It passed DRC and check_routing there, but it cut the same pours.
- Three Freerouting rounds took about 1 h 47 min of routing (47, 32 and 29 min). The whole job ran from 11:22 to 15:35: the rounds, then the final gates (about 1 h 30 min on a busy Mac at nice 20). Round 3 gained only 3 joins, so I stopped there.

## Before and after

| | d37f9de | Round 1 | Round 2 | Round 3 (result) |
|---|---|---|---|---|
| ISLANDS (stuck joins) | 144 on 96 nets | 127 on 94 | 115 on 89 | **112 on 87** |
| DRC unconnected | 144 | 127 | 115 | **112** |
| Unrouted length (straight lines) | 7,383 mm | 7,168 mm | 6,733 mm | **6,445 mm** |
| Nets with new copper | 0 | 15 | 23 | **25** |
| New copper | | 104 tracks, 360 mm, 26 vias | 276 tracks, 1,185 mm, 69 vias | **350 tracks, 1,833 mm, 103 vias** |
| Freerouting's own count (all nets, see below) | | 519 to 493 | 504 to 488 | 491 to 488 |
| Freerouting time | | 46 min 53 s | 31 min 50 s | 28 min 39 s |

Each round's numbers are measured after the clean-up and the quick gates (DRC and check_routing). Unrouted length is the sum of the straight-line lengths of DRC's unconnected items (`Scripts/freeroute2_unrouted.py`). Freerouting's own "unrouted" count includes the nets I told it to ignore, because those nets got no contact helpers. It is not comparable with ISLANDS.

**Joined: 25 nets got better (32 joins). Worse: none.** Four of them (H7_PWM_L, PR_DIR_R, SW_DRV2, WS4_E) are JOINED names: nets that were whole on 03c9070 and had come apart since. No old track or via is missing from the result board.

## The harvest list

Every net below passed every gate in the result board, with all 25 nets together (copper_diff with the fill-only nets allowed; see the gate table). Each cut-and-keep rule in the clean-up is between one new item and old copper, or between two new items. So one net alone on d37f9de's board can only be cleaner. I checked that once, with PF_AT_LIM_N alone on d37f9de's board. DRC showed no new category; R2, R3, R5 and VIP were 0; RAILGAP had no new or worse spot; PROTECTED was unchanged; and ISLANDS was 141 (3 joins). The pour loss was the same as on the result board.

"Review" marks a route over 180 mm or with more than 4 vias. Those are the lead's step 4 limits for the BRAKEn_SNS nets. I use them here only as a flag: no BRAKEn_SNS net is on the list.

| Net | Joins (stuck before to after) | New tracks | Length | Vias | Layers | Round | Flag |
|---|---|---|---|---|---|---|---|
| CHG_E | 1 (2 to 1) | 3 | 2.5 mm | 0 | F.Cu | 2 |  |
| CK_DIV | 1 (3 to 2) | 1 | 2.9 mm | 0 | F.Cu | 1 |  |
| DSE_INT | 4 (5 to 1) | 34 | 107.7 mm | 12 | B.Cu+F.Cu | 1+2 | review |
| EXP_ENC2_B | 1 (1 to 0) | 27 | 73.8 mm | 6 | B.Cu+F.Cu | 2 | review |
| EXP_PWM1 | 2 (3 to 1) | 4 | 9.7 mm | 0 | F.Cu | 1 |  |
| H7_PWM_L | 1 (1 to 0) | 35 | 289.0 mm | 16 | B.Cu+F.Cu | 3 | review |
| MB_DIV | 1 (4 to 3) | 1 | 1.8 mm | 0 | F.Cu | 1 |  |
| MB_M | 1 (2 to 1) | 1 | 1.9 mm | 0 | F.Cu | 1 |  |
| OLED_SDA | 1 (1 to 0) | 11 | 48.3 mm | 1 | B.Cu+F.Cu | 2 |  |
| ONB_SNS | 1 (1 to 0) | 35 | 211.7 mm | 8 | B.Cu+F.Cu | 2 | review |
| PF_ATL | 2 (3 to 1) | 40 | 320.5 mm | 14 | B.Cu+F.Cu | 1+3 | review |
| PF_AT_LIM_N | 3 (3 to 0) | 36 | 292.8 mm | 7 | B.Cu+F.Cu | 2 | **hold**: cuts the PUMP_LO, SW_24V and PUMP_PWR pours |
| PR_ATL | 1 (2 to 1) | 15 | 24.5 mm | 3 | B.Cu+F.Cu | 1 |  |
| PR_DIR_R | 1 (1 to 0) | 14 | 37.7 mm | 5 | B.Cu+F.Cu | 1 | review |
| PR_VREF_R | 1 (2 to 1) | 4 | 31.2 mm | 0 | F.Cu | 1 |  |
| QST_G | 1 (3 to 2) | 5 | 7.8 mm | 2 | B.Cu+F.Cu | 2 |  |
| RBR_E | 1 (2 to 1) | 1 | 2.2 mm | 0 | F.Cu | 1 |  |
| REGEN_R_A | 1 (3 to 2) | 2 | 2.3 mm | 0 | F.Cu | 1 |  |
| RS_D | 1 (1 to 0) | 30 | 220.9 mm | 14 | B.Cu+F.Cu | 3 | review |
| SCL | 1 (4 to 3) | 1 | 2.2 mm | 0 | F.Cu | 1 |  |
| START_E | 1 (2 to 1) | 1 | 2.1 mm | 0 | F.Cu | 1 |  |
| SW24_BUF | 1 (2 to 1) | 6 | 14.0 mm | 1 | B.Cu+F.Cu | 2 |  |
| SW_DRV2 | 1 (1 to 0) | 27 | 83.4 mm | 10 | B.Cu+F.Cu | 2 | review |
| WS1_F | 1 (2 to 1) | 4 | 4.6 mm | 0 | F.Cu | 1 |  |
| WS4_E | 1 (1 to 0) | 12 | 37.8 mm | 4 | B.Cu+F.Cu | 1 |  |

**Short and safe (16 nets, 72 tracks, 196 mm, 11 vias):** CHG_E, CK_DIV, EXP_PWM1, MB_DIV, MB_M, OLED_SDA, PR_ATL, PR_VREF_R, QST_G, RBR_E, REGEN_R_A, SCL, START_E, SW24_BUF, WS1_F, WS4_E. Ten of them are one to four F.Cu tracks, under 32 mm, with no via; the other six have at most 4 vias and 48 mm. These are the best candidates.

**Review (8 nets):** DSE_INT (12 vias), EXP_ENC2_B (6 vias), H7_PWM_L (289 mm, 16 vias), ONB_SNS (212 mm, 8 vias), PF_ATL (321 mm, 14 vias), PR_DIR_R (5 vias), RS_D (221 mm, 14 vias), SW_DRV2 (10 vias). They pass every gate, but they are long detours across the board, and they take routing room other stuck nets may need.

**Hold (1 net):** PF_AT_LIM_N. It passes every gate, but it eats 26 % of the PUMP_LO B.Cu pour and splits the SW_24V B.Cu pour. The WIDTH gate checks tracks, not pours, so no gate catches this. It needs a route that stays out of the pump pours.

**copper_diff, one net at a time:**
- The 11 F.Cu-only nets with no via change nothing but their own net: CHG_E, CK_DIV, EXP_PWM1, MB_DIV, MB_M, PR_VREF_R, RBR_E, REGEN_R_A, SCL, START_E and WS1_F.
- A net with vias also changes the In1 GND and In2 plane fills, where its vias cut antipads. That is expected for any via, and the net must be allowed as a fill-only change.
- Only PF_AT_LIM_N touches an outer pour (`Exports/MainBoardFreeroute2-rounds/fill_changes.txt`).

To harvest: `$PY Scripts/freeroute2_harvest.py <result board> <d37f9de board> <main-line board> <out board> NET,NET,...`. It copies only those nets' new tracks and vias, refills zones, and moves or deletes nothing. If the main line has moved on since d37f9de, the copied copper can clash with new copper there. Run the full gates on the output every time.

## Gate table (result board against d37f9de's baseline)

`sh Scripts/hand/chk_freeroute2.sh Final <d37f9de board> full <the 25 nets>`, then `gate_check.py --full`. Logs are `Exports/RobotBoardV1-MainBoardFreeroute2-2027-01-01-Final-*`.

| Gate | Baseline (d37f9de) | Result, only the routed nets allowed | Result, fill-only nets also allowed |
|---|---|---|---|
| drc_errors | 0 | ok, 0 | ok, 0 |
| drc_unconnected | 144 | ok, **112** | ok, 112 |
| drc_via_dangling | 3 | ok, 3 | ok, 3 |
| drc_categories | lib_footprint_mismatch, unconnected_items, via_dangling | ok, lib_footprint_mismatch 19, unconnected_items 112, via_dangling 3 | ok |
| islands | 144 | ok, **112** | ok, 112 |
| joined | 21 names | ok, **17**, no new name | ok |
| zero_lines (PADLESS, ONE, VIP, R3, R5, WIDTH) | all 0 | ok, all 0 | ok |
| fanout | 0 open | ok, 0 | ok |
| fails | only ISLANDS, JOINED | ok | ok |
| railgap | 123, new or worse 0 | ok, 123, new or worse 0 | ok |
| protected | 3 nets, hashes bee328e5e84b, 0f279f87ad76, c9a0790e8cda | ok, unchanged | ok |
| check_placement | PASS | ok, PASS | ok |
| check_ripold | 8 PASS | ok, 8 PASS | ok |
| canary | PASS | ok, PASS | ok |
| test_railgap | 38 | ok, 38, 0 wrong | ok |
| test_r5 | 12 | ok, 12 of 12 | ok |
| copper_diff | PASS | **MISS**: 3V3, 3V3_PERIPH, GND, PUMP_LO, PUMP_PWR, SW_24V not allowed (fills only); 0 parts moved | ok, PASS |
| test_route_rules | 41 | ok, 41 of 41 | ok |
| test_ripold | 14 | ok, 14 of 14 | ok |
| test_fixwidths | 3 | ok, 3 of 3 | ok |
| erc | 1 | ok, 1 | ok |
| check_netlist | 0 | ok, 0 problems | ok |
| test_pin_rules | 107 | ok, 107 of 107 | ok |
| test_gates | 10 | **MISS**: 7 wrong; each case also saw the copper_diff miss | ok, 10 of 10 |
| **gate_check** | | **FAIL** (copper_diff, test_gates) | **PASS** (24 rows) |

- The first column's logs are `Exports/RobotBoardV1-MainBoardFreeroute2-2027-01-01-Final-*`.
- The second column's logs are the same set with only copper_diff rerun, then test_gates and gate_check: `...-FinalFills-*`.
- copper_diff -v shows that each of the six nets changed only fill hashes: In1 GND plane, In2 GND power strip, In2 3V3, In2 3V3_PERIPH, and the PUMP_LO, PUMP_PWR and SW_24V pours.

## What I did

1. **Export (`Scripts/freeroute2_prep.py`).**
   - Of the 96 incomplete nets (144 joins), 94 nets (142 joins) were targets.
   - PRE_G and TRIP_A were left out: they are on rail_rule's rail list.
   - No other stuck net fell into an excluded group. The script still checks every exclusion: PROTECTED nets (MOTOR_BUS, MOTOR_BUS_IN, TRK_FUSED), Power class and p10/p20, guarded nets, WSn_PWR, floored nets, the rail list, plane and supply nets, and any width class other than sig, hz or f2.
   - All existing copper is exported as `(type protect)`. Every non-target net is in an ignored class.
   - Target nets get 0.15 mm tracks and the 0.45/0.2 mm via, with the netclass clearances. There are 18 class-to-class rules:
     - 1.0 mm from switch nodes;
     - high-Z nets 1.0 mm from Power;
     - aggressors 0.65 mm from guarded nets;
     - SAFE_HIGH and SAFE_LOW nets 0.31 mm from rails and from GND (RAILGAP).
   - Split-sensitive nets may route on F.Cu only.
   - Keep-outs Freerouting can't see itself:
     - via keep-outs round every drilled pad, for hole to hole. The committed script also keeps a via's hole 0.30 mm off other plated-pad copper, but I added that after round 3 had started, so no round used it. The clean-up checks it.
     - copper keep-outs round NPTH holes;
     - the In2 voids, as via keep-outs along split-net B.Cu tracks, in 0.5 mm pieces;
     - inner thermal spokes;
     - the Nucleo keep-outs: a 2.2 mm circle round each of the five H1503 standoff holes;
     - from round 2 on, a via keep-out on every target net's own SMD pad, because Freerouting 2.6.0 put vias on pad edges with `via_in_pad=false`.
   - Keep-outs that existing target-net copper would break are shrunk or dropped (32 dropped). Freerouting treats a contact at a pre-existing violation as missing.
   - To let Freerouting reach old copper mid-track, 32 short 0.1 mm helper links are added. They are deleted after the import.
2. **Run (`Scripts/freeroute2_run.sh`).** One pass per round at nice 20, with `max_threads=2`, fan-out off, the optimizer off, and via-in-pad off.
3. **Import and merge (`Scripts/freeroute_import.py`, `Scripts/freeroute2_merge.py`).**
   - New items on target nets are copied onto the round's start board.
   - Freerouting's stubs on ignored nets are dropped: about 2,900 items a round.
4. **Clean (`Scripts/freeroute2_clean.py`).**
   - New copper is found by comparing with d37f9de. Only new copper is ever deleted.
   - A whole new piece of copper is cut if any of these flags it:
     - DRC (any violation but unconnected and library mismatch);
     - check_routing's R2, R5 or a new RAILGAP spot;
     - its own checks: R3, VIP, hole to hole, and via hole to PTH copper.
   - Then each piece is kept only if it joins islands that are not already joined. A shortest-tree prune removes detours, loops and stubs.
   - Dead ends and copper lying wholly on old copper of the same net are deleted.
   - With `--prev`, an earlier round's checked copper is never cut.
5. **Rounds.** Each round started from the last round's cleaned board. I stopped after round 3, which joined 3 more (115 to 112).

## What failed or was skipped, plainly

- **The strict gate table FAILs** (copper_diff and test_gates). The cause is only the fill changes on six nets that weren't routed. It passes with those nets allowed as fill-only. See the gate table.
- **PF_AT_LIM_N's pour damage is not caught by any gate.** I found it by looking at why copper_diff flagged PUMP_LO, PUMP_PWR and SW_24V. It is still on the result board, marked hold.
- **Quick-gate DRC in scratch folders also showed 17 lib_footprint_issues.** That is a scratch-only effect of running outside the project. The final DRC in the worktree has only the baseline categories.
- **Round 1 had 7 VIP cuts.** Freerouting put vias touching SMD pads even with `via_in_pad=false`: CHG_E, PF_AT_LIM_N (2), OLED_SDA, SW24_BUF, QST_G and DISP_DC. From round 2, the export adds SMD-pad via keep-outs. All but DISP_DC were routed cleanly in round 2.
- **DISP_DC was routed and then cut twice.** Its 214 mm route had a via 0.277 mm (hole to copper) from J2107 pin 5's inner-layer copper. The rule is 0.30 mm. DRC found it in round 2 (8 hole_clearance errors). I added the PTH-copper spacing to the clean-up and to the export. Round 3 had already started, from round 2's first clean board, which still had that route. So round 3 saw DISP_DC as joined and didn't try it again, and its clean-up cut the same route. DISP_DC is not on the harvest list. A round with the fixed export might route it.
- **Round 2's export** was made from round 1's first clean-up (13 nets). I then fixed the clean-up's contact model, which added PR_ATL and WS4_E to round 1. Round 2 re-routed those two nets. The merge and the next clean-up removed the copies. The result is not affected, but rerunning `Scripts/hand/run_freeroute2.sh` will not give byte-identical rounds.
- **Freerouting reports about 1,090 pre-existing clearance violations** in every export. I didn't sort them. They are the existing copper as the DSN's rules see it. Freerouting routes on regardless, but it may have avoided room it could have used.
- **Left to route: 112 joins on 87 nets.** That includes all four BRAKEn_SNS nets and the 17 JOINED names. For the rest, Freerouting found no path in three passes, or its path was cut or joined nothing (about 125 pieces a round).
- **I didn't try:** more passes per round, the optimizer, or a round with the fixed PTH-copper export.

## Files

On branch `MainBoardFreeroute2`, in `Hardware/V1/`:

- `RobotBoardV1.kicad_pcb`: the result board (d37f9de plus the 25 nets' new copper).
- The scripts:
  - `Scripts/freeroute2_prep.py`, `freeroute2_run.sh`, `freeroute_import.py` (from c46f02e, unchanged);
  - `freeroute2_merge.py`, `freeroute2_clean.py`, `freeroute2_nets.py`, `freeroute2_unrouted.py`, `freeroute2_harvest.py`;
  - `Scripts/hand/run_freeroute2.sh` (one round, end to end) and `Scripts/hand/chk_freeroute2.sh` (the gate table).
- The logs:
  - `Exports/RobotBoardV1-MainBoardFreeroute2-2027-01-01-Final-*`: the gates, with only the routed nets allowed;
  - `Exports/RobotBoardV1-MainBoardFreeroute2-2027-01-01-FinalFills-*`: the same set, with copper_diff, test_gates and gate_check rerun with the fill-only nets allowed;
  - `Exports/MainBoardFreeroute2-rounds/fill_changes.txt`: the fill areas before and after, and the new copper inside the pump and SW_24V pours;
  - `Exports/MainBoardFreeroute2-rounds/spotcheck-PF_AT_LIM_N/`: the one-net spot check;
  - `Exports/MainBoardFreeroute2-rounds/`: each round's prep, Freerouting, import, merge and clean logs, and its per-net table.

Scratch (not committed; a reboot may clear it): `/private/tmp/claude-501/s/859286711241/scratchpad/fr2/` holds each round's DSN, SES and boards.
