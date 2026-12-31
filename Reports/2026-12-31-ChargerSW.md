# MainBoardChargerSW: the software-only charger lockout on the routing line (2026-12-31)

*ElectricalTeam, schematic builder. Branch `MainBoardChargerSW` in afugs98/RobotBoard, from MainBoardRouteSmall cff772c. Not checked yet by the checker.*

**In short:** ChargerSoftwareFixes (4c3a7bf) is merged onto cff772c. There was one conflict, in the README, and both sides were kept. The schematic is electrically identical to 4c3a7bf's. Against cff772c, the netlist changes are exactly the charger change. check_netlist found 0 problems, test_pin_rules passed 76 of 76, and ERC shows only the known U302/U303 tie. The board file is cff772c's, untouched, and still needs the update in section 4.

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

Read with `Scripts/hand/charger_jumper_spots.py`, read-only, on cff772c's board. Log: `…-jumper_spots.txt`.
- The spots below have no other footprint's courtyard within 0.25 mm, using courtyard sizes for the stock jumpers that are an estimate (EST): 2.9 × 2.0 mm for the 2-pad, 4.2 × 2.0 mm for the 3-pad.
- I moved nothing. Each spot is a suggestion.

**New footprints** (top side, copper only, not in the BOM):

| Ref | Footprint | Pads | Silk | Suggested spot |
|---|---|---|---|---|
| **JP701** (JP_CHG_Q) | `Jumper:SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm` (net tie, bridged) | 1 K1_Q3, 2 K1_Q4 | "CUT + FIT Q704 = HW CHG LOCK" | **(135.47, 128.00), rot 90**, 5.5 mm left of Q704. No top copper or vias in the box. Next best: (141.97, 133.50), rot 0, 5.6 mm below Q704, also clear. |
| **JP702** (JP_CHG_AND) | `Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm` (pads 1–2 bridged) | 1 3V3, 2 START_CHG_SEL, 3 CHG_OK_BUF | "3V3 \| AND \| CHG" | **(121.75, 111.84), rot 90**, 4.3 mm from U702, by its pin 6 (124.30, 113.21). No courtyard clash, but **TMR_RC (15 items) and TMR_HI (1) top copper run through that box**, and no copper-free spot exists within 10 mm. So the TMR_RC copper there moves, or the routing builder picks a spot. Pad 2 should face U702 pin 6. |
| **JP801** (JP_CHG_OVR) | `Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm` (open) | 1 CHARGER_PRESENT, 2 GND, 3 CHG_OVR_N | "CHG OVR: bridge = no charger" | **(218.94, 123.14), rot 90**, 5.9 mm left of U504. No top copper or vias in the box, and it can be reached with an iron. U504's P12/P14 pads are 15 (226.72, 118.28) and 17 (225.42, 118.28); R518 is at (223.78, 115.03). |

**Parts that become DNP and keep their footprints and copper:**
- Q704, SOT-23 at (140.97, 128.00): pad 1 CHG_OK, 2 K1_Q4, 3 K1_Q3.
- R708, 0603 at (149.78, 136.28): pad 1 CHG_OK, 2 GND.

Mark both DNP on the fab and assembly layers. Their nets don't change.

**Every net that changes, with the copper on it today:**
- **K1_Q3** (12 copper items) and **K1_Q4** (49): the nets are unchanged; JP701 joins them. Q729 pad 3 stays on K1_Q4.
- **CHG_OK_BUF** (no copper yet): it now holds U703.4 and JP702.3 only. U702.6 leaves it.
- **START_CHG_SEL** (new): U702.6 and JP702.2.
- **3V3** gains JP702.1 and **R518.2**.
  - R518.2 has a GND track end on it today. That copper must go, and the pad moves to 3V3.
- **GND** gains JP801.2 and loses R518.2.
- **EXP3_P14 → CHG_OVR_N** (7 copper items: a rename): U504.17, R518.1, JP801.3.
- **CHARGER_PRESENT** (52 copper items) gains JP801.1.
- **DRC:** JP701 and JP702 will show as net ties, because their footprints say so. Don't add a copper short anywhere else.

## 5. What each charger safety layer does and doesn't catch in this build

This build is software-only: JP701 bridged, Q704 and R708 DNP, JP702 on 1–2, JP801 open. **Nothing in hardware stops arming or driving with a charger in.** The M4 has the only say, through K1_ALLOW.

| Layer | Catches | Doesn't catch |
|---|---|---|
| **The M4's decision from PD1** (M_CHG = CHARGER_PRESENT, through U1502 and 330R, with a 100k pull-up to "charger in"; it holds K1_ALLOW low) | Arming with a charger in. Arming with a broken inhibit wire or a missing 68k end-of-line resistor: the line reads "charger in". An open M_CHG line also reads "charger in". A plug-in while armed, **only if** the M4 drops K1_ALLOW when PD1 goes high. If the M4 can't confirm a PD1 reading, it refuses. | **Any firmware mistake:** there's no hardware backstop. **The M4 code isn't written yet** (Firmware backlog 39 (d)), so until it lands and passes the bench test, the board mustn't drive. The chain watchdog only catches a hung M4, not a wrong decision. A charger whose own inhibit contact fails open. A window comparator or U804 stuck in the "no charger" state. |
| **JP801 override** (bridged across all three pads) | A false "charger in" (a broken wire, a failed end-of-line resistor, a stuck comparator): CHARGER_PRESENT, and so PD1 and U504 P12, read "no charger", and the robot can arm. P14 reads LOW, for display and log. It works only because the arm rule uses CHARGER_PRESENT alone. | **Once bridged, a real charger is invisible.** The robot arms and drives with the cord in. "Override is always override": no re-arm refusal is tied to it. A half-bridged JP801 either does nothing or doesn't show on P14 (firmware logs both). It can't override an unreadable PD1 or an unpowered H7: those still refuse (they fail closed). |
| **The cord-in, wall-off gap** | Nothing in hardware or firmware. It's covered by the Owner's habit of unplugging the charger from the robot first. | With an active-inhibit charger (Pride's EA24030-9C and Soneil are documented), cord in with mains off reads "unplugged". So someone can press Start with the cord in before the wall is on. Or a robot still armed when someone plugs it in stays armed until mains comes on, while a person is at the socket. The habit covers unplugging at the end of a charge. It doesn't cover the moment between plugging in and switching the wall on. |
| **The window's blind band** (TLV7031 window, 68k end of line) | A broken wire reads "charger in", the safe side. | A broken wire whose loose end leaks 17.5k–157k to pack negative, or more than about 12.5 µA of leakage on CHG_INH_N (dirt, D802 leakage), reads "unplugged, wire intact". The robot then arms with no inhibit wire. The software lockout can't see that either. |

**Is the merge unsafe? No.**
- The charger can still stop arming in software. CHARGER_PRESENT reaches PD1 and U504 P12, and check_netlist enforces that both are downstream of JP801.
- No check passes because something was dropped: the netlist equals 4c3a7bf's, and all 76 cases ran.
- The open item is the same as on 4c3a7bf: the M4's PD1 code. Until it lands, the board must not drive.

## Files

- Branch `MainBoardChargerSW`; worktree `/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardChargerSW`.
- `Hardware/V1/README.md`: a MainBoardChargerSW section, and a note on the board row.
- Logs: `Hardware/V1/Exports/RobotBoardV1-MainBoardChargerSW-2026-12-31-*`.
- New scripts: `Hardware/V1/Scripts/hand/net_diff.py` and `Hardware/V1/Scripts/hand/charger_jumper_spots.py` (KiCad's bundled Python, read-only).
