# Robot main board V1: DRAFT schematic (Draft3, 2026-12-22)

**DRAFT, not for fab.** Before this board drives anything:
- The pins are Firmware's proposal and still need the Owner's yes.
- GPIO23 for the brakes is UNCONFIRMED.
- No driving on V1 until Firmware's "loss of motor power = B" handling is built and reviewed.

**Spec:** `DesignSpec-V1-Draft.md` at commit d0dbb7d, including "Draft 3 changes" items 1–12 (and "Draft 2 changes" 1–17, 6a–6f).

**Checker's reviews:** `Reviews/2026-12-22-Draft1-CheckerReview.md` and `Reviews/2026-12-22-Draft2-CheckerReview.md`.

## What's here

| File | What it is |
|---|---|
| `Scripts/design.py` | **Source of truth.** For every part: ref, symbol, value, footprint, LCSC number (or "unknown"), DNP flag, role, note and pin-to-net map. The sheet notes live here too. |
| `Scripts/build_schematic.py` | Generates the KiCad files below from `design.py`. |
| `Scripts/check_netlist.py` | Compares an exported netlist with `design.py`, pin by pin. |
| `Scripts/safety_diagram.py` | One-page functional diagram of the safety chain. It looks up designators from `design.py` by role. **Draft3:** every wire names its net and the parts it joins; the script checks each against the exported netlist and fails (no SVG written) if one doesn't exist. |
| `Scripts/draft3_calcs.py` | The worst-case numbers in this README (timing, sense thresholds, comparator, leakage), with every assumption listed at the top. |
| `Scripts/sexpr.py`, `Scripts/libquery.py` | S-expression reader/writer, and a library pin lister: `python3 Scripts/libquery.py <Lib>:<Symbol>`. |
| `RobotBoardV1.kicad_pro`, `RobotBoardV1.kicad_sch` | The project and the root sheet (notes plus 14 sheet symbols). |
| `PowerInput … MotorStage.kicad_sch` | One sheet per block. |
| `RobotBoardV1.kicad_sym`, `sym-lib-table` | Project symbols LMR36520ADDAR and TCA4307. **Both are PINOUT TO VERIFY.** |
| `Exports/RobotBoardV1-Draft3-2026-12-22-*` | Draft3 exports: ERC report, PDF, netlist, safety-chain diagram (`-SafetyChain.svg`), PNGs of page 1 and sheet 7. |
| `Exports/RobotBoardV1-Draft2-2026-12-22-*` | Draft2 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft1-2026-12-22-*` | Draft1 exports, kept unchanged. |

Draft3 has 415 parts (68 DNP), 236 nets and 14 sheets.

**Drawing method.** Every pin is a labelled stub: the sheets show connectivity, not a drawn circuit.
- **Safety chain as a circuit:** read `Exports/RobotBoardV1-Draft3-2026-12-22-SafetyChain.svg`. It uses the schematic's designators.
- **DNP parts** carry `dnp yes`, and " (DNP)" in their Value.
- **Draft1 and Draft2 designators are kept** on every surviving part. New parts continue each sheet's numbering.
- **One designator changed job in Draft3:** R742 was the comparator's hysteresis resistor; it is now R_CK_MID, the middle of the CHAIN_K divider (see "Draft3 vs Draft2", item 1).
- **Removed parts leave gaps:** D711, D712, R728, R729, R506, R507 and J501.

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
python3 Scripts/draft3_calcs.py                          # the README's worst-case numbers
qlmanage -t -s 2400 -o Exports $B-schematic.pdf         # PNG of page 1
```

- The revision label is `REV` in `build_schematic.py`.
- Output is deterministic: a re-run gives byte-identical files.

## ERC (Draft3)

**3 errors, 0 warnings.** These are the same three intentional ties as in Draft1 and Draft2.

**Netlist check:** 415 parts, 236 nets, 0 mismatches.

**Diagram check:** `safety_diagram.py` checked 48 wires (90 part-on-net links) and 95 designators against the Draft3 netlist: 0 problems. I also confirmed it fails as intended: with one wire's part or net name deliberately wrong, it printed both errors, exited 1 and wrote no SVG.

