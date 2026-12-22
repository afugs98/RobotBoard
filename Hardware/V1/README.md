# Robot main board V1: DRAFT schematic (Draft2, 2026-12-22)

**DRAFT, not for fab.** Before this board drives anything:
- The pins are Firmware's proposal and still need the Owner's yes.
- GPIO23 for the brakes is UNCONFIRMED.
- No driving on V1 until Firmware's "loss of motor power = B" handling is built and reviewed.

**Spec:** `DesignSpec-V1-Draft.md` at commit b4a0284, including "Draft 2 changes" items 1–17 and 6a–6f.

**Checker's review of Draft1:** `Reviews/2026-12-22-Draft1-CheckerReview.md`.

## What's here

| File | What it is |
|---|---|
| `Scripts/design.py` | **Source of truth.** For every part: ref, symbol, value, footprint, LCSC number (or "unknown"), DNP flag, role, note and pin-to-net map. The sheet notes live here too. |
| `Scripts/build_schematic.py` | Generates the KiCad files below from `design.py`. |
| `Scripts/check_netlist.py` | Compares an exported netlist with `design.py`, pin by pin. |
| `Scripts/safety_diagram.py` | One-page functional diagram of the safety chain. It looks up designators from `design.py` by role. |
| `Scripts/sexpr.py`, `Scripts/libquery.py` | S-expression reader/writer, and a library pin lister: `python3 Scripts/libquery.py <Lib>:<Symbol>`. |
| `RobotBoardV1.kicad_pro`, `RobotBoardV1.kicad_sch` | The project and the root sheet (notes plus 14 sheet symbols). |
| `PowerInput … MotorStage.kicad_sch` | One sheet per block. |
| `RobotBoardV1.kicad_sym`, `sym-lib-table` | Project symbols LMR36520ADDAR and TCA4307. **Both are PINOUT TO VERIFY.** |
| `Exports/RobotBoardV1-Draft2-2026-12-22-*` | Draft2 exports: ERC report, PDF, netlist, safety-chain diagram (`-SafetyChain.svg`), PNGs of page 1 and sheet 7. |
| `Exports/RobotBoardV1-Draft1-2026-12-22-*` | Draft1 exports, kept unchanged. |

Draft2 has 386 parts (68 DNP), 221 nets and 14 sheets.

