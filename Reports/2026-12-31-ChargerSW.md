# MainBoardChargerSW: the software-only charger lockout on the routing line (2026-12-31)

*ElectricalTeam, schematic builder. Branch `MainBoardChargerSW` in afugs98/RobotBoard, from MainBoardRouteSmall cff772c. The checker found 4be9720 "OK with fixes" (`Jobs/2026-12-RobotBoard/Reports/2026-12-31-CheckChargerSW.md`). The fixes are in MainBoardChargerSW 2 (section 6), not re-checked yet.*

**In short:** ChargerSoftwareFixes (4c3a7bf) is merged onto cff772c. There was one conflict, in the README, and both sides were kept. The schematic is electrically identical to 4c3a7bf's. Against cff772c, the netlist changes are exactly the charger change. check_netlist found 0 problems, test_pin_rules passed 76 of 76, and ERC shows only the known U302/U303 tie. The board file is cff772c's, untouched, and still needs the update in section 4.

**MainBoardChargerSW 2** (section 6) fixes what the checker found, and changes one part:
- **D802, the charger-sense clamp, is now a BZT52C6V2** (value swap, same footprint). The old BZT52C5V6 had no datasheet leakage limit at the node's voltage, so a worst-case part could have made an open inhibit wire read "unplugged".
- **Hot leakage is still unproven,** so there's a new bring-up check for it.
- **Checks:** test_pin_rules is now 79 of 79.

## 1. What merged, and how each conflict was resolved

- **Branches:**
  - cff772c (MainBoardRouteSmall 23) and 4c3a7bf (ChargerSoftware 1–6 plus ChargerSoftwareFixes 1–13) have the merge base 4082091.
  - I checked again: a196da0, d0b9d3f and 0385178 (the opto commits) are not ancestors of 4c3a7bf. **No opto anywhere.**
- **Board:** 4c3a7bf doesn't touch `RobotBoardV1.kicad_pcb`. So the merge brought no board changes, and there was nothing to leave out. The board on this branch is byte-identical to cff772c's.
- **The one conflict, `Hardware/V1/README.md`:** both sides added a section just above "Routing fixes (MainBoardRouteSmall 11–17)":
  - the routing side added "Routing fixes 2" and renamed that heading to "copper superseded by fixes 2 above";
  - the charger side added "Charger lockout: software-only…".
  - **Resolution:** both kept, in this order: the charger section, then Routing fixes 2, then the old routing section under the routing side's new heading.
- **`Scripts/design.py`** merged without a conflict:
  - from the routing side, the sheet-4 note on bleed timing (5.2 s worst case);
  - from the charger side, everything else (JP701, JP702, JP801, Q704 and R708 DNP, CHG_OVR_N, R518 to 3V3).
- **Every other file** came from one side only: the charger side's scripts and sheets, and the routing side's router, hand tools and exports.
- **Regenerated:**
  - `build_schematic.py` reproduced exactly the auto-merged sheets: Esp32 is cff772c's, and ChargeInhibit, IoExpander, SafetyChain and the root are 4c3a7bf's. The `.kicad_pro` didn't change.
  - The netlist from the merged schematic has **no differences** from the netlist of 4c3a7bf's own schematic (parts, values, footprints, DNP, BOM flag, every pin's net). Every charger change is in, and nothing from the charger side was dropped.
- **Label fix:** M_CHG is **J1504.27 (Zio CN9-27, Nucleo PD1)**, not "J1501 pin 22". J1501 is now only the logical pin map (`MODULE_PINS[22]`; `MODULE_TO_ZIO` gives J_CN9 pin 27).
  - Fixed in: the README charger section, `DesignSpec-V1-Draft.md` item 8, a `design.py` comment, and a check_netlist comment and message.
  - The old H7Main README section, which is history, keeps its wording.
  - The check itself (`jpin(22) == "M_CHG"`) already reads the Zio contact.

## 2. The netlist diff (cff772c → MainBoardChargerSW)

Made with `Scripts/hand/net_diff.py`, comparing against the netlist of cff772c's committed schematic. Log: `Exports/RobotBoardV1-MainBoardChargerSW-2026-12-31-netdiff.txt`.