| Count | Type | Where | Why it's intended |
|---|---|---|---|
| 1 | pin_to_pin (power out ↔ power out) | U302 AP2112 VOUT ↔ U303 CH340C V3 | Running the CH340C at 3.3 V means V3 tied to VCC. KiCad's symbol types V3 as an output. |
| 2 | pin_to_pin (power out ↔ power out) | U1302 STM32 VCAP pins 68/103/140 | The three pins share one set of VCAP capacitors. The block is DNP. |

**Fixed during Draft2:** two new power_pin_not_driven errors, both cleared with PWR_FLAGs:
- SW_PRE, which feeds the LM74700's ANODE through the Q_SW24 P-FET;
- TRK_5V, which feeds the tracker buffers' LDO.

**What ERC can't catch:** topology errors on a labelled-stub drawing (the checker said the same). Review the chain with the SVG.

## Draft3 vs Draft2

All designators below are Draft3's. Numbers come from `Scripts/draft3_calcs.py`; every input there is an estimate, TO VERIFY.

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
| K1_COIL_SENSE → P7 (opto U709, item 12) | must sink ≥ 30 µA (100 k to read < 0.4 V) | ≥ 140 µA at 10 % CTR (×4.6) | ≥ 179 µA (×5.9) | ≥ 272 µA (×9.0) |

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

Every figure here is TO VERIFY against datasheets. These inputs are my estimates; I read no datasheets for them:
- '123 K factor: 0.9–1.1;
- 74LVC1G17/2G17 VT+: 1.3–2.0 V at 3.3 V;
- X7R: −25 % / +10 % (tolerance, temperature and DC bias together);
- resistors: 1 % at 100 ppm/K;
- C0G: ±5 %;
- 3V3: 3.2–3.4 V.

`Scripts/draft3_calcs.py` prints every figure below from these inputs.

**Leakage into each timing RC** (new in Draft3) is modelled two ways:
- **"real":** ±0.1 µA, what parts actually do;
- **"datasheet max":** every maximum at once. That is +5.2 µA charging (LVC input ±5 µA, BAS416 ~0.1 µA hot, estimate) or −5.1 µA discharging (LVC −5 µA, FET IDSS ~0.1 µA hot).

**6e. SW_24V turn-on, and Start → SW_24V** (min / typ / max). The SW RC starts only once PRE_DONE is set, i.e. when PRE_WIN has run and ended.

| Stage | Parts | real leakage | datasheet-max leakage |
|---|---|---|---|
| Start → CHAIN_K | debounce R703/C701 into U701, plus K1 operate (3–10 ms, est) | 0.01 / 0.02 / 0.03 s | same |
| PRE_WIN | U706, R736 499 k, 3 × 1 µF C0G | 1.26 / 1.50 / 1.75 s | same (no RC node) |
| Contactor delay | R717 100 k, C706 4.7 µF X7R, U703B | 0.17 / 0.33 / 0.52 s | 0.14 / 0.33 / 0.72 s |
| Contactor closed (+50 ms pull-in) before PRE_WIN ends, by at least | | **0.69 s** (≥ 0.2 s asked) | **0.49 s** |
| SW delay after PRE_WIN | R738 100 k, C712 4.7 µF X7R, U704 | 0.17 / 0.33 / 0.52 s | 0.14 / 0.33 / 0.72 s |
| **CHAIN_K → SW_24V** | | **1.43 / 1.82 / 2.27 s** | **1.40 / 1.82 / 2.48 s** |
| **Start → SW_24V** | | **1.44 / 1.85 / 2.31 s** | **1.41 / 1.85 / 2.51 s** |

