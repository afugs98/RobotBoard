# Robot main board V1: DRAFT schematic (Draft1, 2026-12-22)

**DRAFT, not for fab.** Pins are Firmware's proposal and still need the Owner's yes. GPIO23 for the brakes is UNCONFIRMED. No driving on V1 until Firmware's "loss of motor power = B" handling is built and reviewed.

Spec: `DesignSpec-V1-Draft.md` at commit 2e92382.

## What's here

| File | What it is |
|---|---|
| `Scripts/design.py` | **Source of truth.** Every part: ref, symbol, value, footprint, LCSC (or "unknown"), DNP, role, note, and its pin-to-net map. The sheet notes live here too. |
| `Scripts/build_schematic.py` | Generates everything below from `design.py`. |
| `Scripts/check_netlist.py` | Compares an exported netlist with `design.py`, pin by pin. |
| `Scripts/sexpr.py`, `Scripts/libquery.py` | Small S-expression reader/writer and a library pin lister (`python3 Scripts/libquery.py <Lib> <Symbol>`). |
| `RobotBoardV1.kicad_pro`, `RobotBoardV1.kicad_sch` | Project and root sheet: notes plus 14 sheet symbols. |
| `PowerInput … MotorStage.kicad_sch` | One sheet per block (list below). |
| `RobotBoardV1.kicad_sym`, `sym-lib-table` | Project symbols: LMR36520ADDAR and TCA4307. **Both are PINOUT TO VERIFY.** |
| `Exports/RobotBoardV1-Draft1-2026-12-22-*` | ERC report, PDF, netlist, and PNG renders of page 1 (root) and sheet 4 (ESP32). |

The design has 326 parts (63 DNP), 193 nets and 14 sheets. Every block in the spec is drawn:

1. Pack input and protection
2. Always-on 3.3 V, bench power mux, PERIPH switch
3. USB-C programming and bench power
4. ESP32 and its pins
5. TCA9534 and the OLED buffer
6. Watchdog
7. Safety chain (K1 latch, Start logic, contactor, precharge, SW_24V, bus bleed, LEDs)
8. Charge inhibit
9. Brakes
10. Pump
11. Tracker
12. MDDS30 ports and buffers
13. STM32 block, all DNP
14. Motor power stage: an empty framed placeholder

**Drawing method.** Each pin gets a short wire stub and a net label. Nets that stay on one sheet use local labels; nets that cross sheets use global labels. NC pins get no-connect flags. This draws connectivity, not a hand-laid-out circuit diagram: you read a block by following its labels. Every DNP part carries `dnp yes` and " (DNP)" in its Value. Each symbol also carries LCSC, Role and Notes fields.

## Regenerate

Run from `Hardware/V1`. No installs are needed; system `python3` or KiCad's bundled Python both work.

```sh
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
python3 Scripts/build_schematic.py                      # writes .kicad_pro/.kicad_sch/.kicad_sym/sym-lib-table
B=Exports/RobotBoardV1-<Rev>-<yyyy-mm-dd>              # new name each time: never overwrite an export
$K sch erc -o $B-erc.rpt RobotBoardV1.kicad_sch
$K sch export pdf -o $B-schematic.pdf RobotBoardV1.kicad_sch
$K sch export netlist -o $B.net RobotBoardV1.kicad_sch
python3 Scripts/check_netlist.py $B.net                 # expect "0 problems"
qlmanage -t -s 2400 -o Exports $B-schematic.pdf         # PNG of page 1
```

The generator is deterministic: the UUIDs are derived from refs, so a re-run gives byte-identical files.

`build_schematic.py` refuses to write a schematic if any of these is wrong:
- a symbol pin has no net;
- `design.py` names a pin the symbol doesn't have;
- a footprint isn't in KiCad's stock libraries;
- a ref is duplicated.

## ERC (Draft1)

The ERC found 3 errors and 0 warnings. All three are deliberate. The netlist check passes: 326 parts, 193 nets, 0 mismatches.