- **Totals:** 1,002 → 1,005 parts; 667 → 668 nets (KiCad's count, including single-pad nets).
- **New parts.** All three are solder jumpers, fitted, with no BOM line:
  - JP701 "CHG Q BYPASS", `Jumper:SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm`;
  - JP702 "CHG START SEL", `Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm`;
  - JP801 "CHG OVR", `Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm`.
- **Now DNP, same footprints:** Q704 (SOT-23, value gets " (DNP)") and R708 (10M 0603).
- **Pins:**
  - JP701.1 K1_Q3, JP701.2 K1_Q4.
  - JP702.1 3V3, JP702.2 START_CHG_SEL, JP702.3 CHG_OK_BUF.
  - JP801.1 CHARGER_PRESENT, JP801.2 GND, JP801.3 CHG_OVR_N.
  - U702.6: CHG_OK_BUF → START_CHG_SEL.
  - U504.17 and R518.1: EXP3_P14 → CHG_OVR_N.
  - R518.2: GND → 3V3.
- **Nets:**
  - new: START_CHG_SEL (JP702.2, U702.6) and CHG_OVR_N (JP801.3, R518.1, U504.17);
  - gone: EXP3_P14 (renamed).
- **Nothing else changed.**

## 3. Checks (all at nice 20, one at a time, on the merged schematic)

| Check | Result | Log (`Hardware/V1/Exports/RobotBoardV1-MainBoardChargerSW-2026-12-31-*`) |
|---|---|---|
| check_netlist | **0 problems**, exit 0. 1,005 parts, 573 nets, 1,466 structural checks; values, footprints and DNP 0 problems; 2,969 pads, 95 NC; 52 audit rows | `check_netlist.txt` |
| test_pin_rules (full run, no case list) | **"rule tests: 76 of 76 as expected"**, exit 0 (75 broken copies + the good one) | `test_pin_rules.txt` |
| ERC | **1 error, 0 warnings:** the known U302 pin 5 / U303 pin 4 power-output tie | `erc.rpt` |
| Netlist diff against cff772c | exactly the charger change (section 2) | `netdiff.txt` |
| safety_diagram | 0 problems (65 wires, 155 designators); same SVG as ChargerSoftware's | `safety_diagram.txt`, `SafetyChain.svg` |
| design_calcs | runs, exit 0 | `design_calcs.txt` |
| Schematic PDF | regenerated | `schematic.pdf` |
| Netlist | exported | `.net` |

**Not run:** DRC, check_routing and the routing self-tests. The board wasn't changed, and it doesn't match this schematic until the update in section 4 is done.

## 4. Board update list (for the routing builder)

*Updated in MainBoardChargerSW 2, after the checker's review of 4be9720.*

Read with `Scripts/hand/charger_jumper_spots.py`, read-only, on cff772c's board; I moved nothing. Log: `Exports/RobotBoardV1-MainBoardChargerSW2-2026-12-31-jumper_spots.txt`.

How the spots were picked:
- I used KiCad's stock footprints from the install. Their courtyards are **3.39 × 2.59 mm** for the 2-pad and **4.69 × 2.59 mm** for the 3-pad.
- Other parts' courtyards are taken as their bounding boxes, which is conservative.
- Pad gaps are measured edge to edge.
- Each spot is a suggestion. The board is dense, so the clear spots are 9–12 mm from the part each jumper serves.

**New footprints** (top side, copper only, not in the BOM):

| Ref | Footprint | Pads | Silk | Suggested spot |
|---|---|---|---|---|
| **JP701** (JP_CHG_Q) | `Jumper:SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm` (net tie, bridged) | 1 K1_Q3, 2 K1_Q4 | "CUT + FIT Q704 = HW CHG LOCK" | **(149.97, 131.50), rot 90**, 9.7 mm from Q704. Courtyard gap 0.75 mm, nearest pad 1.60 mm, no top copper in the courtyard. K1_Q4 already runs from Q704 to Q729 (151.75, 121.47), and K1_Q3 from Q727 to Q704. |
| **JP702** (JP_CHG_AND) | `Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm` (pads 1–2 bridged) | 1 3V3, 2 START_CHG_SEL, 3 CHG_OK_BUF | "3V3 \| AND \| CHG" | **(116.75, 121.34), rot 0**, 11.0 mm from U702. Courtyard gap 0.66 mm, nearest pad 1.84 mm, 9 mm from any TMR_RC/TMR_HI copper or pad, no top copper in the courtyard. The closer spot from the first list, (121.75, 111.84), sits on TMR_RC copper and is dropped. Nearer spots exist at (124.75, 105.84) rot 90 (8.5 mm, 1.44 mm from TMR_RC), but STR_Q and H7_NRST copper cross them. |
| **JP801** (JP_CHG_OVR) | `Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm` (open) | 1 CHARGER_PRESENT, 2 GND, 3 CHG_OVR_N | "CHG OVR: bridge = no charger", plus a silk outline | **(215.78, 105.53), rot 0**, 12.4 mm from R518. Courtyard gap 1.38 mm, nearest pad 2.22 mm, nearest fine-pitch pad 3.04 mm, no top copper in the courtyard. It gets hand-bridged in the field, so it was searched with a courtyard gap ≥ 0.5 mm, pad gap ≥ 1.0 mm and fine-pitch gap ≥ 2.5 mm; no spot within 14 mm of U504 met that. The first list's spot (218.94, 123.14) was about 1.0 mm from U504 pin 1, and its middle pad is GND next to pin 2's 3V3, so it's dropped. |

**Parts that become DNP and keep their footprints and copper:**
- Q704, SOT-23 at (140.975, 127.995): pad 1 CHG_OK, 2 K1_Q4, 3 K1_Q3.
- R708, 0603 at (149.775, 136.275): pad 1 CHG_OK, 2 GND.

Mark both DNP on the fab and assembly layers. Their nets don't change.

**Every net that changes, with the copper on it today:**
- **K1_Q3** (12 copper items) and **K1_Q4** (49): the nets are unchanged; JP701 joins them. Q729 pad 3 stays on K1_Q4.
- **CHG_OK_BUF** (no copper yet): it now holds U703.4 and JP702.3 only, and U702.6 leaves it. It's already in JOINED's failing list on cff772c, and it now has to join U703.4 to JP702.3.
- **START_CHG_SEL** (new): U702.6 and JP702.2. U702.6 is the Start AND's third input, and floating it is undefined. ISLANDS catches it while it's unrouted. Once it's routed, add it to `Scripts/joined_base.txt` so JOINED keeps it.
- **3V3** gains JP702.1 and R518.2. **GND** gains JP801.2 and loses R518.2.
- **R518 pad 2** (223.775, 114.20) has a 0.40 mm F.Cu GND stub, (223.425, 113.825)–(223.225, 113.625), to its own GND via at (223.225, 113.625) (0.45 mm, drill 0.20). Nothing else uses that via.
  - Both the pad and the via are inside the In2.Cu 3V3 pour's outline and the In1.Cu GND pour's outline.
  - **Re-net the stub and the via to 3V3**, refill the zones, then check two things: In2 connects the via, and In1's GND plane clears it.
  - Otherwise, remove both and run a new 3V3 track. The nearest 3V3 F.Cu track ends are about 2.7 mm away, at (225.1, 111.9) (checker).
- **EXP3_P14 → CHG_OVR_N** (7 copper items; a rename): U504.17, R518.1, JP801.3.
  - `Scripts/joined_base.txt` now lists CHG_OVR_N.
  - `route_rules.joined_rule` now fails loudly when a listed net isn't on the board. So check_routing's JOINED fails on CHG_OVR_N until this rename is on the board.
- **CHARGER_PRESENT** (52 copper items) gains JP801.1.
- **TMR_RC is a guarded high-impedance net:** the contactor timer node, R717 1M and 2 × 1 µF C0G, read by a TLV7031 with pA bias. It's in route_board's HIGHZ set, so rule R3 applies.
  - If any TMR_RC copper moves to make room, keep R3.
  - Keep JP702's 3V3 pad well clear of it: surface leakage into a 1M node shifts the timing. The suggested spot is 9 mm away.
- **DRC:** JP701 and JP702 will show as net ties, because their footprints say so. Don't add a copper short anywhere else.

## 5. What each charger safety layer does and doesn't catch in this build

This build is software-only: JP701 bridged, Q704 and R708 DNP, JP702 on 1–2, JP801 open. **Nothing in hardware stops arming or driving with a charger in.** The M4 has the only say, through K1_ALLOW.

| Layer | Catches | Doesn't catch |
|---|---|---|
| **The M4's decision from PD1** (M_CHG = CHARGER_PRESENT, through U1502 and 330R, with a 100k pull-up to "charger in"; it holds K1_ALLOW low) | Arming with a charger in. Arming with a broken inhibit wire or a missing 68k end-of-line resistor: the line reads "charger in". An open M_CHG line also reads "charger in". A plug-in while armed, **only if** the M4 drops K1_ALLOW when PD1 goes high. If the M4 can't confirm a PD1 reading, it refuses. | **Any firmware mistake:** there's no hardware backstop. **The M4 code isn't written yet** (Firmware backlog 39 (d)), so until it lands and passes the bench test, the board mustn't drive. The chain watchdog only catches a hung M4, not a wrong decision. A charger whose own inhibit contact fails open. A window comparator or U804 stuck in the "no charger" state. |
| **JP801 override** (bridged across all three pads) | A false "charger in" (a broken wire, a failed end-of-line resistor, a stuck comparator): CHARGER_PRESENT, and so PD1 and U504 P12, read "no charger", and the robot can arm. P14 reads LOW, for display and log. It works only because the arm rule uses CHARGER_PRESENT alone. | **Once bridged, a real charger is invisible.** The robot arms and drives with the cord in. "Override is always override": no re-arm refusal is tied to it. A half-bridged JP801 either does nothing or doesn't show on P14 (firmware logs both). It can't override an unreadable PD1 or an unpowered H7: those still refuse (they fail closed). |
| **The cord-in, wall-off gap** | Nothing in hardware or firmware. It's covered by the Owner's habit of unplugging the charger from the robot first. | With an active-inhibit charger (Pride's EA24030-9C and Soneil are documented), cord in with mains off reads "unplugged". So someone can press Start with the cord in before the wall is on. Or a robot still armed when someone plugs it in stays armed until mains comes on, while a person is at the socket. The habit covers unplugging at the end of a charge. It doesn't cover the moment between plugging in and switching the wall on. |
| **The window's blind band** (TLV7031 window, 68k end of line) | A broken wire reads "charger in", the safe side, as long as the node leaks less than about 12.9 µA. Since MainBoardChargerSW 2, D802 is a BZT52C6V2. Its datasheet limit, ≤ 3 µA at 4 V at 25 °C, covers the node's 3.4 V. With the 0.31 µA CH6 path, an open wire reads ≥ 0.929 × 3V3, against the high threshold's 0.717. | A broken wire whose loose end leaks 17.5k–157k to pack negative, or more than about 12.9 µA of leakage on CHG_INH_N (dirt, or D802 hot), reads "unplugged, wire intact". The robot then arms with no inhibit wire, and the software lockout can't see it either. **D802's leakage hot is not specified:** at its 25 °C limit, and doubling every 10 °C (EST), it would reach the edge near 46 °C. Typical parts leak far less (EST). The new bring-up check measures the open-wire reading at about 70 °C. |

**Is the merge unsafe? No.**
- The charger can still stop arming in software. CHARGER_PRESENT reaches PD1 and U504 P12, and check_netlist enforces that both are downstream of JP801.
- No check passes because something was dropped: the netlist equals 4c3a7bf's, and all 76 cases ran.
- The open item is the same as on 4c3a7bf: the M4's PD1 code. Until it lands, the board must not drive.

## 6. MainBoardChargerSW 2: the checker's fixes on 4be9720

Source: the checker's review, `Jobs/2026-12-RobotBoard/Reports/2026-12-31-CheckChargerSW.md` ("OK with fixes"). Everything is on the same branch, and the board file wasn't touched.

- **Must fix (done):** the README's top list, "Before this board drives anything", now has a third bullet. Until the M4's PD1 charger code is written and passes the bring-up bench test, nothing stops arming or driving with a charger plugged in. The bring-up checklist item now also says the M4 code has to exist first.
- **Cord in, wall off:** the README's as-built layer table now has a row for it. It's covered by the Owner's habit of unplugging from the robot first, and caught by neither build.
- **JOINED:** `Scripts/joined_base.txt` now lists CHG_OVR_N instead of EXP3_P14. The file's one hand edit is noted in its header.
  - `route_rules.joined_rule` now fails, naming the net, when a listed net isn't on the board.
  - I tested it with a stand-in board model. All 455 listed nets present gives no fail. EXP3_P14 instead of CHG_OVR_N gives "JOINED missing nets: CHG_OVR_N".
  - On cff772c's board all 455 nets are present today. After the rename, CHG_OVR_N will be missing until the board is updated, so JOINED fails loudly there by design.
- **Board update list:** section 4 is rewritten. It uses the stock courtyards, keeps JP801 clear of fine-pitch pads, adds R518's stub and via, and gives the TMR_RC guard and the START_CHG_SEL note.
- **Notes:**
  - spec item 7 now describes the software-only chain and Start AND, with the fallback named;
  - Q729's note now says M_K1_ALLOW is J1505.33 (CN10-33, PE0);
  - the README file table has rows for both MainBoardChargerSW export sets and the two hand scripts, and points to this branch's PDF;
  - the routing section's old counts are marked "(at cff772c)".

### The zener leakage (D802), settled

- **Which figure applies:** neither. Both were bad bookkeeping, not datasheet figures for this node.
  - **The 13.4 µA** ("dsmax" in `design_calcs.py leak_inputs()`) was the Draft4 sum: two LVC inputs at 5 µA max, the zener at 3 µA, and R708's 10M. None of those LVC readers is on CHG_INH_N any more (since H7Main its readers are U802/U803, the TLV7031s, at 2 pA typ), and R708 is DNP. That line is removed, with a note.
  - **The 7.4 µA** in `h7main()` was borrowed from the e-stop sense calculation.
- **The datasheet** (Diodes DS18004, `Jobs/2026-12-RobotBoard/Datasheets/Diodes-ds18004-BZT52C.pdf`, already on file, so nothing was downloaded):
  - for the BZT52C5V6, IR ≤ 1.0 µA at VR = 2 V, TA = 25 °C, and nothing at the node's 3.4 V or hot. **So the old part had no bound at all at this node.**
  - IR is given at 25 °C only, for every type.
- **The edge:** an open wire reads "unplugged" above **12.9 µA** on the node. That's with 3V3 at 3.2 V, the high threshold's max of 0.717, 8 mV offset, 8.5 mV half-hysteresis and R802 at +1 %.
- **The fix, done, and kept (Wags, option (i))** (a value swap only: same SOD-123 footprint, same datasheet, no board change): **D802 → BZT52C6V2**.
  - **Leakage:** IR ≤ 3.0 µA at 4 V (25 °C), which bounds the node's 3.4 V. With the fixed 0.31 µA (R801 → the CH6 divider, 10M + 1M), an open wire reads ≥ 0.929 × 3V3 at 3.2 V. That's a margin of 0.212 to the high threshold, and the leakage is 4.0× under the edge.
  - **Clamp:** VZ ≤ 6.6 V at 5 mA, +3.7 mV/°C max, so ≤ 6.77 V at 70 °C. That's under the TLV7031 inputs' 7 V (SLVSE13J 5.1). The 5V6 clamped at ≤ 6.0 V, so the margin is smaller. The fault current with 29.4 V on the pin is ≤ 2.4 mA, and ≤ 53 µA flows back into 3V3 through R802 in that fault (was ~41 µA).
  - **Why not a part already on the BOM:** the BZT52C8V2 has the lowest IR but clamps at up to 8.98 V hot, above 7 V. The BZT52C5V1 (D720) is worse than the 5V6. No other zener on the BOM fits.
  - **The LCSC code is still to find,** as it was for the 5V6. It's in `LCSC_TO_FIND`. Not checked at JLC.
- **What it still doesn't prove:** hot leakage. The datasheet has no IR limit above 25 °C. The unsafe band is about **12.9–36 µA** on the node: an open wire reads "unplugged" in between, "open" below and "charger in" above. If a part sat at its 25 °C limit and doubled every 10 °C (EST: TI states that rule for the TLV7031's inputs, not Diodes for the zener), it would be in the band at about 46–61 °C. Typical parts are orders of magnitude below the limit (EST), but that isn't proven.
  - So the README adds a **bring-up check** (threshold from the re-check of ef46df6). With the inhibit wire open at J801 and the board at about 70 °C, CHG_INH_N must read **≥ 0.90 × 3V3** on a meter, and CHARGER_PRESENT must read "charger in". That proves this board's D802 leaks ≤ 4.9 µA hot, so (doubling every 10 °C, EST) it can't reach the band below about 84 °C. Repeat it if D802 is replaced.
  - **If it fails, the fallback is the BAS416 clamp** (option (iii) in the re-check). A BAS416 (on the BOM; IR ≤ 80 nA at 75 V, Tj 150 °C, datasheet) goes from the node into a held clamp node, in place of D802. That's about three parts and a layout change. The Wags decision is to keep the BZT52C6V2, option (i).
  - **The robust fix, proposed and not done** (it changes a footprint and the harness): scale the sense network. R802 and the 68k end-of-line resistor become 33k, and R801 becomes 4.7k. R801 must then be 0805: (29.4 − 5.8) V across 4.7k is 0.12 W. The window readings barely move: unplugged 0.533 (was 0.534) and charger in 0.125 (was 0.128). The edge doubles to about 26 µA, and the sense idle current doubles to ~47 µA unplugged and ~88 µA with a charger in.
- **The must-fail tests** (test_pin_rules cases 76–78; check_netlist's new "CHG CLAMP" rule, reading `design.ZENER_DS18004`):
  - D802 as BZT52C5V6 fails: "IR is specified only up to 2.0 V, below the node's 3.4 V".
  - D802 as BZT52C8V2 fails: "VZ up to 8.98 V at 70 C, above the TLV7031 inputs' 7.0 V".
  - D802 as a part with no limits on file (MMSZ5V6) fails: "has no datasheet limits".
  - The rule also requires the IR limit plus the fixed leakage to be at most a third of the edge.

### Checks (MainBoardChargerSW 2, at nice 20, one at a time)

| Check | Result | Log (`Hardware/V1/Exports/RobotBoardV1-MainBoardChargerSW2-2026-12-31-*`) |
|---|---|---|
| check_netlist | **0 problems**, exit 0. 1,005 parts, 573 nets, **1,469** structural checks (3 new: the CHG CLAMP rule) | `check_netlist.txt` |
| test_pin_rules (full run) | **"rule tests: 79 of 79 as expected"**, exit 0 (78 broken copies + the good one; 76–78 are new) | `test_pin_rules.txt` |
| ERC | **1 error, 0 warnings:** the known U302/U303 tie | `erc.rpt` |
| Netlist diff | against 4be9720: **only D802's value** (BZT52C5V6 → BZT52C6V2, same footprint). Against cff772c: the charger change plus D802 | `netdiff.txt` |
| safety_diagram | 0 problems (65 wires, 155 designators) | `safety_diagram.txt`, `SafetyChain.svg` |
| design_calcs | runs, exit 0 (the new open-wire and edge lines) | `design_calcs.txt` |
| Jumper spots | section 4 | `jumper_spots.txt` |
| Schematic PDF, netlist | regenerated, exported | `schematic.pdf`, `.net` |

**Not run:** DRC, check_routing and the full routing self-tests. The board wasn't changed.

**MainBoardChargerSW 3 (documents and tests only, after the re-check of ef46df6, "OK"):**
- the hot bring-up check now asks for ≥ 0.90 × 3V3, states the 12.9–36 µA band and names the BAS416 fallback;
- the edge is 12.9 µA everywhere: `design.CHG_LEAK_EDGE`, the notes, design_calcs and the README;
- `design_calcs` now prints the band's top, 36.5 µA;
- test_route_rules has cases 36–37 for JOINED's missing-net message, on a stand-in board model. I ran those two cases on their own: both ok. The full test_route_rules needs the old boards and wasn't re-run. Expect 37 of 37 with a routed board, 33 of 33 with `-`.
- The schematic was regenerated: only two notes changed, on D802 and R802, and the netlist's parts and nets are identical to ef46df6's. check_netlist gives 0 problems, and test_pin_rules gives "rule tests: 79 of 79 as expected" (exit 0). Logs: `Hardware/V1/Exports/RobotBoardV1-MainBoardChargerSW3-2026-12-31-*`.

## Files

- Branch `MainBoardChargerSW`; worktree `/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardChargerSW`.
- `Hardware/V1/README.md`: a MainBoardChargerSW section, and a note on the board row.
- Logs: `Hardware/V1/Exports/RobotBoardV1-MainBoardChargerSW-2026-12-31-*` (the merge, 4be9720) and `Hardware/V1/Exports/RobotBoardV1-MainBoardChargerSW2-2026-12-31-*` (the fixes, current).
- Changed in MainBoardChargerSW 2: `Hardware/V1/Scripts/design.py` (D802, `ZENER_DS18004`, Q729's note), `check_netlist.py`, `test_pin_rules.py`, `design_calcs.py`, `route_rules.py`, `joined_base.txt`, `hand/charger_jumper_spots.py`, `DesignSpec-V1-Draft.md`, `README.md`.
- New scripts: `Hardware/V1/Scripts/hand/net_diff.py` and `Hardware/V1/Scripts/hand/charger_jumper_spots.py` (KiCad's bundled Python, read-only).