- **Minimum > 1.2 s** at worst case, with 0.2 s to spare. Most of it is PRE_WIN's C0G-timed minimum, which doesn't depend on leakage or Schmitt thresholds.
- **Firmware's ~2.5 s:** met with real leakage (2.31 s max). It's just reached (2.51 s) only if every datasheet maximum happens at once.
- **U706 dead or stuck:** PRE_DONE never sets, so SW_24V never comes on. See "Draft3 vs Draft2", item 4.
- **Full reset on every CHAIN_K drop:**
  - K_BUF falls, so U706's CLR ends PRE_WIN and U710's CLR clears PRE_DONE at once;
  - D718 + R754 dump C712 into PRE_DONE (~2 ms) and D716 + R753 dump C706 into K_BUF;
  - on the next arm, Q718 holds C712 at exactly 0 V for the whole new PRE_WIN, and SW_RC can't charge until the new PRE_WIN has ended.
- **Firmware:** keep the 1.5 s self-test deadline until a board is measured; SW_24V can come on from 1.41 s after Start.

**6c. SW_24V turn-off after CHAIN_K drops: about 1–3 ms (estimate),** under the 10 ms target, whatever MOTOR_BUS is doing. (Unchanged mechanism.)

1. CHAIN_K collapses in microseconds: the contactor coil's freewheel through D715 pulls it to about −0.5 V.
2. SW_ON_K follows within a few µs and turns Q711 off. SW_EN drops via K_BUF → PRE_DONE at the same time.
3. R724 (100 k) pulls Q710's gate to its source. For an SQD50P06-class part (~4–5 nF input capacitance) that is about 0.5 ms per time constant, so 1–3 ms to get below threshold.

**Correction to Draft2's 6c:** Draft2 said "the comparator only gates turn-on". That was wrong: MB_SEL fed SW_EN all the time, so a ~2.6 V sag dropped SW_24V. **In Draft3, while armed, the comparator logic drops SW_24V only if MOTOR_BUS falls below 60.5 % of CHAIN_K** (the contactor really dropping out), not on ordinary sag. Once dropped, SW_24V comes back only when the bus is again within ~0.5 V of CHAIN_K. That has no delay, because SW_DLY is still high. The brakes then release with the bus already up.

**Brake gate timing (Draft3 level shift):** on in ~µs. Off in ~0.3 ms after BRAKE_GATE falls: R913 plus the four 100 k gate pull-downs discharge ~4 nF of gate. The coil release time dominates.

**6d. Watchdog timeout** (U601; R605–R607 1 %; C602 1 µF C0G ±5 %).

| Jumper | Nominal | Spread, −20 to +70 °C | Range |
|---|---|---|---|
| open (fail-safe) | 500 ms | R ±1.5 %, C ±5 %, K ±10 %: ±16.5 % | 420–580 ms |
| 1-2 (default) | 250 ms | same | 210–290 ms |
| 2-3 | 150 ms | same | 125–175 ms |

**6f. Heartbeat coupling.**
- **Coupling cap:** C601 is now 10 nF. With R603 (100 k), τ = 1 ms against Firmware's 10 ms toggle, so every rising edge reaches the full 3.3 V.
- **Undershoot:** R604 (1 k) into B limits the falling-edge current to ≤ ~2.6 mA, decaying in ~10 µs. The LVC family's input clamp rating is −50 mA (IIK). That figure is from memory: check it.
- **Schmitt trigger on B: NOT CONFIRMED.** No datasheet could be read here (no downloads allowed). I recall that TI's SN74LVC1G123 lists Schmitt-trigger circuitry on the A, B and CLR inputs, but this is from memory. A researcher should confirm it from the datasheet before layout.

**6b / Draft3 item 12. P7 opto (U709).**
- **R751 is now 10 k 1 % (1206).** At a 16 V pack the coil sees ~15.5 V, so the LED gets (15.5 − 1.4 V)/10.1 k ≈ 1.4 mA.
- **Current P7 needs:** the transistor must sink at least 30 µA (100 k to 3.4 V, read below 0.4 V).
- **Margin:** with CTR derated to 10 % worst case (low LED current, temperature, ageing), the opto sinks ≥ 140 µA at 16 V (×4.6), ≥ 179 µA at 20 V and ≥ 272 µA at 29.4 V.
  - The 50 % minimum CTR at 5 mA comes from KiCad's library description; the 10 % derating is my estimate.
