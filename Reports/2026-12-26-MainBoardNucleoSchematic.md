# MainBoardNucleo schematic pass (robot main board V1), 2026-12-26

*ElectricalTeam board builder. Branch `MainBoardNucleo` in the RobotBoard repo, cut from H7Main 24c8e89 (the checker fixes); pushed. Schematic, plus the outline and the Nucleo footprint on the PCB. **Checked 2026-12-26: OK with fixes; fix pass in 5470d30, re-checked "OK with fixes"; fix 2 is the next section** (later sections describe earlier commits; where they differ, the newest section wins). The same text is in `Hardware/V1/README.md`, section "MainBoardNucleo schematic pass".*

## Commits

| Commit | What |
|---|---|
| 24c8e89 | (H7Main) Checker fixes 1–5 and the quick nits: the base of this branch |
| 06a97ca | Nucleo on four Zio sockets, sheet 21, K1_ALLOW 3-pad, 300 × 160 outline, check rules and tests |
| d06c46b | README section, silkscreen rule on every mode link, re-exports |
| 0effc04 | Reports/2026-12-26-MainBoardNucleoSchematic.md |
| 5470d30 | Fix pass: the checker's 4 must-fixes, S2, N8 and the nits; this report's fix-pass section |
| (fix-2 commit) | Fix 2: the re-check's 2 must-fixes, S1–S3, K1 FETs and N1–N7; this report's fix-2 section |

The H7 is now a **NUCLEO-H755ZI-Q plugged straight onto the main board** on four Zio sockets. The carrier board is retired. This is a schematic pass: on the PCB, only the outline and the Nucleo footprint changed. Built in mode B. Mode A stays as unfitted 0 Ω links (Owner decision).

