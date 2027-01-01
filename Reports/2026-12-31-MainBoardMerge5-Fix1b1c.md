# MainBoardMerge5, steps 1b and 1c (2026-12-31)

*Board builder, for the ElectricalTeam lead. Branch MainBoardMerge5, worktree
`/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5`. Step 1b is the seven fixes from the checker's
`2026-12-31-CheckMerge5.md`. Step 1c is the CHG_E pull-up from `2026-12-31-CheckH7ShimAnswers.md`, board problem 1.
Coordinates are KiCad mm (board mm + 50) unless marked "board mm". Zio (step 2) has not started.*

## 1. Results

| | 8e4ecd2 (Finish4) | 62900ae (Merge5) | **1b + 1c** |
|---|---|---|---|
| DRC errors (clearance, width, silk, …) | 0 | 0 | **0** |
| DRC unconnected | 228 | 227 | **226** |
| DRC via_dangling / lib_footprint_mismatch | 18 / 19 | 18 / 19 | **18 / 19**, the same |
| DRC schematic parity | 0 | 0 | **0** |
| Stuck islands (check_routing) | 167 on 112 | 166 on 111 | **165 on 110** (PWM_L joined) |
| JOINED / FANOUT / PADLESS | 28 / 4 / 4 | 28 / 4 / 4 | **28 / 4 / 4**, the same |
| R3 / R5 / ONE / VIP | 0 | 0 | **0** |
| WIDTH (77 floored nets) | 0 | 0 | **0** |
| Power nets at F103 and F1101 | 1.0 mm | 0.55 mm (84 + 10 + 23 mm) | **MOTOR_BUS_IN 1.0 mm (all 32 segments), MOTOR_BUS 1.0 mm (all 189), TRK_FUSED 1.4 mm** |
| Unrouted, straight line (DRC pairs) | 8,545 mm | 8,395 mm | **8,392 mm** |
| ERC | 1 (U302/U303) | 1 | **1**, the same |
| check_netlist | 0 | 0 (1,017 parts, 583 nets) | **0** (1,017 parts, 583 nets) |
| test_pin_rules | | 105 of 105 | **107 of 107** (2 new must-fail cases) |
| safety_diagram | | 0 problems | **0 problems** |
| check_placement | PASS | PASS | **PASS** |
| test_route_rules / test_r5 / test_ripold | 41 / 12 / 14 | 41 / 12 / 14 | **41 of 41 / 12 of 12 / 14 of 14** |
| test_fixwidths (new) | | | **3 of 3; on 8e4ecd2's code 2 of 3, exit 1** |
| check_ripold | | run10, run11 PASS | **PASS, all 7 (run10 with its self-test, run11, R1, R1b-b, R2c, R2e, R3)** |
| Canary (JLCPCB rules) | PASS | PASS | **PASS** |

Nothing got worse. The stuck list is 62900ae's less PWM_L, net for net. Every check ran on the final copper. The last edit, R1528's Role and note fields, changed no copper (checked
item for item), and DRC ran again after it: 0 parity issues.

## 2. Step 1b

### 1. Power copper at F103
- **F103** goes back to its 8e4ecd2 spot, (66, 138). 8e4ecd2's MOTOR_BUS_IN trunk goes back at 1.0 mm, 88.7 mm,
  and the 0.55 mm MOTOR_BUS and MOTOR_BUS_IN copper comes out.
- **Fuse copper** (Bel 0679L note and README :395, about 5 mm at each pad), F.Cu pours, priority 7, solid pads:
  - MOTOR_BUS_IN at F103.1: x 59–64.6, y 134–139.6 (5.6 × 5.6 mm).
  - MOTOR_BUS at F103.2: x 66.6–69.8, y 132–140.5 (3.2 × 8.5 mm, 27 mm²). GATE_12V runs just east, so it's
    narrower than 5 mm and longer instead. The area is there; the shape isn't square.
- **MOTOR_BUS's via** at (68.92, 139.93) touched F103's larger 2410 pad 2 (VIP). It moved to (68.50, 140.45),
  0.475 mm clear, with a 1.0 mm F.Cu stub into the pad.
- **U724's 3V3** was in MOTOR_BUS_IN's old corridor. Its spur came out. A via to In2 isn't possible: the In2 3V3
  plane starts at x 114, and the trunk walls in U724's pocket. So its 3V3 is R1's route, 166 mm long, narrowed to
  0.25 mm with 0.6/0.3 vias (U724 draws ≤ 7 mA). The last link, from C210.1's small pour to the In2 via at
  (117.67, 73.38), also carries that pour's share of the net, so it stays at 0.55 mm and 1.2/0.6 vias. Two tiny loop
  segments went to 0.40 mm (the loop floor). **It's long:** a later pass could shorten it.