- **Dissipation:** R751 takes 80 mW at 29.4 V; the LED current is 2.7 mA.
- **Reverse voltage:** the LED sees only the 1N4148W's −0.7 V in reverse. If K1's flyback ever gets a zener or TVS, add a diode across the LED.

## Deviations from the spec, and builder additions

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

## Open items

| # | Item | Kind |
|---|---|---|
| 1 | **LMR36520ADDAR pinout** (U201, U1101, U1301). The project symbol is copied from the LMR36510ADDA. Also check the EN wake threshold against TRK_EN's ~0.3 V. | Unverified pinout |
| 2 | **TCA4307 pinout and unpowered state** (U503, U502). | Unverified pinout |
| 3 | **K1 (G5V-2) NC/NO pin roles.** | Unverified pinout |
| 4 | **LTV-817S pin roles** (1 A, 2 K, 3 E, 4 C) and its CTR at ~1.4 mA (10 % worst case assumed). | Unverified pinout |
| 5 | **Gate roles read from KiCad graphics:**<br>- 74LVC1G3208 (U901): pins 1 and 3 OR, pin 6 AND;<br>- 74LVC1G0832 (U712, new): pins 1 and 3 AND, pin 6 OR.<br>Check TI's function tables. | Unverified pinout |
| 6 | **LM74700 (U708):**<br>- CATHODE negative abs max: D723 is fitted until it's known;<br>- VCAP to ANODE (from memory) and its value;<br>- EN tied to ANODE. | Unverified |
| 7 | **SN74LVC1G123 inputs:** Schmitt action on B (6f), the LVC IIK rating, and whether CLR tied to B triggers U706 on K_BUF's rise. | Unverified |
| 8 | **J_CHG_INH pinout** (meter it) and **XT60 polarity**. | Unverified pinout |
| 9 | **Tracker:**<br>- PWRKEY level;<br>- EN driven from 3.3 V logic;<br>- **UART level (1.8 / 2.8 / 3.3 V): open until the module is picked.** The buffers' supply (U1102, TRK_3V3) sets it. | Unverified interface |
| 10 | **Timing constants:**<br>- '123 K factor and Rext range (U601, U701, U706);<br>- LVC Schmitt VT+;<br>- LVC input leakage;<br>- BAS416 hot leakage;<br>- contactor pull-in time;<br>- K1 operate time. | Values to verify |
| 11 | **FETs to confirm:**<br>- candidates Q706/Q707 DMN10H220L and Q901–Q904 BUK9M120-100EX: check SOA for the coil flyback, and thermals at the real coil current;<br>- the small N-FETs marked "Rds(on) spec'd at Vgs 2.5 V (TBD)" (60 V; these exist);<br>- P-FETs Q101, Q710 and Q708;<br>- Q713. | Values to choose |
| 12 | **Other values:**<br>- F702, the PTC (TO SIZE);<br>- C602 and C710/C719/C720: is 1 µF C0G available in 1206? 1210 is the fallback;<br>- C706/C712: 4.7 µF X7R 25 V 1206 loss under DC bias;<br>- STM32 crystal caps. | Values to choose |
| 13 | **Contactor-path voltage drop at stall current:** measure breaker + e-stop + contactor + cable on the first robot, and confirm the 60.5 % hold threshold clears it. | Measure |
| 14 | **MDDS30 bus capacitance and idle draw.** They set the bleed and decay times (~3 s) and the precharge: at ~10 mF, 47 Ω gives τ ≈ 0.5 s, and then 47 Ω or the window must change. | Measure |
| 15 | **R723 and F703:**<br>- R723's pulse rating for 16 W × 1.75 s (28 J);<br>- F703's trip temperature, DC rating and mounting against R723. | Values to verify |
| 16 | **DNP EN-pulse link (R709/Q705)** conflicts with the watchdog. **J_CONTACTOR2.** | Owner's call |
| 17 | **J_POWERSTAGE:** 13 signals on 10 pins (it's a placeholder). | Simplification |
| 18 | **Footprints:**<br>- HY2.0 (vertical footprint vs right-angle part);<br>- Keystone fuse holder;<br>- HYG025 on TDSON-8-1 (Q1001, Q719);<br>- F703's axial footprint. | Footprint |
| 19 | **Parts with LCSC "unknown"** need a stock check. C1858395 is the wrong LMR36520. | Sourcing |
| 20 | **Bulk-cap leakage** (C101, C209) and **hot FET leakage**, against the idle budget. | Idle budget |
| 21 | **Firmware notes:**<br>- disable the GPIO27 and GPIO13 pull-ups before sleep;<br>- GPIO3 now has an external 100 k pull-up (R310);<br>- keep GPIO25/33 hi-Z or high in sleep;<br>- toggle HEARTBEAT from the CPU;<br>- P7 LOW = coil on;<br>- P6 on while P7 is off = SW_24V stuck on;<br>- P2 on while P7 is off = welded pole B;<br>- P6 off while P2 and P7 are on, beyond ~2.5 s = no SW_24V. That is either U706/PRE_DONE dead (then precharge was skipped too: GPIO35 shows a step) or the contactor dropped out;<br>- SW_24V can come on from 1.41 s after Start. | Firmware |
| 22 | **Zener leakage at 3.3 V:** D720 (BZT52C5V1) must leak ≤ ~3.4 µA hot for R714 = 220 k. I couldn't find a part that specifies IR at 3.3 V. Fallback: R714 = 100 k. | Values to verify |
| 23 | **K1 (G5V-2) and the LEV100 contactor at a ~16 V sag:** confirm from their datasheets that both stay pulled in (hold / must-release voltage) with ~16 V on their coils. Note: G5V-2's must-operate voltage (~75 % of 24 V, from memory) means Start may not pull K1 in below ~18 V. | Values to verify |
| 24 | **TLV7031 offset** (U707, U711): 1 mV of offset moves the ON threshold by 16 mV at the bus. The ON margin is ~0.5 V ± 0.1 V from resistors. | Values to verify |
| 25 | **D723 vs the pump:** D723 shares the pump's freewheel current with D1002 when Q710 opens. Size it once the pump is known. | Values to choose |

## Idle-current audit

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
| R714, **220 k** ESTOP pull-up (Draft3; on 3V3) | **15 µA** on 3V3 if the e-stop's 2nd contact sits closed (normal parked state); 0 if open | Ohm's law |
| D802 (5.6 V) and D720 (5.1 V) zeners at ≤ 3.3 V | < 0.1 µA each typical (D720 bypassed while the contact is closed) | est |
| ESP32 in deep sleep | ~10 µA on 3V3 | est |
| TPS2116 and TPS22917 (off) | ~2 µA on 3V3 | est |
| TCA9534 standby | ~1 µA on 3V3 | est |
| LVC logic: U601, U701, U702, U703, U704, U705, U706, U710, U712, U801, U502, U901, U902, U305 | ~0.1 µA each typical, ~1.4 µA in total, on 3V3 | est (datasheet max up to ~10 µA each) |
| TLV7031 comparators U707, U711 | 0.6 µA on 3V3 | DS (KiCad library description) |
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
- R755 (PRE_WIN_N pull-up): Q720 is off.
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
| Typical, 25 °C | **≈ 40 µA** | 26 buck + 2.6 R101 + 2 C101 + 1 tracker buck + 1 TVS/FETs + ~6.5 for the 3V3 loads (~34 µA on 3V3, via the buck) |
| Hot (~60 °C) | **≈ 47–57 µA** | adds the hot FET leakage |
| At datasheet maximums | **over 60 µA** | the cap leakage alone exceeds the target |

The target is under 60 µA.

**Recommendation:** measure on the first board, or replace C209 with an MLCC bank and choose a low-leakage C101.

**Powered-down loads:** no pull or divider draws current into a powered-down load while parked. The ones that face unpowered parts:
- the MDDS select pull-ups, into Ioff buffers;
- the CH340C and tracker lines, which are now buffered.
