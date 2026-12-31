# Main board V1: Freerouting pass (MainBoardFreeroute, 2026-12-30)

**Parked 2026-12-30: not the base; finishing continues on MainBoardRouteSmall. Keep the Freerouting scripts.**

**Checked:** the checker passed ac14571 as OK with fixes, as a parked snapshot (`Jobs/2026-12-RobotBoard/Reports/2026-12-30-CheckFreeroute.md`). The text fixes it asked for are made below; the copper is unchanged.

**Routing is not finished.** Freerouting 2.6.0 closed 78 of the 243 stuck connections. **165 stuck connections on 131 nets are left**, plus the 61 deferred stubs. Everything else on the board is clean:

- DRC: 0 clearance, 0 starved thermals, 0 parity.
- check_routing: all 0, but this branch's check_routing has no ISLANDS, R4I, PADLESS or WIDTH rule. The fixed version from 8b346a4 fails this board (section 1).
- Guarded copper is identical to d18acdb, and placement is unchanged.

Two fixes from the d18acdb check came out worse. The fix took out the PACK_PROT and USB_3V3 necks, and Freerouting didn't rejoin either net:

- **PACK_PROT** is now in 4 pieces. F1101's branch (F1101, F2001, Q401, D402, R415) and F102.1 are cut off from the pack pour, and F1501.1 is still open.
- **U202.6 (USB_3V3)** is open.

The checker's net-class finding (section 5) also holds here. Several power-like nets are still 0.15–0.2 mm.

- **Branch:** `MainBoardFreeroute`, from d18acdb. Worktree `/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardFreeroute`.
- **Board:** `Hardware/V1/RobotBoardV1.kicad_pcb` at the commit named in the hand-back.
- **Exports:** `Hardware/V1/Exports/RobotBoardV1-MainBoardFreeroute-2026-12-30-*`: DRC (JSON and report), stuck list, check_routing, islands, power widths, necks, overlap widths, stats.
- **Copper drawing:** `2026-12-30-MainBoardFreeroute.svg`, next to this report. It shows F.Cu, B.Cu and the outline, top view.
- **Coordinates:** board mm (KiCad = board + 50).
- **Scratch:** every round's files are in `/private/tmp/claude-501/s/859286711241/scratchpad/fr/r2`–`r7`.

## 1. Against "done"