- **Widths now:** MOTOR_BUS_IN 90.8 mm, every segment 1.0 mm; MOTOR_BUS 355.7 mm, every segment 1.0 mm. TRK_FUSED is
  1.4 mm on its F1101.2 → Q1101.3 path; its only thinner copper is a 2.05 mm branch at 0.55 mm and a 0.28 mm bit at
  0.20 mm to D1101.1, Q1101's 15 V gate clamp (microamps). SAFETY_24V, CHAIN_K, STOP_RET and CON_LO are all 1.0 mm.

### 2. TRK_FUSED
TRK_FUSED (F1101.2 → Q1101.3) is now **1.4 mm with four 1.2/0.6 vias** (router job R1b-a, "0 groups still short").
Only the Q1101.3 sense track stayed. PACK_PROT's dead end near there came out (two vias and links).

### 3. route_width.py NET_AMPS
Each fuse's pads and nets are sized to its **trip** current, from the datasheet on file:

| Fuse | Part | Sized to | Source |
|---|---|---|---|
| F102 | LUTE 2512L100/60QR | 1.8 A (1.0 A hold) | Datasheets/LUTE-2512L-viaLCSC.pdf p.1 |
| F103 | Bel 0679L2000-01 (one-time) | 2.0 A, its rating (carries 100 % ≥ 4 h, opens at 200 % ≤ 5 s) | Datasheets/BelFuse-0679L-Series.pdf p.1–2 |
| F701 | LUTE 1812L100/60GRW | 1.8 A (1.0 A hold) | Datasheets/LUTE-1812L-viaLCSC.pdf p.1 |
| F702 | LUTE 1812L020/60GR | 0.4 A (0.2 A hold) | Datasheets/LUTE-1812L020-viaLCSC.pdf p.2 |
| F1101 | LUTE 2920L200/60GR | 4.0 A (2.0 A hold) | Datasheets/LUTE-2920L-viaLCSC.pdf |
| PACK_PROT basis | | 5.3 A (real load + F1101 just under its 4 A trip), EST | route_width.py :110 |

New in FUSE_TRIP; pad_amps uses it. Five 330R LED feeds (R701, R410, R713, R2149, R2151) got REF_AMPS entries at
0.01 A. test_route_rules cases 16 and 30 now read the PACK_PROT basis from route_width, not a fixed 4.30 A.
WIDTH re-run: 0.

### 4. Silk (F.Silkscreen, 0 silk DRC items)

| Item | Where | Note |
|---|---|---|
| JP701 outline + cut mark | box (133.95, 125.30)–(136.55, 128.70), 0.15 mm; ticks at y 127.00, x 132.85–133.65 and 136.85–137.65 | the stock footprint's own box sits inside it, so it reads as a double box |
| JP701 ref | "JP701" at (134.50, 130.75) | 3.8 mm from the jumper |
| JP701 label | "JP701: / CUT + FIT Q704 / = HW CHG LOCK" at (154.00, 131.50), 1.0 mm text | **19.3 mm east:** nothing that size fits nearer |
| JP702 ref, label | "JP702" at (115.75, 117.50), 90°; "3V3 \| AND \| CHG" at (120.00, 125.50), 0.7 mm wide | 5.4 mm away |
| JP801 ref, label | "JP801" at (215.75, 103.25); "CHG OVR: / bridge = no charger" at (208.50, 109.25), 90°, 0.7 mm wide | 8.2 mm away |

- **JP701 didn't move.** It stays at **(135.25, 127.0), rotated 90°**, board mm (85.25, 77.0): 0.9 mm from U719's
  pins 7–8. East is blocked by K1_Q3's via at (136.6, 126.6) and a power diagonal. That's the spot for the Owner's
  review guide and the bring-up notes.
- CON_DLY runs under JP701 on B.Cu. An F.Cu cut doesn't reach it.

### 5. Field24 (the off-board 24 V raw input nets)
- **Netclass Field24:** 0.25 mm clearance, 0.20 mm track, 0.6/0.3 vias. **[Corrected, step 2 text fixes]** Only
  the clearance is enforced. The routed Field24 copper is 0.15 mm with 0.45/0.2 vias (the router's `--small`
  sizes, the same as Default). DRC doesn't treat class widths as minima. Its 12 nets: START_SUP, START_SUP2,
  ESTOP_SNS_RAW, BUMP1_IN, BUMP2_IN, CON_AUX_RAW, AUX_SUP, SS_LED_A, ES_LED_A, ST_LED_A, BMP1_LED_A, BMP2_LED_A. It
  is in the `.kicad_pro`, route_board, layout_placement, build_layout and check_netlist (the netlist must export all
  12 as Field24; the Merge5 netlist now fails with 12 NETCLASS lines).
