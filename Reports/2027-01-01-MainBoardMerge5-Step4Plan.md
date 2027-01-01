# MainBoardMerge5, step 4: the placement-spread plan (2027-01-01)

**[Superseded 2027-01-01 by `2027-01-01-MainBoardMerge5-Step4PlanV2.md`, after CheckStep4Plan "OK with fixes". Kept
as written; V2 lists what changed.]**

*Board builder, for the ElectricalTeam lead. A plan only: no board change. Branch MainBoardMerge5 at 0846f3d.
Coordinates are board mm unless marked KiCad mm (board mm + 50). Numbers come from today's board: the Step3 stuck
list (`Exports/RobotBoardV1-MainBoardMerge5-Step3-2027-01-01-stuck.tsv`), courtyard gaps measured with pcbnew, and
`Scripts/hand/rail_gap.py` (`Exports/RobotBoardV1-MainBoardMerge5-Step4Plan-2027-01-01-rail_gap*.txt`). EST marks
estimates.*

## 1. What step 4 does, in order

| # | Job | Board change | Heavy runs | EST |
|---|---|---|---|---|
| 0 | The rail-gap rule in check_routing, with a test; the same band in route_board | none (code) | none | 2.5 h |
| 1 | Prune the spare N_UARTA/B_RX anchor vias and the old MOD_3V3 stub | 3 items | none | 0.25 h |
| 2 | DriveEnable spread, starting with the H2 and HOLD_IN spots | parts move | one `--only` run | 2 h |
| 3 | SafetyBus spread (U1601, U1602, U501) | parts move | one `--only` run | 2 h |
| 4 | ESP32 spread (U401's west row, U504, U2008) | parts move | one `--only` run | 1.5 h |
| 5 | The BRAKEn_SNS lane | a corridor ripped and re-routed | a corridor study, then one `--only` run | 2.5 h |
| 6 | The rail-gap pass for the spots left (section 4) | nudges and short re-routes | one `--only` run, maybe two | 3 h |
| 7 | The full check suite, the report, the replay | none | the suite (about 35 min) | 1 h |

Total EST 15 h of my time, of which about 5 h is heavy runs (nice 20, one at a time, memory watched). One commit per
job with its checks, as in step 3. Each job stops if a check gets worse. I'd bring you the scratch result of job 2
before applying it, since it's the first part move on this branch.

**What needs your go:** every part move (jobs 2–5); moving floored copper (rails) and guarded copper (jobs 2, 5, 6),
within every rule, width, guard and floor, as in step 3; each `--only` run. No wide router run: each run is
`--only` on the nets of that job.

## 2. The rail-gap rule (job 0)

**Rule RAILGAP (check_routing, hard):** on the outer layers, no rail copper within 0.3 mm (edge to edge) of a safety
net's copper.
- **Safety nets:** R5's 12 guarded nets (M_HB, H7_HB, HEARTBEAT_SEL, WDT_AC, WDT_B, M_NRST, H7_NRST, NRST_PULL,
  M_K1_ALLOW, K1A_H7, K1_ALLOW, K_BUF) plus HOLD_IN and HOLD_CH. **Question for you:** add DRV_HELD, MB_SEL and
  ESTOP_OK (HOLD_IN's other inputs and output)? They'd add spots I haven't counted.
- **Rails:** 3V3, 3V3_BUCK, 3V3_MOTOR, 3V3_PERIPH, 3V3M_ESR, 5V_AUX, 5V_DISP, 5V_EXP, 5V_RLY, EXP_3V3, MOD_VIN,
  MOD_3V3, MOD_FUSED, NUC_VIN, every Power-class net (the pack and 24 V nets) and every Field24 net.
- **Copper:** tracks, vias, pads and outer pours. Inner layers are left out: a short there is a fab defect, sealed in
  the board, which the fab's electrical test (ASSUMED) catches; every guarded via would otherwise hit In2's 3V3 planes.
- **Waiver:** pin pitch only, when the rail pad and the safety pad are on the same part (e.g. WDT_B beside U601's 3V3
  pin, K_BUF beside U717's VCC pin). It waives 20 segment hits today but no whole spot.
- **Not in the DRU:** the canary requires `.kicad_dru` to match the JLCPCB master, which isn't ours, so the rule lives
  in check_routing (and route_board), not in DRC.

**Test (`test_railgap.py`, like test_r5):** on copies of the real board:
- today's board fails, with the spots listed in section 4;
- a 0.2 mm 3V3_PERIPH track drawn beside K_BUF fails, and the same track at 0.35 mm passes;
- a rail via 0.25 mm from HOLD_IN fails;
- a same-part pin-pitch pair passes (waived); the same pad pair on two parts fails;
- an inner-layer rail pour near a K_BUF via is ignored.

**Router:** a band like R5's (the rails as the "aggressors" of the 14 safety nets, gap 0.3 mm instead of R5's
clearance + 0.5 mm), so no run re-creates a spot. Both ways, as R5. Test: test_route_rules gains a case.

## 3. The spread: which parts move, how far, what's re-routed

The three areas hold 50 of today's 144 stuck islands (SafetyBus 27, DriveEnable 5 plus 11 next door, ESP32 9).
Courtyard fill is 39 % (SafetyBus) and 46 % (DriveEnable), so there is room. The aim: a 1.0 mm escape lane between
each IC's courtyard and its neighbors' (today 0.35–0.7 mm), by moving the 0805 resistors and capacitors, not the
ICs. Each move keeps check_placement's rules (courtyards, the 0.5 mm spacing, tall parts, the keep-outs). Moving a
part rips the chains on its pads (`move_part.py`); those nets are in the job's `--only` run with the stuck nets of
the area.

**Job 2, DriveEnable (board x 150–200, y 70–105).** Parts within 1 mm of their IC, and the move (EST):
| IC | Neighbors (courtyard gap, mm) | Move |
|---|---|---|
| U1702 (HOLD_IN's AND) | R1704 0.51, C1703 0.56 | the U1702 group 1.0–1.5 mm north-east, out of the pocket between MOD_VIN's run at KiCad y 143.57 and PACK_PROT's band; C1703 rotated so its 3V3_PERIPH pad faces away from K_BUF |
| U1706 | R1713 0.51, C1710 0.70 | R1713 0.5 mm off |
| U1707 | R1826 0.51, R1803 0.56, C1711 0.70 | R1826, R1803 0.5 mm off |
| U1718 | C1711 0.35, R1717 0.41 | C1711, R1717 0.6 mm off |
| U1104 | R1107 0.46, C1110 0.51 | 0.5 mm off |
| U504 | R407, R408, R513 0.36; C504, R1903, R510, R512 0.46; R518–R521 0.70 | the row 0.5–0.65 mm off (also frees EXP3_P15/17) |
Re-routed: HOLD_IN, HOLD_CH, the 3V3_PERIPH diagonal (put back, or re-routed ≥ 0.3 mm from K_BUF), K_BUF's local
branch, MB_SEL, NF_OK, TRIP_CLR_N, ESP_IO0, U0TXD, EXP3_P15/17, SCL, and every chain the moves rip (EST 25–35 nets).
MOD_VIN and PACK_PROT stay.

**Job 3, SafetyBus (board x 100–150, y 105–140).**
| IC | Neighbors (courtyard gap, mm) | Move |
|---|---|---|
| U1601 (TCA9535) | C905, D913, R1605 0.36; R1601–R1603 0.46; D912, D915 0.51; C1601, C904, R917, R919 0.70; D914 0.71 | the R16xx pull-ups off the pin rows by 0.55–0.65 mm; the BRAKEn_SNS filters (C904–C907, D912–D915, R917–R923) kept as groups, moved 0.3–0.65 mm to open the lane of job 5 into U1601's pins 17–20 |
| U1602 (ADS7828) | C1603, C1610, R1613 0.41; C1607, C1609, C1611 0.46; C1602, C1606, C1608 0.70; R1543 0.71 | the row 0.55–0.6 mm off |
| U501 (TCA9534) | R504 0.41; R752, R769 0.46; C501, C705, R714, R716 0.70; R1539 0.72 | the row 0.5–0.6 mm off |
Re-routed: the 27 stuck islands here (BRAKE_RELEASE, MDD_N, PF_/PR_REGEN_N, SAFE_SCL, the ISF/ISR and PF/PR sense
nets, PR_DIR_L/R, RS_D …) and the ripped chains (EST 40–50 nets). Decoupling caps stay within 1.5 mm of their pins.

**Job 4, ESP32 (board x 150–200, y 0–35).** U401's stuck pins (24, 27, 35, 36, 37) sit on its west row; R1548, R2001
and R419 are 0.42 mm from its courtyard, and its own fan-out boxes the row in. Move those three 0.6 mm off; U2008's
R2036, R2037 (0.51) 0.5 mm off. Re-routed: CS_E, MODEM_RX, SCL, TFT_MOSI_E, TFT_SCK_E, U0TXD, WS4/WS4_E and ripped
chains (EST 15–20 nets). The module doesn't move.

**What the spread doesn't fix:** the other 94 stuck islands (the H7 socket I/O, CK_DIV/MB_DIV, connector pins).
They're a finishing pass after step 4.

## 4. Today's rail-gap spots, and how each gets fixed (job 2 and job 6)

54 spots after the waiver (6 + 10 + 11 + 17 + 2 + 8 below); in total about 70 mm of safety track runs inside 0.3 mm of a rail. Almost all are 0.18–
0.20 mm: the router's 0.15 mm clearance plus rounding. Listed by area, worst first within each; KiCad mm.

**The H2 and HOLD_IN spots (DriveEnable, fixed by job 2's U1702 move):**
| Spot | Gap | Fix |
|---|---|---|
| HOLD_IN–MOD_VIN via and track, at R1704.1, (204.7, 143.1) | 0.155 mm; 3.7 mm of HOLD_IN inside | the U1702 group moves off the pocket; HOLD_IN re-routed |
| HOLD_IN–3V3_PERIPH via, at U1702.4, (204.4, 143.0) | 0.163 mm; 2.0 mm inside | same |
| K_BUF–3V3_PERIPH, C1703.1 and H2's diagonal, (205.0, 141.9) | 0.189 mm (C1703.1 pad; 0.185 by the checker); 3.9 mm inside | C1703 rotated or moved; the diagonal re-routed with the band |
| K_BUF–3V3_PERIPH, (208.4, 147.6) | 0.200 mm | the diagonal's lower end, same re-route |
| H7_NRST–3V3_PERIPH via, (205.4, 136.3) | 0.205 mm | via moved 0.1 mm (mvvia), or re-route |
| NRST_PULL–3V3, C504.1, (222.1, 126.8) | 0.205 mm | NRST_PULL's track re-routed off the pad (guarded: your go) |

**The K1 logic cluster (U7xx; board x 70–95, y 75–125), job 6:** K_BUF beside 3V3 at C718.1 (0.189), C741.1 (0.189),
U707.5 (0.195), U717.4 (0.216, pin pitch), U710.6 (0.299); beside 3V3_MOTOR at (140.4, 145.0) 0.183, (141.2, 132.1)
0.200, R764.1 0.236, (138.1, 152.2) 0.250; beside MOD_3V3 at (143.7, 131.4) 0.183. 10 spots, about 20 mm inside.
Fix: nudge the rail tracks 0.12 mm away where the far side has room; re-route K_BUF's branch off the two cap pads.

**The watchdog and reset area (board x 63–91, y 47–66), job 6:** WDT_B at U601.2 (0.211 after the waiver); H7_HB
beside 3V3 and MOD_3V3 at R613.1/R613.3 (three spots, 0.185–0.225) and three 3V3 track spots (0.225–0.227),
beside 3V3_PERIPH at (140.9, 98.3) 0.184; H7_NRST beside 3V3 at U603.5 (0.180) and U701.3 (0.225), beside 3V3_MOTOR
via (137.1, 115.5) 0.205. 11 spots. Fix: nudges and via moves; H7_HB (guarded, F.Cu only) moves off R613 by a short re-route.

**The H7 socket side (board x 213–283, y 29–107), job 6:** H7_HB beside MOD_3V3 at seven spots (0.180–0.200, 17 mm
inside in all: the longest run) and beside EXP_3V3 (0.185); K1A_H7 beside MOD_3V3 (0.195, 0.200); K_BUF beside EXP_3V3 on B.Cu (0.203, 0.216) and MOD_3V3 via (0.201); H7_NRST
beside 5V_DISP/5V_AUX (0.200, 0.212) and MOD_3V3 (0.197, 0.221). 17 spots. Fix: re-route MOD_3V3's run beside
H7_HB (floored 0.40 mm: your go) 0.15 mm further off; the rest nudges.

**The ESP32 area (board x 174–176, y 29–32), job 4 or 6:** H7_HB beside 3V3_PERIPH at C2017.1 (0.225) and K1A_H7
beside 3V3_PERIPH (0.200). 2 spots. Fix: in job 4's moves, or a nudge.

**The middle (board x 100–150, y 68–95), job 6:** K_BUF beside MOD_VIN (145.7, 91.8 board; 0.183), 3V3_PERIPH (three
spots, 0.200–0.280); H7_NRST beside MOD_VIN at Q1501.3 (0.200); HOLD_CH beside 3V3_PERIPH (0.198, 0.226, B.Cu vias)
and MOTOR_BUS (0.288). 8 spots. (K1_ALLOW beside 3V3 at R781.1, 0.231 mm, falls under the waiver: R781
also has a K1_ALLOW pad.) Fix: via moves and nudges.

**Pin pitch, waived:** WDT_B at U601's 3V3 pin and K_BUF at U717's VCC pin keep their pad-to-pad gaps (the part's
pitch). Their tracks still have to keep 0.3 mm beyond 1.4 mm from the pad.

If a spot can't be fixed without breaking another rule, I'd list it with the reason, as with nit 7.

## 5. The BRAKEn_SNS lane (job 5)

Your decision: the chain stays as drawn; a planned lane of about 180 mm or less, 4 vias or fewer per net, R3 kept.
- **Geometry:** the far pads (R916.2 … R922.2) sit at x 15.8, y 7.0 / 18.7 / 30.2 / 41.7; the U1601 end
  (R917–R923, C904–C907) is around (132–137, 120–124). From the middle of the far pads, the straight line to R917 is
  157 mm; each net's floor, with its leg along the pad column, is about 160–175 mm (EST). So 180 mm leaves only 5–15 %
  for detours: the lane has to run close to the straight line.
- **What's in the way:** a 4 mm band along that line holds copper of 50 nets on F.Cu and 34 on B.Cu, including
  BRAKE_PWR, CHAIN_K and MOTOR_BUS on F.Cu, and CHAIN_K, DIS_D and MOTOR_BUS on B.Cu. R3 keeps BRAKEn_SNS 1 mm from
  Power copper on the same layer, so each Power crossing is a layer change; with both layers carrying Power on the
  line, the 4-via budget allows 2 changes per net.
- **The plan:** first a corridor study in scratch (light): `route_dial.py` with the four nets forced into a 6 mm
  corridor along the line, via cost high, to find where the lane can cross Power with 2 layer changes. Then in the
  worktree: draw the four tracks as a bundle (0.2 mm, 0.3 mm apart, on F.Cu over In1 GND where it can, B.Cu clear of
  In2's splits per R2), ripping the signal copper inside the corridor, then one `--only` run re-routing the ripped
  nets (EST 40–60 nets: heavy, 30–60 min). Floored or guarded copper in the corridor: moved within the rules, with
  your go. If the 180 mm / 4-via target can't be met, I'd stop and bring the best result with its numbers.

## 6. Pruning (job 1)

- N_UARTA_RX's anchor via (KiCad 327.825, 119.575) and N_UARTB_RX's (327.825, 132.225): `prune_dangling.py` on those
  two nets (DRC via_dangling 5 → 3).
- The MOD_3V3 stub: F.Cu from R2137.2 to the via at (296.975, 132.575), then B.Cu to the via at (299.775, 132.575),
  about 7 mm of 0.40 mm rail that ends there. `prune_dangling.py MOD_3V3` takes out 9 items (found in step 3). Before
  that I'd confirm nothing on R2137.2 needed it (it's a dead end now; the checker agrees it's harmless).
- Checks: chk6 (check_routing, DRC, test_r5, placement, copper diff). Light.

## 7. Risks

- **The spread can cost islands first:** moving parts rips chains, and the `--only` runs must rejoin them. Each job
  keeps its result only if ISLANDS and JOINED don't get worse, as in step 3.
- **The rail band narrows the router's room** near the safety nets: some routes that fit today may not. The rule
  goes in first (job 0), so every later run already keeps it.
- **ChargerSoftware's parts** (Q704, R708, K1_Q3, U_AND, JP_CHG_OVR) aren't in the areas above; none moves.
- **The checker's NIT 2** (SPI3 at ≤ 12.5 MHz for the SD card until a bench read test) is for Firmware; not a board
  change.
