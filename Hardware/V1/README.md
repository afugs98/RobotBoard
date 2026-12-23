# Robot main board V1: DRAFT schematic (Draft10) and layout stage 1 (Layout1), 2026-12-23

**DRAFT, not for fab.** Before this board drives anything:
- The pins are Firmware's 2026-12-23 plan; assumptions A1–A9 still need the Owner's answers (table below).
- No driving on V1 until Firmware's "loss of motor power = B" handling is built and reviewed.

**Spec:** `DesignSpec-V1-Draft.md` (Draft8 adds the equal-series-R rule to the pin 24 row), from commit 3b02481, "Draft 7 changes" items 1–20 with assumptions A1–A9 and the drive-port table, plus the lead's interface message of 2026-12-23 (points 1–6, below). Earlier: "Draft 6 changes" 1–4, "Draft 5 changes" 1–6 with 5a, "Draft 4 changes" 1–13, "Draft 3 changes" 1–12, "Draft 2 changes" 1–17, 6a–6f.

**Checker's reviews:** `Reviews/2026-12-22-Draft1-CheckerReview.md`, `…-Draft2-…`, `…-Draft3-…`, `…-Draft4-…`, `…-Draft5-…` and `…-Draft6-CheckerReview.md`; Draft7's is in the job folder, `ElectricalTeam/Jobs/2026-12-RobotBoard/Reviews/2026-12-23-MainBoard-Draft7-CheckerReview.md` (Draft8 answers it; Draft9 answers its "Re-check (Draft8)" section, Draft10 its "Re-check (Draft9)").

**Datasheet research:** `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/DatasheetChecks-2026-12-22.md` and `DatasheetChecks-2026-12-23.md`. Figures from them are marked SRC. Draft7 also read, from `Jobs/2026-12-RobotBoard/Datasheets/` (downloaded 2026-12-23, logged in `Downloads.tsv`): TI TCA9535 (SCPS201F), ADS7828 (SBAS181C), DAC7574 (SLAS375), DAC5574.

## What's here