- **Not one run.** The brief said one `--only --ripold` run. It took three:
  1. **R2c:** the 12 nets plus the thin chains along CON_AUX_RAW's old line, which can't keep it at 0.25 mm (ripchains,
     980 items of 19 nets: BUS_GOOD_BRK 117, CHG_INH_RAW 63, CHG_OK 13, CK_DIV60 1, CON_G 45, DRV_RUN 34,
     ESTOP_SENSE 36, ES_LED_D 7, K1_COIL_SENSE 25, K1_Q4 49, K1_SENSE 3, MDDS_OE_N 33, ONB_N 50, ONB_OK 82,
     PR_PWM_R 150, PWM_L 105, RDY_CK 62, RDY_MB 25, TMR_RC 80), with `--ripold=1.0 --ripmax=2`. All joined except
     CHG_INH_RAW (J801.1) and PR_PWM_R (R1817.2). Its ripold was undone.
  2. **R2e:** their old pieces that clear everything went back (195 items), and a run joined the rest. Its ripold kept
     ONB_N and PR_PWM_R, routed again. Dangling stubs came out.
  3. **R3:** BMP2_LED_D again: its old track ran 0.20 mm from D2133.1, now a Field24 pad.
- **What moved:** the 19 chain nets above (all joined again), ONB_N and PR_PWM_R by R2e's ripold, and BMP2_LED_D.
  **[Added, step 2 text fixes]** Also START_RAW: it was ripped out of the TRK_FUSED corridor (38 items out) and
  re-routed by job R1 (12 in; 62.8 → 62.3 mm). Its one old open, at R703.1, is unchanged.
  Net for net, the stuck list is the same as 62900ae's, less PWM_L (now joined).
- DRC shows no clearance error with Field24's 0.25 mm in force, so START_SUP no longer runs within 0.25 mm of
  CON_AUX_RAW or anything else.

### 6. The fix_widths test
`Scripts/test_fixwidths.py <board> [NET] [--scripts=DIR]`. It narrows SENS_VIN's longest track to 0.15 mm, stubs
`_cell_ok` (no room to widen) and `route_net` (adds one track, then reports a failure), and runs fix_widths once.
It asserts that only the original copper remains and that the WIDTH failure is still reported.
- **Current code:** 3 of 3 ok, exit 0. "101 items before, 101 after: 0 extra, 0 missing"; the log shows "the failed
  re-route's 1 new items taken out".
- **8e4ecd2's code** (`--scripts=` a git archive of 8e4ecd2): case 2 BAD, "101 items before, 102 after: 1 extra",
  exit 1. So the test catches the old bug.
- Logs: `-1c-2026-12-31-test_fixwidths.txt` and `-test_fixwidths_8e4ecd2.txt`.

### 7. The report text
`Reports/2026-12-31-MainBoardMerge5.md` now has [Corrected] markers at the guard claim (with the 109 items by
net), the 296 vs 303 count, "No safety-chain part moved" (R772 and R410 moved), the "necks" line and JP701's
"nothing over it" (CON_DLY).

**The other 1b hand steps' ripping:** the TRK_FUSED corridor took out 240 items of BUS_LOW, ESOK_IN, ESTOP_OK,
ESTOP_SENSE, POR_OK, PR_VREF_L and REGEN_F_A, all joined again. POR_OK came back from R1's copper, and ESTOP_OK
is hand-routed (U1701.4 → via (219.60, 168.75) → B.Cu → via (212.40, 160.98) → its old diagonal).

## 3. Step 1c: a break on CHG_E reads "charger in"

**The change:** R1528 (role R_CHG_E_PU, same designator) is 100k from CHG_E to **always-on 3V3**, not GND.
- `design.py`: CHG_E leaves the pull-down loop; the pull-up takes its place in the loop, so it keeps R1528.
- `check_netlist.py`: the charger-path rule admits `res("CHG_E", "3V3")`; a new rule requires exactly one 100k from
  CHG_E to 3V3 (R_CHG_E_PU) and none to GND or MOD_3V3.
- `test_pin_rules.py`: two must-fail cases, 105 (R1528 back to GND) and 106 (R1528 on MOD_3V3). Both fail with the new
  message. The Merge5 netlist, with R1528 to GND, fails check_netlist the same way.

**Confirmed by netlist and numbers** (`design_calcs.py`; TI SN74LVC125A SCAS290T, downloaded from ti.com today,
2.67 MB, scratch only; TCA9535 SCPS201F and SN74LVC1G14 SCES218AA on file):