Sources: `Jobs/2026-12-RobotBoard/Research/2026-12-26-NucleoPinMap-V2.md` (V2, the V2.1 addendum, and Firmware's agreement: TIM17 BKE = 1, touch INT stays on PF11); ST UM2408 Rev 6 Table 17 p.38–41 (Zio pins), Table 5 p.19 (VIN 7–11 V, 450 mA); the retired carrier's picks (`RobotBoardNucleoCarrier` commit adde8a9, `NucleoCarrier/README.md`); the placement study and its check (Nucleo at x 274–344, turned 180°, holes at 344 − X). Microchip MCP2562FD DS20005284A p.1–5 and onsemi NUP2105L Rev. 13 p.1 were downloaded today (`Datasheets/Downloads.tsv`).

## Fix 2 (2026-12-26, after the re-check's "OK with fixes")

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

## Fix pass (2026-12-26, after the checker's "OK with fixes")

Review: `Jobs/2026-12-RobotBoard/Reviews/2026-12-26-MainBoardNucleo-Check.md` (Part 1, the H7Main fixes: OK; Part 2: OK with fixes). One fix commit on top of 0effc04; no history rewritten. Tables further down are updated to match.

| Item | What changed |
|---|---|
| **Must-fix 1: EXP_3V3** | Now from its own **AP2112K-3.3 (U_EXP_LDO) on 5V_AUX**, then F2102 (now F702's 0.1 A PTC line). It no longer touches MOD_3V3, so a module driving header pin 2 can't reach the Nucleo, and EXP_3V3 no longer eats the Nucleo's VIN budget. Budget 100 mA (0.17 W in the SOT-25, ~31 K rise). Pull-ups that face Nucleo pins stay on MOD_3V3; header-side pull-ups (on Ioff inputs) and U_CHAINOK are on EXP_3V3. A check rule forbids any part between EXP_3V3 and MOD_3V3. Sheet-21 note corrected. |
| **Nucleo VIN budget** | UM2408 Table 5: 450 mA at 7–9 V for the whole Nucleo (MB1363 runs everything from VIN through its LD1117 and ST1L05). Our load on MOD_3V3 is ≤ ~7 mA worst EST: I²C pull-ups (six 4.7k, 4.2 mA when all held low), bumper pull-ups 0.66 mA (the NC switches are normally closed), CAN TXD / strap / CS pull-ups ~1 mA, seven LVC buffers (µA), MCP2562FD VIO (< 1 mA EST). Everything heavier is on 5V_AUX. |
| **Must-fix 2: buck feedback** | Chose **RFBT = 100k** (TI's recommended value, SNVSBF0C §8.2.1.2.2), so no CFF is needed. NUC_VIN 100k / 15.0k = 7.67 V (7.42–7.92 V with 1 % parts and VFB 0.985–1.015 V); 5V_AUX and the **tracker buck U1101** 100k / 24.9k = 5.02 V (TI's own 5 V example, Table 8-2). All three rails are switched, so the extra divider current costs nothing parked. The always-on 3V3 buck U201 keeps 1M / 432k (idle) and so needs its CFF: C208 is now **2.2 pF C0G** from Eq. 9 (was "22pF TBD"; checker N13). R2102 left the 0.1 % list. |
| **Must-fix 3: mode links** | Every A/B pair is now **one physical part on one 3-pad footprint**: `RobotBoardV1.pretty/ModeLink_3Pad_0603` (new project footprint library, `fp-lib-table`). Pads 1–2–3 sit in a row at 1.25 mm pitch: one 0603 across 1–2 (A) or 2–3 (B). The two positions overlap by 0.35 mm, so both can't be fitted. Symbol `RobotBoardV1:ModeLink3`; the value shows `[fit B]`. Covered: R602 (heartbeat), R1533/R1535 (PWM L/R), R1537/R1539 (safety SDA/SCL), R1541/R1543 (their pull-ups), R781 (K1_ALLOW), and for the same reason R419 (GPIO13 strap), R613 (stretcher pull-up) and R1548 (GPIO14). The A designators (R601, R1532, R1534, R1536, R1538, R1540, R1542, R780, R409, R611, R1547) are burned; no other designator moved. `check_netlist.py` splits each part back into its logical A/B halves for the rules. New rule: each pair is one footprint, and no half exists as its own part (mutation test 33). Pin audit row added. Footprint pad size TO VERIFY against JLC at layout. Not converted: LNK_STRAP_A/B (0R vs 10k, both fitted is harmless) and LNK_E4_B (GPIO4's SPI link, B-only). |
| **Must-fix 4: ESD** | **28 rail-less bidirectional TVS footprints** (Device:D_TVS, SOD-523, line to GND only, **DNP until picked**): every signal pin of J2104 (15), J2105 (10) and J2106 (3; I²C2 gets its own pair at each connector). CANH/CANL keep the NUP2105L. A rule requires an ESD footprint on every off-board signal pin and forbids a rail pin on any of them. I²C4 now goes through **100R** (R on each line) to the header. |
| **Should-fix S2: outputs** | PWM 1–4 leave through a new LVC125 (U_EXPBUF3), UART A TX through U_EXPBUF1's spare channel, UART B TX through a 1G125 (U_EXPBUF4), all on MOD_3V3, then 330R. Pull-downs on both sides of the PWM buffers (Nucleo side 10k as before; header side 100k), TX pull-ups both sides (100k). The Ioff rule now covers these outputs too. |
| **S1: I²C back-feed** | No TCA4307 (as asked). **Accepted small item:** an externally powered I²C device with its own 3.3 V pull-ups can push ~0.35 mA per line through our 4.7k pull-ups into an unpowered MOD_3V3. It doesn't damage anything; the H7 sits in brown-out. Rule for module makers: power from the header pins. |
| **N8: pcb_nucleo.py** | Safe to re-run now: it stretches the outline only if the right edge is still at 250 and adds H1503 only if it's missing (a second run leaves the board byte-identical). `build_layout.py` still doesn't know about either: fold it in before the next layout run. |
| **Nits** | Headings no longer say "not checked". R1529's note says 2.73 V. `design_calcs` K1 pull-in now budgets four FETs: no pull-in below ~18.5 V typ, ~19 V cold-coil worst, ~21.5 V hot coil (est; open item 23). NUC_VIN inductor **22 µH** (Bourns SRN6045TA-220M, Isat 3.3 A ≥ ILS-LIMIT 2.8 A max; the 15 µH line is Isat 3.8 A: `Datasheets/Bourns-SRN6045TA.pdf`, downloaded today): ripple 0.64 A p-p, K = 0.32. **220 nF 100 V X7R** (C1206, an existing line) at VIN on all four bucks. **5V_AUX to the display and relay connectors is fused** (PTC_5V_DISP, PTC_5V_RLY; 0.5 A line). Bumper edge: 1 ms closing, **2 ms on a hit**. 300 × 160 is the Owner's yes (below). Part types reconciled (below). F_MOD at a 16 V pack: 0.70 A worst EST (checker N3), still under 1 A. Open feedback resistor = buck output toward MOD_VIN: an accepted single-point risk (N4), recorded here. |

**Board size:** the Owner said yes to growing the board (2026-12-26, via Wags): "you can grwo the baord right now tthat is fin e". The 200 × 160 section further down is superseded.

**Fitted part types (reconciled):** by value + footprint, holes and test points left out (the checker's method), **172 (24c8e89) → 185 (0effc04) → 190 now.** The fix pass added 15k 1 %, 24.9k 1 %, 2.2 pF C0G and 22 µH, and dropped 22 pF and 249k (net +2). The other +3 are the 0R, 4.7k and 100k 0603 lines counted again on the 3-pad footprint: the same parts to buy. So **187 distinct parts to buy**. My earlier "188" counted holes and test points.

**Checks (fix pass):** check_netlist 0 problems (1,003 parts, 52 DNP, 572 nets; 1,484 structural checks; 3,111 pads, 242 NC; 52 audit rows, 262 parts, 1,019 pads). test_pin_rules 36 of 36. ERC: only the usual U302/U303 tie. safety_diagram 0 problems. **Mode-A scratch build** (`BUILD_MODE = "A"`, outside the repo): check_netlist 0 problems (64 DNP, 1,478 structural checks), ERC only the U302/U303 tie. Exports: `Exports/RobotBoardV1-MainBoardNucleoFix-2026-12-26-*`.

**For layout (not now):** check each socket's odd/even column against the Nucleo (KiCad's PinSocket puts pad 2 at −2.54 mm, the mirror of PinHeader; the Nucleo is turned 180°). Keep R1212, C1202 and C1205 close to U1201 pin 3. Bench: with the Nucleo unplugged and MOD_VIN on, check MOD_3V3 stays near 0 V (MCP2562FD VDD up, VIO down).


## What changed

| Item | Detail |
|---|---|
| **Nucleo sockets** (sheet 15) | J1502 CN7 2×10, J1503 CN8 2×8, J1504 CN9 2×15, J1505 CN10 2×17. All 2.54 mm THT female, 8.5 mm, hand-fit by the Owner with the Nucleo plugged in as the jig. Mapped per the pin map. Every unused contact is left unconnected, with its reason in `design.ZIO_NC` (the NC list). |
| **J1501 gone** | J1501, its standoffs H1501/H1502, the BOOT0 buffer U1503, its 100 nF C1505 and R1512 are removed. BOOT0 is only on morpho CN11-7 and the Nucleo's R36 holds it low. U504 P2 is now a spare output, still held by R_BOOT0_PD. Designators burned with `skip()`, so no other part moved. The old M_* nets keep their names: `design.MODULE_TO_ZIO` maps each old J1501 pin to its socket contact. |
| **Nucleo footprint** | H1503 uses `Module:ST_Morpho_Connector_144_STLink_MountingHoles` (outline and 5 × 3 mm holes). Its 148 morpho pads are on the NC list. **It drills 148 unused holes:** the Nucleo ships without morpho headers (UM2408 p.46). A holes-only copy is a one-line swap at layout. |
| **Power** | NUC_VIN = LMR36520 (U2101), 1M / 150k 0.1 % = **7.67 V** (7.48–7.86 V EST) into **CN8-15 VIN. The Nucleo's JP2 must be on 3–4** (in the sheet notes; on the silkscreen at layout). 5V_AUX = LMR36520 (U2102), 5.0 V, for the display, the relay board and the expansion header. Both run from MOD_VIN, so U504 P0 still power-cycles the whole H7 side. MOD_3V3 = the Nucleo's 3V3 (CN8-7). **CN8-9 (5V) and morpho CN12-8 are never connected** (a check rule and a mutation test guard CN8-9). EXP_3V3 = MOD_3V3 through a 0.5 A PTC; 5V_EXP = 5V_AUX through a 0.5 A PTC (both TO SIZE). |
| **CAN-FD** | MCP2562FD (U2103): VDD on 5V_AUX, VIO on MOD_3V3, so RXD can't exceed the Nucleo's 3V3. STBY is tied low (normal mode). TXD has a 10k pull-up to MOD_3V3. NUP2105L ESD. 120 Ω termination via jumper J2101. FDCAN1 on PB8/PB9. CAN goes out on the expansion header. |
| **Expansion header** J2104 (2×13 box) | CAN, UART A (PD5/PD6) and B (PC12/PD2), I²C4 (PF14/PF15, 4.7k to MOD_3V3), PWM 1–4 (PF7, PA3, PC8, PC9; 10k pull-downs fitted), encoder 1 (PB4/PB5) and 2 (PD12/PD13), CHAIN_OK, 5V_EXP, EXP_3V3, 7 GND. **Every input** (UART RX, encoders, and the touch INT on the display header) goes through 74LVC125 Ioff buffers on MOD_3V3 (U2104, U2105), then 330R. Pull-ups go to EXP_3V3. Outputs have 330R. CHAIN_OK is a 1G125 copy of K_BUF, powered from EXP_3V3, with a 100k pull-down (low when unpowered). |
| **Bumpers** J2102/J2103 | NC switch to GND. 10k pull-up to MOD_3V3, 10k series, 100 nF (1.0 ms), BAT54S clamp to MOD_3V3/GND. **High = hit or broken wire.** PE2 / PB12. These are M4 inputs, not a stop. |
| **Display** J2105 (2×7 box) | SPI3 (SCK PC10, MOSI PB2, CS PA4 with a 10k pull-up), DC PE4, RST PE3, backlight PF6, touch on I²C2 (INT PF11 through the buffer, RST PG6), 5V_AUX, EXP_3V3. 100R series on every output. |
| **Relay board** J2106 (Micro-Fit 6) | 5V_AUX, EXP_3V3, GND, I²C2 (PB10/PB11, 4.7k to MOD_3V3), RELAY_EN (PG14, 330R, 100k pull-down = off at reset). |
| **Pulls** | M_CHG 100k to MOD_3V3 (open reads "charger in"); M_KBUF 100k to GND (open means break); PA15 and PB15 10k up (bootloader); PB9 CAN TX up; PA4 up; PWM 1–4 down; PG14 down. |
| **K1_ALLOW** | Now a 3-pad either/or. See the mode-A section. |
| **PCB** | Edge.Cuts is now **300 × 160 mm (x 50–350, y 50–210)**. H1503 sits at (340.75, 155.6), turned 180°. Holes land at (333.13, 159.41), (331.86, 83.21), (300.20, 107.30), (286.15, 83.20), (284.85, 158.10), within 0.1 mm of the study. Nothing else moved: J1501, H1501 and H1502 are still on the PCB, unconnected, until the layout pass. Script: `Scripts/pcb_nucleo.py` (KiCad's Python, headless). **Re-running `build_layout.py` would undo it.** |

**Idle:** unchanged at 41.5 µA typ and 52.7–69.2 µA hot from the pack (`design_calcs.py`). Everything new is on MOD_VIN, MOD_3V3 or EXP_3V3, which are off while parked.
**Load on F_MOD (1 A):** 0.51 A worst EST at a 20 V pack (Nucleo 450 mA at 7.67 V per UM2408; 5 V side 1.05 A EST: display 0.25, relay board 0.30, expansion 0.50 PTC hold; 85 % efficiency EST). 0.35 A at 29.2 V. OK on paper. Recheck once the display and relay board are chosen.

## Firmware's five hardware questions

1. **Motor-pin pull-downs and polarity.** PWM_L / PWM_R each have a 4.7k pull-down (R1804/R1805) on the shared node after the A/B links, on the bridge side. A floating or reset pin reads low. On the on-board drivers, low = zero duty = brake/stop; the PWM path isn't inverted. On the MDDS30, U1202/U1203 (1G240) invert, so low = UART idle-high at the driver: Firmware sets TXINV. The 4.7k is also the MDDS30 idle-high pull, since one resistor does both jobs. There's no extra pull at the Nucleo pin (330R R1504/R1505, then LNK_PWML_B / LNK_PWMR_B).
2. **K1.** Omron G5V-2 DC24: coil 1152 Ω, operate 7 ms, release 3 ms max (datasheet, without suppression). With the BAS416 flyback (D702), release is ~10–15 ms EST. **K_BUF follows the coil first.** K1_ON comes from the opto U715 (LED in series with the coil-sense path), then 1 nF / 100k (τ 0.1 ms) and a Schmitt: < 1 ms EST. The contact path K1_SENSE (100k / 22k / 10 nF, τ 0.18 ms) is the backup. K_BUF = K_SCH AND K1_ON AND ARMED_L. Firmware's 50 ms wait is ample.
3. **Bus bleed.** The bus falls in ~3 s through R730 (470 Ω, 5 W). The bleed starts up to 1.34 s after a trip (the brake-then-coast hold), so allow **~4.4 s** (README rule 12). Firmware's 5 s is fine.
4. **Heartbeat monitor.** Yes, it trips on a line stuck at either level. HEARTBEAT_SEL is AC-coupled (C601 10 nF, R603 100k) with a 100k pull-down (R609). Stuck high, stuck low or floating gives no edges, so U601 times out and K1 drops.
5. **PG14 relay enable versus the brakes.** The brakes are on this board (sheet 9, U901, BRAKE_RELEASE from U1601 P03) and engage on a trip whatever PG14 does. The relay board has no brake coils. PG14 has a 100k pull-down: off at reset.

## Mode A (Owner keeps it as unfitted links) — Firmware's five requirements

1. **One source per net, each through a 3-pad either/or 0 Ω:**

   | Net | Mode A (unfitted) | Mode B (fitted) |
   |---|---|---|
   | Heartbeat (HEARTBEAT_SEL) | R601 R_HB_A from ESP32 GPIO4 | R602 R_HB_B from H7 PD11 |
   | Motor TX front (PWM_L) | R1532 LNK_PWML_A from GPIO25 | R1533 LNK_PWML_B from PE8 |
   | Motor TX rear (PWM_R) | R1534 LNK_PWMR_A from GPIO33 | R1535 LNK_PWMR_B from PC6 |
   | Safety I²C SDA / SCL (U501, U1601) | R1536 / R1538 LNK_SDA_A / LNK_SCL_A from GPIO21/22 | R1537 / R1539 LNK_SDA_B / LNK_SCL_B from PB7/PB6 |
   | Safety-bus pull-ups | R1540 / R1542 to 3V3 | R1541 / R1543 to MOD_3V3 |
   | K1_ALLOW gate | R780 LNK_KALLOW_A from 3V3 | R781 LNK_KALLOW_B from PE0 (via R1568 330R) |

   The MDDS30 idle-high pull and the PWM pull-down are the same 4.7k, on the driver/bridge side of the links (item 1 above). U504 stays on the ESP32's SDA/SCL (GPIO21/22) in both modes, so each segment has one master. REMOTE_START is U501 P4, so it follows U501's owner on its own. Check rules: every pair above is an A/B pair sharing one pad (`LNK_*` rule), and only the build mode's links are fitted.
2. **K1_ALLOW.** It's a 3-pad either/or between the H7's line (B, R781) and a fixed "allow" (A, R780 3V3 → gate). With no link fitted, R779 100k holds "drop". **R780's old job is gone:** the DNP D-S bypass is now LNK_KALLOW_A. A bypass can't be fitted beside a working Q729, so the 3-pad pad is safer. In mode A, K1 drops only through the heartbeat and the chain watchdog. Mode A costs 33 µA on always-on 3V3 (~6 µA from the pack) while the link holds the gate. The K1_Q4 rule now forbids any bypass, and a mutation test (case 27) proves it.
3. **No back-powering.** K_BUF (PE6, PA8), PERIPH_OK (PD7), CHARGER_PRESENT (PD1), AT_LIMIT (PF10, PA5) and MODE (PD3) each go through 74LVC125 Ioff buffers powered from MOD_3V3 (U1502, U1505), then 330R. With the Nucleo off or unplugged, MOD_3V3 is 0 V, the outputs are high-Z and nothing reaches the H7. The new M_CHG pull-up goes to MOD_3V3, not 3V3. A check rule requires a buffer **output** on a MOD_3V3-powered buffer for every one of these (tightened today), and no socket contact may be pulled to any rail but MOD_3V3. **Known exception, unchanged:** M_MB / M_PACK (analog) are unbuffered: ≤ 0.25 mA into an unpowered H7 through 330R.
4. **Mode sensing.** ESP32 GPIO13 strap (LNK_ID_A 4.7k to GND = A, LNK_ID_B 4.7k to 3V3 = B); U1601 P04 ONB_N and P05 MDD_N; the H7 reads MODE on PD3 (CN9-10). Every mode link's note and the sheet-15 note say **"MODE LINK, CHANGE ONLY WITH POWER OFF"**, for the silkscreen at layout.
5. **ESP32 pins in mode A.** START = GPIO39 (START_SENSE), bus sense = GPIO35 (MOTOR_POWER_SENSE), pack sense = GPIO36 (PACK_SENSE), wheel sensors 1–3 = GPIO27/26/34. **GPIO14 = WS4 in mode A via LNK_E14_A (R1547)** — confirmed in the netlist.

   ESP32 pins whose role changes with the mode (from the netlist):

   | GPIO (module pin) | Mode A (unfitted links) | Mode B (fitted, V1 build) |
   |---|---|---|
   | 4 (26) | Heartbeat out, R601 R_HB_A → HEARTBEAT_SEL | SPI MISO in, R1546 LNK_E4_B ← H7_MISO (PE13) |
   | 14 (13) | Wheel sensor 4 in, R1547 LNK_E14_A ← WS4_E | SPI CS out, R1548 LNK_E14_B → CS_E (10k up, R1549) → PE11 |
   | 25 (10) | Front motor TX/PWM, R1532 LNK_PWML_A → PWM_L | SPI SCK out, R1544 LNK_E25_B → SCK_E → PE12 |
   | 33 (9) | Rear motor TX/PWM, R1534 LNK_PWMR_A → PWM_R | SPI MOSI out, R1545 LNK_E33_B → MOSI_E → PE14 |
   | 21 / 22 (33 / 36) | Master of both I²C segments (LNK_SDA_A / LNK_SCL_A fitted) | Master of the ESP32 segment only (U504, OLED) |
   | 13 (16) | Reads low (LNK_ID_A) | Reads high (LNK_ID_B) |

   No other ESP32 pin changes role: 39, 35, 36, 27, 26 and 34 are the same in both modes.

**Mode A complexity, in one line:** it's not complex. It's the same 12 unfitted links as before (R780 changed from a bypass to the K1_ALLOW 3-pad), plus one new fitted 0 Ω (R781 LNK_KALLOW_B). None of them sits at the Nucleo sockets: they live at the ESP32/H7 interface on sheet 15 and at Q729 on sheet 7.

## Checks (MainBoardNucleo exports, 2026-12-26)

- **Parts:** 967 (35 DNP), 561 nets, 19 sheets (24c8e89: 874, 35 DNP, 484 nets). Fitted part types 172 → 188.
- **`check_netlist.py`:** 0 problems; 1,235 structural checks (611 before; the per-contact back-feed rule accounts for most); 3,010 footprint pads (242 on the NC list); 50 audit rows (NUP2105L added), 221 parts, 920 pads.
- **New rules:** Nucleo power pins (MOD_3V3 on CN8-7 only, NUC_VIN on CN8-15 only, CN8-9 open, no other rail on a socket); the 9 grounds per UM2408; no socket contact pulled to any rail but MOD_3V3; expansion inputs need an Ioff buffer output on MOD_3V3; CAN VIO/STBY/TXD; bumper pulls; PWM 1–4 pull-downs; the K1_ALLOW 3-pad; every mode-shared line is an A/B pair.
- **`test_pin_rules.py`:** 32 of 32 as expected (7 new: CN8-9 on 5V_AUX, NUC_VIN moved, K1_ALLOW link as a bypass, encoder buffer bypassed, PWM pull-down removed, bumper pull-up on 3V3, CAN VIO on 5 V).
- **ERC:** 1 error, 0 warnings: the same intended U302 VOUT ↔ U303 V3 tie.
- **`safety_diagram.py`:** 0 problems (the K1_ALLOW box now reads "gate PE0 (M4) via LNK_KALLOW_B").
- **Exports:** `Exports/RobotBoardV1-MainBoardNucleo-2026-12-26-*` (ERC, PDF, netlist, safety-chain SVG, PNG of page 1).

## Open items (current, after fix 2)

1. **Socket positions are from UM2408 Fig. 5 via the placement study.** Confirm them against ST's MB1363 CAD (or the schematic pack already in `Datasheets/`) before layout.
2. **Mounting holes:** per the study's check, only (333.1, 159.4) and (300.1, 107.3) are clear for standoffs; the hole by CN7 clashes.
3. **Morpho holes:** the stock footprint drills 148 unused holes; swap in a holes-only copy at layout (Owner/lead call).
4. **LCSC codes still to find:** MCP2562FD-E/SN, NUP2105L, the 0.5 A PTCs (TO SIZE), the 2×13 and 2×7 box headers. R1212 (from the H7Main fixes) is still open too. Fix 2: every fitted "unknown" code must be on `design.LCSC_TO_FIND` (a check).
5. **Expansion header ESD:** fix pass: rail-less TVS footprints on every off-board signal line, DNP until a part is picked (TO PICK). Fix 2: pick a 5 V-class part (VRWM ≥ 5 V), ≲ 5 pF.
6. **I²C4 / I²C2 off-board:** pull-ups only, no buffer (no TCA4307, per the lead). Accepted: ~0.35 mA per line into an unpowered MOD_3V3 from an externally powered device. Rule for module makers: power from the header pins only.
7. **PWM 1/2 are not under the K_BUF break** (PF7 TIM17 needs BKE = 1 by Firmware; PA3 TIM5 has no break). Anything they drive that can move takes its power from the switched motor bus (Firmware, sheet-21 note).
8. **F_MOD 1 A:** 0.70 A worst EST at a 16 V pack (fix pass). Fix 2 (re-check N5): with every 5 V PTC at its hold it's ~0.87 A at 16 V, and F_MOD's 1 A hold derates hot. Recheck with the real display and relay-board loads.
9. **NUC_VIN buck inductor:** fix pass: 22 µH (SRN6045TA-220M, Isat 3.3 A), 0.64 A p-p at 29.4 V in. LCSC code TO FIND.
10. **JP2 on 3–4** and "change only with power off" go on the silkscreen at layout.
11. **Bench: back-feed with the Nucleo unplugged or unpowered and MOD_VIN on** (fix 2, re-check N4). Check MOD_3V3 stays near 0 V (MCP2562FD VDD up, VIO down). Modules powered from our EXP_3V3 can pull Nucleo pins up through our parts: I²C2/I²C4 through the 4.7k pull-ups, display CS/RST through 100R (PA4 is not FT). About 0.3 mA per line, accepted; measure it. The `check_netlist` "no part between EXP_3V3 and MOD_3V3" rule sees single parts only, so it doesn't cover these two-part paths.
