# Robot main board V1: DRAFT schematic (MainBoardMerge5: MainBoardChargerSW and MainBoardOptoInputs on MainBoardFinish4, 2026-12-31; MainBoardOptoInputs: opto inputs, 2026-12-31; MainBoardChargerSW: the software-only charger lockout on the routing line, 2026-12-31; ChargerSoftware: charger lockout software-only, 2026-12-30; MainBoardNucleo + fix pass, 2026-12-26; Nucleo on Zio sockets, mode B), MainBoardPlacement + fix pass (300 × 160, 2026-12-28) MainBoardRoute (routing, NOT finished, 2026-12-29) and MainBoardRouteSmall (routing, NOT finished, 2026-12-30)

**DRAFT, not for fab.** Before this board drives anything:
- The pins are Firmware's 2026-12-23 plan; assumptions A1–A9 still need the Owner's answers (table below).
- No driving on V1 until Firmware's "loss of motor power = B" handling is built and reviewed.
- **No charger lockout in hardware.** As built, only the M4 stops arming with a charger in, by reading M_CHG on PD1 (J1504.27). That code isn't written yet (Firmware backlog 39 (d)). Until it lands and passes the bring-up bench test, nothing stops arming or driving with a charger plugged in.

**Spec:** `DesignSpec-V1-Draft.md` (Draft8 adds the equal-series-R rule to the pin 24 row), from commit 3b02481, "Draft 7 changes" items 1–20 with assumptions A1–A9 and the drive-port table, plus the lead's interface message of 2026-12-23 (points 1–6, below). Draft11 adds the pin-22 row change (AT_LIMIT_N) and the wheel-sensor pins (see "Draft11 vs Draft10"). Draft12 changes no spec row (see "Draft12 vs Draft11"). Earlier: "Draft 6 changes" 1–4, "Draft 5 changes" 1–6 with 5a, "Draft 4 changes" 1–13, "Draft 3 changes" 1–12, "Draft 2 changes" 1–17, 6a–6f.

**Checker's reviews:** `Reviews/2026-12-22-Draft1-CheckerReview.md`, `…-Draft2-…`, `…-Draft3-…`, `…-Draft4-…`, `…-Draft5-…` and `…-Draft6-CheckerReview.md`; Draft7's is in the job folder, `ElectricalTeam/Jobs/2026-12-RobotBoard/Reviews/2026-12-23-MainBoard-Draft7-CheckerReview.md` (Draft8 answers it; Draft9 answers its "Re-check (Draft8)" section, Draft10 its "Re-check (Draft9)"). Draft12 answers `Jobs/2026-12-RobotBoard/Reviews/2026-12-23-MainBoard-Draft11-CheckerReview.md`.

**Datasheet research:** `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/DatasheetChecks-2026-12-22.md` and `DatasheetChecks-2026-12-23.md`. Figures from them are marked SRC. Draft7 also read, from `Jobs/2026-12-RobotBoard/Datasheets/` (downloaded 2026-12-23, logged in `Downloads.tsv`): TI TCA9535 (SCPS201F), ADS7828 (SBAS181C), DAC7574 (SLAS375), DAC5574.

## What's here

| File | What it is |
|---|---|
| `Scripts/design.py` | **Source of truth.** For every part: ref, symbol, value, footprint, LCSC number (or "unknown"), DNP flag, role, note and pin-to-net map. The sheet notes live here too. |
| `Scripts/build_schematic.py` | Generates the KiCad files below from `design.py`. |
| `Scripts/check_netlist.py` | Compares an exported netlist with `design.py`, pin by pin. Draft10 has 415 structural checks (Draft9 had 414, Draft8 252; each draft's additions are listed under its "ERC" section). Draft7's were: the drive-port pinout against an independent copy of the spec's table, DRV_SLEEP_EN pull-downs and gating, outputs low with the bus off, the NRST stretcher in series in K1's coil path, the short-trip latch wiring, H7 NRST open-drain, the mode links (A fitted, B DNP, pairs share a node), and that every cable analog input is a divider with nothing tying it to a rail. |
| `Scripts/pin_audit.py` | Draft11: the pin-map audit (datasheet pin → pad map, package, page, result, for each part family) and the NC list with a reason for every open pad. `check_netlist.py` enforces both. |
| `Scripts/test_pin_rules.py` | Draft11: negative tests for the pad, audit, AT_LIMIT_N and wheel-sensor rules (`python3 Scripts/test_pin_rules.py <good .net> <scratch dir>`). Only the full run (no case list) is the gate: exit 0 and "rule tests: N of N as expected". A case list after the scratch dir (`… 43,44`) is a **partial run**: it prints "PARTIAL RUN, NOT THE GATE" before its count line and exits **3** even when every selected case passes (1 if one fails). An unknown or malformed case number is refused: error, exit 2, nothing run. |
| `Scripts/opto_placement_brief.py` | MainBoardOptoInputs (read-only, plain `python3`): for each opto channel, the connector pin, today's parts and the nearest free top-side area for the new parts (`python3 Scripts/opto_placement_brief.py RobotBoardV1.kicad_pcb`). Never writes the board. |
| `Exports/RobotBoardV1-MainBoardOptoInputs5-2026-12-31-*` | MainBoardOptoInputs with the lead's PTC and BUS_RDY calls (current): the same set, plus `-netlist_diff.txt` against MainBoardOptoInputs4. |
| `Exports/RobotBoardV1-MainBoardOptoInputs4-2026-12-31-*` | MainBoardOptoInputs with the PTC follow-up: the same set. |
| `Exports/RobotBoardV1-MainBoardOptoInputs3-2026-12-31-*` | MainBoardOptoInputs after the re-check's fixes: the same set. |
| `Exports/RobotBoardV1-MainBoardOptoInputs2-2026-12-31-*` | MainBoardOptoInputs after the check's fixes: the same set. |
| `Exports/RobotBoardV1-MainBoardOptoInputs-2026-12-31-*` | MainBoardOptoInputs (01c8447, before the check): ERC, netlist, check_netlist, test_pin_rules, design_calcs, placement-brief logs and the safety-chain diagram. |
| `Scripts/safety_diagram.py` | One-page functional diagram of the safety chain. It looks up designators from `design.py` by role. Every wire names its net and the parts it joins; the script checks each against the exported netlist and fails (no SVG written) if one doesn't exist. |
| `Scripts/design_calcs.py` | The worst-case numbers in this README (timing, '123 one-shots, sense thresholds, comparators, leakage), with every assumption listed at the top. Renamed from `draft3_calcs.py` in Draft4. |
| `Scripts/sexpr.py`, `Scripts/libquery.py` | S-expression reader/writer, and a library pin lister: `python3 Scripts/libquery.py <Lib>:<Symbol>`. |
| `RobotBoardV1.kicad_pro`, `RobotBoardV1.kicad_sch` | The project and the root sheet (notes plus 18 sheet symbols; Draft11 adds `WheelSpeed.kicad_sch`). |
| `PowerInput … TftProg.kicad_sch` | One sheet per block. Draft7 removed `Stm32.kicad_sch` and `MotorStage.kicad_sch` (in git history) and added `H7Module`, `SafetyBus`, `DriveEnable`, `DrivePorts`, `TftProg`. |
| `RobotBoardV1.kicad_sym`, `sym-lib-table` | Project symbols LMR36520ADDAR, TCA4307 (both pinouts confirmed in Draft7) and DAC7574 (new; pins from TI SLAS375). |
| `Scripts/build_layout.py`, `Scripts/layout_placement.py` | Layout stage 1: generate `RobotBoardV1.kicad_pcb` (KiCad's bundled Python). `layout_placement.py` is the plan: fixed placements, zones per sheet, pours, proximity limits, notes. See "Layout stage 1". |
| `Scripts/layout_project_template.json` | Board and net-class settings skeleton, copied from `Tools/JlcpcbRules/test/Template-from-ToolchainTest.kicad_pro`; `build_layout.py` sets the JLCPCB values on top. |
| `RobotBoardV1.kicad_pcb` | The board: **MainBoardRouteSmall 23, routed but NOT finished, and not yet updated for the charger change** (MainBoardChargerSW: JP701, JP702 and JP801 are missing and Q704/R708 aren't DNP on it, so schematic parity will flag them; see "Board update needed" under the charger section) (see "Routing fixes 2 (MainBoardRouteSmall 19–23)"); the placed board with the display / SD change is at 089ce85; 300 × 160 mm, the Nucleo on its Zio sockets. The placement-only board is at a35c030; Layout2's routing is in git history (90d4029). |
| `Scripts/route_board.py`, `Scripts/route_lib.py` | Stage 2: the grid maze router, adapted from the power board's (credited in the header). Run with KiCad's Python after `build_layout.py`: `route_board.py [--passes=N] [--margins=3,8,25] [--save_passes] [--only=NETS] [--verbose]`. Saves the board in place. Fix pass: 300 × 160 grid, rule R5 for the guarded MCU nets (see "Placement"). |
| `Scripts/route_stats.py`, `Scripts/route_stuck.py` | MainBoardRoute (KiCad Python): layer use, vias and the guarded nets' lengths; and what the router left unjoined, by group and sheet, with a TSV (`route_stuck.py <board> [out.tsv]`). |
| `Scripts/route_first_run4.txt` | MainBoardRoute: full route 4's failed nets, the `--first` list that was tried (it didn't help; routing report section 5). |
| `Exports/RobotBoardV1-MainBoardChargerSW3-2026-12-31-*` | MainBoardChargerSW 3 (documents and tests after the re-check of ef46df6; current): netlist (notes only changed), check_netlist, test_pin_rules, design_calcs. |
| `Exports/RobotBoardV1-MainBoardChargerSW2-2026-12-31-*` | MainBoardChargerSW 2 (after the checker's review of 4be9720): check_netlist, test_pin_rules, ERC, netlist, PDF, safety-chain diagram, design_calcs, the netlist diff against cff772c and 4be9720, and the jumper-spot readout of cff772c's board. |
| `Exports/RobotBoardV1-MainBoardChargerSW-2026-12-31-*` | MainBoardChargerSW (the merge, 4be9720): the same set, with the first jumper-spot readout (estimated courtyards, superseded). |
| `Scripts/hand/net_diff.py` | Compares two exported netlists: each part's value, footprint, DNP and BOM flag, and every pad's net (sheet prefixes dropped). `python3 Scripts/hand/net_diff.py <old .net> <new .net>`. |
| `Scripts/hand/charger_jumper_spots.py` | Read only: candidate spots for JP701, JP702 and JP801 on a board that lacks them, using KiCad's stock footprints, plus what's on R518 pad 2 and the copper on the changed nets. `$PY Scripts/hand/charger_jumper_spots.py RobotBoardV1.kicad_pcb`. |
| `Exports/RobotBoardV1-ChargerSoftware-2026-12-30-*` | ChargerSoftware + ChargerFallback (software-only as built; Q704/R708 DNP, JP701/JP702 bridged; JP_CHG_OVR): ERC, netlist, safety-chain diagram. **No PDF:** commit 3's was stale (no JP701/JP702, no DNP marks) and was removed; regenerate with `kicad-cli sch export pdf`. | (MainBoardChargerSW has a PDF: `Exports/RobotBoardV1-MainBoardChargerSW2-2026-12-31-schematic.pdf`.)
| `Exports/RobotBoardV1-MainBoardRoute-2026-12-29-*` | MainBoardRoute: router log, DRC report, check_routing output, stuck list (TSV and summary), stats, ERC, netlist. |
| `Scripts/check_routing.py` | Stage 2: checks R2 (no B.Cu over In2 splits), R3 (high-Z nets 1 mm from Power-class copper), R4 (LDO thermal vias, PTC on its pour), WSn_PWR on F.Cu only, and (fix pass) R5, the guarded nets, through `r5_rule.py`. |
| `Scripts/r5_rule.py`, `Scripts/test_r5.py` | Fix pass 2: rule R5 as a function (waived only at the point where the two nets meet, near a net's own pad), and its self-test (`$PY Scripts/test_r5.py`, expect "12 of 12"): the checker's 40 mm segment, the splits at 1 and 3 mm, an aggressor via and (fix pass 3) an SCK_E track 0.3 mm beside R1506's pad must fail; the controls must pass. MainBoardRoute adds GUARD_ESC's size (0.6 mm from the pad outline fails, 0.3 mm is waived) and the aggressor track's own-pad waiver. |
| `Scripts/r5_scratch_nets.txt` | Fix pass 3: the nets of the R5 scratch route, one per line: the 12 guarded nets, 68 of the 98 aggressor nets, and MOSI_E and CS_E for R2. Command: `$PY Scripts/route_board.py --board=<copy> --passes=2 --only=$(paste -sd, Scripts/r5_scratch_nets.txt)`, then `$PY Scripts/check_routing.py <copy>`. Never on the repo board. |
| `Scripts/export_seed.py`, `Scripts/layout1e_seed.json` | Stage 2: every footprint's Layout1e position; Layout2's seed. |
| `Exports/RobotBoardV1-Layout2-2026-12-23-*` | Layout2: DRC report (one router pass, refilled), proximity report. |
| `RobotBoardV1.kicad_dru` | The project's design rules: an identical copy of `ElectricalTeam/Tools/JlcpcbRules/JLCPCB-2026-12-23-V3.kicad_dru` (1 oz), copied 2026-12-23. The canary fails on any difference, so the source note lives here, not in the file. `build_layout.py` copies it (`DRU_MASTER`). |
| `Exports/RobotBoardV1-Layout1e-2026-12-23-*` | Layout1e on Draft12c (Layout1d plus D2010–D2013 and R1566): DRC report, proximity report, layer PDF, placement SVG and PNG, 3D renders. |
| `Exports/RobotBoardV1-H7MainFix-2026-12-26-*` | H7Main exports after the checker fixes (current). |
| `Exports/RobotBoardV1-H7Main-2026-12-26-*` | H7Main exports: ERC report, PDF, netlist, safety-chain diagram, PNG of page 1. |
| `Exports/RobotBoardV1-Draft12c-2026-12-23-*` | Draft12c exports: ERC report, PDF, netlist, safety-chain diagram, PNG of page 1. |
| `Scripts/layout1d_seed.json` | Draft12c: every footprint's Layout1d position (read from the board at commit 90f9448); Layout1e's seed. |
| `Exports/RobotBoardV1-Layout1d-2026-12-23-*` | Layout1d on Draft12b (Layout1c plus the S4 resistor changes): DRC report, proximity report, layer PDF, placement SVG and PNG, 3D renders. |
| `Exports/RobotBoardV1-Draft12b-2026-12-23-*` | Draft12b exports: ERC report, PDF, netlist, safety-chain diagram, PNG of page 1. |
| `Scripts/layout1c_seed.json` | Draft12b: every footprint's Layout1c position (read from the board at commit 840522f); Layout1d's seed. |
| `Exports/RobotBoardV1-Layout1c-2026-12-23-*` | Layout stage 1 on Draft12 (only the changed parts re-placed): DRC report, proximity report, layer PDF, placement SVG and PNG, 3D renders. |
| `Exports/RobotBoardV1-Draft12-2026-12-23-*` | Draft12 exports: ERC report, PDF, netlist, safety-chain diagram, PNG of page 1. |
| `Scripts/layout1b_seed.json` | Draft12: every footprint's Layout1b position and rotation (read from the board at commit 2413cbf). Layout1c puts unchanged parts back there. |
| `Exports/RobotBoardV1-Layout1b-2026-12-23-*` | Layout stage 1 re-run on Draft11: DRC report, proximity report, layer PDF, placement SVG and PNG, 3D renders. |
| `Exports/RobotBoardV1-Draft11-2026-12-23-*` | Draft11 exports: ERC report, PDF, netlist, safety-chain diagram, PNG of page 1. |
| `Exports/RobotBoardV1-Layout1-2026-12-23-*` | Layout stage 1: DRC report (`-drc.rpt`), proximity report (`-proximity.json`), layer PDF (`-layers.pdf`), placement SVG and PNG, 3D renders (`-top3d.png`, `-bottom3d.png`). |
| `Exports/RobotBoardV1-MainBoardNucleoFix2-2026-12-26-*` | MainBoardNucleo fix-2 exports (latest): ERC report, PDF, netlist, safety-chain diagram, PNG of page 1. |
| `Exports/RobotBoardV1-MainBoardNucleoFix-2026-12-26-*` | MainBoardNucleo fix-pass exports: ERC report, PDF, netlist, safety-chain diagram, PNG of page 1. |
| `RobotBoardV1.pretty/`, `fp-lib-table` | Project footprints: `ModeLink_3Pad_0603_FitA` / `_FitB`, the A/B mode-link 3-pad (fix 2: one variant per build mode, same copper; paste and origin on the fitted pair). |
| `Exports/RobotBoardV1-MainBoardNucleo-2026-12-26-*` | MainBoardNucleo exports: ERC report, PDF, netlist, safety-chain diagram, PNG of page 1. |
| `Scripts/pcb_nucleo.py` | MainBoardNucleo: sets the 300 × 160 mm outline and places the Nucleo footprint. **Superseded by MainBoardPlacement:** `build_layout.py` now owns the outline, H1503 and the sockets. Don't run it on the current board. |
| `Scripts/make_zio_sockets.py` | MainBoardPlacement: writes the four `RobotBoardV1.pretty/NucleoZio_Socket_2xNN_P2.54mm` footprints (KiCad's PinSocket mirrored in x, so pad n lands on Zio pin n; see "Placement"). Plain `python3`, deterministic. |
| `Scripts/check_placement.py` | MainBoardPlacement (KiCad Python): every Zio socket pad against the Zio table, every part placed, no courtyard overlaps, the Nucleo keep-outs and standoff spots (with the spacer's room at each hole), parts under the Nucleo ≤ 1.25 mm, and heights (`--tall out.json`). `build_layout.py` runs its Zio check and fails on a miss. |
| `Scripts/make_nucleo_holes.py` | Fix pass: writes `RobotBoardV1.pretty/NucleoH755ZIQ_Holes_M2.5`, H1503's holes-only footprint (5 × 2.9 mm NPTH for M2.5, the Nucleo outline and spacer circles on F.Fab, no copper). Plain `python3`, deterministic. |
| `Scripts/net_lengths.py` | Fix pass (KiCad Python): `net_lengths.py <board> NET...` prints each net's length as the shortest tree over its pad centres (a lower bound on the routed length), and its pads. |
| `Scripts/placement_svg.py` | MainBoardPlacement (KiCad Python): the annotated top-view drawing (courtyards by kind, Nucleo outline, sockets with pin 1, keep-outs, heights). |
| `Scripts/layout2_seed.json` | MainBoardPlacement's seed: every footprint's position on the board at 90d4029 (Layout2 plus H1503). |
| `Exports/RobotBoardV1-MainBoardPlacementFix-2026-12-28-*` | MainBoardPlacement fix pass (current): ERC, netlist, PDF, safety-chain diagram, DRC report, proximity report, placement drawing. |
| `Exports/RobotBoardV1-MainBoardPlacement-2026-12-28-*` | MainBoardPlacement (before the fix pass): the same set. |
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
- **Changed in MainBoardOptoInputs (2026-12-31):** R713, R701, R410, R2149 and R2151 are now the opto LEDs' 330R series resistors (were the e-stop 10k series, the two Start 1k feeds and the bumper pull-ups); R2150/R2152 are the bumper pull-ups on N_BUMPn (were the series Rs); R714, R702 and R411 are 10k (were 100k); R769 is 330R (was 1k; the check's fix); J701 pins 7/8 are GND / START_SUP (were START_SUP / START_RAW); J402 pin 2 is GND.
- **Removed parts leave gaps:** D711, D712, R728, R729, R506, R507, J501, (Draft4) C720, and (Draft7) R501–R503, R505, R1201–R1206, J1201–J1203 and the whole of sheet 13 (49 parts), (Draft8) R1628/R1629, and (Draft9) C1724, D1704, (2026-12-30) D2128, and (MainBoardOptoInputs) D720, D2102, D2103. (ChargerSoftware removed Q704 and R708 on 2026-12-30; ChargerFallback put them back the same day as DNP footprints, same designators.)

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
python3 Scripts/test_pin_rules.py $B.net <scratch dir>   # expect "rule tests: 105 of 105 as expected" and exit 0 (MainBoardMerge5: 104 broken copies + the good one; MainBoardChargerSW 2 had 79 of 79, MainBoardOptoInputs 75 of 75, 49 shared). No case list: with one it's a partial run (exit 3), never the gate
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
python3 Scripts/make_zio_sockets.py   # only if the socket footprints need rewriting (deterministic)
python3 Scripts/make_nucleo_holes.py  # the same for H1503's holes-only footprint
$PY Scripts/build_layout.py      # .kicad_pcb, the .kicad_pro board settings, .kicad_dru, Exports/...-proximity.json
                                 # fails (writes nothing) if a part can't be placed, a support part is too far,
                                 # or a Zio socket pad misses its Zio pin
python3 Scripts/build_schematic.py   # again: the board save empties the .kicad_pro's sheet list; this puts it back
$PY Scripts/check_placement.py RobotBoardV1.kicad_pcb --tall <scratch>/heights.json   # expect "check_placement: PASS"
$PY Scripts/placement_svg.py RobotBoardV1.kicad_pcb <scratch>/heights.json <out>.svg
$PY Scripts/net_lengths.py RobotBoardV1.kicad_pcb M_START H7_HB WDT_AC K1A_H7   # the report's long-net table
$PY Scripts/test_r5.py                                   # R5 self-test: expect "12 of 12 as expected" (on the placed board, before routing)
L=Exports/RobotBoardV1-<LayoutRev>-<yyyy-mm-dd>            # LAYOUT_REV in build_layout.py names the proximity report
$K pcb drc --refill-zones --exit-code-violations --severity-all --schematic-parity --format report -o $L-drc.rpt RobotBoardV1.kicad_pcb
zsh /Users/afuglem/Initiatives/Projects/ElectricalTeam/Tools/JlcpcbRules/test/RunTest-V3.sh <scratch dir> $PWD/RobotBoardV1.kicad_dru   # must print PASS
$K pcb export pdf --mode-multipage --layers "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Silkscreen,F.Fab,Edge.Cuts" --common-layers Edge.Cuts -o $L-layers.pdf RobotBoardV1.kicad_pcb
$K pcb export svg --layers "F.Cu,F.Fab,F.Silkscreen,Edge.Cuts" --mode-single --fit-page-to-board --exclude-drawing-sheet -o $L-placement.svg RobotBoardV1.kicad_pcb
$K pcb render --side top -w 2400 -h 2000 --quality high -o $L-top3d.png RobotBoardV1.kicad_pcb   # and --side bottom
```

`build_layout.py` is deterministic too: two runs gave a byte-identical board, project file and proximity report.

**Routing** (after the layout; on a copy, because the router saves the board in place; about 2 hours, at nice 20):

```sh
cp RobotBoardV1.kicad_pcb RobotBoardV1.kicad_pro <scratch>/    # the placed board: build_layout.py's output, or a35c030
nice -n 20 $PY Scripts/route_board.py --board=<scratch>/RobotBoardV1.kicad_pcb --passes=1
$K pcb drc --format json --severity-all -o <scratch>/drc.json <scratch>/RobotBoardV1.kicad_pcb
$PY Scripts/route_repair.py <scratch>/RobotBoardV1.kicad_pcb <scratch>/drc.json   # takes out segments too close, dangling vias and stubs (needs --severity-all); prints the nets
nice -n 20 $PY Scripts/route_board.py --board=<scratch>/RobotBoardV1.kicad_pcb --passes=1 --only=<those nets>   # U0TXD at 27e0d92
$PY Scripts/check_routing.py <scratch>/RobotBoardV1.kicad_pcb   # R2-R5, R4I, WSn_PWR, FANOUT, ISLANDS, PADLESS, ONE, WIDTH, FLOOR, CLASS, VIP (zones refilled)
$PY Scripts/route_stuck.py <scratch>/RobotBoardV1.kicad_pcb <out>.tsv
$PY Scripts/route_stats.py <scratch>/RobotBoardV1.kicad_pcb
cp <scratch>/RobotBoardV1.kicad_pcb .                           # the board only; keep the repo's .kicad_pro
$K pcb drc --refill-zones --severity-all --schematic-parity --format report -o $L-drc.rpt RobotBoardV1.kicad_pcb
$K pcb export svg --layers "F.Cu,B.Cu,Edge.Cuts" --mode-single --fit-page-to-board --exclude-drawing-sheet -o <out>.svg RobotBoardV1.kicad_pcb
```

The router has no random choices; a second run to prove the same output wasn't done (2 hours). The router reads the Power class patterns from the `.kicad_pro` beside the board: keep the repo's copy next to any board copy. A board loaded without it gets default netclasses. Self-tests: `$PY Scripts/test_route_rules.py <d18acdb board> <scratch> <03c9070 board, zones refilled> <routed board, or -> <81924ee board, zones filled> [<cff772c board>]` (expect "41 of 41 as expected" with a routed board; "31 of 31" with `-` was the count before case 36 and hasn't been re-run since; cases 40–41, always run, test JOINED's missing-net message (MainBoardChargerSW, numbered 36–37 there); cases 27–32 are the checker's holes from 81924ee, 33–35 the ones from 377dc68, 36–37 from the re-check of cff772c and 38–39 from the check of Reroute4 (a WIDTH unit with a member outside the U202 neck's box must fail; the neck at 0.30 mm must pass), each as it must; cases 33–39 plant faults on cff772c's copper, so give cff772c's board as the 6th argument when the routed board is another route), `$PY Scripts/test_r5.py <routed board>` (expect "12 of 12"), `$PY Scripts/test_ripold.py <cff772c board>` (the `--ripold` planner, keep rule, check-name reading and a crashed check reading as a failure, expect "14 of 14") and `$PY Scripts/check_ripold.py <board before> <board after> <router log> --selftest` (after any `--ripold` run; expect PASS and two selftest lines "ok"). The steps for the current board are in `Scripts/hand/run_fixes2.sh`, then `Scripts/hand/run_fixes3.sh`, and `Reports/2026-12-31-MainBoardRoutingSmall3.md`, sections 5 and 10 (the copper up to 81924ee: `Reports/2026-12-30-MainBoardRoutingSmall2.md`, section 8).

## MainBoardMerge5 (2026-12-31, branch MainBoardMerge5) — the charger and opto changes on the board; NOT FINISHED; checked OK with fixes, fixes in 1b below

MainBoardChargerSW (9266fed) and MainBoardOptoInputs (663ff86) merged onto Finish4 (8e4ecd2), the schematic and
netlist regenerated (1,017 parts, 583 nets), and the board updated to match.
- **The update:** `Scripts/board_merge5_update.py`, with the spots in
  `Exports/RobotBoardV1-MainBoardMerge5-2026-12-31-spots.json` (from `Scripts/hand/merge5_spots.py`).
- **The routing:** `Scripts/hand/plane_reach.py` for the 3V3 pads far from the In2 pour, then one `--only --ripold`
  run on the 35 touched nets, then RDY_MB alone. Every step is in `Scripts/hand/run_merge5.sh`.
- **Moved from the briefs:**
  - U2110 to (308.75, 191.65) rot 0: the brief's spot was under the Nucleo, and U2110 is 3.7 mm tall against a
    1.25 mm limit;
  - JP701 to (135.25, 127.0) rot 90, west of Q704: from ChargerSW's spot, K1_Q3 couldn't cross BUS_GOOD_BRK;
  - R772 2 mm up to (100, 193.75), for R3.
- **Results against 8e4ecd2:**
  - islands 166 on 111 nets (167 on 112);
  - DRC 0 errors, 0 parity, 227 unconnected (228), the same 18 dangling anchor vias and 19 footprint overrides;
  - JOINED 28, the same nets; CHG_OVR_N and the new START_CHG_SEL (added to `joined_base.txt`) pass;
  - WIDTH 0;
  - unrouted 8,395 mm (8,545).
- **Still open on the new nets:** CHG_OK_BUF at JP702.3 and START_RAW2 at U402.3, the same connections that were
  open on 8e4ecd2, plus START_RAW at R703.1 and the three socket stubs.
- **Router fix:** a failed width-round re-route's copper is now taken out before the put-back (`route_board.py`
  `fix_widths`).
- **U724's 3V3** is a 65 mm track to the pour's corner, because the brief put U724 57 mm from J701.
- **Checks:** check_netlist 0, pin rules 105 of 105, ERC 1 (the U302/U303 tie), safety_diagram 0, check_placement
  PASS, test_route_rules 41 of 41, test_r5 12 of 12, test_ripold 14 of 14, check_ripold PASS, canary PASS.
- **Logs:** `Exports/RobotBoardV1-MainBoardMerge5-2026-12-31-*`.
- **Report:** `Reports/2026-12-31-MainBoardMerge5.md`.
- **[Corrected 2026-12-31]** "U724's 3V3 is a 65 mm track": step 1b replaced it (below). The update also took out
  109 plane, floored and Power items at changed pads, not only signal copper; all were re-laid.

### MainBoardMerge5 1b and 1c (2026-12-31): the checker's fixes, and CHG_E's pull-up

- **Power copper:** F103 back at (66, 138); MOTOR_BUS_IN's trunk back at 1.0 mm (8e4ecd2's, 88.7 mm); F.Cu pours at
  F103.1 (5.6 × 5.6 mm) and F103.2 (3.2 × 8.5 mm); MOTOR_BUS's via moved off F103.2. TRK_FUSED 1.4 mm with four
  1.2/0.6 vias. U724's 3V3 is R1's 166 mm route at 0.25 mm (the trunk walls in its pocket, and In2's 3V3 starts at
  x 114).
- **route_width:** FUSE_TRIP sizes F102, F103, F701, F702 and F1101 to their trip current (datasheets on file);
  PACK_PROT's basis is 5.3 A.
- **Field24 netclass** (0.25 mm clearance) for the 12 off-board 24 V raw input nets, routed again (jobs R2c, R2e, R3;
  19 thin chain nets moved out of the way and back). Field24 enforces **clearance only**: its copper is 0.15 mm with 0.45/0.2 vias
  (the router's `--small` sizes, the same as Default), not the class's 0.20 mm and 0.6/0.3; class widths aren't
  minima in DRC.
- **Silk:** JP701 outline and cut mark (and, since the step-2 text fixes, "CUT" at (138.35, 125.70) by the east tick), refs for JP701/JP702/JP801, the three labels. JP701 stays at (135.25, 127.0)
  rot 90; its label sits 19.3 mm east, at (154.0, 131.5).
- **test_fixwidths.py:** fix_widths with a failed re-route leaves only the original copper.
- **1c:** R1528 (R_CHG_E_PU) is 100k from CHG_E to always-on 3V3, so an open R803 or LNK_CHG_B reads "charger in".
  See the charger section, item 3. On the board, R1528.2's stub and via changed from GND to 3V3.
- **Results:** DRC 0 errors, 226 unconnected; islands 165 on 110 nets (PWM_L joined); WIDTH 0; JOINED 28; pin rules
  107 of 107; check_netlist 0; every other check as before.
- **Replay:** `Scripts/hand/run_merge5_1b.sh`, then `Scripts/hand/merge5_fix1c_r1528.py`. **Logs:**
  `Exports/RobotBoardV1-MainBoardMerge5-1b-2026-12-31-*` and `-1c-2026-12-31-*`. **Report:**
  `Reports/2026-12-31-MainBoardMerge5-Fix1b1c.md`.

### MainBoardMerge5 step 2, Zio (2027-01-01): the socket fan-out released and routed

- **`--fanout`** (`route_board.py`, `check_routing.py`, `check_ripold.py`): the Owner laid the real Nucleo on the 1:1
  print and it lines up, so the fan-out keep-out zones are gone. Socket-only groups route like any island.
  check_routing's FANOUT counts socket pads not yet joined to their net. Without the flag, the old rule holds.
- **One `--only` run** on 103 nets (the 58 socket signal nets and the stuck H7 I/O behind them), with ripold. ripold
  undid all it tried. MOD_3V3 and NUC_VIN (floored) and MOTOR_BUS, MOTOR_BUS_IN and TRK_FUSED were left off.
- **D2115.2's GND:** the run's new EXP_ENC2_A via cut the pad's GND via off the In1 fill. A second GND via at
  (304.85, 100.50) fixes it, with no copper moved. The old via stays (a DRC dangling-via warning) until step 3.
- **Results against 663aeb3:**
  - socket pads open 5 of 61 (MOD_3V3, NUC_VIN, J1503.8, J1503.12, J1504.4);
  - islands 149 on 101 nets (165 on 110);
  - DRC 0 errors, 154 unconnected (226);
  - JOINED 25 (28), none new;
  - WIDTH, R3, R5, ONE and VIP 0.
  - No power, guarded or floored copper moved (a net-by-net diff); every other check as before.
- **Replay:** `Scripts/hand/run_merge5_zio.sh`. **Logs:** `Exports/RobotBoardV1-MainBoardMerge5-Zio-2027-01-01-*`.
  **Report:** `Reports/2027-01-01-MainBoardMerge5-Zio.md`.

### MainBoardMerge5 step 3 (2027-01-01): the hand routes

One commit per job, checks after each (`Exports/RobotBoardV1-MainBoardMerge5-Step3-2027-01-01-<job>-*`).
- **H1, NUC_VIN** with the J1503.15 stub: the router's 1.4 mm path, drawn at 0.55 mm (`narrow.py`; floor 0.40 mm).
  MOD_3V3's J1503.7 stub too.
- **H2, HOLD_IN:** 3V3_PERIPH's 0.40 mm diagonal to C1710 re-laid beside K_BUF (0.20 mm from it) to open a lane;
  HOLD_IN drawn by hand at 0.15 mm (`rmseg.py`, `draw.py`). MOD_VIN, K_BUF and R1704 didn't move. What a short
  there does: "Rails next to the safety nets", under the safety-layer table.
- **H3, BRAKEn_SNS: held.** They join only by 240–250 mm paths with 14–20 vias on the 680k node. **[Corrected
  2027-01-01, CheckStep3 MUST 1: the suggestion to move R916/R918/R920/R922 to U1601 is withdrawn. BRAKEn_LO is a
  low-impedance Power-class node that flies to about 55 V at brake turn-off, so it must not run long through logic.
  The lead's decision: the chain stays as drawn (100k at the brake; 680k, 1 nF and clamp at U1601), and step 4 plans
  a BRAKEn_SNS lane of about 180 mm or less, 4 vias or fewer each, R3 kept.]**
- **H4:** D2115.2's old dangling GND via and stub taken out; the pad reaches In1 by the step-2 via.
- **H5:** J1503.8, J1503.12 and J1504.4 joined with `route_dial.py` (route_board with an exact search, no budget).
- **Results against f2429f9:** socket pads open 0 of 61 (5); islands 144 on 96 nets (149 on 101); DRC 0 errors, 144
  unconnected (154); JOINED 21 (25), none new; PADLESS 0 (4); WIDTH, R3, R5, ONE and VIP 0; every other check as
  before.
- **Left:** nit 7's spacing (PERIPH_OK beside K_BUF, PR_ATL beside H7_NRST), not cheap without moving other copper.
- **Replay:** `Scripts/hand/run_merge5_step3.sh`. **Report:** `Reports/2027-01-01-MainBoardMerge5-Step3.md`.

## MainBoardFinish4 (2026-12-31, branch MainBoardFinish4) — NOT FINISHED, a little better than cff772c; checked OK, the line

A finishing pass on cff772c's board: `route_board.py --ripold` (rip other nets' signal copper near each stuck pin,
route again, keep a net only if nothing gets worse), one `--only` run on cff772c's 113 stuck nets
(`Scripts/hand/run_finish4.sh`), then BRAKE3_SNS and BRAKE4_SNS put back on cff772c's copper
(`Scripts/hand/restore_nets.py`: the run kept them at no gain and their vias cut 3V3 at U1601.21 off its pour).
Islands 167 on 112 nets (cff772c 169 on 113); DRC 0 errors and 228 unconnected (230); JOINED 28, the same nets;
NUC_VIN still the one floored net open; all 32 nets on the safety list still open. U0RXD is the one net joined.
9 nets' copper changed (the check of 8e4ecd2): AUX_FB, BRAKE_G12, BRAKE_GATE, CANL, DISP_MISO, EXP_I2C4_SDA,
PRE_WIN, SHORT_TRIP, U0RXD; the rest of the 16 the run kept were redrawn as on cff772c. Checked OK, safe to adopt
(`Jobs/2026-12-RobotBoard/Reports/2026-12-31-CheckFinish4.md`): it's the line in place of cff772c.
Checks and tests: `Scripts/test_ripold.py` (11 cases; 14 since MainBoardMerge5) and `Scripts/check_ripold.py`. Logs:
`Exports/RobotBoardV1-MainBoardFinish4-2026-12-31-*`. Report, with what's left by area:
`Reports/2026-12-31-MainBoardFinish4.md`.

## MainBoardChargerSW (2026-12-31, branch MainBoardChargerSW): the charger change on the routing line

ChargerSoftwareFixes (4c3a7bf) merged into MainBoardRouteSmall (cff772c); the merge base is 4082091. No opto commits (a196da0, d0b9d3f, 0385178 aren't in 4c3a7bf). The Owner's decision stands (2026-12-30): software-only lockout, the JP801 solder-jumper override, "override is always override". The charger sense is still the TLV7031 window with the 68k end-of-line resistor.

- **Merge:** one conflict, this README (both sides added a section above "Routing fixes (MainBoardRouteSmall 11–17)"); both kept, with the routing side's new heading for that section. `design.py` merged by itself (the routing side's bleed-timing note on sheet 4, the charger side's jumpers). 4c3a7bf has no board change; `RobotBoardV1.kicad_pcb` is cff772c's, untouched.
- **Regenerated:** `build_schematic.py` gives exactly the auto-merged sheets (Esp32 from cff772c, ChargeInhibit, IoExpander, SafetyChain and the root from 4c3a7bf); the netlist is electrically identical to 4c3a7bf's.
- **Label fix:** M_CHG is J1504.27 (Zio CN9-27, Nucleo PD1), not "J1501 pin 22" (J1501 is only the logical pin map now): this README, the spec, a `design.py` comment and check_netlist's message.
- **Netlist against cff772c:** 1,002 → 1,005 parts. New: JP701, JP702, JP801 (not in the BOM). Q704 and R708 become DNP (same footprints). U702.6 CHG_OK_BUF → START_CHG_SEL (new net, with JP702.2). EXP3_P14 → CHG_OVR_N (U504.17, R518.1, JP801.3). R518.2 GND → 3V3. JP701 on K1_Q3/K1_Q4; JP702 on 3V3/START_CHG_SEL/CHG_OK_BUF; JP801 on CHARGER_PRESENT/GND/CHG_OVR_N. Nothing else.
- **Checks:** check_netlist 0 problems (1,005 parts, 573 nets, 1,466 structural checks); test_pin_rules 76 of 76 as expected; ERC 1 error, the known U302/U303 tie; safety_diagram 0 problems. Logs and the schematic PDF: `Exports/RobotBoardV1-MainBoardChargerSW-2026-12-31-*`. Report: `Reports/2026-12-31-ChargerSW.md`.

### MainBoardChargerSW 2 (2026-12-31): the checker's fixes on 4be9720

The checker's report: `Jobs/2026-12-RobotBoard/Reports/2026-12-31-CheckChargerSW.md` (OK with fixes).

- **D802 (DZ_CHG), the clamp on CHG_INH_N, is now a BZT52C6V2 (was BZT52C5V6).** This is a value swap only: same SOD-123 footprint, same Diodes DS18004 family, no board change.
  - **Why:** the clamp's leakage pulls an open wire's reading down. From about 12.9 to ~36 µA on the node (`design_calcs.py`), an open wire reads "unplugged", so with the software-only lockout the robot could arm with a broken inhibit wire.
  - **Neither old figure was a datasheet number for this node.** The 13.4 µA in design_calcs was a stale Draft4 sum: two LVC inputs at 5 µA, a zener at 3 µA and R708's 10M, none of them on the node any more. The 7.4 µA was borrowed from the e-stop sense calculation.
  - **What the datasheet bounds:** DS18004 gives the 5V6 only IR ≤ 1 µA at 2 V, so it says nothing at the node's 3.4 V. The 6V2's limit, ≤ 3 µA at 4 V, does cover 3.4 V. Both limits are at 25 °C.
  - **The open wire with the 6V2:** with D802 at its 25 °C limit plus 0.31 µA through the CH6 divider, an open wire reads ≥ 0.929 × 3V3, against the high threshold's maximum of 0.717.
  - **Hot isn't specified.** If leakage doubles every 10 °C (EST), a part at its 25 °C limit would sit in the band at about 46–61 °C. A typical part leaks far less (EST). So there's a new bring-up check: the open-wire reading at about 70 °C must be ≥ 0.90 × 3V3, which proves ≤ 4.9 µA. If it fails, the fallback is the BAS416 clamp (see the bring-up section).
  - **The 6V2's clamp:** VZ ≤ 6.6 V at 5 mA, +3.7 mV/°C max, so ≤ 6.77 V at 70 °C. That's under the TLV7031 inputs' 7 V, though with less margin than the 5V6's 6.0 V. With 29 V on the pin, ≤ 53 µA flows back into 3V3 through R802.
  - **The LCSC code is still to find**, as it was for the 5V6.
  - **New check_netlist rule:** the DZ_CHG part must have an IR limit at or above 3.4 V. That limit plus the fixed leakage must be at most a third of the edge, and VZ at 70 °C must stay under 7 V. The limits come from `design.ZENER_DS18004`.
  - **Three must-fail cases** (76–78): D802 as BZT52C5V6 (no IR limit at 3.4 V), as BZT52C8V2 (VZ 8.98 V hot) and as a part with no limits on file.
  - **Not done** (needs a harness change): halving R802 and the 68k end-of-line resistor to 33k, with R801 at 4.7k 0805. That would double the edge to about 26 µA, but it doubles the idle current and changes a footprint.
- **JOINED:** `Scripts/joined_base.txt` now lists CHG_OVR_N in place of EXP3_P14. `route_rules.joined_rule` now fails with the net's name when a listed net isn't on the board. Until the board is updated, check_routing's JOINED will fail on CHG_OVR_N, as it should.
- **Notes:** spec item 7 now describes the software-only chain and Start AND. Q729's note now says the M4 drives M_K1_ALLOW on J1505.33 (CN10-33, PE0). The file table has rows for the new exports and hand scripts. The routing section's old check counts are marked "(at cff772c)".
- **Board update list:** re-picked with KiCad's stock courtyards (3.39 × 2.59 and 4.69 × 2.59 mm). JP801 is kept ≥ 2.5 mm from fine-pitch pads, and JP702 ≥ 1 mm from TMR_RC. R518's stub and via also need moving to 3V3. Details: `Reports/2026-12-31-ChargerSW.md`, section 4.
- **Checks:** check_netlist 0 problems (1,005 parts, 573 nets, 1,469 structural checks); test_pin_rules 79 of 79 as expected, exit 0; ERC 1 error, the known U302/U303 tie; safety_diagram 0 problems. Netlist against 4be9720: D802's value only. The `.kicad_pcb` is still cff772c's. Logs: `Exports/RobotBoardV1-MainBoardChargerSW2-2026-12-31-*`.

## Charger lockout: software-only as built, hardware gate kept as a fallback (ChargerSoftware + ChargerFallback, 2026-12-30, branch ChargerSoftware)

**The Owner's decision (2026-12-30, about 22:00, in Wags's chat):** the robot shouldn't refuse to arm in hardware because of the charger. Firmware watches the charger signal and refuses to arm itself; the charger signal must not disable K1 directly. The override is a zero-cost solder jumper for a field fix, and "override is always override" (no re-arm refusal tied to it). **The charger lockout is now firmware-only.** The DPDT slide-switch override (SW_CHG_OVR) was never built; it is **dropped**.

**ChargerFallback (Wags, on the Owner's decision, later on 2026-12-30):** don't delete the hardware gate. It stays as a **documented fallback at no BOM cost**, and **the board is built software-only.** Q704 and R708 are back as **DNP footprints**; two **normally bridged** solder jumpers make the fabricated board software-only. Commit 4 does this on top of commits 1–3 (history not rewritten), so items 1 and 2 below now read as the as-built state.

### What changed

1. **CHG_OK leaves K1's coil chain (as built).** Q704 (Q_CHG) and R708 (its 10M gate pull-down) stay on the board as **DNP footprints**, with Q704's gate still on CHG_OK and R708 from CHG_OK to GND, as before. **JP701 (JP_CHG_Q)**, a normally bridged 2-pad solder jumper (`Jumper:SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm`, a KiCad net tie, pads 1–2), sits across Q704's drain and source (K1_Q3 to K1_Q4). As fabricated the chain is K1_COIL_LO → Q703 (Q_WDT) → Q727 (Q_STR) → JP701's copper → Q729 (Q_K1_ALLOW) → GND. Q729's drain stays on K1_Q4, as in the old design.
   - **K1 pull-in, both builds** (`design_calcs.py` draft7(); must-operate from `Datasheets/Omron-G5V-2.pdf` p.2; FETs ≤ 3 Ω each, EST, line TBD, ×1.5 hot, 20 mA):

     | Build | FETs in the chain | Drop typ / worst / hot worst | Pull-in pack, spec-limit relay, 23 / 60 / 70 °C coil | Typical relay | Margin to ~23.0 V resting (EST) |
     |---|---|---|---|---|---|
     | **As built** (JP701 bridged, Q704 DNP) | 3 (Q703, Q727, Q729) + the bridge (milliohms, EST) | 0.06 / 0.18 / 0.27 V | 18.5 / 21.2 / **21.9 V** | ~15.2 / 17.6 / 18.1 V | **1.1 V** |
     | **Fallback** (JP701 cut, Q704 fitted) | 4 (+ Q704), the old design | 0.08 / 0.24 / 0.36 V | 18.5 / 21.3 / **22.0 V** | ~15.3 / 17.7 / 18.1 V | **1.0 V** |
2. **CHG_OK leaves the Start AND (as built).** U702 (U_AND, 74LVC1G11) pin 6 now goes to **START_CHG_SEL**, the centre pad of **JP702 (JP_CHG_AND)**, a 3-pad solder jumper normally bridged 1–2 (`Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm`). Pad 1 is 3V3, pad 3 is CHG_OK_BUF. As fabricated U_AND = START_PULSE AND WDT_OK (third input on 3V3). U703B (U_SCHMITT B) still makes CHG_OK_BUF from CHG_OK, as before, so the fallback works; as built CHG_OK_BUF stops at JP702's bridged-away pad 3. No CMOS input floats. No part types change.
3. **The charger signal goes only to firmware (as built).** Kept as they were: J801, R801, R802, C801, D802, the window (U802, U803, R804–R806), U804 (CHG_OK), U801 → R803 10k → **CHARGER_PRESENT** (U504 P12; the M4 through LNK_CHG_B → CHG_E → U1502 → CHG_B → 330R → M_CHG, J1504.27 / Zio CN9-27, Nucleo PD1), CHG_WIRE_OK (U504 P13) and the CH6 tap (R1626/R1627). **As built CHG_OK drives only U801**, plus U703B into JP702's dead pad and the DNP Q704/R708. A broken inhibit wire still reads "charger in" on CHARGER_PRESENT.
   - **CHG_E's pull is a pull-up (MainBoardMerge5 1c, 2026-12-31; checker's CheckH7ShimAnswers, board problem 1).** R1528 (R_CHG_E_PU) is 100k from CHG_E to **always-on 3V3**, no longer to GND. Before, an open R803 or LNK_CHG_B (R1552) read "no charger" on PD1 and nothing caught it; now either reads **"charger in"**, so the robot refuses to arm (fails safe, and shows). Numbers (`design_calcs.py`, SN74LVC125A SCAS290T §5.3/§5.5): charger absent, CHG_E ≈ **0.30 V** typ, 0.50 V worst at 85 °C (0.60 V at 125 °C without D801's share), under the LVC125A's VIL of 0.7 V (MOD_3V3 2.3–2.7 V) or 0.8 V (≥ 2.7 V) and the TCA9535's ~0.99 V. R803 or R1552 open: ≥ 2.19 V at 85 °C **[Corrected, step 2 text fixes: was 2.49 V; D801's leakage is ~4 µA at 85 °C on Diodes' typical curve, not ~1 µA]** **[Added 2027-01-01, CheckZio nit 3: the 4 µA is a typical-curve estimate (EST), not a bound; the BAT54S sheet gives a maximum only at 25 °C, so the 0.50 V and 2.19 V "worst" figures rest on a typical D801 number]**, over PD1's VIH of 2.0 V, so PD1 reads "charger in" and the robot refuses to arm. It's **not assured for U504 P12** (TCA9535 VIH 0.7 × VCC ≈ 2.24 V): an open R803 may leave P12 reading "no charger". Firmware's PD1/P12 disagreement check flags that, and PD1 alone still stops the robot, so it fails safe. Not assured at 125 °C. **JP801 still wins:** bridged, CHARGER_PRESENT and CHG_E (through R1552's 0R) sit at 0 V, so PD1 and U504 P12 read "no charger". **Mode A** (R1552 open): the pull-up only defines the unused buffer input; CHARGER_PRESENT and P12 are untouched. **Module off:** U1502's inputs accept 5.5 V whatever its supply (abs. max. VI −0.5 to 6.5 V, no VCC term), so no path into MOD_3V3; SCAS290T gives no Ioff row for this part, and the input already saw ~3.0 V with MOD_3V3 off whenever a charger was in. Not MOD_3V3: that would back-feed ~30 µA into an unpowered Nucleo with a charger in. **Park:** +30 µA on 3V3 with no charger (≈ +5.7 µA from the pack; the mode-B total is now 47.2 µA typ, 58.7–76.0 hot), 0 with a charger in. **Still open:** an open U1502 pin-9 joint floats the input; only firmware comparing PD1 with P12 catches that.
4. **The override, JP801 (JP_CHG_OVR): option (a), a 3-pad open solder jumper.** Pad 1 CHARGER_PRESENT, pad 2 (middle) GND, pad 3 **CHG_OVR_N** (U504 P14). Footprint `Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm` (KiCad stock: three 1.0 × 1.5 mm pads at 1.3 mm pitch). One blob across all three pads:
   - forces CHARGER_PRESENT to "no charger" after R803, so U504 P12 **and** the M4's copy both read "no charger" (the M4's copy is taken from CHARGER_PRESENT, downstream of the jumper; check_netlist now enforces this);
   - pulls U504 P14 low, so firmware reads "override on";
   - costs U801 3.3 V / 10k = 0.33 mA into the short through R803 (Ohm's law), far under the LVC output rating.
   - **Why (a):** it needs no new part and no new BOM line. U504 P14 was a spare input with a fitted 100k pull-down (R518, the existing 100k 0603 line). R518 now goes to 3V3 instead of GND and becomes P14's pull-up. The jumper itself is copper only (not in the BOM).
   - **Idle:** 0 µA with the jumper open (as built). Bridged, R518 draws 33 µA on always-on 3V3, about 6 µA from the pack (× 0.19, `design_calcs.py idle()`).
   - **Silkscreen** beside it: "CHG OVR: bridge = no charger".
   - **A partly bridged jumper:** pads 1–2 only = CHARGER_PRESENT reads "no charger", but P14 doesn't show the override. With a charger in, firmware's backstop (Backlog 95, rule 20) then refuses to arm, because CH6 shows the charger. It also refuses if CH6 or CHG_WIRE_OK shows an open wire. It says why on the screen and in the log. With no charger in, pads 1–2 only changes nothing. Pads 2–3 only = P14 says "override", but the charger signal is real, so a charger in is still refused on CHARGER_PRESENT. Only all three pads bridged is the override.

### What each build does and doesn't catch (replaces the "Charger lockout" rows below)

**As built (software-only):** the rows below. **Fallback build** (JP701 cut, Q704 + R708 fitted, JP702 cut 1–2 and bridged 2–3): the old design exactly. Q704 opens K1's coil with a charger in **or** a broken wire, and U702 refuses a Start, in hardware, whatever firmware does. Firmware's lockout still runs on top.

| Build | Catches | Doesn't catch |
|---|---|---|
| **As built** | Arming with a charger in or a broken wire, **only through firmware** (the rows below). | Any firmware mistake about the charger: nothing in hardware stops arming or driving with a charger in. |
| **Fallback** | Arming with a charger in or a broken wire, in hardware (Q704 opens the coil, U702 blocks Start), even if firmware is wrong. A plug-in while armed drops K1 at once. | A charger whose own contact fails open; a window comparator, U804 or U703B stuck high; the resistive blind band (all as the old design). **JP801 can't override the hardware gate** (Q704's gate and U703B read CHG_OK, upstream of U801, R803 and JP801). The fallback's override is the full procedure under "Bring-up and the documented fallback": pack disconnected, remove JP702's 2–3 blob first, then bridge 1–2, re-bridge JP701, **and bridge JP801, every time** (firmware's CHARGER_PRESENT is U801's inverse of the same CHG_OK, so firmware sees the same false "charger in"), checking each bridge after it's made. |

As built, layer by layer:

| Layer | Catches | Doesn't catch |
|---|---|---|
| **Charger lockout, firmware-only** (the M4 reads M_CHG = CHARGER_PRESENT and holds K1_ALLOW low; in mode A the ESP32 reads U504 P12) | Arming with a charger in. Arming with a broken inhibit wire or a missing end-of-line resistor (CHARGER_PRESENT reads "charger in"). A plug-in while driving, **only if** firmware drops K1_ALLOW when CHARGER_PRESENT goes high while armed. | **A firmware mistake:** nothing in hardware stops arming or driving with a charger in any more. **A plug-in while driving** if firmware doesn't act. A charger whose own inhibit contact fails open; a window comparator or U804 stuck high; the resistive blind band (as before). |
| **Chain watchdog** (U601, Q703) | A hung, crashed or unpowered M4: the heartbeat stops and K1 drops in ~0.15–0.5 s, charger or not. | Firmware that runs but decides wrongly, about the charger or anything else. |
| **JP_CHG_OVR** (field override) | A firmware that wrongly reads "charger in": bridged, CHARGER_PRESENT and M_CHG read "no charger", so the robot can arm again. **Only when all three pads are bridged** (P14 LOW); a partial bridge doesn't override (rule 20). | A firmware fault elsewhere. It overrides only when **all three pads** are bridged: the backstop (Backlog 95) stands down only while P14 reads LOW. Once bridged, **a real charger is invisible**: the robot can arm and drive with a charger plugged in. If the deciding controller can't read the charger signal (U504 in mode A, the M4's PD1 in mode B), the robot won't arm, with or without JP801 (it fails closed). |
| **Cord in, wall off** (MainBoardChargerSW, checker on 4be9720) | Nothing in hardware or firmware. **Covered by the Owner's habit of unplugging the charger from the robot first** ("I will always unplug it from the robot first", `Jobs/2026-12-RobotBoard/Research/2026-12-31-ChargerPins.md`, "Closed"). | With an active-inhibit charger (low only while it has mains), cord in with mains off reads "unplugged", in this build and in the fallback build. Someone can press Start between plugging the cord in and switching the wall on, and a robot that's still armed when the cord goes in stays armed until mains comes on, while a person is at the socket. Passive-link chargers don't have this gap. |

### Firmware (rule 20 replaced; agreed with Firmware for the ESP32, 2026-12-31; M4 pending)

- **Agreed** (firmware: `ChargerLockout`, BoardV1Mdds30 686b940, checked by Firmware at 45c7ff1): the arm decision refuses on CHARGER_PRESENT high **or unreadable**, plus the backstop below (Backlog 95). Unreadable (mode A; mode B is in the next bullet) means no confirmed read of U504 P12 yet, or a stale or failed U504 read: the robot then won't arm, which fails closed. With JP801 bridged, P12 reads "no charger" within about 50 ms of a good read, so the override works. P13, P14 and CH6 feed one arm decision only, the backstop below (Backlog 95, Wags 2027-01-02). The ESP32 build has it now. The M4 (M_CHG, PD1) uses the same shared rule, but its pin-read code isn't written yet.
- **Unreadable means refuse, in the controller that decides.** Mode A (the ESP32 decides): if U504 can't be read, the robot won't arm, with or without JP801. Mode B, this board (the M4 decides): if the M4's own PD1 (M_CHG) read isn't confirmed yet, the robot won't arm. The ESP32's U504 P12 copy is also checked: either copy unknown refuses an arm (the Mode B bullet below). **But U504 P00 is MODULE_PWR_EN**, which drives Q_MOD_DRV (gate pulled down by R_MODPWR_PD, 100k), which switches Q_MOD, the H7 module's power. A U504 that loses power (always-on 3V3 fails or is power-cycled) returns its pins to inputs, so the H7 goes unpowered and K1_ALLOW low: the robot can't arm at all, with or without JP801 (fail-safe, not the charger rule). The TCA9535 has no reset pin, so an ESP32 crash or reset, or a hung I²C bus, doesn't release P00: the H7 stays on, and JP801 works. A damaged U504 that still has power could hold P00 either way. **Exception, bench only:** with the Nucleo's JP2 on 1–2 (ST-LINK power, as it ships) or 7–8 (CHGR) and its ST-LINK USB plugged in, the H7 runs without U504. That's not unsafe: M_CHG stays valid (U1502 runs from MOD_3V3), so the PD1 rule and JP801 still work. On the robot, JP2 must be on 3–4 (see the Nucleo power notes). Either way it's a fail-closed refusal for a fault, and the jumper can't override it. JP801 ties CHARGER_PRESENT low upstream of both U504 P12 and M_CHG, so the override works in both modes.
- **This board is mode B: the M4 drives K1_ALLOW, and its code isn't written.** So the agreed lockout isn't yet in the code that controls K1. The bring-up bench test can't pass, and the board mustn't drive, until the M4 code lands.
- **Mode B (Firmware, 2026-12-31):** the M4 decides from M_CHG (PD1), cross-checked against the ESP32's U504 P12 copy over the link (Firmware ChargerDisagreement, wired by Backlog 94). Either copy reading "charger in" or unknown refuses an arm; the two disagreeing for 200 ms (or more than half of any 300 ms) latches a refusal until a Start with the copies agreeing. A GND short on the shared part (CHARGER_PRESENT and CHG_E) makes both copies agree on "no charger"; the backstop (Backlog 95) covers that. (Firmware's H7 design note, "Charger lockout, in software"). Design agreed; the M4 code is pending (Firmware backlog 39 (d)).

- **The main arm decision uses CHARGER_PRESENT:** M_CHG (PD1) on the M4, U504 P12 on the ESP32. HIGH = charger in **or** broken inhibit wire → hold K1_ALLOW low (mode A: withhold the heartbeat). If it goes high while armed, drop K1_ALLOW.
- **CHG_WIRE_OK (U504 P13), CH6 (ADS7828, 1/11) and CHG_OVR_N (U504 P14): display, log, and one backstop** (Wags, 2027-01-02; Firmware Backlog 95).
  - **The backstop:** refuse to arm (while Armed, end the arm the charger way) when CH6 reads "charger in" or "open wire", or CHG_WIRE_OK is LOW, **and** CHARGER_PRESENT reads "no charger", **and** P14 reads HIGH (no override).
  - **Why:** a GND short on the shared part of CHARGER_PRESENT (CHARGER_PRESENT and CHG_E, one node through R1552 0R) makes both the M4's and the ESP32's copies read "no charger", so their cross-check can't see it. CH6 taps the inhibit pin upstream, so it still sees the charger. The spots routing can't clear are U1502 pins 9–10 and JP801 pads 1–2, both on the waived list with inspection on every board.
  - **The override still works:** all three JP801 pads bridged pulls P14 LOW, and the backstop stands down.
  - **It newly refuses, and fails closed:** pads 1–2 only; a full bridge with an open pad-3 joint; a GND short on CH6's tap. Each shows its reason on the screen and in the log.
  - **If the ESP32's view of CH6, CHG_WIRE_OK or P14 is unknown,** the backstop doesn't refuse by itself. But the M4's copy cross-check does: either charger copy (PD1, or the ESP32's P12 over the link) reading unknown refuses an arm (Firmware, 2027-01-02; Backlog 94 wires it). So a lost link blocks every arm, with or without the override, and fails closed.
  - **Unchanged:** cord in with the wall off reads "unplugged" on all three ("Cord in, wall off" above).
- **U504 P14 (CHG_OVR_N) must stay an input** (the TCA9535's power-up default). A bridged jumper ties it to GND: driven high as an output, it would short. LOW = override on: show it on the display and log it. The M4 can't read P14 (U504 is on the ESP32's I²C); the ESP32 passes it on over SPI.
- **Half-bridged jumper:** P14 LOW with CHARGER_PRESENT HIGH = pads 2–3 only (still refused on CHARGER_PRESENT). CH6 or CHG_WIRE_OK showing a charger or an open wire while CHARGER_PRESENT reads "no charger" and P14 is HIGH = pads 1–2 only, or a fault: the backstop refuses (above). Log both, with the reason.

### Jumper states, by build

Three different jumpers. They ship as in the first column; only the fallback changes them.

| Jumper | Where, and what it does | **As built, software only: the first boards** (Q704 DNP with its bridged jumper, the ChargerFallback build) | **Fallback build (fit Q704)** |
|---|---|---|---|
| **JP701** (JP_CHG_Q), 2-pad | Across Q704 (K1_Q3–K1_Q4), in K1's coil chain | **Bridged** in copper (Q704, R708 DNP) | **Cut, and checked open**, then Q704 and R708 fitted |
| **JP702** (JP_CHG_AND), 3-pad | The Start AND's charger input (U702 pin 6): pad 1 3V3, pad 2 U702.6, pad 3 CHG_OK_BUF | **1–2 bridged** in copper (to 3V3), **2–3 open** | **1–2 cut**, **2–3 bridged** (each checked) |
| **JP801** (JP_CHG_OVR), 3-pad | The override: pad 1 CHARGER_PRESENT, pad 2 GND, pad 3 CHG_OVR_N | **Open** (all pads). Bridging all three is the override, done by hand when needed | **Open**. On its own it can't override this build. **The field override for this build** (pack disconnected, every step checked, see "The fallback's override"): remove JP702's 2–3 blob and re-bridge 1–2, re-bridge JP701, and bridge all three JP801 pads. Q704 and R708 can stay fitted. That returns the board to the software-only build with its override on |

The "JP801 open" check below is the override jumper only. JP701 and JP702 1–2 ship bridged, as the Owner's build needs.

### Bring-up and the documented fallback

- **Bring-up, bare board, before the first power-up (checker fix 3):** check continuity across **JP701** (K1_Q3 to K1_Q4) and across **JP702 pads 1–2** (3V3 to U702 pin 6), and that JP702 pads 2–3 are open, and that **JP801 (the override; not JP702) has its three pads open** (1–2 and 2–3; a fab-bridged JP801 means the override is always on and a real charger is invisible). If JP702 1–2 is open, U702 pin 6 floats (an undefined CMOS input). If JP701 is open, K1 can't arm: safe, but puzzling at bring-up.
- **Bring-up checklist item (before the robot drives):** the M4's PD1 charger code exists (Firmware backlog 39 (d)); then Firmware's software charger lockout is bench-tested, override included: with a charger plugged in (and with the inhibit wire open) the robot refuses to arm and drops K1 if it was armed; with JP801 bridged it arms, and P14 reads "override on".
- **Bring-up check, the open-wire reading hot (MainBoardChargerSW 2; threshold from the checker's re-check of ef46df6):** with the inhibit wire open at J801 and the board at about 70 °C (heat gun or oven), measure CHG_INH_N with a meter. It must read **≥ 0.90 × 3V3**, and CHARGER_PRESENT must read "charger in".
  - **What passing proves:** this board's D802 leaks ≤ 4.9 µA at 70 °C. Doubling every 10 °C (EST), it can't reach the unsafe band below about 84 °C.
  - **The unsafe band:** with about 12.9–36 µA on the node, an open wire reads "unplugged". Below 12.9 µA it reads "open", and above ~36 µA "charger in"; both are safe.
  - **Why measure:** D802's datasheet limits leakage only at 25 °C. Repeat the check if D802 is ever replaced.
  - **If it fails:** fit the BAS416 clamp (option (iii) in `Jobs/2026-12-RobotBoard/Reports/2026-12-31-CheckChargerSW.md`, the re-check). A BAS416 (on the BOM; IR ≤ 80 nA at 75 V, Tj 150 °C) goes from CHG_INH_N into a held clamp node, in place of D802. It's a layout change of about three parts, not done now.
- **All jumper and part rework here (JP701, JP702, JP801, Q704, R708): pack disconnected.** Always-on 3V3 is live whenever the pack is in. Mid-rework U702 pin 6 floats, and a stray blob would short a live rail. **Measure with the meter's resistance range:** a bridge reads near 0 Ω. On an assembled board an open pair can read a diode path (for example JP702 through U703's output protection to 3V3); that isn't a bridge.
- **If that bench test fails, the fallback:** cut the two bridged jumpers, fit Q704 and R708, and bridge the Start AND jumper to CHG_OK_BUF. In order, pack disconnected:
  1. Cut JP701's bridge. **Where it is (MainBoardMerge5):** JP701 sits at (135.25, 127.0) rotated 90° (board mm 85.25, 77.0), west of Q704, inside a silk box with two cut ticks across the bridge and "CUT" beside the east tick; its reference "JP701" is just below. Its instruction label ("JP701: CUT + FIT Q704 = HW CHG LOCK") is **19.3 mm east**, at (154.0, 131.5): nothing that size fits nearer. **Cut with the blade moving away from U719**, whose 0.5 mm-pitch pins 7–8 are 0.9 mm from JP701's pads. **CON_DLY runs under JP701 on B.Cu:** a cut on F.Cu doesn't reach it, but don't cut deep. **Check K1_Q3 to K1_Q4 is open before fitting Q704.** A part-cut trace leaves Q704 shorted: the hardware gate then does nothing, and no check can see it (check_netlist sees only the design). Once Q704 is fitted, its body diode and the Q729 leg make this reading ambiguous.
  2. Fit Q704 (the Q703/Q727 part line) and R708 (10M 0603).
  3. On JP702, **cut pads 1–2 first and check they're open.** With 1–2 still bridged, 3V3 is shorted onto U703B's push-pull output, which sinks from the rail whenever CHG_OK_BUF is low, that is, with a charger in.
  4. Bridge JP702 pads 2–3. **Then check 2–3 conducts and 1–2 is still open.** A blob easily wets all three pads. If 1–2 is wetted too, 3V3 is shorted onto U703B's output (CHG_OK_BUF, U703.4), and U702 pin 6 sits on 3V3, so the Start AND is no longer gated by the charger. If 2–3 didn't take, U702 pin 6 (START_CHG_SEL) floats.
  5. **Fallback bench test (the hardware gate itself):** with a charger plugged in, K1 doesn't pull in even with firmware forcing K1_ALLOW high, and a Start is refused. With the charger unplugged, the robot arms. **Plug-in while armed:** arm with the charger unplugged, then plug it in: K1 drops at once (the safety table claims this). The bring-up test above covers only the software lockout.

  The board is then the old design's hardware gate exactly. check_netlist proves the design on every run; only the checks in steps 1, 3 and 4 and the bench test in step 5 prove the rework.
- **The fallback's override** (a false "charger in" in the fallback build). JP801 alone can't override: Q704's gate and U703B read CHG_OK, which is upstream of U801, R803 and JP801. And firmware's CHARGER_PRESENT is U801's inverse of that same CHG_OK, so firmware sees the same false "charger in", whatever caused it (a broken wire, U804 stuck low). **So the fallback's override always needs JP801 too.** Do all of these, in order, pack disconnected:
  1. Remove JP702's 2–3 blob; check pads 2–3 are open.
  2. Bridge JP702 1–2; **check 1–2 conducts and 2–3 is still open** (the same two failures as step 4 above: 3V3 onto U703B's output, or U702 pin 6 floating).
  3. Re-bridge JP701; **check K1_Q3 to K1_Q4 conducts.** A JP701 that didn't take means K1 can't arm: safe, but puzzling.
  4. Bridge JP801 across all three pads; **check 1–2 and 2–3 both conduct** (a partial bridge: see JP801 above).

  Q704 and R708 can stay fitted: JP701 shorts Q704, and R708 only loads CHG_OK with 10M.
- **Bring-up proof, first board only: the K_BUF-stuck latch fix (job 0d, CheckJob0b MUST B3).** It proves Q730,
  R782 and U722.6 are fitted and work; check_netlist proves only the design.
  1. On a current-limited bench supply in place of the pack (ASSUMED: ~29 V, a few hundred mA), lift U717 pin 4
     (K_BUF's driver) and tie K_BUF to 3V3 through 1k. This is the fault: K_BUF stuck high.
  2. **With K1 off** (no Start): TMR_RC = 0 V, PW_RC = 0 V, CON_EN low, and KB_N high (≈ 3V3). A Q730 that's
     shorted or bypassed fails here: KB_N reads low and TMR_RC climbs toward K_BUF.
  3. **Then a Start:** CON_EN rises only after ≥ 0.63 s and only with BUS_RDY high; SW_24V only after PW_END.
  4. Disarm (e-stop), then check step 2 again: both timers back at 0 V within ~1 ms and CON_EN low.
  5. Remove the 1k tie and re-solder U717 pin 4; check K_BUF follows the arm again.
  CON_EN low with K1 off alone doesn't prove the timer path (U722.6 also holds it low); the 0 V timers do.

### Board update needed (for the routing builder; `RobotBoardV1.kicad_pcb` was not edited)

*MainBoardChargerSW (2026-12-31): still needed; the full list with suggested spots read from cff772c's board is in `Reports/2026-12-31-ChargerSW.md`, section 4.*

- **Keep Q704 (SOT-23, at 140.97, 128.00) and R708 (0603, at 149.78, 136.28) as DNP footprints**, with their copper (ChargerFallback). Mark both DNP on the fab and assembly layers.
- **Add:** JP801, `Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm`, top side. Pad 1 CHARGER_PRESENT, pad 2 GND, pad 3 CHG_OVR_N. Silk "CHG OVR: bridge = no charger". **Suggested spot:** beside U504 pins 15–17 (P12–P14, adjacent on the TSSOP-24; U504 at 224.44, 121.14) or by R518 (223.78, 115.03), reachable with an iron. CHARGER_PRESENT already runs to U504 pin 15.
- **Add JP701** (JP_CHG_Q), `Jumper:SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm` (net tie, pads 1–2 bridged in copper), beside Q704: pad 1 K1_Q3 (Q704 drain), pad 2 K1_Q4 (Q704 source). Silk "CUT + FIT Q704 = HW CHG LOCK".
- **Add JP702** (JP_CHG_AND), `Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm` (pads 1–2 bridged in copper), by U702 (125.25, 114.34): pad 1 3V3, pad 2 START_CHG_SEL (U702 pad 6), pad 3 CHG_OK_BUF (U703 pad 4). Silk "3V3 | AND | CHG". Rotate it so pad 2 faces U702 pin 6.
- **Nets:**
  - Unchanged from the old board: K1_Q3, K1_Q4, CHG_OK, CHG_OK_BUF (Q729 pad 3 stays on K1_Q4; U703 pads 3/4 stay on CHG_OK/CHG_OK_BUF).
  - JP701 joins K1_Q3 and K1_Q4. U702 pad 6 moves from CHG_OK_BUF to the new net **START_CHG_SEL** (with JP702 pad 2); JP702 pad 1 on 3V3, pad 3 on CHG_OK_BUF.
  - DRC will see JP701 and JP702 as net ties (their footprints say so); don't add a copper short elsewhere.
  - EXP3_P14 renamed **CHG_OVR_N**: U504 pad 17, R518 pad 1, JP801 pad 3. **R518 pad 2: GND → 3V3.**
  - CHARGER_PRESENT gains JP801 pad 1; GND gains JP801 pad 2.

### Checks (ChargerSoftware + ChargerFallback, at commit 4)

- **check_netlist:** 0 problems; 1,005 parts (53 DNP), 573 nets; 1,466 structural checks; 2,969 pads, 95 on the NC list; 71 fitted parts with an LCSC code still to find; 52 audit rows.
- **How bridged jumpers are read:** from the netlist's footprint. A `SolderJumper-…_Bridged…` footprint ties its pads (KiCad's `net_tie_pad_groups`), so the structural rules run on the **as-built** view with those nets merged (K1_Q4 into K1_Q3, START_CHG_SEL into 3V3). DNP comes from the netlist's `dnp` flag. An open jumper or a fitted DNP part is therefore seen.
- **As-built rules:** no charger net (CHG_INH_RAW … M_CHG, CHG_OVR_N) on any fitted pin of K1's coil chain or the Start logic; nothing fitted on the chain nets shares a part with a charger net; Q704 and R708 DNP and K1_Q4 merged away; K1_Q3 holds only Q727, Q729 and JP701 (plus the DNP Q704); U702 = START_PULSE AND WDT_OK with its third input on 3V3; CHG_OK_BUF reaches only JP702's bridged-away pad; CHG_OK holds only U804, U801, U703B and the DNP Q704/R708; every firmware copy of the charger state is downstream of JP801; CHG_OVR_N has exactly U504 P14, JP801 pad 3 and one pull-up.
- **Fallback rule:** with JP701 cut, Q704 and R708 fitted and JP702 bridged 2–3, every pin of Q703, Q727, Q704, Q729, R708, U702, U703, U804 and U801, and every member of K1_Q2, K1_Q3, K1_Q4, CHG_OK and CHG_OK_BUF, must equal the old design (4082091, read from its netlist), with Q704 on the Q703 part line and R708 10M. It passes.
- **test_pin_rules: 70 of 70 as expected** (69 broken copies + the good one; 49 at 4082091, 61 at commit 2). Commit 4 reworked two cases (CHG_OK_BUF into U702 is now "JP702's outer pads swapped"; the new-K1_Q4 case is now "Q704 fitted as built") and added nine: JP701 open with Q704/R708 fitted; JP701 open alone; JP702 open; JP702 as a Bridged123; Q704's gate on CHARGER_PRESENT; R708 as a pull-up; JP702 pad 3 on CHG_OK; U703B's input tied low; Q704 and Q729 swapped in the stack. Each fails with its expected message; the good netlist passes.
- **Checker fixes (2026-12-31, branch ChargerSoftwareFixes, 7540bc9):** check_netlist now compares every part's **value and footprint** with design.py (fix 12). Four new must-fail cases (43–46): R801 → 0R and D802 → 1N4148W (this build's equivalents of the checker's F801 → 0R and D804 → 1N4148W on the opto build), Q703 on SOT-323, DNP Q704 → 2N7002; each fails with its VALUE or FOOTPRINT message. Full run at 7540bc9: check_netlist 0 problems on 1,005 parts and 573 nets; test_pin_rules **74 of 74** (73 broken copies + the good one).
- **Checker re-check fixes (2026-12-31, branch ChargerSoftwareFixes, the commit after 7540bc9):** check_netlist also compares every part's **DNP state** with design.py, both ways, from the netlist's `dnp` flag and the value's " (DNP)" suffix separately ("DNP <ref>: design …, netlist …"). Two new must-fail cases (74, 75): DNP Q704 shown fitted, and fitted R803 shown DNP. The checker's mutated netlist (D2104 shown fitted, C802 given the dnp flag, R803 given the suffix only), which passed before, now fails with 4 problems, exit 1. test_pin_rules: a partial run can't pass for the gate (see "What's here"). Full run on this commit (netlist exported with kicad-cli; design.py unchanged, so the schematic wasn't regenerated): check_netlist **0 problems** on 1,005 parts and 573 nets, exit 0; test_pin_rules **"rule tests: 76 of 76 as expected"** (75 broken copies + the good one), exit 0. A partial run of cases 43, 44, 74 and 75 printed "PARTIAL RUN, NOT THE GATE" and "partial rule tests: 5 of 5 selected … passed", exit 3; cases 99, 0 and "3,x" were each refused, exit 2. ERC, DRC, the PDF and safety_diagram weren't re-run (no schematic change; the Mac is short of memory).
- **ERC:** 1 error, 0 warnings: the usual U302/U303 tie, unchanged.
- **safety_diagram:** 0 problems (65 wires, 155 designators); the Q_CHG box shows JP701 bridged, Q704 DNP.
- **design_calcs:** runs; K1 pull-in for both builds as above; idle unchanged (R708 DNP).
- **Exports:** `Exports/RobotBoardV1-ChargerSoftware-2026-12-30-{erc.rpt, SafetyChain.svg}` and `.net` are commit 4's. **No schematic PDF:** commit 3's was stale (it lacked JP701, JP702 and the DNP marks on Q704/R708) and was removed (checker fix 2); it isn't regenerated yet because the Mac was lent to another team. Regenerate with `kicad-cli sch export pdf -o Exports/RobotBoardV1-ChargerSoftware-2026-12-30-schematic.pdf RobotBoardV1.kicad_sch`.

### Open (ChargerSoftware)

- **Cases 43 and 44 hard-code R801 and D802**, which the held opto commits (ChargerOpto, a196da0) delete. If those commits are combined with this branch, swap them for F801 → 0R and D804 → 1N4148W, or the suite crashes (KeyError, loud).

## Opto inputs (MainBoardOptoInputs, 2026-12-31, branch MainBoardOptoInputs) — schematic and netlist only, NOT on the board yet

The Owner said yes (through Wags) to opto-isolating five simple external inputs. Design and numbers: `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/2026-12-30-OptoInputReview.md`, with its checker's fixes. Report: `Reports/2026-12-31-OptoInputs.md`. Checked 2026-12-31 (`Jobs/2026-12-RobotBoard/Reports/2026-12-31-CheckOptoInputs.md`, OK with fixes); the fixes are in (MainBoardOptoInputs 2), and the re-check's (OK with fixes, nothing blocking) in MainBoardOptoInputs 3, then the PTC follow-up (F701; F103 and F102 options) in MainBoardOptoInputs 4, and the lead's calls on those (F102, F103, F702, the BUS_RDY tap) in MainBoardOptoInputs 5, and the re-check's fixes on that (MOTOR_BUS_IN's netclass, R772's placement, F1101, the PTC rule by net) in MainBoardOptoInputs 6, and F103 as a one-time fuse (the lead's call on item 72) in MainBoardOptoInputs 7. **The `.kicad_pcb` is unchanged** (the `.kicad_pro` changes one netclass pattern, below): placing and routing the new parts is for the finishing branch (placement brief: `Scripts/opto_placement_brief.py`).

**Every channel:** rail → 330R → BAS416 (reverse guard, 75 V) → LTV-817S-TA1-C LED (C109227, rank C, as U709/U715) → the cable pin; the contact returns to GND; a 100 nF at the cable pin (ESD: the LED loop isn't ESD protection). The output resistor is 10k, so the opto's hot dark current (≤ ~20 µA, EST: the datasheet gives 100 nA max at 25 °C only) moves the output ≤ 0.2 V. LED current 4.5 mA typ, 5.5 mA max, and **3.0 mA at datasheet worst** (BAS416 0.95 V at ~4 mA from Nexperia's table, `Datasheets/Nexperia-BAS416-viaLCSC.pdf` printed p.3, "3 / 10"; LED 1.25 V EST; `design_calcs.py`, `opto_inputs()`). **The rank-C floor governs:** 60 % at 3.0 mA, 85 °C, after aging sinks 1.79 mA against the 0.33 mA a 10k needs (×5). **The board's 10 % rule is met only at typical VF** (0.30 mA at datasheet worst, ×0.91); a shortfall reads the safe state. Pinout from the datasheet p.4: 1 anode, 2 cathode, 3 emitter, 4 collector.

| Channel | Cable pin | LED rail | Output | Dark (no LED current) reads | Parts (new; changed; removed) |
|---|---|---|---|---|---|
| E-stop sense | J701-5 (return 6) | 3V3_PERIPH | U723 common emitter onto ESTOP_SENSE, R714 **10k** pull-up to 3V3_PERIPH (was 100k); C705 stays | HIGH = **pressed** | U723, D726, C742; R713 = the 330R (was 10k series); **D720 removed** |
| Start | **J701-8 (return J701-7 = GND)** | always-on 3V3, only while pressed | U724 emitter follower from 3V3 into START_RAW, R702 **10k** pull-down (was 100k); D725 (REMOTE_START) unchanged | LOW = **no Start** | U724, D727, C743; R701 = the 330R (was 1k) |
| Start sense | J402-1 (J402-2 = GND) | always-on 3V3, only while pressed | U402 emitter follower into START_RAW2, R411 **10k** pull-down (was 100k); R412 stays | LOW = **no wake / no Start** | U402, D404, C406; R410 = the 330R (was 1k) |
| Bumper 1 / 2 | J2102-1 / J2103-1 (pin 2 GND) | MOD_3V3 | U2110 / U2111 common emitter onto N_BUMP1 / N_BUMP2; R2150 / R2152 = the 10k pull-up to MOD_3V3 (was the series R); C2119 / C2120 stay | HIGH = **hit** | U2110, U2111, D2132, D2133, C2125, C2126; R2149 / R2151 = the 330R (was the pull-up); **D2102, D2103 (BAT54S) removed** |

- **Polarity unchanged everywhere:** released = LOW, pressed Start = HIGH, not hit = LOW, as before. Firmware needs no change.
- **BUILDER CHANGE vs the note: the Start pair is 7 = GND, 8 = LED** (the note had 7 = LED, 8 = GND). Pin 6 is GND, so with the LED on pin 7 a 6–7 short would read Start; this way that short is harmless and only a 7–8 short reads Start, as today. Swap two entries in `design.py` (J_STOP) to undo.
- **24 V on the Start cable:** on pin 8 with the button open, the BAS416 blocks it. On pin 7 (GND), or on pin 8 with Start pressed, it's a short to GND, the same as pins 2, 4 and 6. The loop's own 24 V (a J701-1 or -3 wire in the wrong cavity, or a crushed cable) **trips F102, a resettable PTC** (now the 60 V C56705121, below; it resets once the short is gone; it was wrongly called a one-shot fuse before the check). 24 V from any other harness is cleared by that source's own fuse through J701-7 and the board GND. **Accepted, no new part** (the lead, 2026-12-31; item 67). **Layout: tie J701-7 into the GND pour as solidly as pins 2, 4 and 6.**
- **F102 is a 1 A, 60 V PTC with a 50 A fault rating:** **C41414038 LUTE 2512L100/60QR** (MainBoardOptoInputs 5, the lead's call on item 69; after the re-check it was the 1812 C56705121 with only 10 A, and before that the 30 V C960026). Datasheet (`Jobs/2026-12-RobotBoard/Datasheets/LUTE-2512L-viaLCSC.pdf` p.1, p.3): **1.00 A hold, 1.80 A trip** at 25 °C; 60 V; **50 A** max fault current; ≤ 0.5 s at 8 A; 0.070–0.400 Ω. Hold derates to **0.54 A at 70 °C, 0.50 A at 85 °C**. **Load** (design.py, everything on SAFETY_24V, STOP_RET and CHAIN_K): the contactor coil 0.25 A (TO VERIFY, LEV100 sheet unread; ~0.34 A cold at 29.4 V), K1's coil ~28 mA, ~11 mA of senses and gate drives: **~0.38 A worst, ×1.42 at 70 °C, ×1.32 at 85 °C.** **Footprint 1812 → 2512** (Fuse_2512_6332Metric), placed in F102's own spot (brief). A new BOM line. The 24 V traces stay sized for 2 A (`route_width.py`), above the 1.8 A trip. `check_netlist` pins F_SAFETY at ≥ 60 V and ≥ 40 A fault current. The Owner's pages say "1 A, 60 V": still true. **Bring-up check:** the J701-1-to-GND short, stepped up to (item 69): a bare short from the pack could reach ~250 A, past the 50 A rating.
- **F701 (precharge, on PACK_PROT) is now the same 60 V PTC** (follow-up; same F1812 footprint). Its only load is the precharge pulse: ~1.0 A peak at 29.4 V through R_PRE 27R, τ 0.23 s. That peak sits above the part's 0.58 A hold at 70 °C for ~0.13 s, so a hot trip is unlikely but not ruled out by the datasheet (no trip curve; EST). **A trip there is fail-safe:** precharge stops, BUS_RDY never rises, the contactor stays open. On a dead-short bus (1.0 A for the 2.21 s window) it may trip, which spares R_PRE. **Bench:** precharge the full bus at 70 °C ambient with no trip. `check_netlist` finds every fuse with a pin on PACK_PROT, MOTOR_BUS or MOTOR_BUS_IN from the netlist (MainBoardOptoInputs 6; it was a list of four roles) and holds it at ≥ 60 V, F2001 at ≥ 41 V.
- **F103 (MOTOR_BUS) now fails safe** (MainBoardOptoInputs 5, the lead's call on item 70). It sees the pack through the contactor and carries the precharge current. Two changes:
  - **The BUS_RDY tap moved to the J102 side of F103:** R772 (R_RDY_MB_TOP, 1M 0.1 %) pin 1 runs from **MOTOR_BUS_IN** now, not the board-side MOTOR_BUS that precharge feeds through D_PRE2. A tripped F103 now keeps the real bus, and so BUS_RDY, low: the contactor stays open. (It doesn't help an open J102 wire with F103 intact: MOTOR_BUS_IN then follows the board side through F103, as before. The re-check of 7732b9b said an unplugged J102 keeps BUS_RDY low through the 1.06M divider; that holds only with F103 open. With F103 intact the divider sees the board side through its 0.02–0.12 Ω, so BUS_RDY rises as usual and the contactor closes onto the unprecharged bus: item 71's Firmware check catches it.) Before, the board side could charge alone and close the contactor onto an uncharged or shorted bus. **Netlist diff** against MainBoardOptoInputs4: only `R772-1: MOTOR_BUS -> MOTOR_BUS_IN`, plus the three PTC value / footprint / LCSC changes (`Exports/…-MainBoardOptoInputs5-2026-12-31-netlist_diff.txt`). **Timing and threshold hold:** at the 85.4 % crossing ~35–107 mA flows (16–29.4 V pack), so the J102 side reads ≤ 13 mV below the old tap: ~1 ms later, against ~0.5–0.6 s to the crossing; the ratio and hysteresis (R773, R776, R777) are unchanged. **Still on the board-side MOTOR_BUS, unchanged:** D_PRE2 (the precharge feed), TVS_MBUS D103, PTC_DIS F702 and the bleed, U1201 (3V3_MOTOR), C1201, R413 (MOTOR_POWER_SENSE, GPIO35), R740 (U_CMP / U_CMP_HOLD, the contactor-closed test for SW_24V), R1707 and R1710 (sheet 17 senses). None of them can close the contactor. ~~U_CMP needs MOTOR_BUS within ~0.5 V of CHAIN_K, which precharge through two diodes can't reach, so a tripped F103 can't fake "contactor closed" either.~~ **Wrong at worst case (re-check of 7732b9b), corrected:** at the end of a precharge the two diodes carry ~1 mA and drop only ~0.8–1.0 V (EST), while U707's ON threshold at 29.4 V can sit as low as CHAIN_K − 1.02 V, so CMP_ON can read "closed" with the contactor open. **With F103 open that still can't start SW_24V:** its delay starts only when PRE_WIN ends, which also stops precharge; the board side (~0.15 µF on ~107 kΩ of dividers) is below U711's 60.5 % in ~8 ms and at ~2.4 V by the delay's 40 ms minimum (`design_calcs.py`, `bus_taps()`). **It can when the whole bus is precharged and the contactor fails to close** (coil, wiring or contacts open), whichever side R740 taps. That, and whether R740 / R413 should move, is item 71 (analysis only, not netted).
  - ~~The part: C49326266 LUTE 2920L200/60GR (was the 30 V C960026). Datasheet (`LUTE-2920L-viaLCSC.pdf`): 2.00 A hold, 4.00 A trip, 60 V, 40 A, ≤ 4.5 s at 8 A; 1.16 A at 70 °C against the ~1.01 A precharge peak (and 1.01 A for the 2.21 s dead-short window): ×1.14; 0.90 A at 85 °C (×0.89: it may trip there, now safely). Footprint 1812 → 2920 (Fuse_2920_7451Metric), placed in F103's own spot (brief). A new BOM line.~~ *(MainBoardOptoInputs 5–6; replaced in 7, next bullet.)*
  - **The part, since MainBoardOptoInputs 7 (the lead's call on item 72): a one-time fuse, Bel Fuse 0679L2000-01** (2 A fast-acting, 2410 ceramic SMD, 125 V AC/DC; **300 A DC at 125 V, 10 kA DC at 86 V**; `Datasheets/BelFuse-0679L-Series.pdf` p.1–2; research: `Jobs/2026-12-RobotBoard/Research/2026-12-31-F103Fuse.md`). **Why:** a board-side short (D103, C1201, U1201) with the contactor closed is fed by the pack and must be cleared by F103; the PTC's 40 A fault rating wasn't enough. **Load:** the precharge, ~1.01 A for ≤ 2.21 s, is ~51 % of rating (the datasheet's no-blow floor is 100 % for 4 h). **Steady with the contactor closed: ~5.3 mA** (dividers R413, R740, R1707, R1710: 0.28 mA; U1201 LM2936 and 3V3_MOTOR ~5 mA, EST; D103 leakage ~1 µA; the bleed and precharge ~0 then), **0.27 % of ~1.97 A at 70 °C** (EST, derating curve p.3); ~0.11 A even with the LM2936 at its 50 mA rating and a stuck-on bleed (5.7 %). `design_calcs.py`, `f102_hold()`. **A blown F103 needs a replacement** (it doesn't reset); with F103 blown, precharge can't reach the motor bus, so the contactor can't close onto an uncharged bus (it may close onto one still charged, which is harmless); either way SW_24V and the drivers stay off, so nothing moves. **Service with F103 blown:** the board's bleed doesn't reach the motor bus, which can stay charged (under 60 V) for hours, and the weld detection is blind. Meter the bus before touching it, and replace F103 before driving. **Regen** clamped by D103 (board side) also flows through F103, but only with the pack cut off and the wheels driving the bus over ~37 V; a long clamp can blow it (a service event; not quantified). **Regen assumes the 24 V lead-acid pack, with no BMS.** If a lithium pack with a charge-refusing BMS is ever fitted, regen into a full pack can blow F103 through D103, and Firmware must taper regen above about 28.5 V first. **Footprint:** `RobotBoardV1:Fuse_BelFuse_0679L_2410_6125Metric`, from Bel's pad layout (p.4), in F103's own spot (brief); give its pads Bel's 5 mm of 1 oz copper. **Not at LCSC** (no code found for the 2 A part): JLC global sourcing or hand-fit, the Owner's purchase. `check_netlist` holds it at ≥ 60 V and ≥ 1 kA DC breaking capacity (EST: the 86 V rating taken to cover 29.4 V).
- **MOTOR_BUS_IN's netclass (MainBoardOptoInputs 6, the re-check's must-fix):** R772 made MOTOR_BUS_IN a global net (it reaches sheet 7), so its name lost the sheet path, and the `.kicad_pro` Power pattern `/1. Pack input and protection/MOTOR_BUS_IN` stopped matching: 7732b9b's export put it in the Default class, so a board update would have left J102-1 → F103-1 as thin signal copper. **The pattern is now `MOTOR_BUS_IN`** (MOTOR_BUS kept); the new export shows class Power. `build_layout.py` writes these patterns from the netlist's full names, so a re-run there gets it right too. New `check_netlist` rule: every net in `layout_placement.POWER_NETS` must match a Power pattern by its full name and export as Power.
- **F1101 (F_TRK, the tracker feed on PACK_PROT) is now the 60 V 2920 too:** **C49326266 LUTE 2920L200/60GR** (was the 30 V C48985875 1812L300/30GR). Its load is U_TRK_BUCK (LMR36520, 5 V): at its 2 A output limit, 85 % (EST), **0.74 A in at a 16 V pack** (0.40 A at 29.4 V; GSM's ~2 A bursts average far lower). Hold 1.16 A at 70 °C, 0.90 A at 85 °C: **×1.58 / ×1.22**. No 60 V 1812 on file holds it (the best, 1812L100/60GRW, holds 0.58 A at 70 °C). **Footprint 1812 → 2920**, in F1101's own spot (brief). Trip 4.0 A (was ~6 A). The BOM line F103 used in MainBoardOptoInputs 5–6.
- **F702 (PTC_DIS, the bleed fuse) is sized:** **C20608683 LUTE 1812L020/60GR** (was "0.1A 35V (TO SIZE)", no code). Datasheet (`LUTE-1812L020-viaLCSC.pdf` p.2, p.8): 0.20 A hold, 0.40 A trip, 60 V, 40 A, ≤ 0.04 s at 8 A; 0.12 A at 70 °C, 0.10 A at 85 °C. Its load is the bleed, 29.4 V / 470R = 63 mA, continuous with a welded contactor or Q726 open: **×1.9 at 70 °C, ×1.6 at 85 °C**, so a normal or stuck bleed never trips it. If R_DIS or Q_DIS shorts, the bus goes across it and it trips. Same F1812 footprint.
- **REMOTE_START:** **R769 is now 330R** (was 1k; already on the BOM). With R702 at 10k, P4 → R769 → D725 gives ~2.6 V typ and **≥ 2.20 V worst** on START_RAW (3V3 3.2 V, TCA VOH drop 13 mV, BAS416 VF 0.9 V max from its datasheet, ±1.5 % resistors, 1 µA leakage), above U701's VIH 2.0 V, crossed ≤ ~61 ms after P4 rises (C701 +10 %); Firmware holds ≥ 100 ms. With the old 1k it was ~2.06 V and ~95 ms. `check_netlist` reads R769, R702, the RC resistor R703 and C701 from the netlist and, with margin (the re-check), fails below **2.10 V** worst or past **80 ms**: the old 1k now fails both.
- **What each opto doesn't catch, plainly:** **no galvanic separation** (every LED loop runs from our rail and returns to our GND, pack negative). A cable short from the signal pin to an adjacent GND pin (J701-5 to 4 or 6; a bumper pin 1 to 2) reads released / not hit, as today. A collector-emitter short in the opto reads released / not hit, or a stuck Start (U701's edge trigger allows one attempt). **A shorted cable-pin 100 nF** does the same: C742 (J701-5), C2125 or C2126 (bumpers) reads released / not hit; C743 or C406 is a stuck Start or a stuck wake. They sit at a connector, where mating forces crack MLCCs: keep them out of the flex zone, long axis parallel to the board edge. The e-stop loop itself (J701-1/3) is unchanged and still drops K1.
- **Loads:** running, ESTOP ~4.5 mA on 3V3_PERIPH; bumpers ~4.8 mA each on MOD_3V3 (MOD_3V3 now ~16 mA EST against the Nucleo's 450 mA). **Parked:** ESTOP and bumpers 0 (rails off); the Start LEDs draw only while pressed. Dark current of the two Start optos: ~0 typ, ~6 µA hot worst on 3V3 (EST). **A held or stuck Start contact** (or a J701 7–8 short, or a shorted C743 / C406) draws ~4.8 mA per contact parked, ~0.9 mA from the pack (before: ~33 µA): a fault state, accepted. Idle total from the pack: **41.5 µA typ, 53.1–70.4 µA hot** (was 52.7–69.2; `design_calcs.py`). The hot range already topped the 60 µA target.
- **Not touched:** the contactor aux (J702-3/4, DNP), the charger input (J801, U70x, the TLV7031 window, JP701/702/801), the wheel sensors, the e-stop loop.
- **New rules (`check_netlist.py`, `OPTO_IN`):** for each channel, a fitted LTV-817S; the LED's cathode on the cable pin and the contact's return on GND; nothing on the cable pin but the LED, the connector and a 100 nF / ESD part to GND; rail → 330R → BAS416 → LED anode on the stated rail; a common-emitter or emitter-follower output; **the fail-safe direction (dark reads the safe state)**; one 10k output pull. The Start-path and bumper rules follow the new topology. The REMOTE_START worst case (R769, R702, R703, C701 from the netlist) must reach 2.10 V and cross VIH within 80 ms. Every fuse with a pin on PACK_PROT, MOTOR_BUS or MOTOR_BUS_IN, found from the netlist (today F102, F103, F701, F702, F1101, F1501, F2001), must be rated ≥ 60 V, except F2001 (F_SENS, the sensor feed, not the safety chain) at ≥ 41 V, above the SMCJ33A's 40.6 V VBR max; F_SAFETY also ≥ 40 A fault current (`PTC_RATING`, by LCSC code, from a datasheet on file; an unknown code fails). Fault current isn't pinned for the others: F1501 (F_MOD) is 10 A. Every Power net must match a Power netclass pattern and export as Power. The BUS_RDY tap must come from MOTOR_BUS_IN, with nothing from the board-side MOTOR_BUS reaching RDY_MB. F_MBUS (F103, a one-time fuse since MainBoardOptoInputs 7) must also break ≥ 1 kA DC (`FUSE_BREAK`; a PTC has no such figure and fails). **test_pin_rules:** 26 new cases (each channel's pull flipped, plus the ESTOP LED on always-on 3V3, the Start BAS416 bypassed, the Start-sense pull-down back at 100k, bumper 1's 100 nF removed, bumper 2's pull-up on the cable pin, R769 at 4.7k, R769 back at 1k, C701 at 4.7 µF, F102 back on the 30 V part, F102 on a code with no rating, F701 back on the 30 V part, F102 back on the 10 A 1812 part, F103 back on the 30 V part, F702 with no code, and the BUS_RDY tap back on the board-side MOTOR_BUS), and 5 more in MainBoardOptoInputs 6 (F1101 back on the 30 V part, F2001 on a 30 V part, a fuse on no list moved onto PACK_PROT, MOTOR_BUS_IN with a sheet-local name, MOTOR_BUS_IN exported as Default), and 1 in MainBoardOptoInputs 7 (F103 back on the PTC: no breaking capacity), all failing as they must.
- **Checks (MainBoardOptoInputs 7, F103 as a one-time fuse):** check_netlist 0 problems (1,014 parts, 582 nets; the PTC rule finds 7 fuses); test_pin_rules 75 of 75; netlist diff against MainBoardOptoInputs6: F103's value, footprint and LCSC only. **MainBoardOptoInputs 6:** test_pin_rules 74 of 74; ERC 1 (the U302/U303 tie); safety_diagram 0 problems; netlist diff against MainBoardOptoInputs5: F1101's value, footprint and LCSC only (the diff compares parts and pins; MOTOR_BUS_IN's class shows as Power in the export). `.kicad_pcb` unchanged; `.kicad_pro` one pattern. Logs: `Exports/RobotBoardV1-MainBoardOptoInputs7-2026-12-31-*` (9a56599: `…-MainBoardOptoInputs6-…`; 7732b9b: `…-MainBoardOptoInputs5-…`; 631ff5a: `…-MainBoardOptoInputs4-…`; 05ffdb9: `…-MainBoardOptoInputs3-…`; a0b9da1: `…-MainBoardOptoInputs2-…`; the first pass, 01c8447: `…-MainBoardOptoInputs-2026-12-31-*`).
- **Board parity:** until the finishing branch updates the board, DRC's schematic parity will list the 15 new parts as missing, D720/D2102/D2103 as extra, and the changed values and nets above.

## Routing fixes 2 (MainBoardRouteSmall 19–23, 2026-12-30/31, branch MainBoardRouteSmall) — NOT FINISHED, not checked yet

The checker's fixes on 4082091 (19–22), then on 377dc68 (23). Full report: `Reports/2026-12-31-MainBoardRoutingSmall3.md`; section 10 covers 23.

- **MainBoardRouteSmall 23 (hand steps only, `Scripts/hand/run_fixes3.sh`):**
  - WIDTH: a unit's width is now its narrowest member with copper of its own, and different widths merge only when one's copper is inside the other's. That found BRAKE_PWR's three 1.00 mm trunk joints at J902–J904, now 1.90–2.00 mm.
  - Copper under a same-net pour is judged at the pour's narrowest cross-section. The one accepted neck, 3V3 at U202 pin 7 (0.33 mm for 0.36 mm), is listed in `POUR_NECK_OK`.
  - The pump driver moved again: the gate resistors lie in one row 0.5 mm below Q1001, U1001 and its caps moved right, and D1001 went below C1001. DRC has no courtyard errors.
  - Unrouted length (straight line): 8,569 mm (81924ee: 9,152; the six-layer trial: 3,456).
  - test_route_rules 35 of 35. Logs: `Exports/RobotBoardV1-MainBoardRouteSmall4-2026-12-31-*`.

- **Check holes closed:** SW pin current, necks judged by the touched pad (none on a trunk), overlapping copies and loops, via-only cuts over the whole net, a wider FLOOR, and VIP on every cell. Each has a test_route_rules case (27–32) that fails on 81924ee's copper. New checks: JOINED (nets joined on 03c9070 must stay joined; `Scripts/joined_base.txt`) and PUMPG.
- **Moved:** the pump gate driver (U1001, C1001, C1002, D1001, R1001, R1002) next to Q1001. L1101, R1101, R1102 and C1104 moved so TRK_SW is short and on one layer. The "3V3: J1 SHORTED" silk moved to (200.75, 112.75).
- **Router:** WSn_FB and BRAKEn_G route before GND. Switch nodes stay on one layer with no vias. `--fixw` runs fix_widths on the listed nets; fix_widths puts copper back if its re-route fails. Hand tools are in `Scripts/hand/` (localrip.sh, rip.py `--thin`, sw_pour.py `--box`), and every step is in `Scripts/hand/run_fixes2.sh`.
- **Where it stands:**
  - 169 stuck islands on 113 nets (was 210 on 131), plus the 61 socket stubs. DRC: 230 unconnected (was 271).
  - Open power and safety nets: NUC_VIN's anchor, PUMP_ON (now ~110 mm), SW_DRV2, TRIP_CLR_N, HOLD_IN, NF_OK, BRAKE1–4_SNS, SAFE_SCL, SAFE_SDA and others (the report's section 6).
- **Checks:**
  - check_routing passes R2, R3, R4/R4I, R5, WSn_PWR, ONE, WIDTH 0, FLOOR, CLASS, VIP and PUMPG. It fails ISLANDS 169, PADLESS 4, FANOUT 4 and JOINED 28.
  - DRC: 0 clearance, 0 shorts, 0 parity, 0 track_dangling. **2 courtyards_overlap errors:** R1001/R1002 against Q1001's SON courtyard (0.105 mm, the DRU wants 0.50), open.
  - (At cff772c, before the charger merge.) test_route_rules 32 of 32, test_r5 12 of 12, check_netlist 0, test_pin_rules 49 of 49, ERC 1 (the U302/U303 tie), check_placement PASS, canary PASS.
- **Exports:** `Exports/RobotBoardV1-MainBoardRouteSmall3-2026-12-31-{check_routing.txt, drc.rpt, erc.rpt, stuck.txt, stuck.tsv, stats.txt}` and `.net`.

## Routing fixes (MainBoardRouteSmall 11–17, 2026-12-30, branch MainBoardRouteSmall) — NOT FINISHED, copper superseded by fixes 2 above

**Routing is not finished. Not for fab.** Re-routed from 089ce85's placement after the checker's review of 03c9070 (`Jobs/2026-12-RobotBoard/Reports/2026-12-30-CheckRouteSmall.md`). Full report: `Reports/2026-12-30-MainBoardRoutingSmall2.md`, also in `Jobs/2026-12-RobotBoard/Reports/`, with the copper drawing next to it.

- **Widths:** WIDTH finds 0 tracks and 0 via groups below their current on all 71 nets with a floor.
- **Vias:** 0 vias in or touching an SMD pad. 03c9070 had 844 in and 207 touching. The 60 thermal-pad vias are allowed.
- **The cost:** 210 stuck islands on 131 nets (03c9070: 180 on 117) and 271 unconnected (241).
- **Nets with a floor still open:** GATE_12V (5 islands, 130 mm from its source), USB_VBUS (J301.A9/B4 and U301.5), 3V3_PERIPH (U1605.3), PERIPH_EN (U501.4), and NUC_VIN's J1503.15 anchor.
- **Width rule** (`route_width.py`, IPC-2221, 1 oz, 20 °C rise):
  - **Classes:** every switch node, fused feed and rail has a floor. CON2_HI, CON2_LO and CON2_CL are sized as if fitted. R5's guarded nets keep 0.2 mm and 0.6/0.3 vias; K_BUF is tested as guarded before high-Z.
  - **The cut:** each track segment is cut out of the net's copper overlap graph, so T-joins and overlapping corners count as joined. It's sized by the worst side.
  - **Vias:** each layer change's vias, rated together, must carry the cut's current (EST: 0.45/0.2 1.0 A, 0.6/0.3 1.5 A, 0.8/0.4 2.0 A, 1.2/0.6 3.0 A).
- **PACK_PROT** (lead with the checker, on Wags's word, 2026-12-30): the basis is real load plus one fault, about 4.3 A EST, in place of the fuse sum (it feeds F102, F1101, F1501 and F2001). Floor 1.0 mm, wider where there's room. Every layer change has vias rated together for at least 4.3 A.
  - **On this board:** 1.0 mm narrowest outside two 0.4 mm necks at U201's 0.5 mm pins, and 2.0 mm for 319 mm of it. Five layer changes, each two 1.2/0.6 vias (6.0 A EST).
- **Router:**
  - Each join is sized by the whole net, both ways round, as WIDTH cuts it.
  - Up to 3 A a join changes layer on a via rated for its current (1.2/0.6 for 1.5–3 A). Over 3 A it stays on one layer, except PACK_PROT, which gets paired 1.2/0.6 vias.
  - No via touches an SMD pad of its own net.
  - fix_widths widens or re-routes any floored net's copper that WIDTH finds short.
- **New checks:** FLOOR (every net on an inductor, a fuse, a regulator power pin, a rated FET or a rated diode has a floor: 63, 0 missing). CLASS (83 nets with current, switch nodes, fused feeds, rails and guarded nets; none on sig or high-Z). VIP (vias in or touching an SMD pad). All three run in check_routing.
- **Checks on this board:** check_routing passes R2, R3, R4 and R4I (all four), R5, ONE, WSn_PWR, WIDTH, FLOOR, CLASS and VIP. It fails ISLANDS 210, PADLESS 4 and FANOUT 4 (the NUC_VIN, N_SPI3_MISO, N_UARTA_RX and N_UARTB_RX anchors).
  - DRC (refilled, parity): 0 parity, 0 clearance, 271 unconnected, 18 fan-out anchor vias dangling (by design), 19 footprint mismatches (deliberate).
  - test_route_rules 26 of 26, test_r5 12 of 12, check_netlist 0, test_pin_rules 49 of 49, ERC 1 (the U302/U303 tie), check_placement PASS, canary PASS.
- **Exports:** `Exports/RobotBoardV1-MainBoardRouteSmall2-2026-12-30-{route.log, check_routing.txt, drc.rpt, erc.rpt, stuck.txt, stuck.tsv, stats.txt}` and `.net`.

## Routing (MainBoardRouteSmall, 2026-12-30, branch MainBoardRouteSmall) — NOT FINISHED, copper superseded by the routing fixes above

*Kept for history. Two lines below were not true on 03c9070: "signal nets only" (switch nodes, fused feeds, several rails and K_BUF went to 0.15 mm), and the PACK_PROT basis (4.11 A came from a graph bug; it's 4.3 A now). See the Corrections section at the end of `Reports/2026-12-30-MainBoardRoutingSmall.md`.*


**Routing is not finished. Not for fab.** 180 stuck islands on 117 nets that the router couldn't join (counted the corrected way: pad-less anchor vias included), plus the 61 Zio socket stubs that wait on purpose; DRC lists 241 unconnected items. d18acdb (MainBoardRoute) had 247 on 169, 308 unconnected. Every power and supply net with a current floor is joined; R5's guarded nets and WSn_PWR are one island each. Stopped here as the brief says: Freerouting not started. Full report: `Reports/2026-12-30-MainBoardRoutingSmall.md` (also in `Jobs/2026-12-RobotBoard/Reports/`), copper drawing next to it.

- **Geometry** (`--small`, Wags's call): signal nets 0.15 mm tracks and 0.45/0.2 mm vias; R5's guarded nets stay 0.2 mm with 0.6/0.3 vias; power and supply nets never below their `route_width.py` floor (IPC-2221, 1 oz, 20 °C rise; a 1 mm neck allowed at fine-pitch pads). Clearances unchanged.
- **Checks:** check_routing R2 0, R3 0, R4 and R4I pass (all four), R5 0, WSn_PWR 0, ONE 0; **fails:** ISLANDS 180, PADLESS 2 and FANOUT 2 (the N_I2C2_SDA and N_UARTB_RX anchor vias, not joined), **WIDTH: PACK_PROT, 14 segments at 1.0 mm where 1.39 mm is needed (4.11 A EST cut)**. DRC: 0 clearance, 0 starved thermals, 0 hole-to-hole, 0 parity; 241 unconnected, 19 fan-out anchor vias dangling (by design), 19 footprint mismatches (deliberate). ERC 1 (the U302/U303 tie); check_netlist 0; test_pin_rules 47 of 47 (49 of 49 after the display-pin fixes on top); test_r5 12 of 12; test_route_rules 12 of 12; canary PASS. Placement as 089ce85.
- **Steps:** `route_board.py --passes=1 --small`, `route_repair.py` (a same-net via pair too close hole to hole), `route_widen.py 3V3_BUCK,BRAKE_PWR,TRK_VIN`, an `--only` re-route of the cut and stuck supply nets, and `route_repair.py` again on a `--severity-all` DRC (a dangling via and a track stub). Exact commands in the report.
- **Exports:** `Exports/RobotBoardV1-MainBoardRouteSmall-2026-12-30-{route.log, check_routing.txt, drc.rpt, stuck.txt, stuck.tsv, stats.txt}`.

## Routing (MainBoardRoute, 2026-12-28/29, branch MainBoardRoute) — NOT FINISHED, superseded by MainBoardRouteSmall

**Routing is not finished. Not for fab.** DRC lists 308 unconnected items: 230 stuck islands on 153 nets that the router couldn't join, plus the 61 Zio socket stubs that wait on purpose. The rest of the board's 2,216 connections are routed, including all of R5's guarded nets and WSn_PWR. Full report: `Jobs/2026-12-RobotBoard/Reports/2026-12-28-MainBoardRouting.md`, copper drawing next to it.

- **Order** (`group()` in `route_board.py`; the lead's order, with three changes the full routes forced):
  1. WSn_PWR (F.Cu only, no vias): first of all. Routed later, 2–3 of the 4 failed.
  2. R5's short guarded nets (WDT_AC, WDT_B, HEARTBEAT_SEL, NRST_PULL, K1_ALLOW, M_HB, M_K1_ALLOW, M_NRST), then K1A_H7, then H7_HB, H7_NRST and K_BUF; one retry on a fresh model. Routed after the power tracks or the plane vias, K1A_H7, H7_HB and H7_NRST failed even on the retry.
  3. Power (Power-class tracks), then the plane vias and supplies, then the safety sheets, analog, and the rest.
- **Socket fan-out zones** (the lead, for Wags): each Zio socket's body (pad rows ± 1.27 mm, ASSUMED) plus `FANOUT_MARGIN` 1.2 mm is a keep-out for every net's tracks and vias. The short stubs from J1502–J1505's pads aren't routed. Each socket net ends at its series 330R's pad (≤ 1.0 mm outside the zone) or at a via: 17 anchor vias placed 0.4–2.5 mm outside, and one routed via (N_I2C2_SDA). 43 pads, 18 vias; each end point is checked against its own socket's zone and within 5 mm of the pad (`FANOUT_NEAR`). `check_routing.py` (FANOUT) proves the zones are clear and lists the 61 deferred stubs with their end points. 1.2 mm, not 3–4 mm: the 330Rs' socket-side pads are 1.34–1.6 mm from the bodies, and the placement is final; 1.2 mm still covers a 1 mm socket move.
- **New in the router:** split-via ring closed to the net's own vias too, and a retry when one path puts two split-net vias closer than 1.95 mm (R2); Power-class tracks keep 1 mm from high-Z copper, with the check's per-part exemption (R3); grid margin 0.03 mm; a pin-row cost (`PIN_COST`); `--first=<file>` and `--ripup=N` retry options (neither helped; report section 5); `--small` (an experiment option, off); overlapping R3 bands keep only the shared exemptions.
- **New scripts:** `route_stats.py` (layer use, vias, guarded lengths), `route_stuck.py` (what's left, by group and sheet, with a TSV), `route_repair.py` (deletes each segment DRC names in a clearance violation, for an `--only` re-route; used once, on U0TXD).
- **Checks** (board at 27e0d92): check_routing R2 0, R3 0, R4 pass, R5 0, WSn_PWR 0, FANOUT 0 (61 deferred). DRC: 308 unconnected, 0 clearance, 0 parity, 3 starved thermal reliefs (PUMP_LO at J1001.2; In1 GND at J2104.12 and .15; open), 17 anchor vias dangling (by design), 19 footprint mismatches (deliberate). ERC 1 (unchanged); check_netlist 0; test_pin_rules 38 of 38; test_r5 12 of 12 (on the placed board); canary PASS.
- **Layers and vias:** F.Cu 9,333 mm, B.Cu 6,770 mm of track; 2,133 vias (2,073 added). Guarded nets: K_BUF 424 mm (tree 402, 10 vias, allowed), H7_NRST 247 (220), H7_HB 222 (185), K1A_H7 164 (141); the short ones at or under their trees.
- **What would finish it:** report section 8 (smaller signal geometry, hand-finishing, another router, more layers).

## Placement (MainBoardPlacement + fix pass, 2026-12-28, branch MainBoardPlacement)

Every part placed on the 300 × 160 mm board, with the NUCLEO-H755ZI-Q on four Zio sockets. **No routing.** Full report: `Jobs/2026-12-RobotBoard/Reports/2026-12-28-MainBoardPlacement.md` (with the fix pass), drawing next to it. Coordinates below are board mm (KiCad = board + 50).

- **The Nucleo:** H1503 at board (290.75, 105.6), turned 180°, top-up, not mirrored. Outline x 223.95–294.05, y 3.89–137.39. **Fix pass:** its footprint is now `RobotBoardV1:NucleoH755ZIQ_Holes_M2.5` (`make_nucleo_holes.py`): the five holes and the outline only, no morpho pads, in the stock footprint's frame (same pose, same Zio table). **Fix pass 2:** it's board-only, like the MH holes and fiducials: `build_layout.py` adds it, and it has no symbol (1,001 schematic parts), so DRC's parity check is clean.
- **Standoffs: 5 × M2.5** (the lead). Holes 2.9 mm NPTH (ISO 273 medium clearance). **Round M2.5 spacers, OD 4.0 mm** (fix pass 2; ASSUMED). The stack height stays EST until the Owner measures the real Nucleo. Room for a 4.0 mm spacer to the nearest socket body (pad rows ± 1.27 mm; `check_placement.py`): **CN7 hole 0.246 mm**, CN9 hole 0.540 mm, CN10 hole 0.550 mm; the other two 9.5–10.7 mm. Check CN7 with the real Nucleo and a real 4.0 mm spacer.
- **Assembly: fit the main-board screws (MH1–MH6) before plugging in the Nucleo.** MH5's head (296, 4) is under a corner of the Nucleo. Also on F.Fab.
- **Never fit the Nucleo's morpho headers (CN11/CN12).** Their pins would land on the parts under the Nucleo. Also on F.Fab.
- **Rework:** the interface block under the Nucleo can't be probed with the Nucleo fitted: unplug it first. The 0603s next to the socket bodies need a fine iron, not hot air (the sockets' plastic is beside them).
- **Zio sockets (J1502 CN7, J1503 CN8, J1504 CN9, J1505 CN10):** new project footprints `NucleoZio_Socket_2xNN_P2.54mm`, made by `make_zio_sockets.py`. KiCad's stock PinSocket puts pad 2 on the other side from where Zio pin 2 is; no rotation fixes that. So the footprint is the PinSocket mirrored in x, placed at 180°. `check_placement.py` checks all 100 pads against the Zio table (`Research/2026-12-28-ZioPositionsFromUM2408.md`) and 10 hand-computed points, to 0.001 mm. The build fails on a miss.
- **Under the Nucleo (fix pass):** 93 parts plus MH5's screw head, parts ≤ 1.25 mm only: 0402–0805 R/C (a 10 µF 0805 is 1.25 mm), SOD-323/523, the 3-pad links, TSSOP and 3-pin SOT-23 (`LOW_UNDER_NUCLEO`). The study's own limit is 4.5 mm (sockets 8.5 mm, ~5.5 mm clear: ASSUMED). Plus MH5's screw head (EST 3 mm) at the corner. Kept clear: the ST-LINK plug corridor (x 235–251, y 137.39–160), the RJ45 overhang (x 242.5–256.7, y 0–3.89) and 3.6 mm round each standoff hole.
- **The module interface block (fix pass):** U1501, U1502, U1504 and U1505 (the '125 buffers), their decouplers, their input pull-downs R1523–R1529, R1549 and R1550 sit in the strip between the socket columns (x 239–279). Every series resistor on a module line (the 330Rs, R1506, R1511, R1567, R1568) is within 3.3 mm of its socket pin. The long run is now on the buffers' input side. Q1503 (NRST pull) stays by U504, which drives its gate. The watchdog's AC coupling (C601, R603, R609, R602) moved to R604 at U601, so the high-impedance WDT_AC node is 4 mm, not 70 mm. Lengths: the report's "Long MCU nets".
- **Links at their source:** R1544, R1545, R1548 and R1551 at the ESP32's pins; R2019 and R2028 at U2004 and U2006; R1552, R1555–R1557, R2010 and R2037 stay where they were (each within 3.2 mm of its source). C1816/C1817 (the AT_LIMIT RC caps) sit at their 10k.
- **The new column (x 200–223.5):**
  - J2104 expansion and J2105 display box headers;
  - U2103 CAN with D2101 and the J2101 terminator jumper (top edge);
  - U2101 NUC_VIN buck and U2102 5V_AUX buck, each with its inductor;
  - U2104 expansion buffer, the expansion clamps and the PTCs;
  - J2106 relay connector (bottom edge).

  U2105 and U2108 (expansion buffers, TSSOP) now sit under the Nucleo by the sockets; U2109 (SC-70) below it.
- **Bumpers (fix pass, option a):** J2102 and J2103 on the bottom edge right of the ST-LINK corridor, at x 260 and 273. Each 10k (pull-up and series), BAT54S clamp and 100 nF is within 5 mm of its connector. BUMPn_IN is 9 mm (was ~213 mm); N_BUMPn runs 65–100 mm to the socket, behind the 10k and the clamp.
- **Other moves:**
  - J2002–J2004 are vertical Micro-Fit. Their pad rows moved 1.965 mm in x, to x 192.1, so the latch side clears. D2003, D2004 and R2034 moved with them (fix pass), so the 8 mm connector limit holds; D2013 keeps its 20 mm exception.
  - U802–U804 (the charger window) went into the old J1501 area, by R801, C801 and D802.
  - New corner holes are at (296, 4) and (296, 156). Fiducials: (3, 65.5), (182, 30), (3, 120) and, fix pass, FID4 at (297, 80) right of the Nucleo.
  - Gone: J1501, H1501, H1502, U1503, C1505, R1512, R517, and the burned A halves of the 3-pad links.
- **3-pad links for JLC:** the footprint origin is the fitted 0603's centre, between pads 2 and 3. Pad 1 has no paste. In JLC's placement preview, check that each of the 11 parts lands on pads 2–3 and leaves pad 1 bare. The "B" label moves above or below the part where it would sit on a pad (fix pass: R1541).
- **HAND-FIT, not in JLC's assembly:** J1502–J1505 (Zio sockets), F101 and F1001 (ATO holders), F703. The future BOM/CPL exporter must drop them. **F103** (Bel 0679L2000-01, MainBoardOptoInputs 7) isn't at LCSC either: JLC global sourcing, or hand-fit if that fails (the Owner's purchase). **The exporter must treat an LCSC field starting "NOT AT LCSC" exactly like "HAND-FIT": never as a part code** (none exists yet; this is its spec).
- **In2 (fix pass):** no-fill rule areas over each Zio socket's pins and over J2104, J2105 and J1902's pins, so no 3V3 slivers form between pin rows. That cleared 20 of the 22 `isolated_copper` items: they were slivers between those headers' pins, not "islands waiting for tracks". The 2 left are whole planes with no via yet: In2 3V3 has no through-hole pad at all, and the In2 3V3_PERIPH drive-side plane has none in its area; routing adds their vias.
- **Routing rule R5 (mandatory, the lead; coded in `route_board.py`, checked by `check_routing.py` through `r5_rule.py`):**
  - **Guarded:** H7_HB, WDT_AC, M_NRST/NRST_PULL, K1A_H7 and (fix pass 2) K_BUF, and the nets on the other side of their series parts (M_HB, HEARTBEAT_SEL, WDT_B, H7_NRST, M_K1_ALLOW, K1_ALLOW). They run on F.Cu only (the layer next to In1 GND), with no vias, right after the supplies (K1A_H7 first: H7_HB runs east-west across its way). **Except K_BUF** (`GUARDED_2L`): on F.Cu alone, with no vias, it left 3 of its 19 pads unjoined in the scratch route, so it keeps the band on both layers, vias included, but may use B.Cu and vias. Its B.Cu runs reference In2, the 3V3 plane, which is split; R2 keeps them off the split and voids (fix pass 3), and the band guards them.
  - **Aggressors:** PWM and PWM-readback lines; buck switch nodes (BUCK_SW, TRK_SW, NVB_SW, AUX_SW) and boot nodes (BUCK/TRK/NVB/AUX_BOOT); the pump's switch node PUMP_LO and gates PUMP_G/GH/GL; wheel pulses (WSn, WSn_SIG/_F/_E/_B, M_WSn); encoder pulses (N_ENCn_A/B, ENCnx_B, EXP_ENCn_x); SPI and I²C clocks; ESP4 (the mode-B MISO stub at R602). Their pads, tracks, vias and pours (PUMP_LO) all count.
  - A hard band keeps the two 0.65 mm edge to edge (0.15 mm clearance + 0.5 mm), both ways. It is waived only within 0.4 mm of a net's own pads' outline (fix pass 3; was half the pad's bounding box + 0.4 mm from its centre), where the pin pitch sets the gap, and the check waives only the points that are there (fix pass 2; before, one end at a pad waived a whole segment). Fix pass 3: the check also measures each guarded pad against aggressor tracks (with the aggressor's own-pad waiver), vias and pours.
  - Feasibility on the full board is **not proven yet**: the scratch tests route the guarded nets and the main aggressors only. A full scratch route comes at the routing stage.
- **R2 (fix pass 2):** the router now treats In2's antipads as voids, as the check (which reads the fill) does:
  - round every through-hole pad and NPTH hole, and every via already on the board (pad or via radius + In2's 0.5 mm clearance), at the start;
  - round each new via as it's committed;
  - and no via of another net may sit where its antipad would come within SPLIT_GUARD of a split net's B.Cu track already routed.
  - fix pass 3: a split net's via also keeps a 0.30 mm In2 web round its own antipad (`IN2_SLIVER`; In2's zone minimum width is 0.25 mm), so two antipads can't merge into one void;
  - `check_routing.py` waives only the void that is **the track's own via's** antipad, where it changes layer (fix pass 3: at each sample point, every offset that finds no In2 copper must be inside that antipad, and the copper the others find must be one net).
  - K_BUF (`GUARDED_2L`) is in R2's split set too (fix pass 3).
- **Checks (fix pass 2):**
  - `check_placement.py`: PASS. 1,001 design parts + H1503 placed, 0 courtyard overlaps, 93 parts under the Nucleo (tallest 1.25 mm) plus MH5. No WARN (CN7's 4.0 mm spacer clears by 0.246 mm).
  - DRC (`--refill-zones --severity-all --schematic-parity`): 499 unconnected (no tracks yet), 2 isolated_copper (In2 3V3 and 3V3_PERIPH planes with no via yet), 19 lib_footprint_mismatch (footprints the build edits on purpose), 0 parity. Reasons in the report, section 7.
  - ERC: 1 (the usual U302/U303 tie). check_netlist: 0 problems (1,001 parts). test_pin_rules: 38 of 38. test_r5: 8 of 8 (fix pass 3).
  - Two builds gave byte-identical boards.

## MainBoardNucleo schematic pass (2026-12-26, branch MainBoardNucleo) — checked 2026-12-26: OK with fixes; fix pass and fix 2 below

The H7 is now a **NUCLEO-H755ZI-Q plugged straight onto the main board** on four Zio sockets. The carrier board is retired. This is a schematic pass: on the PCB, only the outline and the Nucleo footprint changed. Built in mode B. Mode A stays as unfitted 0 Ω links (Owner decision).

Sources: `Jobs/2026-12-RobotBoard/Research/2026-12-26-NucleoPinMap-V2.md` (V2, the V2.1 addendum, and Firmware's agreement: TIM17 BKE = 1, touch INT stays on PF11); ST UM2408 Rev 6 Table 17 p.38–41 (Zio pins), Table 5 p.19 (VIN 7–11 V, 450 mA); the retired carrier's picks (`RobotBoardNucleoCarrier` commit adde8a9, `NucleoCarrier/README.md`); the placement study and its check (Nucleo at x 274–344, turned 180°, holes at 344 − X). Microchip MCP2562FD DS20005284A p.1–5 and onsemi NUP2105L Rev. 13 p.1 were downloaded today (`Datasheets/Downloads.tsv`).

### Fix 2 (2026-12-26, after the re-check's "OK with fixes")

Review: `Jobs/2026-12-RobotBoard/Reviews/2026-12-26-MainBoardNucleoFix-Check.md`. One commit on top of 5470d30; no history rewritten. No placement or routing.

| Item | What changed |
|---|---|
| **Must-fix 1: 3-pad footprint DRC** | Silk text now 1.0 mm / 0.15 mm stroke (Reference, "A", "B"). "A" moved to x −3.0 and "B" to +1.75 (from the B origin), so both clear pads 1 and 3 by ≥ 0.15 mm. Courtyard 0.25 mm around the pads: x −2.475…+1.225, y ±0.725. **Scratch DRC** (two instances of each variant, the project's `.kicad_pro` and `.kicad_dru`, `kicad-cli pcb drc --severity-all`, outside the repo): **0 violations, 0 footprint errors.** |
| **Must-fix 2: LCSC codes** | The 11 three-pad parts take their 0603 code again: 0R C21189, 4.7k C23162, 100k C25803 (the `PASSIVE` lookup now maps the ModeLink3 symbol to the 0603 resistor line). **New check:** any fitted part with an "unknown" LCSC code fails `check_netlist` unless its value + footprint is on `design.LCSC_TO_FIND` (26 lines today: TBD FETs, PTCs to size, generic headers and jumpers, the 5 W resistors, and the like). Mutation test 35. |
| **S1: paste and origin** | Two footprints with the same copper: `ModeLink_3Pad_0603_FitB` (paste on pads 2–3, origin at the B position) and `_FitA` (paste on pads 1–2, origin at A). `LINK3` picks by `BUILD_MODE`, and a check rule fails the other mode's variant (mutation test 34). The old `ModeLink_3Pad_0603` is gone. Still: check JLC's DFM/placement preview for these parts before ordering. |
| **S2: EXP_3V3 PTC** | **Dropped F2102** (designator burned). The AP2112K-3.3's own short-circuit limit protects the rail: **ISHORT 50 mA at VOUT = 0 V, typical only (no min/max given)**, `Datasheets/Diodes-AP2112.pdf` p.8 (AP2112-3.3 table) and p.1 ("Foldback Short Current Protection: 50mA"); thermal shutdown +160 °C, p.8. A dead short costs 5 V × 50 mA = 0.25 W (~46 K rise at 184 K/W). An overload below a dead short runs up to the LDO's limit (600 mA min rating) until thermal shutdown. Budget stays 100 mA. U_EXP_LDO's output is now EXP_3V3 itself (the EXP_LDO net is gone, and the PWR_FLAG on EXP_3V3 with it). The check rule and test 33 follow. |
| **S3: ESD part spec** | Value "TVS bidir 5V-class SOD-523 (TO PICK)"; note: **VRWM ≥ 5 V** (the inputs are 5 V-tolerant and a 5 V device may drive them), **capacitance ≲ 5 pF** for SPI and I²C. Still DNP until picked. |
| **K1 pull-in margin** | **Q704 (Q_CHG) and Q729 (Q_K1_ALLOW) are now on the Q703/Q727 line** ("N-FET 60V SOT-23, Rds(on) spec'd at Vgs 2.5V (TBD)", G-S-D). Not the AO3400A (30 V: an open FET in this chain sees ~30 V before transients). The BSS138 line leaves the board (one fewer part type; its pin-audit row is gone). New pull-in table below (open item 23). |
| **Nits** | N1: K1 text (below and open item 23). N2: the build mode is now its own **Fit** field ("B (pads 2–3)"), shown under the role; the Value is plain "0R" again, so the BOM comment is clean. N3: the sheet-15 note lists all 11 three-pads. N4: sheet-21 back-feed line widened (open item 11). N5: open item 8. N6: comment on the `check_netlist` EXP_3V3/MOD_3V3 rule. N7: the complete mode-A swap is in the mode-A section. |

**K1 pull-in (re-check section 2, N1).** Pack needed = G5V-2 must-operate at the coil's temperature (75 % = 18 V at 23 °C, `Datasheets/Omron-G5V-2.pdf` p.2, scaled by copper's 0.39 %/K) + ~0.3 V of stop-loop path (EST) + the four coil-chain FETs. The four FETs, all on the 60 V logic-level line now, assumed ≤ 3 Ω at VGS 2.5 V (EST, the line is TBD): 0.08 V typ, 0.24 V worst, 0.36 V hot worst. About 0.05 V if the part picked meets ≤ 0.5 Ω. From `design_calcs.py`:

| Coil temperature | Spec-limit relay, now | Typical relay, now | Re-check (two BSS138s) |
|---|---|---|---|
| 23 °C | **18.5 V** (18.7 V with hot-worst FETs) | ~15.3 V | 18.5 V (19.0 V) / ~15.4 V |
| 60 °C | **21.3 V** | ~17.7 V | 21.6 V / ~17.7 V |
| 70 °C (hot day, or re-armed right after a long hold) | **22.0 V** | ~18.1 V | 22.3 V / ~18.4 V |

Start is pressed with the motors off, so compare with the lead-acid **resting** voltage (EST): ~23.0 V nearly empty, ~24.4 V at 50 %. Worst case (spec-limit relay, 70 °C coil): **1.0 V of margin nearly empty, 2.4 V at 50 %** (was 0.7 / 2.1 V). The failure mode is "no arm", never a false arm. The bench item in open item 23 stays: pull-in with a hot coil at the lowest resting pack.

**Fitted part types:** by value + footprint, holes and test points out: **190 → 189** (BSS138 gone; dropping F2102 leaves its 0.1 A PTC line in use by F702). By LCSC code, with unknown codes counted by value + footprint: 177 → 173 (the three-pads merge back into the 0R, 4.7k and 100k lines).

**Checks (fix 2):** check_netlist 0 problems (1,002 parts, 52 DNP, 571 nets; 1,425 structural checks, 59 fewer because the EXP_LDO net is gone from the per-contact rail sweep; 3,109 pads, 242 NC; 51 audit rows, 262 parts, 1,019 pads; 68 fitted parts with a code still to find, all on the list). test_pin_rules **38 of 38** (2 new: other mode's footprint variant, a 3-pad losing its LCSC code; test 33 now moves the LDO output). ERC: only the usual U302/U303 tie. safety_diagram 0 problems. design_calcs runs. **Mode-A scratch build** (`BUILD_MODE = "A"`, outside the repo): check_netlist 0 problems (64 DNP, 1,419 structural checks; all 11 three-pads on `_FitA`), ERC only the U302/U303 tie. Scratch DRC of the two footprints: 0 violations. Exports: `Exports/RobotBoardV1-MainBoardNucleoFix2-2026-12-26-*`.

### Fix pass (2026-12-26, after the checker's "OK with fixes")

Review: `Jobs/2026-12-RobotBoard/Reviews/2026-12-26-MainBoardNucleo-Check.md` (Part 1, the H7Main fixes: OK; Part 2: OK with fixes). One fix commit on top of 0effc04; no history rewritten. Tables further down are updated to match.

| Item | What changed |
|---|---|
| **Must-fix 1: EXP_3V3** | Now from its own **AP2112K-3.3 (U_EXP_LDO) on 5V_AUX**, then F2102 (now F702's 0.1 A PTC line; **fix 2: F2102 removed**, the LDO's own 50 mA foldback protects the rail). It no longer touches MOD_3V3, so a module driving header pin 2 can't reach the Nucleo, and EXP_3V3 no longer eats the Nucleo's VIN budget. Budget 100 mA (0.17 W in the SOT-25, ~31 K rise). Pull-ups that face Nucleo pins stay on MOD_3V3; header-side pull-ups (on Ioff inputs) and U_CHAINOK are on EXP_3V3. A check rule forbids any part between EXP_3V3 and MOD_3V3. Sheet-21 note corrected. |
| **Nucleo VIN budget** | UM2408 Table 5: 450 mA at 7–9 V for the whole Nucleo (MB1363 runs everything from VIN through its LD1117 and ST1L05). Our load on MOD_3V3 is ≤ ~7 mA worst EST: I²C pull-ups (six 4.7k, 4.2 mA when all held low), bumper pull-ups 0.66 mA (the NC switches are normally closed), CAN TXD / strap / CS pull-ups ~1 mA, seven LVC buffers (µA), MCP2562FD VIO (< 1 mA EST). Everything heavier is on 5V_AUX. |
| **Must-fix 2: buck feedback** | Chose **RFBT = 100k** (TI's recommended value, SNVSBF0C §8.2.1.2.2), so no CFF is needed. NUC_VIN 100k / 15.0k = 7.67 V (7.42–7.92 V with 1 % parts and VFB 0.985–1.015 V); 5V_AUX and the **tracker buck U1101** 100k / 24.9k = 5.02 V (TI's own 5 V example, Table 8-2). All three rails are switched, so the extra divider current costs nothing parked. The always-on 3V3 buck U201 keeps 1M / 432k (idle) and so needs its CFF: C208 is now **2.2 pF C0G** from Eq. 9 (was "22pF TBD"; checker N13). R2102 left the 0.1 % list. |
| **Must-fix 3: mode links** | Every A/B pair is now **one physical part on one 3-pad footprint**: `RobotBoardV1.pretty/ModeLink_3Pad_0603` (new project footprint library, `fp-lib-table`). Pads 1–2–3 sit in a row at 1.25 mm pitch: one 0603 across 1–2 (A) or 2–3 (B). The two positions overlap by 0.35 mm, so both can't be fitted. Symbol `RobotBoardV1:ModeLink3`; the value showed `[fit B]` (fix 2: its own Fit field, and the footprint is now one variant per mode). Covered: R602 (heartbeat), R1533/R1535 (PWM L/R), R1537/R1539 (safety SDA/SCL), R1541/R1543 (their pull-ups), R781 (K1_ALLOW), and for the same reason R419 (GPIO13 strap), R613 (stretcher pull-up) and R1548 (GPIO14). The A designators (R601, R1532, R1534, R1536, R1538, R1540, R1542, R780, R409, R611, R1547) are burned; no other designator moved. `check_netlist.py` splits each part back into its logical A/B halves for the rules. New rule: each pair is one footprint, and no half exists as its own part (mutation test 33). Pin audit row added. Footprint pad size TO VERIFY against JLC at layout. Not converted: LNK_STRAP_A/B (0R vs 10k, both fitted is harmless) and LNK_E4_B (GPIO4's SPI link, B-only). |
| **Must-fix 4: ESD** | **28 rail-less bidirectional TVS footprints** (Device:D_TVS, SOD-523, line to GND only, **DNP until picked**): every signal pin of J2104 (15), J2105 (10) and J2106 (3; I²C2 gets its own pair at each connector). CANH/CANL keep the NUP2105L. A rule requires an ESD footprint on every off-board signal pin and forbids a rail pin on any of them. I²C4 now goes through **100R** (R on each line) to the header. |
| **Should-fix S2: outputs** | PWM 1–4 leave through a new LVC125 (U_EXPBUF3), UART A TX through U_EXPBUF1's spare channel, UART B TX through a 1G125 (U_EXPBUF4), all on MOD_3V3, then 330R. Pull-downs on both sides of the PWM buffers (Nucleo side 10k as before; header side 100k), TX pull-ups both sides (100k). The Ioff rule now covers these outputs too. |
| **S1: I²C back-feed** | No TCA4307 (as asked). **Accepted small item:** an externally powered I²C device with its own 3.3 V pull-ups can push ~0.35 mA per line through our 4.7k pull-ups into an unpowered MOD_3V3. It doesn't damage anything; the H7 sits in brown-out. Rule for module makers: power from the header pins. |
| **N8: pcb_nucleo.py** | Safe to re-run now: it stretches the outline only if the right edge is still at 250 and adds H1503 only if it's missing (a second run leaves the board byte-identical). `build_layout.py` still doesn't know about either: fold it in before the next layout run. |
| **Nits** | Headings no longer say "not checked". R1529's note says 2.73 V. `design_calcs` K1 pull-in now budgets four FETs: no pull-in below ~18.5 V typ, ~19 V cold-coil worst, ~21.5 V hot coil (est; open item 23). NUC_VIN inductor **22 µH** (Bourns SRN6045TA-220M, Isat 3.3 A ≥ ILS-LIMIT 2.8 A max; the 15 µH line is Isat 3.8 A: `Datasheets/Bourns-SRN6045TA.pdf`, downloaded today): ripple 0.64 A p-p, K = 0.32. **220 nF 100 V X7R** (C1206, an existing line) at VIN on all four bucks. **5V_AUX to the display and relay connectors is fused** (PTC_5V_DISP, PTC_5V_RLY; 0.5 A line). Bumper edge: 1 ms closing, **2 ms on a hit**. 300 × 160 is the Owner's yes (below). Part types reconciled (below). F_MOD at a 16 V pack: 0.70 A worst EST (checker N3), still under 1 A. Open feedback resistor = buck output toward MOD_VIN: an accepted single-point risk (N4), recorded here. |

**Board size:** the Owner said yes to growing the board (2026-12-26, via Wags): "you can grwo the baord right now tthat is fin e". The 200 × 160 section further down is superseded.

**Fitted part types (reconciled):** by value + footprint, holes and test points left out (the checker's method), **172 (24c8e89) → 185 (0effc04) → 190 now.** The fix pass added 15k 1 %, 24.9k 1 %, 2.2 pF C0G and 22 µH, and dropped 22 pF and 249k (net +2). The other +3 are the 0R, 4.7k and 100k 0603 lines counted again on the 3-pad footprint: the same parts to buy. So **187 distinct parts to buy**. My earlier "188" counted holes and test points.

**Checks (fix pass):** check_netlist 0 problems (1,003 parts, 52 DNP, 572 nets; 1,484 structural checks; 3,111 pads, 242 NC; 52 audit rows, 262 parts, 1,019 pads). test_pin_rules 36 of 36. ERC: only the usual U302/U303 tie. safety_diagram 0 problems. **Mode-A scratch build** (`BUILD_MODE = "A"`, outside the repo): check_netlist 0 problems (64 DNP, 1,478 structural checks), ERC only the U302/U303 tie. Exports: `Exports/RobotBoardV1-MainBoardNucleoFix-2026-12-26-*`.

**For layout (not now):** check each socket's odd/even column against the Nucleo (KiCad's PinSocket puts pad 2 at −2.54 mm, the mirror of PinHeader; the Nucleo is turned 180°). Keep R1212, C1202 and C1205 close to U1201 pin 3. `build_layout.py` loads footprints from KiCad's library only (`FPLIB`): teach it `RobotBoardV1.pretty` before the next layout run. Bench: with the Nucleo unplugged and MOD_VIN on, check MOD_3V3 stays near 0 V (MCP2562FD VDD up, VIO down).

### What changed

| Item | Detail |
|---|---|
| **Nucleo sockets** (sheet 15) | J1502 CN7 2×10, J1503 CN8 2×8, J1504 CN9 2×15, J1505 CN10 2×17. All 2.54 mm THT female, 8.5 mm, hand-fit by the Owner with the Nucleo plugged in as the jig. Mapped per the pin map. Every unused contact is left unconnected, with its reason in `design.ZIO_NC` (the NC list). |
| **J1501 gone** | J1501, its standoffs H1501/H1502, the BOOT0 buffer U1503, its 100 nF C1505 and R1512 are removed. BOOT0 is only on morpho CN11-7 and the Nucleo's R36 holds it low. U504 P2 is now a spare output, still held by R_BOOT0_PD. Designators burned with `skip()`, so no other part moved. The old M_* nets keep their names: `design.MODULE_TO_ZIO` maps each old J1501 pin to its socket contact. |
| **Nucleo footprint** | H1503 uses `Module:ST_Morpho_Connector_144_STLink_MountingHoles` (outline and 5 × 3 mm holes). Its 148 morpho pads are on the NC list. **It drills 148 unused holes:** the Nucleo ships without morpho headers (UM2408 p.46). A holes-only copy is a one-line swap at layout. |
| **Power** | NUC_VIN = LMR36520 (U2101), 100k / 15.0k = **7.67 V** (7.42–7.92 V; fix pass) into **CN8-15 VIN. The Nucleo's JP2 must be on 3–4** (in the sheet notes; on the silkscreen at layout). 5V_AUX = LMR36520 (U2102), 100k / 24.9k = 5.02 V, for the display, the relay board and the expansion header. Both run from MOD_VIN, so U504 P0 still power-cycles the whole H7 side. MOD_3V3 = the Nucleo's 3V3 (CN8-7). **CN8-9 (5V) and morpho CN12-8 are never connected** (a check rule and a mutation test guard CN8-9). EXP_3V3 = its own AP2112K-3.3 on 5V_AUX (fix pass), no PTC (fix 2: the LDO folds back to 50 mA typ); 5V_EXP, 5V_DISP and 5V_RLY = 5V_AUX through 0.5 A PTCs (TO SIZE). |
| **CAN-FD** | MCP2562FD (U2103): VDD on 5V_AUX, VIO on MOD_3V3, so RXD can't exceed the Nucleo's 3V3. STBY is tied low (normal mode). TXD has a 10k pull-up to MOD_3V3. NUP2105L ESD. 120 Ω termination via jumper J2101. FDCAN1 on PB8/PB9. CAN goes out on the expansion header. |
| **Expansion header** J2104 (2×13 box) | CAN, UART A (PD5/PD6) and B (PC12/PD2), I²C4 (PF14/PF15, 4.7k to MOD_3V3), PWM 1–4 (PF7, PA3, PC8, PC9; 10k pull-downs fitted), encoder 1 (PB4/PB5) and 2 (PD12/PD13), CHAIN_OK, 5V_EXP, EXP_3V3, 7 GND. **Every input** (UART RX, encoders, and SPI3 MISO from the display and SD headers) goes through 74LVC125 Ioff buffers on MOD_3V3 (U2104, U2105), then 330R. Pull-ups go to EXP_3V3. Outputs have 330R. CHAIN_OK is a 1G125 copy of K_BUF, powered from EXP_3V3, with a 100k pull-down (low when unpowered). |
| **Bumpers** J2102/J2103 | NC switch to GND. ~~10k pull-up to MOD_3V3, 10k series, 100 nF (1 ms closing, 2 ms on a hit), BAT54S clamp to MOD_3V3/GND.~~ **MainBoardOptoInputs: through an LTV-817S each** (LED from MOD_3V3 via 330R + BAS416; N_BUMPn = collector, 10k pull-up to MOD_3V3, 100 nF; BAT54S removed; see "Opto inputs"). **High = hit or broken wire.** PE2 / PB12. These are M4 inputs, not a stop. |
| **Display** J2105 (1×9 pin header; 2026-12-30, was 2×7 box) | A generic SPI display header: 1 5V_DISP (5 V in; the module makes its own 3.3 V), 2 GND, 3 CS (PA4, 10k pull-up), 4 RST (PC7, CN7-11), 5 DC (PF11, CN9-11, through SB40; **SB39 must stay off (default); fitted, it puts PB8 (CAN RX, CN7-2) on CN9-11 against display DC**), 6 MOSI (PB2), 7 SCK (PC10), 8 BL (PF6: a logic-level enable or PWM, ~2.5 mA into the module's transistor, not a backlight supply), 9 MISO (PC11 SPI3_MISO, through the 0 Ω link R2163 and the Ioff buffer U2104; 100k pull-up to EXP_3V3). 3.3 V logic only. 100R series on every output. **SD card** J2107 (1×5, beside it): SD_CS (PG6, 100R), MOSI, MISO, SCK, NC. Touch removed. RST/DC moved off port E (was PE3/PE4, now NC): port E is reserved for the M4 and the safety lines (Owner, 2026-12-30). Pin map V2.3. On the placed board by `Scripts/board_display_change.py` (a35c030's board → the new headers) and then `Scripts/board_display_move.py` (RST/DC pins; R2143/R2144 beside CN9-11/CN7-11; ESD D2125–D2127 beside J2105/J2107); nothing else moved. **J1 WARNING:** an MSP2202-type module has a J1 link: open = 5 V in, shorted = 3.3 V in. **J2105 feeds 5 V, so the module's J1 must be open; J1901 feeds 3.3 V, so J1 must be shorted. A module set up for one header must not go on the other:** a J1-shorted module on J2105 gets 5 V on its 3.3 V rail (ILI9341, SD card, LEDs). |
| **Relay board** J2106 (Micro-Fit 6) | 5V_AUX, EXP_3V3, GND, I²C2 (PB10/PB11, 4.7k to MOD_3V3), RELAY_EN (PG14, 330R, 100k pull-down = off at reset). |
| **Pulls** | M_CHG 100k to MOD_3V3 (open reads "charger in"); M_KBUF 100k to GND (open means break); PA15 and PB15 10k up (bootloader); PB9 CAN TX up; PA4 up; PWM 1–4 down; PG14 down. |
| **K1_ALLOW** | Now a 3-pad either/or. See the mode-A section. |
| **PCB** | Edge.Cuts is now **300 × 160 mm (x 50–350, y 50–210)**. H1503 sits at (340.75, 155.6), turned 180°. Holes land at (333.13, 159.41), (331.86, 83.21), (300.20, 107.30), (286.15, 83.20), (284.85, 158.10), within 0.1 mm of the study. Nothing else moved: J1501, H1501 and H1502 are still on the PCB, unconnected, until the layout pass. Script: `Scripts/pcb_nucleo.py` (KiCad's Python, headless). **Re-running `build_layout.py` would undo it.** |

**Idle:** unchanged at 41.5 µA typ and 52.7–69.2 µA hot from the pack (`design_calcs.py`). Everything new is on MOD_VIN, MOD_3V3 or EXP_3V3, which are off while parked.
**Load on F_MOD (1 A):** fix pass: 0.70 A worst EST at a 16 V pack, 0.56 A at 20 V, 0.38 A at 29.4 V (Nucleo 450 mA at 7.67 V per UM2408; 5 V side 1.22 A EST: display 0.25, relay board 0.30, expansion 0.50 PTC hold, EXP_3V3 LDO 0.10, CAN 0.07; 85 % efficiency EST). OK on paper. Recheck once the display and relay board are chosen. With every 5 V PTC at its hold, F_MOD carries ~0.87 A at a 16 V pack, and its 1 A hold derates hot (re-check N5; open item 8).

### Firmware's five hardware questions

1. **Motor-pin pull-downs and polarity.** PWM_L / PWM_R each have a 4.7k pull-down (R1804/R1805) on the shared node after the A/B links, on the bridge side. A floating or reset pin reads low. On the on-board drivers, low = zero duty = brake/stop; the PWM path isn't inverted. On the MDDS30, U1202/U1203 (1G240) invert, so low = UART idle-high at the driver: Firmware sets TXINV. The 4.7k is also the MDDS30 idle-high pull, since one resistor does both jobs. There's no extra pull at the Nucleo pin (330R R1504/R1505, then LNK_PWML_B / LNK_PWMR_B).
2. **K1.** Omron G5V-2 DC24: coil 1152 Ω, operate 7 ms, release 3 ms max (datasheet, without suppression). With the BAS416 flyback (D702), release is ~10–15 ms EST. **K_BUF follows the coil first.** K1_ON comes from the opto U715 (LED in series with the coil-sense path), then 1 nF / 100k (τ 0.1 ms) and a Schmitt: < 1 ms EST. The contact path K1_SENSE (100k / 22k / 10 nF, τ 0.18 ms) is the backup. K_BUF = K_SCH AND K1_ON AND ARMED_L. Firmware's 50 ms wait is ample.
3. **Bus bleed.** The bus bleeds through R730 (470 Ω, 5 W). The bleed starts up to 1.34 s after a trip (the brake-then-coast hold), so allow about **5.2 s** worst case (EST) for the bus to fall to BUS_GOOD_FAST's 11.6 V threshold: the 1.34 s brake-then-coast hold, plus τ = 470 Ω +5 % × 8.45 mF = 4.17 s times ln(29.4/11.6), 3.88 s. To be measured with the bus capacitance of "Values to verify" item 14. Coasting wheels can hold the bus up longer: their back-EMF comes through the drivers' body diodes while the robot rolls (MainBoardRouteSmall fixes 2, 2026-12-30) (README rule 12). Firmware's 5 s is now too short: allow at least 5.2 s, with margin.
4. **Heartbeat monitor.** Yes, it trips on a line stuck at either level. HEARTBEAT_SEL is AC-coupled (C601 10 nF, R603 100k) with a 100k pull-down (R609). Stuck high, stuck low or floating gives no edges, so U601 times out and K1 drops.
5. **PG14 relay enable versus the brakes.** The brakes are on this board (sheet 9, U901, BRAKE_RELEASE from U1601 P03) and engage on a trip whatever PG14 does. The relay board has no brake coils. PG14 has a 100k pull-down: off at reset.

### Mode A (Owner keeps it as unfitted links) — Firmware's five requirements

1. **One source per net, each through a 3-pad either/or 0 Ω:**

   Fix pass: each row is **one 3-pad part**; the 0603 sits at A (pads 1–2) or B (pads 2–3).

   | Net (3-pad part) | A, pads 1–2 | B, pads 2–3 (V1 build) |
   |---|---|---|
   | Heartbeat HEARTBEAT_SEL (R602) | ESP32 GPIO4 | H7 PD11 |
   | Motor TX front PWM_L (R1533) | GPIO25 | PE8 |
   | Motor TX rear PWM_R (R1535) | GPIO33 | PC6 |
   | Safety I²C SDA / SCL, U501 + U1601 (R1537 / R1539) | GPIO21 / GPIO22 | PB7 / PB6 |
   | Safety-bus pull-ups (R1541 / R1543) | always-on 3V3 | MOD_3V3 |
   | K1_ALLOW gate (R781) | 3V3 (fixed allow) | PE0 via R1568 330R |
   | Also: GPIO13 strap (R419), stretcher pull-up (R613), GPIO14 (R1548) | GND / 3V3 / WS4 | 3V3 / MOD_3V3 / CS |

   The MDDS30 idle-high pull and the PWM pull-down are the same 4.7k, on the driver/bridge side of the links (item 1 above). U504 stays on the ESP32's SDA/SCL (GPIO21/22) in both modes, so each segment has one master. REMOTE_START is U501 P4, so it follows U501's owner on its own. Check rules: every pair above is one 3-pad footprint, its logical halves share the common pad, and only the build mode's side is fitted.
2. **K1_ALLOW.** It's one 3-pad part, R781: B (pads 2–3) = the H7's line, A (pads 1–2) = a fixed "allow" (3V3 → gate). With no 0R fitted, R779 100k holds "drop". **The old D–S bypass is gone;** R780's designator is burned (fix pass). Both positions can't be fitted at once, and no bypass footprint exists. In mode A, K1 drops only through the heartbeat and the chain watchdog. Mode A costs 33 µA on always-on 3V3 (~6 µA from the pack) while the link holds the gate. The K1_Q4 rule now forbids any bypass, and a mutation test (case 27) proves it.
3. **No back-powering.** K_BUF (PE6, PA8), PERIPH_OK (PD7), CHARGER_PRESENT (PD1), AT_LIMIT (PF10, PA5) and MODE (PD3) each go through 74LVC125A buffers powered from MOD_3V3 (U1502, U1505), then 330R. **[Corrected 2026-12-31, step 2 text fixes]** The quad SN74LVC125A isn't an Ioff part: its sheet (SCAS290T) has no Ioff row. Its inputs are 5.5 V tolerant with no clamp to VCC (§5.1: VI −0.5 to 6.5 V whatever VCC is), so a powered board can't feed MOD_3V3 through them. With the Nucleo off or unplugged, MOD_3V3 is 0 V, so the buffer and the H7 are both unpowered. The outputs do clamp to VCC (VO max VCC + 0.5 V), but they only face the module's own rail. The 1G125s (U304, U305, U1103, U1104, U1902, U2106 and U2109) are true Ioff parts (SCES223U). **[Corrected 2027-01-01, step 3: U1503 was removed with J1501; checker's CheckZio nit 1]** The new M_CHG pull-up goes to MOD_3V3, not 3V3. A check rule requires a buffer **output** on a MOD_3V3-powered buffer for every one of these (tightened today), and no socket contact may be pulled to any rail but MOD_3V3. **Known exception, unchanged:** M_MB / M_PACK (analog) are unbuffered: ≤ 0.25 mA into an unpowered H7 through 330R.
4. **Mode sensing.** ESP32 GPIO13 strap (LNK_ID_A 4.7k to GND = A, LNK_ID_B 4.7k to 3V3 = B); U1601 P04 ONB_N and P05 MDD_N; the H7 reads MODE on PD3 (CN9-10). Every mode link's note and the sheet-15 note say **"MODE LINK, CHANGE ONLY WITH POWER OFF"**, for the silkscreen at layout.
5. **ESP32 pins in mode A.** START = GPIO39 (START_SENSE), bus sense = GPIO35 (MOTOR_POWER_SENSE), pack sense = GPIO36 (PACK_SENSE), wheel sensors 1–3 = GPIO27/26/34. **GPIO14 = WS4 in mode A via R1548 at A (was LNK_E14_A, R1547)** — confirmed in the netlist.

   ESP32 pins whose role changes with the mode (from the netlist):

   | GPIO (module pin) | Mode A (unfitted links) | Mode B (fitted, V1 build) |
   |---|---|---|
   | 4 (26) | Heartbeat out, R602 at A → HEARTBEAT_SEL | SPI MISO in, R1546 LNK_E4_B ← H7_MISO (PE13) |
   | 14 (13) | Wheel sensor 4 in, R1548 at A ← WS4_E | SPI CS out, R1548 at B → CS_E (10k up, R1549) → PE11 |
   | 25 (10) | Front motor TX/PWM, R1533 at A → PWM_L | SPI SCK out, R1544 LNK_E25_B → SCK_E → PE12 |
   | 33 (9) | Rear motor TX/PWM, R1534 LNK_PWMR_A → PWM_R | SPI MOSI out, R1545 LNK_E33_B → MOSI_E → PE14 |
   | 21 / 22 (33 / 36) | Master of both I²C segments (LNK_SDA_A / LNK_SCL_A fitted) | Master of the ESP32 segment only (U504, OLED) |
   | 13 (16) | Reads low (LNK_ID_A) | Reads high (LNK_ID_B) |

   No other ESP32 pin changes role: 39, 35, 36, 27, 26 and 34 are the same in both modes.

**The complete mode-A swap, in one place (fix 2, re-check N7).** From the netlists of the two builds (`BUILD_MODE = "B"` vs `"A"`):
1. Move the 0603 on all **11 three-pads** to A (pads 1–2): R419, R602, R613, R781, R1533, R1535, R1537, R1539, R1541, R1543, R1548. A new mode-A board uses the `_FitA` footprint variant; a converted V1 board keeps `_FitB`'s copper, which is the same.
2. **Remove R1546 LNK_E4_B, R1544 LNK_E25_B, R1545 LNK_E33_B, R1549 LNK_CSPU_B and R1557 LNK_STR_B.** These change behavior if left in: **if LNK_E4_B stays, GPIO4's heartbeat output meets the H7's MISO through 0 Ω.**
3. Also remove R1550–R1556 (LNK_MODE_B, LNK_START_B, LNK_CHG_B, LNK_MB_B, LNK_PACK_B, LNK_RBL_B, LNK_RBR_B). The mode-A build leaves them out, and `check_netlist` passes mode A only that way.
4. **Swap R1559 LNK_STRAP_B (10k to MOD_3V3) for R1558 LNK_STRAP_A (0R to GND).**

That's 11 moves, 12 removals and 1 swap. Power off first (MODE LINK, CHANGE ONLY WITH POWER OFF).

**Mode A complexity, in one line:** it's not complex. Fix pass: 11 three-pad parts (always fitted, at B) plus one unfitted link (LNK_STRAP_A). The 3-pads add no parts to the BOM: they replace two footprints with one. None of them sits at the Nucleo sockets: they live at the ESP32/H7 interface on sheet 15 and at Q729 on sheet 7.

### Checks (MainBoardNucleo exports, 2026-12-26)

- **Parts:** 967 (35 DNP), 561 nets, 19 sheets (24c8e89: 874, 35 DNP, 484 nets). Fitted part types 172 → 185 by value + footprint (holes and test points out; I first said 188). Fix pass: see above.
- **`check_netlist.py`:** 0 problems; 1,235 structural checks (611 before; the per-contact back-feed rule accounts for most); 3,010 footprint pads (242 on the NC list); 50 audit rows (NUP2105L added), 221 parts, 920 pads.
- **New rules:** Nucleo power pins (MOD_3V3 on CN8-7 only, NUC_VIN on CN8-15 only, CN8-9 open, no other rail on a socket); the 9 grounds per UM2408; no socket contact pulled to any rail but MOD_3V3; expansion inputs need an Ioff buffer output on MOD_3V3; CAN VIO/STBY/TXD; bumper pulls; PWM 1–4 pull-downs; the K1_ALLOW 3-pad; every mode-shared line is an A/B pair.
- **`test_pin_rules.py`:** 32 of 32 as expected (7 new: CN8-9 on 5V_AUX, NUC_VIN moved, K1_ALLOW link as a bypass, encoder buffer bypassed, PWM pull-down removed, bumper pull-up on 3V3, CAN VIO on 5 V).
- **ERC:** 1 error, 0 warnings: the same intended U302 VOUT ↔ U303 V3 tie.
- **`safety_diagram.py`:** 0 problems (the K1_ALLOW box now reads "gate PE0 (M4) via LNK_KALLOW_B").
- **Exports:** `Exports/RobotBoardV1-MainBoardNucleo-2026-12-26-*` (ERC, PDF, netlist, safety-chain SVG, PNG of page 1).

### Open items

1. **Socket positions are from UM2408 Fig. 5 via the placement study.** Confirm them against ST's MB1363 CAD (or the schematic pack already in `Datasheets/`) before layout.
2. **Mounting holes:** per the study's check, only (333.1, 159.4) and (300.1, 107.3) are clear for standoffs; the hole by CN7 clashes.
3. **Morpho holes:** the stock footprint drills 148 unused holes; swap in a holes-only copy at layout (Owner/lead call).
4. **LCSC codes still to find:** MCP2562FD-E/SN, NUP2105L, the 0.5 A PTCs (TO SIZE), the 2×13 and 2×7 box headers. R1212 (from the H7Main fixes) is still open too. Fix 2: every fitted "unknown" code must be on `design.LCSC_TO_FIND` (a check).
5. **Expansion header ESD:** fix pass: rail-less TVS footprints on every off-board signal line, DNP until a part is picked (TO PICK). Fix 2: pick a 5 V-class part (VRWM ≥ 5 V), ≲ 5 pF.
6. **I²C4 / I²C2 off-board:** pull-ups only, no buffer (no TCA4307, per the lead). Accepted: ~0.35 mA per line into an unpowered MOD_3V3 from an externally powered device. Rule for module makers: power from the header pins only.
7. **PWM 1/2 are not under the K_BUF break** (PF7 TIM17 needs BKE = 1 by Firmware; PA3 TIM5 has no break). Anything they drive that can move takes its power from the switched motor bus (Firmware, sheet-21 note).
8. **F_MOD 1 A:** 0.70 A worst EST at a 16 V pack (fix pass). Fix 2 (re-check N5): with every 5 V PTC at its hold it's ~0.87 A at 16 V, and F_MOD's 1 A hold derates hot. Recheck with the real display and relay-board loads.
9. **NUC_VIN buck inductor:** fix pass: 22 µH (SRN6045TA-220M, Isat 3.3 A), 0.64 A p-p at 29.4 V in. LCSC code TO FIND.
10. **JP2 on 3–4** and "change only with power off" go on the silkscreen at layout. Done for the display headers (2026-12-30): "5V: J1 OPEN" level with J2105 pin 1 (its 5 V pin), on the side away from J2107 and "3V3: J1 SHORTED" beside J1901 (`Scripts/board_display_silk.py`).
11. **Bench: back-feed with the Nucleo unplugged or unpowered and MOD_VIN on** (fix 2, re-check N4). Check MOD_3V3 stays near 0 V (MCP2562FD VDD up, VIO down). Modules powered from our EXP_3V3 can pull Nucleo pins up through our parts: I²C2/I²C4 through the 4.7k pull-ups. The display module does too, from its **own** LDO (on 5V_DISP, which is on whenever 5V_AUX is; not EXP_3V3). Its 10k pull-ups R1–R3 are on SD_CS, MOSI and SCK only, so through them and our 100R into SD CS (PG6), MOSI (PB2) and SCK (PC10). **The MSP2202 has no pull-up on TFT_CS or TFT_RESET:** display CS (PA4, not FT) and RST (PC7) can only be fed through the panel controller's own pins; measure them. R1 holds SD_CS high through a Nucleo reset (this module). About 0.3 mA per line, accepted; measure it. The `check_netlist` "no part between EXP_3V3 and MOD_3V3" rule sees single parts only, so it doesn't cover these two-part paths.

## H7Main schematic pass (2026-12-26, branch H7Main) — checked: OK with fixes; fixes in 24c8e89, re-checked OK

*ElectricalTeam board builder, from Wags's go (the H7 boards to order-ready plan, Phase 1) and the Owner's and Firmware's answers relayed during the pass. Schematic only: no routing, and `RobotBoardV1.kicad_pcb` was not touched (it still has Layout2 and the old J1501 socket). **Checked: "OK with fixes"** (`Jobs/2026-12-RobotBoard/Reviews/2026-12-26-H7MainSchematicPass-Check.md`); the fixes are in "Checker fixes" below, and the text in this section includes them. The full report is `ElectricalTeam/Jobs/2026-12-RobotBoard/Reports/2026-12-26-H7MainSchematicPass.md`.*

**In short:**
- The main board is now built for **mode B**: the H7 runs the two motor drivers, the heartbeat and the safety I²C bus; the ESP32 talks to it over SPI and keeps the gamepad link.
- The H7 is now a **NUCLEO-H755ZI-Q** (Wags). In this pass it sits on a carrier board on a ribbon to J1501. **Next pass (not started):** the Nucleo plugs straight onto the main board; J1501's nets stay as the logical interface and get mapped to the Nucleo's Zio pins then.
- Two new safety lines to the H7: **PERIPH_OK** (pin 38) and **K1_ALLOW** (pin 39, a line the M4 must hold high, or K1 drops).
- **Charger detect that fails safe:** a broken inhibit wire now reads "charger in". Own commit (82b9d83); **the checker recommends keeping it**, and it stays in the build.
- **Not added (the Owner):** the e-stop chip and its AND gate, any re-arm restrictions, bumpers in the stop loop, and the motor-driver loop-back.

### What changed, item by item

1. **Pin 22 pull-ups (R1828, R1830) go to 3V3_MOTOR** (was 3V3_PERIPH), so the motor drivers' RX idles high whenever the motor bus is up, whatever PERIPH does (`Research/2026-12-25-Mdds30RxSafeState.md`, section 7). Firmware rule 15 is now "Gate AT_LIMIT_N on PERIPH_OK and BUS_GOOD_FAST". The check_netlist rule and its comment, the negative test, Task B and DesignSpec row 22 follow. Margin note: AT_LIMIT_N's high at U504 is now 2.67 V before leakage; with U1505's 10 µA Ioff (module off) and U504's 1 µA through the 16.7k Thevenin it is **2.48 V worst against VIH 2.38 V: a 0.10 V margin** (checker nit 9; `design_calcs.py`). A later change to the 3V3_MOTOR regulator must keep it.
2. **Stale notes fixed:** R803's note (open item 65, now U504 P12); the tracker switch's notes (R1103, Q1101, Q1102: TRK_PWR_EN on U504 P10, not GPIO27); open item 21's "disable GPIO27's pull-up" (GPIO27 is WS1). The GPIO14 "ONB_N sense" note and nit 16 were already fixed on 2026-12-25 (67e557f).
3. **Mode B is the build.** `design.BUILD_MODE = "B"` sets every link's DNP flag, and check_netlist reads it.
   - **Fitted (23):** every LNK_*_B, R_HB_B (R602), LNK_STRPU_B (R613) and LNK_ID_B (R419). R1533/R1535 feed the motor-driver command buffers U1202/U1203 from J1501 pins 13/14.
   - **Mode-A footprints kept, DNP (11),** each note starting **"MODE-A FALLBACK"**: R409, R601, R611, R1532, R1534, R1536, R1538, R1540, R1542, R1547, R1558. LNK_KALLOW_A (R780) was a 12th, not in that count; it is now the A position (pads 1–2) of the 3-pad R781, which is a fitted part (fitted at B), and R780's designator is burned. **Superseded:** the 3-pad fix pass folded these in; see the 11 three-pads ("The complete mode-A swap, in one place", item 1). Only R1558 is still a DNP part. Firmware recommends dropping mode A; that's the Owner's call through Wags, so nothing was deleted.
   - The 58 H7 support parts on sheet 15 were already fitted in `design.py` (only the CostDown lean set left them off).
   - New checks: in a mode-B build the motor-driver buffers, the heartbeat and the safety bus are the M4's alone, and the safety-bus pull-ups go to MOD_3V3 only.
4. **J1501 is a keyed, latching 2×20 box header** (Wags): `Connector_IDC:IDC-Header_2x20_P2.54mm_Latch_Vertical`, same grid, same pin numbers and nets. MOD_VIN stays the switched pack supply; MOD_3V3 is the Nucleo's 3.3 V coming back; the NRST stretcher stays, so a Nucleo reset button or ST-LINK reset drops K1. LCSC code TO FIND. **Layout check:** with ejector latches the courtyard is 9.8 × 71.2 mm. At Layout2's J1501 spot it overlaps 31 parts (R1504–R1522, Q714, Q716, C727, U1708 and others), so J1501 must be re-placed at layout. The plain box header (`IDC-Header_2x20_P2.54mm_Vertical`, 9.9 × 59.5 mm) would also need moving. This may all change in the plug-on pass.
5. **PERIPH_OK on J1501 pin 38** (Firmware): U_MODBUF4's spare channel 4 (OE now low) and R1567 330R, like every module input. U504 stays on the ESP32's I²C (the ESP32 switches and recovers the Nucleo). R513 (R_PERIPH_OK) is now **10k** (was 100k): with the module off, the buffer input may leak (TI SCES223U p.6 gives 10 µA of Ioff for the 74LVC1G125; **[Corrected 2026-12-31, step 2 text fixes]** the quad SN74LVC125A's own sheet, SCAS290T, has no Ioff row, so the 1G125's 10 µA stands in for it). 100k would pull the high to 1.91 V, under VIH. With 10k it's ≥ 3.06 V (`design_calcs.py`). The margin is wide: with 10k and 1M, PERIPH_OK stays over U504's VIH up to about 80 µA of leakage, eight times the figure used. The current is still only 3.3 µA with PERIPH on, 0 parked. Side effect: PERIPH_OK now reads high from about 2.4 V on 3V3_PERIPH (was about 2.6 V). It is a rail-present flag, not a supervisor.
6. **K1_ALLOW on J1501 pin 39** (Firmware), the M4's drop-K1 line:
   - Q729 (Q_K1_ALLOW, **BSS138**, the Q704 line: VGS(th) 0.8–1.5 V, VDSS 50 V, onsemi BSS138/D Rev 7 p.2; never the 2N7002 line) is in series at the bottom of K1's coil chain: K1_COIL_LO → Q703 (watchdog) → Q727 (NRST stretch) → Q704 (charger) → **Q729** → GND. Q704's source moved to the new net K1_Q4.
   - The gate comes from pin 39 through R1568 330R, with **R779** 100k to GND: an open, broken, resetting or unpowered line turns it off, and K1 drops.
   - It can only open the coil path; it can't hold K1 in (the coil's only supply is STOP_RET). After a drop, re-arming still takes a Start edge.
   - **Mode A / no H7:** (H7Main) a DNP 0R bypass, LNK_KALLOW_A (**R780**), across Q729, fitted only in a mode-A build. *Superseded by MainBoardNucleo: the bypass is gone; R781 is a 3-pad, A = 3V3 → gate.* In this mode-B build, no H7 means K1 can't arm, which is correct: without the H7 there's no heartbeat either.
7. **Charger detect that fails safe** (own commit 82b9d83; **the checker recommends keeping it**. Dropping it now takes a revert plus text: this section, the report, the safety-diagram label and the exports):
   - **Off-board:** a 68k end-of-line resistor in the robot's XLR charge socket, pin 3 to pack negative. **It must sit at the XLR socket, never at J801**, or the wire isn't supervised. **Without it the board reads "open wire" and won't arm.** The XLR pin 2-vs-3 question (meter it) still stands.
   - CHG_INH_N then has three levels: charger in ≈ 0.16 × 3V3, unplugged ≈ 0.53 × 3V3, open wire ≥ 0.84 × 3V3.
     *[Corrected 2027-01-02, job 0d.3c: these are CHG_INH_N's levels, not CH6's. CH6 (ADS7828, 1/11) taps CHG_INH_RAW at J801-1, ahead of R801, so it reads about 0 / 0.139 / 0.298 V (charger in / unplugged / open wire; unplugged 131–148 mV, open wire 284–313 mV), and the window's switch points at CH6 are about 54 and 202 mV. Rule 21 is corrected to match. Source: Research/2027-01-02-Backlog9495Answers.md section 2.]*
   - A window on always-on 3V3: U802 and U803 (TLV7031) against 0.286 and 0.714 × 3V3 (R804 1M, R805 1.5M 0.1 %, R806 1M), then U804 (AND) → **CHG_OK** = unplugged AND wire intact. Margins ≥ 0.12 × 3V3 in every corner (`design_calcs.py`, `h7main()`).
   - **Every reader takes CHG_OK:** Q704's gate (K1's coil chain), U703B (the Start AND) and U801 → CHARGER_PRESENT → U504 P12 **and** J1501 pin 22. So an open wire reads exactly like "charger in" on both paths and in the hardware lockout.
   - **Fault bit:** CHG_WIRE_OK (LOW = open wire or missing resistor) on U504 P13; its 100k pull-down is gone.
   - **Cost:** no new part types; 9 parts, about $0.15 a board (EST). **Idle:** about +24 µA on always-on 3V3 while parked and unplugged (22.6 µA end-of-line path, 0.94 µA divider, 0.67 µA comparators typ), about **+4.6 µA from the pack**. **The parked total is now about 41.5 µA typ, 52.7–69.2 µA hot, against the < 60 µA target** (was 36.9 typ / 47.9–64.4 hot; `design_calcs.py idle()`). The hot top end was already over 60 µA (the Q708/Q710 leakage estimate). Option: a 150k end-of-line resistor with a 150k pull-up halves the added current, and halves the leakage tolerance too.
   - **Doesn't catch:** a charger whose own inhibit contact fails open (it then looks unplugged); a comparator or the AND stuck high (one part fault, as Q704's gate was before; Firmware can cross-check with CH6, rule 21); **the blind band** (checker nit 7): a broken wire whose loose end leaks to pack negative through about 17.5k–157k, or about 12.9–36 µA of leakage on CHG_INH_N (D802 at 3.3 V, dirt), reads "unplugged, wire intact".
   - **Option (b), a second detect from the charge port's positive:** it only works if the port's + is separated from the pack (a blocking diode or the charger's own relay). If the port is wired straight to the pack, port + is always pack + and can't show a charger. With a diode: a divider, clamp and one more window input, about $0.10 on the main board, plus a ≥ 15 A Schottky in the charge path (about $1–3 and about 0.5 V × the charge current of heat, EST). Not drawn.
8. **Part types merged** (none in the safety chain's timing or thresholds; no 0.1 % part touched): R1002 4.7R → 10R (pump gate: turns off a little slower, so a little more switching loss in Q1001 under the soft-start PWM; OUTH/OUTL drive is now symmetric); R1104 and R1111 bleeds 1206 → 0603 (25 mW and 8.6 mW; 29.4 V under 0603's 75 V, UniRoyal-0603WAF p.4–5); R732/R733 LED resistors 15k 0805 → 10k 0.25 W 1206 (86 mW; the LEDs get a little brighter); R1627 (CHG3) 820k 1 % → 1M (CH6's ratio is now 1/11; a miswired 29 V reads full scale). **Fitted part types 176 → 171** (value + footprint; mounting holes and test pads left out), R/C types 70 → 65. After the checker fixes it is **172** (the 1R ESR resistor is a new type; the 10 µF 0805 stays in use elsewhere). I found no capacitor merge that leaves every safety timing value alone.

### Checker fixes (2026-12-26, after "OK with fixes")

1. **R778 is the 150k 0.1 % PRE_WIN tap again** (R_PW_TAP_B2, as in Layout2). The K1_ALLOW parts moved below the Draft12b line: **R779 = K1_ALLOW pull-down (100k), R780 = LNK_KALLOW_A (DNP)**; Q729 unchanged. A new check rule pins every 0.1 % part's designator, value and nets (28 parts), and fails if one is added or renumbered.
2. **R1529 (MODE_E pull-down) 100k → 1M.** MODE_E's high comes from 3V3_PERIPH through R1801 10k and R1803 47k, so 100k gave about 1.84 V with the LVC125A's 5 µA, under VIH 2.0 V. With 1M it is ≥ 2.73 V (3.2 V rail, `design_calcs.py`). Check rule added.
3. **Root-sheet note and DesignSpec row 8:** a broken charger-inhibit wire now reads "charger in".
4. **K1_ALLOW's own failure modes** are in the layer table, with Firmware's proof-test (rule 18).
5. **U1201 LM2936-3.3 output:** C1202 is now 22 µF (was 10 µF straight on the pin), with a second 22 µF (C1205), both behind **R1212 1R** on the new net 3V3M_ESR. TI requires ≥ 22 µF with 0.3–8 Ω ESR for the 3.3 V option, and an MLCC needs a 0.5–1 Ω series resistor (TI SNOSC48O §8.2 p.14, §8.2.2.2 p.15). 44 µF nominal, ≥ 30 µF EST after DC bias and temperature. R1212's LCSC code TO FIND. Check rule added.
- **Nits done:** `design_calcs.py` idle() and the AT_LIMIT_N line; Q729 = BSS138; the R1002, R513, R802 and D802 notes; U804 declared as the 1G11 directly; the CHG_INH_N rule is a whitelist; ratios for Firmware (rule 21); the designator list below.
- **Idle, plainly:** about **41.5 µA typ, 52.7–69.2 µA hot** from the pack parked (target < 60 µA). The charger detect adds about 4.6 µA of it.

### Designators (H7Main)

- **Changed value or footprint:** R513 100k → 10k; R1529 100k → 1M; R1627 820k 1 % → 1M; R1002 4.7R → 10R; R1104, R1111 1206 → 0603; R732, R733 15k 0805 → 10k 1206; C1202 10 µF 0805 → 22 µF 1210 (on 3V3M_ESR); J1501 socket → latching box header. Q704's gate and source, R708, U703B and U801 moved to CHG_OK; R1828/R1830 to 3V3_MOTOR.
- **New:** Q729, R779, R780 (DNP), R1567, R1568, R804–R806, U802–U804, C803–C805, R1212, C1205.
- **Gap:** R517 (U504 P13's pull-down, removed).
- **Layout:** every footprint change above, and the new parts, need placing at the next layout pass.

**Accepted gap (Owner, 2026-12-26): a broken command wire to one motor driver is caught only by the e-stop.**

### J1501 as it stands (logical interface; the next pass maps it to the Nucleo)

| Pin | Net | Direction (from the main board) | Notes |
|---|---|---|---|
| 1, 2 | MOD_VIN | power out | switched pack (F1501 1 A, Q1501); the carrier/Nucleo side makes its own supply. Ribbon current rating TO VERIFY |
| 3, 4, 12, 15, 25, 31, 36, 40 | GND | | |
| 5, 6 | MOD_3V3 | power in | the Nucleo's 3.3 V: powers the Ioff buffers and the mode-B pull-ups |
| 7, 8, 9, 10 | M_SCK, M_MISO, M_MOSI, M_CS | SPI from the ESP32 (MISO back) | the ESP32 ↔ M4 link |
| 11 | M_HB | in | heartbeat to the watchdog (R602) |
| 13, 14 | M_PWM_L, M_PWM_R | in | **motor-driver TX, front / rear** (M4 UART, inverted), to U1202/U1203 via R1533/R1535 |
| 16, 17 | M_SDA, M_SCL | I²C | the safety bus (U501, U1601, U1602, U1603, U1604), pull-ups to MOD_3V3 |
| 18 | M_NRST | both | H7 NRST through R1511 100R; feeds the NRST stretcher (U602) |
| 19 | M_BOOT0 | out | through the Ioff buffer U1503 and R1512 |
| 20 | M_STRAP | out | mode strap (R1510): reads "mode B" |
| 21 | M_START | out | the Start button's sense, through R1518 |
| 22 | M_CHG | out | CHARGER_PRESENT (with the proposal: HIGH = charger in **or** open wire) |
| 23, 24 | M_MB, M_PACK | out, analog | motor bus and pack, /15 |
| 26 | M_MODE | out | drive-mode jumper sense |
| 27, 28 | M_RB_L, M_RB_R | out | board-end PWM read-back (loose-pin check), unchanged |
| 29, 30, 32, 33 | M_WS1–M_WS4 | out | wheel sensors |
| 34, 35 | M_ATL_F, M_ATL_R | out | AT_LIMIT_N; gate on PERIPH_OK and BUS_GOOD_FAST (rule 15) |
| 37 | M_KBUF | out | K_BUF, "chain closed" (see below) |
| **38** | **M_PERIPH_OK** | out | **new:** PERIPH_OK |
| **39** | **M_K1_ALLOW** | in | **new:** high = allow K1; open or low = K1 drops |

No spare pin is left.

### Firmware's question: does pin 37 (K_BUF) show that motor power dropped?

**Partly.** K_BUF = K_SCH AND K1_ON AND ARMED_L (U717). K_SCH is a Schmitt copy of K1_SENSE, the divider on CHAIN_K, which is K1's pole-B contact output. So K_BUF falls when K1's contact opens, when the coil is off, or when the board isn't armed. It **does not** show the motor bus itself: when K_BUF falls, Q706 turns the contactor coil off at once, but the contactor takes its release time to open, and the bus then decays through the bleed in about 3 s. A welded contactor keeps the bus up indefinitely. For the motor supply, the M4 already has **M_MB (pin 23, MOTOR_POWER_SENSE, /15, analog)** and **BUS_GOOD_FAST (U1601 P11 on the safety bus)**. Use K_BUF for "K1 is out" and M_MB / BUS_GOOD_FAST for "motor power is gone".

### The arming interlocks and where each lives (new check_netlist rules guard the hardware ones)

| Interlock | Where it lives | Check |
|---|---|---|
| No arming with a **welded K1 pole B** | K_BUF needs K1_ON (coil sense U715/U716) and ARMED_L (U719), not just CHAIN_K (U717) | K_BUF rule, U_ARM rule |
| No arming with a **welded contactor** | Not hardware-blocked. Firmware sees the bus on M_MB (pin 23) with K1 off (rule 12), latches the fault and, with proposed rule 18, holds **K1_ALLOW low**, so even the Start button can't arm. The breaker stays the backstop | Firmware rule; K1_ALLOW rules |
| No arming with **K1 latched without Start** | ARMED_L is set only by START_GATE and cleared whenever K1_ON is low (U719) | U_ARM rule |
| No arming with a **stuck Start** | START_RAW (the button through opto U724 since MainBoardOptoInputs, and REMOTE_START through R769 + D725) reaches K1 only through U701's edge-triggered one-shot and U702 | Start-path rule; opto rules (a dead opto reads no Start) |
| No arming with the **charger in** | ~~Q704 in the coil chain, and CHG_OK_BUF in U702~~ **ChargerSoftware (Owner, 2026-12-30): firmware only as built** (ChargerFallback: Q704 DNP + JP701/JP702 bridged; the fallback build restores the hardware gate). The M4 reads CHARGER_PRESENT (M_CHG) and holds K1_ALLOW low; an open inhibit wire also reads "charger in". JP_CHG_OVR overrides it | the ChargerSoftware rules (no charger net in the coil chain or the Start logic; every firmware copy downstream of JP_CHG_OVR) |

### What each safety layer does and doesn't catch (H7Main; replaces the 2026-12-23 study's table)

| Layer | Catches | Doesn't catch |
|---|---|---|
| **E-stop button** (loop, K1 drop) | Anything, when a person presses it. Holds the robot stopped after release until a re-arm. A broken loop wire stops it too. | Nobody near it. A short across the loop wiring. The robot **coasts**: V1 runs in freewheel. A broken command wire to one motor driver (accepted gap). |
| **K1 latch** | Keeps every stop latched; no output can hold K1 on against an open loop (its coil's only supply is STOP_RET). | A welded pole B (ARMED_L covers that), a short across the loop. |
| **Re-arm** (the Start button, or the M4's REMOTE_START on U501 P4) | Edge-only: a stuck Start or a stuck REMOTE_START gives one attempt only. A held e-stop can't be overridden. | A re-arm someone shouldn't have made: no restrictions on it, by the Owner's choice. |
| **Watchdog** (U601) | M4 hung, crashed, rebooting or unpowered: K1 drops in ~0.15–0.5 s (jumper). | Firmware alive but commanding the wrong thing. |
| **NRST stretcher** (U602, Q727) | Any H7 reset, the Nucleo's button and ST-LINK included: K1 drops. | Firmware alive but wrong. |
| **K1_ALLOW** (Q729, pin 39; new) | The M4 deciding to stop (a latched weld, a lost gamepad, a fault): K1 drops at once, without waiting for the watchdog. An open, cut or unplugged line, or a powered-off H7, drops K1 too. Q729 open or G–S shorted: K1 can't arm (safe). | It can't stop a robot the M4 thinks is fine. It shares the M4 with the heartbeat, so it adds no independence from an M4 that runs but is wrong. **Its own faults, not detected in hardware:** Q729 shorted D–S, or the K1_ALLOW 3-pad (R781) fitted at A by mistake: K1_ALLOW silently does nothing (both A and B fitted is impossible: one footprint); R779 (pull-down) open: an open or unpowered line may leave the gate floating, so "an open line drops K1" is lost. The watchdog and the stretcher still drop K1 for a dead or resetting M4. Firmware's proof-test (rule 18) finds the first two. |
| ~~**Charger lockout** (Q704, window U802–U804)~~ **Firmware-only since ChargerSoftware (2026-12-30): see that section's table.** | ~~Arming with the charger plugged in. A broken or unplugged inhibit wire too.~~ | ~~A charger whose own inhibit contact fails open. A comparator or the AND stuck high. The resistive blind band.~~ |

### Rails next to the safety nets: what a short does (MainBoardMerge5 step 3, 2027-01-01; CheckStep3 MUST 2)

No rule keeps power rails away from the safety nets. R5 is a crosstalk rule (fast-edge aggressors against the guarded
nets), so it passing says nothing about a DC rail beside one. Step 4 plans a 0.3 mm rule with a test. Today:
- **3V3_PERIPH beside K_BUF:** 0.185 mm at C1703.1's pad (older), 0.20 mm along about 1.3 mm of H2's re-laid
  diagonal; 3.6 mm of 3V3_PERIPH track lies within 0.3 mm of K_BUF. **A short fails dangerous:** K_BUF (U717's
  push-pull output) is held high while PERIPH is on. That defeats the K1-coil weld check, the Start-press arming
  (ARMED_L) and the timer resets (KB_N); it keeps the drive-enable and break inputs armed, and M_KBUF and CHAIN_OK
  report "chain closed". **Still works:** the contactor and precharge are fed from CHAIN_K, so the e-stop and chain
  trips still drop the contactor in hardware (latent fault, not an immediate hazard). **[Added 2027-01-01, the
  lead, checked on the step 3 netlist and agreed with Firmware]** A heartbeat stop or K1_ALLOW low also still drops
  K1, and so the contactor, with K_BUF stuck high: K_BUF is U717's output and ~~feeds only inputs~~ **[Corrected
  2027-01-01, CheckJob0b MUST B2: it also powers U706 (PW_VCC, through R763 10k) and U720 (RDY_VCC, through R771
  10k), and it's U710's ~CLR]**. It isn't in K1's coil
  path (K1_COIL_LO → Q703 WDT_OK → Q727 STR_OK → JP701 → Q729 K1_ALLOW → GND) or on U601's inputs, and the
  contactor's coil is fed from CHAIN_K. U702's Start gate doesn't use K_BUF. **[Added 2027-01-01, job 0d: this paragraph and the block below
  describe the board before Q730. With it in, see "The fix" at the end of the block.]** **The hardware cost:** KB_N (Q723) stays
  low, so the CON_DLY and PRE_WIN timers aren't reset at disarm. ~~A re-arm could then close the contactor without the
  precharge delay~~ **[Corrected 2027-01-01, checked on the step 4 netlist: it depends on whether CON_EN has
  latched.]** CON_PRE = K_BUF AND CON_DLY (U705A), and CON_EN = CON_PRE AND (BUS_RDY OR CON_EN) (U722, U721), on
  always-on 3V3. With K_BUF stuck high, neither timer discharge works (Q724 and Q725 need KB_N high; D716/R753 dump
  TMR_RC into K_BUF, which stays high), and R717 (1M) keeps charging TMR_RC from K_BUF, so CON_DLY stays high and so
  does CON_PRE. ~~**If CON_EN was low** (the short came up while disarmed): the next arm loses only CON_DLY's minimum
  time; CON_EN still waits for BUS_RDY (U720: MOTOR_BUS_IN's divider R772/R773 against CHAIN_K's R774/R775, powered
  from K_BUF through R771), so the contactor still closes only onto a charged bus.~~ **[Corrected 2027-01-01,
  CheckJob0b MUST B2: wrong; see the block below.]** **If CON_EN was high** (the short
  came up while armed, or any arm has completed with it): nothing releases the self-hold at disarm, since CON_PRE
  stays high. The contactor drops only because CHAIN_K (K1 pin 9) loses power. At the next arm it closes as soon
  as K1 returns CHAIN_K (Q722 fed from CHAIN_K, gate pulled by Q721 from CON_EN through R735): **without CON_DLY and
  without the bus-ready condition**, onto a bus that may have bled down. So firmware must hold K1_ALLOW low once the
  fault has latched.
  - **[Corrected 2027-01-01, CheckJob0b MUST B2 (the checker's Part B, traced on the step 4 netlist). This replaces
    the "CON_EN was low" sentence above.] K_BUF stuck high: the full cost.**
    - **A stale BUS_RDY.** U720 is powered from K_BUF (R771), so it stays powered while disarmed, with CHAIN_K at
      0 V. BUS_RDY is high whenever the bus has any voltage, and once high, R776 (4.7M) holds ~42 mV on RDY_MB
      against RDY_CK's 0 V, more than the TLV7031's worst offset plus hysteresis, so it stays high after the bus
      bleeds to 0 V. After any completed arm, CON_EN stays set at disarm (deterministic). If the short came up while
      disarmed, U720's power-up state is undefined; if it starts high, CON_EN sets ~0.7 s later, while disarmed. The
      only safe case is U720 starting low on a fully bled bus with no arm since, and then no arm can close at all.
      **So "CON_EN was low" isn't safe either:** in practice the next arm closes the contactor with no CON_DLY and no
      BUS_RDY.
    - **Precharge dead.** PW_RC is charged from K_BUF (R736) and its resets (Q725 from KB_N; D724 into K_BUF) are
      both dead, so after the first window PW_END (U706) stays high, Q720 holds PRE_WIN low and Q709 never enables
      the precharge again. **So the latched close is always unprecharged:** 8.45 mF of power-board capacitance
      straight onto the pack, ~0.6–1.3 kA for ~1 ms (EST, the checker's; 3.65 J at 29.4 V). The LEV100's sheet
      isn't on file, so the weld risk isn't quantified; each event erodes the contacts.
    - **SW_24V's delay lost.** PRE_DONE's clear is U710's ~CLR, which is K_BUF, so it isn't cleared at disarm.
      SW_RC's dump (D718 → R754) needs PRE_DONE low, and Q718's hold needs PRE_WIN high (now stuck low), so SW_DLY
      stays high. SW_EN = SW_DLY AND MB_SEL (U705B), so at the next arm SW_24V (brakes, pump, GATE_12V) comes on as
      soon as Q_SW_K sees CHAIN_K and the bus is up: no ≥ 1.3 s delay, no "PRE_WIN ran and PD_OK". Q_SW_K still
      drops SW_24V at every disarm.
    - **Mode B:** firmware catches it at the first disarm after the short (DisarmPathCheck or check 5) or at idle
      (PA-KBUF), latches, and holds K1_ALLOW low, so K1 can't pull in and CHAIN_K stays dead; the contactor can't
      close whatever CON_EN says. It needs the module powered, Q729 not shorted and R781 at B (rule 18's proof-test),
      and it carries the accepted one-tick REMOTE_START race.
    - **Mode A: nothing catches it, and the first re-arm after a disarm is a full inrush.** R781 is at A (K1_ALLOW
      tied to 3V3); K_BUF's only readouts (KBUF_B on the unpowered U1505, CHAIN_OK on the expansion header) don't
      reach the ESP32, and nothing the ESP32 reads sees K_BUF or CON_EN. A weld is caught afterwards by rule 12
      (the bus stays up after the next disarm), which stops re-arming but can't take power off the bus; with K_BUF
      still stuck, DRV_RUN stays true on the live welded bus.
    - **A second, independent way to the same close: the K_BUF–CON_G spot,** 0.214 mm at (147.80, 181.61). A short
      there puts K_BUF's 3.3 V on Q706's gate (VGS(th) 1–2.5 V), so the contactor closes whenever K_BUF is high,
      with no CON_EN at all. It's first on the rail-gap fix list (job 0c).
    - **The fix (the lead's decision, option (c)):** an N-FET in series with Q723's source, gated by K1_ON, so
      KB_N = NOT(K_BUF AND K1_ON): at every coil-off both timers reset even with K_BUF stuck. ~~It goes in with job 0d
      (this note is updated when it lands).~~ **[Updated 2027-01-01, job 0d: it's in.]** Q730 (Q_KB_ARM, Q723's
      60 V SOT-23 line) sits between Q723's source (new net KB_S) and GND, gate K1_ON, with R782 (1M 0603) pulling
      its gate to GND beside it. U722's spare third input (pin 6) moved from 3V3 to K1_ON too (option (a), the
      checker's "free second clear"), so CON_EN = CON_PRE AND K1_ON AND (BUS_RDY OR CON_EN).
      - **Why (a) as well:** with (c) in, it's safe. At an arm, K1_ON rises ≤ 7 ms before CHAIN_K, but CON_EN still
        waits for CON_PRE, whose timer (c) has just reset, so it can't set before CON_DLY (≥ 0.63 s). At coil-off
        it clears CON_EN directly, without waiting for Q724, U713 and U705A. On a healthy board K_BUF high means
        K1_ON high, so nothing changes. Alone, (a) wasn't a fix (the checker's B.4); with (c) it's a second,
        independent clear. **Its cost:** an open U722.6 trace floats an LVC input (like any open logic trace);
        stuck low, the contactor can't close (safe); on 3V3, today's behavior.
      - **What each new part does when it fails:** Q730 shorted, or KB_S shorted to GND: today's behavior (latent;
        the bring-up proof below catches it on the first board). Q730 open, or its gate branch open (R782 holds the
        gate low): KB_N always high, both timers held at 0, so the contactor never closes, PRE_WIN never ends and
        SW_24V never comes on: it can't drive, safe and obvious. R782 open: the gate still follows U716's
        push-pull output; only an open K1_ON branch then floats it (not detected).
      - **Still on K_BUF after the fix:** U706's and U720's supplies, U710's clear, Q726 (the bleed's KOFF) and the
        DriveEnable inputs. None closes the contactor or SW_24V on its own. The K_BUF–CON_G spot above is a
        copper short, not this latch; the fix doesn't cover it.
      - **Proof:** check_netlist pins the topology (Q723: gate K_BUF, drain KB_N, source KB_S; Q730: gate K1_ON,
        drain KB_S, source GND; KB_S only those two pins; one 1M from K1_ON to GND; U722 = CON_PRE AND RDY_OR AND
        K1_ON), and test_pin_rules breaks each on purpose (Q730 bypassed, Q723's source back on GND, Q730's gate on
        K_BUF or K1_ON_N, R782 missing, U722.6 back on 3V3). On the board, the bring-up proof below.
      - **On the board (job 0d):** Q730 at (76.50, 97.75) board mm, R782 at (76.50, 95.00), both in the K1
        cluster's west side, not beside Q723: the free spot east of Q723 was boxed in by CK_DIV60's F.Cu diagonal,
        CHAIN_K and PACK_PROT's 2 mm B.Cu run. So KB_S runs ~35 mm (4 vias) from Q723.2, and K1_ON gains ~38 mm
        (7 vias), most of it the U722.6 branch. K1_ON keeps the 0.3 mm rail gap (no new spot) and, being high-Z
        under R3 with R782's 1M, 1.0 mm from Power-class copper **[Corrected 2027-01-02, job 0d.3b, CheckJob0d3: still
        true, but at fb4ab96 K1_ON was 0.182 mm (F.Cu) and 0.197 mm (B.Cu) from K1_COIL_HI. Job 0d.3b cleared both;
        K1_ON is now a WIDEGAP G net]**. KB_S isn't a guarded net: shorted to a rail it
        holds KB_N high (no arm: safe) **[Corrected 2027-01-01, job 0d.3, CheckJob0c0d NIT 2: true parked only.
        Armed, Q730 is on, so KB_S shorted to 3V3 shorts 3V3 to GND (an overload). KB_S now keeps 0.3 mm from the
        U722.5 3V3 via.]**; shorted to GND it's today's behavior. U722.5's own 3V3 stub and via moved
        0.275 mm south, to keep 0.3 mm from pad 6.
      - **[Added 2027-01-01, job 0d.3: no single short may hold K1 allowed (Wags, CheckJob0c0d MUSTs 1-4).]**
        - **RAILGAP:** 34 spots are cleared, with no new or worse spot **[Corrected 2027-01-02, job 0d.3b, CheckJob0d3:
          true for RAILGAP and the EXTRA lists only. Job 0d.3 also made close spots those lists didn't hold: START_GATE
          and START_PULSE 0.192 mm from START_CHG_SEL, K1_ON 0.182 mm from K1_COIL_HI, and push-pull nets side by side
          at the Start and coil-drive nets. Job 0d.3b cleared them (below)]**. RAILGAP is now 93 spots + 3 waived (was
          127 + 3). 26 are the rows on K1's coil path, allow logic and start path: K1_ALLOW and K1A_H7 (its mode B
          node), WDT_OK, STR_OK, STR_IN, K1_Q4, K1_COIL_HI, K1_HOLD, QST_G, START_GATE and START_PULSE. 3 more are
          K_BUF against CON_G, CON_PG and OPT_B. The last 5 went as a side effect: K_BUF ×3, H7_NRST and
          START_GATE_N. Two of them fed K1 from the pack past the e-stop loop: K1_COIL_HI–SW_G
          at D702, and K1_HOLD–PACK_PROT at K1.8.
        - **New rule, WIDEGAP** (`rail_rule.py`, a standing gate_check row, baseline 0). Each class keeps 0.3 mm:
          - **S:** K1_COIL_LO and K1_Q2–K1_Q4 from every net that could sink the coil current (all but GND, OPT_B
            and the chain's own next node).
          - **D:** the heartbeat nets (H7_HB, HEARTBEAT_SEL, WDT_B, WDT_AC, M_HB) from every clock and data line.
          - **G:** WDT_OK, STR_OK and K1_ALLOW from every push-pull output net (`Scripts/pushpull_nets.txt`, made
            from the netlist).
          - At 99ce0f0 it found S 33, D 8 and G 5 spots; now it finds 0. The router keeps all three bands.
        - **How:** the cluster from Q703 to Q729 was rerouted, coil chain first. K1_Q4 and K_BUF hop under H7_NRST on
          B.Cu (two vias each), and some short moves cleared the rest. STR_IN's via moved off R613. At DIS_D's
          corner, K_BUF's crossing was lifted north so TMR_HI, BUS_GOOD_BRK and CON_DLY each have their own lane,
          which keeps R3 (high-Z copper 1 mm from Power copper) and R2 (K_BUF's B.Cu over solid In2) at 0. No part
          moved except D2130 (0.04 mm). No board area, layer, part or fab-class change.
        - **Left, not a K1 gate:** 16 K_BUF-to-rail spots (MOD_VIN and MOD_PG first). Stuck high, they hold
          Q_KOFF's bus bleed off and make PE6 read "armed" after K1 drops; Firmware refuses to arm on that mismatch.
          Also left: K1A_H7 beside H7_HB, 13 places at 0.18–0.27 mm. A short there corrupts the heartbeat (U601
          times out, K1 drops) or the K1-state sense, and Firmware should catch both. Both are queued for job 0d.4,
          with the five new safety nets. **[Corrected 2027-01-02, job 0d.3b, CheckJob0d3: the five are RS_D, START_RAW,
          QST_G, DSE_INT and SW24_BUF (QST_G is already on SAFE_HIGH). The K1A_H7–H7_HB mechanism was wrong: M_HB and
          M_K1_ALLOW are both H7 pins behind 330R, so a short holds the node at 1.65 V whenever they differ and K1_ALLOW
          chatters 0 to 1.65 V at the heartbeat's rate. K1 releases only because its coil current decays within the
          10 ms low half (EST). Job 0d.3b cleared all 13 (WIDEGAP A, with PUSH_PULL following the 330R links). The
          K_BUF-to-rail rows stay queued for 0d.4.]**
        - **Kept, not a board change:** the STR_IN–3V3 bridge risk at U602's pin pitch (waived). It's a latent loss
          of the stretch layer, not a K1 hold: Q703 and Q729 still drop K1. It's first on the inspection list, and
          BUC 16 and step 5.4 test it.
        - Screen, net lists and rows: Reports/2027-01-01-MainBoardMerge5-Job0c0d.md, job 0d.3.
      - **[Added 2027-01-02, job 0d.3b: every single short on fb4ab96's screen cleared, except pin pitch (Wags's
        single-short rule; the screen report and CheckJob0d3).]** **[Corrected 2027-01-02, job 0d.3c, CheckJob0d3b
        section 7: true for that screen's list, but the passes made new close spots (about 35 pairs under 0.3 mm on
        the changed nets, among them ONB_OK–CHG_INV, ONB_OK–MOTOR_BUS and KB_S–KB_N), and a fresh screen of dde0e62
        found 23 charger-line rows. Job 0d.3c, below, clears or explains each.]**
        - **Counts:** RAILGAP 71 spots + 4 waived = 75 rows, the new baseline (fb4ab96 under this job's rules: 102 + 4).
          WIDEGAP 0 open and 6 waived (fb4ab96: 127 open). Of the screen's 72 tier-1 and tier-2 spots, 68 are at
          0.3 mm or more and the 4 left are U602's pin pitch. The 6 damage paths (K1_COIL_HI against DRV_RUN,
          PR_PWML_G, PR_PWM_R and SW_EN; STOP_RET against CON_LSG and ESTOP_SENSE) are 0.307 mm or more.
        - **The gates see it:** `Scripts/hand/job0d3b_recall.py` finds all 72 spots on fb4ab96 with today's rules,
          and 4 (the waivers) on this board.
        - **New in `rail_rule.py`:**
          - LINKS: 0R parts and bridged jumpers join nets (STR_IN = H7_NRST, K1A_H7 = K1_ALLOW, MB_CMP = MB_SEL,
            CHG_E = CHARGER_PRESENT, K1_Q3 = K1_Q4, START_CHG_SEL = 3V3, WSn_FBT = WSn_LDO). Every list is closed
            over them.
          - PUSH_PULL follows series resistors (H7_HB, K1A_H7, SW_RST and the like); a missing
            `pushpull_nets.txt` is an error.
          - WIDEGAP classes A (K1_ALLOW's node), P (K1_COIL_HI, K1_HOLD), Q (Q702's gate), T (START_DB, START_RAW),
            R (one-shot RC nodes), N (H7_NRST against push-pull) and X (STOP_RET against all but GND;
            CHARGER_PRESENT against GND; KB_S; K1_Q3–K1_Q4 for the fallback build). A waived spot passes only if
            WIDE_WAIVED_OK lists its part and pins.
          - test_railgap has 127 cases, including the checker's missed mutants m4, m7, m8, m10 and m11.
        - **The waivers (pin pitch; no copper of ours in the gap):**

          | Part, pins | Nets, gap | Layer it defeats | What still drops K1 | Inspection |
          |---|---|---|---|---|
          | U602.5–6, U602.7–8, U602.1–2 | STR_CX–STR_Q, STR_RC–3V3, STR_IN–3V3; 0.150 mm | The NRST stretch, silently | Q703, Q729, the e-stop loop | 10× visual; BUC 16 / step 5.4 (stretch 0.29–0.50 s) |
          | U719.5–6, U719.6–7 | K1_ON–ARMED_L, K1_ON–START_GATE_N; 0.150 mm | The ARMED_L latch: a bridge loses the latch's need for a fresh Start after K1 drops (5–6), or leaves K1_ON at a fought mid level (6–7, EST) | The coil path doesn't read U719: Q703, Q727, Q729 and the e-stop loop all still drop K1 | Visual inspection (no bring-up step tests the latch by name) |
          | U719.7–8 | START_GATE_N–3V3; 0.150 mm | None: the latch can't be preset, so no arm (fails safe) | — | Visual |
          | U601.2–3 | WDT_B–3V3; 0.150 mm | None: U601 times out (fails safe) | — | Visual |
          | U1502.9–10 | CHG_E–GND; 0.250 mm | Reads "no charger" | Firmware's backstop (rule 20) | Visual |
          | JP801.1–2 | CHARGER_PRESENT–GND; 0.300 mm (the jumper's own pads, made to be bridged) | As U1502.9–10 | The backstop | Every board: fully open or fully bridged |
          | JP701.1–2 | K1_Q3–K1_Q4; 0.300 mm | As built none (one node); in the fallback build, Q704 (the hardware lockout) | — | The fallback's own "cut it and check it reads open" |

          *[Corrected 2027-01-02, job 0d.3c, CheckJob0d3b section 7: U719.7–8 split from the latch pins (it fails
          safe); JP801 and JP701 added; the "U_ARM bench test" named before doesn't exist in the procedure.]*

          None can close inside today's limits: a wider-pitch U602 is a new part and still under 0.3 mm (EST).
        - **Parts moved:** R731 (+0.03, +0.2 mm) and R760 (−0.15, −0.2 mm), each within its own spot. No board area,
          layer, part, fab-class or cost change.
        - **Measured exactly, and also on fb4ab96:** H7_HB–SENS_FUSED 0.184, K_BUF–3V3_PERIPH 0.185 (9 hits),
          NRST_PULL–3V3 0.205. Still queued for 0d.4: the 16 K_BUF-to-rail rows and the five nets to SAFE_HIGH.
        - Details, gate results and every step: Reports/2027-01-02-Job0d3b.md and
          `Scripts/hand/job0d3b/steps_after_c.txt`.
      - **[Added 2027-01-02, job 0d.3c: the charger line (a fresh screen of dde0e62, 23 rows) and CheckJob0d3b's
        MUSTs, cleared to 0.3 mm, measured with KiCad's collide.]**
        - **The rule:** WIDEGAP class C (`rail_rule.py`), in the gate from now on.
          - C_ANALOG (CHG_INH_RAW, CHG_INH_N) against every net but GND, each other and the 3.3 V rails: a
            mid-level source sits inside the "no charger" window and fools every copy, CH6 included.
          - C_LOGIC (CHG_VLO, CHG_NOT_IN, CHG_OK, CHG_INV, CHARGER_PRESENT, CHG_E) against the rails and push-pull outputs.
          - C_LOW_NODE (CHG_INV, CHARGER_PRESENT, CHG_E) and CHG_VLO, the nodes a low fools, against every net
            (GND, outputs, dividers, pulls), less their own node and 3V3. This is CheckJob0d3b MUST 4: class X held
            CHARGER_PRESENT only from GND.
          - Exempt by name, with reasons: 3V3 on the nodes where high reads "charger", CHG_VLO–3V3 and CHG_VLO–CHG_VHI
            (R805's ends: the window collapses and fails closed).
          - The router draws the new bands (route_board's RG bits are now 40, in uint64 grids).
        - **Tests:** test_railgap 163 cases (cases 73–79: every C subclass with a planted spot and a mutant; case
          68 now loops over a fixed list of the five heartbeat nets, so it kills m10). test_gates 21 cases (19: a
          divider planted beside CHARGER_PRESENT fails the widegap row; 20: its mutant; 21: the waiver count).
        - **The gate table:** a new row `widegap_waivers` pins WIDE_WAIVED_OK at 10 entries (CheckJob0d3b SHOULD 3).
          The three new waivers are U1502.8–9 and U504.14–15 and .15–16, each a part's own pins with none of our
          copper in the gap:

          | Part, pins | Nets, gap | Layer it defeats | What still catches the charger | Inspection |
          |---|---|---|---|---|
          | U504.14–15 | MODEM_PWRKEY–CHARGER_PRESENT; 0.250 mm | Both CHARGER_PRESENT copies follow U504's own P11 output: "no charger" while it's low | The CH6 backstop (rule 20) | Magnified visual, every board |
          | U504.15–16 | CHARGER_PRESENT–CHG_WIRE_OK; 0.250 mm | None alone: CHARGER_PRESENT follows CHG_WIRE_OK, high ("charger") with the wire good, so it refuses. With an open wire it reads "no charger" | The backstop (CH6 or CHG_WIRE_OK low) | Magnified visual, every board |
          | U1502.8–9 | CHG_B–CHG_E; 0.250 mm | 3Y drives its own 3A: CHARGER_PRESENT latches at its power-up state on both copies | The backstop | Magnified visual, every board |
          | U601.5–6 | WDT_OK–WDT_CX; 0.150 mm (no class holds it) | The watchdog one-shot: undetermined (Cext) | Q727, Q729 and the e-stop loop still drop K1 | Visual |
          | U701.5–6 | START_PULSE–ST_CX; 0.150 mm (no class holds it) | The edge-only Start: undetermined (Cext) | Q703, Q727, Q729 and the e-stop loop still drop K1 | Visual; a power-on check that START_PULSE idles low |

        - **Board:** every charger spot is 0.3 mm or more (WIDEGAP 0 open, 9 waived, 0 failing; RAILGAP 71 + 4, new
          or worse 0). CheckJob0d3b's MUSTs: ONB_OK–CHG_INV 0.309, ONB_OK–MOTOR_BUS 0.308, KB_S–KB_N over 0.34. The
          triage fixes: PW_END–PW_VCC, DISP_CS–NUC_VIN at L2101, CMP_ON–CON_PRE, MB_CMP–CON_DLY, ARMED_L–K_BUF,
          DRV_RUN–ONB_OK and –PERIPH_EN, CHARGER_PRESENT–MOD_PG and –GPS_TX, all 0.3 mm or more. The three acute
          joints (HOLD_CH, ATLR_B, K1A_H7) are gone.
        - **Still under 0.3 mm on the changed nets, judged not a safety or damage spot** (the report gives each): GND
          on nets where low is safe (CHG_OK, ONB, ONB_OK, BUS_GOOD_FAST, CHG_INH_N, DRV_RUN, KB_S); CHARGER_PRESENT–3V3
          0.240 (exempt, fails closed); DIS_G's run (0.175–0.195, as dense at fb4ab96); nets whose parts are all DNP
          (EN_PULSE, CON_AUX). For the screener: K1_SENSE (U703's input, K_SCH's source) against MOD_3V3 0.183 and
          CON_DLY–3V3 F.Cu 0.187, both at fb4ab96 already; DISP_CS–NUC_VIN 0.200 at C2105.1 (the same at fb4ab96),
          boxed in by H7_NRST's class N run; ST_CX's own track 0.180 from U701.5 (the same two nets as the pin pair).
        - **Protected and rule checks:** MOTOR_BUS is byte-identical to dde0e62 again (an early autofix pass had
          jogged it 0.011 mm; PACK_PROT keeps its 0.018 mm jog). CHG_INH_RAW's vias are 1.0 mm from power copper
          (R3; MDD_N moved 0.125 mm east to make room), and no via touches an SMD pad (VIP).
        - **Parts moved:** R804 0.2 mm down, within its spot. Ten vias went from 0.6 to 0.45/0.2, a size the board
          already used 1862 times (1872 now). No board area, layer, part, fab-class or cost change.
        - Details, gate results and every step: Reports/2027-01-02-Job0d3c.md and `Scripts/hand/job0d3c/steps.txt`.
  - **[Corrected 2027-01-01,
  CheckStep4V2 MUST 1: S-PT-3 refuses the arm; it doesn't latch.]** The faults that latch are PA-KBUF, checks 1
  and 5, and DisarmPathCheck; each clears only by a Start, and only while PE6 reads low.
  **Firmware:** **[Corrected 2027-01-01, CheckStep4Plan MUST 1: the step 3 text said only a pre-arm check
  watches PE6. That was wrong; the lead was right. Updated twice the same day: with Firmware's check of its code
  (BoardV1Mdds30 fb32fe3), and (CheckStep4V2 MUST 1) with the definitions the lead since agreed with Firmware.]**
  Sources: the Firmware answers, `Jobs/2026-12-RobotBoard/Research/2026-12-31-FirmwareSafetyLoopAnswers.md`
  (ElectricalTeam notes; short answer 1 and answer 3's latch list); Firmware's code at fb32fe3; and the lead's
  agreement with Firmware (the lead's `Updates/2027-01-01.md`). What catches a K_BUF held high:
  - **In code today (fb32fe3):** DisarmPathCheck, at every planned disarm. PE6 must read LOW within 10 ms of
    K1_ALLOW going low (EXTI6 timestamp), or within the heartbeat window (250 / 400 / 750 ms by jumper) on the
    heartbeat leg. If not, the fault latches. So a stuck-high K_BUF is caught at the next planned disarm.
  - **[Corrected 2027-01-01: in code since BoardV1Mdds30 bdf36b7 (merged 2027-01-01; Reviewer approved bf74fac,
    MergeCheck PASS). Was "built on Firmware's KBufStuckChecks branch, in review, not merged".]** In code, bdf36b7:
    - **checks 1 and 5, all the time, an immediate cut, latched:** check 5 latches PE6 HIGH with P7 HIGH (coil
      off); check 1 latches PE6 HIGH with P2 LOW, gated on M_PACK ≥ 15 V (skipped, not passed, while PERIPH is off).
      Each needs two fresh reads in a row;
    - **PA-KBUF, the pre-arm PE6 level check.** It runs only when the board isn't armed, the arm sequencer is Idle,
      there has been no raw (undebounced) PD0 high and no REMOTE_START in the last 200 ms, and PERIPH_OK is
      confirmed plus a 50 ms settle. If PE6 then reads HIGH on two fresh reads, it refuses the arm and latches.
      While Idle, no arm (local or remote) and no heartbeat start until two clean PA-KBUF reads.
    - **Clearing:** PA-KBUF and checks 1 and 5 clear only by a Start, and only while PE6 reads LOW.
  - **S-PT-3, the break proof** (2026-12-23; the H7 break section below): with K_BUF low, clear B2IF on TIM1 and
    TIM8, and both must read set again. **On-board PWM mode only.** It refuses the arm; it doesn't latch. It counts as
    "n/a" only on a clean MDDS30 read. On-board PWM mode refuses every arm until the TIM1/TIM8 proof lands.
  - **Which rails a pre-arm check can see:** only those on then: 3V3 and MOD_3V3, and 3V3_PERIPH (PA-KBUF waits for
    PERIPH_OK), but **never 3V3_MOTOR**, which comes from MOTOR_BUS and is down before arming. EXP_3V3: not traced
    (OPEN).
  - **Known gaps:** ~~a re-arm after the disarm, until firmware latches the fault: the timers weren't reset (KB_N held
    low), so the contactor could close without the precharge delay;~~ **[Corrected 2027-01-01, job 0d: ~~closed in
    hardware~~ [Corrected 2027-01-01, job 0d.3, CheckJob0c0d item 1:] closed in hardware for K_BUF stuck high
    alone (Q730: schematic 2406cc7, board ead68d7). KB_N now goes high at every coil-off, so the timers reset even
    with K_BUF stuck. It reopens with a shorted Q730 (latent after the first board's bring-up proof), and the
    K_BUF–CON_G copper spot was a separate path to the same close (cleared in job 0d.3).]** the hardware effect until firmware reacts (at
    an e-stop, DRV_RUN and the H7 break don't act; the contactor, fed from CHAIN_K, still drops it, and checks 1
    and 5 act in about 40 ms); **the residual race, accepted:** a remote re-arm in the same 10 ms tick as PE6 rising
    can leave REMOTE_START high for one tick before checks 1 and 5 cut; ~~until KBufStuckChecks is merged, only the
    disarm test~~ [Corrected 2027-01-01: merged, bdf36b7]; **in
    MDDS30 mode, PA-KBUF is the only pre-arm catch** (S-PT-3 doesn't run there); a welded pole B plus this short
    (the contactor stays fed; firmware can only hold MOE and DRIVE_EN off); **mode A**, where nothing reads K_BUF;
    and pack-voltage shorts, where parts are damaged and the outcome can't be predicted. **Bring-up:**
    BringUpChecks 13 now scopes K_BUF through 20 Starts and disarms.
- **HOLD_IN:** 0.155 mm from a MOD_VIN via (pack voltage) and 0.163 mm from a 3V3_PERIPH via. **A short to either
  sticks DRV_HELD high:** the bus bleed stays off (Q728) and the DRV_HELD input to EN_A stays true. MOD_VIN would also
  kill U1702 and probably U1703 (inputs rated to 7 V). Commissioning test 49 ("DRV_HELD stuck high") runs on the first
  board only. **[Added 2027-01-01, CheckStep4Plan nit 5]** Test 49 is a design proof (it shows the circuit reacts),
  not a per-board test: it won't find a short on a later board or one that grows in the field.
- **[Added 2027-01-01, CheckStep4Plan nit 6] The pack-voltage spots (fixed first in step 4):** K_BUF–MOD_VIN
  0.183 mm; HOLD_IN–MOD_VIN 0.155 mm; H7_NRST–MOD_VIN 0.200 mm (at Q1501.3); ESTOP_OK–MOD_VIN 0.190 mm; DRV_RUN–MOD_VIN
  and –MOD_FUSED, 0.181–0.191 mm (four spots); K1_HOLD–PACK_PROT 0.292 mm (at K1.8, B.Cu). "Kills U1702 and probably
  U1703" understates a MOD_VIN short: up to 29 V into an LVC input can back-feed its 3.3 V rail through the clamp
  diodes, so the damage isn't local to the part.
- **The full list, and the rule (step 4 job 0, 2027-01-01):** RAILGAP in check_routing (`Scripts/rail_rule.py`,
  self-test `Scripts/test_railgap.py`). 35 safety nets held 0.3 mm from every rail, and 6 stuck-low nets held 0.3 mm
  from GND, on all four copper layers. **[Added 2027-01-01, job 0b, CheckStep4V2 MUST 2]** "Rail" includes nodes that
  aren't supplies but are as stiff once shorted: the zener-clamped P-FET gates (MOD_PG, CON_PG, SW_G, PS_G, RP_GATE,
  PRE_G, TRK_PG, SV_G, BRK_PG) and their drivers' drain nodes, the coil clamp nodes, the buck SW and BOOT nodes,
  ARM_A and TRIP_A (10k from 24 V), PRE_ON and SW_ON_K, and the wheel-sensor WSn_FBT and WSn_SIG. The list test
  fails on any net on a regulator's SW or BOOT pin or joined to a rail through a zener or 100k or less, unless it's
  listed or exempt with a reason in `rail_rule.py`. Logic-rail pull-ups (64 today) are exempt by one written rule:
  a decision for the lead. K1_HOLD and K1_COIL_HI are held against every rail above a logic level.
  **[Added 2027-01-01, job 0c, CheckJob0b MUST A1]** The list test also follows FET and BJT channels, LEDs and opto
  LEDs (plain diodes forward only), starts from the guarded nets that carry 24 V (QST_G, K1_COIL_HI, K1_HOLD) as
  from a rail, and counts a logic rail through 1k or less as a rail. That adds CON_GH, CON_G, BRK_HSD, BRAKE_G12,
  BRAKE1–4_G, PS_TOP, PRE_DRV2, SW_DRV2, QST_DRV, TRIP_K, OPT_A, OPT_B (pack, 24 V or 12 V) and PERIPH_QOD,
  TFT_BL_OUT and the five LED drive nodes (BMP1/2, ES, SS, ST _LED_D, 330R from a logic rail). 58 logic-rail
  pull-ups remain. The baseline is 128 rows: 125 spots (113 stuck high, 12 stuck low) and 3 waived. **[Corrected
  2027-01-01, job 0d.3: now 96 rows, 93 spots (82 stuck high, 11 stuck low) and the same 3 waived. K_BUF–CON_G is
  cleared.]** **[Corrected 2027-01-02, job 0d.3b, CheckJob0d3 NIT 5: job 0c's count was 130 rows, 127 spots (115
  stuck high, 12 stuck low) and 3 waived. Job 0d.3b's baseline: see "Job 0d.3b" under the safety rules.]** **The worst spot
  on the board is K_BUF–CON_G, 0.214 mm at (147.80, 181.61):** a short puts K_BUF's 3.3 V on Q706's gate (VGS(th)
  1–2.5 V), so the contactor closes whenever K_BUF is high, with no CON_EN, CON_DLY or BUS_RDY. It's first on the
  fix list, with DRV_HELD–TRIP_K (0.188 mm at D714.1, 0.284 mm at Q715.3) and K_BUF–OPT_B (0.185 mm at R763.1) and
  DRV_RUN–OPT_B (0.222 mm, B.Cu, (141.62, 154.78)).
  It's a count gate: the 99 spots at 0846f3d are listed in
  `Scripts/railgap_baseline.tsv` (and `Exports/RobotBoardV1-MainBoardMerge5-Step4-2027-01-01-railgap.tsv`); a job may
  clear spots, never add one. **[Corrected 2027-01-01, job 0b, CheckStep4V2 MUST 3: the baseline is now 120 spots
  (108 stuck high, 12 stuck low) plus 3 waived spots, 123 rows, all gated alike; the list below replaces the old one,
  which waived pairs whose pads are 0.3 mm or more apart.]** **Waived (pin pitch, adjacent pins on one part whose
  own pads are under 0.3 mm apart, and only down to that gap):** WDT_B/3V3 at U601.2/3, STR_IN/3V3 at U602.1/2 and
  START_GATE_N/3V3 at U719.7/8, each at 0.150 mm, the VSSOP/TSSOP pads' own gap. These are the likeliest solder
  bridges; an assembly inspection should look at them. **[Added 2027-01-01, CheckJob0b NIT 6] What each bridge
  does:** **U602.1/2, STR_IN to 3V3: no falling edge, so the NRST stretcher is silently lost in mode B. It's first
  on the assembly inspection list.** U601.2/3, WDT_B to 3V3: no edges, so the watchdog times out and K1 drops
  (safe). U719.7/8, START_GATE_N to VCC: it can't arm (safe). **Now counted as spots, not waived:** K_BUF/3V3 at U717.4/5
  (0.188 mm) and U710 (0.189 mm); K_SCH/3V3 at U703.5 (0.216 mm); ESTOP_OK (0.201 mm) and HOLD_IN (0.163 mm)/3V3_PERIPH
  at U1702; DRV_RUN/3V3_PERIPH at U1706.5 (0.200 mm); STR_IN/MOD_3V3 (0.204 mm) and H7_HB/MOD_3V3 (0.185 mm) at
  R613.3; CHARGER_PRESENT/GND at JP801.1/2 (0.195 mm: tracks and a via at JP801's pads, closer than its 0.30 mm pad
  gap; JP801 bridged is the designed override, but a short there is the override on by accident); START_GATE_N/3V3
  at U719.8 (0.261 mm, the part of the run past the waiver zone).
  Not waived, counted as spots: K1_ALLOW/3V3 at R781.1 (0.231 mm: the K1_ALLOW track passes R781's 3V3 pad, more
  than 0.4 mm from its own pad) and K1_HOLD/PACK_PROT at K1.8 (a PACK_PROT track past the relay pin).
- **The gates (job 0b, 2027-01-01, CheckStep4V2 MUST 4 and 5):** a matched spot also fails if its gap shrinks by
  more than 0.005 mm, it gains hits, or its box grows by more than 1 mm. **[Added job 0c, CheckJob0b MUST A2]**
  Matching is one-to-one, nearest first: a baseline spot matches at most one spot, so clearing one spot doesn't
  pay for a new one near another of the same pair. Every step-4 job's gate table is
  `Scripts/gate_baseline.tsv`; `python3 Scripts/gate_check.py <log prefix> [--full]` checks each row against the
  job's logs and exits 1 on any miss. `Scripts/copper_diff.py <before> <after> --allow=<nets>` compares tracks, arcs,
  vias, pads, footprints and zone fills, and fails on any other net or any moved part. `Scripts/test_gates.py` is
  their self-test (a moved part, a new spot and a worse spot each fail).
  **[Added job 0c, CheckJob0b NITs 1–5]**
  - copper_diff also hashes each pad's real copper shape on each copper layer (so a roundrect ratio counts), the
    pad's and each via's unconnected-layer setting, footprint copper graphics (JP701's and JP702's bridges) and
    board copper shapes.
  - `--allow=<nets>` lets a net's tracks, vias and fills change. `--allow-fills=<nets>` lets only its fills change,
    so a GND fill shifted by a job's new copper can't hide a changed GND track.
  - Every log a gate reads must end with the board's stamp (`BOARD sha256=<first 16 hex> commit=<id>`), and
    `gate_check --board=<file>` refuses a log whose stamp isn't that file's. A log from another board fails.
  - DRC lib_footprint_mismatch is gated (19, no more).
  - LOGIC_PULL_EXEMPT no longer exempts a net held only by a pull. K1_ALLOW, K1A_H7, M_K1_ALLOW, HOLD_RC, HOLD_CH
    and MB_SEL are counted against every logic pull that can move them (the list test's 58). That added two spots:
    K1A_H7–N_I2C2_SDA (0.196 mm) and K1_ALLOW–MDDS_OE_N (0.185 mm, Q729.1). **Known limit:** the router's band
    doesn't model these pairs; the count gate catches any new one.
- **Caught by:** a bare-board short would be caught by the fab's electrical test (ASSUMED flying-probe; not confirmed
  for this order). Vias are tented both sides. A field short (moisture, dirt) isn't caught by anything on the board.

### Firmware rules added (TO AGREE with Firmware; rule 20 agreed for the ESP32 2026-12-31, M4 code and bench test open)

**Source for what firmware checks (added 2027-01-01, CheckStep4Plan MUST 1):** the Firmware answers,
`Jobs/2026-12-RobotBoard/Research/2026-12-31-FirmwareSafetyLoopAnswers.md` (ElectricalTeam notes, tied to cff772c): DisarmPathCheck's windows (short
answer 1, the path table) and the latch list (answer 3, checks 1–6). Read it before writing what firmware does or
doesn't catch. It asks for a re-check of two lines once the charger change (Q704, JP701/JP702) is in. What is in
code, and what is only agreed, comes from Firmware (their check of BoardV1Mdds30 fb32fe3, 2027-01-01: the disarm
windows are in code; **[updated 2027-01-01, CheckStep4V2 MUST 1]** checks 1 and 5 and PA-KBUF are built on Firmware's
KBufStuckChecks branch, in review, not merged). **[Updated again 2027-01-01]** Checks 1 and 5 and PA-KBUF are in code
since BoardV1Mdds30 bdf36b7 (merged; Reviewer approved bf74fac, MergeCheck PASS).

18. **K1_ALLOW (pin 39):** drive it high only while the M4 allows K1; drive it low for any latched fault (a weld included). It's push-pull from the M4; the board pulls it low. **Proof-test (checker fix 4):** at each planned disarm, drop K1 with K1_ALLOW first ~~and confirm the coil sense falls (U501 P7 K1_COIL_SENSE, or K1_ON) within a set time; if it doesn't, latch a fault (Q729 shorted or R781 fitted at A)~~. **[Corrected 2027-01-01, CheckStep4Plan MUST 1: aligned with the Firmware answers' path table (`Jobs/2026-12-RobotBoard/Research/2026-12-31-FirmwareSafetyLoopAnswers.md`, short answer 1). "The coil sense falls" was loose: P7 rises when the coil goes off, and K1_ON reaches no MCU pin, only through K_BUF.]** Then, from PE0 going low: **K_BUF on PE6 LOW within 10 ms** (the EXTI6 timestamp), **P7 HIGH (coil off) within 50 ms**, **P2 LOW (contacts open) within 100 ms**. On the heartbeat-only leg, PE6 LOW within 0.40 / 0.25 / 0.75 s of the last heartbeat rising edge (jumper 1-2 / 2-3 / off), then P7 and P2 as above from PE6's fall. If a window passes, latch the fault and finish the disarm with the other path. **[Corrected 2027-01-01, CheckStep4V2 MUST 1]** A missed PE6 or P7 window means the coil path didn't open (Q729 shorted or R781 fitted at A; U601 stuck or Q703 shorted); a missed P2 window is a weld. **Restart:** raise K1_ALLOW again only once P2 reads LOW and P7 HIGH. **No glitches (nit 12):** a low pulse on pin 39 longer than the coil-sense opto's response disarms the board even if K1's contacts never open (K1_ON drops, U719 clears ARMED_L, K_BUF falls). That is safe, but never pulse pin 39 low while armed unless you mean to stop.
19. **PERIPH_OK (pin 38):** the M4 reads it directly; rule 6's "check PERIPH_OK first" now applies on the M4 too. It reads high from about 2.4 V on 3V3_PERIPH: a rail-present flag, not a supervisor.
20. **Charger (replaced by ChargerSoftware, 2026-12-30):** CHARGER_PRESENT HIGH means "charger in **or** open inhibit wire". **Firmware now does the lockout:** refuse to arm (K1_ALLOW low) on CHARGER_PRESENT. **Backstop (Wags, 2027-01-02; Backlog 95):** also refuse when CH6 or CHG_WIRE_OK shows a charger or an open wire, CHARGER_PRESENT reads "no charger", and P14 is HIGH. Otherwise CHG_WIRE_OK (U504 P13), CH6 and the override sense (U504 P14) are display and log only. ~~Report it; it already blocks arming in hardware.~~ Details in "Charger lockout: software-only".
21. **Ratios (checker nits 10, 11):** in mode B, R1530/R1531 (1M) sit across the 10k 0.1 % divider bottoms, so MOTOR_POWER_SENSE and PACK_SENSE (GPIO35/36 and M_MB/M_PACK) are **1/15.14**, not 1/15 (−0.93 %); the two stay matched. CHG3 (ADS7828 CH6) is now **1/11** (R1627 1M). With the end-of-line resistor, CH6 shows three levels (~~about 0.03 / 0.16 / 0.30 V~~ **about 0 / 0.139 / 0.298 V**: charger in / unplugged / open wire; unplugged 131–148 mV, open wire 284–313 mV) *[Corrected 2027-01-02, job 0d.3c: CH6 taps CHG_INH_RAW / 11 (J801-1, ahead of R801, through R1626/R1627), not CHG_INH_N / 11; the old figures were CHG_INH_N's. The window's switch points, seen at CH6, are about 54 mV and 202 mV. Source: Research/2027-01-02-Backlog9495Answers.md section 2.]*; cross-checking them against CHG_WIRE_OK and CHARGER_PRESENT catches a comparator or AND stuck high.

### TO AGREE / open

- **Mode A:** keep as a DNP fallback or delete (Firmware recommends deleting; the Owner decides through Wags).
- **The Nucleo plug-on pass:** J1501, MOD_VIN/MOD_3V3, the H_MOD standoffs (kept for now) and the box header all get redone then.
- **J1501's box header:** LCSC part and stock; re-placement at layout (it doesn't fit Layout2's spot).
- **The charger detect:** the 68k end-of-line resistor in the harness, at the XLR socket; metering the XLR pinout; the idle cost (+4.6 µA) against the < 60 µA target. **ChargerSoftware (2026-12-30): the lockout is firmware-only as built; Firmware rule 20 (agreed for the ESP32, 2026-12-31; the M4 code is pending), its bench test and the board update (Q704, R708 DNP; JP701, JP702 bridged; JP801 open) are open. ChargerFallback keeps the hardware gate one cut-and-fit away.** The DPDT override (SW_CHG_OVR) is dropped.
- **Firmware rules 15, 18 and 19.** Rule 20 is agreed for the ESP32 (2026-12-31); the M4 code (mode B: M_CHG alone, design agreed) and the bench test are open.
- **The H7-redundant parts** (the plan's "drop the parts the H7 makes redundant") weren't removed in this pass: wait for the mode-A decision.
- **Layout:** the board file is still Layout2 with the old socket and none of the new parts; a schematic-parity DRC will flag that until the next layout pass.

### Checks (H7MainFix exports, 2026-12-26, after the checker fixes)

- **Parts:** 874 (35 DNP), 484 nets, 18 sheets (422d543: 859, 46 DNP, 474 nets).
- **`check_netlist.py`:** 0 problems; 611 structural checks (422d543: 541); 2,535 footprint pads (61 on the NC list); 49 audit rows, 216 parts, 893 pads.
- **`test_pin_rules.py`:** 25 of 25 as expected (24 broken copies + the good one; 9 new in H7Main).
- **ERC:** 1 error, 0 warnings: the same intended U302 VOUT ↔ U303 V3 tie as every draft.
- **`safety_diagram.py`:** 0 problems; it shows Q729 and Q704's CHG_OK gate.
- **Exports:** `Exports/RobotBoardV1-H7MainFix-2026-12-26-*` (ERC report, PDF, netlist, safety-chain SVG, PNG of page 1). The pre-fix `RobotBoardV1-H7Main-2026-12-26-*` set is kept, not overwritten.

## E-stop and bumpers (Owner decisions 2026-12-23) — SUPERSEDED, kept for history

**SUPERSEDED (the Owner, 2026-12-26).** The e-stop chip, its AND gate, the re-arm window, hold-off and log, the Start-to-chip request and bumpers in the stop loop are all **rejected**: "it should be able to rearm a remote reset without some sort of weird restrictions like this, delete any concept of this." None of it was ever in the netlist. The remote reset is the board's original path: REMOTE_START (U501 P4, written by the M4 over the safety I²C in mode B) → R769 + D725 → START_RAW → U701 → START_GATE, and the physical Start stays direct to START_RAW. Bumpers are M4 inputs (on the H7 side), not a stop. The current safety-layer table is in "H7Main schematic pass" above.

**DRAFT: paused, not checked.** The checker hasn't reviewed this, and nothing here is in the netlist or layout.

*Plan-first study, text only. No netlist or layout change until the lead has read it and the checker has reviewed it. The decisions are in `Jobs/2026-12-RobotBoard/OwnerDecisions.md`. Not safety-certified; the Owner accepts that ("we are not IEC 61508 certified, not in any way"). Prices are estimates (EST); nothing was quoted or ordered.*

**In short:**
- **K1's self-hold is already the hardware latch** a momentary button needs. A press drops K1, and the board stays disarmed after release until there's a new Start edge.
- **Remote re-arm:** feed the existing edge-only Start one-shot from **an AND of two independent devices**: the ESP32's REMOTE_START, and a re-arm enable from a new **small e-stop chip**. Neither one alone can re-arm, and nothing can hold K1 against a press, because all of K1's coil current comes through the stop loop.
- **The physical Start** becomes a request read by the chip, not a direct path. A DNP 0 Ω link keeps a direct bench Start.
- **Bumpers: option a.** NC switches in series in the stop loop, on their own connector, with a mid-loop sense so the chip knows the cause. It works the same way in every driver mode, MDDS30 included.
- **Added cost: about $1.50–3 on the board (EST),** plus the off-board button and switches. It removes J402 and, if the lead agrees, the motor-line rating of the e-stop switch.

### 1. What the design already does

The chain, from `design.py` (sheet 7):
- **The stop loop:** SAFETY_24V (F102, a 1 A / 60 V PTC since MainBoardOptoInputs 3; was 2 A / 30 V) → J701 pin 1 → off-board NC contacts (today the e-stop's AUX NC, then the radio stop's NC) → J701 pin 3 = **STOP_RET**.
- **K1 (G5V-2) is fed only from STOP_RET:**
  - Pole A COM (pin 4) and pole B COM (pin 13) are both on STOP_RET.
  - Pole A NO (pin 8, K1_HOLD) → R770 → K1_COIL_HI. That's the **self-hold**.
  - Pole B NO (pin 9) = **CHAIN_K**. It feeds the contactor (J702), precharge and SW_24V, and through K1_SENSE / K_BUF it enables the drivers.
- **Start:**
  - Q702 (P-FET) runs from **STOP_RET** to K1_COIL_HI, in parallel with pole A.
  - It conducts only while START_GATE is high.
  - START_GATE = START_PULSE AND WDT_OK AND CHG_OK_BUF (U702). *(ChargerSoftware, 2026-12-30: superseded, the charger lockout is firmware-only; see "Charger lockout: software-only".)*
  - START_PULSE is U701, a '123 **edge-triggered** one-shot of ~50 ms, fired by START_RAW. START_RAW is fed by the physical Start (J701 pins 7–8) and by REMOTE_START (the TCA9534's P4, through R769 + D725).
- **The coil's low side:** Q703 (watchdog) → Q727 (NRST stretch, mode B) → Q704 (charger lockout) → GND. *(ChargerSoftware + ChargerFallback: as built Q703 → Q727 → JP701 (bridged; Q704 DNP) → Q729 (K1_ALLOW) → GND; fallback, Q704 fitted and JP701 cut.)*
- **ARMED_L latch (U719):** set only by START_GATE and cleared by K1_ON. It covers a welded pole B (Draft6).

**Answers:**
- **Is K1's hold already the latch for a momentary button?** Yes.
  - A press opens the loop, so STOP_RET dies, the coil drops and pole A opens.
  - On release STOP_RET comes back, but pole A is open and Q702 is off. So the coil stays off.
  - With K1 off, CHAIN_K is dead: the contactor opens and the drivers lose their enable and their bus.
- **Does the board stay disarmed after release until Start?** Yes. Re-arming needs a new rising edge on START_RAW while WDT_OK and CHG_OK are high (ChargerSoftware: WDT_OK only in hardware; the charger is firmware's, through K1_ALLOW).
  - A Start held through the press and release gives no new edge, because U701 triggers on the edge.
  - With a welded pole B, ARMED_L still keeps K_BUF low until a Start (Draft6).
- **Can anything hold K1 on during a press?** No.
  - Both coil feeds, pole A and Q702, take their current from STOP_RET, and a press removes it.
  - So no output, stuck or runaway, can hold the robot running against a press.
  - The only way to defeat a press is a short across the loop wiring, as with any NC loop. The bench shorting plug for J701 is marked BENCH ONLY.
- **What changes for a momentary button:** nothing on the board.
  - A8's "motor-line e-stop" (main contacts in the motor lines) is no longer needed for latching: K1 and the contactor hold the stop, not the button.
  - **Lead's call:** keep the motor-line contacts as a second, direct break while the button is held, or drop them and buy a plain 2-NC momentary mushroom. The second is cheaper; see section 5.

### 2. Remote re-arm

**What it must not allow:**
- (a) a stuck output re-arming the robot;
- (b) a glitching or runaway output re-arming it without the operator;
- (c) anything holding it running against a press.

The board already covers (c), and (a) once: an edge-only one-shot gives one arm attempt for a line stuck high.

**Proposal:**
1. **Re-arm = REMOTE_START (ESP32, through the TCA9534) AND REARM_EN (the e-stop chip).**
   - One 74LVC1G08 (or AUP) AND on always-on 3V3, with a 100 k pull-down on each input.
   - Its output drives START_RAW through the existing R769 + D725.
   - A runaway ESP32 can't re-arm without the chip's enable, and a runaway chip can't re-arm without the ESP32's pulse.
   - The firmware handshake: the chip raises REARM_EN for a short window (~1 s), and the ESP32 pulses REMOTE_START inside it (≥ 100 ms high, per the existing rule).
2. **Keep the edge-only one-shot.** A stuck-high AND output gives one attempt, and after any later press there's no new edge.
3. **Re-arm works only while the button is released.** This is already in hardware: with the loop open, Q702 has no supply, so a pulse during a press does nothing, and the one-shot doesn't repeat.
   - The chip also refuses to raise REARM_EN while ESTOP_SENSE or the bumper sense shows the loop open. That's a second layer.
4. **A press always wins.** That's hardware (section 1), and no firmware is involved.
5. **The physical Start becomes a request.** J701 pins 7–8 go to a chip input, not to START_RAW.
   - The chip honours it only under its cause rules: never for an e-stop latch without the remote OK, and as software decides for a bumper.
   - A **DNP 0 Ω link** restores the direct path (Start straight into START_RAW) for bench work.
   - **Recommendation:** keep the physical button and connector. They cost little, help on the bench, and give the operator a local "request". J402 (the Start's second contact, a wake/sense) becomes redundant, because the chip sees the press, so it can go.

**What this doesn't stop:** both devices failing in a way that pulses together. That takes two coordinated faults, and it's accepted (not certified).

### 3. The dedicated e-stop chip

**Job:**
- Watch ESTOP_SENSE, the bumper sense (new, section 4), the physical Start request and K1_ON.
- Latch the cause, and log it with a counter and a timestamp (a seconds counter from its own timer, set by the ESP32).
- Talk to the ESP32.
- Raise REARM_EN only when the ESP32 asks with the operator's confirmation, and only for a cause that allows it:
  - **e-stop latch:** needs the remote OK (the Owner's requirement);
  - **bumper latch:** may self-recover under software rules (vision or the operator says it isn't a person).
- Keep the log in its flash or EEPROM across power cycles.

**Candidates (prices EST, TO VERIFY at LCSC):**

| Part | Price (EST) | Sleep current | Programming | Notes |
|---|---|---|---|---|
| **ATtiny202 / 212** (Microchip, SOIC-8) | ~$0.50 | ~0.1 µA power-down, pin-change wake (TO VERIFY, datasheet) | UPDI: one pin plus GND/3V3 | Lowest idle current; EEPROM for the log. **Recommended**, because it sits on always-on 3V3 inside the S8 idle budget |
| CH32V003 (WCH, SOP-8/TSSOP-20) | ~$0.15 | ~10 µA standby (TO VERIFY) | SWIO 1-wire, WCH-LinkE | Cheapest; the idle current is the cost |
| PY32F002A (Puya) | ~$0.10 | a few µA stop (TO VERIFY) | SWD | Cheap; thinner documentation |

- **Power:** always-on 3V3, like U501 and the U719 latch, so the cause survives PERIPH being off.
- **Link:** a target on the **safety I²C bus**, at a free address such as **0x30**.
  - It must avoid the bus's 0x20, 0x21, 0x22, 0x3C, 0x4A, 0x4B and 0x4C, and the H7 bootloader's 0x4E.
  - TO AGREE with Firmware. A UART would need two more ESP32 pins.
- **Outputs:** REARM_EN, plus an optional "latched" LED.
- **It drives nothing in the chain directly:** no coil, no gate. If the chip fails, it fails to "can't re-arm", except a stuck-high REARM_EN, which still needs the ESP32's pulse.
- **Programming:** a 3-pad header (UPDI or SWIO, GND, 3V3), as test pads or a 1×3 2.54 mm footprint left unfitted.
  - **JLCPCB preprogramming:** TO VERIFY. I don't know that JLCPCB programs MCUs at assembly. If it doesn't, the pads are flashed on the bench once per board.

### 4. Bumpers

**Option a: NC switches in series in the stop loop (recommended).**
- A new 2-pin locking connector, **J_BUMP**.
- The loop becomes SAFETY_24V → J701 (e-stop and radio-stop NCs) → **STOP_MID** on the board → J_BUMP (bumper switches' COM–NC, in series) → **STOP_RET**.
- A bumper press, or a broken bumper wire, opens the loop: K1 drops, exactly as for the e-stop.
- **Cause sense:**
  - a divider on STOP_MID (1 M / 150 k, as R715/R716 on STOP_RET), clamped, into the chip and a spare TCA9534/TCA9535 pin;
  - STOP_MID live and STOP_RET dead = bumper;
  - STOP_MID dead = e-stop or radio stop, and ESTOP_SENSE says which.
- **Bench:** a J_BUMP shorting plug, marked BENCH ONLY like J701's.
- **Switches:** sealed microswitches (SPDT, wired COM–NC), as many as the bumper needs, in series. The loop current is K1's coil, ≤ 23 mA, plus the sense dividers, so any small switch rated for 30 V DC will do (check the rating when picking).
- **Recovery:** the chip lets software re-arm after a bumper latch. The re-arm takes the normal Start sequence: the precharge and the contactor delay, about a second (sheet 7 timings).

**Option b: stop the drivers but keep K1.**
- With the H-bridge power boards there's a hardware path: the drive-enable chain (DRV_RUN / DRV_SLEEP_EN).
- **In MDDS30 mode there's no enable pin.** The only levers are the signal lines through the MDDS buffer (Q_MDDS_OE1/2). What the MDDS30 does with its input held or floating is **still open** (README decision 9: RC-mode timeout "to test", RX behaviour TO VERIFY). So option b may not stop an MDDS30 at all.
- It also needs its own latch and sense, and the robot keeps a live bus during a stop.

**Pick: option a.**
- It stops the robot the same way in every driver mode.
- A broken wire stops it.
- It reuses the latch that's already there.
- Its cost is a connector, a divider and the re-arm time.

### 5. Parts, added cost (EST) and what's removed

| Change | Parts | EST |
|---|---|---|
| E-stop chip | ATtiny202 + 100 nF + 3 programming pads | ~$0.60 |
| Re-arm AND | 74LVC1G08 (or AUP) + 2 × 100 k pull-downs | ~$0.10 |
| Physical Start → chip | resistor divider/clamp into a chip pin; DNP 0 Ω link to START_RAW | ~$0.02 |
| Bumper loop | J_BUMP (2-pin locking) + STOP_MID divider and clamp (1 M, 150 k, BZT52C5V1) + a TCA pin | ~$0.40–0.80 |
| **Board total** | | **~$1.50–3 incl. JLCPCB extended-part fees (EST)** |
| Off-board: the button | a 22 mm momentary red mushroom with a 2-NC block (one contact in the loop, one for ESTOP_SENSE) | ~$5–15 (EST) |
| Off-board: the bumpers | sealed microswitches, 2–4, plus cable | ~$4–12 (EST) |

**Removed:**
- **J402** (the Start's second contact), since the chip sees the Start press.
- The direct physical-Start path, which becomes a DNP link.
- **If the lead agrees,** A8's motor-line e-stop contacts: a plain 2-NC momentary button costs less than a switch rated for motor current.

**What a P3 lean board must keep** (I haven't seen the cost-down plan's P3 contents; this is the safety minimum from this study):
- J701, the stop loop and F102;
- K1 with its pole-A self-hold, and pole B to CHAIN_K and the contactor;
- the edge-only Start one-shot (U701) and U702's AND with WDT_OK ~~and CHG_OK~~ (ChargerSoftware);
- the watchdog (U601/Q703);
- ESTOP_SENSE;
- the ARMED_L latch (U719), unless the lead accepts losing the weld protection;
- the new chip, the AND and J_BUMP with its sense.

The brake relay, gate and sense stay as designed (the Owner, for V1.5); V1 runs freewheel.

### 6. What each safety layer does and doesn't catch

| Layer | Catches | Doesn't catch |
|---|---|---|
| **E-stop button** (loop, K1 drop) | Anything, when a person presses it. Holds the robot stopped after release until a remote re-arm. A broken loop wire stops it too. | Nobody near it. A short across the loop wiring. The robot **coasts**: V1 runs in freewheel, so a stop won't hold on a slope (the Owner was told). |
| **Bumpers** (loop, K1 drop) | Hitting something: a person, a tree, a kerb. A broken bumper wire stops it. | Anything the bumper doesn't touch first. The robot coasts on after contact (no brakes in V1). |
| **K1 latch** | Keeps every stop latched; no output can hold K1 on against an open loop. | A welded pole B (ARMED_L covers that, Draft6), and a short across the loop. |
| **Remote re-arm (ESP32 AND chip, edge-only)** | A stuck output (one attempt only), and one device running away. | Both devices failing together. An operator who confirms wrongly on the camera. |
| **E-stop chip** | Records why it stopped (counter and time) and enforces "e-stop needs the remote OK". | It can't stop anything: it only gates re-arming. A chip fault means no re-arm, or one AND input stuck high. |
| **Watchdog** (U601) | ESP32 hung, crashed, rebooting or unpowered: K1 drops in ~0.15–0.5 s (jumper). | Firmware alive but commanding the wrong thing. |
| ~~**Charger lockout** (Q704)~~ | ~~Driving with the charger plugged in.~~ | ~~A broken charge-detect wire.~~ ChargerSoftware (2026-12-30): firmware-only now; see that section. |


## Layout2 routing (paused for Owner review, 2026-12-23)

**Routing is paused, not finished, and DRC isn't clean.** The Owner asked the team to wrap up before Saturday's deep-dive review, and the cost-down study may change the layer count, board size or populated blocks, so routing wasn't polished.

**Where it stands:**
- Placement: Layout2 (commit 17d69ba), with proximity at 0 too far (one new exception, D2013).
- **One full router pass** (`route_board.py --passes=2 --margins=3,8 --save_passes`, nice 20). Pass 1 took 2,017 s: 1,656 joins and 235 failed, taking **1,889 unconnected down to 241**. Pass 2 was stopped by hand during group 4. It was spending most of its time on failing searches (PWM_L), and the Mac was overloaded. The board on disk is pass 1's save.
- An earlier run with 25 mm search windows got to 224 after pass 1, but was stopped in pass 2 for the same reason; its board wasn't saved.
- **The board holds 8,818 track segments and 1,700 vias.**

**DRC** (`kicad-cli pcb drc --refill-zones --severity-all`; `Exports/RobotBoardV1-Layout2-2026-12-23-drc.rpt`):
- **241 unconnected.**
- **25 violations:**
  - 8 clearance;
  - 1 starved thermal;
  - 1 solder-mask bridge;
  - 15 `lib_footprint_mismatch`. These are the deliberate silk trims and thermal-via footprints, the same as Layout1e.
- The clearance hits are router geometry at the grid's edges, not design problems: the BRAKE_GATE / SW24_BUF stubs at about (88, 72), PR_VREF_L by R1622, WS3_PWR by WS3_SIG at J2003, and BRAKE2_SNS by U1601 pin 13. None was looked at further.

**`check_routing.py`** (`Scripts/check_routing.py`, on the refilled board):
- **R4: passes.** Each wheel LDO has 7 GND vias at its thermal pad, and each PTC's LDO-side pad is on its WSn_LDO pour.
- **WSn_PWR: passes** (F.Cu only, no vias).
- **R3: 5 nets flagged** with Power-class copper within 1.0 mm: BUS_RDY, CHG_INH_RAW, CK_DIV, RDY_CK and SHORT_OK. Not yet looked at. Some may be pours that the zone refill brought closer than the router's outline model.
- **R2: 242 B.Cu tracks flagged**, mostly M_CS, TEMP_R_A, the WSn_F nets and PF_VREF_R. **Probably mostly a check artefact, TO VERIFY.** The check samples the *filled* In2 copper, which has an antipad hole round every through-via and pad. The router modelled the zone *outlines*. The check needs to ignore antipad-sized holes before these counts mean anything.
- **The canary wasn't re-run** for this commit; the rules file is unchanged.

**What's half done:**
- 241 connections to finish.
- The DRC and R3 items above.
- R2's check method.
- The README "Routing plan" lists the rules as built.

**Safe to repeat:**
- `build_layout.py`: deterministic; it rebuilds Layout2's placement, unrouted.
- `route_board.py` on that board, and the checks.
- Each run saves the board in place, so start from a copy. Use `--save_passes` to keep each pass. Run one heavy job at a time at nice 20, per Wags's rule.

## Routing plan (stage 2, branch MainBoardRouting, 2026-12-23)

*Plan first, per the lead. Placement stays as Layout1e except the parts the lead named (D2010–D2013, and nit 2's cable-side parts). If anything needs a design change, I stop and tell the lead.*

**Tools (headless, nothing installed):**
- A new script, `Scripts/route_board.py`, adapted from the power board's router (`Hardware/V1/PowerBoard/Scripts/route_board.py` and `route_lib.py`, branch PowerBoardRouting at 4b916e7, by the power board builder; credited in the file headers).
- It's a grid maze router: A* on a 0.05 mm grid, 45° moves and vias, using pcbnew for the geometry and numpy for the grid (both bundled with KiCad). It runs with KiCad's bundled Python, after `build_layout.py`.
- Every obstacle is the item's own outline grown by its clearance plus half the track width, with 0.02 mm of margin for the grid. Clearances are the net classes': 0.15 mm (Default) and 0.25 mm wherever a Power-class net is involved. Vias are 0.6/0.3 mm (Default) and 0.8/0.4 mm (Power). DRC is the final word.

**Stack-up and planes (unchanged from Layout1: JLC04161H-7628, 1 oz on every layer, 1.6 mm):**
- **F.Cu:** components, the power pours as placed, and most signals. **Analog, safety-chain and fast digital lines prefer F.Cu**, because it lies over In1's solid GND, which gives each track its return path directly underneath.
- **In1:** solid GND, no tracks. Every GND pad reaches it through its own via, beside the pad.
- **In2:** the supply plane: 3V3 (x ≥ 64, y < 123), 3V3_PERIPH (y ≥ 123) and GND (x < 64). No tracks. 3V3 and 3V3_PERIPH pads reach it through a via beside the pad. A pad outside its own plane region is routed as a track instead.
- **B.Cu:** the power-pour copies and the remaining signals. B.Cu lies over In2, a supply plane, so analog lines avoid it (a 4× cost in the router).
- **In2 slivers round J1501 (stage-2 item 1):** a no-fill rule area on In2 over the socket's two pin rows, so no 3V3 slivers form between the pins. The other `isolated_copper` islands get a via or are cut back the same way.

**Power paths.** The currents are from the fuses and the spec. The widths are from the IPC-2221 external-layer formula, 1 oz, 20 °C rise (`design_calcs.py`, `layout1()` and the new `routing()`). **IPC-2152 isn't in our document set,** so its charts can't be read here: IPC-2221 stands in for it, as in stage 1, and the widths are marked TO VERIFY against IPC-2152. For outer layers the two usually agree within a few tens of percent, and I've rounded up.

| Path | Current (source) | IPC-2221 width, one layer | As routed |
|---|---|---|---|
| PACK_IN / PACK_FUSED / PACK_PROT | 15 A (F101 ATO) | 8.2 mm | The F.Cu + B.Cu pours, plus more stitching vias at the necks (PACK_PROT 4.8 mm, stage-2 item 2) |
| SW_PRE / SW_24V | ≤ 12 A (spec budget) | 6.1 mm | The pours, plus more stitching vias in SW_24V's 5.8 mm corridor |
| PUMP_PWR / PUMP_LO | 10 A (F1001) | 4.9 mm | The pours, as placed |
| BRAKE_PWR | 4 A, fused 5 A (F901; brakes 4 × 1 A) | 1.8 mm at 5 A | **2.0 mm** tracks |
| BRAKE1_LO–BRAKE4_LO | 1 A per coil | 0.20 mm | **1.0 mm** (the Power class width) |
| MOTOR_BUS, MOTOR_BUS_IN, the precharge nets | 2 A (F103 / F701) | 0.51 mm | **1.0 mm** |
| CHAIN_K, SAFETY_24V, STOP_RET, CON_LO, DIS_* | mA (the coil holds at ≤ 23 mA) | — | **1.0 mm**, the Power class width, necked down only at a pad |
| 3V3, 3V3_PERIPH, MOD_3V3, USB_3V3, 3V3_MOTOR, 3V3_BUCK, TRK_5V | ≤ 3 A (L201 / L1101 rating) | — | Planes where they exist; otherwise 0.4 mm, or 1.0 mm on the buck outputs |

- **Stitching (stage-2 item 2):** PACK_PROT and SW_24V get extra 0.8/0.4 mm stitching vias, as many as fit along each neck at about 1.5 mm pitch. I'll report each count and each narrowest width after the fill.

**Order** (as the lead set it; each step routes what is still open):
1. **Power:** the stitching vias; BRAKE_PWR, the brake low sides, MOTOR_BUS and the precharge and contactor nets; then a via from every GND, 3V3 and 3V3_PERIPH pad to its plane, decouplers first, so each cap gets the shortest loop.
2. **Safety chain** (sheets 7, 16–18, the drive-enable and the brake gates): short and direct. **As built in the router:** a hard 1.0 mm keep-out on F.Cu and B.Cu, for every other net, round the switching-node copper of BUCK_SW and TRK_SW (L201 / L1101 and the LMR36520 SW pins). Plus a cost of 4× for safety and analog nets within 6 mm of that copper and over and round the PUMP_LO pour. (The plan first said a 3 mm band that also covered BRAKEn_LO; the code is as written here.)
3. **Analog:** DAC_FL/FR/RL/RR (U1604 to the drive ports), the ADS7828 inputs and references (ISF/ISR, TEMP, CHG3, REGEN/REFS, ADC1_REF/ADC2_REF), the sense dividers, and the wheel-speed front ends. F.Cu over In1, with their own GND vias at the filter caps. The REGEN_I / REF_SENSE pairs are routed together: the second net is drawn next to the first, as on the power board, so their lengths and paths match.
4. **Digital:** the safety I²C (SAFE_SCL/SDA through U1605) and the DAC I²C; the ESP32–module SPI (M_SCK/MISO/MOSI/CS) and the TFT SPI; then everything else. SCK and the I²C clocks get a 3× cost within 0.8 mm of an analog track, so they don't run alongside one.

**Keep-outs:**
- **ESP32 antenna:** the rule area stays (x 135.7–184.3, y 0–6.4, every layer: no tracks, vias or fill). The router never enters it.
- **Under the H7 module (A4):** tracks and vias are allowed, since only small parts sit there.

**The checker's routing rules (R1–R4, followed from the first pass):**
- **R1:** heavy jobs at `nice -n 20`.
- **R2, hard rule:** no B.Cu track may cross an In2 plane split (x = 64, or y = 123 for x ≥ 64) on an SPI net, an I²C clock, or an analog net. B.Cu's return current runs in In2, so a crossing breaks the return path. **In the router:** for those nets, B.Cu cells and vias are allowed only where In2 is one net, not a void, for 0.55 mm round the cell (a 0.6 mm via's radius plus 0.25 mm). So the splits, the J1501 no-fill area and the plane's edge pull-back are all closed to them on B.Cu.
- **R3:** the high-impedance timer nodes stay short and **≥ 1 mm from any 24–29 V copper** (PACK_*, SW_*, PUMP_*, BRAKE_*, MOTOR_BUS*, CHAIN_K, SAFETY_24V and the other Power-class nets), or get a GND guard. These are the 1 M / 2 µF timer RC nodes, the 0.1 % divider tap nodes, and the 1 M pull-downs. **In the router:** nets on a resistor of 470 k or more, or on a 0.1 % resistor of 50 k or more (64 nets), keep 1.0 mm from Power-class pads, tracks, vias and pours, as a hard rule. `Scripts/check_routing.py` checks it after routing. A high-Z pad is exempt only against a net its own part also carries, such as a divider's top resistor or a FET's gate and drain, because that gap belongs to the part.
- **R4:** each wheel LDO's thermal pad gets vias to In1 (GND); there are 6 each, from the library's thermal-via pads. Each PTC's LDO-side pad sits on the LDO's output pour, not on a thin track. **As built:** the PTCs are back beside their LDOs, because S2 relies on the LDO heating its PTC (the lead, 2026-12-23); each is 4.4 mm from the OUT pin. A short F.Cu WSn_LDO pour (the hull of the two pads) joins them.
- **WSn_PWR** (PTC to connector, and the D2010–D2013 clamps at the connector) runs on F.Cu only, with no vias, at 0.4 mm. The PTC trips at about 60–100 mA, and IPC-2221 (external, 1 oz, 20 °C rise) gives 0.4 mm about 1.7 A.

**Placement moves (the lead's list):**
- **D2010–D2013** move onto WSn_PWR, the connector side of the PTC, placed against the connector's pin 1 (8 mm limit). Only D2013 needs an exception (DNP, 17.4 mm): the J2004 edge is full.
- **The PTCs F2002–F2005** go back beside their LDOs (R4 above). That frees the connector edges, so D2005 now sits 2.9 mm from J2004 and D2012 3.2 mm from J2003.
- To make room, seeded support parts within 9 mm of a connector-side target may be moved, each only if it stays within its own limit. 12 moved: C1902, C1903, R2007, R2016, R2019, R2025, R2027, R2034, R2039, R2040, R2041 and R2042.
- **Checker nit 2, the cable-side parts:** R_WSn_S, C_WSn_F and DZ_WSn move to their wheel connector J2001–J2004 (the ESD entry point), within the 8 mm connector limit.
- The proximity check is re-run: 0 too far.

**Checks:**
- DRC with `--refill-zones --exit-code-violations --severity-all`, to zero violations and 0 unconnected.
- The canary, `RunTest-V3.sh`, with `cmp` against the V3 master rules.
- The proximity check, re-run by `build_layout.py`.
- Heavy jobs under **`nice -n 20`** (checker R1; Wags has lifted the one-at-a-time rule for now).
- The 15 `lib_footprint_mismatch` warnings are deliberate library changes (silk trims; see "Library fixes"). If they can't be cleared without undoing those fixes, I'll report them rather than hide them.

## Layout stage 1e (Layout1e, 2026-12-23)

Layout1d re-run on Draft12c. The seed is Layout1d's own board (`Scripts/layout1d_seed.json`, read at commit 90f9448): 776 parts kept their spots; nothing was re-placed. U1505 keeps its spot (only its channel 3 nets changed). New, auto-placed:
- **D2010–D2013** (DNP BZT52C15 on WSn_PWR): 3.8, 5.3, 10.7 and 19.4 mm from J2001–J2004 pin 1. The first build failed the check on D2012 and D2013 (8 mm connector limit), because the right-edge ports are crowded. These are DC clamps that keep the LDO's FB pin safe, not ESD parts (DZ_WSn at the connector does that), so anywhere on the WSn_PWR copper works. They now have a **20 mm exception** in `layout_placement.py`, with the reason. **Stage 2:** move them onto the PTC side of WSn_PWR.
- **R1566** (330R, M_KBUF): 2.0 mm from U1505.

| Check | Result |
|---|---|
| DRC (same flags, V3 rules) | **0 errors apart from unrouted nets.** 38 warnings, the same as Layout1d: 23 `isolated_copper`, 15 `lib_footprint_mismatch`. 0 footprint or parity errors. Exit code 5. |
| Unrouted, counted separately | 1,889 (Layout1d 1,879: the four zeners add 8, U1505 channel 3 and R1566 add 2). |
| Canary, `RunTest-V3.sh` | **PASS**; `cmp` against the master V3 rules: identical. |
| Proximity check | **0 too far** out of 644 support parts. Worst: D2013 19.4 mm (20 mm exception, above), then unchanged D1003 12.4 mm (13 mm limit). `Exports/RobotBoardV1-Layout1e-2026-12-23-proximity.json`. |
| Deterministic | Two runs gave a byte-identical board, project file and proximity report. |

## Layout stage 1d (Layout1d, 2026-12-23)

Layout1c re-run on Draft12b. The seed is now Layout1c's own board (`Scripts/layout1c_seed.json`), so every part stays where Layout1c put it except three:
- **R762** (1.21M) and **R765** (1.5M), now 0805, each on its old centre;
- **R778** (150k, new), auto-placed beside R765.

| Check | Result |
|---|---|
| DRC (same flags, V3 rules) | **0 errors apart from unrouted nets.** 38 warnings, the same as Layout1c: 23 `isolated_copper`, 15 `lib_footprint_mismatch`. 0 footprint or parity errors. Exit code 5. |
| Unrouted, counted separately | 1,879 (Layout1c 1,878: R778 adds one). |
| Canary, `RunTest-V3.sh` | **PASS**; `cmp` against the master V3 rules: identical. |
| Proximity check | **0 too far** out of 639 support parts. Worst unchanged: D1003 12.4 mm (13 mm limit). `Exports/RobotBoardV1-Layout1d-2026-12-23-proximity.json`. |
| Deterministic | Two runs gave a byte-identical board, project file and proximity report. |

## Layout stage 1c (Layout1c, 2026-12-23)

Layout stage 1 on Draft12. **Only what Draft12 changed was re-placed** (the lead's instruction). Still no tracks.

**Method:** `layout_placement.py` now ends with a seed step. Every part whose footprint is unchanged goes back to its exact Layout1b position and rotation, from `Scripts/layout1b_seed.json` (read from the board at commit 2413cbf). Those parts count as fixed, so the repair passes can't move them.
- **Same centre, new footprint:** U721, U901, U1717 (SOT-23-5 again) and R775 (0402). Each fits its old spot.
- **Re-placed, because their pins moved to a new net:** R_WSn_FB11 and JP_WSn_5V (all four channels, now on WSn_LDO); R_WS4_PU, which now serves J2004 alone (checker nit 3: it is 4.2 mm from J2004, was 48 mm); and R909, which ended 0.01 mm past its 5 mm limit after U901's package change.
- **New, auto-placed:** D2006–D2009 (4.1–4.7 mm from their LDOs), F2002–F2005 (2.6–3.0 mm from their LDOs' OUT pins, on purpose: the LDO's heat helps the PTC trip; route them on the OUT copper in stage 2) and R2039–R2042 (DNP 2.2k, beside the pull-ups).
- 749 parts kept their Layout1b spots.

### Checks

| Check | Result |
|---|---|
| DRC, `--refill-zones --exit-code-violations --severity-all --schematic-parity`, V3 rules | **0 errors apart from unrouted nets.** 38 warnings: 23 `isolated_copper` (the same In2 islands as Layout1b) and 15 `lib_footprint_mismatch` (Layout1b's 14, plus R775's new 0402, which gets the same library-silk trim as the others). 0 footprint or parity errors. Exit code 5 (violations present). |
| Unrouted, counted separately | 1,878 unrouted connections (pcbnew; Layout1b 1,861). The kicad-cli report lists only the first 499. |
| Canary, `RunTest-V3.sh` on `RobotBoardV1.kicad_dru` | **PASS.** `cmp` against `JLCPCB-2026-12-23-V3.kicad_dru`: identical. |
| Proximity check | **0 too far** out of 638 support parts (Layout1b: 626). The worst are unchanged: D1003 12.4 mm (13 mm limit), C209 11.6 mm, D102 11.3 mm, R1610 9.8 mm, R1608 9.0 mm. `Exports/RobotBoardV1-Layout1c-2026-12-23-proximity.json`. |
| Matched pairs | Same columns and orientations; checked by the build. |
| Deterministic | Two runs gave a byte-identical board and project file. |

**Stage 2 adds:** the checker's nit 2, which puts R_WSn_S, C_WSn_F and DZ_WSn at each wheel connector (the ESD entry point). R_WS1_S is 49 mm from J2001 and R_WS4_S 38 mm from J2004. Also route F2002–F2005 on their LDO's OUT copper.

## Layout stage 1b (Layout1b, 2026-12-23)

This is layout stage 1 re-run on Draft11: placement, outline, holes, planes and pours. **There are still no tracks.** Stage 1's method is unchanged (see "Layout stage 1" below).

### Checks

| Check | Result |
|---|---|
| DRC, `--refill-zones --exit-code-violations --severity-all --schematic-parity`, V3 rules | **0 errors apart from unrouted nets.** 37 warnings: 23 `isolated_copper` (In2 islands with no vias yet: 22 on 3V3, 1 on 3V3_PERIPH; Layout1 also had 23, 21 of them slivers between J1501's pins) and 14 `lib_footprint_mismatch` (Layout1's 10 plus the four wheel-sensor LDOs, whose thermal-via pads get the same library fix). 0 footprint or parity errors. Exit code 5 (violations present). |
| Unrouted, counted separately | 1,861 unrouted connections (pcbnew; Layout1 1,643). The kicad-cli report lists only the first 499. |
| Canary, `RunTest-V3.sh` on `RobotBoardV1.kicad_dru` | **PASS.** `cmp` against `JLCPCB-2026-12-23-V3.kicad_dru`: identical. |
| Proximity check | **0 too far** out of 626 support parts (Layout1: 547). The worst are D1003 12.4 mm (13 mm limit), C209 11.6 mm, D102 11.3 mm, R1610 9.8 mm and R1608 9.0 mm, all within their limits. Per part: `Exports/RobotBoardV1-Layout1b-2026-12-23-proximity.json`. |
| Matched pairs | Same columns and orientations as Layout1; checked by the build. |
| Deterministic | Two runs gave a byte-identical board, project file and proximity report. |

### Board size: 200 × 160 mm kept (the Owner: 200 × 160 is the ceiling, smaller is better) — SUPERSEDED 2026-12-26: the Owner said yes to 300 × 160 (see the MainBoardNucleo fix pass)

**Smaller doesn't save enough to be worth crowding the board.** By the costing model, 5 bare boards cost about $55 at 200 × 160, and shrinking saves $1–5 of that.

**The model** (`Tools/JlcpcbRules/Costing-MinQty-2026-12-23.md`, "PCB prices"):
- The area charge is $70.6 per m² (JLCPCB's March 2024 small-batch 4-layer rate) on 5 boards.
- The other ~$44 of the ~$55 estimate is fixed: engineering charges and the PCBA edge rails. It doesn't change with size.
- Packing ($0.00003 per cm²) is negligible.
- **Price steps:** JLCPCB publishes no area steps for these sizes; the only published break is its 50 × 50 / 100 × 100 mm promotional pricing. So none of these sizes crosses a known step, and the model is linear. The Owner's quote replaces all of this.

**The limit I used:**
- **Courtyard fill ≤ 50 %** of the board. Layout1 placed cleanly at 40 %. Layout1b, at 45 %, already needed seven parts held by hand to pass the distance check. Stage 2 also needs room for about 1,640 connections and their vias on 4 layers.
- **The fixed blocks have to fit** without a re-plan:
  - the 15 A strip and precharge (x 0–66, down to y ≈ 143, with R723/F703's 1.5 mm clearance);
  - the H7 module (56 × 65 mm);
  - the ESP32 with its antenna keep-out;
  - a connector on an edge for every cable;
  - M3 holes in the four corners.

| Size (mm) | Area | Courtyard fill | 5 bare boards (EST) | Saving | Verdict |
|---|---|---|---|---|---|
| **200 × 160** | 320 cm² | 45 % | ~$55 ($11.3 area) | – | **Passes; placed** |
| 190 × 150 | 285 cm² | 51 % | ~$54 ($10.1 area) | $1.2 | Over the fill limit, and the left strip (to y 143) collides with the bottom-edge connectors: needs a re-plan |
| 180 × 140 | 252 cm² | 57 % | ~$53 ($8.9 area) | $2.4 | Crowded; the bottom connectors land on the pack chain |
| 160 × 130 | 208 cm² | 69 % | ~$51 ($7.3 area) | $4.0 | Fails: the module plus the left strip plus the right column need ~197 mm of width |
| 150 × 120 | 180 cm² | 80 % | ~$50 ($6.4 area) | $4.9 | Fails |

- **How the sizes were judged:** by courtyard fill (the 14,429 mm² of courtyards on the board) and by the fixed blocks' extents. Only 200 × 160 was placed: the smaller sizes fail the limits before placement. I also stopped there because of the lead's CPU limit for the day.
- **The best saving, $1–5 on 5 boards, is inside the estimate's own ±$15 range.**
- **Bigger levers on cost:** fewer part lines ($1.53 each, done above) and the power board's stackup.
- **If the housing later needs a smaller board,** the way to get there is a re-plan: power strip along the bottom, module rotated. Shrinking this plan won't do it.

### What changed from Layout1

- **MH4 is now in the top-left corner,** at (4, 4); it was at x 64. To make room, the brake connectors J901–J904, Q901–Q904, the pump block (J1001, F1001, F901, D1002, Q1001, D1003), their pours, and FID1 all moved down 5.5 mm. All four M3 holes are now in the corners.

- **D1002 now has its Draft11 pin map:** pads 1 and 2 on PUMP_LO, the tab on PUMP_PWR. The F.Fab note says so.
- **D1003** (the SMBJ33A on PUMP_LO) is fixed beside Q1001's drain. It sits on a short PUMP_LO pour extension. Its limit is 13 mm, measured from D1002's pads along the same pour (it was failing at 10.5 mm against a 5 mm default).
- **Wheel-sensor ports and parts:**
  - J2001 is on the top edge at x 108, between USB-C and the antenna keep-out.
  - J2002–J2004 are on the right edge at y 27, 44.5 and 62.
  - J1902 and J1901 moved down 6 mm and 3 mm to make room, and fiducial FID2 moved in to (182, 30).
  - Sheet 20's parts have a zone under the ESP32 (x 140–189, y 27–58).
  - Their 100k pull-downs at the ESP32 get 7 mm, like an expander line: they are static, on a ≤ 1 kHz line, and the module's left pins are already lined with its own parts.
- **Bigger parts from the line merges:**
  - C716 is now 1206 and moved 1 mm left.
  - The ES2D (SMB) group is bigger than SMA.
  - 14 single gates went from SOT-23-5 to SOT-23-6 (1G11, 1G0832, 2G17).
- **Parts held at their Layout1 spots:** the merges changed the auto-placer's order, which boxed in some anchors. Q721 with R759 and R756, U1720 with C1726, and Q722 with D721 are held at their Layout1 spots: R759 had ended up 12.8 mm from its pin, C1726 7.0 mm and D721 13.0 mm.
- **A wider repair pass:** `build_layout.py` now has a fourth repair step, a wider evict (up to six neighbours within 9 mm) for anything still too far. It moves nothing unless a part is still too far after the first three steps; it didn't clear the cases below on its own.
- **Outline:** 200 × 160 mm, within the Owner's ceiling. The hole positions are the builder's, at 4 mm from each corner.

### Stage-2 items logged (not done in stage 1)

1. **In2 slivers round J1501:** the 3V3 / 3V3_PERIPH islands between the socket's pins (most of the `isolated_copper` warnings). In stage 2, either cut In2 back from the socket rows or stitch each island with a via.
2. **More stitching vias on PACK_PROT and SW_24V:** at their narrowest (PACK_PROT 4.8 mm, SW_24V 5.8 mm), they meet only the two-layer width. They need the B.Cu copy tied in with more vias, and pads narrow them further. The vias today: PACK_IN 1, PACK_FUSED 2, PACK_PROT 9, SW_24V 5 (7 in Layout1: its corridor is 5.5 mm shorter since the pump block moved down), PUMP_PWR 15, PUMP_LO 5.
3. **IPC-2152 widths: TO VERIFY.** The widths in `design_calcs.py` (`layout1()`) use the IPC-2221 external formula as a stand-in. Check them against the IPC-2152 charts before routing the power paths.
4. **Routing itself,** with REGEN_I / REF_SENSE kept length-matched (the matched rows are in place).
5. **Hand-fit parts:** the ATO holders F101 and F1001 (or the Littelfuse 178.6165 swap, if the lead picks it) and F703.

### Still open

- **Module size (A4) is still ASSUMED.** The outline and holes follow the Owner's ceiling, but there is no enclosure yet: re-check them when there is one.
- **Antenna clearance to the housing:** can't be checked without the enclosure.
- **Wheel-port positions** are the builder's pick for short cable runs. They may need to move to suit the wheel harness.

## Layout stage 1 (Layout1, 2026-12-23, kept for history)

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

- **FIXED in Draft11 (see Layout1b): D1002's pin map was wrong in the schematic.** The V10P10 in TO-277A has pads 1 and 2 as the anode and the tab (pad 3) as the cathode (Vishay V10P10 datasheet, p1, `Datasheets/Vishay-V10P10.pdf`). `design.py` maps K to pad 1 and A to pad 2, so PUMP_PWR and PUMP_LO are shorted through the joined anode pads, and the cathode floats. The fix is pads 1 and 2 to PUMP_LO and pad 3 to PUMP_PWR. It is noted on F.Fab. **It must be fixed before routing.**
- **ASSUMED** outline, holes and module size: they need the housing (and A4).
- **IPC-2152:** the widths use IPC-2221 as a stand-in, to verify.
- **Pours:** PACK_PROT and SW_24V meet only the two-layer width at their narrowest; they need more stitching vias in stage 2.
- **In2 islands:** the 3V3 and 3V3_PERIPH islands show as isolated until stage 2 adds vias.
- **Antenna clearance to the housing:** the keep-out is on the board only. Metal near the antenna in the housing can't be checked without the enclosure.

## Draft12 vs Draft11

The lead's decisions on the checker's Draft11 review (`Jobs/2026-12-RobotBoard/Reviews/2026-12-23-MainBoard-Draft11-CheckerReview.md`: no blockers, S1–S6, ten nits), plus the lead's ZF GS100502 sensor check. Numbers are from `design_calcs.py` (`draft11()`, `timing()`, `idle()`) unless a datasheet page is given.

### Draft12c review fixes (2026-12-23, on branch MainBoardRouting; text only, no netlist change)

The checker passed Draft12c with no blockers ("Draft12c review" in the review file). Fixed here:
- **S12c-1:** a firmware rule for the H7 break, and the break's scope in the pin table: chain and K1 trips and not-armed only; short trips and low bus stay with DRV_RUN / DRV_SLEEP_EN. **Since replaced by Firmware's own rule** (OSSR = OSSI = 1, BK2F = 0, LOCK level 3, a stuck-high check; see the H7 pin table).
- **Firmware's reply on the pin table:** the link moves from SPI1 to **SPI4 (PE11–PE14)**, because PA7 is Ethernet's CRS_DV. The bootloader note is corrected (PB6 and PA8 are bootloader pins; pull-ups only; PA11). There is a module requirements list and DISCO adapter rules. Each cited fact was checked against DS12923, RM0399 or AN2606; LD8's load is TO VERIFY. **Firmware agreed the pin table at c26b723.**
- **S12c-2:** the bootloader pins, now verified in ST AN2606 Rev 71 (downloaded from st.com, logged in `Downloads.tsv`). The address is **0x4E**, and I2C1's SDA is **PB9**, not PB7, which corrects the review's from-memory version. See "Bootloader pins" under the H7 pin table.
- **Nits:** the PWM read-back stays plain GPIO (nit 1); PE6 can time K_BUF's edge in mode B (nit 2); the zener's dissipation is up to ~90 mW (nit 3, also in D2010–D2013's schematic note); the module's unused bootloader pins get defined levels (nit 4).

### Draft12c (the lead's calls, 2026-12-23)

Mostly text, from the lead's "Draft12/12b review" (in `Reviews/2026-12-23-MainBoard-Draft11-CheckerReview.md`), plus an H7 pin audit.
- **S12-1, rule 17's action:** a controlled stop (≤ about 1 s), then PERIPH off; ≤ about 3.5 s from the condition; at once if already stopped; the partner must count above 2 Hz for the whole 2 s. The false-trip case (a stalled wheel with its sensor on a tooth) is noted. See rule 17.
- **S12-3:** the 0603L003 PTC stays. The README's ZF figures are corrected: 3 mA typ, 6 mA max supply (its 20 mA is the output's sink rating), so about 7 mA from the port, or about 12 mA with the 2.2k fitted, under the 14.8 mA hold at 85 °C. The ZF's hold question is closed. The 0603L002/60 was considered and rejected.
- **S12-4, stale text:** item 8 (the two-FET MDDS interlock, 330R); the S4 table's "as built" row (the stocked set, 0.128 s); the BAT41's hot leakage (20 µA max at 100 °C, ST Table 3); the Molex citation (-0002 is gold; -0001, tin, is still the pick).
- **Nits:** the 2.2k is fitted only if the bench needs it, and **D2010–D2013, DNP BZT52C15** (WSn_PWR to GND), are fitted with it; the harness note is in J1803's schematic note; the wheel-position map (agreed with Firmware); the ZF lead's insulation must be ≤ 1.85 mm across for the crimp; the deferred audit rows stay listed (item 61).
- **H7 pin audit (the lead's add):** the consolidated table and the clashes are under "H7 pin table" below (TO AGREE with Firmware). **One netlist change:** J1501 pin 37 is now **M_KBUF**, K_BUF (chain closed) through U1505's spare channel 3 (enabled, Ioff, MOD_3V3) and **R1566, 330R**, for the H7's TIM1/TIM8 hardware breaks.
- **Rule 10:** the fallback code 2038 gives 60.0 A at the best corner and 30.3 A at the worst (61.5 / 29.7 A with DAC errors), not ~33 A (lead's calibration study, which needs no board change near the DAC or VREF).
- **Layout1e:** Layout1d with only D2010–D2013 and R1566 placed (see "Layout stage 1e"). **Holding before routing**, as the lead asked; the only thing still holding it is the check of the H7 pin audit.

### Draft12b (the lead's calls, 2026-12-23)

- **S4: closed with the stocked 0.1 % set.** All five divider parts are stocked at 0.1 %, ±25 ppm (LCSC stock read 2026-12-23):

  | Part | Value | LCSC | Stock |
  |---|---|---|---|
  | R760 R_TMR_A | 2.00M 0603 (Vishay MCT0603MD2004BP500) | C4241878 | 6,350 |
  | R761 R_TMR_B | 825k 0603 (RESI PTFR0603B825KP9), unchanged | C47115957 | 2,490 |
  | R762 R_TMR_C | 1.21M 0805 (Viking ARG05BTC1214N) | C2441253 | 4,580 |
  | R765 R_PW_TAP_B | 1.5M 0805 (Yageo RT0805BRD071M5L) | C865285 | 13,580 |
  | R778 R_PW_TAP_B2 (new) | 150k 0603 (Yageo RT0603BRD07150KL), in series with R765 (new node PW_TAP_M) | C326734 | 134,540 |

  - **PD_OK-to-PRE_WIN margin: 0.128 s** (the lead's bar: ≥ 0.12 s).
  - Other timers, all in window: PRE_WIN 1.71 / 1.95 / 2.22 s; contactor 0.63 / 0.71 / 0.80 s (margin to PRE_WIN 0.86 s, need ≥ 0.20); PD_OK 1.24 / 1.40 / 1.59 s (min ≥ 1.2 s); CHAIN_K to SW_24V min 1.75 s (> 1.2 s); Start to SW_24V max 2.41 s (Firmware ~2.5 s); the 16 V standby-load allowance stays at 15 mA.
  - Two ±0.2 % parts in series are ±0.2 % on their sum, so the model treats 1.5M + 150k as one 1.65M 0.1 % part.
  - Nothing in the BOM is marked "NOT STOCKED" now.
- **S2: accepted as built** (the lead): thermal coupling from the LDO to the PTC, the LDO's own thermal shutdown, and firmware rule 17.
  - **Worst case in the 51–90 mA band:** SENS_VIN max (29.2 V: the 29.4 V pack less Q_SENS) × 90 mA = **2.6 W in the LDO**. At 66.7 °C/W that is far past thermal shutdown, so the LDO cycles TSD (its average power falls to whatever holds Tj at the shutdown point), until the PTC trips or rule 17 cuts PERIPH.
  - **Rule 17 timing (as Firmware will build it; see the rule):** "dead and low" held for 2 s, while that wheel is commanded and its same-side partner counts above 2 Hz, latches a controlled stop (≤ about 1 s) and then PERIPH off (Draft12c): **≤ about 3.5 s from the short to PERIPH off.** It only works while the robot drives. At standstill a short is left to the thermal coupling and TSD.
  - **Note for Firmware:** the wheel GPIO is inverted (74LVC1G14). The line low ("dead and low") reads HIGH at the pin.
  - **Open item 55 is the bench test:** short each channel at 5 V and at 11 V, and time the trip.
- **S6:** PE5 (TIM15_CH1) accepted; the lead tells Firmware.
- **Downloads.tsv:** a correction line now says `Diodes-1N5711W-WS.pdf` holds the 1N4148WS datasheet. Nothing in the job cites that file; the 1N5711WS sheet is `Diodes-1N5711WS-viaLCSC.pdf`.
- **Layout1d:** Layout1c with only R762 and R765 (now 0805, on their old centres) and the new R778 changed (see "Layout stage 1d").

### What a reader needs first (Draft12; S4 and S2 are settled in Draft12b above)

- **S4 is not closed.** The three timer resistors (1.96M, 1.18M, 1.65M) can't go to 1 %: with all three at 1 % the PD_OK-to-PRE_WIN margin is **0.084 s**, under the lead's 0.10 s. They stay at 0.1 %, but **none of the three is stocked at 0.1 % or 0.5 % in any package** (researcher, LCSC/JLC, 2026-12-23). A stocked 0.1 % set that keeps the margin at 0.128 s is below; it changes two values, so the lead decides. It is not built.
- **S2 is only partly closed.** No stocked PTC holds ≥ 30 mA and also trips below the LDO's 51 mA minimum current limit. Polymer PTCs trip at about 3× their hold. The PTC fitted (30 mA hold) trips within 1 s when the LDO limits at 200 mA. Between 51 and 90 mA, it trips only if the LDO's own heat warms it. **So "no thermal cycling into a short" is not guaranteed electrically.** It rests on that heating, which is bench-verify, and on firmware rule 17.
- **S6: the two pins the lead named both clash** with Firmware's motor PWM timers (TIM1 and TIM8). I picked **PE5 (TIM15_CH1)**. TO AGREE with Firmware.

### Decisions

| # | Decision | Result |
|---|---|---|
| S1 | A Schottky from each wheel LDO's output to SENS_VIN | **D2006–D2009, ST BAT41ZFILM** (SOD-123, 100 V, LCSC C222251). Anode on WSn_LDO (the LDO's OUT pin, before the PTC), cathode on SENS_VIN. OUT can't rise more than about 0.3 V above IN (VF about 0.30 V at 0.1 mA, ST-BAT41.pdf p2–p3). Reverse leakage 0.1 µA at 50 V, 25 °C; **20 µA max at 100 °C** (ST-BAT41.pdf Table 3, VR 50 V; corrected in Draft12c), harmless against the ~59 µA feedback-divider load. Not BAT54 (30 V; SENS_VIN reaches the TVS clamp, about 53 V), not SS16 (leakage up to 0.5 mA), not BAS70 (no KiCad symbol for its pinout). |
| S2 | A PTC per wheel channel | **F2002–F2005, Littelfuse 0603L003/36YR** (LCSC C3762327, 0603). Hold 30 mA at 20 °C, 23.4 mA at 50 °C, 14.8 mA at 85 °C. Trip 90 mA; trips within 1.0 s at 0.20 A; rated 36 V (Littelfuse-0603L-viaLCSC.pdf p1–p2). It sits between WSn_LDO and the port net WSn_PWR. **Hold: closed for the ZF in Draft12c** (≤ about 7 mA, or 12 mA with the 2.2k, against 14.8 mA at 85 °C). See "S2 in detail" below. |
| S3 | A separate 2N7002 line for Q711, Q714, Q716, Q717 | Done. **JSCJ 2N7002, LCSC C8545** (Basic part): VGS ±20 V, VGS(th) 1.0–2.5 V (JSCJ-2N7002-C8545-viaLCSC.pdf p1–p2). The merge to the logic-level line is removed, and `check_netlist.py` requires these four roles to be 2N7002s. |
| S4 | The three timer resistors to 1 % if the margin stays ≥ 0.10 s; 54.2k to 0.1 % | **The three stay at 0.1 %** (Draft12b: built as the stocked set, margin 0.128 s) (margins table below). **54.2k: 0.1 % in 0402, Yageo RT0402BRD0754K2L, LCSC C852840** (±25 ppm, 2,599 in stock). 53.6k 0.1 % in 0603 is effectively not stocked (4–5 pieces). The 16 V standby-load allowance stays at **15 mA** (≥ 12 mA). |
| S5 | U504 firmware rules | Rules 13–16 are added to the list, word for word from the review, and rule 6 now says P05. Rule 17 is the S2 backstop. See "Firmware rules for Draft10". |
| S6 | Move WS4's H7 pin off PH10 | **PE5, TIM15_CH1** (LQFP144 pin 4; ST DS12923 Tables 8 and 9). Reasoning below. All four H7 pins are now marked TO AGREE with Firmware. |
| 7 | The three ORs back to SN74LVC1G32 | Done: **U721, U901, U1717 are SN74LVC1G32DBVR again** (LCSC C10096, about 106,000 in stock, SOT-23-5). That is one more BOM line. U712 and U1715 are native 1G0832s and stay; at 2 per board, the 675 in stock covers 337 boards. |
| 8 | The cheap nits | Seven done, three moved to stage 2 (list below). |
| 9 | MDDS30: does RX have its own pull-up, and what does RX held low do? | **Open, TO VERIFY** from Cytron's manual (the researchers). Until then, firmware keeps PERIPH on while the bus is up in MDDS30 mode, as before. |

### S2 in detail: the per-channel PTC

| LDO current limit (TI-TPS7A4001.pdf p5: 51–200 mA) | LDO power into a short (29.2 V in) | PTC |
|---|---|---|
| 200 mA (max) | 5.8 W | **trips within 1.0 s** (Littelfuse p2) |
| 90 mA | 2.6 W | trips (at Itrip); the time isn't specified below 0.2 A |
| 51 mA (min) | 1.5 W, so Tj rises about 99 °C (66.7 °C/W) | **not guaranteed to trip electrically**: below the 90 mA trip |

- **Why not a smaller PTC:** the smallest stocked 0603/0805 polymer PTCs hold 20 mA and trip at about 60 mA (PTTC SMD0805P002TF C495352; Littelfuse 0603L002). Even those don't trip below 51 mA. (Draft12c: the 0603L002/60 was weighed again with the corrected ZF draw and rejected; see below.)
- **What closes the gap:** the PTC sits on the LDO's OUT copper, so in a short the LDO's heat (1.5 W or more) warms it. At 85 °C its hold is already 14.8 mA, well under 51 mA. **Bench-verify:** short a port with the LDO at its lowest limit and time the trip.
- **The backstop:** firmware rule 17 (a dead channel while the others count turns PERIPH off).
- **Sensor load against the hold (corrected in Draft12c, checker S12-3):** the ZF GS100502 draws **3 mA typ, 6 mA max** supply current (ZF-GS1005-GS1007-viaFarnell.pdf p1). Its 20 mA is the maximum *output sink* rating, not its draw. The sink current comes through the pull-up: 1.1 mA with 10k at 11 V, 6.1 mA with the 2.2k fitted. **So the ZF draws about 7 mA from the port, or about 12 mA with the 2.2k fitted: under the PTC's 14.8 mA hold even at 85 °C. "Hold TO VERIFY" is closed for the ZF.** The ATS667 draws ≤ 12 mA (Allegro-ATS667.pdf p3); the LJ12A3 < 15 mA (reseller table: just at the 85 °C hold, so check it if the LJ12A3 is used).
- **Considered and rejected: Littelfuse 0603L002/60** (20 mA hold, 60 mA trip, 60 V). It would narrow the uncovered band to 51–60 mA, but its R1max of 70 Ω drops 0.84 V at 12 mA, leaving the 5 V setting at about 4.3 V; and its 85 °C hold (10.2 mA) is under the ZF-with-2.2k case. **Kept: 0603L003/36YR** (lead, Draft12c). A two-transistor current limiter per channel (~30 mA) stays in reserve if bench test 55 fails.
- **Once tripped**, the PTC sees at most 11 V, well inside its 36 V rating. It resets when PERIPH turns off.
- **F_SENS (nit 5):** now a **1.1 A, 48 V PTC** (LUTE 1812L110/48QR, LCSC C19723490, listing figures). Draft11's was an unspecified 1812 "1A". It is the backstop for SENS_VIN itself; each channel's own PTC now stops a cable short.

### S4: timer margins (lead's rule: PD_OK-to-PRE_WIN margin ≥ 0.10 s)

Model: 0.1 % thin film = ±0.2 % (0.1 % + 25 ppm/K × 50 K); 1 % thick film = ±1.5 % (1 % + 100 ppm/K × 50 K, est). Draft11's README used nominal taps (0.131 s); Draft12 counts the divider tolerances.

| Option | PRE_WIN | Contactor | PD_OK | PRE_WIN min − PD_OK max | PRE_WIN min − (contactor max + pull-in) |
|---|---|---|---|---|---|
| **As built (Draft12b): the stocked set, 2.00M / 825k / 1.21M and 1.5M + 150k, all 0.1 %** | 1.71 / 1.95 / 2.22 s | 0.63 / 0.71 / 0.80 s | 1.24 / 1.40 / 1.59 s | **0.128 s** | 0.86 s |
| Draft12 values, 1.96M / 1.18M / 1.65M at 0.1 % (not stocked) | 1.71 / 1.95 / 2.22 s | 0.63 / 0.71 / 0.79 s | 1.25 / 1.41 / 1.59 s | 0.122 s | 0.87 s |
| All three at 1 % (checker S4) | 1.70 / 1.95 / 2.24 s | 0.62 / 0.71 / 0.81 s | 1.23 / 1.41 / 1.62 s | **0.084 s: fails** | 0.84 s |
| Only 1.65M at 1 % | | | | 0.108 s | 0.86 s |
| Only 1.96M at 1 % | | | | 0.106 s | 0.86 s |
| Only 1.18M at 1 % | | | | 0.113 s | 0.86 s |
| Two of the three at 1 % | | | | 0.092–0.099 s: fail | 0.85 s |
| **Stocked 0.1 % option (NOT built):** R_TMR_A 2.00M, R_TMR_C 1.21M, 825k kept, 1.65M as 1.5M + 150k in series | 1.71 / 1.95 / 2.22 s | 0.63 / 0.71 / 0.80 s | 1.24 / 1.40 / 1.59 s | **0.128 s** | 0.86 s |

- Every other timer stays in its window in every row: PD_OK min ≥ 1.2 s, contactor margin ≥ 0.20 s, CHAIN_K to SW_24V min > 1.2 s.
- **Stock (researcher, 2026-12-23; listing figures, not datasheets):** 1.96M, 1.18M and 1.65M have no stock at 0.1 % or 0.5 % in any package. The nearest stocked 0.1 % parts:
  - 2.0M: 0603 Vishay MCT0603MD2004BP500 C4241878 (10,163) or 0805 Viking C2984387 (12,892);
  - 1.21M: 0805 Viking ARG05BTC1214N C2441253 (4,592); 1.17M: 0805 Yageo C865279 (4,010);
  - nothing between 1.56M and 1.76M has more than 100 in stock; 1.5M: 0805 Yageo RT0805BRD071M5L C865285 (14,304);
  - 1.0M 0.1 % is plentiful in every size.
- **My recommendation for the lead:** take the stocked option. It changes R_TMR_A and R_TMR_C (both 0805 or 0603) and makes 1.65M from two parts. That adds one footprint, so it needs a small re-place. The 150k 0.1 % stock is not checked yet. Until then, the BOM shows those three resistors as "NOT STOCKED".

### S6: WS4's H7 pin

- **PH10 isn't on the STM32H745ZIT6** (LQFP144), as the checker found.
- **PE9 (TIM1_CH1) and PC6 (TIM8_CH1) both clash.** Firmware's plan puts the motor PWM on TIM1 and TIM8 (`Research/PinPlanFromFirmware.md` line 201; the DISCO mapping in `Stm32h7DocsChecked-2026-12-23.md` row 6: left PWM on TIM1_CH1, right on TIM8_CH3N). Input capture on a timer that runs 20 kHz PWM shares its counter and prescaler. That gives a capture range of one PWM period, which is no good for a wheel at low speed. Firmware's own note said "whichever the motor PWM doesn't use", and the PWM uses both.
- **PE5, TIM15_CH1** has a timer of its own. It is on LQFP144 pin 4 (ST DS12923 Table 8; AF4 in Table 9). Its other jobs are TRACED2 (unused: no trace port), SAI1/SAI4 and FMC_A21 (unused). TIM15 has no motor role. PE6 (TIM15_CH2 / TIM1_BKIN2) stays free for the break input. Fallback: PB14, TIM12_CH1, which is also OTG_HS_DM.
- **If it must be one of the two:** PC6. TIM8 there would carry only CH1 capture next to the right PWM on CH3N, but the shared counter problem stays.
- **All four pins are TO AGREE with Firmware:** PA0 (TIM2_CH1), PA6 (TIM3_CH1), PD12 (TIM4_CH1) and PE5 (TIM15_CH1). All four depend on the module's own pinout (A4). **Draft12c: WS2 moves to PB4; see the H7 pin table below.**

### Wheel-position map (Draft12c; agreed with Firmware, via the lead)

| Sensor | Connector | Wheel | Same-side partner (rule 17) |
|---|---|---|---|
| WS1 | J2001 (top edge) | front-left | WS3 |
| WS2 | J2002 (right edge) | front-right | WS4 |
| WS3 | J2003 (right edge) | rear-left | WS1 |
| WS4 | J2004 (right edge) | rear-right | WS2 |

"Left" and "right" are the robot's, as in the harness note at the drive ports. The ports' board positions are the builder's pick and may move to suit the wheel harness.

### H7 pin table for the plug-in module, J1501 (Draft12c; TO AGREE with Firmware)

**[Added 2027-01-02]** Superseded by NucleoPinMap-V2; pins here are stale (e.g. AT_LIMIT_N is PF10/PA5, not PD8/PD9).

The module isn't designed yet (A4): J1501's pin numbers are fixed here; which H7 pin each one reaches is the module's job. The table below is the proposed clash-free set for an **STM32H745ZIT6 (LQFP144)**. Pins and AF numbers are from ST DS12923 Rev 3 (Table 8 pin numbers, LQFP144 column; Table 9 alternate functions). The break behaviour is from RM0399 Rev 5 (§40.3.16 and TIMx_BDTR, read from `Datasheets/`), and the bootloader pins from ST AN2606 Rev 71, Table 145 (`Datasheets/ST-AN2606.pdf`). **Firmware's reply (2026-12-23) is folded in below. Every fact it cited was checked against those documents; what couldn't be checked is marked TO VERIFY.**

**Firmware's requirements:** PWM on TIM1 and TIM8; a hardware break on each (BKIN or BKIN2) from the chain-open signal; input capture on CH1 for each wheel; WS4 on PE5 TIM15 (agreed).

| Function | J1501 pin (net) | H7 pin (LQFP144 pin) | AF | Notes |
|---|---|---|---|---|
| SPI link SCK (ESP32 master) | 7 (M_SCK) | **PE12 (62)** | AF5 SPI4_SCK | **SPI4, also a bootloader SPI** (AN2606 Table 145: SPI4 on PE11–PE14). **Moved from SPI1 (Firmware):** PA7 is ETH_RMII_CRS_DV, its only pin on the H745 (DS12923 Table 8: CRS_DV appears only on PA7), and Ethernet is planned on the M7. Fallback: SPI3 (PA15 NSS, PC10 SCK, PC11 MISO, PC12 MOSI; also a bootloader SPI) |
| SPI link MISO | 8 (M_MISO) | **PE13 (63)** | AF5 SPI4_MISO | |
| SPI link MOSI | 9 (M_MOSI) | **PE14 (64)** | AF5 SPI4_MOSI | |
| SPI link CS | 10 (M_CS) | **PE11 (61)** | AF5 SPI4_NSS | J1501 pins 7–10 don't change: only the module's routing does |
| Heartbeat out | 11 (M_HB) | PD10 (78) | GPIO | |
| PWM left | 13 (M_PWM_L) | PE9 (59) | AF1 TIM1_CH1 | |
| PWM right | 14 (M_PWM_R) | PC6 (93) | AF3 TIM8_CH1 | |
| Safety I²C SDA | 16 (M_SDA) | PB7 (134) | AF4 I2C1_SDA | **I2C1, not I2C3**, so PA8 stays free for the TIM8 break |
| Safety I²C SCL | 17 (M_SCL) | PB6 (133) | AF4 I2C1_SCL | (PB8/PB9 are the I2C1 alternative) |
| NRST | 18 (M_NRST) | NRST (27) | – | Open-drain from the board |
| BOOT0 | 19 (M_BOOT0) | BOOT0 (135) | – | |
| STRAP | 20 (M_STRAP) | PD4 (116) | GPIO | |
| START | 21 (M_START) | PD0 (112) | GPIO | |
| CHG | 22 (M_CHG) | PD1 (113) | GPIO | |
| MB (analog) | 23 (M_MB) | PC0 (28) | analog (ADC123_INP10) | |
| PACK (analog) | 24 (M_PACK) | PB1 (50) | analog (ADC12_INP5) | |
| MODE | 26 (M_MODE) | PD3 (115) | GPIO | |
| PWM read-back L / R | 27 / 28 (M_RB_L / M_RB_R) | PD14 (84) / PD15 (85) | GPIO / EXTI | **Plain GPIO, not TIM4_CH3/CH4** (checker nit 1): TIM4 is WS3's capture timer, and slow wheel capture and 20 kHz duty want different prescalers |
| WS1 (front-left) | 29 (M_WS1) | PA0 (37) | AF1 TIM2_CH1 | |
| **WS2 (front-right)** | 30 (M_WS2) | **PB4 (131)** | **AF2 TIM3_CH1** | **Moved from PA6.** PB4 is NJTRST after reset: fine with SWD-only debug (PA13/PA14, PB3 SWO); no JTAG. TIM3_CH1's only other LQFP144 pins are PA6 and PC6 (PWM right). PA6 is free again now the link is on SPI4, but WS2 stays on PB4, as Firmware has it |
| WS3 (rear-left) | 32 (M_WS3) | PD12 (82) | AF2 TIM4_CH1 | |
| WS4 (rear-right) | 33 (M_WS4) | PE5 (4) | AF4 TIM15_CH1 | Agreed. TRACED2 is unused (no trace port) |
| AT_LIMIT_N front / rear | 34 / 35 (M_ATL_F / M_ATL_R) | PD8 (76) / PD9 (77) | GPIO | |
| **Chain closed (new, Draft12c)** | **37 (M_KBUF)** | **PE6 (5) and PA8 (97)**, joined on the module | **AF1 TIM1_BKIN2** and **AF3 TIM8_BKIN2** | K_BUF: high = chain closed, K1 on and armed (U717). **Scope: chain and K1 trips, and not-armed, only.** A short trip (SHORT_OK) and low bus (BUS_GOOD_FAST) are **not** on this line; they stay with the board's DRV_RUN / DRV_SLEEP_EN and the brakes. Firmware rule below. In mode B the H7 can also read the line's level on PE6 (GPIOE IDR) to time rule 9 from K_BUF's edge with no expander poll (checker nit 2). Break active low (BKP = 0). The module pulls the line down, so an open line or an unpowered buffer means break. Low also when parked, which is fine: no drive then |
| Spare | 38, 39 | – | – | |

**Clashes found, and the fixes:**

1. **PA6 had three jobs:** WS2 (TIM3_CH1, AF2), SPI1_MISO (AF5) and the TIM1/TIM8 break (AF1/AF3, from the DISCO plan). A pin carries one function. **Fix:** WS2 → **PB4 TIM3_CH1**; the breaks → PE6 / PA8. Since Firmware's reply the link is on **SPI4 (PE11–PE14)**, because PA7 is Ethernet's CRS_DV, so PA6 is now unused.
2. **PA8:** TIM8_BKIN2 (AF3) against I2C3_SCL (AF4, the DISCO's safety I²C) and TIM1_CH1. **On the LQFP144, PA8 is the only TIM8 break pin besides PA6:** the other TIM8 break pins (PG2, PG3, PK2 and port I) aren't on the LQFP144 (Table 8 shows "–"). **Fix:** TIM8_BKIN2 on PA8; the safety I²C on **I2C1 (PB6/PB7)**.
3. **There was no chain-open signal on J1501.** Firmware's break needs one. **Fix (netlist change):** J1501 pin 37 = **M_KBUF**: K_BUF through U_MODBUF4's spare channel 3 (now enabled; Ioff, on MOD_3V3) and a new 330R, R1566, as every other module input. K_BUF is U717's gate output, so one more CMOS input adds a negligible load.
4. **PG3 (the DISCO's TIM8_BKIN2) isn't on the LQFP144.** It works only on the DISCO.
5. **Smaller:** PB4 needs SWD-only debug (no JTAG). PE5's TRACED2 needs the trace port left off. PD12 is I2C4_SCL on the DISCO (its touch-panel bus), but not on the module.

**Firmware rule for the H7 break (Firmware's reply, replacing S12c-1; TO AGREE with Firmware).** On TIM1 and TIM8 alike:
- **BK2E = 1, BK2P = 0** (active low: M_KBUF low = break).
- **OSSR = OSSI = 1.** RM0399 requires it: "BRK2 must only be used with OSSR = OSSI = 1" (§40.3.16; also the BK2E bit in TIMx_BDTR).
- **BK2F = 0: no digital filter.** RM0399's BK2F field reads "0000: No filter, BRK2 acts asynchronously". §40.3.16 adds that a break clears MOE asynchronously, "even if the MCU oscillator is off". If glitches show on the bench, add an RC on the module instead of the filter.
- **OISx = 0** (outputs idle low: EN low = brake, as with DRV_RUN low). **AOE = 0:** MOE is set only by software.
- **When MOE is set:** only once M_KBUF reads high; **B2IF, BIF and SBIF** are all cleared (TIMx_SR; checker S-PT-3); rule 9's bus checks have passed; and both compare registers are at zero. It is never re-enabled automatically.
- **BKE = 1 with BKINE = 0** (TIMx_AF1), so break 1 takes only the internal system breaks. RM0399 §40.3.16 lists those sources: the CM7 lockup, PVD, the SRAM/TCM/flash ECC double errors and CSS. **Bench check (checker nit):** with BKE = 1 and every other break source off, BIF must stay clear.
- **SYSCFG_CFGR lock bits set at boot** (AXISRAML, ITCML, DTCML, SRAM1L–SRAM4L, BKRAML, CM7L, FLASHL, PVDL and CM4L; RM0399 §13.3.6). They connect those sources to the TIM1/8 break inputs. **Program the PVD level first:** PVDL also locks PVDE and PLS[2:0] in PWR_CR1 (RM0399 §13.3.6, PVDL bit).
- **LOCK = level 3, written last, once (checker S-PT-2).** RM0399 says the LOCK bits "can be written only once after the reset". Level 3 freezes BDTR's break bits, OSSR/OSSI, the polarities, and the output modes and preloads (OCxM, OCxPE). **Write order:** TIMx_AF1, TIMx_AF2, TIMx_CR2, TIMx_CCMRx, TIMx_CCER, then **one** TIMx_BDTR write with LOCK = 3 and everything else in it (RM0399's note under TIMx_BDTR). Because OCxM is then frozen, **a stop is zero duty and MOE = 0, never a mode change.**
- **Stuck-high check (checker S-PT-3):** with K1 off (K_BUF low), PE6 must read low; then clear B2IF on **both** TIM1 and TIM8, and both must read set again (that proves PA8's path to TIM8 as well as PE6's). Otherwise arming is blocked. **[Added 2027-01-01, CheckStep4V2 MUST 1]** On-board PWM mode only; it refuses the arm and doesn't latch. It's "n/a" only on a clean MDDS30 read; on-board PWM mode refuses every arm until the TIM1/TIM8 proof lands (Firmware, bdf36b7). In MDDS30 mode the pre-arm catch is PA-KBUF, in code since bdf36b7 (the rail-short section above).
- **Debug freeze (checker S-PT-1):** set DBG_TIM1 and DBG_TIM8 in **DBGMCU_APB2FZ1** (CPU1, the M7) only. RM0399's APB2FZ1 text says the timer "is frozen and TIM1 outputs are disabled" while the M7 is in debug. APB2FZ2's text (CPU2, the M4) says only "frozen", and a frozen timer with MOE set could hold an output high. **Use FZ2 only if the bench proves it also disables the outputs.** Firmware will scope it on the DISCO.

**Safety layers when the H7 drives (mode B).** One row so far, from Firmware. The full layer table is in the dated options report, `Reports/2026-12-22-RobotBoardOptions.md`, which is kept as it was written.

| Situation | What stops the wheels | What doesn't |
|---|---|---|
| **The H7's M4 halted by a debugger** | With only FZ1 set (the debug-freeze rule above), TIM1 and TIM8 **keep running at their last duty with MOE set**. Then: **IWDG2 resets the chip after ~0.1 s** (Firmware's setting), unless the debugger has set DBG_WDGLSD2, which freezes it while the M4 is halted (RM0399, DBGMCU). Otherwise **the heartbeat stops**: the chain watchdog (~0.15 / 0.25 / 0.5 s by jumper, U601) drops K1, K_BUF falls and the break kills the PWM. The e-stop works throughout. | **The controller's B button does nothing** in this state: only the e-stop and the chain act. |

- **Bench rule:** never halt or step the M4 while K1 can be on. Debug with the e-stop pressed or the pack off.
- **Firmware rule:** refuse to arm while a debugger is attached (DHCSR C_DEBUGEN). **TO VERIFY:** whether the M4 can read that bit.
- **Firmware rule:** an SBIF that is set at arming blocks arming until a full reset, and is logged.

**Bootloader pins (verified in ST AN2606 Rev 71, Table 145, STM32H74xxx/75xxx; `Datasheets/ST-AN2606.pdf`).**
- **Firmware's reasoning, in one line:** the bootloader runs only with BOOT0 high, and only the ESP32 raises BOOT0, with the robot stopped.
- **What the bootloader listens on while BOOT0 is high:**
  - USART1 (PA9/PA10 and PB14/PB15), USART2 (PA2/PA3) and USART3 (PB10/PB11). Their receive pins are **PA10, PB15, PA3 and PB11**;
  - **I2C1 (SCL PB6, SDA PB9)**, I2C2 (PF1/PF0, **not on LQFP144**) and **I2C3 (SCL PA8, SDA PC9)**. Each is a 400 kHz target at **7-bit address 0b1001110 = 0x4E**, open-drain, no pull;
  - SPI1 (PA4–PA7), SPI2 (PI0–PI3, **not on LQFP144**), SPI3 (PA15, PC10–PC12) and **SPI4 (PE11–PE14)**. The bootloader sets every NSS pin to no pull;
  - USB DFU (PA11/PA12) and FDCAN1 (PH13/PH14, **not on LQFP144**). The "not on LQFP144" marks are from DS12923 Table 8, which shows "–" for PF0, PF1, PH13, PH14 and PI0–PI3 in that column.
- **Two corrections to the review's from-memory version:** the address is **0x4E**, not 0x5E; and the bootloader's I2C1 SDA is **PB9**, not PB7.
- **Three of our pin groups are bootloader pins:**
  - **PB6** (safety I²C SCL) is the bootloader's I2C1 SCL. With PB9 held high, it can never see a START.
  - **PA8** (the TIM8 break) is the bootloader's I2C3 SCL, an open-drain input. It can only drive low to stretch the clock after an address match on PC9.
  - **PE11–PE14** (the link) are the bootloader's SPI4: this is the interface we mean to update through.
- **What follows from that:**
  - No safety-bus device may use **0x4E**. The bus holds 0x20, 0x21, 0x22, 0x3C, 0x4A, 0x4B and 0x4C, so it's free today. But 0x4E is one of the DAC7574's own straps (A1 = 1, A0 = 0), so U1604 must stay at 0x4C.
  - The ESP32 must never address 0x4E.
  - **The module pulls up PB9 and PC9.**
  - **Unused bootloader inputs get pull-ups, never a tie to GND.** That means the receive pins PA10, PB15, PA3 and PB11, and the NSS pins of the unused SPIs. AN2606 Table 146 lists, for bootloaders V13.3 and V9.1: "If PB15 is set to GND, user cannot connect to BL interfaces" (USB still works). AN2606 §4 also asks for the RX pins of unused interfaces to be held at a known level.
  - **A pull-up on PA11.** AN2606 Table 146 says V9.0 needs an "additional reset … after power off/on", and gives the workaround "add a pull up on PA11 pin".
  - **Pull-ups on PA4 and PA15** (SPI1 and SPI3 NSS; the bootloader leaves them no-pull, AN2606 Table 145). **The reason (Firmware's, and checker S-PT-4):** AN2606 Figure 80 shows the bootloader taking the first interface where it detects its sync mechanism and then disabling all the others. So SPI1 and SPI3 must stay deselected, especially SPI1, whose MOSI is PA7, which the Ethernet PHY drives (CRS_DV). PA11 is the pull-up for bootloader V9.0's extra-reset issue (above).
  - **Bootloader outputs are never tied to a rail (Firmware, after c26b723).** **PB14 stays unconnected on the module.** It is USART1's second transmit pin, push-pull, and bootloader V9.1 drives the same data on PA9 and PB14 (AN2606 Table 146: "Caution: take care to what PB14 is connected on your design"). Our log is on PA9/PA10. The same goes for the unused SPI MISO pins, **PA6 (SPI1) and PC11 (SPI3)**, which the bootloader runs as push-pull outputs (AN2606 Table 145).

**Module requirements (A4; from Firmware's reply, for the module's design):**
- **Ethernet (RMII on the M7):**
  - PA7 is CRS_DV.
  - For the TX set, use **PG11 TX_EN, PG13 TXD0 and PG12 TXD1** (DS12923 Table 9, AF11; LQFP144 pins 124–126). **Not PB11:** the bootloader runs PB11 as USART3_RX with a pull-up (AN2606 Table 145).
  - Clock the PHY from its own crystal, **not MCO1:** MCO1 is PA8, our TIM8 break.
- **Debug header (the Owner's answer to Q8b, 2026-12-23):** a **1×5 2.54 mm pin header**, labelled on silk, for the Owner's USB-stick ST-Link clone (the larger 10-pin kind, not the 1.27 mm micro).
  - **Pins:** SWDIO (PA13), SWCLK (PA14), GND, 3V3 and NRST.
  - **Why one labelled row:** clone pinouts vary, and they ship with Dupont jumper wires.
  - **Not** the 1.27 mm ARM 10-pin header.
  - SWO (PB3) isn't on it; the module may bring it out separately if there's room.
- **A 3-pin UART log on USART1: PA9 TX, PA10 RX** (AF7; LQFP144 pins 98 and 99). It's also a bootloader UART, so its RX keeps a pull-up.
- **One LED per core,** on free pins outside the RMII and bootloader sets, if there's room.
- **No SDRAM on V1:** our table uses PD0/PD1 (FMC_D2/D3), PD8–PD10 (FMC_D13–D15) and PD14/PD15 (FMC_D0/D1), which are FMC data pins (DS12923 Table 9). That's fine for V1.
- **PD14/PD15 stay plain GPIO** (the PWM read-back; checker nit 1).

**The DISCO path (H745I-DISCO, TFBGA240; bench only, through an adapter):** the DISCO exposes different pins, so it gets its own map (from `Stm32h7DocsChecked-2026-12-23.md`, DISCO Table 8/17).
- PWM: PK1 TIM1_CH1 (D4) and PH15 TIM8_CH3N (D9).
- Breaks: PE6 TIM1_BKIN2 (D6) and **PG3 TIM8_BKIN2 (D2)**. Not PA8: on the DISCO, PA8 is the safety I²C's SCL (I2C3 on D5 PA8 + STMod+ 20 PH8). Both fed from M_KBUF through the adapter.
- SPI link: SPI2 (D10–D13: PD3 SCK, PI2 MISO, PB15 MOSI, PB4 NSS), not SPI4. AN2606 lists the bootloader's SPI2 on **PI0–PI3**, which isn't this set (only PI2 is shared), so the conclusion stands: the DISCO is flashed through its own ST-LINK.
- Wheel capture: PA0 is "PA0_C" on the DISCO, analog only (DISCO Table 17), and PE5 isn't in our list of the DISCO's header pins. With the breaks on PE6/PG3 and the link on SPI2, these four CH1 inputs are free (DS12923 Table 9). In WS1–WS4 order (TO AGREE with Firmware):
  - **WS1:** D3, PA6 TIM3_CH1 (AF2);
  - **WS2:** A1, PF8 TIM13_CH1 (AF9);
  - **WS3:** STMod+ 9, PB14 TIM12_CH1 (AF2);
  - **WS4:** STMod+ 12, PH10 TIM5_CH1 (AF2). PH10 is the STMod+ RESET line, so no STMod+ module may be fitted.
- Don't fit an STMod+ module at the same time (it shares SPI2 and the I²C, and PH10 is its RESET).
- **Adapter rules (Firmware's reply):**
  - M_KBUF gets the same pull-down as on the module, and **no jumper that could force it high**.
  - **Keep PB10/PB11 free:** they carry the ST-LINK virtual COM port.
  - **Don't route M_BOOT0 to the adapter (checker nit).** In the bootloader, PB14 (the DISCO's WS3) becomes USART1's transmit pin, push-pull (AN2606 Table 145), and would fight the WS3 buffer. The DISCO is flashed through its ST-LINK anyway.
  - **LD8 on PD3 (SPI2_SCK):** UM2488 Table 7 confirms LD8, green, "ARDUINO", on PD3. But the manual gives neither its resistor nor whether it's buffered, and the DISCO schematic isn't on file. So whether it loads SCK behind the adapter's series resistor is **TO VERIFY**, from the DISCO schematic or by scoping SCK on the bench. If it's a bare LED and resistor on the pin, lift that resistor for SPI work.


### The ZF GS100502 (lead's sensor check)

- **Pull-ups:** every channel has **10k** (R_WSn_PU, WSn_SIG to WSn_PWR). Kept. Draft12 adds a **DNP 2.2k in parallel** on each channel (R2039–R2042), for the bench. The effective pull-up is then 1.8k. **Fit it only if the bench shows the ZF needs it** (Draft12c).
- **Draft12c: a DNP BZT52C15 from each port's sensor supply to GND** (D2010–D2013, DZ_WSn_PWR, on WSn_PWR), to be **fitted with the 2.2k, on the 11 V setting only.** The ZF draws at most 6 mA, so it can't absorb the 7.2 mA of back-feed below; the zener holds WSn_PWR at about 15 V, where the LDO's FB sees 15 × 20k / 188k = 1.6 V (< 2 V abs max; 1.68 V at the zener's 15.8 V top), at **up to about 90 mW** if the sensor draws nothing ((24 − 13.8) V / 1.8k ≈ 5.7 mA; checker's nit 3, corrected from ~60 mW), far inside the SOD-123's rating (370 mW at 25 °C ambient, Diodes BZT52C datasheet). On the 5 V setting it wouldn't protect FB (3.4 V), so don't fit the 2.2k there.
- **24 V on the signal pin with 2.2k fitted:** (24 − 11) / 1.8k = **7.2 mA** back into WSn_PWR on the 11 V setting, and 10.5 mA on the 5 V setting (10k alone: 1.3 mA and 1.9 mA). The LDO can't sink current, so the sensor's own draw must absorb it. If it doesn't, the rail rises; FB's 2 V maximum sits at about 18.8 V OUT (11 V setting).
- **Supply: run the ZF on the 11 V setting** (JP_WSn_5V open). The 5 V setting gives 5.11–5.21 V, only just above the ZF's 5 V minimum. **An LJ12A3 runs only on 11 V** (6–36 V).
- **High level on 11 V with 2.2k fitted:** 7.2 V at the Schmitt node unclamped; the BZT52C5V1 holds it at ≤ 5.4 V (0.27 mA).
- **Low level:** the 74LVC1G14's lowest falling threshold is **VT− min 0.84 V** at 3.0 V (TI-SN74LVC1G14.pdf p5). Through the 10k series and 22k divider, **the sensor's on-state voltage at the connector must be below 1.22 V**; with 22k fitted for R_WSn_S, below 1.68 V. **Measure the sensor's on-state voltage** on the bench before trusting a channel.
- **Crimps for 20 AWG (the ZF's leads):** the board's 43650-0400 header mates a **43645-0400 housing (LCSC C277618)**. The crimp is **Molex 43030-0001 (LCSC C259786, tin, 20–24 AWG, insulation ≤ 1.85 mm)**. Tin on tin: the header's pins are tin. 43030-0007, -0002, -0003 and -0009 also take 20–24 AWG. **43030-0010 does not** (26–30 AWG). Source: LCSC listings, plus Molex's product sheet via Farnell (`Datasheets/Molex-43030-viaFarnell.pdf`). **Correction (Draft12c):** that sheet is for **43030-0002 (select gold)**, not -0001. Its series facts carry over (20–24 AWG, 1.85 mm maximum insulation, "use with 43025, 43645 housings"); its plating doesn't. **-0001 (tin) is still the pick:** gold on the tin header would be a mismatch. The minimum insulation OD is UNCONFIRMED (Molex's SD-43030 drawing didn't load). **The ZF lead's insulation must be ≤ 1.85 mm across** for this crimp; ZF's sheet doesn't state it, so measure the cable before crimping.

### Nits

| # | Nit | Done? |
|---|---|---|
| 1 | "14 of 14" wording | Done: 13 broken copies plus the good netlist. Draft12 adds two tests (S1 Schottky reversed, PTC bypassed): **16 of 16**. |
| 2 | Stage 2: R_WSn_S, C_WSn_F, DZ_WSn at each connector | **Skipped: stage 2.** The lead asked for Layout1c to re-place only what Draft12 changed. This is a move of 12 parts toward the connectors, best done with the routing. Logged under "Stage-2 items". |
| 3 | Stage 2: R_WS4_PU at J2004 | **Done in Layout1c.** R_WS4_PU now serves J2004 alone (its pin moved off the LDO's output net), so the placer put it next to the connector. |
| 4 | "survives indefinitely" | Done: "with the sensor connected", plus the empty-port case. |
| 5 | Q2001 leakage in the idle budget; F_SENS ≥ 33 V | Done. Q2001 is 0.05 µA typ, 0.5–2 µA hot and 5 µA max (Diodes-ZXMP6A13F.pdf p4: 0.5 µA at 25 °C; the hot figure is est; the stocked TECH PUBLIC part is UNCONFIRMED). **Idle: 36.9 µA typ, 47.9–64.4 µA hot** (Draft11: 36.8 and 47.4–62.4). F_SENS is now a 48 V PTC. |
| 6 | Brake filter and U704 / U902 with TI's 2G17 thresholds | Done. TI SN74LVC2G17 at 3.0 V: VT+ 1.3–2.0 V, VT− 0.8–1.3 V, hysteresis ≥ 0.40 V (TI-SN74LVC2G17.pdf p5). **Brakes engage 17 / 29 / 42 ms after BUS_GOOD_FAST falls and may release 10 / 21 / 30 ms after it rises** (Draft11: 12 / 21 / 30 ms release; engage unchanged). U704 (SW delay) and U902 (SW24 sense) already used VT+ 1.3–2.0 V, which matches TI. TI gives no 3.6 V row; interpolating toward the 4.5 V row gives VT+ max about 2.3 V, and U902's worst-low input (2.79 V at 16 V) still clears that by 0.5 V. |
| 7 | Extend the audit | Done for the safety logic: TLV7031, 74LVC1G14, 74AUP1G14, 74AUP1G74, 74LVC1G123, 74LVC1G11, 74LVC1G0832, 74LVC1G32 (TI sheet downloaded), 74LVC2G17, plus 2N7002 and BAT41. **49 rows, 208 parts, 866 pads, 0 problems** (Draft11: 38 rows, 150 parts). **Skipped:** TCA9534/9535, ADS7828, DAC7574, CH340C, TCA4307 and J1501's mapping. They are 10–24-pin parts, already checked pin by pin by name against their datasheets in Draft7–Draft11, and outside the safety chain. Left for the next pass. |
| 8 | MDDS30 manual | Open, TO VERIFY (decision 9). |
| 9 | Tone ring 4.7 mm pitch | Logged: at 100 teeth on 15 cm the pitch is about 4.7 mm, finer than Allegro's reference target. **Bench-check the air gap** (added to the bench list). It matters only for the ATS667; the ZF and LJ12A3 have their own target specs. |
| 10 | 1G0832 stock | Done (decision 7). |

### Designators

- **Changed:** U721, U901, U1717 are SN74LVC1G32 (SOT-23-5) again; Q711, Q714, Q716, Q717 are 2N7002s; R775 is 0402; F2001 is the 48 V PTC; the wheel LDOs' OUT, 4.7 µF, feedback divider and JP_WSn_5V are on the new net WSn_LDO.
- **New:** D2006–D2009 (BAT41ZFILM), F2002–F2005 (PTCs), R2039–R2042 (2.2k, DNP).
- No gaps. Every Draft11 designator keeps its part.

### Spec

- No spec row changed. The H7 timer pins are not in the spec; they live in this README (Task C table) and are TO AGREE.

## Draft11 vs Draft10

From the lead's messages since commit 408366a: the D1002 fix and a pin-map audit (Task A); AT_LIMIT_N on drive-port pin 22 (Task B); four wheel-speed inputs (Task C, the Owner via Wags, with Firmware's pin rules and the lead's 1 kHz rate); and the BOM fixes from `ElectricalTeam/Tools/JlcpcbRules/Costing-MinQty-2026-12-23.md`.

### What a reader needs first

- **D1002 is fixed.** Pads 1 and 2 (anode) are on PUMP_LO, pad 3 (tab, cathode) on PUMP_PWR (Vishay-V10P10.pdf p1). Draft10 shorted PUMP_PWR to PUMP_LO through the joined anode pads.
- **Every pad is now checked against a datasheet pin table** (38 rows, 150 parts, 549 pads; table below). Two more package errors were found and fixed: S2M and ES2D were on SMA footprints but are SMB parts.
- **Wheel sensors 1–4 are on GPIO27, GPIO26, GPIO34 and GPIO14** (mode A, ESP32 PCNT). In mode B they go to the H7 on J1501 pins 29, 30, 32 and 33.
- **To free those pins, three slow signals moved to U504,** which is now a TCA9535 at 0x22: TRK_PWR_EN (P10), MODEM_PWRKEY (P11) and CHARGER_PRESENT (P12). **Side effect: the charger plug-in no longer wakes the ESP32 from deep sleep.**
- **AT_LIMIT_N (pin 22) is read on U504 P06 (front) and P07 (rear),** and goes to the module on J1501 pins 34/35.
- **Recommended sensor: Allegro ATS667LSGTN-T** Hall gear-tooth IC, about 12 kHz. The cheap inductive LJ12A3 is rated about 400 Hz, so it **does not reach 1 kHz**.
- **BOM:** 29 fewer part lines (192 → 163, counted by LCSC code), the new wheel-sensor LDO included; 23 lines went purely by merging. Lines without an LCSC code went from 146 to 31 (13 of them SMT).

### Task A: D1002 and the pin-map audit

`Scripts/pin_audit.py` holds the audit: for each part family, the datasheet's pin → pad map, the package, the page it came from, and the result. `check_netlist.py` now enforces two new rules:

1. **Every footprint pad has a net or is on the NC list with a reason.** The NC list is `pin_audit.NC`, keyed by (symbol, pad) or by (role, pad) for one part. An entry that matches no open pad fails as stale.
2. **The netlist matches the audit map.** For every audited part this checks the footprint, the symbol pin on each pad and its electrical type, and where given, the net.

**Negative tests:** `Scripts/test_pin_rules.py <good .net> <scratch dir>` breaks a good netlist one fault at a time. Each broken copy must fail with the right message, and the good one must pass. **Result: 14 of 14 as expected** (13 broken copies, one per row below, plus the good netlist; Draft12 adds two more: 16 of 16).

| # | Fault | Message it must give |
|---|---|---|
| 1 | D1002 back to Draft10's map | `PAD: D1002 pad 3 (TO-277A) has no net`, `AUDIT: D1002 pad 1 is symbol pin 'K', datasheet says A` |
| 2 | a pad with no net (U202 GND) | `PAD: U202 pad 1 … has no net` |
| 3 | an open pin not on the NC list (U303 TXD) | `… has no net and isn't in the NC list` |
| 4 | a stale NC entry (U202 ST put on a net) | `matches no unconnected pad (stale)` |
| 5 | a G-S-D symbol on Q101's G-D-S DPAK | `AUDIT: Q101 pad 2 is symbol pin 'S', datasheet says D` |
| 6 | a gate output typed as an input (U304) | `AUDIT: U304 pad 4 is a input pin` |
| 7 | K1's hold on the NC contact | `AUDIT: K1 pad 8 is on unconnected-(K1-Pad8) …` |
| 8 | D1002 on a 2-pad footprint | `AUDIT: D1002 footprint D_SMC`, `PAD: D1002 pin 3 has no pad` |
| 9 | D709 (ES2D, was S2M) back on SMA | `AUDIT: D709 footprint D_SMA, the SMB package needs D_SMB` |
| 10 | wheel sensor 1 moved to GPIO15 (a strap pin) | `WS1 is not on GPIO27`, `a wheel sensor on a strapping pin (module pin 23)` |
| 11 | AT_LIMIT_N pulled up to always-on 3V3 | `PF_AT_LIM_N must pull up to 3V3_PERIPH only` |
| 12 | MDDS buffer interlock FET gate tied high | `MDDS_OE_N is not pulled low through Q_MDDS_OE1 …` |
| 13 | wheel sensor 2 pulled up to 3V3_PERIPH | `WS2: R2016 ties the sensor line to a logic rail` |

**The audit table** (generated from `pin_audit.AUDIT`; refs as in Draft11):

| Part (refs) | Package | Symbol pin → pad map | Datasheet (page) | Result |
|---|---|---|---|---|
| V10P10 (D1002) | TO-277A | 1 A, 2 A, 3 K | Vishay-V10P10.pdf p1 (pinout: anode 1, anode 2, cathode = tab) | FIXED (Draft11): was 1 = K, 2 = A on a 2-pin symbol, so PUMP_PWR and PUMP_LO met on the anode pads and the tab (pad 3) had no net. Now project symbol V10P10: 1, 2 = A (PUMP_LO), 3 = K (PUMP_PWR). |
| BZT52C12 / BZT52C15 / BZT52C5V1 / BZT52C5V6 / BZT52C8V2 (D101, D402, D701, … (18)) | SOD-123 | 1 K, 2 A | Diodes-ds18004-BZT52C.pdf p1 ("Polarity: Cathode Band"); KiCad D_SOD-123 pad 1 = cathode | OK |
| BAS416 (D702, D716, D718, … (13)) | SOD-323 | 1 K, 2 A | Nexperia BAS416 sheet refused (HTTP 403, not worked around); SOD-323 band = cathode, KiCad pad 1 = K | OK by package convention; maker sheet not read |
| BAT54S (D401, D403, D703, … (6)) | SOT-23 | 1 A, 2 K, 3 COM | Diodes-BAT54-A-C-S.pdf p1 (BAT54S top view: pin 1 anode, pin 2 cathode, pin 3 common) | OK |
| Schottky 1A 60V (D715) | SMA | 1 K, 2 A | onsemi-SS16.pdf p1, p4 (SMA; "pin 1. cathode (polarity band)") | OK |
| SMAZ12 / SMAZ24 (D902, D904, D906, … (5)) | SMA | 1 K, 2 A | Diodes-SMAZ5V1-SMAZ39.pdf p1 ("Polarity: Cathode Notch or Cathode Band") | OK |
| ES2D (D704, D706, D709, … (9)) | SMB | 1 K, 2 A | onsemi-ES2D.pdf p1 (SMB, case 403AF, "color band denotes cathode") | FIXED (Draft11): pin map was right, but the footprint was SMA; now D_SMB. Draft11 line merge: the S2M pair (D709, D717; also SMB, onsemi-S2M.pdf p1) and the ES1D group (SMA) are now ES2D |
| SMBJ24A / SMBJ33A (D103, D705, D707, D1003) | SMB | 1 K, 2 A | Vishay-SMBJ.pdf p1 ("for unidirectional types the band denotes cathode") | OK |
| SMCJ33A (D102) | SMC | 1 K, 2 A | Vishay-SMCJ.pdf p1 ("for unidirectional types the band denotes cathode") | OK |
| ARMED / TRIPPED (D713, D714) | LED 0603 | 1 K, 2 A | no part chosen; KiCad LED_0603_1608Metric pad 1 = cathode | OK by KiCad convention; check the LED's cathode mark when it is picked |
| USBLC6-2SC6 (U301) | SOT-23-6 | 1 I/O1, 2 GND, 3 I/O2, 4 I/O2, 5 VBUS, 6 I/O1 | ST-USBLC6-2.pdf p1 (functional diagram, top view) | OK |
| ~~BSS138 (Q704)~~ (MainBoardNucleo fix 2: Q704 and Q729 are now Q_NMOS_GSD, the 60 V logic-level line; row removed) | SOT-23 | 1 G, 2 S, 3 D | onsemi-BSS138.pdf p1 (marking diagram: 1 gate, 2 source, 3 drain) | — |
| DMN10H220L (Q706, Q707) | SOT-23 | 1 G, 2 S, 3 D | Diodes-DMN10H220L.pdf p1 (pin-out, top view) | OK |
| N-FET 60V >=0.5A, Rds(on) spec'd at Vgs 2.5V / N-FET 60V SOT (Q303, Q402, Q701, … (34)) | SOT-23 | 1 G, 2 S, 3 D | part TBD; the industry SOT-23 FET pinout, as onsemi-2N7002L.pdf p1 and Diodes-DMN10H220L.pdf p1 | OK; the part picked must be G-S-D |
| MMBT3904 (Q301, Q302) | SOT-23 | 1 B, 2 E, 3 C | onsemi-MMBT3904.pdf p1 (1 base, 2 emitter, 3 collector) | OK |
| BSS84 (Q906) | SOT-23 | 1 G, 2 S, 3 D | onsemi-BSS84.pdf p1 (marking diagram: 1 gate, 2 source, 3 drain); Nexperia sheet refused (403) | OK |
| P-FET -60V >=1.5A SOT-23 / P-FET 60V SOT-23 (Q401, Q702, Q722, … (5)) | SOT-23 | 1 G, 2 S, 3 D | Diodes-ZXMP6A13F.pdf p1 (pin-out, top view; the candidate for Q401/Q702/Q722, same pinout assumed for Q1501 TBD) | OK |
| AO3401A (Q1902) | SOT-23 | 1 G, 2 S, 3 D | AOS-AO3401A.pdf p1 (top view) | OK |
| P-FET 60V >=30A low Rds(on) / P-FET 60V >=3A / P-FET 60V >=5 (Q101, Q708, Q710, Q1101) | DPAK (TO-252) | 1 G, 2 D, 3 S | Vishay-SQD50P06-15L.pdf p1 (TO-252 top view G-D-S, drain connected to tab); KiCad TO-252-2 pad 2 = tab | OK; Q708 and Q1101 (TBD) must also be G-D-S with the drain on the tab |
| HYG025N06LS1C2 (Q719, Q1001) | PDFN5x6 (TDSON-8-1) | 1 S, 2 S, 3 S, 4 G, 5 D | HUAYI-HYG025N06LS1C2-viaLCSC.pdf p1 (PDFN8L 5x6: S S S G, pin 1 marked; drain pins 5-8 and pad); KiCad TDSON-8-1 joins 5-8 and the pad as pad 5 | OK (land pattern vs TDSON-8-1 still TO VERIFY) |
| BUK9M120-100EX (Q901, Q902, Q903, Q904) | LFPAK33 | 1 S, 2 S, 3 S, 4 G, 5 D | Nexperia-BUK9M120-100EX-viaLCSC.pdf p2 (pinning: 1-3 S, 4 G, mb D); KiCad LFPAK33 pad 5 = mb | OK |
| LMR36520ADDAR (U201, U1101) | HSOIC-8 (DDA) | 1 PGND, 2 VIN, 3 EN, 4 PG, 5 FB, 6 VCC, 7 BOOT, 8 SW, 9 EP | TI-LMR36520.pdf p4 (Table 5-1) | OK |
| AP2112K-3.3 (U302, U1102) | SOT-23-5 | 1 VIN, 2 GND, 3 EN, 4 NC, 5 VOUT | Diodes-AP2112.pdf p2 (pin descriptions, SOT25) | OK |
| LM2936MP-3.3 (U1201) | SOT-223 | 1 IN, 2 GND, 3 OUT | TI-LM2936.pdf p3 (DCY: 1 IN, 2 and 4 (tab) GND, 3 OUT); KiCad SOT-223-3_TabPin2 tab = pad 2 | OK |
| TPS7A4001DGNR (U2001, U2003, U2005, U2007) | HVSSOP-8 (DGN0008B) | 1 OUT, 2 FB, 3 NC, 4 GND, 5 EN, 6 NC, 7 NC, 8 IN, 9 GND | TI-TPS7A4001.pdf p3 (DGN: 1 OUT, 2 FB, 3/6/7 NC, 4 GND, 5 EN, 8 IN, PowerPAD to GND) and p21-p23 (package DGN0008B); KiCad's TPS7A4101DGN symbol has the same pins and the DGN0008B footprint | OK (new in Draft11: the wheel-sensor LDOs) |
| TPS2116DRL (U202) | SOT-583-8 | 1 GND, 2 VOUT, 3 VIN1, 4 PR1, 5 MODE, 6 VIN2, 7 VOUT, 8 ST | TI-TPS2116.pdf p3 (pin functions) | OK |
| TPS22917DBVR (U203) | SOT-23-6 | 1 VIN, 2 GND, 3 ON, 4 CT, 5 QOD, 6 VOUT | TI-TPS22917.pdf p4 (DBV pin functions) | OK |
| LM74700-Q1 (U708) | SOT-23-6 | 1 VCAP, 2 GND, 3 EN, 4 CATHODE, 5 GATE, 6 ANODE | TI-LM74700-Q1.pdf p3 (DBV) | OK |
| UCC27511ADBVR (U1001) | SOT-23-6 | 1 VDD, 2 OUTH, 3 OUTL, 4 GND, 5 IN-, 6 IN+ | TI-UCC27511A.pdf p3 (DBV) | OK |
| TPS3808G30DBVR (U1719) | SOT-23-6 | 1 RESET, 2 GND, 3 MR, 4 CT, 5 SENSE, 6 VDD | TI-TPS3808.pdf p4 (DBV, Table 5-1) | OK |
| G5V-2 DC24 (K1) | G5V-2 (DIP-16 grid, 8 pins) | 1 =K1_COIL_HI, 16 =K1_COIL_LO, 4 =STOP_RET, 8 =K1_HOLD, 6 =NC, 13 =STOP_RET, 9 =CHAIN_K, 11 =NC | Omron-G5V-2.pdf p4 (bottom view: coil 1, 16; pole A COM 4, NC 6, NO 8; pole B COM 13, NC 11, NO 9) | OK: the hold (K1_HOLD) and CHAIN_K are on the NO contacts, both COMs on STOP_RET |
| SN74LVC1G125DCKR (U304, U305, U1103, … (6)) | SC-70-5 (DCK) | 1 OE, 2 A, 3 GND, 4 Y, 5 VCC | TI-SN74LVC1G125.pdf p3 (DCK = DBV: 1 OE, 2 A, 3 GND, 4 Y, 5 VCC) | OK |
| J_PACK (J101) | XT60PW-M | 1 =PACK_IN, 2 =GND | Amass-XT60PW-M-viaLCSC.pdf p2 (PCB layout: two contacts 7.20 mm apart; polarity not marked) | OPEN: the drawing doesn't say which contact is +. Pad 1 is + on this board; check the housing's moulded +/- against pad 1 before the first fit |
| Micro-Fit 3.0 2x12 (J1802, J1803) | Micro-Fit 3.0 2x12 (43045-2400) | pads 1–24, see pin_audit.py | KiCad footprint: pads 1-12 in one row, 13-24 in the other, as the Conn_02x12_Top_Bottom symbol; Molex sales drawing not reached (molex.com didn't answer) | OPEN (open item 40): numbering matches symbol to footprint; which row faces the board edge is to agree with the power board, and the Molex drawing is still to read |
| J_CONTACTOR / J_CONTACTOR2 / J_WS1 / J_WS2 / J_WS3 / J_WS4 (J702, J703, J2001, … (6)) | Micro-Fit 3.0 1x4 (43650-0400) | 1 PIN1, 2 PIN2, 3 PIN3, 4 PIN4 | KiCad footprint: pads 1-4 in one row as the symbol; Molex drawing not reached. Wheel ports: 1 PWR, 2 SIG, 3 spare, 4 GND = the ATS667's own order (Allegro-ATS667.pdf p2: 1 VCC, 2 VOUT, 3 TEST, 4 GND) | OK (J702 and, new in Draft11, the four wheel-sensor ports J2001-J2004) |
| J_PUMP (J1001) | Mini-Fit Jr 2x1 (5569-02A2) | 1 =PUMP_PWR, 2 =PUMP_LO | KiCad footprint: pad 1 and pad 2 one per row; Molex drawing not reached | OK for the board; the pump cable must put + on pin 1 |
| USB-C 16P (J301) | USB-C 16P (HRO TYPE-C-31-M-12) | pads 1–17, see pin_audit.py | HRO-TYPE-C-31-M-12-viaLCSC.pdf p1 (contact names A1-B12); KiCad pads use the same names | OK |
| ESP-Prog 2x3 (J1902) | 2x3 2.54 mm (ESP-Prog) | 1 =ESP_EN, 2 =NC, 3 =U0RXD, 4 =GND, 5 =U0TXD, 6 =ESP_IO0 | Espressif ESP-Prog guide (web page, from Draft7: 1 EN, 2 VDD, 3 TXD, 4 GND, 5 RXD, 6 IO0); KiCad 2x03 odd/even numbering = the guide's | OK (ESP-Prog pinout still TO VERIFY, DNP) |

**Still open in the audit:**
- **XT60 (J101) polarity** comes from the footprint's own pad labels; the Amass drawing wasn't reached.
- **Micro-Fit 2x12 (J901–J904) numbering** follows KiCad's footprint; the Molex drawing was refused (HTTP 403, not worked around).
- **Rows marked "by package convention"** (BAS416, BZT52 and others) weren't checked against a maker sheet: the sheet was refused or not downloaded.

### Task B: AT_LIMIT_N on drive-port pin 22

The spec row is now **"22 | AT_LIMIT_N (power board) / MDDS_TX (MDDS30 mode only)"**.

- **H7Main (2026-12-26): the pull-up moved to 3V3_MOTOR** (R1828/R1830; `Research/2026-12-25-Mdds30RxSafeState.md`, section 7). It holds the MDDS30's RX at UART idle whenever the MDDS30 is powered, whatever PERIPH does, and leaves no path from pin 22 to 3V3_PERIPH. The high level at U504 is now 3.201 V (LM2936 minimum, TI-LM2936.pdf p.6) × 100/120 = 2.67 V against the TCA9535's VIH of 0.7 × 3.4 V (3V3 at its high corner) = 2.38 V (figures from the research note, section 7): **only 0.29 V of margin at the corners** (was 2.75 V). A later change to the 3V3_MOTOR regulator must keep that margin. U1505 (VIH 2.0 V) is fine. The text below is Draft11's, kept for history.
- **Read path, each port:** 10k pull-up to 3V3_PERIPH (R_PF_ATL_PU / R_PR_ATL_PU; **3V3_MOTOR since H7Main**), then 10k series and 1 nF to PF_ATL / PR_ATL. A 100k pull-down there (R514, R515) holds a defined low with PERIPH off.
  - **Inputs:** U504 **P06 (front) and P07 (rear)**, never 0x48. Also U_MODBUF4, which drives J1501 pins 34/35 through 330R for mode B.
  - **Back-feed:** the same rules as the other port pins: one pull-up, to 3V3_PERIPH only, and no pull-up on the MDDS buffer side.
- **Level and timing:** high at U504 = 3.3 × 100k / 120k = 2.75 V, against VIH 0.7 × 3.6 = 2.52 V. The RC is 10 µs, against a flag stretched to ≥ 30 ms worst case, 47 ms nominal (the power board's U205 with R212 100k 1 % and C212 470 nF X7R; `design_calcs.py`, `draft11()`). All documents state ≥ 30 ms; see rule 14.
- **MDDS_TX can't fight a power board.** The buffers' OE_N is pulled up to 3V3_MOTOR, so they are off at power-up. It is pulled low only by two FETs in series:
  - Q_MDDS_OE1, gate MDDS_EN = U1709 (74LVC1G11): jumper in MDDS30 AND ONB_N AND front board absent (PF_BOARD_PRESENT_N high);
  - Q_MDDS_OE2, gate PR_BOARD_PRESENT_N: rear board absent.
  - So a power board on either port turns both buffers off, whatever the jumper says.
- **Series resistors:** the MDDS series resistors (R1209, R1210) are now 330R. If a buffer ever drives against the open-drain low, it is limited to 3.6 V / 330R = 11 mA.
- **Firmware rule:** **while AT_LIMIT_N is low, firmware takes both of that board's wheels at the cap.**
- **Flag: MDDS30 mode with PERIPH off.** (Closed in H7Main, 2026-12-26: with the pull-up on 3V3_MOTOR, RX idles high whenever the bus is up.) Draft10's 10k pull-ups from the MDDS buffers to 3V3_MOTOR are gone, because they would back-feed 3V3_PERIPH through pin 22. So with PERIPH off, the MDDS30's RX now sits low instead of idling high. **TO VERIFY** what the MDDS30 does with RX held low; otherwise firmware keeps PERIPH on whenever the bus is up in MDDS30 mode.
- **D1705 is gone** (its job is done by the FET pair). U1702 (U_JMP) is now a 74LVC1G14 (ONB_N → ONB), and U_JMP2 makes MDD from MDD_N.

### Task C: the four wheel-speed inputs (sheet 20)

**Pins (Firmware's rules: direct GPIOs, no strap pins 0/2/5/12/15, no flash pins 6–11):**

| Sensor | Mode A: ESP32 | Module pin | Mode B: J1501 pin | H7 timer pin (all four TO AGREE with Firmware) |
|---|---|---|---|---|
| WS1 | GPIO27 (was TRK_PWR_EN) | 12 | 29 | PA0, TIM2_CH1/ETR |
| WS2 | GPIO26 (was MODEM_PWRKEY) | 11 | 30 | ~~PA6~~ (SPI1_MISO); **Draft12c: PB4, TIM3_CH1** |
| WS3 | GPIO34 (was CHARGER_PRESENT; input-only, fine for this) | 6 | 32 | PD12, TIM4_CH1 |
| WS4 | GPIO14 through LNK_E14_A (my pick) | 13 | 33 | ~~PH10~~ (not on the LQFP144); **Draft12: PE5, TIM15_CH1** |

- **Why GPIO14 is my pick:**
  - In mode A it was the ONB_N sense, which is redundant: U1601 P04 reads the same jumper.
  - In mode B it stays SPI CS (LNK_E14_B), and the H7 counts all four sensors.
- **H7 timer pins:** these depend on the module's own pinout (A4). Draft12 checked all four in ST's STM32H745xI datasheet (DS12923, Tables 8 and 9): PA0 (TIM2_CH1/ETR, also TIM5_CH1), PA6 (TIM3_CH1), PD12 (TIM4_CH1), PE5 (TIM15_CH1, LQFP144 pin 4). **Draft12c: WS2 moves to PB4** (PA6 is SPI1_MISO). **TO AGREE with Firmware** (see the H7 pin table in "Draft12 vs Draft11").
- **Moved to U504 (TCA9535PWR, 0x22; A0 = GND, A1 = 3V3, A2 = GND; INT not used):**
  - P10 TRK_PWR_EN (out; R408 4.7k pull-down holds the tracker off at reset);
  - P11 MODEM_PWRKEY (out; R407 10k);
  - P12 CHARGER_PRESENT (in). **HIGH = charger plugged in.** The charger ties XLR pin 3 to pack negative, which pulls CHG_INH_N to ~0.44 V; U801 (74LVC1G14, inverting) then drives CHARGER_PRESENT high through R803. With no charger, R802 holds CHG_INH_N high and P12 reads LOW (so does a broken inhibit wire). This replaces the 2026-12-22 pin plan's "low = plugged in" (`Research/PinPlanFromFirmware.md`, GPIO34 row).
  - P00–P07 keep their Draft10 jobs, except P06/P07, which are now AT_LIMIT_N; P13–P17 are spare, with 100k pull-downs.
  - **Address:** 0x22, so nothing at 0x48. The bus now holds 0x20, 0x21, 0x22, 0x3C, 0x4A, 0x4B, 0x4C.
- **CHARGER_PRESENT wake: Firmware to decide.** It no longer wakes the ESP32 from deep sleep (the spec had ext1 "any high" on GPIO34 + GPIO39).
  - Option 1: a timer wake to poll it.
  - Option 2: a diode-OR from CHARGER_PRESENT onto START_SENSE (GPIO39), one part. **Not done.**

**Each channel:**
- **Connector:** Micro-Fit 3.0 1x4 (43650-0400, locking, LCSC C277684, the same part as J702): 1 PWR, 2 SIG, 3 spare (a second sensor later), 4 GND. Pins 1, 2, 4 follow the ATS667's own order (Allegro-ATS667.pdf p2: VCC, VOUT, TEST, GND).
- **Supply:** its own TPS7A4001 LDO (LCSC C55006).
  - Its current limit (51–200 mA) and thermal shutdown mean a shorted cable drops only that channel (TI-TPS7A4001.pdf p5).
  - **JP_WSn_5V fitted: 5.11–5.21 V** (the default, for the ATS667). **Open: 10.91–11.14 V** (for 12 V-class inductive sensors). VREF tolerance is from p5; the divider is 100k + 68k over 20k 1 %.
- **Switching:** SENS_VIN goes through F_SENS from PACK_PROT (Draft12: a 1.1 A, 48 V PTC; Draft11's was an unspecified 1812 "1A"), then P-FET Q_SENS, driven by PERIPH_EN. **Zero parked current**, and the sensors are off whenever PERIPH is.
- **Conditioning:**
  - 10k pull-up to the channel's own supply (never a logic rail); 10k series, 22k to GND and 1 nF;
  - a BZT52C5V1 clamp, then a 74LVC1G14 Schmitt on 3V3_PERIPH, then 1k to the GPIO, with 100k to GND at the pin;
  - with the sensor off, the input reads low and nothing back-feeds: the Schmitt runs from 3V3_PERIPH, which is off when the sensor supply is.
- **Numbers** (`design_calcs.py`, `draft11()`; thresholds from TI-SN74LVC1G14.pdf p5):

| Item | Value |
|---|---|
| Design rate | 4.5 m/s, 15 cm wheel, 100 teeth = **955 Hz; designed for 1 kHz** (today's 13 in wheel with 40 teeth: 174 Hz) |
| High at the Schmitt (5 V setting, sensor off) | 2.68–2.73 V vs VT+ max 2.22 V at 3.6 V: **margin ≥ 0.46 V** |
| Low (ATS667 on, Vsat ≤ 0.25 V, p3) | 0.17 V vs VT− min 0.84 V: **margin 0.67 V** |
| RC corner (1 nF) | 15 kHz sensor off / 23 kHz on: 15× the design rate, 3× the 5 kHz minimum. Edge delay ≤ 13 µs |
| 24 V on SIG (miswire) | 1.9 mA into the clamp, 36 mW per resistor: survives indefinitely **with the sensor connected** (Draft12, nit 4). With the port empty, R_WSn_PU back-drives WSn_PWR and FB passes its 2 V maximum |
| ESD | 10k series + 1 nF + 5.1 V zener is the clamp. **There is no separate connector TVS**; the zener takes the residue after the 10k. Bench-verify with a gun if the cables run near the motors |
| LDO dissipation | ≤ 288 mW (29.2 V in, 5.16 V out, 12 mA): +19 °C |
| Worst case on SENS_VIN | 4 × 200 mA = 0.8 A if all four cables short, for ≤ 1 s each at 200 mA (Draft12: each channel's PTC trips); F_SENS 1.1 A hold |

**The sensor (all figures sourced; prices are LCSC listings read 2026-12-23):**

| Sensor | Rate | Supply | Price | Verdict |
|---|---|---|---|---|
| **Allegro ATS667LSGTN-T** (Hall gear-tooth IC, back-biased, open-collector) | ~12 kHz; true zero speed; air gap 0.5–2.5 mm | 4.0–24 V, ≤ 12 mA | C163269: $6.26 (1), $4.37 (100); 1,345 in stock | **Recommended.** Reaches 1 kHz with a wide margin. Bare 4-pin SIP: it needs a potted holder (Owner's mechanical job). Allegro-ATS667.pdf p2–p4, p11 |
| Allegro ATS617 | ~12 kHz, but not true zero speed (≥ 10 rpm) | same class | C163270: $5.33 / $3.59 | Cheaper option if zero speed doesn't matter. Allegro-ATS617.pdf |
| LJ12A3-4-Z/BX (inductive NPN, M12 housing) | **~400 Hz** | 6–36 V, < 15 mA, residual < 2 V | about $3.95 (PiShop) | **Does not reach 1 kHz.** Fine for today's 174 Hz. Use the 11 V setting and fit 22k for R_WSn_S (at its 2 V table residual the node would sit at 1.38 V, above VT− min; bench-verify). Source is a reseller's copy of the HEYI table, not a maker sheet |
| Autonics PR12-2DN | 1.5 kHz | 12–24 V | about $20–37 (unconfirmed) | Housed option that reaches 1 kHz. Autonics-PR-DC3Wire-viaFarnell.pdf |

- **Tone ring:** all of these need a **ferrous** tone ring.
- **No free higher rating:** the ATS667 is already the higher-rated part. Nothing faster costs the same.
- **VR footprint verdict: not worth it.**
  - A variable-reluctance (VR) sensor needs an interface IC per channel: MAX9924 at about $3.64 each; LM1815 is obsolete.
  - Its output also falls away at low speed, and it gives nothing at zero speed.
  - The Hall IC is cheaper per channel and better at low speed.
  - **Housed Hall sensors cost much more:** ZF GS100102 about $61; Honeywell 1GT101DC is obsolete.

**Mode B:** U_MODBUF3 (SN74LVC125A on MOD_3V3, Ioff) buffers WS1–WS4 to the module through 330R each, the same rule as every other module input. U_MODBUF4 does the same for AT_LIMIT_N; its spare channels have OE high and inputs tied low. (Draft12c: channel 3 now carries K_BUF to J1501 pin 37, M_KBUF, for the H7's breaks; channel 4 stays spare.)

### BOM fixes

- **In-stock alternates:** C2651913 (not C181970) and C7833 (not C23654). C6085 (not C12401) is set too, but no part uses it any more: the one 2G14 became two 1G14s (U1707, U1722) for the MDDS interlock.
- **LMR36520:** C2879422 (TI LMR36520ADDAR; 318 in stock) replaces C1858395.
- **F103: Bel Fuse 0679L2000-01, not at LCSC** (MainBoardOptoInputs 7, the lead's call on item 72). 2 A fast-acting 2410, 125 V; DigiKey lists it as 0679L2000-01; other listings (Heilind, Avnet, Online Components) unchecked for stock. The LCSC field says so: JLC global sourcing, or hand-fit (the Owner's purchase).
- **ATO holders (F101, F1001): HAND-FIT.** No in-stock holder fits the 2-pin Pudenz footprint at 15 A.
  - **Option:** Littelfuse 178.6165.0002, C207061 (30 A, KiCad `FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165`, 8 pins).
  - **Why it isn't fitted:** KiCad's description says it is for PCBs up to 1.5 mm, and this board is 1.6 mm. The Littelfuse drawing was refused (HTTP 403, not worked around).
  - **Lead to decide:** swap the footprint, or keep hand-fit.
- **Line merges:** 65 parts changed, 23 lines gone. Each merge uses a part that is already on the board or is the same part bought under one name:

  | From | To | Parts | Why it's free |
  |---|---|---|---|
  | 1M 1% | 1M | R201, R717, R736, R1101, R1614, R1615, R1616, R1617, R1702, R1705, R1707, R1710 | same part: the 1M line (C22935) is already 1 % |
  | 2.2uF | 2.2uF X7R 10V | C701 | the 2.2 uF X7R 10 V 0805 line |
  | 1uF X7R | 1uF X7R 25V | C702 | the 25 V X7R 0805 line |
  | 1N4148W | BAS416 (low-leakage Si, SOD-323) | D702, D1004 | BAS416 SOD-323 (75 V, 200 mA, lower leakage) |
  | ES1D | ES2D (2A 200V fast Si) | D704, D706, D901, D903, D905, D907 | ES2D SMB: same family, 2 A; bigger pad |
  | S2M | ES2D (2A 200V fast Si) | D709, D717 | ES2D SMB: 200 V is ample on a 24-29 V rail; faster |
  | 2N7002 | N-FET 60V SOT-23, Rds(on) spec'd at Vgs 2.5V (TBD) | Q711, Q714, Q716, Q717 | the logic-level N-FET line (gates at 7-12 V) |
  | 74LVC1G17W5-7 | SN74LVC2G17DBVR | U704, U902, U905 | one half of a 74LVC2G17 (2A tied low, 2Y open) |
  | 220nF 25V X7R | 220nF 100V X7R | C716 | the 220 nF 100 V 1206 line (C716; moved 1 mm in Layout1b) |
  | 10k 1% | 10k 0.25W | R751 | same part: the 10k line (C25804) is 1 % (0603); in 1206 the 10k 0.25W line |
  | 1.00M 0.1% | 1M 0.1% | R764 | same part, one spelling (C326730) |
  | SN74LVC1G32DBVR | SN74LVC1G0832DBVR | U721, U901, U1717 | 74LVC1G0832 with B tied high: Y = A OR C |
  | SN74LVC1G08DBVR | SN74LVC1G11DBVR | U722, U904, U1706, U1708, U1720, U1721, U1803, U1806 | 74LVC1G11 with the third input tied to VCC (**[job 0d]** U722's is K1_ON now) |
  | 1uF 16V X7R | 1uF X7R 25V | C910 | the 25 V X7R 0805 line (higher rating, same size) |
  | 4.7uF 25V | 4.7uF 100V | C1001 | the 4.7 uF 100 V 1210 line |
  | 100k 1% | 100k | R1606, R1607, R1608, R1609, R1610, R1611, R1612, R1613 | same part: the 100k line (C25803) is already 1 % |
  | 15nF C0G | 15nF C0G 1% | C1606, C1607, C1608, C1609 | the 1 % C0G line (C2169427); tighter |
  | 10M 1% | 10M | R1626 | same part as the 10M line (C7250) |
  | 10k 1% | 10k | R1630, R1632, R1634, R1636 | same part: the 10k line (C25804) is 1 % (0603); in 1206 the 10k 0.25W line |
  | 100nF X7R | 100nF | C1716 | same part (C14663, 50 V X7R) |
  | 74LVC2G14GW,125 | SN74LVC1G14DBVR ×2 | U1707 (ONB_N → ONB), U1722 (new, MDD_N → MDD) | the 1G14 line already exists for the wheel Schmitts; one more part, one less line |
  | SN74LVC1G00DBVR | SN74LVC1G11DBVR | U1709 (now MDD AND ONB_N AND PF_BOARD_PRESENT_N) | Task B's interlock needed a 3-input AND anyway |
  | BAT54 (Schottky) | removed | D1705 | Task B: the FET pair replaces the diode |

  - **Not merged:** the odd 0.1 % values (1.96M, 1.18M, 1.65M, 54.2k and others). They set the safety timers.
  - **No 0.1 % 0603 is stocked** for 1.96M, 1.18M, 1.65M or 54.2k (54.2k exists at 0.1 % only in 0402). 1 % parts exist (C5126101, C423001, C2999469). **The lead should decide:** accept 1 %, which needs the timing re-run, or go to 0402.
- **LCSC codes:** 146 lines had no code, and now 31 do (13 of them SMT). Basic parts were used where one exists, and a merged part takes the code its new line already has. Still without a code:
  - the TBD N-FETs (the 32 logic FETs, Q713, the DPAKs, Q1501, BUK9M120): they need the Owner's part pick;
  - 1 µF C0G 1206: none stocked;
  - the four 0.1 % values above, 150k and 15k (0603, not looked up), BZT52C5V6, the 5 A mini blade holder, the 0.1 A PTC (TO SIZE), the 5 W resistors and the thermal cutoff;
  - the headers, test points and M3 holes.
- **Low stock to watch:**
  - 74LVC1G0832: 675 in stock;
  - 15 nF C0G 1 %: 165 in stock;
  - LM2936MP-3.3: 31 in stock (TECH PUBLIC alternative C42394083);
  - ZXMP6A13F: the code is TECH PUBLIC C3021114 (the Diodes part, C154761, has 6 in stock). Its rating against the 0.8 A worst case isn't checked yet.
- **TO VERIFY:** the 4.7 µF 100 V 1210 DC-bias derating at 11 V.

## ERC (Draft12c)

**1 error, 0 warnings:** the same intended U302/U303 tie. **Netlist check:** 859 parts (46 DNP), 474 nets (new: KBUF_B, M_KBUF), 0 pin mismatches, 541 structural checks (two new: J1501 pin 37 is M_KBUF; the M_KBUF path from K_BUF through U1505 channel 3 and R1566), 0 problems; 2,494 pads (64 on the NC list); 49 audit rows, 212 parts, 874 pads. **Negative tests:** 16 of 16. **Diagram check:** 64 wires, 0 problems. **Designators:** existing ones unchanged; new D2010–D2013 (sheet 20) and R1566 (sheet 15).

## ERC (Draft12b)

**1 error, 0 warnings:** the same intended U302/U303 tie. **Netlist check:** 854 parts (42 DNP), 472 nets (new: PW_TAP_M), 0 pin mismatches, 539 structural checks, 0 problems; 2,484 pads; 49 audit rows. **Negative tests:** 16 of 16. **Diagram check:** 0 problems. **Designators:** R760, R762, R765 change value (R762 and R765 to 0805); R778 is new. Nothing else changed.

## ERC (Draft12)

**1 error, 0 warnings:** the same intended U302 VOUT ↔ U303 V3 tie as every draft.

**Netlist check:** 853 parts (42 DNP), 471 nets, 18 sheets, 0 pin mismatches. 539 structural checks (Draft11: 519), 0 problems. 2,482 footprint pads (66 on the NC list), 49 audit rows covering 208 parts and 866 pads.

**New checks:**
- **each wheel channel:** the LDO's OUT is on WSn_LDO; the BAT41 has its anode on WSn_LDO and its cathode on SENS_VIN; a PTC (Device:Polyfuse) joins WSn_LDO to WSn_PWR; nothing but the LDO, its caps, divider, JP, Schottky and PTC sits on WSn_LDO (so the port can't bypass the PTC);
- **S3:** Q_SW_K, Q_DIS_OFF, Q_TRIP_OFF and Q_PRE_K must be 2N7002s;
- **the audit:** 11 new rows (above); a pin KiCad marks "+no_connect" (an open output) now matches its type;
- **the gate checks** read the ORs as 1G32s again.

**Negative tests:** 16 of 16 as expected (15 broken copies plus the good netlist). New: the S1 Schottky reversed, and port 3 fed straight from its LDO.

**Diagram check:** 64 wires (135 part-on-net links) and 154 designators against the Draft12 netlist: 0 problems.

**Deterministic:** a re-run gives byte-identical files.

## ERC (Draft11)

**1 error, 0 warnings:** the same intended U302 VOUT ↔ U303 V3 tie as every draft. **New PWR_FLAG:** SENS_VIN (sheet 20), the wheel-sensor supply after Q_SENS.

**Netlist check:** 841 parts (38 DNP), 467 nets, 18 sheets, 0 pin mismatches. 519 structural checks (Draft10: 415), 0 problems. 2,461 footprint pads (66 on the NC list), 38 audit rows covering 150 parts and 549 pads.

**New checks:**
- the two pad rules and the audit (above);
- **AT_LIMIT_N:** pull-up to 3V3_PERIPH only (H7Main: 3V3_MOTOR only); the 330R from each MDDS buffer; no pull-up on the buffer side; series R to U504 P06/P07 with a pull-down;
- **the MDDS OE interlock:** gate inputs; two FETs in series; nothing else on MDDS_OE_N; a pull-down on MDDS_EN;
- **the moved signals:** on U504 P10–P12, with pull-downs on its outputs;
- **wheel inputs, each channel:** on GPIO27/26/34/14; none on a strapping pin; Schmitt on 3V3_PERIPH; series R and pull-down at the GPIO; pull-up only to its own supply; RC, divider and clamp; LDO IN/EN on SENS_VIN; the connector pinout;
- **SENS_VIN:** switched from PERIPH_EN;
- **J1501:** pins 29–35;
- **the gate checks:** now read gates built from the merged parts (an AND2 as a 1G11 with one input high, an OR2 as a 1G0832 with B high, a buffer as half a 2G17).

**Diagram check:** 64 wires (135 part-on-net links) and 154 designators against the Draft11 netlist: 0 problems.

**Designators:** every Draft10 designator keeps its part or its job, except these:
- **Changed:** U504 is now a TCA9535; R514/R515 are AT_LIMIT_N pull-downs; R1209/R1210 are 330R; U1702 is a 1G14; U1709 is a 1G11; D1002 has its new pin map; and the merged parts listed above.
- **Gaps:** D1705 and the Draft10 MDDS pull-ups.
- **New:** sheet 20 (J2001–J2004 and their parts), U_MODBUF3/U_MODBUF4 and their resistors, Q_MDDS_OE1/2, R_MDDS_EN_PD, U_JMP2, the AT_LIMIT_N resistors and caps, and five U504 spare pull-downs.
- **Deterministic:** a re-run gives byte-identical files.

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

### Firmware rules for Draft10 (the full list; supersedes Draft9's). Draft12 fixes rule 6 and adds rules 13–17

1. **WWDG reset scope (S4):** both cores set WW1RSC = WW2RSC = 1 at every boot and read it back every tick; a 0 blocks arming. No CPU-local resets in the field.
2. **REMOTE_START (S5):** the core that owns the TCA9534 credits its own P4 pulse as "Start seen". It pulses P4 high for 200 ms, then low (≥ 50 ms low between pulses), and writes P4 low first at boot.
3. **TCA9535 outputs (S7):** write the output registers to 0 first at boot, then make the pins outputs.
4. **ADS7828:** PD1 = 1 (internal reference on) in every command while awake; PD = 00 only before deep sleep. **U1603: read REGEN_I and REF_SENSE single-ended and subtract; never differential** (−IN must stay within ±0.2 V of ground, SBAS181C).
5. **I²C:** never write to 0x48.
6. **PERIPH first:** before trusting P1 (ESTOP_SENSE), the jumper bits P04/P05 or anything else on 3V3_PERIPH, **check PERIPH_OK (U504 P05, on the TCA9535; Draft12 fix) is HIGH**, a PERIPH-powered input. With PERIPH off, P1 reads LOW, which means "released": the unsafe direction.
7. **PERIPH timing:** PERIPH stays on **≥ 50 ms before arming**, and stays off **≥ 50 ms before turning back on** (so the supervisor and the RCs reset fully).
8. **Failed arms:** **at most 2 failed arms in a row** (F703's sake: each dead-short arm puts up to ~62 J into R723). After 2, **only a Start press at the robot clears the lockout, and only after a 60 s cool-down** (estimate, to confirm on the bench by measuring R723's and F703's temperature after two dead-short arms). REMOTE_START does not clear it. **The count survives resets but not a power-off** (keep it in RTC memory, not flash).
9. **Bus checks, timed from K_BUF going high** (Draft10; replaces Draft9's "0.3 s after Start", the lead's error). Firmware takes K_BUF's edge as **the first 10 ms poll after Start with TCA9534 P2 (K1_SENSE) HIGH and P7 (K1_COIL_SENSE) LOW**. MOTOR_POWER_SENSE (GPIO35) must be **≥ 40 % of PACK_SENSE (GPIO36) at 0.3 s** and **≥ 85 % at 1.0 s** (same /15 ratio on both). Either failing drops the heartbeat and **counts as a failed arm** (rule 8). The slowest healthy charge (16 V, 8.45 mF, 27R +5 %) is 63 % at 0.3 s, and the contactor has closed by 0.90 s (87 % on precharge alone at 1.0 s).
10. **VREF:** calibrate per wheel; gain 0.625 (0.618–0.632), full scale 2.06 V typ. **Cap the DAC code per wheel at its calibrated 60 A code.** Until a wheel is calibrated, use **2038** as the fallback: **60.0 A at the best corner and 30.3 A at the worst** (61.5 A / 29.7 A with the DAC's errors). Draft12c: corrected from "about 33 A", figures from the lead's checked calibration study (2026-12-23). The best-corner figure matches the formula under "VREF" below: 4096 × (60 × 18 × 0.99 mΩ) / (3.4 V × 0.632) = 2038.
11. **BUS_GOOD_FAST** is TCA9535 P11. The brakes use their own ~30 ms copy, so **command no torque until about 50 ms after BUS_GOOD_FAST returns, and for 50 ms after every arm** (agreed with Firmware; the brakes may release up to 30 ms after the drivers re-enable).
12. **Weld detection (GPIO35):** allow about **5.2 s** worst case (EST) for the bus to fall to BUS_GOOD_FAST's 11.6 V threshold: the 1.34 s brake-then-coast hold, plus τ = 470 Ω +5 % × 8.45 mF = 4.17 s times ln(29.4/11.6), 3.88 s. To be measured with the bus capacitance of "Values to verify" item 14. Coasting wheels can hold the bus up longer: their back-EMF comes through the drivers' body diodes while the robot rolls (MainBoardRouteSmall fixes 2, 2026-12-30). In mode B, the module must be powered.
13. **U504 at boot (Draft12, checker S5 (a), word for word):** At boot, read U504's configuration register. If every pin is an input (a power-on reset), write the output registers (all off) and then the configuration. If the pins are already outputs (a warm reset), keep TRK_PWR_EN as it is and release MODEM_PWRKEY first thing. (For U504 this replaces rule 3; rule 3 stays for U1601.)
14. **(S5 (b))** Poll U504 at least every 20 ms, for AT_LIMIT_N's ≥ 30 ms flag (47 ms nominal). A U504 reading older than 30 ms counts as AT_LIMIT_N low. (2026-12-25: was "every 25 ms" for "≥ 35 ms". 35 ms used X7R's typical drift at 85 °C; 30 ms holds at its ±15 % class limit and with ~5 % aging, EST: `design_calcs.py`, `draft11()`. The 10 ms margin is kept.)
    - **Bench calibration is the exception (2026-12-25, checker):** there, a U504 reading older than 30 ms during a hold **aborts the hold**. Counting it as "low" would let a stale reading pass the "low by the first poll ≥ 10 ms after enable" chop check without the chop ever being seen (`Research/2026-12-23-CurrentCapCalibration.md`, the stop and abort lists).
15. **(S5 (c))** Gate AT_LIMIT_N on PERIPH_OK and BUS_GOOD_FAST. (H7Main, 2026-12-26: "and BUS_GOOD_FAST" added with the re-net of R1828/R1830 to 3V3_MOTOR. With the bus down, pin 22 has no pull-up, so AT_LIMIT_N reads low ("at limit") and must be ignored. This covers both reads: U504 P06/P07 and the module's (U1505 → J1501 pins 34/35). Without the gate, a bus-down "at limit" would fill Firmware's A5/I² bucket and heat estimate. Source: `Jobs/2026-12-RobotBoard/Research/2026-12-25-Mdds30RxSafeState.md`, section 7.) (2026-12-25: CHARGER_PRESENT is no longer gated. Its whole path, R802's pull-up, U801 and U504, is on always-on 3V3, so it reads true with PERIPH off, and the gate would stop Firmware reading the charger early in a timer wake, before PERIPH is on.)
16. **(S5 (d))** Charger wake by timer (Option 1).
17. **Wheel channels (Draft12, the S2 backstop; Draft12b, as Firmware will build it):**
    - It trips on **"dead and low"**, and only while that wheel is commanded to turn, its same-side partner counts above 2 Hz, and it isn't at its limit.
    - The condition must hold for **2 s**, and the partner must count above 2 Hz **for the whole 2 s**. The trip **latches**, and **Start clears it**.
    - **Trip action (Draft12c, checker S12-1): a controlled stop (≤ about 1 s), then PERIPH off.** Not an immediate cut: PERIPH off drops SHORT_OK and BUS_GOOD_BRK through their 1M pull-downs, so all four brakes engage at once in hardware, at speed, for a thermal fault that can wait seconds. PERIPH is off ≤ about 3.5 s after the condition starts (2 s hold, ≤ 1 s stop, plus polling and the switch); **at once if the robot is already stopped.** Firmware's words: the normal stop ramp (< 1 s), zero duty, DRIVE_EN low, then PERIPH off and latch (`Research/PinPlanFromFirmware.md`).
    - **False trip:** a wheel stalled (blocked by an obstacle) while its sensor sits on a tooth reads "dead and low", just like a short. The "not at its limit" condition covers most of it, because a blocked wheel normally reaches the current cap or AT_LIMIT_N. It isn't guaranteed; with the controlled stop, a false trip is only a nuisance stop.
    - **Same-side partners:** WS1 ↔ WS3 (left) and WS2 ↔ WS4 (right), from the wheel-position map in "Draft12 vs Draft11" (agreed with Firmware, Draft12c).
    - **"Dead and high" is a sensor fault only**: report it, don't cut PERIPH.
    - **Why (the circuit), stated at the signal line WSn_SIG:**
      - A **sensor-power short** collapses the channel's supply (WSn_PWR), so the pull-up has nothing to pull to and the line reads low.
      - A **signal short to ground** reads low and costs only the pull-up's current: 11 V / 10k ≈ 1.1 mA (0.5 mA on the 5 V setting). Harmless, but the wheel looks dead.
      - An **open cable** or a **signal-to-supply short** reads high (the pull-up, or the supply itself).
    - **Polarity at the GPIO: inverted.** U_WSn_SCH is a 74LVC1G14 (an inverting Schmitt), so **WSn_SIG low reads HIGH at the ESP32 / H7 pin**, and SIG high reads low. "Dead and low" in this rule means the *line* is low: the GPIO sits **high**. With PERIPH off the GPIO also reads low (the 100k pull-down), which looks like "line high".
    - It works only while the robot is driving: at standstill no channel counts, and a short is left to the PTC's thermal coupling and the LDO's thermal shutdown.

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
- **BUS_RDY:** U720 (TLV7031) compares MOTOR_BUS × 1M/64.9k (R772/R773, 0.1 %; **since MainBoardOptoInputs 5, R772 taps MOTOR_BUS_IN, the J102 side of F103:** see "Opto inputs") with CHAIN_K × 1M/54.2k (R774/R775, 0.1 %). R776 4.7M gives hysteresis, R777 1M pulls it low unpowered, and each input has 10 nF.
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
12. **Weld detection (GPIO35):** allow about **5.2 s** worst case (EST) for the bus to fall to BUS_GOOD_FAST's 11.6 V threshold: the 1.34 s brake-then-coast hold, plus τ = 470 Ω +5 % × 8.45 mF = 4.17 s times ln(29.4/11.6), 3.88 s. To be measured with the bus capacitance of "Values to verify" item 14. Coasting wheels can hold the bus up longer: their back-EMF comes through the drivers' body diodes while the robot rolls (MainBoardRouteSmall fixes 2, 2026-12-30). In mode B, the module must be powered.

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
| 0x22 | U504 TCA9535 (Draft11; was a TCA9534) | ESP32 segment |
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
| 9 | **Header:** the Draft6 and Draft7 checker reviews are listed. **GPIO35 note (sheet 4):** the bleed starts up to 1.34 s after a trip, so allow ~4.4 s in all. (2026-12-30: now about 5.2 s worst case (EST) for the bus to fall to BUS_GOOD_FAST's 11.6 V threshold: the 1.34 s brake-then-coast hold, plus τ = 470 Ω +5 % × 8.45 mF = 4.17 s times ln(29.4/11.6), 3.88 s. To be measured with the bus capacitance of "Values to verify" item 14. Coasting wheels can hold the bus up longer: their back-EMF comes through the drivers' body diodes while the robot rolls (MainBoardRouteSmall fixes 2, 2026-12-30).) |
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
8. **Weld detection (GPIO35):** allow about **5.2 s** worst case (EST) for the bus to fall to BUS_GOOD_FAST's 11.6 V threshold: the 1.34 s brake-then-coast hold, plus τ = 470 Ω +5 % × 8.45 mF = 4.17 s times ln(29.4/11.6), 3.88 s. To be measured with the bus capacitance of "Values to verify" item 14. Coasting wheels can hold the bus up longer: their back-EMF comes through the drivers' body diodes while the robot rolls (MainBoardRouteSmall fixes 2, 2026-12-30) (nit 9). In mode B, the module must be powered (nit 4).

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
   | 29, 30, 32, 33 | WS1–WS4 (Draft11) |
   | 34, 35 | AT_LIMIT_N front, rear (Draft11) |
   | 37 | M_KBUF: K_BUF (chain closed) for the H7's breaks (Draft12c) |
   | 38, 39 | spare |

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

4. **Third expander U504:** TCA9534 at 0x22 (**a TCA9535 since Draft11**, for the three signals moved off the wheel-sensor GPIOs), on the ESP32 segment and always-on 3V3. It has no reset pin and no internal pull-ups, so it holds its outputs through an ESP32 reset. Every output has a 100k pull-down.

   | Pin | Use |
   |---|---|
   | P0 | MODULE_PWR_EN |
   | P1 | NRST_PULL → Q1503 (H7 NRST is open-drain, low only) |
   | P2 | H7_BOOT0 (330 Ω to the socket). **Now U504_P02_SPARE** (renamed 2026-12-30): a spare with R511's 100k pull-down, not wired to BOOT0 |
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
   - **Harness note (lead, Draft12b):** L means the robot's left on both power boards. The rear board is mounted turned 180°, so its L terminals sit on the robot's right; the harness crosses: rear L to the robot's left rear motor. Motor leads aren't reversed on either side; forward DIR is a per-side firmware setting fixed at the first wheels-off test. (Draft12c: also in J1803's schematic note; silkscreen at routing, open item 63.)
   - **Pin 24 is now REF_SENSE (in, analog), not GND** (lead's third message, agreed with Firmware; the spec's table is updated in this commit). It is the power board's INA240 mid-rail reference through ~10 kΩ. If a power board's BUS− lifts, the cable's ground pins shift that board's ground by about as much as REGEN_I's signal; REGEN_I − REF_SENSE cancels the shift, and REF_SENSE against our ground shows it. **The cable now has 7 ground pins.**
   - **Per-port gates,** all on 3V3_PERIPH, each output through 100 Ω:
     - U1801/U1804: PWM AND DRV_RUN;
     - U1802/U1805: DIR AND BUS_GOOD;
     - U1803/U1806: DRV_SLEEP_EN AND BUS_GOOD, with R1811/R1821 100k pull-downs on DRV_SLEEP_EN.
   - **Open-drain flags** (NFAULT, SHORT, REGEN, BOARD_PRESENT): 10k to 3V3_PERIPH, plus 1 nF.
   - **MDDS30 fallback:**
     - J1801, a 3-pin jumper: 1-2 On-board, 2-3 MDDS30, none = both dead ("change only with power off"). R1801/R1802 pull it up from 3V3_PERIPH.
     - U1202/U1203: 74LVC1G240 inverting Ioff buffers from 3V3_MOTOR. **Since Draft11 (text fixed in Draft12c):** MDDS_OE_N is pulled low only through two FETs in series, Q_MDDS_OE1 (gate MDDS_EN from U1709, a 3-input AND: MDDS30 jumper AND ONB_N AND front board absent) and Q_MDDS_OE2 (rear board absent), then 330R (R1209, R1210) to pin 22. See "Task B".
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

14. **TFT header J1901** (1×8; 2026-12-30 order: 3V3_PERIPH, GND, CS, RST, DC, MOSI, SCK, BL; was 3V3_PERIPH, GND, SCK, MOSI, CS, DC, RST, BL. A 1×9 doesn't fit between J1902 and J1101; pin 9 of the generic order is NC). **BOM: a 1×8 2.54 mm male pin header**, LCSC code to find. **Cable only; don't plug the module on:** its 40.1 × 67.2 mm board (`Datasheets/LCDWiki-MSP2202-Outline.pdf`) would cover J1101, J1902 and more. Use a 9-way F–F cable to the module, with an **8-way housing at the board end:** pin 9 (MISO) isn't used on J1901, and a 9-way housing would leave only about 0.14 mm to a housing on J1101. **J1 WARNING:** an MSP2202-type module has a J1 link: open = 5 V in, shorted = 3.3 V in. **J2105 feeds 5 V, so the module's J1 must be open; J1901 feeds 3.3 V, so J1 must be shorted. A module set up for one header must not go on the other:** a J1-shorted module on J2105 gets 5 V on its 3.3 V rail (ILI9341, SD card, LEDs).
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
| TCA9535PWR | U1601, U504 (Draft11) | C130204 | 13 428 ($1.29) |
| TCA9534PWR | U501 (and U504 until Draft10) | C783615 | 10 278 |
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
- **GPIO14 is shared:** wheel sensor 4 (WS4, through R1547 and 1k, with a 100k pull-down) in mode A since Draft11; SPI CS in mode B. The ONB_N sense it had in Draft7 is gone: U1601 P04/P05 read the jumper.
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
- **Why:** the G5V-2 isn't force-guided. A welded pole B usually holds pole A (the hold contact) closed too, so when the coil's path comes back (e-stop released, watchdog recovered; ~~charger unplugged~~, firmware-only since ChargerSoftware), the coil re-energises with no Start. In Draft5 K1_ON then went high and the board re-armed by itself. Draft5's README said pole A would need "a second weld"; that was wrong.
- **What changed:**
  - U718 (74LVC1G14, new) makes START_GATE_N = NOT START_GATE.
  - U719 (74AUP1G74 D flip-flop, new, used as a set/reset latch): ~PRE = START_GATE_N, ~CLR = K1_ON, CLK and D tied to GND, Q = **ARMED_L**. So ARMED_L is set only while START_GATE is high, and cleared whenever K1_ON is low: any coil drop, and at power-up (the coil is off, so K1_ON is low).
  - U717 is now a 74LVC1G11 3-input AND: **K_BUF = K_SCH AND K1_ON AND ARMED_L.**
  - Part choice: the checker suggested a 74LVC1G74. KiCad's stock library has no 74LVC1G74 symbol, but it has the 74AUP1G74, so the board uses the SN74AUP1G74DCUR with the pins from that symbol (1 CLK, 2 D, 3 ~Q, 4 GND, 5 Q, 6 ~CLR, 7 ~PRE, 8 VCC). The AUP part runs at 3.3 V, drives one CMOS input, and draws ≤ ~0.5 µA (est). An SN74LVC1G74DCU should be a drop-in, TO VERIFY.
- **The PRE/CLR overlap at Start:** Start raises START_GATE (~50 ms, ≥ 40 ms), so ~PRE goes low at once. ~CLR is still low (coil off), so for a moment both are asserted. In a '74 that gives Q = H (and ~Q = H): a set wins while both are held (TI function table: PRE L, CLR L → Q H, ~Q H; TO VERIFY against the AUP datasheet, open item 37). **Draft9 correction:** TI SCES644D has ~CLR winning (Q low, ~Q high) while both are held; U719 still arms, because ~CLR releases while ~PRE is held (open item 37). The coil energises through Q702, U715's LED lights and K1_ON rises within tens of µs (opto turn-on, est), so ~CLR releases while ~PRE is still held for the rest of the ~50 ms pulse: Q stays H with no "both released at once" race. When START_GATE falls, ~PRE releases and Q holds H. ARMED_L is high long before K_SCH rises (pole B closes after the coil operates), so it doesn't move the timing.
- **What a welded armature now does** (pole B welded, and pole A usually held closed with it):
  - At a trip (e-stop press, watchdog, K1_ALLOW; ~~charger~~: firmware's since ChargerSoftware, through K1_ALLOW), the coil drops, K1_ON falls and clears ARMED_L. K_BUF falls: the contactor opens, precharge, PRE_DONE and SW_24V go off, the bleed comes on, the brakes stay engaged.
  - When the coil's path comes back (e-stop released, watchdog recovered, K1_ALLOW high again; ~~charger unplugged~~), pole A re-energises the coil and K1_ON rises, but ARMED_L stays low with no START_GATE. **The board stays disarmed** (contactor open, bleed on, brakes on) until a real Start: the Start button's one-shot, with WDT_OK ~~and CHG_OK~~ (ChargerSoftware).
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
- **What a pole-B weld now does** (stop loop closed, coil dropped by the watchdog, K1_ALLOW (~~the charger lockout~~: firmware's since ChargerSoftware), or an e-stop press then release):
  - CHAIN_K stays live through the weld, but K_BUF stays low.
  - The contactor stays open (Q706 off), precharge doesn't run (PRE_WIN = 0), PRE_DONE stays cleared, SW_24V stays off, and the brakes stay engaged, J905 or not.
  - The bleed is on, so MOTOR_BUS drains and GPIO35 reads off.
  - Firmware sees P2 high (CHAIN_K live) with P7 showing the coil off: a welded pole B. The TRIPPED LED is lit while awake, and the ARMED LED is also lit (it's on CHAIN_K).
  - ~~Releasing the e-stop doesn't re-arm. Pole A must also close (Start, or a second weld) to energise the coil.~~ **Wrong, corrected in Draft6:** the G5V-2 isn't force-guided, so a pole-B weld usually holds pole A closed too; releasing the e-stop (or the watchdog or charger letting go) then re-energises the coil with no Start, and Draft5 re-arms. Draft6's ARMED_L latch closes this; see "Draft6 vs Draft5".
- **What still needs the e-stop:**
  - Removing 24 V from CHAIN_K itself. Opening the stop loop does that, since pole B is fed from STOP_RET.
  - Any **second** fault on top of the weld that makes K_BUF high: U717 or U703A stuck high, or U715/U716 stuck "coil on". Plus Q706, Q710/Q711 or Q712 shorted, as before.
- **Timing:** unchanged. The coil energises before pole B closes, so K1_ON is already high when CHAIN_K arrives, and K_BUF rises with K_SCH as before. On a trip by the coil (watchdog or K1_ALLOW; ~~charger~~ since ChargerSoftware), K1_ON falls as soon as the coil voltage reverses into D702. That's about the contact-opening time sooner than before, so it's faster, not slower.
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

**6. Timer reset FETs (closes open item 28).** Q724 is across C706/C723 (the shared timer) and Q725 across C710/C719 (PRE_WIN). Their gates are KB_N: Q723 inverts K_BUF, with R767 100 k from always-on 3V3. **[Added 2027-01-01, job 0d:
Q723's source now reaches GND through Q730 (gate K1_ON, R782 1M pull-down), so KB_N = NOT(K_BUF AND K1_ON): the
timers also reset at coil-off with K_BUF stuck high. Healthy timing is unchanged.]** While K_BUF is low, both timers sit at exactly 0 V. KB_N rises in ~20 µs on a drop, and Q724/Q725 then dump the 2 µF in µs. Every re-arm, at any time, gets the full delays: **contactor ≥ 0.63 s, CHAIN_K → SW_24V ≥ 1.76 s.**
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
- **G5V-2:** must-operate 18 V (75 %), must-release 1.2 V, 1152 Ω coil. K1 holds through a 16 V sag, but Start may not pull it in below ~18 V. *MainBoardNucleo fix 2: with a hot coil and four FETs, a spec-limit relay needs up to ~22.0 V at a 70 °C coil, vs a resting pack of ~23.0 V nearly empty and ~24.4 V at 50 % (EST): 1.0 V of margin at worst. See open item 23.*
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
14. F102 is noted as not field-replaceable, with a PTC suggested. **(Correction, 2026-12-31: F102's part, C960026 BSMD1812-200-30V, is already a resettable PTC; see "Opto inputs". It changes before fab to a 60 V PTC, C56705121, 1.00 A hold, same footprint.)**
15. Bus-fall time reads "about 3 s (depends on the drivers' capacitance; measure)" everywhere.
16. R408 (TRK_EN pull-down) is now 4.7 k, so TRK_EN idles at ~0.3 V. ~~Firmware should disable GPIO27's internal pull-up.~~ **Draft11:** TRK_PWR_EN is on U504 P10 (no internal pull-ups) and GPIO27 is wheel sensor 1 (WS1). Keep GPIO27's internal pull-up off for that reason: with PERIPH off, WS1's 100k pull-down (R2011) must hold the pin low.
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

**New in Draft11** (details in "Draft11 vs Draft10"):
- **CHARGER_PRESENT no longer wakes the ESP32** from deep sleep: Firmware to pick a timer wake or a diode-OR onto START_SENSE.
- **MDDS30 mode with PERIPH off** holds the MDDS30's RX low: TO VERIFY its behaviour, or keep PERIPH on with the bus up.
- **H7 timer pins** for J1501 29/30/32/33 depend on the module (A4): PA0/PB4/PD12/PE5 (Draft12c; WS2 off PA6, which is SPI1_MISO), TO AGREE with Firmware. Full H7 pin table: "Draft12 vs Draft11".
- **Wheel sensor choice and mounting** (ATS667 needs a potted holder and a ferrous tone ring); LJ12A3 residual voltage: bench.
- **ATO holders hand-fit** (or Littelfuse 178.6165 with the 1.6 mm board question); **four 0.1 % values not stocked**; ZXMP6A13F rating; 4.7 µF 100 V derating.
- **Audit rows not maker-verified:** XT60 polarity, Micro-Fit 2x12 numbering, and the "by package convention" rows.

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
| 11 | **FETs to confirm:**<br>- candidates Q706/Q707 DMN10H220L and Q901–Q904 BUK9M120-100EX: check SOA for the coil flyback, and thermals at the real coil current (Draft7: BUK9M120 VGS ±10 V DC confirmed; DMN10H220L VGSS 16 V, kept with its 12 V gate);<br>- Draft7: P-FETs Q1101 (tracker switch, DPAK) and Q1501 (module switch, SOT-23), and Q1902 AO3401A;<br>- Q704 (Q_CHG) and Q729 (Q_K1_ALLOW): on the 60 V logic-level N-FET line (Q_NMOS_GSD, not BSS138 since MainBoardNucleo fix 2). Pick target: **≤ 3 Ω max at VGS 2.5 V** (the K1 pull-in table's EST), **≤ 0.5 Ω preferred, VDS ≥ 60 V**, so the part pick can't undercut the pull-in table; Q722 ZXMP6A13F (60 V);<br>- the small N-FETs marked "Rds(on) spec'd at Vgs 2.5 V (TBD)" (60 V; these exist);<br>- P-FETs Q101, Q710 and Q708;<br>- Q713. | Values to choose |
| 12 | **Other values:**<br>- ~~F702, the PTC (TO SIZE);~~ sized in MainBoardOptoInputs 5: C20608683, 0.2 A, 60 V ("Opto inputs");<br>- 1 µF C0G in 1206 (C602, C604, C605, C706, C723, C710, C719): available? 1210 is the fallback;<br>- C712: 1 µF X7R 0805 loss under DC bias (short SW delay only);<br>- ~~STM32 crystal caps~~ (Draft7: block removed);<br>- Draft7: C606 2.2 µF X7R (stretcher), C1716 100 nF X7R (blanking). | Values to choose |
| 13 | **Contactor-path voltage drop at stall current:** measure breaker + e-stop + contactor + cable on the first robot, and confirm the 60.5 % hold threshold clears it. | Measure |
| 14 | **Bus capacitance:** Draft8 uses the power boards' 7.04 mF nominal (8 hybrids per wheel), +20 % = 8.45 mF; MDDS30s in fallback. It sets the bleed and decay times and the precharge: Draft8's 27 Ω reaches 93.7 % by 0.63 s at 8.45 mF. | Measure |
| 15 | **R723 and F703:**<br>- R723 (Draft8: 27R) pulse rating for 28 W × 2.21 s (62 J) into a shorted bus;<br>- F703's trip temperature, DC rating and mounting against R723. | Values to verify |
| 16 | **DNP EN-pulse link (R709/Q705)** conflicts with the watchdog. **J_CONTACTOR2.** | Owner's call |
| 17 | ~~J_POWERSTAGE~~ **Closed in Draft7:** removed; the drive ports replace it. | Closed |
| 18 | **Footprints:**<br>- ~~HY2.0~~ (Draft7: removed);<br>- Draft7: Micro-Fit 2×12 (J1802/J1803), the 2×20 socket J1501, MSOP-10 for U1604;<br>- Keystone fuse holder;<br>- HYG025 on TDSON-8-1 (Q1001, Q719);<br>- F703's axial footprint. | Footprint |
| 19 | **Parts with LCSC "unknown"** need a stock check. C1858395 is the wrong LMR36520. Draft9: every logic part, the Micro-Fit 2×12 and the common 0603 passives are coded; 144 fitted lines remain "unknown" (0.1 % and odd values, power parts, most connectors, the "LL N-FET" family). | Sourcing |
| 20 | **Bulk-cap leakage** (C101, C209) and **hot FET leakage**, against the idle budget. Draft8: the hot case tops 60 µA (62.3 µA) only if Q708 + Q710 leak 20 µA hot (est). Measure; if so, choose low-IDSS parts for Q708/Q710. | Idle budget |
| 21 | **Firmware notes:**<br>- **Draft6 (checker's W1 notes):** no heartbeat while P2 is high and P7 shows the coil off; P2 and P7 rising with no Start seen on GPIO39 = re-arm without Start (a welded K1): stop the heartbeat and latch the fault; poll P2/P7/P6 at ≥ 20 Hz, or use the TCA9534's INT pin;<br>- **Draft5:** P2 high with P7 showing the coil off = welded pole B: alarm; the board stays disarmed (contactor open, bleed on, brakes on) but CHAIN_K draws ~2 mA;<br>- disable the GPIO13 pull-up before sleep; keep GPIO27's internal pull-up off at all times (it is wheel sensor 1 since Draft11; H7Main 2026-12-26 fix);<br>- GPIO3 now has an external 100 k pull-up (R310);<br>- keep GPIO25/33 hi-Z or high in sleep;<br>- toggle HEARTBEAT from the CPU;<br>- P7 LOW = coil on;<br>- P6 on while P7 is off = SW_24V stuck on;<br>- P2 on while P7 is off = welded pole B;<br>- P6 off while P2 and P7 are on, beyond ~2.5 s = no SW_24V: a timer or PRE_DONE fault, or the contactor dropped out;<br>- SW_24V can come on from 1.76 s after CHAIN_K (1.77 s after Start);<br>- **checker's rules (Draft4):** P6 less than ~1.3 s after P2 = fault; P6 on with no bus on GPIO35 = fault; GPIO35 stepping from 0 to pack with no ramp = precharge skipped. | Firmware |
| 22 | ~~**Zener leakage at 3.3 V:** D720 (BZT52C5V1) must leak ≤ ~8.1 µA hot (Draft7: U1701 adds 0.5 µA). SRC: 2 µA max at 2 V, 25 °C only; MMSZ4689 fails (10 µA at 3 V). Kept (BUILDER CHANGE 5); measure (item 34).~~ **Closed by MainBoardOptoInputs:** D720 is removed. Its worry moves to the opto's hot dark current (item 66). | Closed |
| 23 | **K1 (G5V-2) and the LEV100 contactor at a ~16 V sag.** Draft7: the G5V-2 figures are now SRC (must operate 18 V, release 1.2 V, 1152 Ω ±10 %, max 28.8 V: ~~a full 29.4 V pack is 0.5 V over the coil's maximum~~ **Draft8 (B2): R770 330 Ω in the hold branch: 12.2–21.6 V held; see items 47–48**). LEV100 still unread: SRC snippets only: LEV100A5ANG operate 16 V, release 2.4 V; both LEV100 versions 96 Ω. So both hold at 16 V, and Start may not pull K1 in below ~18 V (fine: at-rest arming is above 21 V). Confirm from datasheets. **Draft9 (checker): a hot coil also raises the pull-in:** must-operate scales with coil resistance, so expect ~20–21 V at the coil and **no Start below about a 21 V pack on a hot day** (est). Arming at rest above 21 V covers it. **MainBoardNucleo fix pass (checker P1-3): four FETs in the coil path (Q703, Q727, Q704, Q729), ~0.5 V typ, ~1.0 V hot worst: no pull-in below ~18.5 V typ, up to ~19 V cold-coil worst, ~21.5 V with a hot coil (est). Bench it.** **MainBoardNucleo fix 2 (re-check N1): "arming at rest above 21 V covers it" no longer holds as worded.** Q704 and Q729 moved to the 60 V logic-level line (four FETs ≤ 0.36 V hot worst, EST). A spec-limit relay needs 18.5 V at a 23 °C coil, 21.3 V at 60 °C and 22.0 V at 70 °C (typical relay ~15.3 / 17.7 / 18.1 V; the re-check's figures with the BSS138s were 18.5 / 21.6 / 22.3 V and ~15.4 / 17.7 / 18.4 V). Against the lead-acid **resting** floor (Start is pressed with the motors off; EST): ~23.0 V nearly empty leaves 1.0 V at worst, ~24.4 V at 50 % leaves 2.4 V. Fails safe (no arm). **ChargerSoftware + ChargerFallback (2026-12-30): as built three FETs (Q704 DNP, JP701 bridged), ≤ 0.27 V hot worst (EST): 18.5 / 21.2 / 21.9 V spec-limit, ~15.2 / 17.6 / 18.1 V typical, 1.1 V margin to ~23.0 V. Fallback build (Q704 fitted): four FETs, 22.0 V, 1.0 V margin, as before.** **Bench: pull-in with a hot coil at the lowest resting pack.** | Values to verify |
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
| 34 | ~~**Measure D720's leakage on the first board** (hot). If it allows, return R714 to 220 k or higher. Draft8: R714 is on 3V3_PERIPH (BUILDER CHANGE 7), so it no longer matters to the parked budget.~~ **Closed by MainBoardOptoInputs:** D720 removed; R714 is the opto's 10k pull-up. See item 66. | Closed |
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
| 45 | **GPIO13 mode strap** (R419, a 3-pad since the MainBoardNucleo fix pass) vs Firmware's board-ID / RMT-invert use; **GPIO14 shared** (WS4 in mode A since Draft11 / SPI CS in mode B). | Firmware |
| 46 | **'123 K for U602** (2.2 µF X7R, Draft8 R610 180k: 0.29–0.50 s): measure the stretch on the first board, as item 26. | Measure |
| 47 | **Bench: K1 holds at the lowest pack voltage** (16 V, coil hot, through R770: 12.2–12.5 V, 9.6 mA = 46 % of rated). Omron gives no must-hold figure. | Measure |
| 48 | **TO VERIFY: the LEV100 coil's maximum against 29.4 V.** The contactor coil sees the full pack; the LEV100 datasheet hasn't been read (SRC snippets only). | Values to verify |
| 49 | **Commissioning tests (checker's nit 11):** on the first board, fault each on purpose and show the fault is caught: Q727 shorted; U1718 stuck not-tripped; DRV_HELD stuck high. Write the steps with Firmware. | Measure |
| 50 | **J1801 mode jumper in the field:** a retained (latching) shunt or a solder jumper (nit 10). | Layout |
| 51 | ~~Stock: SN74LVC1G17DBVR … pick packages at layout~~ **Closed in Draft9:** every logic part is a stocked part with its LCSC code, and its footprint matches (checked by `check_netlist.py`). Watch SN74LVC1G0832 (675 in stock). | Closed |
| 52 | **Bench: the power boards' standby load on MOTOR_BUS during precharge** (Draft9 bus-ready gate): above ~15 mA at a 16 V pack the contactor won't close (fails safe). If so, lower R775 (the ratio). | Measure |
| 53 | **Bench: the 60 s failed-arm cool-down** (Firmware rule 8): measure R723's and F703's temperature after two dead-short arms. | Measure |
| 54 | **Bench: 3V3_PERIPH's minimum during an ESP32 WiFi transmit burst with K1 pulling in** (checker, Draft9 re-check). Below 2.75 V the supervisor trips the latch: a nuisance, not a hazard. | Measure |
| 55 | **Bench (Draft12, S2): short each wheel channel at 5 V and at 11 V, and time the PTC's trip** (it is only guaranteed at ≥ 90 mA; the LDO may limit as low as 51 mA, 2.6 W worst case). | Measure |
| 56 | ~~Draft12, S4: the three timer resistors are not stocked~~ **Closed in Draft12b:** the stocked 0.1 % set (2.00M, 1.21M, 1.5M + 150k), margin 0.128 s. | Done |
| 57 | **Draft12: the wheel sensor's on-state voltage** (must be < 1.22 V at the connector; ZF gives none). The PTC hold is closed for the ZF in Draft12c (≤ ~7 mA, or 12 mA with 2.2k, vs 14.8 mA at 85 °C). | Measure |
| 58 | **Draft12 (decision 9): the MDDS30's RX:** does it have its own pull-up, and what does RX held low do? (Cytron's manual; researchers.) | TO VERIFY |
| 59 | **Draft12 (nit 9): tone-ring air gap** at the 4.7 mm pitch (100 teeth on 15 cm), finer than Allegro's reference target. | Measure |
| 60 | **Draft12, S6: the H7 timer pins PA0 / PA6 / PD12 / PE5** (WS1–WS4), against the module's pinout (A4) and Firmware's timer plan. **Checker S12-2:** Firmware's notes name PA6 as TIM1_BKIN, but WS2 uses PA6 (TIM3_CH1); the break should go on PE6 (TIM1_BKIN2) or PA8 (TIM8_BKIN2). PD12 (WS3) is I²C4 on the H745I-DISCO, which matters only if A4 is the DISCO. **Draft12c: superseded by item 64** (WS2 now PB4). | See 64 |
| 61 | **Deferred audit rows (checker nit 7, kept on the list):** TCA9534/TCA9535, ADS7828, DAC7574, CH340C, TCA4307 and J1501's mapping. Next pass. | Audit |
| 62 | **Draft12c: the WS1–WS4 wheel-position map** (front-left, front-right, rear-left, rear-right by J2001–J2004). | Closed: agreed with Firmware (via the lead) |
| 63 | **Harness note on the silkscreen** beside J1802/J1803 (stage 2, at routing) and in the power board README. It is in J1803's schematic note since Draft12c. | Stage 2 |
| 64 | **Draft12c: the H7 pin table for J1501** ("Draft12 vs Draft11"): WS2 moved to PB4 TIM3_CH1; the safety I²C on I2C1 PB6/PB7; breaks TIM1_BKIN2 PE6 + TIM8_BKIN2 PA8 from the new M_KBUF (J1501 pin 37); SWD-only debug; the link on SPI4 (PE11–PE14, Firmware's reply). Plus the separate DISCO map. | TO AGREE with Firmware |
| 65 | ~~**ChargeInhibit sheet: R803's note** says "GPIO34 active high = charger in".~~ **Done in H7Main (2026-12-26):** R803's note now names U504 P12 (and LNK_CHG_B to the M4 in mode B). The tracker-switch notes (R1103, Q1101, Q1102) that still said "GPIO27" now name U504 P10 too. | Done |
| 66 | **MainBoardOptoInputs: the LTV-817S's hot dark current.** The datasheet gives ICEO ≤ 100 nA at 25 °C only (p.8); ~20 µA hot worst is an estimate (Fig. 9 × the 25 °C max ratio). Into the 10k outputs that's ≤ 0.2 V. Measure one opto hot (85 °C, LED off, VCE 3.3 V) on the first board. | Measure |
| 67 | ~~**MainBoardOptoInputs: J701 Start pins.** 7 = GND, 8 = LED (BUILDER CHANGE vs the note's 7 = LED, 8 = GND). 24 V on pin 7, or on pin 8 while pressed, blows F102 (SMD). The lead's call; a PTC for F102 is the existing option.~~ **Closed, accepted with no new part (the lead, 2026-12-31):** F102 is already a resettable PTC (C960026), so the loop's own 24 V on pin 7 (or on 8 while pressed) trips and resets it; the only 24 V on J701 is pins 1 and 3, and 24 V from another harness is cleared by its own fuse. Tie J701-7 into the GND pour as solidly as pins 2, 4 and 6. **Re-check:** F102 is now the 60 V PTC C56705121 (1.00 A hold, 1.80 A trip). | Closed |
| 68 | **MainBoardOptoInputs: place and route the 15 new parts** (finishing branch), delete D720, D2102, D2103 from the board, and update R769 to 330R. **The coordinator's call (re-check of a0b9da1): no safety-chain part moves, no new BOM line.** **U723** (e-stop sense) with D726 and R713 goes in the one free slot by J701, x 112.5–125.5, y 191.5–198, ~6 mm from J701-5, after D725, R701 and R702 move (none on a safety-chain net; R715 is DNP and stays). **U724** (Start) with D727, R701 and R702 goes ~57 mm away on the bottom edge, x 51.5–64.5, y 191.5–198 (free today); START_SUP runs along the edge with 24 V-class clearance. **C743 stays at J701-8** (nearest free 0603 spot ~6 mm away, beside C742 at J701-5). ~~F102 keeps its 1812 footprint.~~ **Since MainBoardOptoInputs 5–6:** F102 is a **2512** (C41414038), F1101 a **2920** (C49326266) and F103 a **2410 one-time fuse** (Bel 0679L2000-01, project footprint; MainBoardOptoInputs 7), each re-placed in its own spot (free spots in the brief). **R772** (R_RDY_MB_TOP) pin 1 is on **MOTOR_BUS_IN** now: place it at the MOTOR_BUS_IN copper by J102-1 or F103-1 with a short stub, and route the divided RDY_MB node to U720 (C738 and R773 stay there); no long MOTOR_BUS_IN trace. **MOTOR_BUS_IN is now a global net** (its sheet path is gone), so the board update renames it; it stays Power class (`.kicad_pro` pattern `MOTOR_BUS_IN`). **J701-7** carries F102's fault current: up to ~250 A prospective from a hard short (EST), so tie it in solidly. Brief: `Scripts/opto_placement_brief.py` (section "Assignment at J701") and the report. | Layout |
| 69 | ~~**MainBoardOptoInputs: F102's fault rating** (10 A on the 1812 C56705121).~~ **Closed (MainBoardOptoInputs 5, the lead's call): fault rating 50 A, datasheet** (F102 is now C41414038 LUTE 2512L100/60QR: 1.00 A hold, 1.80 A trip, 60 V, 50 A; `LUTE-2512L-viaLCSC.pdf` p.1; 2512 footprint in F102's spot). **Kept as a bring-up check, stepped up to (re-check of 7732b9b):** a bare short from the pack could reach **~250 A** (loop ~0.11 Ω, EST), five times F102's 50 A rating. (1) A current-limited bench supply at 29 V first: F102 trips, K1 drops, it resets. (2) Then the pack through a ~0.5 Ω series resistor (~50 A, at the rating): record the peak and the trip time. (3) Measure the real loop's resistance (pack, F101, harness, J701) and work out the bare-short peak before any short without the resistor; if it's over 50 A, stop and bring it to the lead. At each step, room temperature and hot: F102 trips and K1 drops, F102 doesn't smoke or crack, then it resets to ≤ 0.40 Ω (R1max) and holds the stop loop again; repeat a few times. J701-7's GND path carries the same pulse. **F101 (15 A ATO) is the backstop.** | Bring-up |
| 70 | ~~**MainBoardOptoInputs: F103 (MOTOR_BUS) is a 30 V PTC on the pack**, and a trip there could close the contactor onto an uncharged or shorted bus.~~ **Closed (MainBoardOptoInputs 5, the lead's calls):** the BUS_RDY tap (R772) moved to MOTOR_BUS_IN, so a tripped F103 keeps the contactor open; ~~F103 is C49326266 LUTE 2920L200/60GR (2.00 A hold, 1.16 A at 70 °C, ×1.14 the precharge peak; 60 V; 40 A; 2920 in F103's spot).~~ **Since MainBoardOptoInputs 7 (item 72): F103 is a one-time fuse, Bel 0679L2000-01** (2 A fast-acting, 2410, 125 V; 10 kA DC at 86 V), because a board-side short with the contactor closed is cleared by F103 and a PTC's 40 A fault rating wasn't enough. Precharge ~51 % of rating; steady ~5.3 mA. A blown F103 needs a replacement; with F103 blown, precharge can't reach the motor bus, so the contactor can't close onto an uncharged bus (it may close onto one still charged, which is harmless); either way SW_24V and the drivers stay off, so nothing moves. **Service with F103 blown:** the board's bleed doesn't reach the motor bus, which can stay charged (under 60 V) for hours, and the weld detection is blind. Meter the bus before touching it, and replace F103 before driving. F702 is sized (C20608683, 0.2 A, 60 V). **Bench:** precharge the full bus at 70 °C with F701 and F103 not tripping; with F103 removed (open, as a blown fuse), arm and see BUS_RDY stay low and the contactor stay open. | Bench |
| 71 | **MainBoardOptoInputs 6: should R740 (contactor-closed test) and R413 (weld detection) move to MOTOR_BUS_IN?** Analysis only, **not netted: the lead's call** (`Reports/2026-12-31-OptoInputs.md`, section 12). With F103 intact both sides read the same (≤ ~13 mV) and the bleed reaches the drivers' caps through F103 (τ 3.3–4.2 s), so Firmware's 250 ms / 2 s timings hold in every option; the options differ only with F103 open. **Recommended: leave both on MOTOR_BUS** and add one Firmware check to rule 9: GPIO35 ≥ 70 % of PACK_SENSE 50 ms after K_BUF's edge (as Firmware sees it) means the bus caps aren't there (J102 unplugged or F103 open; a healthy precharge is ≤ ~40 % by then, allowing a 10 ms poll, EST): drop the heartbeat, a failed arm. **Separate, net-independent:** with the whole bus precharged and the contactor failing to close, U707 can read "closed" at worst case (precharge ends 0.8–1.0 V below the pack, EST; its ON window reaches CHAIN_K − 1.02 V) and SW_24V can come on. Options for the lead: fit the contactor aux contact (R_SEL_AUX / CON_AUX, DNP today), or a Firmware ratio check before any brake release. A third precharge diode would push a 16 V pack's precharge below BUS_RDY's 85 %. | Lead's call |
| 72 | ~~**F103's 40 A fault rating against a board-side short with the contactor closed.**~~ **Closed (MainBoardOptoInputs 7, the lead's call):** a board-side short (D103, C1201, U1201) with the contactor closed is fed by the pack through the contactor, possibly at F102's ~250 A class (EST), and is cleared by F103; the PTC's 40 A fault rating wasn't enough. **F103 is now a one-time, high-breaking-capacity fuse: Bel 0679L2000-01** (2 A fast-acting, 2410, 125 V AC/DC; 300 A DC at 125 V, 10 kA DC at 86 V, EST taken to cover 29.4 V). Precharge 1.01 A ≈ 51 % of rating (no-blow floor 100 % for 4 h); steady ~5.3 mA, 0.27 % of ~1.97 A at 70 °C. **A blown F103 needs a replacement;** with F103 blown, precharge can't reach the motor bus, so the contactor can't close onto an uncharged bus (it may close onto one still charged, which is harmless); either way SW_24V and the drivers stay off, so nothing moves. **Service with F103 blown:** the board's bleed doesn't reach the motor bus, which can stay charged (under 60 V) for hours, and the weld detection is blind. Meter the bus before touching it, and replace F103 before driving. **Regen assumes the 24 V lead-acid pack, with no BMS.** If a lithium pack with a charge-refusing BMS is ever fitted, regen into a full pack can blow F103 through D103, and Firmware must taper regen above about 28.5 V first. Not at LCSC: JLC global sourcing or hand-fit (Owner's purchase). `check_netlist` requires ≥ 1 kA DC breaking. **Bench:** precharge cycles (cold and at 70 °C) without a blow; measure the motor-bus loop with item 69's. | Bench |

## Idle-current audit

**Draft9:** unchanged within rounding: **36.8 µA typ, 47.4–62.4 µA hot, ~237 µA at datasheet/class max** (from the pack, mode A). Every new part is on 3V3_PERIPH or K_BUF (0 parked) except three gates on always-on 3V3 (U904, U721, U722: +0.06 µA from the pack). The PERIPH-off budget is the parked budget, so the supervisor (D8-S1) changes nothing parked.

**Draft8 redoes the budget item by item** (`design_calcs.py`, "Idle": every row, typical / hot with 5 µA of hot FET leakage / hot with 20 µA / datasheet max). The table below is Draft6's, kept as the item list; the Draft8 totals replace its totals.
- **Saved:** R714 (33 µA on 3V3 with the e-stop released) moves to 3V3_PERIPH (BUILDER CHANGE 7): −6.3 µA from the pack.
- **Mode B:** R611 no longer feeds a dead module's NRST (S8); R1628/R1629 are gone. Mode B now idles like mode A.
- **Added or counted:** C209 in the typical case (+0.4 µA), TLV7031 at 900 nA max when hot (+0.4 µA), U903 (~0), R1717 and the POR parts (on PERIPH: 0).
- **Totals from the pack:** typical **36.8 µA**; hot **47.3 µA** (5 µA hot FET leakage) to **62.3 µA** (20 µA); datasheet/class maximums ~230 µA.
- **Stated plainly:** the top of the hot range is over the 60 µA target, and only because of the estimated hot leakage of Q708 + Q710. Measure (open item 20).

**Draft7 changes to this audit** (`design_calcs.py`, "Idle" block; µA from the pack, typical / hot):
- **New on always-on 3V3:** U1601 TCA9535 (0.9 typ, SRC), U504 TCA9534 (~1; a TCA9535 since Draft11, 0.9 typ like U1601), U1602/U1603 ADS7828 in full power-down (0.4 typ each, 3 max, SRC), U602/U603/U1605 (~0.1 each), the CHG3 divider R1622/R1623 (0.3, Ohm's law), BAS416 clamps D1701 and D_BRKS1–4 (reverse, ~0). About **3.3 µA on 3V3 typical (≈ +0.6 µA from the pack)**.
- **From the pack:** Q1501/Q1502 and Q1101/Q1102 off (~0.1 µA each pair typical, ~1 µA hot, est). **The tracker buck's shutdown current goes away:** the LMR36520 draws 5.3 µA typ (SRC, no max), not the 1 µA Draft6 assumed, so Draft6's real typical was ~48 µA; Q1101 now cuts it off.
- **Zero parked:** everything on 3V3_PERIPH (sheets 17–19, the DAC, the flag and jumper pull-ups, the brake-sense bias), 3V3_MOTOR (the MDDS30 buffers) and MOD_3V3. R611 (STR_IN pull-up), R609, R504, U504's pull-downs and R1804/R1805 sit at their own rail (R1804/R1805 only if GPIO25/33 are low or hi-Z in sleep). The cable analog inputs are dividers with no clamp to 3V3, so a power board with a live bus pushes nothing into 3V3.
- **Net:** typical **≈ 44 µA** (−0.2 µA against Draft6's table); hot **≈ 52–62 µA** (+2 µA); datasheet maximums still over 60 µA (the bulk caps alone). The top of the hot range is at the 60 µA target, as in Draft6: measure on the first board (open item 20).

**Draft6 changes to this audit:** U718 and U719 on always-on 3V3, ≈ +0.2 µA typ on 3V3 (est), ≈ +0.04 µA from the pack. Parked, U719 sits cleared (K1_ON low) and U718's input is low: nothing else draws. R753/R766 and C727 draw nothing. The totals below are unchanged.

**Draft5 changes to this audit:** none while parked. U715's LED is dark (no coil current), so R768 draws nothing. R767 (KB_N pull-up) draws nothing (Q723 off). U716 and U717 add ~0.2 µA typ on 3V3 (LVC, est). The reset FETs, tap filters and Q726 add nothing. Net: **≈ +0.04 µA from the pack**, so the totals below are unchanged. While armed: R767 and R768 add 33 µA each on 3V3. **[Added 2027-01-01, job 0d]** R782 (K1_ON's 1M pull-down)
draws nothing parked (K1_ON low) and 3.3 µA on 3V3 while armed; Q730 adds nothing.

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