| Case | Result |
|---|---|
| Charger absent: U801 low → R803 10k → CHARGER_PRESENT → R1552 0R → CHG_E ← R1528 100k ← 3V3 | **0.30 V** typ; 0.47 V worst at 85 °C (3V3 3.4 V, 1 % parts, U801 VOL 0.1 V, 7 µA leakage); 0.61 V with the 125 °C leakage. **[Corrected 2027-01-01, CheckZio nit 4: with D801 at 4 µA (step 2 text fixes), the worst case at 85 °C is 0.50 V with 10 µA of leakage, and 0.60 V at 125 °C without D801 (`design_calcs.py`); the 4 µA is a typical-curve EST.]** LVC125A VIL is 0.70 V at MOD_3V3 2.3–2.7 V and 0.80 V at ≥ 2.7 V (§5.3); TCA9535 P12 VIL ~0.99 V. Reads "no charger". |
| R803 or R1552 open | CHG_E ≥ 2.49 V at 85 °C (VIH 2.0 V): **"charger in"**, so the robot refuses to arm. An open R803 also pulls CHARGER_PRESENT up, so P12 agrees. Not assured at the 125 °C datasheet leakage (0.98 V). **[Corrected, step 2 text fixes]** D801 leaks ~3–4 µA at 85 °C on Diodes' typical curve (Fig. 2), not ~1 µA. With 4 µA: the high is ≥ **2.19 V**, still over PD1's 2.0 V ("charger in", fails safe), but **not assured for U504 P12** (VIH ≈ 2.24 V), so an open R803 may leave P12 reading "no charger". Firmware's PD1/P12 disagreement check flags that, and PD1 alone still stops the robot. The worst-case low becomes 0.50 V, still under VIL. |
| **JP801 bridged** | CHARGER_PRESENT is tied to GND, and CHG_E sits on it through R1552's 0R: PD1 and U504 P12 both read **"no charger"**. The override still wins. R1528 adds 33 µA on 3V3 while bridged. |
| **Mode A** (R1552 open) | The pull-up only defines U1502's unused input. CHARGER_PRESENT and P12 are untouched. |
| **Module off** (MOD_3V3 0 V), CHG_E at 3V3 | The LVC125A's inputs take 5.5 V whatever the supply (§5.1: VI −0.5 to 6.5 V, no VCC term; "inputs accept voltages to 5.5 V"). So there's no path into MOD_3V3. **But SCAS290T has no Ioff row for this part**, so the checker's "≤ 10 µA" isn't a datasheet figure. **[Added, step 2 text fixes]** The 10 µA is the 74LVC1G125's Ioff (SCES223U). The README's "Ioff buffer" lines for the quad part now say "5.5 V tolerant inputs, no clamp to VCC", and R513's note says the 1G125 figure is a proxy; R513's 10k holds to about 80 µA of leakage. The input already saw ~3.0 V with the module off whenever a charger was in. |
| **Park current** (mode B, always-on 3V3) | **+30 µA with no charger** (3.3 V / 110k into U801's low output), ≈ +5.7 µA from the pack. 0 with a charger in (it was 30 µA then). Mode-B total: **47.2 µA typ, 58.7–76.0 hot** (was 41.5 / 53.0–70.3). Typical is still under 60 µA; the 5 µA-hot case is now 58.7. |

**Still open:** an open U1502 pin-9 joint floats the input. No pull on CHG_E fixes that; firmware comparing PD1 with
P12 does.

**The board:** R1528's pad 2 fan-out (a 0.4 mm F.Cu stub to a 0.45/0.2 via at (319.975, 99.375), used only by that
pad) changed from GND to 3V3. The via lands on the In2 3V3 plane. No copper moved. The footprint got its new Role
and note fields (DRC parity). README's charger section item 3 and the design.py note explain it.

## 4. Files
- `Hardware/V1/Scripts/hand/run_merge5_1b.sh`: the replay, 14 steps (13 for 1b, then 1c).
- Hand scripts in `Hardware/V1/Scripts/hand/`: `merge5_fix1b_power.py`, `merge5_fix1b_f103via.py`, `widen.py`,
  `merge5_fix1b_trk.py`, `ripchains.py`, `merge5_fix1b_estopok.py`, `merge5_fix1b_3v3thin.py`, `restore_clear.py`,
  `prune_dangling.py`, `merge5_fix1b_silk.py`, `merge5_fix1c_r1528.py`.
- `Hardware/V1/Scripts/test_fixwidths.py` (new); `route_width.py`, `route_board.py`, `layout_placement.py`,
  `build_layout.py`, `check_netlist.py`, `test_pin_rules.py`, `test_route_rules.py`, `design.py`,
  `design_calcs.py`.
- Logs: `Hardware/V1/Exports/RobotBoardV1-MainBoardMerge5-1b-2026-12-31-*` (router runs, silk, ripchains) and
  `-1c-2026-12-31-*` (every check on the final board, the netlist, ERC, the safety diagram).

## 5. Next
Step 2 (Zio) waits for your answer. Keep MOTOR_BUS, MOTOR_BUS_IN and TRK_FUSED off its `--only` list.