| Count | Type | Where | Why it's intended |
|---|---|---|---|
| 1 | pin_to_pin (power out ↔ power out) | U302 AP2112 VOUT ↔ U303 CH340C V3 | Running the CH340C at 3.3 V means tying V3 to VCC. The stock symbol marks V3 as a power output. |
| 2 | pin_to_pin (power out ↔ power out) | U1302 STM32 VCAP pins 68/103/140 | The VCAP pins are tied together onto the shared VCAP capacitors. The whole block is DNP. |

Two errors were fixed on the way:
- **lib_symbol_mismatch** on derived symbols. The generator now keeps the parent's properties when it flattens a symbol.
- **TPS22917 QOD tied straight to VOUT** (open-collector ↔ power-out). It now goes through 100 Ω (R205), which also sets the discharge rate.

## Deviations from the spec, and builder additions

- **TRIPPED LED lights only while awake.** Its drive is gated by 3V3_PERIPH. Lit all the time, it would draw mA while parked.
- **J_START_SENSE (J402) is a separate 2-pin connector** for the Start button's second contact (sense/wake). J_STOP has no spare pins.
- **TVS on MOTOR_BUS (D103, SMBJ33A)** for regen spikes.
- **CH340C runs at 3.3 V** from the USB LDO, so its TXD is 3.3 V logic. It is unpowered without USB, and 1 kΩ series resistors limit back-feed.
- **The 74LVC2G66 (U502) stays alongside the TCA4307 (U503).** I couldn't confirm from here that the TCA4307 is high-Z when unpowered. Remove U502 if it is.
- **The bus-bleed gate draws ~0 µA while parked**, not the spec's ~3 µA. The 1 MΩ from 3V3 only draws current while Q_DIS_OFF is on, which happens when CHAIN_K is live (armed).
- **STM32 pin choices are mine** (Firmware hasn't assigned them): USART3 PD8/PD9, USART6 PC6/PC7, SPI4 for the TFT, TIM4 on PD12–15, heartbeat PE7, STM32_OK PE8.
- **Watchdog jumper:**
  - open = ~500 ms, the fail-safe (the 499 k is always fitted);
  - 1-2 = 250 ms (default);
  - 2-3 = 150 ms.
- **ESTOP_SENSE option B** (the DNP divider R715/R716 from STOP_RET) reads **HIGH = loop closed**, the opposite of option A. It draws ~21 µA from the pack while fitted and the loop is closed, which is a third of the idle budget.

## Open items

| # | Item | Kind |
|---|---|---|
| 1 | **LMR36520ADDAR pinout** (U201, U1101, U1301). The project symbol copies KiCad's LMR36510ADDA. Check it against the LMR36520 datasheet pin table. | Unverified pinout |
| 2 | **TCA4307 pinout** (U503). Assumed LTC4307-compatible: 1 EN, 2 SCLOUT, 3 SCLIN, 4 GND, 5 READY, 6 SDAIN, 7 SDAOUT, 8 VCC. Also check its unpowered/disabled pin state (see U502). | Unverified pinout |
| 3 | **K1 G5V-2 NC/NO pin roles** are inferred from the KiCad graphics. Check them against Omron's drawing. | Unverified pinout |
| 4 | **J_CHG_INH pinout** (pin 2 vs 3 is disputed). Meter it. | Unverified pinout |
| 5 | **XT60PW-M polarity:** which pad is +. | Unverified pinout |
| 6 | **Tracker:**<br>- PWRKEY "not pressed" level (assumed low);<br>- TX levels must be ≤ 3.3 V;<br>- EN driven straight from 3.3 V logic. | Unverified interface |
| 7 | **Values to verify:**<br>- LMR36520 VFB (1.0 V assumed): sets R201/R202 and R1101/R1102;<br>- TPS2116 MODE/PR1 strapping;<br>- 74LVC1G123 timing K factor and Rext range (watchdog and Start one-shot);<br>- UCC27511 input thresholds at VDD = 12 V;<br>- LM2936 output-cap ESR window. | Values to choose |
| 8 | **Parts still to choose:**<br>- Q101/Q710 (P-FET 60 V ≥ 30 A);<br>- Q708 (P-FET 60 V ≥ 5 A);<br>- Q706/Q707 (N-FET 100 V ≥ 1 A);<br>- Q713 (N-FET 60 V ≥ 0.5 A, Rds(on) guaranteed at Vgs 2.5 V);<br>- F702 PTC (0.1 A hold, ≥ 35 V, TO SIZE: check trip time);<br>- D712 V15P45 and D1002 V10P10 (TBD);<br>- STM32 crystal load caps (TO SIZE). | Values to choose |
| 9 | **D712, the 15 A Schottky blocking diode,** dissipates ~0.5 V × load (7 W at 15 A). Consider an ideal-diode controller. | Design concern |
| 10 | **Precharge resistor R723 (47 Ω 5 W)** sees ~18 W continuously if the contactor never closes. It needs a timeout or fuse (F701 2 A helps only partly). | Design concern |
| 11 | **Brake FETs (SI2308A, 60 V):** Vds peak ≈ 56 V, which is tight. | Design concern |
| 12 | **Contactor-delay RC (R717/R718/C706)** gives a slow linear gate ramp on Q_CON, so Q_CON dissipates during it. Consider a comparator or Schmitt stage. | Design concern |
| 13 | **SW_24V's MOTOR_BUS > 20 V threshold is soft:** ~19.5–21.6 V over 2N7002 Vth spread. | Design concern |
| 14 | **DNP EN-pulse link (R709/Q705) conflicts with the watchdog.** Rebooting the ESP32 stops the heartbeat, so K1 drops. Owner to weigh. | Owner's call |
| 15 | **J_CONTACTOR2 (DNP):** OWNER'S CALL. | Owner's call |
| 16 | **J_POWERSTAGE** has 13 signals on 10 pins. It is a placeholder and marked FUTURE, not connected. | Simplification |
| 17 | **HY2.0-4P footprint:** the part is right-angle, but the stock footprint is the vertical Grove one. | Footprint |
| 18 | **Keystone 3557-2 fuse holder:** the stock footprint is an approximation. | Footprint |
| 19 | **Q1001 HYG025N06LS1C2:** check the PDFN5x6 land against the TDSON-8-1 footprint. | Footprint |
| 20 | **Out-of-stock / LCSC unknown:** every part showing LCSC "unknown" in `design.py` needs a stock check. Known: C1858395 is the wrong (FPWM) LMR36520. | Sourcing |
| 21 | **Bulk-cap leakage** (C101, C209) could break the idle budget at datasheet maximum. See the audit. | Idle budget |
| 22 | **Layout cosmetics:** a few long Value strings overlap a neighbour's text (e.g. U701B/C702, D712/F702 on sheet 7). Connectivity is unaffected; the netlist check passes. | Drawing |

## Idle-current audit (parked: ESP32 asleep, PERIPH off, MOTOR_BUS off, tracker off, charger unplugged)

These are builder estimates. Datasheet figures are from memory and marked "(check)" until a researcher sources them. 3V3 currents are referred to the pack at 25 V with ~70 % light-load buck efficiency, i.e. × ~0.19.

### Pulls and dividers

| Item | Where | Idle current | Notes |
|---|---|---|---|
| R101 4.7 MΩ, reverse-FET gate | PACK | 2.1 µA (25 V), 3.1 µA (29.4 V) | (Vpack − 15 V)/4.7 MΩ |
| R201/R202 buck FB divider (1 M/432 k) | 3V3_BUCK | 2.3 µA → ~0.4 µA pack | |
| R203/R204 TPS2116 PR1 divider (1 M/1 M) | 3V3_BUCK | 1.65 µA → ~0.3 µA pack | |
| R802 100 k pull-up + R708 1 M pull-down, CHG_INH_N | 3V3 | 3.0 µA → ~0.6 µA pack | 33 µA only with a charger in |
| R415/R416 + D402, pack-sense P-FET gate | PACK | ~0 | No path while Q402 is off; zener leakage at 0 V |
| R417/R418 pack-sense divider | — | 0 | Top switched off; pin 36 sits at 0 V |
| R413/R414 motor-sense divider | MOTOR_BUS = 0 V | 0 | |
| R731 1 MΩ, bleed gate | 3V3 | 0 parked / 3.3 µA armed | Q_DIS_OFF is off while CHAIN_K is dead |
| R730 470 Ω bleed | MOTOR_BUS = 0 V | 0 | ~62 mA if the contactor is welded while parked |
| R1205/R1206 10 k pull-ups, MDDS select lines | 3V3 | 0 if GPIO25/33 are hi-Z or high in sleep | **Faces an unpowered Ioff buffer:** input leakage typically ≪ 1 µA, max ±10 µA each (check). **Firmware must not hold 25/33 low in sleep: that would be 330 µA each.** |
| R403/R404 I²C pull-ups 4.7 k | 3V3 | 0 | Bus idles high. The TCA9534 is powered, and the OLED side is cut by U502/U503. |
| R508/R509 OLED pull-ups | 3V3_PERIPH (off) | 0 | |
| R714 ESTOP_SENSE pull-up | 3V3_PERIPH (off) | 0 | **Faces the powered TCA9534 P1 input:** reads low and draws no current. |
| R715/R716 ESTOP option B (DNP) | STOP_RET | 0 (not fitted); ~21 µA if fitted | |
| R503–R507 TCA9534 pull-downs | 3V3 | 0 | Inputs held low |
| R401 EN, R402 IO0 pull-ups | 3V3 | 0 | Inputs |
| R405–R409, R608, R705, R902…R908, R1003 pull-downs | — | 0 | Pins and gates low |
| R605–R607 watchdog Rext, R704 Start Rext | 3V3 | ~0 (check) | '123 timing node sits at VCC between pulses |
| R410/R411, R701/R702 Start contacts | 3V3 | 0 | Only while pressed |
| R711/R712 K1 sense, R717–R729 chain/precharge/SW biasing | CHAIN_K, MOTOR_BUS = 0 V | 0 | |
| R733 TRIPPED LED | SAFETY_24V | ~0 | Q715 is off (3V3_PERIPH off) |
| R1104 tracker bleed, R1101/R1102 tracker FB | TRK_5V (off) | 0 | |
| R1207/R1208, R1004 | 3V3_MOTOR / SW_24V (off) | 0 | |

### Active parts and leakage

| Item | Idle current | Notes |
|---|---|---|
| LMR36520 3V3 buck, no-load Iq | ~26 µA pack | Spec figure; the largest single load |
| ESP32-WROOM-32E deep sleep | ~10 µA on 3V3 → ~2 µA pack | (check) |
| TPS2116 + TPS22917 (off) | ~2 µA on 3V3 → ~0.4 µA pack | (check) |
| TCA9534 standby; 74LVC1G123 ×2, 1G11, 1G04, 2G66 | ~1–2 µA typical on 3V3 → ~0.3 µA pack | Max is up to ~10 µA each (check) |
| Tracker LMR36520 in shutdown (EN low) | ~1 µA pack | (check) |
| SMCJ33A TVS at ≤ 29.4 V | ≤ 1 µA pack | (check) |
| P-FET/N-FET off-state leakage (Q_SW24, Q_PRE, Q_PS, Q_START, Q_WDT/Q_CHG) | ≤ 1 µA each max, typically nA | |
| **C101 100 µF 63 V electrolytic** | typically a few µA; **max 0.01CV ≈ 63 µA** | |
| **C209 470 µF 6.3 V polymer** | typically a few µA; **max 0.1CV ≈ 300 µA on 3V3 → ~56 µA pack** | |
| Contactor regen diode (frame wiring, across the contactor) | Diode leakage at pack voltage | Off board, but it sits across the pack. Choose a low-leakage silicon part, not a large Schottky. |

**Total.** With typical figures, the board is ≈ 26 (buck) + 3 (R101) + 2 (C101) + 1 (tracker buck) + 1 (FETs/TVS) + ~5 (3V3 loads via the buck) ≈ **38 µA from the pack**, under the 60 µA target. At datasheet maximum the bulk-cap leakage alone (C101 + C209) can exceed the target.

**Recommendation:**
- Measure the idle current on the first board.
- Or replace C209 with an MLCC bank (e.g. 4 × 100 µF X5R) and pick a low-leakage C101.

No pull or divider faces a powered-down load while drawing current. The two places where one faces an unpowered part are both flagged above:
- the MDDS select pull-ups into unpowered Ioff buffers;
- the ESTOP_SENSE pull-up, whose rail is off while its load is on.