| File | What it is |
|---|---|
| `Scripts/design.py` | **Source of truth.** For every part: ref, symbol, value, footprint, LCSC number (or "unknown"), DNP flag, role, note and pin-to-net map. The sheet notes live here too. |
| `Scripts/build_schematic.py` | Generates the KiCad files below from `design.py`. |
| `Scripts/check_netlist.py` | Compares an exported netlist with `design.py`, pin by pin. Draft10 has 415 structural checks (Draft9 had 414, Draft8 252; each draft's additions are listed under its "ERC" section). Draft7's were: the drive-port pinout against an independent copy of the spec's table, DRV_SLEEP_EN pull-downs and gating, outputs low with the bus off, the NRST stretcher in series in K1's coil path, the short-trip latch wiring, H7 NRST open-drain, the mode links (A fitted, B DNP, pairs share a node), and that every cable analog input is a divider with nothing tying it to a rail. |
| `Scripts/safety_diagram.py` | One-page functional diagram of the safety chain. It looks up designators from `design.py` by role. Every wire names its net and the parts it joins; the script checks each against the exported netlist and fails (no SVG written) if one doesn't exist. |
| `Scripts/design_calcs.py` | The worst-case numbers in this README (timing, '123 one-shots, sense thresholds, comparators, leakage), with every assumption listed at the top. Renamed from `draft3_calcs.py` in Draft4. |
| `Scripts/sexpr.py`, `Scripts/libquery.py` | S-expression reader/writer, and a library pin lister: `python3 Scripts/libquery.py <Lib>:<Symbol>`. |
| `RobotBoardV1.kicad_pro`, `RobotBoardV1.kicad_sch` | The project and the root sheet (notes plus 17 sheet symbols). |
| `PowerInput … TftProg.kicad_sch` | One sheet per block. Draft7 removed `Stm32.kicad_sch` and `MotorStage.kicad_sch` (in git history) and added `H7Module`, `SafetyBus`, `DriveEnable`, `DrivePorts`, `TftProg`. |
| `RobotBoardV1.kicad_sym`, `sym-lib-table` | Project symbols LMR36520ADDAR, TCA4307 (both pinouts confirmed in Draft7) and DAC7574 (new; pins from TI SLAS375). |
| `Scripts/build_layout.py`, `Scripts/layout_placement.py` | Layout stage 1: generate `RobotBoardV1.kicad_pcb` (KiCad's bundled Python). `layout_placement.py` is the plan: fixed placements, zones per sheet, pours, proximity limits, notes. See "Layout stage 1". |
| `Scripts/layout_project_template.json` | Board and net-class settings skeleton, copied from `Tools/JlcpcbRules/test/Template-from-ToolchainTest.kicad_pro`; `build_layout.py` sets the JLCPCB values on top. |
| `RobotBoardV1.kicad_pcb` | The board (stage 1: every part placed, outline, holes, planes and pours, no tracks). |
| `RobotBoardV1.kicad_dru` | The project's design rules: an identical copy of `ElectricalTeam/Tools/JlcpcbRules/JLCPCB-2026-12-23-V3.kicad_dru` (1 oz), copied 2026-12-23. The canary fails on any difference, so the source note lives here, not in the file. `build_layout.py` copies it (`DRU_MASTER`). |
| `Exports/RobotBoardV1-Layout1-2026-12-23-*` | Layout stage 1: DRC report (`-drc.rpt`), proximity report (`-proximity.json`), layer PDF (`-layers.pdf`), placement SVG and PNG, 3D renders (`-top3d.png`, `-bottom3d.png`). |
| `Exports/RobotBoardV1-Draft10-2026-12-23-*` | Draft10 exports: ERC report, PDF, netlist, safety-chain diagram (`-SafetyChain.svg`), PNG of page 1 (`-page1-root.png`). |
| `Exports/RobotBoardV1-Draft9-2026-12-23-*` | Draft9 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft8-2026-12-23-*` | Draft8 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft7-2026-12-23-*` | Draft7 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft6-2026-12-22-*` | Draft6 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft5-2026-12-22-*` | Draft5 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft4-2026-12-22-*` | Draft4 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft3-2026-12-22-*` | Draft3 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft2-2026-12-22-*` | Draft2 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft1-2026-12-22-*` | Draft1 exports, kept unchanged. |

Draft8 has 717 parts (38 DNP), 408 nets and 17 sheets (Draft7: 704 parts, 37 DNP, 401 nets).

**Drawing method.** Every pin is a labelled stub: the sheets show connectivity, not a drawn circuit.
- **Safety chain as a circuit:** read `Exports/RobotBoardV1-Draft8-2026-12-23-SafetyChain.svg`. It uses the schematic's designators; Draft8 adds R770 (K1 hold), U903 (brake AND) and U1720 (latch power-up).
- **DNP parts** carry `dnp yes`, and " (DNP)" in their Value.
- **Draft1–Draft3 designators are kept** on every surviving part. New parts continue each sheet's numbering.
- **One designator changed job in Draft3:** R742 was the comparator's hysteresis resistor; it is now R_CK_MID, the middle of the CHAIN_K divider (see "Draft3 vs Draft2", item 1).
- **Designators that changed job in Draft4:** U706 ('123 → TLV7031 PRE_WIN comparator); U703B (contactor-delay Schmitt → CHG_INH_N Schmitt copy); R717, R736, R737, R755 (new values or ends, see "Draft4 vs Draft3"); Q704, Q722, D723, U801 (new parts in the same role).
- **Changed in Draft5:** U703A's output is now K_SCH (K_BUF comes from U717); U709 pin 2 is now OPT_B (its LED is in series with U715's); Q714 and Q716 sources go to KOFF_S (Q726); R763 10 k; R765 1.65 M.
- **Changed in Draft6:** U717 is now a 3-input AND (74LVC1G11; pin 3 is K1_ON, pin 6 ARMED_L); R753 and R766 1 k; C727 1 nF. New: U718, U719 and their decoupling caps.
- **Changed in Draft7:** R504 is now REMOTE_START's pull-down (was TCA_P4's); U1202/U1203 are now 74LVC1G240 inverting buffers (were 1G125); Q704 (Q_CHG) drain moves to K1_Q3; R723 33R; R601 is fed from ESP4 (GPIO4) and R602 from H7_HB.
- **Changed in Draft8:** R611 is now LNK_STRPU_A (the mode-A stretcher pull-up); K1 pin 8 is on K1_HOLD; U901 pin 6 is BRK_OK; U1718 pin 7 is TRIP_PRE_N; U1709's output is MDDS_OE_DRV; R714's top is 3V3_PERIPH; R1512 is fed from U1503; U1602 pin 13 and U1603 pin 13 go to 3V3.
- **Changed in Draft9:** U1719 is now the TPS3808G30 supervisor (was a 1G17 Schmitt) and R1716 its POR_OK pull-up (was the RC's resistor); U901 and U1717 are 74LVC1G32 OR gates (were 1G3208s; U903 / U1721 do the AND); U903's inputs are BRK_REQ, SW24_BUF, BRK_SB and it drives BRAKE_GATE; U705 pin 7 is CON_PRE; R513 is PERIPH_OK's 100k from 3V3_PERIPH (was EXP3_P5's pull-down); R1631/R1633/R1635/R1637 are 20k; BUS_GOOD is renamed BUS_GOOD_FAST. Package changes, same pinout: U304, U305, U1103, U1104, U1503, U1902 (SC-70-5), U1707 (SC-70-6), U502, U1605 (SSOP-8 DCT).
- **Changed in Draft10:** nothing changed job. New: R926 (R_BG_PD).
- **Removed parts leave gaps:** D711, D712, R728, R729, R506, R507, J501, (Draft4) C720, and (Draft7) R501–R503, R505, R1201–R1206, J1201–J1203 and the whole of sheet 13 (49 parts), (Draft8) R1628/R1629, and (Draft9) C1724, D1704.

## Regenerate

Run from `Hardware/V1`. Nothing to install: system `python3` or KiCad's bundled Python both work.

```sh
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
python3 Scripts/build_schematic.py                      # writes .kicad_pro/.kicad_sch/.kicad_sym/sym-lib-table
B=Exports/RobotBoardV1-<Rev>-<yyyy-mm-dd>              # new name each time: never overwrite an export
$K sch erc -o $B-erc.rpt RobotBoardV1.kicad_sch
$K sch export pdf -o $B-schematic.pdf RobotBoardV1.kicad_sch
$K sch export netlist -o $B.net RobotBoardV1.kicad_sch
python3 Scripts/check_netlist.py $B.net                 # expect "0 problems"
python3 Scripts/safety_diagram.py $B.net $B-SafetyChain.svg   # fails if a wire isn't in the netlist
python3 Scripts/design_calcs.py                          # the README's worst-case numbers
qlmanage -t -s 2400 -o Exports $B-schematic.pdf         # PNG of page 1
```

- The revision label is `REV` in `build_schematic.py`.
- Output is deterministic: a re-run gives byte-identical files.
- `build_schematic.py` keeps the board settings that `build_layout.py` wrote into the `.kicad_pro`.

**Layout** (after the schematic; KiCad's bundled Python, because it needs `pcbnew`; about 4 minutes):

```sh
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
$PY Scripts/build_layout.py      # .kicad_pcb, the .kicad_pro board settings, .kicad_dru, Exports/...-proximity.json
                                 # fails (writes nothing) if a part can't be placed or a support part is too far
L=Exports/RobotBoardV1-<LayoutRev>-<yyyy-mm-dd>            # LAYOUT_REV in build_layout.py names the proximity report
$K pcb drc --refill-zones --exit-code-violations --severity-all --schematic-parity --format report -o $L-drc.rpt RobotBoardV1.kicad_pcb
zsh /Users/afuglem/Initiatives/Projects/ElectricalTeam/Tools/JlcpcbRules/test/RunTest-V3.sh <scratch dir> $PWD/RobotBoardV1.kicad_dru   # must print PASS
$K pcb export pdf --mode-multipage --layers "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Silkscreen,F.Fab,Edge.Cuts" --common-layers Edge.Cuts -o $L-layers.pdf RobotBoardV1.kicad_pcb
$K pcb export svg --layers "F.Cu,F.Fab,F.Silkscreen,Edge.Cuts" --mode-single --fit-page-to-board --exclude-drawing-sheet -o $L-placement.svg RobotBoardV1.kicad_pcb
$K pcb render --side top -w 2400 -h 2000 --quality high -o $L-top3d.png RobotBoardV1.kicad_pcb   # and --side bottom
```

`build_layout.py` is deterministic too: two runs gave a byte-identical board, project file and proximity report.

## Layout stage 1 (Layout1, 2026-12-23)

Stage 1 is placement, outline, holes, planes and pours. **There are no tracks yet**, so every net is still unrouted. Everything is generated by `Scripts/build_layout.py` from the netlist, with the plan in `Scripts/layout_placement.py`. Two runs give byte-identical files.

### Checks

| Check | Result |
|---|---|
| DRC, `--refill-zones --exit-code-violations --severity-all --schematic-parity`, V3 rules | **0 errors apart from unrouted nets.** 33 warnings: 23 `isolated_copper` (In2 3V3 / 3V3_PERIPH islands with no vias yet, 21 of them slivers between J1501's pins) and 10 `lib_footprint_mismatch` (deliberate: U401, U201, U1101, J101, SW401, SW402, TP401, TP501, L201, L1101, see below). 0 footprint or parity errors. Exit code 5 (violations present). |
| Unrouted, counted separately | 1,643 unrouted connections (pcbnew). The kicad-cli report lists only the first 499. |
| Canary, `RunTest-V3.sh` on `RobotBoardV1.kicad_dru` | **PASS**: counts match, every rule fired, net classes enforced, bracket cases behave. `cmp` against `JLCPCB-2026-12-23-V3.kicad_dru`: identical. |
| Proximity check (below) | **0 too far** out of 547 support parts. The build fails if any part is too far. |
| Matched pairs (below) | Same columns and orientations; checked by the build. |

### Board and stackup

- **Size: 200 × 160 mm, ASSUMED.** `DesignSpec-V1-Draft.md` gives no outline and there are no enclosure notes, so this is the builder's smallest sensible rectangle for 743 parts with every SMT part on top (courtyards cover about 40 % of it). Corners have a 2 mm radius. It needs the Owner's housing.
- **Holes: four M3 (KiCad `MountingHole_3.2mm_M3`, unplated), ASSUMED,** at (64, 4), (196, 4), (4, 156) and (196, 156) in board mm (top-left origin). The top-left hole moved to x 64 to keep clear of the drive-port connectors on the left edge. The H7 module adds its own two holes (H1501, H1502; see A4).
- **Fiducials:** three, at (3, 60), (197, 62), (3, 120).
- **Stackup:** 4 layers, 1 oz, 1.6 mm, JLCPCB's JLC04161H-7628 (set in the board file).
- **Rules:** Board Setup set by script to the `BoardSetup-2026-12-23-V2.md` values (unchanged for V3). Net classes: Default 0.15 mm clearance / 0.20 mm track; Power 0.25 / 1.0 mm on the pack, contactor, bus and pump nets.
- **Assembly:** standard PCBA, every SMT part on top; through-hole only for through-hole parts.
- **ESP32 antenna:** flush with the top edge at x 160. A rule area covers the antenna plus 15 mm each side, x 135.7–184.3 and y 0–6.4 mm, on every copper layer (no tracks, vias, pads or fill), per Espressif's keep-out.
- **R723, F703:** together, with F703 hand-fit and bonded to R723. The silkscreen note reads "R723, R730 5 W: 3 mm STAND-OFF. F703: HAND-FIT, BONDED TO R723".
- **Fab note:** an 11-line note on F.Fab lists what depends on an Owner answer (A1, A4, A7, A8, A9; A2, A3, A5, A6 have no effect on the layout), the ASSUMED size and holes, and the open D1002 item.

### Placement zones

- **Pack, contactor and precharge (bottom left):** pack input J101 (XT60), F101, Q101, the precharge (Q710, Q719, U708, R723, R730, F703) and the contactor drive. The drive ports J901–J904 run down the same left edge above them, with the pump output J1001 in between. K1 sits at (66, 100), just right of the block.
- **Safety chain:** one block on sheets 16–18 under and right of the H7 module, with the matched front end at U1603.
- **H7 module (A4, ASSUMED):** socket J1501 with 56 × 65 mm clearance at x 104–160, y 58–123. Only small SMT parts sit under it.
- **Analog front ends:** the ADS7828s (U1602, U1603) sit on the right, away from the switching nodes (the 24 V and pump area is at the far left).

### Planes and pours

- **In1:** solid GND, the whole board.
- **In2:** GND for x < 64 (the power block), 3V3_PERIPH for y > 123, 3V3 elsewhere. Islands under 5 mm² are removed.
- **Star point:** off board, at the pack-negative bolt, as the spec says. The board's GND joins it through J101.
- **Outer pours (F.Cu and B.Cu):** PACK_IN, PACK_FUSED, PACK_PROT, SW_24V and PUMP_PWR, stitched with 0.8/0.4 mm vias (1, 2, 9, 7 and 14). SW_PRE and PUMP_LO are on F.Cu only: no room for vias.
- **Widths:** sized in `design_calcs.py` (`layout1()`). The IPC-2221 external formula stands in for IPC-2152 (**TO VERIFY**). The narrowest points (PACK_PROT 4.8 mm, SW_24V 5.8 mm) meet only the two-layer figure, so they need the B.Cu copy and more stitching vias in stage 2.

### Library fixes

- The thermal-via pads in U401, U201 and U1101 are drilled under 0.35 mm in the library. They became 24 real vias, 0.2 mm drill, ≥ 0.45 mm across, to meet JLC's via rule.
- J101's retention pads were enlarged to a 0.2 mm ring.
- 27 library silk strokes within 0.16 mm of a pad were removed.
- These fixes cause the 10 `lib_footprint_mismatch` warnings.

### Proximity check

The lead asked for this after the power board's packer left driver parts 36–43 mm from their IC. `build_layout.py` now **fails the build** if any support part sits more than its limit from the pin it serves.

- **Support parts:** two-pin parts that aren't connectors, switches, test points, holes or relays, and aren't through-hole.
- **The pin it serves:**
  - **decoupler** (rail to GND): the nearest IC before it on its sheet with a pin on that rail;
  - **direct:** an IC or connector sharing a local net with it (≤ 12 pins, not GND or a power-path net);
  - **chain:** a support part it hangs off.
- **Distance:** the part's pad on the served net to the nearest served pad, centre to centre.
- **Default 5 mm.** Exceptions, each with its reason:

| Parts | Limit | Why |
|---|---|---|
| C101 | 8 mm | 100 µF pack bulk, a 13 × 11 mm can on the PACK_PROT pour beside Q101; the pour is the joint |
| D102 | 12 mm | pack TVS on the PACK_PROT pour at the XT60 end, where a surge comes in |
| C209 | 14 mm | 470 µF 3V3 bulk, 8 × 10 mm can on the 3V3 plane; U202's small caps sit at its pins |
| D723 | 8 mm | ES2D on SW_24V for the loads' inductive kick, on the SW_24V pour beside the ideal diode |
| R101 | 6 mm | Q101's 4.7 MΩ gate pull-down (static, µA), beside the gate clamp D101, which sits at the pin |
| ADS7828 divider resistors (U1602/U1603 pins 1–8) | 8 mm to GND, 11 mm top | the filter C sits at the pin (≤ 5 mm); its divider sits behind it in the same row |
| Anything serving a connector pin | 8 mm | THT pad rows and the connector body keep it back |
| An I/O line of an expander (U501, U504, U1601) | 7 mm | 16–24 slow lines, each with its R/C/clamp. The expanders' decoupling caps stay at 5 mm |
| Chain parts | 6 mm | they serve another support part, not a pin |

- **Results:** 351 parts are held at 5 mm and 196 have a wider limit. 43 parts sit beyond 5 mm, all within their limits. Every decoupler but C101, D102, C209 and D723 is within 5 mm. Median 2.4 mm.
- **Per-part report:** `Exports/RobotBoardV1-Layout1-2026-12-23-proximity.json` lists each part's kind, the pin it serves, its distance and its limit.
- **The check bites:** with `LAYOUT_PROX_DEFAULT=2.0` the build failed with 322 too far. `LAYOUT_ALLOW_FAR=1` lets a build through for debugging only.

**Matched pairs:** REGEN_I/REF_SENSE (REGEN_F_A with REFS_F_A, REGEN_R_A with REFS_R_A) sit at U1603 pins 1–4. Each channel is one row at 1.9 mm pitch: filter C, bottom R, top R, with the node pad toward the ADC. The build checks that each pair's parts sit in the same columns with the same orientation and size, and fails if not.

| Pair | Filter C / bottom R / top R distances (mm) |
|---|---|
| REGEN_F_A and REFS_F_A | 2.80 / 5.61 / 8.74 and 2.17 / 5.32 / 8.56 |
| REGEN_R_A and REFS_R_A | 2.17 / 5.32 / 8.56 and 2.80 / 5.61 / 8.74 |

The two pairs mirror each other. Within a pair, the rows differ by 0.6 mm because the pins are 0.65 mm apart. Routing must keep each pair's track lengths equal.

### What doesn't fit, or is open

- **CRITICAL: D1002's pin map is wrong in the schematic.** The V10P10 in TO-277A has pads 1 and 2 as the anode and the tab (pad 3) as the cathode (Vishay V10P10 datasheet, p1, `Datasheets/Vishay-V10P10.pdf`). `design.py` maps K to pad 1 and A to pad 2, so PUMP_PWR and PUMP_LO are shorted through the joined anode pads, and the cathode floats. The fix is pads 1 and 2 to PUMP_LO and pad 3 to PUMP_PWR. It is noted on F.Fab. **It must be fixed before routing.**
- **ASSUMED** outline, holes and module size: they need the housing (and A4).
- **IPC-2152:** the widths use IPC-2221 as a stand-in, to verify.
- **Pours:** PACK_PROT and SW_24V meet only the two-layer width at their narrowest; they need more stitching vias in stage 2.
- **In2 islands:** the 3V3 and 3V3_PERIPH islands show as isolated until stage 2 adds vias.
- **Antenna clearance to the housing:** the keep-out is on the board only. Metal near the antenna in the housing can't be checked without the enclosure.

## ERC (Draft10)

**1 error, 0 warnings:** the same intended U302 VOUT ↔ U303 V3 tie as every draft. No new PWR_FLAGs.

**Netlist check:** 743 parts (38 DNP), 417 nets, 0 pin mismatches. 415 structural checks, 0 problems. The new check: BG_RC has exactly one 1M to GND (R926); a test with it removed fails as it should.

**Diagram check:** 64 wires (135 part-on-net links) and 154 designators against the Draft10 netlist: 0 problems.

**Designators:** every Draft9 designator keeps its part and value; the one new part is R926. Deterministic: a re-run gives byte-identical files.

## ERC (Draft9, kept for history)

**1 error, 0 warnings:** the same intended U302 VOUT ↔ U303 V3 tie as every draft since Draft1. The one new PWR_FLAG is RDY_VCC (sheet 7): U720's supply, fed from the K_BUF logic output through R771, as PW_VCC is.

**Netlist check:** 742 parts (38 DNP), 417 nets, 0 pin mismatches. 414 structural checks (252 in Draft8), 0 problems. The new checks cover:
- the supervisor on 3V3_PERIPH driving POR_OK, with nothing else on POR_OK but its pull-up and U1720;
- TRIP_CLR_N = (K_BUF OR DRV_HELD) AND MB_GT5 through U1717 + U1721, and BRAKE_GATE = (BRAKE_RELEASE OR J905) AND SW24_BUF AND SHORT_OK AND BUS_GOOD_BRK through U901 + U903 + U904;
- the brake filter (27k / 1 µF into a 1G17, 1M pull-down; BUS_GOOD_BRK reaches nothing else) and TCA9535 P11 on BUS_GOOD_FAST;
- the bus-ready gate: U705A → CON_PRE, CON_EN = CON_PRE AND (BUS_RDY OR CON_EN) with one driver, the comparator's inputs, supply from K_BUF, dividers, hysteresis and pull-down;
- PERIPH_OK on U504 P5, pull-downs on ONB_N and MDD_N, 20k VREF lower legs;
- **every logic part, comparator and supervisor has an LCSC code, and its footprint matches the package bought** (DBV = SOT-23, DCK = SC-70-5, GW = SC-70-6, DCU = VSSOP-8, DCT = SSOP-8, PW = TSSOP-14).

Negative tests (a copy of the scripts, one fault each): removing CON_EN's feedback, feeding U904 the fast BUS_GOOD, putting a VREF leg back to 10k, removing PERIPH_OK's pull-down, and putting a DCKR part on a SOT-23-5 footprint each fail as they should.

**Diagram check:** 64 wires (135 part-on-net links) and 154 designators against the Draft9 netlist: 0 problems.

**Designators:** every Draft8 designator keeps its part or its job, except the ones listed under "Changed in Draft9" above. Gaps: C1724, D1704. New: R516, R771–R777, C737–C741, U720–U722, R924, R925, C909–C911, U904, U905, R1826, R1827, U1721, C1727. Deterministic: a re-run gives byte-identical files.

## ERC (Draft8, kept for history)

**1 error, 0 warnings:** the same intended U302 VOUT ↔ U303 V3 tie as every draft since Draft1. Draft8 adds no ERC errors or PWR_FLAGs.

**Netlist check:** 717 parts (38 DNP), 408 nets, 0 pin mismatches. 252 structural checks (217 in Draft7), 0 problems. The 35 new checks cover the I²C address map (worked out from the address pins; nothing at 0x48), the trip latch's power-on window, the brake AND, K1's hold resistor, no DAC-side pull-ups, every module input leaving a buffer powered from MOD_3V3 (BOOT0 included), the mode-B stretcher pull-up, the MDDS_OE_N diode, and that REGEN_I and REF_SENSE have identical front ends (a test with one cap's value changed fails as it should).

**Diagram check:** 61 wires (128 part-on-net links) and 146 designators against the Draft8 netlist: 0 problems.

**Designators:** every Draft7 designator keeps its part. The only value changes are the ones listed below: C716, C735, C736, R610, R723, and the four REGEN_I/REF_SENSE filter caps (15 nF C0G → 15 nF C0G 1 %). R1628/R1629 are gone (a gap). New: R613, R770, C908, U903, C1505, U1503, R1716, R1717, C1724–C1726, D1704, D1705, U1719, U1720.

## Draft10 vs Draft9

From the checker's "Re-check (Draft9)" (pass after fixes, no hardware blockers) and the lead's decisions on it.

### Hardware: one resistor

- **R926 1M from BG_RC to GND** (R_BG_PD). If R924 (27k) opens, C910 now decays through R926 and the brakes engage after 0.7–1.6 s. Before, the Schmitt input floated on C910 and held its last state, so a later bus loss wouldn't have engaged the brakes through this path.
- **Cost:** the high level drops to 3.12 V minimum (VT+ is 2.00 V max). Timing barely moves: the brakes engage **17 / 29 / 42 ms** after BUS_GOOD_FAST falls (was 18 / 31 / 44) and may release 12 / 21 / 30 ms after it rises. Parked: 0 (BG_RC is on PERIPH's side).
- **Check:** `check_netlist.py` now requires exactly one 1M from BG_RC to GND (R_BG_PD). A negative test with R926 removed fails as it should.

### Firmware rules for Draft10 (the full list; supersedes Draft9's)

1. **WWDG reset scope (S4):** both cores set WW1RSC = WW2RSC = 1 at every boot and read it back every tick; a 0 blocks arming. No CPU-local resets in the field.
2. **REMOTE_START (S5):** the core that owns the TCA9534 credits its own P4 pulse as "Start seen". It pulses P4 high for 200 ms, then low (≥ 50 ms low between pulses), and writes P4 low first at boot.
3. **TCA9535 outputs (S7):** write the output registers to 0 first at boot, then make the pins outputs.
4. **ADS7828:** PD1 = 1 (internal reference on) in every command while awake; PD = 00 only before deep sleep. **U1603: read REGEN_I and REF_SENSE single-ended and subtract; never differential** (−IN must stay within ±0.2 V of ground, SBAS181C).
5. **I²C:** never write to 0x48.
6. **PERIPH first:** before trusting P1 (ESTOP_SENSE), the jumper bits P04/P05 or anything else on 3V3_PERIPH, **check PERIPH_OK (U504 P5) is HIGH**, a PERIPH-powered input. With PERIPH off, P1 reads LOW, which means "released": the unsafe direction.
7. **PERIPH timing:** PERIPH stays on **≥ 50 ms before arming**, and stays off **≥ 50 ms before turning back on** (so the supervisor and the RCs reset fully).
8. **Failed arms:** **at most 2 failed arms in a row** (F703's sake: each dead-short arm puts up to ~62 J into R723). After 2, **only a Start press at the robot clears the lockout, and only after a 60 s cool-down** (estimate, to confirm on the bench by measuring R723's and F703's temperature after two dead-short arms). REMOTE_START does not clear it. **The count survives resets but not a power-off** (keep it in RTC memory, not flash).
9. **Bus checks, timed from K_BUF going high** (Draft10; replaces Draft9's "0.3 s after Start", the lead's error). Firmware takes K_BUF's edge as **the first 10 ms poll after Start with TCA9534 P2 (K1_SENSE) HIGH and P7 (K1_COIL_SENSE) LOW**. MOTOR_POWER_SENSE (GPIO35) must be **≥ 40 % of PACK_SENSE (GPIO36) at 0.3 s** and **≥ 85 % at 1.0 s** (same /15 ratio on both). Either failing drops the heartbeat and **counts as a failed arm** (rule 8). The slowest healthy charge (16 V, 8.45 mF, 27R +5 %) is 63 % at 0.3 s, and the contactor has closed by 0.90 s (87 % on precharge alone at 1.0 s).
10. **VREF:** calibrate per wheel; gain 0.625 (0.618–0.632), full scale 2.06 V typ. **Cap the DAC code per wheel at its calibrated 60 A code.** Until a wheel is calibrated, use **2038** as the fallback: safe at the best corner, but only about **33 A** at the worst corner.
11. **BUS_GOOD_FAST** is TCA9535 P11. The brakes use their own ~30 ms copy, so **command no torque until about 50 ms after BUS_GOOD_FAST returns, and for 50 ms after every arm** (agreed with Firmware; the brakes may release up to 30 ms after the drivers re-enable).
12. **Weld detection (GPIO35):** allow ~4.4 s after a trip. In mode B, the module must be powered.

### Stale text fixed

- **Timing table (Draft7 additions):** NRST stretch is now R610 180k, 0.29 / 0.42 / 0.50 s; the low-bus row says BUS_GOOD_FAST and adds BUS_GOOD_BRK's 17–42 ms; precharge is R723 27R, ≥ 93.7 % at 8.45 mF.
- **6e table:** contactor closed before PRE_WIN's minimum by **0.82 s** (16 V, 8.45 mF; was 0.88 s), with a bus-ready row.
- **Open item 5:** the 1G3208 part is closed (U901 and U1717 are 1G32s now).
- **`design.py`:** the sheet 16 comment and the VREF top resistor's note (it prints on the schematic) now say × 0.625, 0–2.15 V; PERIPH_OK's notes say 2.91 V minimum; the sheet 7 note says 27R.

### Bench list

- **New open item 54:** log 3V3_PERIPH's minimum during an ESP32 WiFi transmit burst while K1 pulls in. A dip below the supervisor's 2.75 V would trip the latch: a nuisance, not a hazard.
- Still open: item 52 (the power boards' standby draw on MOTOR_BUS during precharge) and item 53 (the 60 s cool-down).

## Draft9 vs Draft8

From the lead's decisions on the checker's Draft8 re-check (the "Re-check (Draft8)" section of `Reviews/2026-12-23-MainBoard-Draft7-CheckerReview.md`), Firmware's items (via the lead), and the JLCPCB audit (`ElectricalTeam/Tools/JlcpcbRules/Audit-2026-12-23.md`). Numbers: `design_calcs.py`, "== Draft9" and the VREF lines.

### D8-S1: a voltage supervisor replaces the RC POR

- **What:** U1719 is a **TPS3808G30DBVR** (LCSC C189211, 11 371 in stock 2026-12-23). VDD and SENSE are on 3V3_PERIPH, ~MR is tied high, CT is open, and RESET (open drain) is POR_OK with R1716 100k to 3V3_PERIPH. U1720 still makes ~PRE = TRIP_SET_N AND POR_OK. C1724 and D1704 are gone.
- **Numbers (SRC TI SBVS050N):** falling threshold **2.75 / 2.79 / 2.83 V**; rising 2.78–2.90 V (1 % typ, 2.5 % max hysteresis). POR_OK stays low **12 / 20 / 28 ms** after PERIPH recovers, and is valid from VDD = 0.8 V.
- **So a partial dip always re-trips:** any dip below ~2.75 V sets the latch, well above where the AUP1G74 can lose its state (AUP is specified from 0.8 V). A dip that stays above 2.83 V doesn't re-trip, and the latch keeps its state there.
- **Threshold vs "about 2.9 V":** the G30 (2.79 V) is the nearest stocked option that can't false-trip on a good rail. 3V3_PERIPH's minimum (3.2 V) is 0.30 V above its highest rising threshold. The G33 (3.07 V +1.5 % + 2.5 % hysteresis) would need the full 3.2 V: too close.
- **Idle:** unchanged, 0 parked (PERIPH is off when parked). With PERIPH on: 2.4 µA typ, 5 µA max, plus 33 µA in R1716 only while POR_OK is low.

### D8-S2: the brakes get a ~30 ms BUS_GOOD; the drivers keep the fast one

- **What:** BUS_GOOD is renamed **BUS_GOOD_FAST** everywhere (U1704's output: drivers, U_RUN, U_DSE, TCA9535 P11). The brakes get **BUS_GOOD_BRK**: BUS_GOOD_FAST → R924 27k → C910 1 µF X7R → **U905 74LVC1G17W5-7** (Schmitt, on 3V3_PERIPH) → R925 1M pull-down → U904 (SHORT_OK AND BUS_GOOD_BRK) → U903.
- **Timing (Diodes DS35124 thresholds at 3 V, 1 % R, X7R −25/+10 %):**
  - the brakes engage **18 / 31 / 44 ms** after BUS_GOOD_FAST falls;
  - they may release **12 / 20 / 30 ms** after it rises;
  - a sag shorter than ~9 ms can't engage them.
- **Why 27k / 1 µF rather than 270k / 100 nF:** the buffer's input current (±5 µA max, SRC) moves the node ≤ 0.14 V, inside its ≥ 0.35 V hysteresis.
- **The cost:**
  - on a real bus loss the brakes engage up to 44 ms later, and the robot coasts that long (the drivers stop at once on BUS_GOOD_FAST);
  - they release up to 30 ms later after the bus is back;
  - one more Schmitt, one AND, an RC and a 1M.
  - Parked: 0 (U905 on PERIPH; U904 on 3V3 is ~0.1 µA typ).
- **A short trip still brakes at once:** SHORT_OK isn't filtered.

### LEAD CHANGE (D8-S4): the contactor closes only onto a charged bus

- **What:** U705A's output is now **CON_PRE** (K_BUF AND CON_DLY). **CON_EN = CON_PRE AND (BUS_RDY OR CON_EN)** (U722 1G08 + U721 1G32). So the contactor may close only once the bus is ready, and then holds itself for the rest of the arm: a sag under load can't open it. CON_PRE low (K_BUF or CON_DLY) clears it at once, as before.
- **BUS_RDY:** U720 (TLV7031) compares MOTOR_BUS × 1M/64.9k (R772/R773, 0.1 %) with CHAIN_K × 1M/54.2k (R774/R775, 0.1 %). R776 4.7M gives hysteresis, R777 1M pulls it low unpowered, and each input has 10 nF.
- **Power:** from K_BUF through R771 10k + C737 (as U706). **Zero parked:** K_BUF, MOTOR_BUS and CHAIN_K are all dead.
- **Builder detail:** the reference is CHAIN_K (PACK_PROT less ~0.05 V across K1's contact, est), not PACK_PROT. CHAIN_K is dead when parked, so its divider costs nothing; on PACK_PROT it would cost ~28 µA.
- **Thresholds** (% of CHAIN_K; 0.1 % resistors, ±10 mV offset, 3V3 3.2–3.4 V):

| Pack | Rising (close allowed): min / typ / max | Falling (before the close only) |
|---|---|---|
| 16.0 V | 84.4 / **85.4** / 86.5 % (13.63 V) | 80.0 / 81.0 / 82.1 % |
| 24.0 V | 84.8 / **85.4** / 86.2 % (20.47 V) | 81.8 / 82.5 / 83.2 % |
| 29.4 V | 84.9 / **85.4** / 86.0 % (25.08 V) | 82.5 / 83.1 / 83.6 % |

- **Timing** (27R ±5 %, two S2M at 0.55–0.9 V each at the end of the charge, est): Start → bus-ready

| Pack | 7.04 mF | 8.45 mF | Standby bus load that would stop the close (worst) |
|---|---|---|---|
| 16.0 V | 0.42 / 0.53 / 0.71 s | 0.51 / 0.64 / **0.85 s** | 15 mA |
| 24.0 V | 0.39 / 0.46 / 0.53 s | 0.47 / 0.55 / 0.64 s | 58 mA |
| 29.4 V | 0.38 / 0.44 / 0.49 s | 0.46 / 0.52 / 0.59 s | 87 mA |

- **Against the 0.63 s minimum:** the contactor closes at max(CON_DLY 0.63–0.79 s, bus-ready). The worst case is 0.85 s at 16 V and 8.45 mF, so 0.90 s with pull-in, against PRE_WIN's 1.72 s minimum: **0.82 s of margin** (0.20 s needed). Above ~24 V the bus is ready before CON_DLY, so nothing changes.
- **If precharge fails** (R723 or F703 open, a shorted bus): BUS_RDY never rises, K-main never closes, PRE_WIN ends, PRE_DONE latches 0, and SW_24V stays off. Firmware's 0.3 s check is the backup.
- **TO MEASURE:** the power boards' standby load on MOTOR_BUS during precharge. At a 16 V pack, more than ~15 mA stops the close. That fails safe (no arm, firmware's lockout counts it), but it would stop arming on a nearly flat pack. If the bench shows it, R775 alone sets the ratio (e.g. 51.1k → ~81 %).
- **A welded contactor** makes R772 draw ~28 µA from the bus, as R_MB_TOP already does.
- **Cost:** 1 comparator, 2 gates, 9 passives.

### VREF headroom (Firmware's flag)

- **What:** the four VREF lower legs (R1631, R1633, R1635, R1637) are **20k 1 %** (were 10k); the top stays 10k. With the power board's 100k pull-down across the leg: **VREF = DAC × 0.625** (0.618–0.632).
- **Worst corner** (DRV8701 AV 22, VOFF 250 mV, gain 0.618, 3V3_PERIPH 3.2 V, RSENSE 1.01 mΩ): **77.7 A full scale** (target ≥ 72 A; Draft8 gave 56 A at this corner). ICHOP = (VREF − VOFF) / (AV × RSENSE), SRC TI DRV8701 datasheet.
- **VREF input range:** max VREF is 2.15 V (3.4 V × 0.632). The DRV8701 accepts 0.3 V to AVDD (≥ 4.4 V).
- **The cost:** at the best corner (AV 18, VOFF 0, 0.99 mΩ, 3.4 V), full scale is **~121 A**, above the short trip (77–120 A). **Firmware caps the DAC code:** code_max = 4096 × (Imax × 18 × 0.99 mΩ) / (3.4 V × 0.632), e.g. 2038 for 60 A. The short comparator trips regardless.
- **Kept:** Q1601–Q1604 still clamp VREF to 0 V while the bus is low. The 10k top limits the DAC's current into a clamp to 0.34 mA.
- **This replaces the S9 figures** (Draft8: gain 0.476, full scale 1.57 V).

### Stock and footprints (item 5): every logic part is one that's in stock

Read 2026-12-23 from each LCSC product-detail page; nothing ordered or quoted. Pinouts are the same as the parts they replace (maker drawings; recheck at layout).

| Part bought | Was | Refs | Footprint | LCSC | Stock |
|---|---|---|---|---|---|
| **74LVC1G17W5-7** (Diodes, Ioff) | SN74LVC1G17DBVR (0) | U704, U902, U905 | SOT-23-5 | C151394 | 11 690 |
| **SN74LVC1G32DBVR** + SN74LVC1G08DBVR | SN74LVC1G3208DBVR (0 in DBV and DCK) | U901 + U904, U1717 + U1721, U721 + U722 | SOT-23-5 | C10096 / C7666 | 106 000 / 225 460 |
| **SN74LVC1G125DCKR** | DBVR (C23654: 0) | U304, U305, U1103, U1104, U1503, U1902 | **SC-70-5** | C7833 | 16 555 |
| **74LVC2G14GW,125** (Nexperia) | SN74LVC2G14DBVR (C12401: 0) | U1707 | **SC-70-6** | C6085 | 18 280 |
| **SN74LVC2G66DCTR** | DCUR (C181970: 0; Nexperia C548667: 0) | U502, U1605 | **SSOP-8 (DCT)** | C2651913 | 5 795 |
| TPS3808G30DBVR | (new) | U1719 | SOT-23-6 | C189211 | 11 371 |
| SN74LVC1G11DBVR | | U903, … | SOT-23-6 | C22046 | 31 965 |
| SN74LVC1G08DBVR | | | SOT-23-5 | C7666 | 225 460 |
| SN74LVC1G00DBVR | | | SOT-23-5 | C7826 | 33 535 |
| SN74LVC1G14DBVR | | | SOT-23-5 | C7835 | 11 940 |
| SN74LVC1G175DBVR | | | SOT-23-6 | C128412 | 43 360 |
| SN74LVC1G240DBVR | | | SOT-23-5 | C7837 | 5 780 |
| SN74LVC1G0832DBVR | | U712, U1715 | SOT-23-6 | C206101 | **675: enough for 5 boards, low** |
| SN74LVC2G08DCUR | | | VSSOP-8 | C91875 | 8 530 |
| SN74LVC2G17DBVR | | | SOT-23-6 | C10429 | 55 570 |
| SN74AUP1G14DBVR | | | SOT-23-5 | C2682131 | 5 465 |
| SN74AUP1G74DCUR | | U1718, U719 | VSSOP-8 | C140267 | 22 820 |
| SN74LVC1G123DCUR | | U601, U602, U701 | VSSOP-8 | C352969 | 2 769 |
| SN74LVC125APWR | | | TSSOP-14 | C7813 | 36 100 |
| TLV7031DBVR | | all comparators, U720 | SOT-23-5 | C2869832 | 78 985 |

`check_netlist.py` now fails if any logic part, comparator or supervisor lacks an LCSC code or sits on a footprint that doesn't match the package bought.

**Also coded in Draft9 (JLCPCB audit):** Molex 43045-2400 = **C277384** (686 in stock, $2.13, 2026-12-23; it *is* on LCSC, Draft7/8 said it wasn't). And the common 0603 passives (100nF, 10nF, 1nF, 0R, 100R, 330R, 1k, 4.7k, 10k, 27k, 47k, 100k, 1M) now carry Basic-library codes, read 2026-12-23 (C14663 100 nF has only 4 000 in stock: enough for 5 boards). **Still "unknown":** 144 fitted lines (the 0.1 % and odd values, power parts, connectors without codes, the "LL N-FET" family): open item 19.

### Nits

1. **Latch wording:** TI SCES644D's table has ~CLR winning: ~PRE and ~CLR both low gives **Q low, ~Q high**, not "both high". Fixed in U1718's note, the sheet 17 note, `design_calcs.py` and S1 below. (Draft6's U719 text says the same thing wrongly; its outcome is unchanged, open item 37.)
2. **VREF09 rule:** Firmware's rule is now "PERIPH on **≥ 50 ms** before arming". That covers VREF09's settle (730 k × 10 nF, ~34 ms to 1 %) and the supervisor's 12–28 ms.
3. **R611 / R613** are noted as a **three-pad pair** (one footprint, either/or) in both parts' notes. Both fitted would feed the dead MOD_3V3 from 3V3 through 200 k.
4. **Footprints match what's bought:** see the stock table.
5. **Open item 23** now has the hot-coil pull-in: no Start below about a 21 V pack on a hot day (est).

### Firmware's items

- **PERIPH_OK (U504 P5, pin 10):** R513 100k from 3V3_PERIPH, R516 1M to GND. It reads a clean LOW with PERIPH off and HIGH (2.91 V min, VIH 2.38 V) with it on. Zero parked. The TCA9535 is full, so it's on the third expander (ESP32 segment); U504 P5 was a spare with a 100k pull-down.
- **P04/P05 (ONB_N, MDD_N) with PERIPH off:** they were floating (10k pull-ups to a dead rail). **Now R1826 / R1827 1M pull them down:** they read LOW ("link fitted") with PERIPH off. 3.3 µA each with PERIPH on; zero parked. They still can't show PERIPH is up, so firmware must not use them for that: use PERIPH_OK. The jumper still works: 10k up vs 1M down gives 3.17 V high.
- **NFAULT is per power board:** TCA9535 P06 = PF_NFAULT_N (front board), P07 = PR_NFAULT_N (rear board), as the sheet labels say.
- **U1603 is read single-ended (lead's correction):** see firmware rule 4; README S6, item 12 and U1603's note are corrected.
- **TCA9535 P11 = BUS_GOOD_FAST** (the drivers' copy), labelled so on sheets 17 and 9 and in this README. The 30 ms brake copy (BUS_GOOD_BRK) isn't read by firmware.

### Firmware rules for Draft9 (superseded by Draft10's list: rules 9, 10 and 11 changed)

1. **WWDG reset scope (S4):** both cores set WW1RSC = WW2RSC = 1 at every boot and read it back every tick; a 0 blocks arming. No CPU-local resets in the field.
2. **REMOTE_START (S5):** the core that owns the TCA9534 credits its own P4 pulse as "Start seen". It pulses P4 high for 200 ms, then low (≥ 50 ms low between pulses), and writes P4 low first at boot.
3. **TCA9535 outputs (S7):** write the output registers to 0 first at boot, then make the pins outputs.
4. **ADS7828:** PD1 = 1 (internal reference on) in every command while awake; PD = 00 only before deep sleep. **U1603: read REGEN_I and REF_SENSE single-ended and subtract; never differential** (−IN must stay within ±0.2 V of ground, SBAS181C).
5. **I²C:** never write to 0x48.
6. **PERIPH first:** before trusting P1 (ESTOP_SENSE), the jumper bits P04/P05 or anything else on 3V3_PERIPH, **check PERIPH_OK (U504 P5) is HIGH**, a PERIPH-powered input. With PERIPH off, P1 reads LOW, which means "released": the unsafe direction.
7. **PERIPH timing:** PERIPH stays on **≥ 50 ms before arming**, and stays off **≥ 50 ms before turning back on** (so the supervisor and the RCs reset fully).
8. **Failed arms:** **at most 2 failed arms in a row** (F703's sake: each dead-short arm puts up to ~62 J into R723). After 2, **only a Start press at the robot clears the lockout, and only after a 60 s cool-down** (estimate, to confirm on the bench by measuring R723's and F703's temperature after two dead-short arms). REMOTE_START does not clear it. **The count survives resets but not a power-off** (keep it in RTC memory, not flash).
9. **Bus-ready backup (to item 3):** if GPIO35 shows the bus below about 50 % of the pack by about **0.3 s after Start**, drop the heartbeat. (At 0.3 s after Start a healthy precharge is ~65–70 % at 8.45 mF, est, allowing for the debounce; K1 then drops before the contactor's 0.63 s minimum.) This counts as a failed arm.
10. **VREF:** calibrate per wheel; gain 0.625 (0.618–0.632), full scale 2.06 V typ. **Cap the DAC code** so no command exceeds the short trip at the best corner (code_max ≈ 2038 for 60 A).
11. **BUS_GOOD_FAST** is TCA9535 P11. The brakes use their own 30 ms copy.
12. **Weld detection (GPIO35):** allow ~4.4 s after a trip. In mode B, the module must be powered.

### Assembly at JLCPCB (from the audit)

- **Standard PCBA:** the ESP32-WROOM-32E (C701341, 9 853 in stock) is "Standard only" at JLCPCB, so the whole board is Standard. On Standard, Basic vs Extended doesn't change the price; each unique part line costs ~$1.53 loading, so fewer unique lines saves money.
- **Single-sided:** every SMT part stays on the top side. Keep it that way at layout.
- **Through-hole JLCPCB fits** (wave or by hand; ≈ $17.6 for 5 boards, +1 day, audit's figure):
  - J101 XT60PW-M (C98732);
  - J1802 / J1803 Micro-Fit 2×12 43045-2400 (C277384);
  - Micro-Fit 1-row: J102, J402, J801, J901–J904 (1×2), J702 (1×4), J701 (1×8) (codes unknown);
  - J1001 Mini-Fit Jr 2-pin;
  - 2.54 mm headers: J401, J502, J601, J905, J1101, J1801, J1901;
  - J1501 2×20 socket;
  - fuse holders F101 / F1001 (C352820, footprint TO VERIFY) and F901 (Keystone 3568);
  - K1 G5V-2;
  - R723 / R730 5 W axial (hand-soldered if not in JLCPCB's library; stood off the board).
- **We fit by hand:** **F703** (thermal cutoff), bonded to R723.
- **JLCPCB doesn't supply:** loose parts (the blade fuses, jumper shunts, crimp housings, the H7 module).
- DNP: J703, J1902 and the mode-B links.

### Idle

**Unchanged within rounding:** 36.8 µA typ, 47.4–62.4 µA hot (was 47.3–62.3), ~237 µA at datasheet/class max. Everything new is on 3V3_PERIPH (the supervisor, U905, PERIPH_OK's divider, R1826/R1827) or on K_BUF / MOTOR_BUS / CHAIN_K (U720 and its dividers): all 0 parked. The three new gates on always-on 3V3 (U904, U721, U722) add ~0.3 µA typ on 3V3 (+0.06 µA from the pack).

## Draft8 vs Draft7

From the checker's Draft7 review (`ElectricalTeam/Jobs/2026-12-RobotBoard/Reviews/2026-12-23-MainBoard-Draft7-CheckerReview.md`, "pass with fixes"), the lead's decisions on it, and Firmware's answers (via the lead, 2026-12-23).

### Must-fix items

| # | What | Draft8 |
|---|---|---|
| **B1** | U1602 sat at 0x48, the DAC7574's broadcast address | **U1602 → 0x4A** (A1 pin 13 to 3V3, A0 GND); **U1603 → 0x4B** (both to 3V3). The I²C map is below. `check_netlist.py` computes every address from the pins. |
| **B2** | K1's held coil sees the full pack (29.4 V vs a 28.8 V max) | **R770 (R_K1_HOLD), 330 Ω 1 % 0.5 W 2010, in the self-hold branch only:** K1 pin 8 → new net K1_HOLD → R770 → K1_COIL_HI. Q702 (Start) still feeds K1_COIL_HI directly, so pull-in gets the full loop voltage. Numbers below. |

**I²C map (B1).** Mode A joins both segments through LNK_SDA_A/LNK_SCL_A, so the map holds for one bus.

| Address | Part | Bus |
|---|---|---|
| 0x20 | U501 TCA9534 | safety |
| 0x21 | U1601 TCA9535 | safety |
| 0x22 | U504 TCA9534 | ESP32 segment |
| 0x3C | OLED | ESP32 segment, behind U502 |
| **0x48** | **reserved: the DAC7574's broadcast address** (write only; it answers whatever A1/A0 say: SRC TI SLAS375, "Broadcast Address Byte") | — |
| 0x4A | U1602 ADS7828 (ISENSE ×4, TEMP ×2, charger pin 3) | safety |
| 0x4B | U1603 ADS7828 (REGEN_I and REF_SENSE pairs) | safety |
| 0x4C | U1604 DAC7574 | safety, behind U1605 |

- **General call (0x00):** nothing answers it. The DAC7574 says general call is "not supported" (SRC); the TCA9534/9535 and ADS7828 datasheets don't describe one.
- **Firmware rule: never write to 0x48** on either segment.

**K1 hold (B2)** (`design_calcs.py`, "Draft8"; the loop drop is 0.3 V, est; the opto branch is included):

| Pack | Coil | Coil voltage held | Coil current | R770 power | Opto margin (CTR 10 %) |
|---|---|---|---|---|---|
| 29.4 V | cold, −10 % (1037 Ω) | **21.6 V** (max 28.8 V) | 22.7 mA | **0.17 W** (0.5 W part) | ×6.1 |
| 24 V | nominal 1152 Ω | 18.0 V | 17.2 mA | 0.10 W | ×5.0 |
| 16 V | +10 % (1267 Ω) | **12.2 V** | 10.6 mA | 0.04 W | ×3.1 |
| 16 V | hot: +10 %, +15 % copper (1457 Ω, est) | 12.5 V | **9.6 mA** (46 % of the rated 20.8 mA) | 0.03 W | ×3.2 |

- **Omron gives must-operate (75 %) and must-release (5 %), but no must-hold.** Holding at 46 % of rated current is normal for this class, but it isn't a datasheet figure. **Bench: K1 holds at the lowest pack voltage, with a hot coil** (open item 47).
- **Pull-in** through Q702 still puts up to 29.1 V on the coil, for the Start press only.
- **TO VERIFY: the LEV100 contactor coil's maximum against 29.4 V** (open item 48). The contactor coil sees the full pack.

### Should-fix items

| # | What | Draft8 |
|---|---|---|
| **S1** | Trip latch U1718's power-up state was undefined | **It powers up tripped.** ~PRE = TRIP_SET_N AND POR_OK (U1720, 74LVC1G08). POR_OK: R1716 100k from 3V3_PERIPH, C1724 100 nF, U1719 74LVC1G17, low for **3.7 / 6.9 / 10.4 ms** after PERIPH rises. D1704 (BAS416) empties the RC at once when PERIPH drops, so a glitch re-runs the window. **What happens:** <ul><li>Normal power-up (motor power cut, so ~CLR is low): both inputs are active for a few ms; ~CLR wins (TI: Q low, ~Q high; **Draft9 wording fix**), so the latch ends **cleared**.</li><li>PERIPH comes up mid-drive (bus live, chain held): it stays **tripped** until motor power is cut.</li></ul> The old open item 43 suggestion is deleted; the item is closed. |
| **S2** | R1628/R1629 (DAC-side 10k pull-ups to 3V3_PERIPH) | **Deleted.** The safety-bus pull-ups serve the DAC through U1605. |
| **S3** | BOOT0 into the module through 330 Ω only | **U1503 (74LVC1G125, Ioff), powered from MOD_3V3, ~OE tied low**, then R1512 330 Ω to M_BOOT0. U504 P2 high with the module off now feeds nothing. `check_netlist.py` checks every module input this way. |
| **S6** | Gains against the power board's Draft3 | <ul><li>ISENSE, REGEN_I and TEMP leave the power board through 10 kΩ: gain **0.476** (100k/100k here), 0.498 for TEMP (1M/1M). Unchanged.</li><li>Power board Draft3 sourced REF_SENSE through ~9.7 kΩ: a 0.14 % gain mismatch (1.1 mV, 1.8 LSB). **Power board Draft4 (1a7b56c, passed its final check): REGEN_I and REF_SENSE both arrive as matched 10.00 kΩ sources, with no capacitor on REF_SENSE there.**</li><li>**Lead's Draft8 addition: identical front ends here.** Both lines of each pair have 100k / 100k 0.1 % and **15 nF C0G 1 %** (was plain C0G), same footprints. Both poles sit at 203 Hz, so a ground shift cancels at all frequencies, not just DC. `check_netlist.py` checks that the two front ends match, part for part.</li><li>**Interface rule, now in the spec's pin 24 row:** REGEN_I and REF_SENSE leave through equal series resistance, matched to 1 % or better.</li><li>~~Differential sampling~~ **Draft9 correction (lead, Firmware): read U1603 single-ended only and subtract.** The ADS7828's −IN must stay within ±0.2 V of ground (SRC TI SBAS181C), and REF_SENSE sits near mid-rail, so a differential read is out of spec. The two single-ended reads (~0.1 ms apart) are well inside the 203 Hz filter, so the ground shift still cancels. The matched front ends still matter.</li><li>**Asked of Power:** buffer SHORT_N/REGEN_N through an SN74LVC1G07 (Ioff), and make REF_SENSE from a matched VS/2 divider.</li></ul> |
| **S7** | R406's note ("Brakes held through boot") | **Corrected.** R406 holds the brakes only from a TCA9535 power-on reset until firmware writes P03. The TCA9535 holds P03 through an ESP32 reset, so after an ESP32 crash the brakes engage when the watchdog drops K1 (≤ 0.29 s default jumper, ≤ 0.59 s open). Firmware rule below. |
| **S8** | Idle budget, and the mode-B feed through R611 into a dead module's NRST | <ul><li>**R611 is now LNK_STRPU_A** (100k to 3V3, fitted in mode A). **R613 (LNK_STRPU_B, DNP)** pulls STR_IN up from **MOD_3V3** in mode B. Nothing feeds a dead module's NRST now; Draft7 fed 17–28 µA on 3V3 (+3–5 µA from the pack).</li><li>**Stretcher on module power-down (mode B):** STR_IN falls with MOD_3V3 and makes one falling edge, so K1 drops (a dead module means stop, as Draft7). STR_IN then stays low with no edges, the '123 times out and Q727 conducts again. Re-arming needs a Start.</li><li>**The budget is redone item by item** (below, and `design_calcs.py` "Idle").</li></ul> |
| **S9** | VREF gain text said "≤ 1 % error" | **VREF = DAC × 0.476** (0.469–0.484 with 1 % parts): 10k/10k here, with the power board's 100k pull-down across the lower leg. **Full scale 1.57 V** (79 A at 20 mV/A); 0.38 mV/LSB. **Firmware calibrates** the VREF trim per wheel. **Draft9: superseded:** 20k lower legs, × 0.625, ≥ 77.7 A at the DRV8701's worst corner ("VREF headroom" under Draft9). |

**S4, S5 and S7's firmware rule** went to Firmware from the lead and are now agreed (below).

### LEAD CHANGE: a short trip engages the brakes in hardware

- **What:** U903 (74LVC1G11) makes **BRK_OK = SW24_BUF AND SHORT_OK AND BUS_GOOD**, and U901's AND input is now BRK_OK. So BRAKE_GATE = (BRAKE_RELEASE OR J905 bypass) AND SW_24V on AND SHORT_OK AND BUS_GOOD.
- **One BRAKE_RELEASE stays common to all four brakes.** J905 (the bypass) is inside the AND, so a short trip or a low bus brakes even with it fitted, as a chain trip already does.
- **R1717 (1M) pulls SHORT_OK down,** so it reads "tripped" when 3V3_PERIPH is off (BUS_GOOD already has its pull-down).
- **Before:** after a short trip the drivers coasted, and the brakes waited for firmware to withhold the heartbeat (≥ 1.3 s). **Now:** the brakes engage within the latch and gate delays (ns), plus the brake gate drive (µs, est).
- **What it costs:**
  - one gate, one cap and a 1M resistor (3.3 µA only while PERIPH is on);
  - **the brakes can release only with 3V3_PERIPH on and the bus above ~13 V.** Pushing the robot by hand with the bypass fitted now needs PERIPH on and a live bus;
  - a false SHORT_TRIP (noise, or a mis-set comparator) now also locks the wheels, not only coasts the drivers;
  - U903 is one more single-point part. If it fails low, the brakes never release (safe). If it fails high, the short-trip and low-bus links are lost, but the brakes still can't release without SW_24V (their gate drive runs from GATE_12V).

### Nits

| # | Draft8 |
|---|---|
| 1 | **R1549 (LNK_CSPU_B) note corrected:** the 10k pull-up is on the ESP32 side of U1501, to always-on 3V3, so CS holds high through an ESP32 reset. The Ioff buffer isolates the module, so there's no back-feed. |
| 2 | **R610 → 180k:** the stretch is **0.29 / 0.42 / 0.50 s** (aim 0.3–0.5 s; must end < 1.2 s). |
| 3 | **D1705 (BAT54 Schottky) between U1709 and MDDS_OE_N** (new net MDDS_OE_DRV, cathode at U1709). U1709 can only pull low (~0.25 V at 33 µA, VIL 0.8 V), so 3V3_PERIPH can't push into a dead 3V3_MOTOR through R1211. **BUILDER CHANGE:** a Schottky, not the review's BAS416, for VIL margin. |
| 4 | **LNK_MB_B note:** with the module off, it loads GPIO35 to ~0.5 V, so in mode B weld detection on GPIO35 needs the module powered. Noted on R1553. |
| 5 | **C735, C736 and C716 (VCAP) are now 220 nF X7R** (100 V 1206, 100 V 1206, 25 V 0805), keeping ≥ 0.1 µF under DC bias. |
| 6 | **TLV7031 hysteresis:** ±8.5 mV half-band (VHYS 17 mV max, SRC SLVSE13J 5.7) is now added to the offset everywhere. U707's ON threshold moves **±0.30 V at the bus**; the low-bus and 5 V comparators shift by ±19 mV at their inputs. Iq is now 900 nA max in the idle hot and max columns. |
| 7 | **The hold's minimum is really ~1.0 s.** HOLD_RC's start and VREF09 share 3V3_PERIPH, so the low-rail/high-threshold corner can't happen. 0.90 s is the uncorrelated bound (`design_calcs.py` prints both). |
| 8 | **ADS7828 reference settling:** covered by Firmware's agreed rule below (reference on while awake). |
| 9 | **Header:** the Draft6 and Draft7 checker reviews are listed. **GPIO35 note (sheet 4):** the bleed starts up to 1.34 s after a trip, so allow ~4.4 s in all. |
| 10 | **J1801 (mode jumper) note:** an intermittent shunt coasts the robot with the brakes released until firmware reacts, so field units use a retained (latching) shunt or a solder jumper (layout). |
| 11 | **Commissioning tests added** (open item 49): Q727 shorted, U1718 stuck not-tripped, DRV_HELD stuck high. |

### Precharge, for 7.04 mF of bulk (lead)

The power boards now hold 7.04 mF nominal (8 vibration-proof hybrids per wheel); +20 % is 8.45 mF. `design_calcs.py` "Precharge":

| C_bus | R723 | τ | 90 % at | At the contactor's 0.63 s minimum | Energy per charge |
|---|---|---|---|---|---|
| 7.04 mF | 33R (Draft7) | 0.23 s | 0.53 s | 93.3 % | 2.7 J |
| 8.45 mF | 33R (Draft7) | 0.28 s | **0.64 s** | **89.5 %** (step 2.9 V) | 3.2 J |
| 7.04 mF | **27R** | 0.19 s | 0.44 s | 96.4 % | 2.7 J |
| 8.45 mF | **27R** | 0.23 s | 0.53 s | **93.7 %** (step 1.75 V) | 3.2 J |

- **R723 → 27R 5 W** (resized): 33R missed 90 % at the contactor's minimum with +20 %.
- **Dead-short bus:** 1.02 A, **28 W peak, 62 J** over the longest PRE_WIN (2.21 s), up from 23 W / 51 J.
- **Pulse rating, TO VERIFY:** a 5 W wirewound of the Vishay AC05 class takes ~10 × Pn for 5 s (50 W, 250 J, est), so one dead-short arm uses ~25 %. Repeated arms into a short: F703 (the thermal cutoff on R723) opens. Normal charges (3.2 J) are no thermal load.

### BUILDER CHANGE 7 (Draft8): R714 moves to 3V3_PERIPH

- **Why:** the hot idle case still topped 60 µA. R714 (the 100k ESTOP_SENSE pull-up) drew 33 µA on 3V3 in the normal parked state (e-stop released, contact closed): the biggest item on 3V3. This saves **6.3 µA from the pack**.
- **What changes:**
  - TCA9534 P1 is valid only with PERIPH on; parked, it reads LOW ("not pressed").
  - The hardware path (U1701 → U1702) is on PERIPH already, so it's unaffected.
  - The e-stop still breaks the stop loop and drops K1 in hardware, whatever P1 reads.
- **Firmware:** turn PERIPH on before trusting P1 (it must be on to arm anyway). Don't use P1 as a deep-sleep wake source.
- **Undo** by moving R714 back to 3V3 if Firmware needs P1 while parked. That costs +6.3 µA.

### Idle budget (S8), redone item by item

From the pack, mode A. Mode B is now the same (see S8). Full table: `design_calcs.py` "Idle"; summary in "Idle-current audit" below.

| Case | Draft7 | **Draft8** |
|---|---|---|
| Typical, 25 °C | 44 µA | **36.8 µA** |
| Hot (~60 °C), 5 µA of hot FET leakage | ~52 µA | **47.3 µA** |
| Hot, 20 µA of hot FET leakage | ~62 µA | **62.3 µA** |
| Mode B, extra | +3–5 µA (R611) | **~0** |
| Datasheet/class maximums | over 60 µA | ~230 µA (C209 0.1CV, C101 0.01CV and LVC max alone) |

**Stated plainly: the hot case still tops 60 µA at its upper end (62.3 µA).** That comes entirely from the estimated hot leakage of Q708 + Q710 (20 µA, est). With 5 µA of it, the hot case is 47 µA. The fix, if the bench shows it: low-IDSS parts for Q708/Q710 (open item 20).

Draft8 also counts C209 in the typical case (+0.4 µA) and uses the TLV7031's 900 nA max when hot.

### Firmware rules (agreed with Firmware, via the lead, 2026-12-23)

1. **WWDG reset scope (S4):** both cores set WW1RSC = WW2RSC = 1 at every boot and read it back every tick; a 0 blocks arming. No CPU-local resets in the field. An M4 SYSRESETREQ goes in the bench scope test, with an IWDG reset.
2. **REMOTE_START (S5):** the core that owns the TCA9534 credits its own P4 pulse as "Start seen" within the same window. It pulses P4 high for 200 ms, then low (at least 50 ms low between pulses), and writes P4 low first at boot. (A stuck-high P4 would disable the physical Start button.)
3. **TCA9535 outputs (S7):** write the output registers to 0 first at boot, then make the pins outputs. In mode A this is a second layer behind the chain watchdog, with the jumper at its default.
4. **ADS7828 (nit 8):** the internal reference stays on while awake (PD1 = 1); PD = 00 only before deep sleep. That removes the reference settling after each read.
5. **I²C:** never write to 0x48 (B1).
6. **P1 (ESTOP_SENSE):** valid only with PERIPH on (BUILDER CHANGE 7).
7. **VREF:** calibrate per wheel; gain 0.476, full scale 1.57 V (S9). **Draft9: see "Firmware rules for Draft9" (gain 0.625, cap the DAC code).**
8. **Weld detection (GPIO35):** allow ~4.4 s after a trip (nit 9). In mode B, the module must be powered (nit 4).

### BOM and stock (LCSC, read 2026-12-23)

| Part | Use | LCSC | Stock 2026-12-23 |
|---|---|---|---|
| SN74LVC1G17DBVR | U1719 (and U902) | C7836 | **0: flag** (the DCK version, or another Schmitt buffer, at layout). **Draft9: replaced** (Diodes 74LVC1G17W5-7, C151394; U1719 is now a supervisor) |
| SN74LVC1G08 | U1720 | C7832 (DCKR, SC-70) | 61 740; the DBVR wasn't found |
| SN74LVC1G125 | U1503 | C7833 (DCKR, SC-70) | 16 565; the DBVR wasn't found |
| SN74LVC1G00DBVR | U1709 | C7826 | 33 535 |
| SN74LVC1G11DBVR (U903), BAT54 (D1705), 330R 2010 (R770), 27R 5 W (R723), 220 nF 100 V 1206 | | unknown | stock check before ordering |
| DAC7574IDGSR | U1604 | C181233 | 2 443 ($10.07) |
| ADS7828E/2K5 | U1602, U1603 | C701649 | 2 390 |

Stock came from each product-detail page; nothing was ordered or quoted.

## ERC (Draft7, kept for history)

**1 error, 0 warnings:** U302 VOUT ↔ U303 V3 (pin_to_pin). This is the CH340C-at-3.3 V tie, intended since Draft1. The two STM32 VCAP errors went with the STM32 block. Draft7 adds no new ERC errors. The only new PWR_FLAGs are MOD_VIN and MOD_3V3 on sheet 15: MOD_VIN is fed through Q1501, and MOD_3V3 comes from the module.

**Netlist check:** 704 parts, 401 nets, 0 pin mismatches. 217 structural checks, 0 problems.

**Diagram check:** `safety_diagram.py` checked 61 wires (128 part-on-net links) and 144 designators against the Draft7 netlist: 0 problems.

**Input audit (re-run for the new logic):**
- Every new LVC/AUP input is driven by a logic output, tied to a rail, or pulled. That covers U1702–U1718 on sheet 17, U1801–U1806, U1601's outputs (pulled down), and the ADC/DAC address pins (tied).
- Slow nodes go only into Schmitt or comparator inputs:
  - HOLD_RC and the low-bus and 5 V dividers into TLV7031s;
  - DSE_RC into U1712 (1G14);
  - the cable flags into U1713/U1714 (2G17);
  - STR_IN into the '123's ~A;
  - ESOK_IN into U1701 (AUP1G14).
- U1715 (0832), U1716 and U1717 see only buffered logic.

## Draft7 vs Draft6

All designators are Draft7's. The spec items are "Draft 7 changes" 1–20. "Lead n" refers to the lead's interface messages of 2026-12-23: points 1–6, a second message on ADC back-feed, and a third (agreed with Firmware) making drive-port pin 24 REF_SENSE.

### The assumptions (pending the Owner)

Each one is printed on the sheet it affects as "ASSUMED A<n>: …".

| Id | Assumed | Where | If the Owner answers differently |
|---|---|---|---|
| A1 | Split: this board plus two identical power boards (front, rear) on locking 24-pin cables | root, sheets 16, 18 | **One board:** delete J1803 and the PR_ nets (U1804–U1806, Q1603/Q1604, the rear flag pull-ups, the rear dividers on U1603 CH2/CH3). The TCA9535's rear NFAULT/REGEN pins become spares. Or keep both ports and leave the rear unfitted. |
| A2 | Power-board FETs (CSD18540Q5B / IPT007N06N) | root | No effect on this board. |
| A3 | Bought heatsink under each power board | root | No effect on this board. |
| A4 | The H7 is on a plug-in module; the on-board STM32 goes | root, sheet 15 | **No H7 at all:** leave J1501, Q1501 and the B links unfitted; mode A is complete without them. **H7 back on the board:** a new sheet; the mode links stay. |
| A5 | 40 A continuous per wheel, 60 A limit | sheet 7 | Changes the contactor and fuse (still TO SIZE) and the DAC scale. At 20 mV/A the DAC's 1.65 V full scale is 82 A; above ~80 A, change the VREF divider (10k/10k). |
| A6 | The B stop is Firmware's choice | root | No effect on this board. |
| A7 | BRAKE_RELEASE moves to the TCA9535 (P03); GPIO23 becomes TFT MOSI | sheets 4, 9 | **GPIO23 drives the brakes again:** Firmware moves the TFT MOSI, BRAKE_RELEASE goes back to ESP32 pin 37, and P03 becomes a spare output (pulled down). R406's 4.7k pull-down stays either way. |
| A8 | E-stop as Draft6: motor-line e-stop, AUX NC contact, sensed by option A | sheet 7 | **Option B sense** (divider from STOP_RET) reads HIGH = loop closed. U1701 must then become a non-inverting buffer (74AUP1G17 class) so ESTOP_OK keeps its meaning. |
| A9 | The Owner's 2.5" SPI TFT on GPIO2/15/5/23, with RST and BL on U504 | sheets 4, 19 | **Another display:** only J1901's pinout changes. A panel with an SCK pull-up would break the GPIO2 strap, so SCK would have to move. |

### The 20 spec items

1. **STM32 block and J_POWERSTAGE removed.** Sheet 13 (49 parts) and J1203 are gone. The keys p13 and p14 stay unused, so every surviving designator keeps its number.

2. **H7 module socket (sheet 15).** J1501 is a 2×20 2.54 mm gold socket, with two M3 pads (H1501/H1502). The pinout is set here, and the module must match it:

   | Pins | Use |
   |---|---|
   | 1–2 | MOD_VIN |
   | 5–6 | MOD_3V3: the module's own 3.3 V, which feeds our Ioff buffers |
   | 3, 4, 12, 15, 25, 31, 36, 40 | GND (8 pins) |
   | 7, 8, 9, 10 | SCK, MISO, MOSI, CS |
   | 11 | HB |
   | 13, 14 | PWM L, R |
   | 16, 17 | SDA, SCL |
   | 18 | NRST |
   | 19 | BOOT0 |
   | 20 | STRAP |
   | 21, 22, 23, 24 | START, CHG, MB, PACK |
   | 26 | MODE |
   | 27, 28 | PWM read-back L, R |
   | 29, 30, 32–35, 37–39 | spare (9 pins) |

   - **Every line has a series resistor:** 330 Ω, or 100 Ω on NRST.
   - **Lines into the module** go through U1501/U1502: 74LVC125, powered from MOD_3V3, with Ioff. So a powered board can't back-feed an unpowered module.
   - **The analog MB and PACK lines** go through 330 Ω only: ≤ 0.25 mA into an unpowered module, and only in mode B.
   - **Module power:** F1501 (1 A) from PACK_PROT, before the contactor, feeds Q1501, a P-FET high-side switch, onto MOD_VIN. Q1502 drives it from U504 P0 (MODULE_PWR_EN, R1503 pull-down). Parked, it costs only FET leakage.

3. **Mode links** (sheet 15, plus R601/R602 on sheet 6 and R409/R419 on sheet 4).
   - **Naming:** LNK_<name>_A is fitted; LNK_<name>_B is DNP. At layout, an A/B pair on one node shares a 3-pad either/or footprint.
   - **What they switch:**
     - PWM L and R, and the heartbeat;
     - the safety I²C pair and its pull-ups (to 3V3 or MOD_3V3);
     - the M4's inputs: START, CHG, MB, PACK, MODE;
     - GPIO25/33/4/14: PWM and jumper sense in mode A, SPI SCK/MOSI/MISO/CS in mode B;
     - the PWM read-back;
     - the module's strap;
     - the stretcher's enable.
   - The CS pull-up (R1549 10k) sits on the H7 side.
   - **GPIO14 is shared;** flagged to Firmware.

4. **Third expander U504:** TCA9534 at 0x22, on the ESP32 segment and always-on 3V3. It has no reset pin and no internal pull-ups, so it holds its outputs through an ESP32 reset. Every output has a 100k pull-down.

   | Pin | Use |
   |---|---|
   | P0 | MODULE_PWR_EN |
   | P1 | NRST_PULL → Q1503 (H7 NRST is open-drain, low only) |
   | P2 | H7_BOOT0 (330 Ω to the socket) |
   | P3 | TFT_RST |
   | P4 | TFT_BL |
   | P5–P7 | spares |

5. **NRST stretcher (sheet 6).**
   - **The chain:** U602 '123 → U603 → STR_OK → **Q727 (Q_STR), in series in K1's coil path** (Q_WDT → Q_STR → Q_CHG). The '123's ~A is a Schmitt input on STR_IN; R611 (100k pull-up) keeps it idle in mode A or with no module.
   - **The pulse:** 0.24 / 0.35 / 0.41 s (150k × 2.2 µF X7R), against K1's 3 ms release and the 1.2 s limit.
   - **Enabled** only by R1557 (LNK_STR_B). See BUILDER CHANGE 1.

6. **Two I²C segments.**
   - **Safety bus (SAFE_SDA/SAFE_SCL):** U501 TCA9534 0x20, U1601 TCA9535 0x21, U1602/U1603 ADS7828 0x48/0x49 (**Draft8: 0x4A/0x4B**, B1), U1604 DAC7574 0x4C (behind U1605).
   - **ESP32 segment (SDA/SCL):** U504 0x22, and the OLED (0x3C) through U502/U503, with Draft6's rules kept.
   - **No address clashes,** even in mode A, where R1536/R1538 join the two into one bus.
   - **Pull-ups in mode A:** two 4.7k in parallel (~2.35k), plus the DAC side's 10k when PERIPH is on. That stays within the 3 mA sink.

7. **TCA9535 U1601 (0x21).** All 16 pins are used, so there is **no "at limit" input**; Firmware already knows its own current limit from the ADC.

   | Pins | Direction | Use |
   |---|---|---|
   | P00, P01, P02, P03 | out, all pulled down | DIR_L, DIR_R, DRIVE_EN, BRAKE_RELEASE |
   | P04, P05 | in | jumper bits |
   | P06, P07 | in | NFAULT, front board (PF_NFAULT_N) / rear board (PR_NFAULT_N): one per power board |
   | P10 | in | SHORT_TRIP |
   | P11 | in | BUS_GOOD (LOW = LOW_BUS); Draft9: renamed BUS_GOOD_FAST |
   | P12, P13 | in | REGEN front, rear |
   | P14–P17 | in | brake senses |

   **Brake senses (sheet 9), logged only.** Each has 100k from BRAKEn_LO, 680k bias from 3V3_PERIPH, a BAS416 clamp to 3V3 and 1 nF. R915 (10k) pulls the brake feed to GND when SW_24V is off.
   - HIGH = coil present with the FET off, or coil open.
   - LOW = FET on, or SW_24V off with the coil connected.

8. **Drive ports (sheet 18): J1802 front, J1803 rear.** Both are Micro-Fit 3.0 2×12 (43045-2400 footprint, horizontal), with exactly the spec's pinout; `check_netlist.py` checks it against its own copy of the table.
   - **Pin 24 is now REF_SENSE (in, analog), not GND** (lead's third message, agreed with Firmware; the spec's table is updated in this commit). It is the power board's INA240 mid-rail reference through ~10 kΩ. If a power board's BUS− lifts, the cable's ground pins shift that board's ground by about as much as REGEN_I's signal; REGEN_I − REF_SENSE cancels the shift, and REF_SENSE against our ground shows it. **The cable now has 7 ground pins.**
   - **Per-port gates,** all on 3V3_PERIPH, each output through 100 Ω:
     - U1801/U1804: PWM AND DRV_RUN;
     - U1802/U1805: DIR AND BUS_GOOD;
     - U1803/U1806: DRV_SLEEP_EN AND BUS_GOOD, with R1811/R1821 100k pull-downs on DRV_SLEEP_EN.
   - **Open-drain flags** (NFAULT, SHORT, REGEN, BOARD_PRESENT): 10k to 3V3_PERIPH, plus 1 nF.
   - **MDDS30 fallback:**
     - J1801, a 3-pin jumper: 1-2 On-board, 2-3 MDDS30, none = both dead ("change only with power off"). R1801/R1802 pull it up from 3V3_PERIPH.
     - U1202/U1203: 74LVC1G240 inverting Ioff buffers from 3V3_MOTOR, enabled by MDDS_OE_N (U1709: MDDS30 position only), then 100 Ω to pin 22.
     - R1804/R1805: 4.7k pull-downs on PWM_L/PWM_R (the GPIO25/33 side).
     - In the MDDS30 position ONB_OK is low, so our drivers stay asleep in hardware.
   - **Firmware cross-checks** (lead; on the sheet, with Firmware). Both are **latched faults**:
     - **loose BUS−:** a board's wheel currents (ISENSE) over about 20 A while its bus current (REGEN_I − REF_SENSE) reads far less, held about 200 ms;
     - **dead or sagging power-board rail:** TEMP outside the NTC's range, or REGEN_I at rest far from mid-scale.

9. **Driver enable and brake-then-coast (sheet 17, all on 3V3_PERIPH).**

   DRV_SLEEP_EN = hold(K_BUF AND MB_SEL AND ESTOP_OK) AND DRIVE_EN AND On-board AND BUS_GOOD AND SHORT_OK.
   - **The hold:** U1702 → R1704 (330 Ω) + D1702, fast up (0.33 ms) → HOLD_RC (R1705 1M / C1704 1 µF C0G) → U1703, against VREF09 (0.892 V). DRV_HELD stays high **0.91 / 1.13 / 1.34 s** after any of the three inputs falls.
   - **ESTOP_OK** comes straight from ESTOP_SENSE, through R1703 + D1701, into U1701 (AUP1G14, low leakage). See BUILDER CHANGE 6.
   - **LOW_BUS and SHORT_TRIP act at once** (U1711), bypassing the hold.
   - **PWM brakes at once:** U1706 makes DRV_RUN = K_BUF AND BUS_GOOD, which gates every PWM copy.
   - **The bus bleed waits:** Q728 (Q_DIS_HOLD) holds Q713's gate low while DRV_HELD is high.
   - **Firmware must keep 3V3_PERIPH on to drive.** It already must, for the OLED and senses. With PERIPH off, every output here is low.

10. **Short-trip latch U1718:** a 74AUP1G74 used as an S-R latch, with CLK and D low.
    - **Set** (~PRE = TRIP_SET_N, from U1716): by any SHORT_N, or by any NFAULT_N once armed.
      - U1715 makes NF_OK = (NFF AND NFR) OR DSE_DLY_N.
      - Blanking: DSE_DLY_N comes from U1712, after R1715 68k / C1716 100 nF from DSE_INT. It lasts **2.5 / 4.7 / 7.1 ms** after DRV_SLEEP_EN rises (which already needs BUS_GOOD). D1703 resets it at once.
    - **Clear** (~CLR = TRIP_CLR_N, from U1717) = (K_BUF OR DRV_HELD) AND MB_GT5. So it clears only once the chain is dead and the hold is over, or MOTOR_BUS falls below 4.75–5.14 V (U1705).
    - **Outputs:** Q = SHORT_TRIP, to U1601 P10. ~Q = SHORT_OK, into U1711.
    - ~CLR dominates (TI), but it is asserted only when DRV_SLEEP_EN is already low.
    - Sheet note: "after the coast, firmware withholds the heartbeat → the contactor opens → the brakes engage".

11. **Low-bus comparator U1704.** 1M / 75k from MOTOR_BUS, with 3.3M hysteresis from BUS_GOOD, against VREF09. With 1 % parts, 3V3 at 3.2–3.4 V and ±10 mV offset:
    - BUS_GOOD rises at **12.6 / 13.05 / 13.5 V**;
    - it falls at **11.6 / 12.05 / 12.5 V**.

    Reported on U1601 P11.

12. **ADS7828 ×2** (U1602 0x48, U1603 0x49; **Draft8: 0x4A/0x4B**), on always-on 3V3, with the internal 2.5 V reference (firmware's choice; 0.1 µF on REF).
    - **Channels (11 used of 16):**
      - U1602: CH0–3 ISENSE (front L/R, rear L/R), CH4/5 TEMP front/rear, CH6 charger pin 3, CH7 spare (GND);
      - U1603: CH0/CH1 REGEN_I / REF_SENSE front, CH2/CH3 REGEN_I / REF_SENSE rear, CH4–7 spare (GND).
    - **Pairing:** each power board's REGEN_I and REF_SENSE sit side by side (CH0/CH1 front board, CH2/CH3 rear board) with matched front ends. **Draft9: firmware reads both single-ended and subtracts; never differential** (−IN must stay within ±0.2 V of ground, SBAS181C).
    - **Every cable analog input is divided, with no clamp diode** (lead, second message). The 4.8 V worst case lands at ≤ 2.4 V, below the always-on 3V3. So no current flows into the live rail, and ≤ 39 µA per line flows into a dead one.
    - **Values are sized for ~10 kΩ of series R at the power board:**

      | Input | Divider and filter | Gain with 10k source | Bandwidth |
      |---|---|---|---|
      | ISENSE | 100k / 100k 1 % + 15 nF C0G | 0.476 | 203 Hz |
      | REGEN_I, REF_SENSE | 100k / 100k **0.1 %** + 15 nF C0G (matched, so the subtraction cancels) | 0.476 | 203 Hz |
      | TEMP | 1M / 1M + 100 nF | 0.498 | 3 Hz |
      | Charger pin 3 | 10M / 820k (29.4 V → 2.23 V) | n/a | n/a |

    - **ISENSE resolution:** at 20 mV/A, 60 A reads 0.57 V at the ADC, 0.064 A/LSB.
    - **Firmware reads each channel twice:** the 25 pF sample cap kicks the 15 nF nodes by up to 0.17 %. See BUILDER CHANGE 11.

13. **DAC7574 U1604** (0x4C; resets to zero scale at power-up). LCSC C181233: 2443 in stock, $10.07 each; see the BOM table.
    - It runs on 3V3_PERIPH, behind U1605 (74LVC2G66, as the OLED isolator), so the unpowered DAC isn't back-fed.
    - Each output is halved (10k/10k) to VREF 0–1.65 V, 0.40 mV/LSB. 60 A = 1.20 V at 20 mV/A.

14. **TFT header J1901** (1×8: 3V3_PERIPH, GND, SCK, MOSI, CS, DC, RST, BL).
    - U1901 (74LVC125) and U1902 (1G125), from 3V3_PERIPH with Ioff, buffer the five signals.
    - The backlight goes through Q1902 (AO3401A, high side), from U504 P4.
    - **Straps:**
      - R1901: 100k pull-down on GPIO2, which must be low or floating at boot;
      - GPIO15 and GPIO5 keep only their internal pulls (high at boot is normal);
      - R1902: 100k on GPIO23.

15. **Precharge: R723 33R 5W.**
    - **Charge:** τ is 0.17–0.26 s for 5.3–8 mF, so the bus is 91–97 % charged at the contactor's 0.63 s minimum (step 0.8–2.5 V).
    - **Dead-short bus:** 23 W peak, 51 J over the 2.21 s window. Pulse rating TO VERIFY. F703's thermal cutoff is unchanged.
    - **Timing is unchanged:** precharge doesn't move the timers.

16. **Contactor:** one LEV100 assumed, marked "TO SIZE after N2 (160 A design point against 100 A continuous)" in J702's note and on sheet 7. J_CONTACTOR2 stays DNP.

17. **Datasheet fixes (DatasheetChecks-2026-12-23):**
    - **D720:** BZT52C5V1 kept on ESTOP_SENSE (BUILDER CHANGE 5). The MMSZ4689 fails (10 µA at 3 V).
    - **Q706:** DMN10H220L kept (BUILDER CHANGE 4).
    - **BUK9M120 gate, ±10 V DC:** D911 added, a second 8.2 V zener in parallel with D910. Closes open item 32.
    - **G5V-2:** 1152 Ω ±10 %, 20.8 mA; must operate 18 V; release 1.2 V; max 28.8 V; release time 3 ms. All in K1's note and the calcs.
      - **Flag:** a full pack (29.4 V) is 0.5 V over the coil's 28.8 V maximum.
      - **Flag:** K1 won't pull in below a ~18.3 V pack.
    - **LMR36520:** adjustable only, VFB 1 V; the dividers were already sized for it. Shutdown is 5.3 µA typ with no max, and EN must stay ≤ VIN + 0.3 V; Q1101 answers both (BUILDER CHANGE 3).
    - **SN74AUP1G74:** inputs 3.6 V max. U719 and U1718 see only 3.3 V logic.
    - **LM74700:**
      - VCAP cap to ANODE: confirmed.
      - V(ANODE) ≥ 4 V: met, since SW_PRE is ≥ 16 V when on.
      - No CATHODE-to-GND minimum exists, only CATHODE–ANODE −5 V, so D723 stays.
      - Added C735 (47 nF on ANODE) and C736 (100 nF on CATHODE).
      - External FET VGS ≥ 15 V: Q719 (HYG025N06) TO VERIFY.
    - **TCA9534:** VIH is 2.31 V at 3.3 V. Notes updated; every sense already clears it.
    - **TCA4307 and LMR36520:** pinouts confirmed; the symbols' "PINOUT TO VERIFY" is removed.
    - **TLV7031:** offset ±8 mV over −40 to 125 °C (the calcs use 10 mV); hysteresis 2 / 7 / 17 mV at 25 °C only.

18. **Remote Start.** U501 P4 (REMOTE_START, R504 100k pull-down) → R769 1k → D725 BAS416 → START_RAW, the button's own node. So it gets the same 22 ms debounce, the same edge-only one-shot U701 and the same AND U702. A stuck-high line looks like a held button and gives one pulse only. See BUILDER CHANGE 2.

19. **ESP-Prog header J1902** (2×3, DNP).
    - **Pinout:** 1 EN, 2 VDD (not connected), 3 U0RXD, 4 GND, 5 U0TXD, 6 IO0. TO VERIFY.
    - No JTAG.
    - Don't use it with USB plugged in: U305 also drives U0RXD.

20. **Parked budget:** typical ≈ 44 µA (unchanged), hot ≈ 52–62 µA. See "Idle-current audit".

### The lead's interface points (2026-12-23)

1. **Micro-Fit numbering:** row 1 = pins 1–12 and row 2 = 13–24, the same as the power board (43045-2412 there).
   - The 43045-2400 footprint used here has pads 1–12 in one row and 13–24 in the other, so it matches.
   - Stated on sheet 18 and in J1802/J1803's notes.
   - The two boards must agree on the cable's row-to-row orientation at layout.
2. **Outputs low with the bus off.** `check_netlist.py` checks the gating:
   - DIR: U1802/U1805 AND BUS_GOOD;
   - DRV_SLEEP_EN: U1711, and U1803/U1806 AND BUS_GOOD;
   - PWM: U1801/U1804 AND DRV_RUN, which includes BUS_GOOD;
   - VREF: Q1601–Q1604 shunt each VREF to GND while BUS_LOW (from U1606);
   - MDDS_TX: 3V3_MOTOR is dead with the bus.

   Parked, all of these are unpowered, and the power board's pull-downs win.
3. **Analog inputs to 4.8 V,** and (second message) **no back-feed.** Dividers instead of Schottky clamps; see item 12.
   - Note: this board's ADCs are on **always-on** 3V3, so they are powered while parked. A dead 3V3 happens only with the pack disconnected.
   - With the dividers, a power board whose bus is up (robot pushed) puts **0 A into the live 3V3**. Draft7's first cut would have put ~0.15 mA per ISENSE line through its BAT54S into a buck that can't sink it.
4. **Flags:** NFAULT_N, SHORT_N, REGEN_N and BOARD_PRESENT_N pull up to 3V3_PERIPH (10k) on our side. Checked.
5. **Ground scheme:** noted on the root sheet and on sheet 18. See "Ground" below.
6. **REGEN_I scaling:** mid-scale = 0 A, read against REF_SENSE (pin 24). Here it is scaled by 0.476. The power board's local rail is 3.28 V and its INA240 reference is VS/2, so at 0 A REGEN_I and REF_SENSE are both about 1.64 V at the port and **about 0.78 V at the ADC** (1.64 × 0.476), well inside the 2.5 V reference. Firmware's dead-rail window is **0.78 V ± 0.25 V** (corrected 2026-12-23; the earlier "1.14 V for a 4.8 V rail" was stale: 4.8 V is the fault worst case, not the rail). The regen flag trips at ~146 A per board; the A/V scale belongs to the power board, so it is TO MATCH.

### Ground

**The problem:** with this board's PACK− and each power board's BUS− returning separately, the cable's 7 ground pins (8 before pin 24 became REF_SENSE) sit in parallel with the power board's return. About 10 % of the bus current can flow in them (lead's estimate).

**Recommended (the lead's pick, kept): a star point at the pack-negative bus bar,** with this board's PACK− and both power boards' BUS− on one bolt. Then the cable's grounds carry only signal current.

**An on-board alternative I considered:** a small series impedance in this board's signal-ground path to the ports, e.g. a 1–2 Ω resistor or ferrite per port, from the connector's ground pins to board ground.
- It would push the bus current back onto the heavy return.
- But it lifts each port's signal reference by the drop. At a fault current of a few amps, that is volts of offset on the PWM/DIR thresholds and the ISENSE readings.
- **Not fitted; I recommend the star point.** If the bolt can't be shared, the next best is a short, heavy PACK− to BUS− strap at the bus bar.

**Firmware's two cross-checks** (item 8) catch a loose BUS− or a dead power-board rail, and REF_SENSE (pin 24) measures the shift itself.

### BUILDER CHANGEs (spec items done differently, and why)

1. **Item 5: a series FET (Q727) instead of holding WDT_OK low.**
   - WDT_OK is U601's push-pull output; pulling it low would fight the '123.
   - A gate inserted in WDT_OK's path would add a part whose stuck-high failure defeats the watchdog.
   - Q727 sits in series in K1's coil path instead. If it's off (open, or its driver unpowered: R612 pulls its gate down), K1 can't energise, so it fails safe.
2. **Item 18, and Firmware's "AC-coupled" remote Start: DC injection into START_RAW instead.**
   - A coupling cap into the 2.2 µF debounce node shares charge and gives only a fraction of a volt.
   - Through R769 + D725, P4 high puts ~2.6 V on START_RAW. That reaches the one-shot's threshold ~32 ms later (Firmware holds ≥ 100 ms).
   - The edge-only one-shot still gives one pulse for a stuck line. D725 keeps the Start cable's 24 V off P4.
3. **Tracker (items 17 and 20): Q1101, a load switch ahead of U1101, with EN tied to VIN.**
   - The LMR36520's shutdown current is 5.3 µA typ with no max; Draft6 assumed 1 µA.
   - Draft6's EN, driven from 3.3 V logic, broke "EN ≤ VIN + 0.3 V" whenever TRK_VIN was off.
   - Now Q1102 (gate from GPIO27 through R1103, 1k) switches Q1101, and R1111 (100k) bleeds TRK_VIN.
   - Saves ~5 µA parked.
4. **Item 17: DMN10H220L kept for Q706 (Q_CON).** Its gate is 11.4–12.7 V from D722, never 3.3 V. VGSS 16 V and 220 mΩ max at 10 V (DS36720) cover that, so no logic-level replacement is needed.
5. **Item 17: BZT52C5V1 kept for D720 (ESTOP_SENSE).**
   - No 5.1 V zener with a hot leakage spec at 3.3 V was found, and the MMSZ4689 fails at 25 °C.
   - With U1701 added, P1 reads high while the zener leaks ≤ 8.1 µA (VCC 3.2 V). Measure it (open item 34).
6. **Item 9: R1703 (100k) + D1701 to always-on 3V3, in front of U1701.**
   - In a cable fault ESTOP_SENSE can sit at the 5.1 V zener, above an AUP input's 4.6 V abs max.
   - This holds U1701's input at ≤ ~3.9 V. That is above the 3.6 V recommended maximum, but only in that fault.
   - An LVC input (5 V tolerant) would leak up to 5 µA, eating P1's margin.
7. **Item 8: the MDDS30 TX buffer is a 74LVC1G240** (inverting, active-low OE): the "1G125-class inverting" part the spec describes.
8. **Item 12: a second ADS7828** (U1603, 0x49; Draft8: 0x4B), the spec's "or the second ADC", now carrying both REGEN_I and both REF_SENSE as two matched pairs (lead's third message; Draft9: read single-ended and subtracted, not differential). Five spare channels remain for V2.
9. **Item 13: VREF clamp FETs (Q1601–Q1604),** added for lead point 2. The DAC alone would hold VREF low only while PERIPH is on and firmware writes zero.
10. **Items 8 and 9: DRV_SLEEP_EN is also ANDed with BUS_GOOD at each port** (U1803/U1806). This is redundant with U1711, so that a fault in the shared gate can't hold one port awake on a dead bus.
11. **Lead point 3 / second message: dividers on the cable analog inputs, with no Schottky clamps to 3V3.**
    - A clamp into always-on 3V3 would push current into a buck that can't sink it.
    - The cost: ISENSE uses only ~half the ADC range (0.064 A/LSB).

### BOM changes and stock (LCSC, read 2026-12-23 from the product-detail page)

| Part | Use | LCSC | Stock 2026-12-23 |
|---|---|---|---|
| TCA9535PWR | U1601 | C130204 | 13 428 ($1.29) |
| TCA9534PWR | U501, U504 | C783615 | 10 278 |
| ADS7828E/2K5 | U1602, U1603 | C701649 | 2 395 ($5.10) |
| DAC7574IDGSR | U1604 | C181233 | 2 443 (**$10.07**; DAC6574/DAC5574 are pin-compatible, cheaper, stock not checked) |
| SN74LVC1G123DCUR | U602 (and U601, U701) | C352969 | 2 774 |
| SN74LVC1G240DBVR | U1202, U1203 | C7837 | 5 785 |
| SN74AUP1G74DCUR | U1718 (and U719) | C140267 | 22 815 |
| SN74LVC125APWR | U1501, U1502, U1901 | C7813 | 36 095 |
| TLV7031DBVR | U1703, U1704, U1705 | C2869832 | 78 985 |
| AO3401A | Q1902 | C15127 | 1 127 230 |
| Molex 43045-2400 (2×12) | J1802, J1803 | ~~not found on LCSC~~ **C277384** (Draft9 correction, from the JLCPCB audit) | 686 ($2.13), 2026-12-23 |
| 2×20 2.54 mm gold socket, M3 standoffs | J1501, H1501/H1502 | unknown | |
| Other new logic (1G08, 1G11, 1G14, 1G00, 2G08, 2G14, 2G17, 0832, 3208, 2G66, 1G125, AUP1G14), P-FETs Q1101/Q1501, the "LL N-FET" family | | unknown (as Draft6) | Stock check before ordering |

**Removed:** the whole STM32 block (sheet 13), J1201–J1203, R501–R503, R505, R1201–R1206, and the four BAT54S clamps from Draft7's first cut.

**How stock was read:** LCSC's search endpoint refused automated access (Access Denied), so the part codes came from web search and the stock from each product-detail page. Nothing was ordered or quoted.

### Firmware notes (Draft7)

- **3V3_PERIPH:** on before arming and while driving. With it off, the drivers stay asleep and the bleed runs as Draft6.
- **VREF:** write 0 whenever the bus is down; the clamps also force it. The DAC resets to zero at power-up; read back after writing.
- **GPIO25/33:** low or hi-Z in deep sleep. R1804/R1805 are 4.7k pull-downs, so each pin draws 0.7 mA if driven high.
- **GPIO13:** reads low in mode A (R409) and high in mode B (R419, DNP). Check this fits its board-ID / RMT-invert use.
- **GPIO14 is shared:** ONB_N sense (47k + 1 nF) in mode A; SPI CS in mode B, when the M4 reads the jumper through R1550.
- **GPIO2/15/5:** see item 14. Keep the TFT's SCK free of pull-ups.
- **ADS7828:**
  - PD1 = 1 (reference on) in every command while awake; PD1-0 = 00 only before deep sleep (Draft9, as firmware rule 4);
  - read each channel twice, keeping the second;
  - ISENSE, REGEN_I and REF_SENSE gain is 0.476, with the power board's 10k;
  - bus current = (REGEN_I − REF_SENSE) / 0.476, through the power board's A/V (TO MATCH).
- **Cross-checks (sheet 18), both latched faults:**
  - loose BUS−: a board's wheel currents over ~20 A while its bus current reads far less, held ~200 ms;
  - dead or sagging power-board rail: TEMP outside the NTC's range, or REGEN_I at rest far from mid-scale.
- **U504 outputs:** pulled down at power-up. MODULE_PWR_EN, NRST_PULL and BOOT0 default to off, released and flash.
- **REMOTE_START:** hold P4 high for ≥ 100 ms, then low. A second Start needs a low period of ≥ ~50 ms (the debounce must discharge).
- **After a SHORT_TRIP:** it clears only when the chain is dead and the hold is over, or the bus is below ~5 V. Withhold the heartbeat to open the contactor.
- **Mode B only:** powering the module off (MODULE_PWR_EN low) also makes an NRST falling edge, so K1 drops.
- **Weld detection (GPIO35):** the bleed now starts up to 1.34 s after a trip (the hold). Allow ~1.3 s more before calling the contactor welded.
- **Trip latch at power-up:** if PERIPH comes up with the chain already armed and the bus above 5 V, U1718 may power up either way. Tripped is the safe way; firmware then cycles the contactor.

## ERC (Draft6, kept for history)

**3 errors, 0 warnings.** These are the same three intentional ties as in Draft1–Draft5. No new ERC errors in Draft6.

**Netlist check:** 453 parts, 252 nets, 0 mismatches.

**Diagram check:** `safety_diagram.py` checked 50 wires (100 part-on-net links) and 100 designators against the Draft6 netlist: 0 problems.

**Input audit (Draft4 item 12, re-run):** every LVC/AUP gate input is still driven by a logic output or tied to a rail. The new ones: U717 pin 6 (ARMED_L) from U719's Q; U718's input from U702 (START_GATE); U719's ~PRE from U718, ~CLR from U716 (K1_ON); U719's CLK and D tied to GND.

**Fixed during Draft4:** one new power_pin_not_driven error on U706's supply (PW_VCC, fed from the K_BUF logic output through R763), cleared with a PWR_FLAG.

| Count | Type | Where | Why it's intended |
|---|---|---|---|
| 1 | pin_to_pin (power out ↔ power out) | U302 AP2112 VOUT ↔ U303 CH340C V3 | Running the CH340C at 3.3 V means V3 tied to VCC. KiCad's symbol types V3 as an output. |
| 2 | pin_to_pin (power out ↔ power out) | U1302 STM32 VCAP pins 68/103/140 | The three pins share one set of VCAP capacitors. The block is DNP. |

**Fixed during Draft2:** two new power_pin_not_driven errors, both cleared with PWR_FLAGs:
- SW_PRE, which feeds the LM74700's ANODE through the Q_SW24 P-FET;
- TRK_5V, which feeds the tracker buffers' LDO.

**What ERC can't catch:** topology errors on a labelled-stub drawing (the checker said the same). Review the chain with the SVG.

## Draft6 vs Draft5

All designators below are Draft6's. The spec items are "Draft 6 changes" 1–4 (spec at f509cd4), from the checker's Draft5 review (W1 and its notes).

**1 (W1). A Start-set latch: K_BUF = K_SCH AND K1_ON AND ARMED_L.**
- **Why:** the G5V-2 isn't force-guided. A welded pole B usually holds pole A (the hold contact) closed too, so when the coil's path comes back (e-stop released, watchdog recovered, charger unplugged), the coil re-energises with no Start. In Draft5 K1_ON then went high and the board re-armed by itself. Draft5's README said pole A would need "a second weld"; that was wrong.
- **What changed:**
  - U718 (74LVC1G14, new) makes START_GATE_N = NOT START_GATE.
  - U719 (74AUP1G74 D flip-flop, new, used as a set/reset latch): ~PRE = START_GATE_N, ~CLR = K1_ON, CLK and D tied to GND, Q = **ARMED_L**. So ARMED_L is set only while START_GATE is high, and cleared whenever K1_ON is low: any coil drop, and at power-up (the coil is off, so K1_ON is low).
  - U717 is now a 74LVC1G11 3-input AND: **K_BUF = K_SCH AND K1_ON AND ARMED_L.**
  - Part choice: the checker suggested a 74LVC1G74. KiCad's stock library has no 74LVC1G74 symbol, but it has the 74AUP1G74, so the board uses the SN74AUP1G74DCUR with the pins from that symbol (1 CLK, 2 D, 3 ~Q, 4 GND, 5 Q, 6 ~CLR, 7 ~PRE, 8 VCC). The AUP part runs at 3.3 V, drives one CMOS input, and draws ≤ ~0.5 µA (est). An SN74LVC1G74DCU should be a drop-in, TO VERIFY.
- **The PRE/CLR overlap at Start:** Start raises START_GATE (~50 ms, ≥ 40 ms), so ~PRE goes low at once. ~CLR is still low (coil off), so for a moment both are asserted. In a '74 that gives Q = H (and ~Q = H): a set wins while both are held (TI function table: PRE L, CLR L → Q H, ~Q H; TO VERIFY against the AUP datasheet, open item 37). **Draft9 correction:** TI SCES644D has ~CLR winning (Q low, ~Q high) while both are held; U719 still arms, because ~CLR releases while ~PRE is held (open item 37). The coil energises through Q702, U715's LED lights and K1_ON rises within tens of µs (opto turn-on, est), so ~CLR releases while ~PRE is still held for the rest of the ~50 ms pulse: Q stays H with no "both released at once" race. When START_GATE falls, ~PRE releases and Q holds H. ARMED_L is high long before K_SCH rises (pole B closes after the coil operates), so it doesn't move the timing.
- **What a welded armature now does** (pole B welded, and pole A usually held closed with it):
  - At a trip (e-stop press, watchdog, charger), the coil drops, K1_ON falls and clears ARMED_L. K_BUF falls: the contactor opens, precharge, PRE_DONE and SW_24V go off, the bleed comes on, the brakes stay engaged.
  - When the coil's path comes back (e-stop released, watchdog recovered, charger unplugged), pole A re-energises the coil and K1_ON rises, but ARMED_L stays low with no START_GATE. **The board stays disarmed** (contactor open, bleed on, brakes on) until a real Start: the Start button's one-shot, with WDT_OK and CHG_OK.
  - CHAIN_K is live through the weld meanwhile (with the coil on, through pole A too), and the ARMED LED is lit. Firmware sees P2 high and P7 showing the coil on, but no Start on GPIO39: re-arm without Start (see open item 21).
- **What still needs the e-stop:**
  - **Pressing Start with a welded armature arms the board normally.** It can't tell a welded relay from a good one. After that, a coil drop disarms it again (Draft5's K1_ON term), but CHAIN_K stays live through the weld.
  - Removing 24 V from CHAIN_K itself: only opening the stop loop does that.
  - Two faults: the weld plus anything that holds ARMED_L high (U719 stuck set, U718 stuck low, START_GATE stuck high) behaves as Draft5. Plus the Draft5 list (U717 or U703A stuck high, Q706, Q710/Q711 or Q712 shorted).
- **Single failures in the latch** can't arm without Start beyond what a stuck START_GATE already does:

| Failure | Effect |
|---|---|
| U719 Q stuck high, or ARMED_L shorted to 3V3 | Draft5 behaviour (loses only the weld re-arm protection). Firmware's "P2/P7 rising without Start" rule catches the weld case. |
| U719 Q stuck low, U718 stuck high, U719 unpowered | ARMED_L low: never arms. Fail-safe. |
| U718 stuck low (~PRE always asserted) | Q always H (a set wins over a clear): Draft5 behaviour. Same as START_GATE stuck high, which already drives the coil. |
| K1_ON stuck high (U715 shorted, U716 stuck) | ~CLR never asserted, so ARMED_L could stay set: Draft4 behaviour, as Draft5's row. Arming still needs the coil (Start or a weld). |
| U719's ~CLR input open | Floating CMOS input (layout fault): could hold ARMED_L. Keep the trace short; no pull resistor added (K1_ON is a push-pull output). |

- **Idle:** ~0. U718 and U719 sit on always-on 3V3 (≈ 0.1 µA typ each, est); parked, START_GATE is low and K1_ON is low, so nothing else draws.

**2. R753 and R766 are 1 k** (were 100 Ω). Q724/Q725 now do the timer reset; the diodes stay as a backup for a reset FET stuck off. The dump into K_BUF is now ≤ (3.3 − 0.7) V / 1 k ≈ 2.6 mA, inside an LVC output's rating. With the backup alone, the reset takes ~10 ms (5 × 1 k × 2 µF) instead of ~2 ms, and leaves the ~0.4 V residual as before.

**3. C727 is 1 nF** (was 10 nF). `design_calcs.py`, "Arming", with the timers at 0 V: TMR_LO now leads its timer by 10 mV **0.37 ms** after K_BUF rises (was 1.18 ms), so the CON_EN pulse is ≤ ~0.4 ms against the contactor's ~50 ms pull-in. TMR_HI 0.06 ms and PW_TAP 0.03 ms are unchanged.
- **Not the spec's 0.1 ms:** TMR_LO is fed from TMR_HI through R761, and TMR_HI keeps its 10 nF (C726), so TMR_LO follows TMR_HI's slower rise. The model gives 0.11 ms only if C726 is 1 nF too. I kept C726 at 10 nF as written (it filters PD_OK's threshold); say if you want it at 1 nF.
- With the diode backup only (0.4 V residual): TMR_LO 6.4 ms (was 12.4), TMR_HI 3.0 ms, PW_TAP 1.4 ms.
- The tap still settles in < 5 ms, long before any crossing: the delays in the timing table don't move.

**4. Stale text fixed:** open item 21 now says the earliest SW_24V is 1.76 s after CHAIN_K (1.77 s after Start); R723's (R_PRE) note in `design.py` now says ≤ 2.21 s / 36 J.

**Timing:** unchanged from Draft5 (`design_calcs.py` re-run): contactor 0.63 / 0.71 / 0.79 s, PD_OK 1.25 / 1.41 / 1.59 s, PRE_WIN 1.72 / 1.95 / 2.21 s, CHAIN_K → SW_24V 1.76 / 2.02 / 2.33 s, Start → SW_24V 1.77 / 2.04 / 2.36 s.

## Draft5 vs Draft4

All designators below are Draft5's. The spec items are "Draft 5 changes" 1–6, including 5a (spec at 7022b5e).

**5 and 5a. A welded K1 pole B can no longer arm the board.**
- **What changed:**
  - U715 (LTV-817S, new) is a second coil-sense opto. Its LED is in series with U709's, both fed through R751.
  - U716 (74LVC1G14) squares its output into K1_ON, which is high while K1's coil is energised.
  - U717 (74LVC1G08) makes **K_BUF = K_SCH AND K1_ON**, where K_SCH is U703A's Schmitt copy of K1_SENSE.
  - Everything that used K_BUF now needs both CHAIN_K live and the coil energised: the contactor timer and CON_EN, PRE_WIN (and so precharge, Q709), PD_OK, the PRE_DONE latch's CLR, and through PRE_DONE, SW_EN.
  - **5a, bleed:** Q726 (Q_KOFF, new, gate K_BUF) is in series with the sources of Q714 (bleed off) and Q716 (TRIPPED off). The bleed now turns off only while CHAIN_K is live **and** K_BUF is high. Otherwise it's on, and the TRIPPED LED is lit if 3V3_PERIPH is up.
- **What a pole-B weld now does** (stop loop closed, coil dropped by the watchdog, the charger lockout, or an e-stop press then release):
  - CHAIN_K stays live through the weld, but K_BUF stays low.
  - The contactor stays open (Q706 off), precharge doesn't run (PRE_WIN = 0), PRE_DONE stays cleared, SW_24V stays off, and the brakes stay engaged, J905 or not.
  - The bleed is on, so MOTOR_BUS drains and GPIO35 reads off.
  - Firmware sees P2 high (CHAIN_K live) with P7 showing the coil off: a welded pole B. The TRIPPED LED is lit while awake, and the ARMED LED is also lit (it's on CHAIN_K).
  - ~~Releasing the e-stop doesn't re-arm. Pole A must also close (Start, or a second weld) to energise the coil.~~ **Wrong, corrected in Draft6:** the G5V-2 isn't force-guided, so a pole-B weld usually holds pole A closed too; releasing the e-stop (or the watchdog or charger letting go) then re-energises the coil with no Start, and Draft5 re-arms. Draft6's ARMED_L latch closes this; see "Draft6 vs Draft5".
- **What still needs the e-stop:**
  - Removing 24 V from CHAIN_K itself. Opening the stop loop does that, since pole B is fed from STOP_RET.
  - Any **second** fault on top of the weld that makes K_BUF high: U717 or U703A stuck high, or U715/U716 stuck "coil on". Plus Q706, Q710/Q711 or Q712 shorted, as before.
- **Timing:** unchanged. The coil energises before pole B closes, so K1_ON is already high when CHAIN_K arrives, and K_BUF rises with K_SCH as before. On a trip by the coil (watchdog or charger), K1_ON falls as soon as the coil voltage reverses into D702. That's about the contact-opening time sooner than before, so it's faster, not slower.
- **Single failures in the new path** can't turn anything on. U715, U716 and U717 only add a condition to K_BUF, and Q726 only adds one to "bleed off":

| Failure | Effect |
|---|---|
| U715 open, R768 open, U716 or U717 stuck low | K_BUF stays low: no contactor, no precharge, no SW_24V. Fail-safe; P2 + P7 on with nothing happening tells firmware. |
| U715 shorted, U716 stuck "coil on" | K1_ON always high: Draft4 behaviour (loses only the weld protection). |
| U717 stuck high | K_BUF high even with CHAIN_K dead: the contactor and precharge have no supply (CHAIN_K), and Q711 stays off. As Draft4's U703A stuck high. |
| U709's LED open | Both optos dark (series): fail-safe, as above. |
| Q726 open | Bleed always on, also while armed (~1.3 W in R_DIS at 25 V). The bus still charges through the contactor; fail-safe, but measure. |
| Q726 shorted | Draft4 behaviour: the bleed follows CHAIN_K only. |

- **Loads left on CHAIN_K with pole B welded and the coil off** (the parked drain in that fault; Ohm's law, at 25 V / 29.4 V):

| Load | Current |
|---|---|
| ARMED LED D713 via R732 15 k | **~1.5 / 1.8 mA** |
| K1_SENSE divider R711/R712 (100 k / 22 k), clamped by D703 at ~3.55 V | 215 / 259 µA, of which ~50–97 µA into 3V3 through the clamp |
| PRE_ON divider R721/R722 (100 k / 47 k), Q717's gate | 170 / 200 µA |
| SW_ON_K divider R726/R727 (100 k / 47 k), the gates of Q711/Q714/Q716 | 170 / 200 µA |
| Comparator divider R743/R742/R744 (1.06 M) | 24 / 28 µA |
| R757/D721/Q722 (CON_PG): Q721 is off | ~0 (leakage) |
| Q706 (contactor coil) and Q722 off-state leakage | ≤ 1 µA each (est) |
| D715 (Schottky, GND → CHAIN_K) reverse leakage | µA at 25 °C, up to ~0.1–1 mA hot (est, SS16 class; open item 33) |
| K_BUF, the timers, U706, R755, the tap dividers, Q723's pull-up | 0: all on K_BUF or 3V3, and K_BUF is low |
| **Total** | **≈ 2.1 mA at 25 V** (~50 mAh a day), plus D715's leakage. Firmware should alarm on P2-high-with-P7-off rather than let it sit. |

**6. Timer reset FETs (closes open item 28).** Q724 is across C706/C723 (the shared timer) and Q725 across C710/C719 (PRE_WIN). Their gates are KB_N: Q723 inverts K_BUF, with R767 100 k from always-on 3V3. While K_BUF is low, both timers sit at exactly 0 V. KB_N rises in ~20 µs on a drop, and Q724/Q725 then dump the 2 µF in µs. Every re-arm, at any time, gets the full delays: **contactor ≥ 0.63 s, CHAIN_K → SW_24V ≥ 1.76 s.**
- A FET shorted D-S means its timer never runs: no contactor (Q724), or PRE_WIN never ends and so no SW_24V (Q725; F703 then guards R723). Fail-safe.
- A FET stuck off leaves the Draft4 diode reset (D716/D724), with its ~0.4 V residual.
- **Cost:** their off-state leakage discharges the timers, which lengthens the maxima. At 0.1 µA hot (est), PRE_WIN max is 2.21 s and PD_OK max 1.59 s. At 1 µA (a datasheet-style maximum), PRE_WIN max would be 5.1 s and PD_OK 2.9 s. A good arm would then latch 0 (fail-safe, nuisance). Open item 31: pick parts with a low specified IDSS, or measure.
- **Why they're needed with item 2's tap filters:** with only the diode reset, a fast re-arm starts the timers at ~0.4 V while the filtered taps start at 0. Then PD_OK and CON_DLY read falsely high for 3–12 ms (`design_calcs.py`, "Arming"), which is the N1 race again. With the FETs, PD_OK is defined low 0.07 ms after arming, long before U706 has a supply (~0.7 ms through R763).

**1. R763 is now 10 k** (was 100 Ω). U706's supply comes up with τ = 1 ms (R763 × C711), so U706 reaches its 1.6 V minimum ~0.7 ms after K_BUF rises, after PD_OK is defined. On a trip, its input-clamp current is ≤ 0.33 mA. The drop across R763 is ~3 mV at 0.3 µA, or 6 mV at an assumed 0.6 µA maximum Iq (TO VERIFY).

**2. Tap filters:** C726 (TMR_HI), C727 (TMR_LO) and C728 (PW_TAP), each 10 nF C0G. The taps settle in < 50 ms, long before any crossing, so the delays don't move. A 3V3 dip of a few ms no longer moves a threshold. At arming, TMR_LO needs ~1.2 ms to lead its timer by the 10 mV offset. CON_DLY is undefined for that time, which could pulse CON_EN for ≤ ~1 ms; the contactor can't respond to that (50 ms pull-in).

**3. K1_SENSE filter:** C729, 10 nF. With R711/R712 (18 k Thevenin), τ = 0.18 ms. Contact bounce shorter than ~0.15 ms no longer reaches K_BUF. Q711's direct path from CHAIN_K is unchanged.

**Also:** R765 is now 1.65 M (was 1.58 M), moving PRE_WIN to 1.72 / 1.95 / 2.21 s. That keeps 0.13 s between PD_OK's maximum (now 1.59 s, longer with the FET leakage) and PRE_WIN's minimum. R723 now sees up to 16 W × 2.21 s = 36 J.

**P7 opto with two LEDs in series:** 1.26 mA at a 16 V pack, so each opto sinks ≥ 126 µA at 10 % CTR, against 30 µA needed (×4.1).

## Draft4 vs Draft3

All designators below are Draft4's. Numbers come from `Scripts/design_calcs.py` (renamed from `draft3_calcs.py`). Figures marked "SRC" come from the researcher's `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/DatasheetChecks-2026-12-22.md`; everything else is still an estimate, TO VERIFY.

**The big change: the safety-chain timers are now C0G ratio timers read by comparators, not Schmitt gates or a '123.** Items 2, 4, 10, 11 and 12 all pushed the same way:
- the contactor delay needed a min/max ratio of ≤ 2.2 (0.45 s to 1.0 s), and a Schmitt gate's VT+ spread (1.3–2.0 V) alone gives ~2.0, before cap tolerance;
- item 2 needed a second timer with a ≥ 1.2 s minimum, independent of PRE_WIN;
- item 10 rules out the 499 k Rext on U706. At ≤ 200 k, a 1.9 s window needs ~10 µF, and C0G doesn't exist there (X7R's spread would push SW_24V past 2.5 s);
- item 12 rules out RC nodes on standard CMOS inputs.

Each timer is an RC from K_BUF (1 M 1 % and 2 × 1 µF C0G, τ = 2 s) read by a TLV7031 against a 0.1 % tap of K_BUF. The threshold is a fixed fraction of the same K_BUF, so neither 3V3 nor a Schmitt threshold enters the timing: the spread is the cap (±5 %), the resistor (±1.5 %), the comparator offset (8 mV SRC at 25 °C, 10 mV assumed hot) and the reset diode's leakage. No LVC input sits on any timer node any more.

**1. GATE_12V can't back-feed SW_24V (S1).** D1004 (1N4148W, new) is in series with R1004, anode on SW_24V (via net G12_IN). After a trip, C1001/C1002 can no longer lift SW_24V to ~12 V, so SW24_SENSE, U902 and P6 stay low and the brakes stay in their zener clamps. It carries ≤ ~24 mA at 29.4 V. Firmware no longer needs the 50 ms P6 debounce the checker suggested as a stop-gap.

**2. A short PRE_WIN can't break the 1.2 s minimum (S2).**
- U710's D input is now **PD_OK** from U714 (TLV7031, new): high only once the shared timer (R717 1 M, C706 + C723 1 µF C0G) passes 0.506 × K_BUF (taps R760 1.96 M / R761 825 k / R762 1.18 M, 0.1 %). **PD_OK: 1.25 / 1.41 / 1.52 s**, so ≥ 1.25 s at worst case with hot leakage.
- U710 samples PD_OK when PRE_WIN ends. A PRE_WIN that ends early (an open timing part) latches 0, and SW_24V stays off until the next arm. A PRE_WIN that never ends never clocks U710. Both fail safe.
- PRE_WIN's own timer is independent of PD_OK's: different R, C, taps and comparator. PRE_WIN's minimum (1.67 s) is 0.16 s past PD_OK's maximum (1.52 s), so a good arm always latches 1.
- '123 pin leakage: U706 is no longer a '123 (see item 10). The remaining '123s have it in their table (6d): ±0.25 µA SRC.

**3. ESTOP_SENSE: R714 is now 100 k (S3 fallback).** The researcher couldn't find IR at 3.3 V for any candidate zener (BZT52C5V1 or MMSZ4689). With 100 k, P1 reads high up to 9.6 µA of leakage, so D720 may leak ≤ 8.6 µA hot (TCA9534 1 µA, from memory). Cost: 33 µA on 3V3 while the e-stop's 2nd contact sits closed (+18 µA vs 220 k, ≈ +3.4 µA from the pack). See the idle audit.

**4. Contactor delay 0.63 / 0.71 / 0.76 s (S4).** U713 (TLV7031, new) compares the shared timer with 0.298 × K_BUF and drives CON_DLY; U703B no longer does. It ends 0.86 s before PRE_WIN's minimum, even with 50 ms pull-in (0.2 s asked). At 2 mF of bus, 0.63 s is 6.7 τ of precharge; at 10 mF, 1.3 τ (~74 %).

**5. Gate ratings (S5).**
- **Q901–Q904 stay BUK9M120-100EX; their gates are now clamped to ≤ 8.7 V.** VGS max is ±10 V per a DigiKey snippet (unverified), so I designed for ±10 V. Q906 now feeds BRAKE_G12 through R914 (4.7 k, new), and D910 (BZT52C8V2, new) clamps it. A logic-level part is fully on at ~7.5–8 V. It costs ≤ ~1 mA from GATE_12V while the brakes are released, and the gates charge in ~15 µs. I kept the 100 V part rather than a ±20 V BUK7M: the 80 V BUK7Ms in KiCad's library leave little room above the ~56 V coil-clamp peak plus pack transients.
- **Q722 is now a 60 V P-FET (ZXMP6A13F class**, as Q_START and Q_PS), drawn with the generic P-MOS symbol like them.

**6. CON_LSG pull-down:** R759 100 k (new) keeps Q721 off if R735 opens.

**7. D723 is now an ES2D** (2 A 200 V fast silicon, SMA), not the SS36 Schottky. Its hot leakage is µA-class, not mA. **Corrected wording:** D723 carries the brake coils' current, and whatever current the wiring inductance pushes, once SW_24V goes below GND. It doesn't share the pump's freewheel current: that stays in its own loop through D1002.

**8. Q704 is now a BSS138** (Vth 0.8–1.5 V, from memory, TO VERIFY), so the 0.44 V on CHG_INH_N with a charger in keeps it off. 50 V, K1 coil ~21 mA (1152 Ω, SRC snippet).

**9. GATE_12V at a 16 V pack: R1004 is now 680 Ω** (was 1.5 k). At 16 V: (15.7 − 0.7 − 12 V) / 680 Ω ≈ 4.4 mA, against ~1 mA for the brake clamp and BRK_PG, plus the UCC27511's quiescent current and the pump's PWM gate charge (both TO VERIFY: e.g. 60 nC × 20 kHz = 1.2 mA). At 29.4 V: 24 mA, 0.40 W in the 0.75 W 2010 part, 0.29 W in D1001 (1 W) and 24 mA in D1004. If the zener does drop out at 16 V, GATE_12V sags; the brakes still work down to ~5 V of gate, and the clamp then simply doesn't conduct.

**10. Every '123 inside TI's characterised Rext range (≤ 200 k).**
- **U601 (watchdog):** Rt 165 k (was 499 k), **3 × 1 µF C0G** (C602, plus C604 and C605 new). Jumper resistors 165 k (1-2) and 71.5 k (2-3). Timeouts unchanged: ~0.5 s / 0.25 s / 0.15 s. Table in 6d.
- **U701 (Start pulse):** 49.9 k × 1 µF was already inside the range; unchanged.
- **U706 is no longer a '123.** It's the PRE_WIN comparator (TLV7031): R736 1 M (was 499 k Rext), C710 + C719 1 µF C0G between PW_RC and GND, taps R764 1.00 M / R765 1.58 M (0.612 × K_BUF). **PRE_WIN 1.67 / 1.90 / 2.04 s.** C720 is removed (a gap).
- K = 1.0–1.1 is confirmed by SRC at 10 k / 0.1 µF. TI gives no K for Cext ≥ 1 µF, so U601 and U701 still need measuring on the first board (open item 26).

**11. U706 trigger order:** moot, since U706 is no longer a '123. The two remaining '123s have CLR tied to 3V3 and trigger on B alone (U601 from the AC-coupled heartbeat, U701 from the Start debounce RC), so their trigger order is defined.

**12. No slow node into a standard CMOS input.** I audited every LVC gate input against the netlist:

| Input | Driven by | Status |
|---|---|---|
| U705 (2G08): K_BUF, CON_DLY, SW_DLY, MB_SEL | U703A Schmitt; U713 comparator; U704 Schmitt; U712 gate (via R745 0 Ω) | OK. The DNP AUX-contact option (R746) is a contact through a 100 k / 15 k divider with no capacitor: fast but bouncy, so OK. |
| U712 (1G0832): CMP_HOLD, SW_EN, CMP_ON | U711 comparator; U705B gate; U707 comparator | OK |
| U901 (1G3208): BRAKE_RELEASE, BRK_BYP, SW24_BUF | ESP32 GPIO; J905 to SW24_BUF (1 M pull-down); U902 Schmitt | OK |
| U710 (1G175): CLK, D, CLR | **PW_END (U706 comparator; was PRE_WIN_N, a 100 k pull-up node)**; PD_OK (U714); K_BUF | **Fixed** |
| U702 (1G11) pin 6 | **CHG_INH_N, an RC/zener node** | **Fixed:** now CHG_OK_BUF from U703B (Schmitt), freed by item 4 |
| U801 (was 1G04, standard CMOS) | CHG_INH_N | **Fixed:** now a 74LVC1G14 (Schmitt inverter, same pinout) |
| U601, U701 CLR | 3V3 | OK |
| U304/U305/U1103/U1104 (1G125) | GPIO/UART lines; U305 OE from Q303 with a pull-up | OK (logic edges) |

PRE_WIN now drives FET gates only (Q709, Q718, plus R737). It is K_BUF AND NOT PW_END: Q720 pulls it down once the window ends, and R755 (100 k) pulls it up from **K_BUF** (was 3V3). R737 is 10 M (was 100 k) so that it doesn't halve PRE_WIN. U706 is powered from K_BUF through R763 (100 Ω) with its own 100 nF, so PW_END is 0 whenever CHAIN_K is dead.

**13. Relays (SRC snippets, unverified):**
- **G5V-2:** must-operate 18 V (75 %), must-release 1.2 V, 1152 Ω coil. K1 holds through a 16 V sag, but Start may not pull it in below ~18 V. At-rest arming is above 21 V, so this is fine.
- **LEV100:** only the **LEV100H5ANG** (TE 1618412-8) has the SPST-NO aux contact. The LEV100A5ANG has none. Both have a 96 Ω coil (~250 mA at 24 V). **The DNP aux-contact option on J702 3-4 needs the H version.**

**Firmware rules from the checker** (for Firmware):
- P6 coming on less than ~1.3 s after P2 = fault (Q712 or U705B shorted). Drop BRAKE_RELEASE.
- P6 on while GPIO35 shows no bus = contactor-check logic fault.
- GPIO35 stepping from 0 to pack with no ramp = precharge skipped. Log a contactor inrush event and don't drive.
- Draft4's earliest SW_24V is 1.71 s after CHAIN_K, so the 1.3 s rule has 0.4 s of margin. Keep the 1.5 s self-test deadline; SW_24V is on by 2.23 s after Start at worst.

**Other changes:**
- C712 (SW delay) is 1 µF X7R 0805 (was 4.7 µF): PRE_WIN is now longer, and the SW delay only needs to follow it.
- R723's worst case: 16 W for ≤ 2.04 s = 33 J per arm (was 28 J).
- New PWR_FLAG on PW_VCC (U706's supply, fed from K_BUF), to clear ERC's power_pin_not_driven.
- `safety_diagram.py` shows the new timers and the PD_OK path.

## Draft3 vs Draft2

All designators below are Draft3's (history; Draft4 changed some, see above). Numbers came from `Scripts/draft3_calcs.py`, now `design_calcs.py` with Draft4 values.

**1. The brakes can't bite at speed from bus sag (N1).**
- **Two comparators now, plus a latch gate.** U707 (U_CMP) is the ON test: MOTOR_BUS above CHAIN_K − ~0.5 V. U711 (U_CMP_HOLD, new) is the hold test: MOTOR_BUS above 60.5 % of CHAIN_K. U712 (74LVC1G0832, new) makes MB_CMP = CMP_ON OR (CMP_HOLD AND SW_EN).
- So the first turn-on still needs the bus within ~0.5 V of CHAIN_K. Once SW_EN is high, SW_24V drops on sag only below 60.5 % of CHAIN_K: 15.1 V at a 25 V pack, 9.7 V at 16 V, 17.8 V at 29.4 V. It's a true ratio at every pack voltage.
- **Dividers:** R741 64.9 k (was 98.8 k); CHAIN_K divider R743 1 M / R742 24.3 k / R744 39.2 k, all 0.1 %. CK_DIV sits ~1.5 V at 25 V, and CK_DIV60 is the 60.5 % tap. R742 was the 1.65 M hysteresis resistor; it now serves as the divider's middle resistor.
- **Why not just change R742 as the checker suggested:** a single feedback resistor gives a fixed-volt gap, not a ratio. Any fixed gap is ~60 % at one pack voltage only (I tried it: 15–72 % across 16–29.4 V). A switched divider would give a ratio, but a shorted switch would then pass the ON test at 60 % (a false "contactor closed"). In the two-comparator form, a stuck-high CMP_HOLD only loses the sag turn-off; it can never start SW_24V.
- **Parked state:** both comparator inputs sit at 0 V, so their outputs are arbitrary. R747 (MB_SEL pull-down) is now 10 M, so that costs ≤ 0.33 µA. **This was a latent Draft2 idle bug:** with R742 fed back from MB_CMP, a parked comparator could latch high and draw ~35 µA through R747 and R742.
- **Contactor-path drop:** with a 9–12 V gap below CHAIN_K, the OFF test clears any credible breaker + e-stop + contactor + cable drop at stall. It's still an open item to measure (open item 13).
- The README's 6c sentence is corrected (see "Timing").

**2. The senses read correctly down to a 16 V pack (N2, plus the 16 V addition).**
- R712 (K1_SENSE) and R911 (SW24_SENSE) are now **22 k**, not the spec's ~18 k. With 18 k, a 16 V pack gives 2.40 V worst case against the TCA9534's VIH of 2.38 V (0.7 × 3.4 V), which is no margin. With 22 k it's 2.79 V worst case (table below).
- At 29.4 V each divider pushes ~97 µA into the BAT54S clamp and 3V3. That happens only while armed, when the ESP32 is awake and loads 3V3 by mA.
- U902 (74LVC1G17, new) Schmitt-buffers SW24_SENSE into SW24_BUF. SW24_BUF feeds U901's AND input (pin 6) and the bypass jumper J905. U901 no longer sees a slow divider edge.

| Input | Its threshold (TO VERIFY) | 16 V pack | 20 V pack | 29.4 V pack |
|---|---|---|---|---|
| K1_SENSE → TCA9534 P2 | VIH 0.7 × VCC = 2.38 V at 3.4 V | 2.79 V worst (+0.41 V) | 3.49 V (+1.11 V) | clamped ~3.55 V |
| K1_SENSE → U703A (LVC2G17) | VT+ ≤ 2.0 V | 2.79 V (+0.79 V) | 3.49 V (+1.49 V) | clamped ~3.55 V |
| SW24_SENSE → TCA9534 P6 | 2.38 V | 2.79 V (+0.41 V) | 3.49 V (+1.11 V) | clamped ~3.55 V |
| SW24_SENSE → U902 (LVC1G17) | VT+ ≤ 2.0 V | 2.79 V (+0.79 V) | 3.49 V (+1.49 V) | clamped ~3.55 V |
| U901 pin 6 and pin 3 (via J905) | VIH 2.0 V | logic from U902: ~3.3 V | same | same |
| K1_COIL_SENSE → P7 (opto U709) and K1_ON_N → U716 (opto U715), LEDs in series since Draft5 | must sink ≥ 30 µA (100 k to read < 0.4 V) | ≥ 126 µA at 10 % CTR (×4.1) | ≥ 165 µA (×5.5) | ≥ 258 µA (×8.5) |

"Worst" means pack − 0.3 V of path drop at the node, 1 % resistors at their worst, VCC at 3.4 V. The clamp is a BAT54S to 3V3; TCA9534 P-pin abs max is ~6 V and LVC inputs are 5.5 V-tolerant (from memory).

**3. ESTOP_SENSE pull-up vs zener leakage (N3).**
- R714 is now 220 k. It reads high as long as zener + TCA9534 leakage stays ≤ 4.4 µA (VCC 3.2 V). TCA9534 input leakage is ~1 µA (from memory), so **the zener must leak ≤ ~3.4 µA at 3.3 V, hot.** Cost: 15 µA on 3V3 while the e-stop's second contact sits closed (normal parked state).
- D720 is now a **BZT52C5V1**. Its Vz (≤ ~5.4 V at 5 mA, less at the ~2.4 mA a 29 V fault drives through R713) stays under the TCA9534's ~6 V abs max. The BZT52C5V6 could reach 6.0 V.
- **I could not name a zener with IR specified at 3.3 V.** BZT52-class parts quote IR at VR = 2 V (from memory: ~2 µA for C5V1). This is open item 22. Fallback if none fits: R714 = 100 k, which allows ~9 µA but costs ~33 µA when parked.
- **Same check on the other zener-clamped input, CHG_INH_N:** its leakage sum is D802 + two LVC inputs (U702, U801) + Q704's gate + R708. At every datasheet maximum (LVC ±5 µA each) that's ~13.4 µA, and the 100 k pull-up would leave 1.9 V, below VIH. **R802 is now 68 k:** 2.29 V worst case, and 0.44 V low with a charger in (VIL 0.8 V). It costs 49 µA only while a charger is plugged in. D802 stays a 5.6 V part: only LVC inputs (6.5 V abs max) and a gate sit on that net.

**4. The SW_24V minimum holds with leakage, and with U706 dead (N4).**
- D716 and D718 are now **BAS416** low-leakage silicon diodes (SOD-323; KiCad has no BAS416 symbol, so a generic diode carries the value). R753 and R754 (100 Ω, new) are in series with them, which limits each 4.7 µF dump into an LVC output to ~27 mA. Reset takes ~2 ms.
- R717 / C706 and R738 / C712 are both **100 k / 4.7 µF X7R 25 V (1206)**.
- **A missing PRE_WIN now holds SW_RC at zero.** U710 (74LVC1G175 D-FF, new) is clocked by PRE_WIN's falling edge (through Q720 as an inverter, with R755); D and CLR are K_BUF. PRE_DONE is set only when PRE_WIN has really run and ended. It clears at once when CHAIN_K drops. R738 now charges from PRE_DONE, not K_BUF, and Q718 still holds SW_RC at exactly 0 V during PRE_WIN.
- **If U706 never fires** (or sticks high), PRE_DONE never sets and **SW_24V never comes on.** Precharge is also skipped: the contactor still closes 0.17–0.52 s after CHAIN_K, straight onto an empty bus. The inrush is then limited only by the cable, contacts and the drivers' ESR. GPIO35 sees MOTOR_BUS step from 0 to the pack with no ramp, and P6 stays off while P2 and P7 are on. **Firmware should treat both as a fault: no drive, and log a contactor inrush event** (contact wear).
- Hot leakage is in the timing table, including LVC input leakage at its datasheet maximum.

**5. The contactor closes well inside the precharge window (N5).**
- PRE_WIN: U706 with R736 499 k and **3 × 1 µF C0G** (C710, C719, C720) gives 1.26 / 1.50 / 1.75 s. With X7R it would spread −33 / +22 %.
- The contactor delay's maximum (0.52 s, or 0.72 s at every datasheet-max leakage) plus 50 ms pull-in ends **0.69 s (0.49 s) before PRE_WIN's minimum**, against the 0.2 s asked.
- **R723:** into a dead-short bus, it takes 16 W for up to 1.75 s: 28 J per arm, against the spec's "~13 W" estimate. 5 W wirewound parts (e.g. Vishay AC05) are typically rated 5–10× for 5 s; TO VERIFY for the chosen part. **F703 (new) is an axial thermal cutoff** in series, bonded to R723's body (Tf ~130 °C, DC rating TO VERIFY). It opens if U706 sticks high, Q708 shorts, or Start is pressed repeatedly into a dead bus. It's non-resettable, on purpose.
- Bus capacitance is still unmeasured (open item 14). At ~10 mF, 47 Ω gives τ ≈ 0.5 s, and 0.33 s typical of precharge before the contactor closes would leave the bus only ~50 % charged.

**6. FET gate drive (N6).**
- **Brakes:** U901's BRAKE_GATE drives Q905 (logic-level N-FET), which turns on Q906 (BSS84) from GATE_12V. That gives BRAKE_G12, with R913 100 k pull-down, and feeds the four gates through the existing 100 Ω resistors. GATE_12V exists only while SW_24V is on. The draw is ~0.7 mA from GATE_12V while the brakes are released; GATE_12V's 1.5 k feed gives 2.7 mA even at a 16 V pack.
- **Q901–Q904: BUK9M120-100EX** (Nexperia, 100 V, 11.5 A, 119 mΩ, LFPAK33, per KiCad's library data), about 0.15 W each at 1 A. It is a "BUK9" logic-level part, so it would still work if GATE_12V sagged.
- **Q706 (and DNP Q707): DMN10H220L** (Diodes Inc., 100 V, 1.6 A, SOT-23, per KiCad's library data), now with a 12 V gate.
- **The spec's GATE_12V can't drive Q706:** it exists only after SW_24V is on, and SW_24V needs the contactor closed first. Instead, the 12 V comes from CHAIN_K, which is live exactly when the contactor may close. Q721 (logic-level) pulls Q722 (BSS84, with 100 k/47 k and a 15 V Vgs clamp, D721) on. Q722 feeds R758 10 k into CON_G, clamped by D722 BZT52C12. That draws ~1.7 mA at 29.4 V and 0.4 mA at 16 V, only while armed.
- **Turn-off:** when K_BUF falls, CON_EN drops, so Q721 and Q722 turn off and R718 discharges CON_G (~0.3 ms). If CHAIN_K itself collapses, the gate supply goes with it.
- The other 3.3 V-driven FETs (60 V, small current) stay "Rds(on) spec'd at Vgs 2.5 V": those exist.

**7.** R309 (100 k) pulls U305's input CH_TXD_R to GND, so it doesn't float without USB.

**8. LM74700.** I couldn't confirm the CATHODE's negative abs max: no datasheet was read. **D723 (SS36, 3 A 60 V Schottky, new) holds SW_24V above about −0.5 V** when Q710 opens with the pump running. It shares the pump's freewheel current with D1002, so its size is TO VERIFY against the pump. DNP it only if the datasheet allows −2 V on CATHODE. VCAP goes to ANODE (from memory): C716 is already wired that way.

**9.** `safety_diagram.py` checks every wire against the netlist; see "ERC (Draft3)".

**10.** Tracker UART level (1.8 / 2.8 / 3.3 V) stays open. **The buffers' supply sets it:** U1103/U1104 run from TRK_3V3 (U1102). A 1.8 V or 2.8 V module needs a different LDO there. Noted on the parts and in open items.

**11.** R310 (100 k) pulls GPIO3 (U0RXD) up to always-on 3V3 on the ESP32 side of U305. It draws nothing while U305 is high-Z or driving high.

**12. P7 opto.** R751 is now **10 k 1 %, 1206** (was 15 k 0805). At a 16 V pack the LED gets 1.4 mA, so the transistor sinks ≥ 140 µA at a 10 % worst-case CTR, against 30 µA needed (×4.6). That's 80 mW at 29.4 V. Whether K1 and the contactor themselves stay pulled in at ~16 V is open item 23.

**Kept from Draft2 (restated):** SW_24V comes on more than 1.2 s after CHAIN_K at worst case (1.40 s), and every delay resets fully on every CHAIN_K drop. See "Timing" for Start → SW_24V.

## Draft2 vs Draft1

All designators below are Draft2's.

**Blockers**

1. **Precharge timeout (B2).**
   - Precharge now runs only inside a hardware window, PRE_WIN: about 1.1 s from CHAIN_K rising.
   - The window ends at once if CHAIN_K drops.
   - It is also ANDed with CHAIN_K in hardware.
   - Parts:
     - U706 '123: B and CLR = K_BUF;
     - R737: PRE_WIN pull-down;
     - Q709 now gated by PRE_WIN, in series with Q717 gated by CHAIN_K;
     - D717: a second S2M in series, so precharge alone stays at least ~1 V below the pack.

2. **SW_24V needs CHAIN_K AND a delay AND "contactor closed" (B1).** SW_24V comes on only when all three hold.
   - **Delay:** starts only when PRE_WIN ends. RC R738/C712 is held at 0 by Q718 during PRE_WIN, then feeds Schmitt U704.
   - **Contactor closed:** MOTOR_BUS within ~0.6 V of CHAIN_K.
     - Sensed by U707 (TLV7031, nano-power) with ~2 V hysteresis (R742).
     - Dividers R740–R744, 0.1 %.
   - **Selector:**
     - R745 (fitted) takes the comparator;
     - R746 (DNP) takes a contactor AUX contact instead, on J702 pins 3-4, with its parts R748–R750 and D719 also DNP.
   - **AND:** U705B ANDs the delay with "contactor closed" and drives Q712.
   - **Drop-out:** Q711 still drops SW_24V the moment CHAIN_K drops.

3. **CHAIN_K negative swing and Q706 turn-off (B3).**
   - **Clamp:** D715 from GND to CHAIN_K.
   - **Squared-up CHAIN_K:** U703A turns K1_SENSE into K_BUF, a clean 3.3 V copy of CHAIN_K.
   - **Contactor delay:** R717/C706 (now an RC to Schmitt U703B, ~0.5 s), reset at once by D716.
   - **Q706 gate:** CON_EN = K_BUF AND CON_DLY (U705A), through R735.
     - Q706 turns off within gate-delay time when CHAIN_K drops.
     - A fast re-arm restarts the delay.
   - **Q706 rating:** 100 V, logic-level, Vds at most ~65 V.
   - **K1_SENSE:** D703 is now a BAT54S, so it is clamped below GND as well.

**Should-fix**

4. **Brakes engage fast on a trip (S1).**
   - **Gate logic:** U901 (74LVC1G3208): BRAKE_GATE = (BRAKE_RELEASE OR bypass) AND SW_24V-on.
   - **Bypass:** J905 is now a single shunt that drives the brake gates, not the drains.
   - **Release path:** with the FETs off, each coil dumps into its own ES1D plus 24 V zener, never through the pump's diodes.
   - **No series diode in BRAKE_PWR:** it would sit in the conducting direction and change nothing.

5. **SW_24V sense to TCA9534 P6 (S2).**
   - Divider R910/R911, BAT54S clamp D909, filter C902.
   - A second series element in the brake feed is a stage-2 option.

6. **K1 coil sense across the coil, to P7 (S3, 6b).**
   - U709 LTV-817S: its LED and R751 15 k sit in parallel with the coil.
   - Its transistor pulls P7 LOW against R752 (100 k on always-on 3V3). **LOW = coil energised.**
   - Force-guided-contact relays are a stage-2 option.

   **6a.** Every TCA9534 sense now runs on always-on 3V3.
   - Draft1's P1 pull-up R714 was on 3V3_PERIPH. It is now 1 M to 3V3.
   - P2, P6, P7 and the TCA9534 itself are on 3V3.

7. **Gate drive (S4).**
   - **3.3 V-driven FETs** are now "Rds(on) spec'd at Vgs 2.5 V (TBD)": Q402, Q701, Q703, Q704, Q705 (DNP), Q709, Q712, Q715, Q718 and Q303.
   - **R708** is now 10 M, so CHG_INH_N sits at ~3.27 V.
   - **Q706** is logic-level and driven through the Schmitt stage.

8. **Charge-inhibit input protection (S5).**
   - R801 is now 10 k in series, with D802, a 5.6 V zener to GND.
   - Why a zener rather than a BAT54S: see "Deviations".

9. **J_STOP pin order (S6).** J701 is now an 8-pin Micro-Fit:

   | Pin | Signal |
   |---|---|
   | 1 | STOP_OUT |
   | 2 | GND |
   | 3 | STOP_RET |
   | 4 | GND |
   | 5–6 | ESTOP pair |
   | 7–8 | Start |

   ESTOP_SENSE now has R713 (10 k) in series and D720 (5.6 V zener).

10. **Ratings (S7).**
    - **Brake FETs Q901–Q904:** 100 V, logic-level, rated at 2.5 V (TBD).
    - **D712 Schottky replaced** by an ideal diode: U708 LM74700 plus N-FET Q719 and C716. It is powered from SW_PRE, so it draws nothing while parked.
    - **SW_24V budget ≤ 12 A:** F1001 is now 10 A (pump ≤ 8 A); F901 stays 5 A (brakes 4 × 1 A).

11. **No back-feed into unpowered parts (S8).**
    - **ESP32 TX into the CH340C:** U304, an Ioff buffer on USB_3V3, isolates the CH340C's RX from U0TXD.
    - **CH340C TX into the ESP32:** U305 buffers CH340C TXD → U0RXD and goes hi-Z without USB (Q303, R307, R308). This is a builder addition: U0RXD's pull-up would otherwise feed the unpowered CH340C.
    - **Tracker:** MODEM_TX and GPS_TX go through U1103/U1104, powered from a tracker-side LDO (U1102).

**Nits and drafting**

12. Start one-shot R704 = 49.9 k with 1 µF: about 50 ms.
13. LED resistors R732 and R733 are 15 k 0805, about 50 mW at 29.4 V.
14. F102 is noted as not field-replaceable, with a PTC suggested.
15. Bus-fall time reads "about 3 s (depends on the drivers' capacitance; measure)" everywhere.
16. R408 (TRK_EN pull-down) is now 4.7 k, so TRK_EN idles at ~0.3 V. Firmware should disable GPIO27's internal pull-up.
17. Readable safety chain:
    - the SVG above;
    - sheet 7's notes now state the sequence;
    - text overlaps fixed (rotated parts' field justification, and wider cells).

**6c–6f:** see "Timing".
- The watchdog's C602 is now 1 µF C0G (6d).
- The heartbeat coupling cap C601 is now 10 nF (6f).

## Timing

**Draft7 additions** (`design_calcs.py`, min / typ / max; inputs as below plus the G5V-2 and TLV7031 datasheet figures):

| What | Parts | min / typ / max |
|---|---|---|
| Brake-then-coast hold (DRV_HELD after the chain, contactor or e-stop input falls) | R1705 1M / C1704 1 µF C0G into U1703 vs VREF09 | **0.91 / 1.13 / 1.34 s** (spec ~1 s, ≥ 0.5 s); up 0.33 ms |
| NRST stretch (K1's coil path open) | U602, R610 180k / C606 2.2 µF X7R | **0.29 / 0.42 / 0.50 s** (Draft8; > K1's 3 ms release; < 1.2 s) |
| NFAULT blanking after DRV_SLEEP_EN rises | R1715 68k / C1716 100 nF X7R into U1712 | 2.5 / 4.7 / 7.1 ms (spec ~5 ms) |
| LOW_BUS (BUS_GOOD_FAST) rising / falling | U1704, R1707–R1709 | 12.6 / 13.05 / 13.5 V; 11.6 / 12.05 / 12.5 V |
| Brakes' copy (BUS_GOOD_BRK) after BUS_GOOD_FAST falls / rises | R924 27k, C910 1 µF X7R, R926 1M, U905 | engage 17 / 29 / 42 ms; release 12 / 21 / 30 ms (Draft10) |
| Trip latch clear (MB_GT5) | U1705, R1710/R1711 | 4.75 / 4.95 / 5.14 V |
| Precharge at the contactor (0.63 s min) | R723 27R into 7.04 / 8.45 mF (Draft8) | ≥ 96.4 / ≥ 93.7 % charged |

The Draft6 chain timing below is unchanged: Q727 adds < 0.1 V in K1's coil path and nothing to the timers.

`Scripts/design_calcs.py` prints every figure below. Its inputs:
- **SRC** (researcher's file): '123 K 1.0–1.1 (TI SCES586E, at 10 k / 0.1 µF; not given for Cext ≥ 1 µF); '123 Rext/Cext pin leakage ±0.25 µA; TLV7031 offset 8 mV max at 25 °C (10 mV assumed over temperature), internal hysteresis present (value not found).
- **Estimates, TO VERIFY:** 74LVC1G17/2G17 VT+ 1.3–2.0 V at 3.3 V; X7R −25 % / +10 % (tolerance, temperature and DC bias together); resistors 1 % (taps 0.1 %) at 100 ppm/K; C0G ±5 %; 3V3 3.2–3.4 V; BAS416 reverse leakage 0.1 µA hot; contactor pull-in 50 ms; K1 operate 3–10 ms.

**The comparator timers** (contactor, PD_OK, PRE_WIN): t = τ · ln(1 / (1 − k)), τ = 1 M × 2 µF C0G. The minimum takes the low cap and resistor, the comparator offset against the timer, 3V3 at 3.2 V and the BAS416's leakage charging the node; the maximum the opposite. TLV7031 input bias (pA, est) is negligible. No LVC input sits on these nodes, so the Draft3 "datasheet max" case (LVC ±5 µA) no longer applies to them. It still applies to the short SW RC (R738/C712 into U704).

**6e. SW_24V turn-on, and Start → SW_24V** (min / typ / max). SW_RC starts only once PRE_DONE is set: PRE_WIN has run and ended, and PD_OK was high when it ended.

| Stage | Parts | min / typ / max |
|---|---|---|
| Start → CHAIN_K | debounce R703/C701 into U701, plus K1 operate | 0.01 / 0.02 / 0.03 s |
| Contactor delay | R717 / C706 + C723 shared timer, U713 at 0.298 × K_BUF | **0.63 / 0.71 / 0.79 s** (spec: 0.6–0.8 typ, ≥ 0.45, ≤ ~1.0) |
| PD_OK | same timer, U714 at 0.506 × K_BUF | **1.25 / 1.41 / 1.59 s** (≥ 1.2 s asked) |
| PRE_WIN | R736 / C710 + C719, U706 at 0.623 × K_BUF (Draft5) | **1.72 / 1.95 / 2.21 s** |
| Bus-ready (Draft9, U720: MOTOR_BUS ≥ 85.4 % of CHAIN_K) | 27R into 7.04–8.45 mF, 16–29.4 V | 0.38–0.85 s; the contactor closes at max(contactor delay, bus-ready) |
| Contactor closed (+50 ms pull-in) before PRE_WIN's minimum, by at least | | **0.82 s** (16 V, 8.45 mF; ≥ 0.2 s asked) |
| PRE_WIN's minimum after PD_OK's maximum, by | | **0.13 s** (a good arm always latches 1) |
| SW delay after PRE_WIN | R738 100 k, C712 1 µF X7R, U704 | 0.04 / 0.07 / 0.11 s (0.03–0.15 s at every LVC datasheet max) |
| **CHAIN_K → SW_24V** | | **1.76 / 2.02 / 2.33 s** (2.37 s at every datasheet max) |
| **Start → SW_24V** | | **1.77 / 2.04 / 2.36 s** (2.40 s at every datasheet max) |

- **Draft5 model:** the maxima now include the reset FETs' off-state leakage (0.1 µA hot, est), which discharges the timers. The 10 nF tap filters settle long before any crossing and don't move the delays.
- **Minimum > 1.2 s with two independent timers.** PRE_WIN alone gives ≥ 1.72 s. If PRE_WIN is cut short, PD_OK (≥ 1.25 s) must also be high when it ends, or SW_24V stays off.
- **Firmware's ~2.5 s:** met (2.40 s at worst).
- **Single-part failures in the timers:** an open timing cap halves that timer's τ. The shared timer then gives a 0.32 s contactor delay and PD_OK at 0.6 s, but SW_24V still waits for PRE_WIN (≥ 1.72 s). PRE_WIN's cap open ends the window early, PD_OK is still low, so it latches 0. A shorted cap, an open timing resistor or a lost tap: that timer never fires. The contactor then never closes, or PRE_DONE never sets (SW_24V off), or PRE_WIN never ends (precharge stays on until F703 opens; SW_24V off).
- **Reset on every CHAIN_K drop or coil drop (K_BUF low):** Q724/Q725 hold both timers at 0 V (Draft5); U710's CLR clears PRE_DONE at once; U706 loses its supply (PW_END = 0) and R755 its source (PRE_WIN = 0); U713's output gates nothing once K_BUF is low (U705A). D716 + R753 and D724 + R766 (1 k, Draft6) are the backup dump into K_BUF (~10 ms); D718 + R754 dump C712 into PRE_DONE.
- **Re-arm at any time (Draft5):** the timers start from exactly 0 V, so every re-arm gets the full table above: contactor ≥ 0.63 s, CHAIN_K → SW_24V ≥ 1.76 s. (Draft4's diode-only reset left ~0.4 V, which shortened a fast re-arm; open item 28 is closed.)

**6c. SW_24V turn-off after CHAIN_K drops: about 1–3 ms (estimate),** under the 10 ms target, whatever MOTOR_BUS is doing. (Unchanged mechanism.)

1. CHAIN_K collapses in microseconds: the contactor coil's freewheel through D715 pulls it to about −0.5 V.
2. SW_ON_K follows within a few µs and turns Q711 off. SW_EN drops via K_BUF → PRE_DONE at the same time.
3. R724 (100 k) pulls Q710's gate to its source. For an SQD50P06-class part (~4–5 nF input capacitance) that is about 0.5 ms per time constant, so 1–3 ms to get below threshold.

**Correction to Draft2's 6c:** Draft2 said "the comparator only gates turn-on". That was wrong: MB_SEL fed SW_EN all the time, so a ~2.6 V sag dropped SW_24V. **In Draft3, while armed, the comparator logic drops SW_24V only if MOTOR_BUS falls below 60.5 % of CHAIN_K** (the contactor really dropping out), not on ordinary sag. Once dropped, SW_24V comes back only when the bus is again within ~0.5 V of CHAIN_K. That has no delay, because SW_DLY is still high. The brakes then release with the bus already up.

**Brake gate timing:** on in ~15 µs (Draft4: R914 4.7 k into ~4 nF of gate, clamped at ≤ 8.7 V by D910). Off in ~0.3 ms after BRAKE_GATE falls: R913 plus the four 100 k gate pull-downs discharge the gates. The coil release time dominates.

**6d. Watchdog timeout** (U601; Draft4: R605 165 k, jumper resistors 165 k / 71.5 k, 1 %; C602 + C604 + C605 = 3 µF C0G ±5 %; K 1.0–1.1 SRC; ±0.25 µA pin leakage SRC).

| Jumper | Rt | min / typ / max, −20 to +70 °C |
|---|---|---|
| open (fail-safe) | 165 k | 0.45 / 0.52 / 0.59 s |
| 1-2 (default) | 82.5 k | 0.23 / 0.26 / 0.29 s |
| 2-3 | 49.9 k | 0.14 / 0.16 / 0.18 s |

TI characterises K only up to 0.1 µF; these use K 1.0–1.1 at 3 µF, so **measure on the first board** (open item 26). U701's Start pulse (49.9 k × 1 µF X7R): 0.04 / 0.05 / 0.06 s.

**6f. Heartbeat coupling.**
- **Coupling cap:** C601 is now 10 nF. With R603 (100 k), τ = 1 ms against Firmware's 10 ms toggle, so every rising edge reaches the full 3.3 V.
- **Undershoot:** R604 (1 k) into B limits the falling-edge current to ≤ ~2.6 mA, decaying in ~10 µs, against the '123's IIK rating of −50 mA (SRC).
- **Schmitt trigger on B: confirmed (SRC):** A and B are Schmitt inputs; CLR is not (U601's CLR is tied to 3V3). IIK −50 mA is confirmed too (SRC).

**6b / Draft3 item 12. P7 opto (U709).**
- **R751 is 10 k 1 % (1206).** Draft5: it feeds U709's and U715's LEDs in series. At a 16 V pack the coil sees ~15.5 V, so the LEDs get (15.5 − 2 × 1.4 V)/10.1 k ≈ 1.26 mA.
- **Current P7 needs:** the transistor must sink at least 30 µA (100 k to 3.4 V, read below 0.4 V).
- **Margin:** with CTR derated to 10 % worst case (low LED current, temperature, ageing), each opto sinks ≥ 126 µA at 16 V (×4.1), ≥ 165 µA at 20 V and ≥ 258 µA at 29.4 V.
  - The 50 % minimum CTR at 5 mA comes from KiCad's library description; the 10 % derating is my estimate.
- **Dissipation:** R751 takes 80 mW at 29.4 V; the LED current is 2.7 mA.
- **Reverse voltage:** the LED sees only the 1N4148W's −0.7 V in reverse. If K1's flyback ever gets a zener or TVS, add a diode across the LED.

## Deviations from the spec, and builder additions

**Draft7:** the BUILDER CHANGEs are listed under "Draft7 vs Draft6". The Draft1–Draft6 lists below are history; the STM32 items no longer apply.

**Kept from Draft1:**
- the TRIPPED LED lights only while awake;
- J402, J_START_SENSE, is a separate connector;
- TVS D103 on MOTOR_BUS;
- the CH340C runs at 3.3 V;
- the 74LVC2G66 stays next to the TCA4307;
- the STM32 pin choices are mine;
- the watchdog jumper works as described above;
- ESTOP option B is inverted and draws ~21 µA if fitted.

**New in Draft2:**

1. **5.6 V zener clamps to GND, not BAT54S, on the charge-inhibit and e-stop inputs** (items 8 and 9).
   - At 29 V through 10 k, a BAT54S would push ~2.5 mA into 3V3. While parked, the buck can't sink that, so 3V3 would rise.
   - A BZT52C5V6 sends that current to GND instead.
   - LVC and TCA9534 inputs tolerate 5.5 V (abs max 6.5 V).

2. **The comparator runs from always-on 3V3, not "only while armed"** (item 2).
   - It draws 315 nA (KiCad library description). Its divider inputs sit at 0 V while parked.
   - On a switched rail, its output would be undefined and its inputs would back-feed through the dividers.
   - Thresholds track CHAIN_K (Draft2 values; **superseded in Draft3**, see "Draft3 vs Draft2" item 1):

     | CHAIN_K | ON when MOTOR_BUS is above | OFF when MOTOR_BUS is below |
     |---|---|---|
     | 22 V | CHAIN_K − 0.50 V | CHAIN_K − ~2.5 V |
     | 25 V | CHAIN_K − 0.57 V | CHAIN_K − ~2.6 V |
     | 29.4 V | CHAIN_K − 0.67 V | CHAIN_K − ~2.7 V |

3. **A second precharge diode (D717).**
   - Item 2's argument, "precharge drops at least a diode plus 47 Ω × load", fails when the drives draw almost nothing: one diode at µA drops only ~0.4–0.5 V.
   - With two, precharge alone stays at least ~1.0–1.4 V below the pack.

4. **Hysteresis while driving** (Draft2; **replaced in Draft3** by the 60 % hold comparator).
   - The contactor, cable and fuse drop at 80–160 A could approach 1 V.
   - The ~2 V hysteresis keeps SW_24V on unless that drop exceeds ~2.5 V. **Measure the drop at full current.**
   - The DNP aux-contact option avoids this question entirely.

5. **U305, a buffer from the CH340C's TXD to U0RXD**, goes beyond item 11's TX-only ask.

6. **K_BUF.** All timing RCs charge from a Schmitt-squared copy of CHAIN_K, so the delays don't depend on pack voltage.

**New in Draft3 (where I departed from the spec's wording):**

1. **Item 1: two comparators instead of a bigger R742.** That gives a true 60.5 % ratio, and no single failure can fake "contactor closed". R742 is reused as the divider's middle resistor.
2. **Item 2: 22 k, not ~18 k,** so the senses meet the added 16 V requirement with margin.
3. **Item 3: R802 (CHG_INH_N pull-up) 100 k → 68 k,** from the "same check on every zener-clamped input".
4. **Item 4: both options at once, in effect.** A missing PRE_WIN holds SW_RC at zero (the PRE_DONE latch), and the RCs use 100 R-limited silicon resets. The contactor RC got the same treatment (R717 100 k).
5. **Item 5: PRE_WIN uses C0G** (3 × 1 µF) so its minimum carries the 1.2 s requirement.
6. **Item 6: Q706's 12 V comes from CHAIN_K, not GATE_12V** (GATE_12V doesn't exist until after the contactor closes).
7. **Item 8: D723 is fitted by default,** because the CATHODE rating couldn't be checked.
8. **R747 10 M** (was 100 k): fixes a latent Draft2 idle-current bug (see item 1).

**New in Draft4 (where I departed from the spec's wording):**

1. **Items 2, 4 and 10: comparator ratio timers instead of Schmitt RCs and the U706 '123.** Item 2 asked only for a separate RC on K_BUF into U710's D. But an RC on D would be a slow node on a standard CMOS input (item 12), and a Schmitt RC can't meet item 4's 0.45–1.0 s window. Item 10 then made the '123 PRE_WIN impractical: ~10 µF at ≤ 200 k, no C0G. Three TLV7031s (U713, U714, U706) and two C0G RCs now set all three times, with ±7–11 % spread and no LVC leakage on the nodes. Cost: two more comparators (~0.7 µA on 3V3), four 1 µF C0G, five 0.1 % resistors.
2. **Item 2's RC is shared with the contactor delay** (one 2 µF timer, two taps). PD_OK's job is to back up PRE_WIN, and PRE_WIN's own timer is fully separate, so one failed part can't make both short. The contactor and PD_OK sharing a cap only means an open cap shortens both, which the table covers.
3. **Item 5: the brake gates are clamped to ~8 V** (R914 + D910) rather than divided, or swapped for a BUK7 part. A divider strong enough to switch four gates quickly would take several mA from GATE_12V, which has ~4 mA at a 16 V pack.
4. **Item 9: R1004 680 Ω,** a bit lower than needed on paper, for margin against the unknown pump gate charge.
5. **U703B reused** for the CHG_INH_N Schmitt copy (item 12), and U801 changed to a 74LVC1G14.

## Open items

| # | Item | Kind |
|---|---|---|
| 1 | ~~LMR36520ADDAR pinout~~ **Closed in Draft7:** confirmed against TI SNVSBF0C (1 PGND, 2 VIN, 3 EN, 4 PG, 5 FB, 6 VCC, 7 BOOT, 8 SW); VFB 1 V. U1101's EN is now tied to VIN (BUILDER CHANGE 3). | Closed |
| 2 | ~~TCA4307 pinout~~ **Closed in Draft7** (pinout confirmed). Its unpowered leakage has no datasheet figure: bench-check (U502 stays). | Closed (bench-check left) |
| 3 | ~~K1 (G5V-2) NC/NO pin roles~~ **Closed in Draft7:** coil 1/16, pole A COM 4 / NC 6 / NO 8, pole B COM 13 / NC 11 / NO 9 (Omron, read from a small drawing: recheck at layout). | Closed |
| 4 | **LTV-817S pin roles** (1 A, 2 K, 3 E, 4 C; U709 and U715) and their CTR at ~1.26 mA (10 % worst case assumed). Draft8: the held LED current at a 16 V pack is ≥ 0.93 mA (through R770), still ×3.1. | Unverified pinout |
| 5 | **Gate roles read from KiCad graphics:**<br>- ~~74LVC1G3208 (U901, U1717)~~ **closed in Draft10:** both are 74LVC1G32s since Draft9 (U903/U1721 do the AND);<br>- 74LVC1G0832 (U712, U1715): pins 1 and 3 AND, pin 6 OR (**confirmed in Draft7**, SRC; VIL blank in TI's table: use 0.8 V);<br>- 74LVC1G175 (U710): 1 CLK, 3 D, 4 Q, 6 CLR active-low.<br>Check TI's function tables. | Unverified pinout |
| 6 | **LM74700 (U708), Draft7:** VCAP to ANODE confirmed; no CATHODE-to-GND minimum (D723 stays); C735/C736 added (Draft8: 220 nF, and C716 VCAP 220 nF); **Q719 (HYG025N06) VGS ≥ 15 V: TO VERIFY.** | Values to verify |
| 7 | ~~SN74LVC1G123 inputs~~ **Closed in Draft4:** B is Schmitt and IIK is −50 mA (SRC); U706 is no longer a '123, so the CLR-with-B question is moot. | Closed |
| 8 | **J_CHG_INH pinout** (meter it) and **XT60 polarity**. | Unverified pinout |
| 9 | **Tracker:**<br>- PWRKEY level;<br>- ~~EN driven from 3.3 V logic~~ (Draft7: EN tied to VIN, Q1101 switches the supply);<br>- **UART level (1.8 / 2.8 / 3.3 V): open until the module is picked.** The buffers' supply (U1102, TRK_3V3) sets it. | Unverified interface |
| 10 | **Timing constants:**<br>- '123 K at Cext ≥ 1 µF (U601, U701, U602; K 1.0–1.1 is SRC only up to 0.1 µF);<br>- Draft7: TLV7031 offset ±8 mV over temperature and hysteresis 2/7/17 mV at 25 °C are now SRC;<br>- TLV7031 offset over temperature, its hysteresis value, and its power-up behaviour when fed from K_BUF (U706);<br>- LVC Schmitt VT+ (now only on the SW RC);<br>- BAS416 hot leakage;<br>- contactor pull-in time;<br>- K1 operate time. | Values to verify |
| 11 | **FETs to confirm:**<br>- candidates Q706/Q707 DMN10H220L and Q901–Q904 BUK9M120-100EX: check SOA for the coil flyback, and thermals at the real coil current (Draft7: BUK9M120 VGS ±10 V DC confirmed; DMN10H220L VGSS 16 V, kept with its 12 V gate);<br>- Draft7: P-FETs Q1101 (tracker switch, DPAK) and Q1501 (module switch, SOT-23), and Q1902 AO3401A;<br>- Q704 BSS138 Vth 0.8–1.5 V (from memory); Q722 ZXMP6A13F (60 V);<br>- the small N-FETs marked "Rds(on) spec'd at Vgs 2.5 V (TBD)" (60 V; these exist);<br>- P-FETs Q101, Q710 and Q708;<br>- Q713. | Values to choose |
| 12 | **Other values:**<br>- F702, the PTC (TO SIZE);<br>- 1 µF C0G in 1206 (C602, C604, C605, C706, C723, C710, C719): available? 1210 is the fallback;<br>- C712: 1 µF X7R 0805 loss under DC bias (short SW delay only);<br>- ~~STM32 crystal caps~~ (Draft7: block removed);<br>- Draft7: C606 2.2 µF X7R (stretcher), C1716 100 nF X7R (blanking). | Values to choose |
| 13 | **Contactor-path voltage drop at stall current:** measure breaker + e-stop + contactor + cable on the first robot, and confirm the 60.5 % hold threshold clears it. | Measure |
| 14 | **Bus capacitance:** Draft8 uses the power boards' 7.04 mF nominal (8 hybrids per wheel), +20 % = 8.45 mF; MDDS30s in fallback. It sets the bleed and decay times and the precharge: Draft8's 27 Ω reaches 93.7 % by 0.63 s at 8.45 mF. | Measure |
| 15 | **R723 and F703:**<br>- R723 (Draft8: 27R) pulse rating for 28 W × 2.21 s (62 J) into a shorted bus;<br>- F703's trip temperature, DC rating and mounting against R723. | Values to verify |
| 16 | **DNP EN-pulse link (R709/Q705)** conflicts with the watchdog. **J_CONTACTOR2.** | Owner's call |
| 17 | ~~J_POWERSTAGE~~ **Closed in Draft7:** removed; the drive ports replace it. | Closed |
| 18 | **Footprints:**<br>- ~~HY2.0~~ (Draft7: removed);<br>- Draft7: Micro-Fit 2×12 (J1802/J1803), the 2×20 socket J1501, MSOP-10 for U1604;<br>- Keystone fuse holder;<br>- HYG025 on TDSON-8-1 (Q1001, Q719);<br>- F703's axial footprint. | Footprint |
| 19 | **Parts with LCSC "unknown"** need a stock check. C1858395 is the wrong LMR36520. Draft9: every logic part, the Micro-Fit 2×12 and the common 0603 passives are coded; 144 fitted lines remain "unknown" (0.1 % and odd values, power parts, most connectors, the "LL N-FET" family). | Sourcing |
| 20 | **Bulk-cap leakage** (C101, C209) and **hot FET leakage**, against the idle budget. Draft8: the hot case tops 60 µA (62.3 µA) only if Q708 + Q710 leak 20 µA hot (est). Measure; if so, choose low-IDSS parts for Q708/Q710. | Idle budget |
| 21 | **Firmware notes:**<br>- **Draft6 (checker's W1 notes):** no heartbeat while P2 is high and P7 shows the coil off; P2 and P7 rising with no Start seen on GPIO39 = re-arm without Start (a welded K1): stop the heartbeat and latch the fault; poll P2/P7/P6 at ≥ 20 Hz, or use the TCA9534's INT pin;<br>- **Draft5:** P2 high with P7 showing the coil off = welded pole B: alarm; the board stays disarmed (contactor open, bleed on, brakes on) but CHAIN_K draws ~2 mA;<br>- disable the GPIO27 and GPIO13 pull-ups before sleep;<br>- GPIO3 now has an external 100 k pull-up (R310);<br>- keep GPIO25/33 hi-Z or high in sleep;<br>- toggle HEARTBEAT from the CPU;<br>- P7 LOW = coil on;<br>- P6 on while P7 is off = SW_24V stuck on;<br>- P2 on while P7 is off = welded pole B;<br>- P6 off while P2 and P7 are on, beyond ~2.5 s = no SW_24V: a timer or PRE_DONE fault, or the contactor dropped out;<br>- SW_24V can come on from 1.76 s after CHAIN_K (1.77 s after Start);<br>- **checker's rules (Draft4):** P6 less than ~1.3 s after P2 = fault; P6 on with no bus on GPIO35 = fault; GPIO35 stepping from 0 to pack with no ramp = precharge skipped. | Firmware |
| 22 | **Zener leakage at 3.3 V:** D720 (BZT52C5V1) must leak ≤ ~8.1 µA hot (Draft7: U1701 adds 0.5 µA). SRC: 2 µA max at 2 V, 25 °C only; MMSZ4689 fails (10 µA at 3 V). Kept (BUILDER CHANGE 5); measure (item 34). | Values to verify |
| 23 | **K1 (G5V-2) and the LEV100 contactor at a ~16 V sag.** Draft7: the G5V-2 figures are now SRC (must operate 18 V, release 1.2 V, 1152 Ω ±10 %, max 28.8 V: ~~a full 29.4 V pack is 0.5 V over the coil's maximum~~ **Draft8 (B2): R770 330 Ω in the hold branch: 12.2–21.6 V held; see items 47–48**). LEV100 still unread: SRC snippets only: LEV100A5ANG operate 16 V, release 2.4 V; both LEV100 versions 96 Ω. So both hold at 16 V, and Start may not pull K1 in below ~18 V (fine: at-rest arming is above 21 V). Confirm from datasheets. **Draft9 (checker): a hot coil also raises the pull-in:** must-operate scales with coil resistance, so expect ~20–21 V at the coil and **no Start below about a 21 V pack on a hot day** (est). Arming at rest above 21 V covers it. | Values to verify |
| 24 | **TLV7031 offset** (U707, U711, U713, U714, U706): 8 mV max at 25 °C (SRC). On U707 that moves the ON threshold by ±0.13 V at the bus (±0.16 V with 10 mV hot; **Draft8: ±0.30 V with the hysteresis half-band added**), on top of ±0.06–0.12 V from resistors: ON stays between ~0.1 V (16 V pack) and ~0.9 V (29.4 V) below CHAIN_K. In the timers it's included. | Values to verify |
| 25 | ~~D723 vs the pump~~ **Closed in Draft4:** D723 carries the brake coils' and wiring inductance's current only, not the pump's (checker). ES2D, 2 A. | Closed |
| 26 | **Measure each '123 timing on the first board** (U601 at each jumper, U701): TI gives no K for Cext ≥ 1 µF. | Measure |
| 27 | **Contactor aux option:** the DNP aux contact on J702 3-4 needs the **LEV100H5ANG** (TE 1618412-8); the LEV100A5ANG has no aux (SRC). | Part choice |
| 28 | ~~Fast re-arm~~ **Closed in Draft5:** Q724/Q725 hold the timers at 0 V while K_BUF is low; every re-arm gets the full delays. | Closed |
| 29 | **GATE_12V budget at 16 V:** UCC27511 quiescent current and the pump FET's gate charge × PWM frequency, against ~4.4 mA from R1004. | Values to verify |
| 30 | **TLV7031 power-on:** confirm it holds its push-pull output low during power-on (U706 is powered from K_BUF through R763), and its maximum Iq (R763 drop) and input-clamp current rating. | Values to verify |
| 31 | **Reset FET leakage** (Q724, Q725): at ≤ 2 V Vds and hot it lengthens the timers; at 1 µA PD_OK's maximum would pass PRE_WIN's minimum (a good arm latches 0). Pick parts with a low specified IDSS, or measure on the first board. | Values to choose |
| 32 | ~~D910 failing open~~ **Closed in Draft7:** BUK9M120 VGS is ±10 V DC (SRC); D911, a second 8.2 V zener, is in parallel. | Closed |
| 33 | **D715's hot reverse leakage** (Schottky GND → CHAIN_K): it is a parked drain only with a welded pole B, but a silicon fast diode (as D723) would cut it. | Values to choose |
| 34 | **Measure D720's leakage on the first board** (hot). If it allows, return R714 to 220 k or higher. Draft8: R714 is on 3V3_PERIPH (BUILDER CHANGE 7), so it no longer matters to the parked budget. | Measure |
| 35 | **Stage 2: a PD_OK self-test input for firmware.** Draft7: U501 and U1601 are full; U504 P5–P7 are spare (ESP32 segment only). | Stage 2 |
| 36 | **ARMED LED on CHAIN_K** (D713 via R732, ~1.5 mA): it is lit whenever CHAIN_K is live, including a welded pole B with the coil off (useful as a fault cue, but it is the largest load in that state). Owner's call: leave it, or gate it with K_BUF. | Owner's call |
| 37 | ~~U719 set/reset behaviour~~ **Closed in Draft7:** TI SCES644D: ~CLR overrides ~PRE; U719 still arms (K1_ON rises while ~PRE is held). Inputs 3.6 V max: all 3.3 V logic. U1718 uses the same part. | Closed |
| 38 | **Stop-loop sensing (held for later, per Wags 2026-12-22).** As fitted (option A), P1 reads only the e-stop's own NC contact 2 (J_STOP 5-6; HIGH = pressed, or wire broken, or J_STOP unplugged). A radio-stop trip, or a loop wire broken in the cable or at the receiver, darkens P2 and P7 while P1 reads released. Firmware can then restart the heartbeat, and on the loop's return, with a welded K1, WDT_OK can stay high for up to about 0.65 s with the watchdog jumper open (one 50 ms poll plus the 0.59 s maximum timeout; about 0.35 s at the default jumper fit), longer if an OLED fault delays the poll. Consequence: SW_24V and the brakes can't come on (they need at least 1.76 s). The contactor coil can be driven for a few ms if a Start comes right at the return (within about 0.01 s); it could close briefly only with a longer delay before WDT_OK falls (a delayed poll). **Option B (DNP)** senses STOP_RET itself (R_ES_B_TOP 1 M / R_ES_B_BOT 150 k; HIGH = loop closed; remove R_ES_A and R_ES_PU) and closes the gap for every break upstream of K1, a blown F_SAFETY included. **As drawn it fails at a low pack:** the ratio of 0.130 gives P1 about 2.09 V at 16 V, below the TCA9534's VIH of 2.38 V, so it reads "loop open" below about an 18.3 V pack. It needs a ratio of about 0.18, for example 1 M / 220 k (2.9 V at 16 V, 5.3 V at 29.4 V, where D720 just starts to clamp; about 13–24 µA). Cost as drawn: about 21–26 µA from the pack whenever the loop is closed, deep sleep included; net about +15 to +20 µA after removing option A's pull-up, which uses up the margin to the 60 µA parked target. P1 would also no longer tell an e-stop press from a radio stop. A higher-value divider (about 5 µA) also needs the ~0.18 ratio, and checking for leakage and noise. Firmware's rule (no heartbeat until P1 has read released for 200 ms) closes the gap for e-stop presses with either option. | Owner's call (later) |
| 39 | **H7 module (A4):** not designed. Its pinout must match J1501 (sheet 15); its 3.3 V output feeds U1501/U1502 and the mode-B pull-ups; 10 nF on NRST, and scope a software reset against the stretcher. | Interface |
| 40 | **Drive-port cable:** Micro-Fit 43045-2400 (this board) vs 43045-2412 (power board): same numbering (row 1 = 1–12); agree the row-to-row orientation and the crimp housing at layout. **Draft9: it is on LCSC, C277384** (686 in stock, 2026-12-23; JLCPCB wave-solders it). | Interface / sourcing |
| 41 | **Power-board scales TO MATCH:** ISENSE A/V (20 mV/A assumed), REGEN_I A/V and mid-rail, REF_SENSE level, the NTC curve for TEMP, and the ~10 kΩ series R on each analog line (our gains assume 10 k). **Draft8:** power board Draft4 (1a7b56c) sends REGEN_I and REF_SENSE as matched 10.00 kΩ sources; the rule "equal series R on REGEN_I and REF_SENSE, 1 % or better" is in the spec. Our two front ends are identical, checked. Still to match: the A/V scales and the NTC curve. | Interface |
| 42 | **DAC7574 cost** ($10.07): DAC5574/DAC6574 are pin-compatible; check their stock. | Sourcing |
| 43 | ~~Trip latch U1718 at power-up~~ **Closed in Draft8 (S1):** it powers up tripped (U1719/U1720 power-on window, ~4–10 ms); a normal power-up then clears it. Draft9: U1719 is a TPS3808G30 supervisor (12–28 ms, re-trips on any dip below ~2.75 V). | Closed |
| 44 | **ESP-Prog pinout** (J1902) against Espressif's ESP-Prog guide. | Unverified pinout |
| 45 | **GPIO13 mode strap** (R409/R419) vs Firmware's board-ID / RMT-invert use; **GPIO14 shared** (ONB_N sense / SPI CS). | Firmware |
| 46 | **'123 K for U602** (2.2 µF X7R, Draft8 R610 180k: 0.29–0.50 s): measure the stretch on the first board, as item 26. | Measure |
| 47 | **Bench: K1 holds at the lowest pack voltage** (16 V, coil hot, through R770: 12.2–12.5 V, 9.6 mA = 46 % of rated). Omron gives no must-hold figure. | Measure |
| 48 | **TO VERIFY: the LEV100 coil's maximum against 29.4 V.** The contactor coil sees the full pack; the LEV100 datasheet hasn't been read (SRC snippets only). | Values to verify |
| 49 | **Commissioning tests (checker's nit 11):** on the first board, fault each on purpose and show the fault is caught: Q727 shorted; U1718 stuck not-tripped; DRV_HELD stuck high. Write the steps with Firmware. | Measure |
| 50 | **J1801 mode jumper in the field:** a retained (latching) shunt or a solder jumper (nit 10). | Layout |
| 51 | ~~Stock: SN74LVC1G17DBVR … pick packages at layout~~ **Closed in Draft9:** every logic part is a stocked part with its LCSC code, and its footprint matches (checked by `check_netlist.py`). Watch SN74LVC1G0832 (675 in stock). | Closed |
| 52 | **Bench: the power boards' standby load on MOTOR_BUS during precharge** (Draft9 bus-ready gate): above ~15 mA at a 16 V pack the contactor won't close (fails safe). If so, lower R775 (the ratio). | Measure |
| 53 | **Bench: the 60 s failed-arm cool-down** (Firmware rule 8): measure R723's and F703's temperature after two dead-short arms. | Measure |
| 54 | **Bench: 3V3_PERIPH's minimum during an ESP32 WiFi transmit burst with K1 pulling in** (checker, Draft9 re-check). Below 2.75 V the supervisor trips the latch: a nuisance, not a hazard. | Measure |

## Idle-current audit

**Draft9:** unchanged within rounding: **36.8 µA typ, 47.4–62.4 µA hot, ~237 µA at datasheet/class max** (from the pack, mode A). Every new part is on 3V3_PERIPH or K_BUF (0 parked) except three gates on always-on 3V3 (U904, U721, U722: +0.06 µA from the pack). The PERIPH-off budget is the parked budget, so the supervisor (D8-S1) changes nothing parked.

**Draft8 redoes the budget item by item** (`design_calcs.py`, "Idle": every row, typical / hot with 5 µA of hot FET leakage / hot with 20 µA / datasheet max). The table below is Draft6's, kept as the item list; the Draft8 totals replace its totals.
- **Saved:** R714 (33 µA on 3V3 with the e-stop released) moves to 3V3_PERIPH (BUILDER CHANGE 7): −6.3 µA from the pack.
- **Mode B:** R611 no longer feeds a dead module's NRST (S8); R1628/R1629 are gone. Mode B now idles like mode A.
- **Added or counted:** C209 in the typical case (+0.4 µA), TLV7031 at 900 nA max when hot (+0.4 µA), U903 (~0), R1717 and the POR parts (on PERIPH: 0).
- **Totals from the pack:** typical **36.8 µA**; hot **47.3 µA** (5 µA hot FET leakage) to **62.3 µA** (20 µA); datasheet/class maximums ~230 µA.
- **Stated plainly:** the top of the hot range is over the 60 µA target, and only because of the estimated hot leakage of Q708 + Q710. Measure (open item 20).

**Draft7 changes to this audit** (`design_calcs.py`, "Idle" block; µA from the pack, typical / hot):
- **New on always-on 3V3:** U1601 TCA9535 (0.9 typ, SRC), U504 TCA9534 (~1), U1602/U1603 ADS7828 in full power-down (0.4 typ each, 3 max, SRC), U602/U603/U1605 (~0.1 each), the CHG3 divider R1622/R1623 (0.3, Ohm's law), BAS416 clamps D1701 and D_BRKS1–4 (reverse, ~0). About **3.3 µA on 3V3 typical (≈ +0.6 µA from the pack)**.
- **From the pack:** Q1501/Q1502 and Q1101/Q1102 off (~0.1 µA each pair typical, ~1 µA hot, est). **The tracker buck's shutdown current goes away:** the LMR36520 draws 5.3 µA typ (SRC, no max), not the 1 µA Draft6 assumed, so Draft6's real typical was ~48 µA; Q1101 now cuts it off.
- **Zero parked:** everything on 3V3_PERIPH (sheets 17–19, the DAC, the flag and jumper pull-ups, the brake-sense bias), 3V3_MOTOR (the MDDS30 buffers) and MOD_3V3. R611 (STR_IN pull-up), R609, R504, U504's pull-downs and R1804/R1805 sit at their own rail (R1804/R1805 only if GPIO25/33 are low or hi-Z in sleep). The cable analog inputs are dividers with no clamp to 3V3, so a power board with a live bus pushes nothing into 3V3.
- **Net:** typical **≈ 44 µA** (−0.2 µA against Draft6's table); hot **≈ 52–62 µA** (+2 µA); datasheet maximums still over 60 µA (the bulk caps alone). The top of the hot range is at the 60 µA target, as in Draft6: measure on the first board (open item 20).

**Draft6 changes to this audit:** U718 and U719 on always-on 3V3, ≈ +0.2 µA typ on 3V3 (est), ≈ +0.04 µA from the pack. Parked, U719 sits cleared (K1_ON low) and U718's input is low: nothing else draws. R753/R766 and C727 draw nothing. The totals below are unchanged.

**Draft5 changes to this audit:** none while parked. U715's LED is dark (no coil current), so R768 draws nothing. R767 (KB_N pull-up) draws nothing (Q723 off). U716 and U717 add ~0.2 µA typ on 3V3 (LVC, est). The reset FETs, tap filters and Q726 add nothing. Net: **≈ +0.04 µA from the pack**, so the totals below are unchanged. While armed: R767 and R768 add 33 µA each on 3V3.

**Draft4 changes to this audit:** R714 100 k (+18 µA on 3V3 while the e-stop's 2nd contact sits closed, ≈ +3.4 µA from the pack); U713 and U714 on always-on 3V3 (+0.67 µA on 3V3); U706 now powered from K_BUF (0 parked). The new taps, timers, R755 and the brake clamp sit on K_BUF or GATE_12V: 0 parked. Net effect: about **+3.5 µA from the pack**.

**Draft3 changes to this audit:** R714 220 k (+11.7 µA on 3V3 while the e-stop's 2nd contact sits closed), U710/U712/U902 and U711, and R747 10 M. The parked-comparator bug is fixed (Draft2 could hide ~35 µA there). Net effect: about +2.5 µA from the pack.

**Conditions:** parked. ESP32 asleep, PERIPH off, CHAIN_K and MOTOR_BUS dead, tracker off, charger unplugged.

**Where the figures come from:**
- **DS:** a datasheet figure quoted in the spec or in KiCad's library description.
- **Ohm's law:** calculated from the resistor values.
- **est:** my estimate. No datasheet was read here.

**3V3 → pack conversion:** 3V3 currents are referred to the pack at 25 V, assuming ~70 % buck efficiency at light load: multiply by about 0.19.

| Item | Idle current | Source |
|---|---|---|
| LMR36520 3V3 buck, no-load Iq | ~26 µA from the pack | spec (a DS figure, not re-read) |
| R101, 4.7 M reverse-FET gate resistor | 2.1 µA at 25 V, 3.1 µA at 29.4 V, from the pack | Ohm's law |
| R201/R202 buck FB divider (1 M / 432 k) | 2.3 µA on 3V3 | Ohm's law |
| R203/R204 TPS2116 PR1 divider | 1.65 µA on 3V3 | Ohm's law |
| R802 (68 k) + R708 (**10 M**) on CHG_INH_N | **0.33 µA** on 3V3 (Draft1: 3.0 µA) | Ohm's law |
| R714, **100 k** ESTOP pull-up (Draft4; on 3V3) | **33 µA** on 3V3 if the e-stop's 2nd contact sits closed (normal parked state); 0 if open | Ohm's law |
| D802 (5.6 V) and D720 (5.1 V) zeners at ≤ 3.3 V | < 0.1 µA each typical (D720 bypassed while the contact is closed) | est |
| ESP32 in deep sleep | ~10 µA on 3V3 | est |
| TPS2116 and TPS22917 (off) | ~2 µA on 3V3 | est |
| TCA9534 standby | ~1 µA on 3V3 | est |
| LVC logic: U601, U701, U702, U703, U704, U705, U710, U712, U716, U717, U801, U502, U901, U902, U305 | ~0.1 µA each typical, ~1.4 µA in total, on 3V3 | est (datasheet max up to ~10 µA each) |
| TLV7031 comparators U707, U711, U713, U714 (U706 is on K_BUF: 0) | 1.3 µA on 3V3 (inputs at 0 V: outputs arbitrary, into LVC inputs only) | SRC ~335 nA typ each |
| R747, 10 M MB_SEL pull-down | ≤ 0.33 µA on 3V3 (parked comparator output is arbitrary) | Ohm's law |
| Tracker LMR36520 in shutdown | ~1 µA from the pack | est |
| SMCJ33A TVS at ≤ 29.4 V | ≤ 1 µA from the pack | est |
| FET off-state leakage at 25 °C (Q710, Q708, Q401, Q702, Q703, Q704, …) | ≤ 1 µA each max, nA typical | est |
| **C101**, 100 µF 63 V electrolytic | a few µA typical; up to 0.01CV ≈ 63 µA | est / DS class |
| **C209**, 470 µF polymer | a few µA typical; up to 0.1CV ≈ 300 µA on 3V3 (~56 µA from the pack) | est / DS class |
| **Hot FET leakage**, Q708 and Q710, in the sun (~60 °C) | 5–20 µA from the pack together, more near 125 °C | est (IDSS rises ~10× per 25–30 °C) |

Where the hot leakage goes:
- **Q710:** into SW_PRE, through Q719's body diode, then into R1004/D1001, the SW24 divider and the brake and pump paths.
- **Q708:** through R723 and the precharge diodes, into the bleed.

**Zero while parked, and why:**
- Pack-sense divider: its top is switched off.
- Motor-sense, comparator and K1 dividers: CHAIN_K and MOTOR_BUS are dead.
- R731, the bleed-gate bias: Q714 is off.
- 1 M brake-bypass resistor: SW24_SENSE is at 0.
- P7 pull-up: the opto is off.
- USB_OE_N pull-up: Q303 is off.
- R310 (GPIO3 pull-up): U305 is high-Z without USB. R309: CH_TXD_R sits at 0 V.
- R755 (PRE_WIN pull-up, Draft4 from K_BUF), the timer taps R760–R762 and R764/R765, U706: K_BUF is 0.
- R914/D910 brake clamp: GATE_12V is dead.
- Q_CON and brake gate drives: CHAIN_K and GATE_12V are dead.
- I²C pull-ups: the bus idles high.
- TCA pull-downs: they hold inputs that are already low.
- '123 Rext resistors: the timing node sits at VCC.
- Tracker-side LDO and buffers: their rail is off.
- SW24 and K1_SENSE dividers: their rails are dead.
- MDDS select pull-ups R1205 and R1206: zero as long as GPIO25/33 are hi-Z or high. They face unpowered Ioff buffers (≤ ±10 µA max each, DS class).

**Totals, from the pack:**

| Case | Total | Breakdown |
|---|---|---|
| Typical, 25 °C | **36.8 µA** (Draft8; Draft6–7 ≈ 44) | 26 buck + 2.6 R101 + 2 C101 + 1 TVS/FETs + 0.2 switched-off FETs + 5.0 for 26.3 µA on 3V3 (via the buck). R714 now 0 parked |
| Hot (~60 °C) | **47.3–62.3 µA** (Draft8) | adds 5–20 µA hot FET leakage (Q708, Q710), hotter ESP32/TCA/TLV7031 figures: **the top of the range is over the 60 µA target** |
| At datasheet maximums | **~230 µA** | the cap leakage (C209 0.1CV, C101 0.01CV) and LVC maximums alone exceed the target |

The target is under 60 µA.

**Recommendation:** measure on the first board, or replace C209 with an MLCC bank and choose a low-leakage C101.

**Powered-down loads:** no pull or divider draws current into a powered-down load while parked. The ones that face unpowered parts:
- the MDDS select pull-ups, into Ioff buffers;
- the CH340C and tracker lines, which are now buffered.