**Drawing method.** Every pin is a labelled stub: the sheets show connectivity, not a drawn circuit.
- **Safety chain as a circuit:** read `Exports/RobotBoardV1-Draft2-2026-12-22-SafetyChain.svg`. It uses the schematic's designators.
- **DNP parts** carry `dnp yes`, and " (DNP)" in their Value.
- **Draft1 designators are kept** on every surviving part. New parts continue each sheet's numbering.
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
python3 Scripts/safety_diagram.py $B-SafetyChain.svg
qlmanage -t -s 2400 -o Exports $B-schematic.pdf         # PNG of page 1
```

- The revision label is `REV` in `build_schematic.py`.
- Output is deterministic: a re-run gives byte-identical files.

## ERC (Draft2)

**3 errors, 0 warnings.** These are the same three intentional ties as in Draft1.

**Netlist check:** 386 parts, 221 nets, 0 mismatches.

| Count | Type | Where | Why it's intended |
|---|---|---|---|
| 1 | pin_to_pin (power out ↔ power out) | U302 AP2112 VOUT ↔ U303 CH340C V3 | Running the CH340C at 3.3 V means V3 tied to VCC. KiCad's symbol types V3 as an output. |
| 2 | pin_to_pin (power out ↔ power out) | U1302 STM32 VCAP pins 68/103/140 | The three pins share one set of VCAP capacitors. The block is DNP. |

**Fixed during Draft2:** two new power_pin_not_driven errors, both cleared with PWR_FLAGs:
- SW_PRE, which feeds the LM74700's ANODE through the Q_SW24 P-FET;
- TRK_5V, which feeds the tracker buffers' LDO.

**What ERC can't catch:** topology errors on a labelled-stub drawing (the checker said the same). Review the chain with the SVG.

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
- C0G: ±5 %.

**6e. SW_24V turn-on delay from CHAIN_K rising.** The delay is PRE_WIN plus the SW RC, and the SW RC starts only when PRE_WIN ends.

| | PRE_WIN (U706, 499 k × 2.2 µF X7R) | SW RC (R738 470 k × C712 3.3 µF X7R, to VT+) | Total |
|---|---|---|---|
| min | 0.73 s | 0.58 s | **1.3 s** (> 1.2 s target) |
| typ | 1.10 s | 1.07 s | **2.2 s** |
| max | 1.34 s | 1.59 s | **2.9 s** |

- **The margin is thin.** It rests on estimated K and VT+. If the datasheets are worse, raise C712 to 4.7 µF.
- **Not included:** LVC input leakage (nA typical).
- **Firmware:** keep the 1.5 s deadline until a board is measured.
- **Full reset on every CHAIN_K drop (spec 091727c):**
  - When K_BUF falls, U706's CLR ends PRE_WIN at once, and D718 dumps C712 into K_BUF (to ~0.1–0.3 V).
  - On the next arm, PRE_WIN fires again from K_BUF's rising edge, and Q718 holds C712 at 0 V for the whole window.
  - So every re-arm, including one after an e-stop is released, waits the full delay.
  - The watchdog '123 (U601) retriggers on rising HEARTBEAT edges only: B input, A tied to GND.

**Contactor delay** (R717 470 k × C706 1.5 µF X7R, into U703B): min 0.26 s, typ 0.49 s, max 0.72 s.
- At its slowest, the contactor still closes at least 0.5 s before the earliest SW_24V enable.

**6c. SW_24V turn-off after CHAIN_K drops: about 1–3 ms (estimate),** under the 10 ms target, whatever MOTOR_BUS is doing. The comparator only gates turn-on.

1. CHAIN_K collapses in microseconds: the contactor coil's freewheel through D715 pulls it to about −0.5 V.
2. SW_ON_K follows within a few µs and turns Q711 off. SW_EN drops via K_BUF at the same time.
3. R724 (100 k) pulls Q710's gate to its source. For an SQD50P06-class part (~4–5 nF input capacitance) that is about 0.5 ms per time constant, so 1–3 ms to get below threshold.

If a faster figure is needed, R724 can drop to 47 k.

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

**6b. P7 opto (U709).**
- **LED current:** at a 20 V pack the coil sees ~19.5 V, so the LED gets (19.5 − 1.2 V)/15 k ≈ 1.2 mA.
- **Current P7 needs:** the transistor must sink at least 29 µA (100 k to 3.3 V, read below 0.4 V).
- **Margin:** with CTR derated to 10 % (low LED current, ageing), the opto sinks at least 120 µA: 4× margin.
  - The 50 % minimum CTR at 5 mA comes from KiCad's library description.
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
   - Thresholds track CHAIN_K:

     | CHAIN_K | ON when MOTOR_BUS is above | OFF when MOTOR_BUS is below |
     |---|---|---|
     | 22 V | CHAIN_K − 0.50 V | CHAIN_K − ~2.5 V |
     | 25 V | CHAIN_K − 0.57 V | CHAIN_K − ~2.6 V |
     | 29.4 V | CHAIN_K − 0.67 V | CHAIN_K − ~2.7 V |

3. **A second precharge diode (D717).**
   - Item 2's argument, "precharge drops at least a diode plus 47 Ω × load", fails when the drives draw almost nothing: one diode at µA drops only ~0.4–0.5 V.
   - With two, precharge alone stays at least ~1.0–1.4 V below the pack.

4. **Hysteresis while driving.**
   - The contactor, cable and fuse drop at 80–160 A could approach 1 V.
   - The ~2 V hysteresis keeps SW_24V on unless that drop exceeds ~2.5 V. **Measure the drop at full current.**
   - The DNP aux-contact option avoids this question entirely.

5. **U305, a buffer from the CH340C's TXD to U0RXD**, goes beyond item 11's TX-only ask.

6. **K_BUF.** All timing RCs charge from a Schmitt-squared copy of CHAIN_K, so the delays don't depend on pack voltage.

## Open items

| # | Item | Kind |
|---|---|---|
| 1 | **LMR36520ADDAR pinout** (U201, U1101, U1301). The project symbol is copied from the LMR36510ADDA. Also check the EN wake threshold against TRK_EN's ~0.3 V. | Unverified pinout |
| 2 | **TCA4307 pinout and unpowered state** (U503, U502). | Unverified pinout |
| 3 | **K1 (G5V-2) NC/NO pin roles.** | Unverified pinout |
| 4 | **LTV-817S pin roles** (1 A, 2 K, 3 E, 4 C) and its CTR at ~1 mA. | Unverified pinout |
| 5 | **74LVC1G3208 input roles.** Pins 1 and 3 OR, pin 6 AND, read from the KiCad symbol's graphics. Check TI's function table. | Unverified pinout |
| 6 | **LM74700:** VCAP capacitor placement and value; EN tied to ANODE. | Unverified |
| 7 | **SN74LVC1G123 inputs:** Schmitt action on B (6f) and the LVC IIK rating. | Unverified |
| 8 | **J_CHG_INH pinout** (meter it) and **XT60 polarity**. | Unverified pinout |
| 9 | **Tracker:** PWRKEY level; TX levels ≤ 3.3 V; EN driven from 3.3 V logic. | Unverified interface |
| 10 | **Timing constants:**<br>- '123 K factor and Rext range (U601, U701, U706);<br>- LVC Schmitt VT+;<br>- contactor pull-in time. | Values to verify |
| 11 | **FETs to choose:**<br>- all N-FETs marked "Rds(on) spec'd at Vgs 2.5 V (TBD)";<br>- Q706 and Q707: 100 V, logic-level;<br>- Q901–Q904: 100 V, logic-level, ≥ 2 A. 100 V parts rated at 2.5 V are rare; the fallback is driving these gates from GATE_12V through a level shift;<br>- P-FETs Q101, Q710 and Q708;<br>- Q713. | Values to choose |
| 12 | **Other values:**<br>- F702, the PTC (TO SIZE);<br>- C602: is 1 µF C0G available in 1206?<br>- C712: 3.3 µF X7R 0805 loss under DC bias;<br>- STM32 crystal caps. | Values to choose |
| 13 | **Contactor-path voltage drop** at full motor current, against the comparator's ~2.5 V off threshold. | Measure |
| 14 | **MDDS30 bus capacitance and idle draw.** They set the bleed and decay times (~3 s). | Measure |
| 15 | **R723 (precharge resistor):** each arm attempt with a dead contactor puts up to ~18 J into it. A thermal fuse is optional. | Design concern |
| 16 | **DNP EN-pulse link (R709/Q705)** conflicts with the watchdog. **J_CONTACTOR2.** | Owner's call |
| 17 | **J_POWERSTAGE:** 13 signals on 10 pins (it's a placeholder). | Simplification |
| 18 | **Footprints:**<br>- HY2.0 (vertical footprint vs right-angle part);<br>- Keystone fuse holder;<br>- HYG025 on TDSON-8-1 (Q1001, Q719). | Footprint |
| 19 | **Parts with LCSC "unknown"** need a stock check. C1858395 is the wrong LMR36520. | Sourcing |
| 20 | **Bulk-cap leakage** (C101, C209) and **hot FET leakage**, against the idle budget. | Idle budget |
| 21 | **Firmware notes:**<br>- disable the GPIO27 and GPIO13 pull-ups before sleep;<br>- keep GPIO25/33 hi-Z or high in sleep;<br>- toggle HEARTBEAT from the CPU;<br>- P7 LOW = coil on;<br>- P6 on while P7 is off = SW_24V stuck on;<br>- P2 on while P7 is off = welded pole B. | Firmware |

## Idle-current audit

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
| R802 (100 k) + R708 (**10 M**) on CHG_INH_N | **0.33 µA** on 3V3 (Draft1: 3.0 µA) | Ohm's law |
| R714, **1 M** ESTOP pull-up (now on 3V3) | 3.3 µA on 3V3 if the e-stop's 2nd contact sits closed; 0 if open | Ohm's law |
| D802 and D720, 5.6 V zeners at ≤ 3.3 V | < 0.1 µA each | est |
| ESP32 in deep sleep | ~10 µA on 3V3 | est |
| TPS2116 and TPS22917 (off) | ~2 µA on 3V3 | est |
| TCA9534 standby | ~1 µA on 3V3 | est |
| LVC logic: U601, U701, U702, U703, U704, U705, U706, U801, U502, U901, U305 | ~0.1 µA each typical, ~1 µA in total, on 3V3 | est (datasheet max up to ~10 µA each) |
| TLV7031 comparator | 0.3 µA on 3V3 | DS (KiCad library description) |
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
- I²C pull-ups: the bus idles high.
- TCA pull-downs: they hold inputs that are already low.
- '123 Rext resistors: the timing node sits at VCC.
- Tracker-side LDO and buffers: their rail is off.
- SW24 and K1_SENSE dividers: their rails are dead.
- MDDS select pull-ups R1205 and R1206: zero as long as GPIO25/33 are hi-Z or high. They face unpowered Ioff buffers (≤ ±10 µA max each, DS class).

**Totals, from the pack:**

| Case | Total | Breakdown |
|---|---|---|
| Typical, 25 °C | **≈ 37 µA** | 26 buck + 2.6 R101 + 2 C101 + 1 tracker buck + 1 TVS/FETs + ~4 for the 3V3 loads (via the buck) |
| Hot (~60 °C) | **≈ 45–55 µA** | adds the hot FET leakage |
| At datasheet maximums | **over 60 µA** | the cap leakage alone exceeds the target |

The target is under 60 µA.

**Recommendation:** measure on the first board, or replace C209 with an MLCC bank and choose a low-leakage C101.

**Powered-down loads:** no pull or divider draws current into a powered-down load while parked. The ones that face unpowered parts:
- the MDDS select pull-ups, into Ioff buffers;
- the CH340C and tracker lines, which are now buffered.