| Done means | Now | d18acdb |
|---|---|---|
| DRC unconnected = only the 61 deferred stubs | **No.** 228 unconnected: 63 on Zio socket pads (the 61 stubs; two socket nets also have a second island) and **165 stuck on 131 nets** | 308: 65 on socket pads, 243 stuck on 166 nets |
| 0 clearance, 0 parity, 0 starved thermals | **Yes:** 0 clearance, 0 hole clearance, 0 short, 0 parity (DRC in the worktree, with the schematic), 0 starved thermals | 0, 0, 3 starved |
| Only the known DRC leftovers | 19 footprint mismatches (known). **19 dangling vias**: the 17 anchors plus START_RAW (53.41, 149.75) and H7_PWM_R (125.37, 33.24). **1 dangling track**: EXP_PWM3 (209.68, 56.03). All three are dead ends left by the cuts in section 6 | 19, 17 |
| check_routing all 0 | **Only by this branch's version:** R2 0, R3 0, R4 pass, R5 0 (19 own-pad waivers, as before), WSn_PWR 0, FANOUT 0 (61 deferred). FAILS: none. **Caveat:** that version has no ISLANDS, R4I, PADLESS or WIDTH rule. The checker ran 8b346a4's fixed check_routing on this board: ISLANDS 167 on 133 nets; R4I fails WS1, WS2 and WS4_LDO; FANOUT 6 (socket anchor vias not on their net's main island); PADLESS 6; WIDTH fails 21 nets, with under-rated vias on 10 of them. R2, R3, R5, ONE and WSn_PWR pass | all 0 (old version) |
| Guarded and WSn_PWR nets one island each | **Yes**, all 16. The guarded copper is identical to d18acdb item for item: 892 tracks and vias, 0 missing, 0 new | yes |
| ERC 1; check_netlist 0; test_pin_rules; test_r5 | ERC 1 (U302/U303 tie); check_netlist 0 problems; test_pin_rules 38 of 38; test_r5 12 of 12 (on a35c030); JLC canary PASS | same |
| Placement unchanged | **Yes:** 1012 footprints, 0 moved, 0 extra, against a35c030 | — |
| The checker's d18acdb items | See the next table | — |

| d18acdb item | Now |
|---|---|
| PACK_PROT neck (87.2 mm at 0.4 mm) | Taken out. The new PACK_PROT copper is 1.0 mm, narrowing only at pin entries (0.6 mm at Q401.2, 0.9 mm at D402.1). **But 3 PACK_PROT joins are open:** F102.1 to the pour, the F1101/F2001/Q401/D402/R415 group to the main net (from (62.22, 16.92) to (128.25, 11.92)), and F1501.1 |
| U202.1 GND, SW_24V at U708.4, MOD_3V3, MOTOR_BUS_IN at J102.1, WS3_LDO | Joined |
| WS1_LDO, WS2_LDO, WS4_LDO (LDO pad to its pour) | Still open: U2001.1, U2003.1, U2007.1 |
| 3V3_MOTOR (3 lone pads) | Down to 1 open join: two track pieces, (90.61, 32.78) to (86.79, 38.23) |
| PERIPH_EN at U501.4 | Still open |
| Starved thermals: J1001.2, J2104.12, J2104.15 | All three fixed |
| USB_3V3, 40 mm at 0.2 mm | Taken out to be rerouted wider. **Freerouting didn't rejoin it, so U202.6 is open.** Putting the old track back crosses a new track at (64.6, 21.8), so I left it out |

**Where the 165 sit** (board mm, by 50 × 40 mm cell): 32 at x 100–150, y 120–160; 23 at x 150–200, y 40–80; 20 at x 200–250, y 40–80; 19 at x 100–150, y 80–120. The other cells have 10 or fewer. Most are long: on the r6 board (166 stuck), 94 had their two islands more than 30 mm apart, and only 13 were under 3 mm. The nets with 3 or more are SAFE_SCL (6), SAFE_SDA (4), TEMP_F_A, SDA, SCL, RDY_MB, PF_VREF_R, PERIPH_OK, PACK_PROT and ISR_L_A. The full list is `Exports/…-stuck.txt`.

**Power-like nets still open:** PACK_PROT ×3, USB_3V3 (U202.6), WS1_LDO, WS2_LDO, WS4_LDO, 3V3_MOTOR, PERIPH_EN, GND (U1804.4 to its via 8 mm away) and GATE_12V (the checker's U1001 group).

## 2. What was run

| Round | Start | Joins asked | Passes, time | Freerouting's unrouted, start → end | Stuck after merge and clean-up |
|---|---|---|---|---|---|
| r3 | d18acdb, all copper protected | 266 | killed after about 60 min (no session saved) | 303 → – | – |
| r4 | d18acdb, ordinary signal copper free | 266 | killed after 70 min, in pass 2 | 314 → 214 (pass 1) | – |
| **r5** | d18acdb, `--free=ALL` | 266 | 2 passes, 77 min | 314 → 198 | 179 on 141 nets |
| **r6** | r5 cleaned | 182 | 2 passes, 94 min | 229 → 191 | 166 on 131 nets |
| **r7** | r6 cleaned | 168 | 1 pass, 42 min | 217 → 188 | **165 on 131 nets** (162 before 3 cut-outs) |

Freerouting's own count differs from KiCad's (section 8). Every "stuck" figure in this report is DRC's unconnected items with the ones on Zio socket pads taken out (`drc_stuck.py`).

## 3. Freerouting: version, command and settings

- **Freerouting 2.6.0**, `Tools/Freerouting-2.6.0/bin/freerouting-cli` (bundled Java). Nothing was installed or downloaded.
- **Analytics and telemetry:** off for every run, by flag. Freerouting's settings file wasn't touched.
- **Load:** one run at a time, at nice 10.
- **Per run** (`Scripts/freeroute_run.sh`, with `NECK=true`):

```sh
nice -n 10 freerouting-cli -de rN.dsn -do rN.ses --router.autorouter.max_passes=2 --router.fanout.enabled=false \
  --router.automatic_neckdown=true --router.autorouter.fallback_strategies=continue \
  --router.autorouter.ignore_net_classes=<the *_done classes> --router.max_threads=2 \
  --router.optimizer.enabled=false --usage_and_diagnostic_data.disable_analytics=true \
  --profile.allow_telemetry=false --logging.console.level=DEBUG
```

| Flag | Why |
|---|---|
| `fanout.enabled=false` | By default it fans out every SMD pin first (2,209 here) |
| `automatic_neckdown=true` | Lets it narrow a trace into a pin narrower than the trace; without it, it can't reach 0.30–0.35 mm supply pins |
| `fallback_strategies=continue` | The default also tries "continue-auto-neck", a 0.15 mm neck on any net |
| `ignore_net_classes` | Nets KiCad already calls joined get no new copper |
| `optimizer.enabled=false` | The post-route optimizer would rework protected-adjacent copper and takes hours |
| `max_threads=2` | The other builder is routing on the same Mac |
| `max_passes=2` (r7: 1) | Pass 2 gained +2 (r5) and −2 (r6) |

**DSN classes** (from `route_board.wclass()`; widths and clearances in mm):

| Class | Nets | Width | Clearance | Vias | Layers |
|---|---|---|---|---|---|
| sig, sig_ag | 409 + 81 | 0.15 | 0.15 | 0.45/0.2, 0.6/0.3 | both |
| split, split_ag, hzsplit | 34 + 16 + 16 | 0.15 | 0.15 | 0.45/0.2, 0.6/0.3 | F.Cu |
| hz | 49 | 0.15 | 0.15 | 0.45/0.2, 0.6/0.3 | both |
| s4 | 15 | 0.40 | 0.15 | 0.6/0.3 | both |
| p10, p10_ag | 23 + 1 | 1.00 | 0.25 | 0.8/0.4 | both |
| p20 | 1 | 2.00 | 0.25 | 0.8/0.4 | both |
| w10 | 4 | 1.00 | 0.15 | 0.8/0.4 | both |
| guard (ignored, protected) | 11 | 0.20 | 0.15 | 0.6/0.3 | F.Cu |
| guard2l (K_BUF; ignored, protected) | 1 | 0.20 | 0.15 | 0.6/0.3 | both |
| wspwr (ignored, protected) | 4 | 0.40 | 0.15 | 0.6/0.3 | F.Cu |

The class-to-class rules:

- hz* to p10/p20: 1.0 mm (R3).
- guard* to every `_ag` class: 0.65 mm (R5).
- guard* to p10/p20: 1.0 mm. K_BUF is high-Z as well as guarded; this rule was added after r5 (section 8, item 6).

## 4. How the DSN is made, and what comes back (the scripts)

`freeroute_prep.py` exports with `pcbnew.ExportSpecctraDSN` (KiCad 10.0.6) and rewrites the DSN. The raw export gives Freerouting a different board from the one KiCad checks.

| Problem in the raw export | What the prep does |
|---|---|
| Freerouting joins a trace to a trace only at a polyline's first or last corner, and to a pad or via only where a trace end lies inside it; a via joins a pad only if the pad's centre is inside the via (all tested on small DSNs). KiCad joins any overlap. On the raw export Freerouting saw **1,539 unrouted items** where KiCad has about 250 | Splits tracks at T-joins and adds 0.1 mm "scaffold" links to pad and via centres: about 1,660–1,770 a round (r7: 3 splits, 599 track links, 1,167 via-pad links). Writes every multi-corner wire as one wire per segment. The links are listed in `<name>-scaffold.json` and deleted after the import |
| A pre-existing clearance break on a contact makes it invisible | Guarded nets keep the 0.15 mm class clearance, and R5 becomes a class-to-class rule. Joined nets go into ignored `*_done` classes |
| In1 and In2 exported as signal layers | Made `power` layers; plane nets join through vias |
| Outer pours exported as outlines | Replaced with the actual fill (17 outlines become 20–22 fill islands) |
| The In2 no-fill rule areas exported as full keep-outs | Dropped (they only limit In2's pour). The ESP32 antenna keep-out stays |
| No fan-out zones | The four Zio zones become F.Cu/B.Cu keep-outs, 0.14 mm inside the edge so the anchor vias don't count as violations. check_routing FANOUT still tests 0 mm. The 100 socket pins are taken out of their nets, so the 61 stubs stay deferred |
| Guarded and WSn_PWR copper | `(type protect)`, never split, never given links |

The repairs on round 1 (d18acdb):

- `--remove`: PACK_PROT tracks under 1.0 mm (87.2 mm), USB_3V3 under 0.4 mm (40.0 mm), and the 0.2 mm necks on 3V3 (3.2 mm), 3V3_BUCK (2.7 mm), 3V3_PERIPH (0.3 mm) and GND (0.8 mm).
- `--clear`: the 3V3 box round U202.1 (8 tracks), the BRK_PG tracks round J1001.2 (19), the CANH via by J2104.12, and the EXP_PWM3/4 vias by J2104.15. Each cleared via spot becomes a via keep-out.

**After each round:**

1. `freeroute_import.py` imports the session (`ImportSpecctraSES`), deletes the scaffold, and lists any prepped copper that's missing. Each round, only 6–8 zero-length tracks were missing.
2. `freeroute_merge.py` starts again from the prepped board. It copies in only the new tracks and vias on nets KiCad called incomplete, and leaves out the 0.1 mm links Freerouting moved. Then it puts every guarded net's copper back from d18acdb, item for item.
3. `freeroute_prune.py` deletes the bad new copper DRC or check_routing pointed at (`--cut`), then the dangling copper (section 6).

## 5. Widths

### 5a. Power, supply and plane nets against their minimum (`power_widths.py`)

The minimum is IPC-2221 (1 oz outer, 20 °C rise) for the net's fuse or design current, capped at the class width. Nets with no current on file use the class width. All 45 nets were checked; 40 are at or above their minimum. The 5 below it, and every narrow piece (`necks.py`):

| Net | Minimum | Narrowest | Narrow pieces | Pin entry? |
|---|---|---|---|---|
| 3V3 | 0.40 (2.8 A) | 0.24 | **1.97 mm at 0.24 from C210.1 to U202.7** (49.62, 19.14); 1.38 mm at 0.30 into U601.3; 0.98 mm into U701.3; ≤ 0.1 mm into U705.8, U202.7 | Pin entries except **the 1.97 mm run** (U202's 0.30 mm pins; about 1.2 A by IPC at 0.24 mm) |
| 3V3_BUCK | 0.40 (2.8 A) | 0.30 | 0.45 mm into U202.5 | Yes |
| 3V3_PERIPH | 0.40 | 0.30 | 1.06 mm into U1604.8; ≤ 0.17 mm into U1718.8, U1801.8 | Yes (0.35 mm pins) |
| GND | 0.40 | 0.24 | 1.06 mm into U1604.3; 0.2 mm into U701.4; 0.05 mm into U202.1 | Yes |
| PACK_PROT | 1.00 (4.3 A, settled basis) | 0.60 | 0.24 mm into Q401.2 (0.6 mm pad, light); 0.1 mm at 0.9 into D402.1 | Yes |

**PACK_PROT basis (settled):** real load plus one fault, about 4.3 A (EST). The floor is 1.0 mm, and the vias at each layer change must be rated for at least 4.3 A together. power_widths.py's 0.90 mm minimum (F1101's 3 A) is superseded; its table still prints it. The tracks meet the 1.0 mm floor (258 mm at 1.0 mm, narrowing only at the pin entries above). **The vias don't:** the run changes layer through **7 single 0.8/0.4 vias** (2.0 A EST each). Each needs three 0.8/0.4 vias, or a 1.2/0.6 plus a 0.8/0.4:

- (168.32, 114.38), (168.32, 76.83), (166.12, 71.97), (165.47, 46.03), (161.62, 39.17) and (146.57, 19.58), on the F1101 run;
- (49.58, 108.32), the lone via that feeds the U201 run off the pour.

Three PACK_PROT joins are also open in this route (section 1).

**BRAKE_PWR vias (d18acdb copper, new to the record):** 7 single 0.8/0.4 vias each carry 5 A against 2 A (EST), at (25.58, 21.28), (29.58, 15.33), (29.58, 20.17), (31.72, 24.42), (31.72, 33.03), (32.67, 47.67) and (41.62, 61.67). The checker found these; no earlier check flagged them.

### 5b. The checker's late finding: nets that `wclass()` leaves in the 0.15 mm class

The lead passed this on mid-run. The DSN classes come from `wclass()`, so this route has the same gap. Measured with `overlap_widths.py`:

- It builds a copper-overlap graph: pads on their flashed layers, vias, tracks and fill islands, joined wherever copper touches, so T-joins count.
- It peels off dead-end tracks, leaving only the copper between pads.
- It doesn't use `route_rules.net_graph`.

The table gives the narrowest track on that copper, how much of it is under 0.4 mm, and how much of that is new against d18acdb. After the route I widened these nets' tracks in place (`widen_nets.py`) and took back each widening DRC objected to. 130 of 375 widenings stayed; most narrow runs have no room beside them.

| Net | Narrowest | Length at it | < 0.4 mm | of it new | Note |
|---|---|---|---|---|---|
| BUCK_SW | 0.20 | 1.15 | 1.1 | 0 | d18acdb copper; U201.8 to L201.1 |
| NVB_SW | 0.20 | 2.85 | 2.8 | 0 | d18acdb copper |
| AUX_SW | 0.20 | 2.85 | 2.8 | 0 | d18acdb copper |
| TRK_SW | 0.20 | 11.60 | 11.6 | 0 | d18acdb copper; the 2 A switch node the checker flags (L1101 placement) |
| TRK_FUSED | 0.20 | 7.08 | 7.1 | 0 | **Widened where the current flows:** F1101.2 to Q1101.3 is 0.9 mm. The 0.2 mm left is only the light divider and zener branch |
| MOD_FUSED | 0.20 | 4.81 | 4.8 | 0 | **Widened:** F1501.2 to Q1501.2 is 0.4 mm; 0.2 mm only on the light branch |
| SENS_FUSED | 0.20 | 5.01 | 5.0 | 0 | **Widened:** F2001.2 to Q2001.2 is 0.4 mm, through no vias; 0.2 mm only on the light branch |
| 5V_AUX | 0.20 | 44.02 | 44.0 | 0 | the checker says 0.51 mm on the 2 A part |
| NUC_VIN | **0.15** | 71 | 71 | 71 | Freerouting's new copper. overlap_widths.py printed 35 mm, which was wrong: the checker measures 71.1 mm of 0.15 mm in 10 load-carrying segments, and 71.3 mm of new 0.15 mm copper in all |
| 5V_DISP | **0.15** | 74.36 | 74.4 | 74.4 | Freerouting's new copper (d18acdb had none) |
| 5V_EXP | 0.20 | 51.75 | 51.7 | 0 | |
| 5V_RLY | 0.40 | 1.25 | 0 | 0 | widened |
| EXP_3V3 | 0.20 | 164.69 | 164.7 | 20.7 | |
| GATE_12V | **0.15** | 87.13 | 87.1 | 87.1 | Freerouting's new copper; still one open join |
| CON2_HI | 0.60 | 6.54 | 0 | 0 | widened |
| CON2_LO | **0.15** | 61.54 | 62.3 | 62.3 | Freerouting's new copper (DNP contactor) |
| K_BUF | 0.20 | 424.08 | 424.1 | 0 | **unchanged from d18acdb**: 0.2 mm, 10 vias at 0.6/0.3 (finding 6 doesn't apply to this route) |
| PACK_PROT | 0.60 | 0.24 | 0 | 0 | pin entry at Q401.2 |
| TRK_5V | 0.40 | 36.29 | 0 | 0 | the checker's floor is 0.45 for 1.83 A |
| TRK_VIN | 0.40 | 16.93 | 0 | 0 | the checker's floor is 0.63 for 2.32 A |

**Fix for the next pass:** give these nets floors in `wclass()` and in route_width's `NET_AMPS`, and reroute them. In-place widening can't make the room they need.

## 6. Guarded nets, vias and clean-up

**Guarded and WSn_PWR nets:** routed copper identical to d18acdb. M_HB, M_K1_ALLOW and M_NRST are deferred socket stubs with no copper.

| Net | Track length (mm) | Layers | Vias |
|---|---|---|---|
| H7_HB | 221.8 | F.Cu | 0 |
| H7_NRST | 247.1 | F.Cu | 0 |
| HEARTBEAT_SEL | 6.7 | F.Cu | 0 |
| K1A_H7 | 163.8 | F.Cu | 0 |
| K1_ALLOW | 3.9 | F.Cu | 0 |
| K_BUF | 424.1 | B.Cu, F.Cu | 10 (0.6/0.3) |
| NRST_PULL | 15.1 | F.Cu | 0 |
| WDT_AC | 2.5 | F.Cu | 0 |
| WDT_B | 1.4 | F.Cu | 0 |
| M_HB, M_K1_ALLOW, M_NRST | 0 | – | 0 |
| WS1_PWR | 49.9 | F.Cu | 0 |
| WS2_PWR | 43.4 | F.Cu | 0 |
| WS3_PWR | 15.7 | F.Cu | 0 |
| WS4_PWR | 51.0 | F.Cu | 0 |

**Vias:** 2,286 in all, against 2,133 on d18acdb. Every one meets the JLC standard limits (hole ≥ 0.2 mm, 0.45 mm diameter at a 0.2 mm hole; DRC clean, canary PASS).

| Size (diameter/hole, mm) | d18acdb | Now | New |
|---|---|---|---|
| 0.45/0.20 | 24 | 184 | 160 |
| 0.60/0.20 | 36 | 36 | 0 |
| 0.60/0.30 | 1,956 | 1,947 | 3 |
| 0.80/0.40 | 117 | 119 | 5 |

**New copper against d18acdb:** 1,486 tracks (3,935 mm) and 168 vias. By width: 2,988 mm at 0.15, 285 at 0.20, 447 at 0.40, 185 at 1.0, 19 at 2.0, and about 11 at 0.24–0.6 (the necks). Totals: B.Cu 9,019 mm, F.Cu 10,355 mm.

**Bad new copper cut out** (`freeroute_prune.py --cut`; each leaves its join stuck again):

| Round | Net | Where | Why |
|---|---|---|---|
| r5 | EXP_UARTB_TX | via at (206.32, 28.87) | PTH hole clearance |
| r5 | GPS_TX | near (190.8, 28.7) | In2 void under K_BUF (R2) |
| r5 | BRAKE2_SNS | near (164.4, 135.6) | In2 void under REFS_R_A (R2) |
| r5 | SW_24V | at (124.46, 76.21) | 0.75 mm from K_BUF at R753 (R3) |
| r6 | EXP_UARTB_TX | round J2104.12 | starved thermal |
| r6 | ONB_N | via at (117.52, 148.11) | PTH hole clearance |
| r7 | START_RAW | via at (66.3, 58.17) | PTH hole clearance |
| r7 | EXP_UARTB_TX | round J2104.12, a third time | starved thermal |
| r7 | H7_PWM_R | near (98.9, 38.5) | In2 void under OLED_SCL (R2) |

After each cut, dangling new copper was deleted until none was left, and so was old copper that DRC called dangling and d18acdb didn't. The 17 anchor vias stay.

## 7. Checks run on the final board (the commit named in the hand-back)

Run in the worktree, from `Hardware/V1`:

```sh
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli; PY=<KiCad's bundled Python>; E=Exports/RobotBoardV1-MainBoardFreeroute-2026-12-30
$K pcb drc --refill-zones --severity-all --schematic-parity --format json -o $E-drc.json RobotBoardV1.kicad_pcb   # 228 unconnected, 0 parity
python3 Scripts/drc_stuck.py $E-drc.json -v > $E-stuck.txt                       # 63 on socket pads, 165 stuck on 131 nets
$PY Scripts/check_routing.py RobotBoardV1.kicad_pcb                              # FAILS: none
GUARD_REF=<d18acdb board> $PY Scripts/freeroute_islands.py RobotBoardV1.kicad_pcb <a35c030 board>   # FAILS 0
$PY Scripts/power_widths.py RobotBoardV1.kicad_pcb                              # 5 below (section 5a)
$PY Scripts/overlap_widths.py RobotBoardV1.kicad_pcb --base=<d18acdb board> <nets>   # section 5b
$K sch erc RobotBoardV1.kicad_sch                                                # 1 (U302/U303)
$K sch export netlist …; python3 Scripts/check_netlist.py <net>                  # 0 problems
python3 Scripts/test_pin_rules.py <net> <scratch>                                # 38 of 38
$PY Scripts/test_r5.py <a35c030 board>                                           # 12 of 12
zsh …/Tools/JlcpcbRules/test/RunTest-V3.sh <scratch> $PWD/RobotBoardV1.kicad_dru  # PASS
```

Two notes:

- In a scratch folder with no schematic, DRC's parity check reports 0 because it can't run there. Only the worktree DRC above counts for parity.
- The scratch DRCs also list 16 footprint-library warnings, which the worktree DRC doesn't.

## 8. What Freerouting did badly

1. **Its contact model isn't KiCad's** (section 4). It took about 1,700 scaffold links a round, and even then it counted about 50 more unrouted items than KiCad's joins (r7: 217 against 168).
2. **It counts 243–260 "pre-existing clearance violations"** in copper KiCad passes. They're mostly R3's own-part exemptions (a MOTOR_BUS via beside the MB5_DIV divider it feeds) and pad gaps inside parts. Where one sits on a contact, it treats the contact as missing.
3. **It adds copper to nets that are already joined** whenever their class is routed: 1,253–1,309 short duplicate tracks on 353–364 nets each round. The merge drops all of it.
4. **It moves the scaffold links** when they're free to move: 168–222 links came back out of place each round. The merge drops them.
5. **It doesn't know KiCad's custom rules.** It put vias 1.15 mm from PTH holes three times (JLC's hole-to-copper rule). It starved J2104.12's In1 thermal three rounds running with EXP_UARTB_TX vias. It opened In2 voids under split-sensitive B.Cu tracks three times (R2). All were cut out (section 6).
6. **R3 went wrong in r5, and that was my mistake.** K_BUF's class had no 1.0 mm rule to Power copper, so a SW_24V track came 0.75 mm from R753.2. The prep was fixed from r6 on, and the track was cut out.
7. **It's slow here, and pass 2 adds nothing.** It spends about 30 s on each connection it fails. Pass 1 took 33–67 min; pass 2 gained 2 (r5) and lost 2 (r6).
8. **It can't rejoin nets after a long neck is removed.** PACK_PROT (1.0 mm, 0.25 mm clearance) and USB_3V3 (0.4 mm) stayed open through three rounds.
9. **It leaves dead ends.** Each round left 9–60 dangling new pieces and a few zero-length tracks.
10. **Pin-entry necks.** With neckdown on, it narrows to 0.24–0.30 mm at fine-pitch pins, and once ran 2 mm that way (3V3 at U202.7).

## 9. What's safe to repeat

Everything runs headless and writes only into the folder it's given. Freerouting runs one at a time.

```sh
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
S=Hardware/V1/Scripts; W=<scratch>/rN       # one folder a round; copy the .kicad_pro and .kicad_dru into W and its subfolders
# round 1, from d18acdb (with the repairs):
$PY $S/freeroute_prep.py <d18acdb board> $W/RobotBoardV1.kicad_pcb $W/rN.dsn --protect=all --free=ALL \
    --remove=3V3:0.4,3V3_BUCK:0.4,3V3_PERIPH:0.4,GND:0.4 \
    "--clear=46.125:18.595:0.8:3V3;20.345:59.745:2.6:BRK_PG;206.765:35.345:1.9:CANH:vias;204.225:40.425:1.9:EXP_PWM3+EXP_PWM4:vias"
# later rounds, from the last cleaned board: --protect=all --free=ALL --remove=none
NECK=true zsh $S/freeroute_run.sh $W rN 1 0 --router.optimizer.enabled=false
$PY $S/freeroute_import.py $W/RobotBoardV1.kicad_pcb $W/rN.ses $W/rN-scaffold.json $W/out/RobotBoardV1.kicad_pcb
$PY $S/freeroute_merge.py $W/RobotBoardV1.kicad_pcb $W/rN-scaffold.json $W/out/RobotBoardV1.kicad_pcb $W/rN-incomplete.json <d18acdb board> $W/m/RobotBoardV1.kicad_pcb
$PY $S/freeroute_prune.py $W/m/RobotBoardV1.kicad_pcb <d18acdb board> $W/p/RobotBoardV1.kicad_pcb
# DRC and check_routing on p, then cut what they flag and the extra dangling copper, and check again:
$PY $S/freeroute_prune.py $W/p/RobotBoardV1.kicad_pcb <d18acdb board> $W/q/RobotBoardV1.kicad_pcb "--cut=x:y:r:NET;…" --dangling=<p drc.json>:<d18acdb drc.json>
# widths: widen in place, then take back what DRC objects to, until DRC is clean
$PY $S/widen_nets.py apply <in> <out> rec.json NET:w,…;  WIDEN_RADIUS=0 $PY $S/widen_nets.py revert <out> <out> rec.json <drc.json>
```

- **Deterministic:** the prep, import, merge, prune and widening, given the same session.
- **Not deterministic:** Freerouting itself, which runs 2 threads.
- **A round takes about 60–100 min:** prep 3 min, Freerouting 40–95 min, import and merge 3 min, and two or three DRCs at 3–4 min each.
- **Guarded copper is never touched:** the merge copies it back from d18acdb, prune and widen refuse guarded nets, and freeroute_islands.py compares it item for item.
- **Not safe:** running two Freerouting jobs at once (each takes 2 cores, and the other builder shares the Mac).
- **Not safe:** loading a board whose `.kicad_pro` isn't next to it. KiCad then saves a default project over the one in that folder, and the DRC runs at 0.2 mm default clearance. It happened once in scratch here and was caught.
- **Not worth it:** another round of this kind. Rounds 6 and 7 gained 13 and 1 after clean-up. Section 10 says what would help instead.

## 10. What's left, and where

- **165 stuck connections on 131 nets**, 8.25 m of ratsnest in all (the checker's figure; 03c9070 has 8.1 m). They're densest at x 100–150, y 80–160 (the safety I2C, drive-port and analog blocks) and at x 150–250, y 40–80. Most are long. Freerouting's last two rounds show it has run out of room at these widths and with this placement. The options from the d18acdb report still stand.
- **Power joins to finish by hand or with our router:**
  - PACK_PROT ×3: F102.1 to the pour; the F1101 group to the main run; F1501.1.
  - USB_3V3 at U202.6.
  - WS1_LDO, WS2_LDO and WS4_LDO, each from the LDO pad to its pour.
  - 3V3_MOTOR, PERIPH_EN at U501.4, GND at U1804.4, and GATE_12V.
- **Width floors** for the nets in section 5b, then a reroute of those nets. Plus the 3V3 run from C210.1 to U202.7 at 0.24 mm.
- **Dead ends to delete:** vias at (53.41, 149.75) START_RAW and (125.37, 33.24) H7_PWM_R, and the EXP_PWM3 track end at (209.68, 56.03).
- **PACK_PROT vias:** the 7 single 0.8/0.4 via groups in section 5a need upgrading to the 4.3 A basis once the net is joined. **BRAKE_PWR** has 7 single 0.8/0.4 vias at 5 A (section 5a).
