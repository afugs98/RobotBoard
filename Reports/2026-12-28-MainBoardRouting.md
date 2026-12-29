# Main board V1: routing (MainBoardRoute, 2026-12-28/29)

**Routing is not finished. Not for fab.** DRC lists **308 unconnected items** out of the board's 2,216 connections: the 61 Zio socket stubs that wait on purpose, and **230 stuck islands on 153 nets** that the router could not join (DRC counts pad-to-item pairs, so its total is a little higher than 230 + 61). All of R5's guarded nets and the WSn_PWR nets are routed. check_routing: R2, R3, R4, R5, WSn_PWR and FANOUT all 0. DRC: 0 clearance, 0 short, 0 schematic-parity; besides the unconnected items it has 3 starved thermal reliefs (not fixed), 17 anchor vias dangling by design and 19 deliberate footprint mismatches (section 6). The router's retry options didn't close the rest (section 5): on two signal layers, with the agreed 0.2 mm tracks and 0.6 mm vias, this board is past what this grid router can finish. Section 8 gives the options.

No fab files were made, as the brief says.

- **Branch:** `MainBoardRoute`, worktree `/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardRoute`, from a35c030. Pushed to origin after each working step, as the lead asked on 12-28 at 18:28.
- **Routed board:** `Hardware/V1/RobotBoardV1.kicad_pcb` at 27e0d92 (scripts at a0cdd41 plus `route_repair.py`, 99b5b28).
- **Copper drawing:** `2026-12-28-MainBoardRouting.svg`, next to this report (F.Cu and B.Cu with the outline, top view, KiCad's colors).
- **Coordinates** are board mm (KiCad = board + 50).

## 1. What was asked, and what's done

| Lead's item | State |
|---|---|
| Checker carry-over: an In2 web round each split net's via antipad | Done (ab6cd97). `split_via_ring` closes an `IN2_SLIVER` (0.30 mm) ring past the antipad to other nets' vias. Routing found it must close the net's own vias too (913ea43, section 4). |
| Checker carry-over: two test_r5 cases | Done (ab6cd97). GUARD_ESC's size (an aggressor meeting a guarded track 0.6 mm from the pad outline fails; at 0.3 mm it's waived) and the aggressor track's own-pad waiver (fails at w1 + 0.65, waived at w1 + 0.35). **test_r5: 12 of 12.** |
| Zio socket fan-out zones, as a router keep-out plus a check | Done (4996b9e), section 3. check_routing FANOUT: 0 copper inside, 61 deferred stubs, 0 without an end point. |
| Route in the lead's order | Done, with three order changes the route forced (section 2). |
| Every net routed except the deferred stubs | **No:** 230 islands on 153 nets stuck (section 5; full list in `Exports/RobotBoardV1-MainBoardRoute-2026-12-29-stuck.tsv`). |
| DRC clean apart from the stubs' unconnected items | **No:** 308 unconnected (the stubs plus the stuck islands). 0 clearance, 0 parity. 3 starved thermal reliefs are errors still open (section 6). |
| check_routing all 0 | **Yes:** R2 0, R3 0, R4 pass (7 thermal vias under each wheel LDO, each PTC on its pour), R5 0 (19 points waived at own pads, the rule's normal waiver), WSn_PWR 0, FANOUT 0. |
| test_r5, test_pin_rules, check_netlist, ERC, canary | test_r5 12 of 12; test_pin_rules 38 of 38; check_netlist 0 problems; ERC 1 (the usual U302/U303 tie, unchanged); canary PASS. |
| Reproducible from the committed scripts | Yes, section 9. |

## 2. The order used

The lead's order was power and pours, then R5's guarded nets, then the rest of the safety chain, then everything else. The full routes forced three changes, all in `group()` in `route_board.py`:

1. **WSn_PWR first of all** (F.Cu only, no vias, all short). Routed after the power tracks, or after the guarded nets, 2–3 of the 4 failed; first, all four join and the guarded nets still go round them.
2. **R5's guarded nets next, before the power tracks and plane vias.** In the lead's order (after the power tracks and the ~1,000 GND/3V3 plane vias), K1A_H7, H7_HB, H7_NRST (2 islands) and K_BUF failed even on the fresh-model retry: an F.Cu-only net with no vias can't get through a field of plane vias. After the power tracks but before the plane vias, K1A_H7, H7_HB and H7_NRST still failed. On the empty board they all join. Within them: the short local nets first (WDT_AC, WDT_B, HEARTBEAT_SEL, NRST_PULL, K1_ALLOW, M_HB, M_K1_ALLOW, M_NRST), then K1A_H7, then H7_HB, H7_NRST and K_BUF. Before that last split, WDT_AC (4.2 mm tree) went 19.7 mm round H7_HB, which had taken the gap between R604 and C601.
3. **Then the lead's order:** Power-class tracks (group 0: BRAKE_PWR, CHAIN_K, MOTOR_BUS, PACK_PROT, SW_24V, …); the plane vias and supplies (group 1); the safety sheets (watchdog, safety chain, charge inhibit, brakes, driver enable: group 2, which takes in the K1 coil chain, the stop loop and the charger window); analog (group 3); everything else (group 4).

K_BUF fails its first try every run (U1505.9) and joins on the guarded retry.

## 3. Zio socket fan-out zones (deferred stubs)

- **Zone:** each socket's body (its two pad rows ± 1.27 mm, ASSUMED: a 2.54 mm socket body) plus `FANOUT_MARGIN` **1.2 mm**. The router treats it as a keep-out for every net's tracks and vias (`_fanout`), and check_routing's FANOUT section tests every track, via and outer-layer pour fill against it.
- **Why 1.2 mm, not 3–4 mm:** the placement is final, and the series 330Rs' socket-side pads sit 1.34–1.6 mm from the bodies (their far pads ~3.0–3.25 mm). A 3–4 mm zone would swallow the 330Rs, so no socket net could end at a pad of its series resistor as the lead asked. 1.2 mm still covers a socket move of about 1 mm.
- **Zones (board mm):**

| Socket | x | y |
|---|---|---|
| J1502 (CN7) | 232.40–239.88 | 79.25–107.05 |
| J1503 (CN8) | 278.12–285.60 | 75.19–97.91 |
| J1504 (CN9) | 278.12–285.60 | 34.55–75.05 |
| J1505 (CN10) | 232.40–239.88 | 34.55–80.13 |

- **End points:** 61 stubs on 60 nets (M_KBUF has a pad on J1504 and one on J1505; GND pads go to the In1 plane). Each end point must be outside that pad's own socket zone and within 5 mm of the pad (`FANOUT_NEAR`, 88b07ac). **43 end at a pad** ≤ 1.0 mm outside the zone (`FANOUT_END`), almost all the series 330R's socket-side pad. **18 end at a via:** N_I2C2_SDA at its own routed via 0.57 mm out, and 17 at an **anchor via** 0.4–2.5 mm outside (`ANCHOR_REACH`), placed before anything else routes: MOD_3V3, NUC_VIN, N_BUMP1, N_BUMP2, N_CAN_RX, N_CAN_TX, N_ENC1_A, N_ENC1_B, N_ENC2_A, N_ENC2_B, N_PWM1, N_PWM4, N_TOUCH_INT, N_UARTA_RX, N_UARTA_TX, N_UARTB_RX, N_UARTB_TX. Each socket net is routed from its end point outward.
- **Deferred stubs: 61**, one per socket pad with a net (M_KBUF's two count once each, the GND pads are on the plane). The full list with each end point is in `Exports/…-check_routing.txt` (FANOUT lines). Three of the guarded nets are stubs only: M_HB (J1505.23 → R1506.1), M_K1_ALLOW (J1505.33 → R1568.1) and M_NRST (J1503.5 → R1511.1); they have no routed copper yet.
- **check_routing FANOUT:** 0 copper of other nets inside a zone, 0 routed stubs, 61 deferred, 0 without an end point.
- The 17 anchor vias show in DRC as `via_dangling` (connected on one layer only) until the stubs are drawn.

## 4. What the router learned on the way (all committed, each in its own commit)

| Commit | Change | Why |
|---|---|---|
| ab6cd97 | `split_via_ring`; two test_r5 cases | The checker's carry-overs. |
| 4996b9e | Fan-out zones, anchors, deferred stubs, FANOUT check | The lead's (Wags's) socket item. |
| 8e11882 | Guarded nets first; `PIN_COST` (1.6× within 0.8 mm of other nets' pads); `--ripup=N`; `route_stats.py` | Guarded nets failed after the plane vias. Supply tracks hugged pin rows (U1601) and closed the pins' escape. |
| d148ab2 | WSn_PWR first; `--first=<file>`; 4M search budget for Power-class nets | WSn_PWR failed after the guarded nets. MOTOR_BUS_IN's 1 mm track ran out of the 1.5M budget even on the empty board and necked to 0.4 mm. |
| 118b6f1 | `--small` (experiment only, off by default) | To measure how much is geometry (section 8). |
| 9dbed87 | `route_stuck.py` | Lists what's left from the board itself. |
| fc191aa | R2: split-track guard sized for the 0.8 mm power via; split-via ring closed to own vias. R3: Power-class tracks and vias keep 1 mm from high-Z copper. Grid margin 0.02 → 0.03 mm; denser line-of-sight check | check_routing on the first full route of the committed order: R3 on 15 nets, R2 on 5 tracks; DRC: 3 clearance hits (0.01–0.05 mm) and a mask bridge at pads. After: R3 2, R2 1, DRC 0 clearance. |
| 913ea43 | R3 exemption per net (only the part's own power nets); split-net via-spacing retry (own vias ≥ 1.95 mm apart) | R3: PACK_PROT passed R413's MOTOR_POWER_SENSE pad (the part carries MOTOR_BUS). R2: VREF09's two vias 1.7 mm apart left an unfillable In2 web. |
| 22fb125 | R5's short guarded nets first | WDT_AC went 19.7 mm round H7_HB (tree 4.2 mm). Now 2.5 mm. |
| b51fc5d | No own-pad relief in the R3 band round high-Z pads on power parts | One R3 hit left: a MOTOR_BUS via 0.5 mm from R774's RDY_CK pad. |
| 88b07ac | Fan-out end points per socket pad | check_routing showed M_KBUF's J1505.4 against R1570.1 by J1504; its real end point is R1566.2. Same 17 anchors. |
| a0cdd41 | Where two R3 bands overlap, only the power nets both parts carry stay exempt | Route I still had the R774 hit: an overlap had become "exempt for own pads" for every net. |
| 99b5b28 | `route_repair.py` | Route J had one DRC clearance hit: a long smoothed U0TXD segment on B.Cu 0.134 mm from a GND via at (141.7, 7.6), rule 0.150. The script deletes each segment DRC names in a clearance violation; `--only=U0TXD` re-joined it under the normal rules. Nothing waived. The cause (line-of-sight smoothing rounds to the 0.05 mm grid) is still in the router. |

## 5. What's stuck, and the retry options tried

Counts from `route_stuck.py` (`Exports/RobotBoardV1-MainBoardRoute-2026-12-29-stuck.txt`, one line per island in the TSV). An island is a piece of a net that isn't joined to the rest; each one is a stuck connection.

**By group:** WSn_PWR and guarded 0; Power-class tracks 3; plane and supply nets 11; safety sheets 59; analog 27; the rest 130.

**By sheet** (an island counts once for each sheet its net touches): 15 Nucleo and its sockets 65; 16 Safety I²C bus 54; 18 Drive ports 52; 5 I/O expanders 40; 21 Nucleo power and I/O 27; 4 ESP32 25; 17 Driver enable 24; 7 Safety chain 23; 9 Brakes 22; 20 Wheel speed 18; 19 TFT 11; 12, 3 and 10 9 each; 2 5; 11 4; 1 and 6 3 each; 8 1.

**Power and supply nets not fully joined (14 islands):**

| Net | Stuck pad(s) | Note |
|---|---|---|
| MOTOR_BUS_IN | J102.1 (50.3, 149.1) | 1 mm track; fails in every run. On the empty board it joins only by necking to 0.4 mm. |
| PACK_PROT | F1501.1 (147.1, 87.5) | The Nucleo fuse's input. Fails in every run, and also in a test route with only four other Power-class nets on the board (a0cdd41). |
| SW_24V | U708.4 (31.6, 102.9) | |
| 3V3_MOTOR | R1211.2, U1203.5, C1204.1 (88–91, 32–40) | Three pads of sheet 12's buffer block. |
| MOD_3V3 | R2105.2, R2137.2 | |
| PERIPH_EN | U501.4 | |
| GND | U202.1 (45.8, 18.4) | |
| WS1_LDO–WS4_LDO | F2002.1, U2003.1, F2004.1, F2005.1 | R4 passes (each PTC's LDO-side pad is on its pour), but one pad of each net isn't joined. TO CHECK: whether a short track to the pour is all that's missing. |

**Safety-sheet nets with the most stuck islands:** SW24_SENSE 5, MDD_N 5, GATE_12V 5, RDY_MB 4, TMR_HI 3, PW_TAP 3, DRV_RUN 3, SW24_BUF, SHORT_TRIP and SHORT_OK 2 each, and 1 each on 20 more (TRIP_PRE_N, TRIP_A, SW_G, START_RAW, K1_SENSE, BUS_GOOD_BRK, CON_AUX, CMP_HOLD, …). None of R5's guarded nets is stuck.

**Where it's stuck:** the worst block is x 100–200, y 120–160 (sheet 16's I/O expander and ADC block, the safety I²C, sheets 17–18's drive-port fan-out), then the strip between the Zio sockets and sheet 21 (x 200–290), then sheet 5's expanders.

**Retry options tried (no rule waivers anywhere):**

| Run | Script state | Unconnected after the route | Notes |
|---|---|---|---|
| 1 | lead's order (4996b9e) | stopped in group 2 | K1A_H7, H7_HB, H7_NRST, K_BUF failed after the retry |
| 2 | guarded after the power tracks | stopped in group 0.5 | K1A_H7, H7_HB, H7_NRST failed |
| 3 | guarded first | 318 | pass 2 joined nothing in its first 2 groups (same model, same failures); stopped |
| 4 | + pin-row cost, `--ripup=3 --rip=1.5` (8e11882) | 323 | rip-up round 1 took out 350 paths of 179 nets round 245 open islands; after ~1 h nearly all the open nets still failed; stopped |
| 6 | + WSn first, `--first` = run 4's 158 failed nets | stopped in group 2 | 125 failed by group 2 (run 4: 23): moving the failed nets up only moves the failures |
| D | d148ab2 order, no `--first` | 312 | R3 15, R2 5, DRC 3 clearance |
| E | fc191aa | 304 | R3 2, R2 1, DRC 0 clearance |
| H | 22fb125 | 316 | R3 1, R2 0 |
| I | 88b07ac | 316 | R3 1 (RDY_CK at R774, two parts' bands overlapping) |
| J | a0cdd41, then `route_repair.py` and `--only=U0TXD` (**this board**) | 308 | check_routing all 0; DRC 1 clearance before the repair, 0 after |
| K | 761e1bd with `--small` (experiment, section 8) | 272 | not checked; not committed |

Run-to-run spread is about ±10 unconnected: any change to the order or the masks reshuffles which nets lose. More passes don't help: a second pass on the same board meets the same blockages.

**Why it doesn't close.** Of the 230 stuck islands, 130 are ordinary digital nets routed last and 86 are safety or analog nets; the busiest areas are the safety I²C/expander block and the drive-port fan-out along the bottom (x 100–200, y 120–160) and the interface strip between the sockets. Most stuck pads can get out locally (a diagnosis on run 4 found free via sites within 4 mm of most sampled ones); the search can't find a way through to the rest of their net, because every cut across those areas is full on both signal layers. That is capacity, not a rule or a bug: with 0.2 mm tracks, 0.15 mm gaps and 0.6 mm vias, two signal layers (In1 and In2 are planes) don't carry this many connections through those blocks. Layout2 on the 200 × 160 board stopped at 241 for the same reason.

## 6. DRC

`kicad-cli pcb drc --refill-zones --severity-all --schematic-parity` on the routed board (`Exports/RobotBoardV1-MainBoardRoute-2026-12-29-drc.rpt`):

| Item | Count | What it is |
|---|---|---|
| unconnected_items | 308 | The 61 deferred socket stubs and the 230 stuck islands (section 5). 65 of the items touch a Zio socket pad. |
| lib_footprint_mismatch | 19 | Deliberate and unchanged since placement (explained in the placement report). |
| via_dangling | 17 | The 17 fan-out anchor vias: connected on one layer until their stubs are drawn. By design. |
| starved_thermal | 3 | **Open errors, not fixed.** PUMP_LO pour on F.Cu reaches J1001 pad 2 with 1 spoke of 2. The In1 GND plane's spokes at J2104 pads 12 and 15 go to a small isolated plane island (EST: cut off by the vias round J2104). Both pads still have copper of their net; DRC wants the full relief. They were in every full route. |
| clearance | 0 | (1 before `route_repair.py`, section 4.) |
| schematic parity | 0 | |

## 7. Lengths, layers and vias

**R5's guarded nets, routed length against the placement tree** (placement report section 2a; the tree is the shortest tree over the pad centers, a lower bound). All on F.Cu with no vias except K_BUF (band-only, `GUARDED_2L`):

| Net | Routed (mm) | Placement tree (mm) | Routed ÷ tree | Layers, vias |
|---|---|---|---|---|
| K_BUF | 424.1 | 401.6 | 1.06 | F.Cu 245.9, B.Cu 178.2; 10 vias (allowed: GUARDED_2L) |
| H7_NRST | 247.1 | 220.4 | 1.12 | F.Cu, 0 vias |
| H7_HB | 221.8 | 185.1 | 1.20 | F.Cu, 0 vias |
| K1A_H7 | 163.8 | 141.3 | 1.16 | F.Cu, 0 vias |
| NRST_PULL | 15.1 | 16.7 | 0.90 | F.Cu, 0 vias |
| HEARTBEAT_SEL | 6.7 | 7.9 | 0.85 | F.Cu, 0 vias |
| K1_ALLOW | 3.9 | 6.1 | 0.64 | F.Cu, 0 vias |
| WDT_AC | 2.5 | 4.2 | 0.60 | F.Cu, 0 vias |
| WDT_B | 1.4 | 2.3 | 0.61 | F.Cu, 0 vias |
| M_HB, M_K1_ALLOW, M_NRST | 0 | 3.0, 3.2, 3.1 | – | socket stubs only (section 3) |

Routed below the tree means the tree is measured pad center to pad center and the track joins at the pad edge. The long four run 6–20% over the tree.

**Layer use:** F.Cu 9,333 mm of track in 11,003 segments; B.Cu 6,770 mm in 3,376 segments. In1 is the GND plane and In2 the split supply plane; no tracks on either. 58% of the track length is on F.Cu: the R5, WSn_PWR and Power-class nets keep to F.Cu, and R2 keeps split-sensitive nets off B.Cu over In2 splits.

**Vias:** 2,133 in all: 1,956 signal vias 0.6/0.3 mm, 117 power vias 0.8/0.4 mm, and the 60 that were on the placed board (24 at 0.5/0.2, 36 at 0.6/0.2, the wheel-LDO thermal vias and others). 2,073 added by the router, 17 of them the anchors.

**Necked down** (the router's fallback when the full width can't get through; widths are the classes in `CLASSES`): 3V3, 3V3_BUCK and USB_3V3 (0.2 mm instead of 0.4 mm), PACK_PROT (0.4 instead of 1.0) and SW_24V (0.2 instead of 1.0). PACK_PROT and SW_24V are the 15 A and 12 A paths: their pours carry the current, and the necked parts are the extra track links the router adds between pour islands and pads (TO CHECK by the checker: where each neck is and whether the pour alone carries the current there). 3V3, 3V3_BUCK and USB_3V3 necked from 0.4 to 0.2 mm on short links.

## 8. Options to finish (for Wags; none taken)

1. **Smaller signal geometry** where it's dense: 0.15 mm tracks and 0.45/0.2 mm vias are inside JLC's no-extra-cost rules (`RobotBoardV1.kicad_dru`: tracks ≥ 0.10 mm, vias 0.2 mm hole with ≥ 0.45 mm pad). The router has it as `--small` (signal and high-Z classes only; clearances unchanged). **Run once, as an experiment only** (scripts at 761e1bd, a35c030's board, in scratch; not committed, not checked): **272 unconnected** against this board's 308, 1,970 joined and 187 failed against 1,932 and 225, in 7,270 s. So the smaller geometry joins about 40 more connections but leaves ~210 stuck islands: it helps, it doesn't finish the board. check_routing and DRC weren't run on it (no time before the stop). It changes the agreed classes, so it's Wags's call.
2. **Finish by hand** in KiCad, a person at the screen: about 230 connections plus the 61 stubs, mostly short local joins. The team's rule is headless only, so this needs someone outside the team's tooling.
3. **A stronger router.** Freerouting (Specctra DSN in, SES out) is the usual open-source choice; it needs Java and an install on the Owner's Mac, so the Owner's yes. Not tried.
4. **Six layers** (two more signal layers): the board's cost and stack-up would need redoing.
5. **Placement moves** in the two dense blocks. The placement is final (the lead's fix-pass-3 brief), so this only if the others don't work.

## 9. Reproduce

From `Hardware/V1`, on a copy (the router saves the board in place):

```sh
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
git show a35c030:Hardware/V1/RobotBoardV1.kicad_pcb > <scratch>/RobotBoardV1.kicad_pcb   # the placed board (or build_layout.py)
cp RobotBoardV1.kicad_pro <scratch>/
nice -n 20 $PY Scripts/route_board.py --board=<scratch>/RobotBoardV1.kicad_pcb --passes=1   # ~1.75 h on this Mac (route J: 6,296 s)
$PY Scripts/check_routing.py <scratch>/RobotBoardV1.kicad_pcb
$PY Scripts/route_stuck.py <scratch>/RobotBoardV1.kicad_pcb <out>.tsv
$PY Scripts/route_stats.py <scratch>/RobotBoardV1.kicad_pcb
```

Then the repair step, on the same copy:

```sh
$K pcb drc --format json --severity-error -o <scratch>/drc.json <scratch>/RobotBoardV1.kicad_pcb
$PY Scripts/route_repair.py <scratch>/RobotBoardV1.kicad_pcb <scratch>/drc.json   # prints the --only list
nice -n 20 $PY Scripts/route_board.py --board=<scratch>/RobotBoardV1.kicad_pcb --passes=1 --only=U0TXD
```

The router has no random choices: the same scripts on the same board should give the same route. That wasn't proven with a second run (2 hours each). Repeating any of this is safe: it writes only the copy.

Checks on the committed board: `check_netlist.py` on `Exports/RobotBoardV1-MainBoardRoute-2026-12-29.net` (0 problems), `test_pin_rules.py` (38 of 38), `test_r5.py` on a35c030's board (12 of 12; it needs the placed, unrouted board), ERC (`-erc.rpt`, 1, the usual U302/U303 tie), and the canary `zsh Tools/JlcpcbRules/test/RunTest-V3.sh <scratch> $PWD/RobotBoardV1.kicad_dru` (PASS).

## 10. ASSUMED and EST

- **ASSUMED:** each Zio socket's body is its pad rows ± 1.27 mm (a 2.54 mm socket), as in check_placement.
- **ASSUMED:** 1.2 mm of fan-out margin covers the sockets moving by up to about 1 mm.
- **EST:** what `--small` would give after check_routing and DRC (section 8: 272 unconnected before any checks).
- Route reproducibility: no random choices in the code; not proven with a second run (2 hours).
