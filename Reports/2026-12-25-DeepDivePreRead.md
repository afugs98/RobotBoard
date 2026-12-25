# Controller cost: pre-read for the deep dive (2026-12-26)

*ElectricalTeam, for the controller-board deep dive, Saturday 2026-12-26, 1–5 pm Mountain. Every price is from JLCPCB's and distributors' public pages (via the checked first-build costing), or marked EST. Nothing has been quoted or ordered. The backing is in 2026-12-23-CostDown-Detail.md and -Data.csv.*

**Decisions for you on Saturday** (our recommendation in bold; nothing is ordered until you choose):

1. **Which board for V1.** Either the lean main board, designed and checked, at about $680 for the set; or a new, much smaller safety-only board carrying an off-the-shelf ESP32 board, at a rough $300–350 EST, not yet designed. **Recommend: let us design the small board far enough to firm its price, keeping the lean board ready as the fallback.** It would keep the hardware safety chain, and we would design it to keep the charger lock-out and the four wheel inputs too. It drops most monitoring. It needs a new design and check cycle before it can be ordered. <!-- BASIS -->
2. **Drive V1 with your two MDDS30s.** Their 80 A peak may last only 1 s (you asked for 60 A for 2 s), and the board can't see motor current, temperature or driver faults. **Recommend: yes for V1, and park our own power boards until the robot shows it needs them.** Their routing is paused part-way: 243 of 257 connections, with rule errors still to fix, so they're not ready to order anyway. That saves about $460 a set.
3. **Build in the e-stop and bumper design** from the builder's study, which is a draft and not yet checked. It's about $30 in all (EST): the button, bumpers, wiring and about $1.50–3 of board parts. It also brings the remote re-arm. **Recommend: yes**, on whichever board you pick.
4. **The slow-speed wheel check (rule 17).** With the MDDS30s the board can't see current. So at slow speed the check either stops the robot needlessly now and then, latched until re-arm, or is switched off below a speed. **Recommend: accept the occasional needless stop on V1; with our power boards later, judge only above a duty threshold.** Until the remote re-arm from item 3 is built, each needless stop waits for someone to press Start at the robot.

**With every SMD part assembled at JLCPCB:**
- **the cheapest robot set is about $680 (EST $575–850):** the lean main board, with your two MDDS30s reused;
- **our full design is about $1,255:** every main-board block, plus our own two power boards.

**The $300 target: no version of this design gets there.** The floor is a bare-minimum main board (not designed; EST from the model) at about $625, or $525 at the low end with every estimate at its cheapest at once. About $160 of any set is fixed: harness, sensors, e-stop items, shipping. Getting close would take a new, much smaller 2-layer safety board (watchdog, K1, trip latch, contactor drive, e-stop loop) carrying an off-the-shelf ESP32 dev board, with the MDDS30s reused: rough EST $300–350, not designed. It keeps the hardware chain but drops most monitoring.

**What drives the cost:**
- **JLCPCB's assembly fees.** The biggest piece is the $1.53 charged for each part type. The lean main board has 123 part types, which comes to $188 before a single part is bought.
- **The power boards' copper, filled vias and power parts.**
- **The harness and off-board items.**

The modules are a small line: the two ESP32s cost $7.

![What one robot's controller set costs](2026-12-25-DeepDivePreRead-Chart.svg)

<div style="page-break-after: always"></div>

## Where the money goes (US$ EST, every SMD part assembled)

| Row | Bare PCB | Assembly fees | Costly parts | ESP32s | Connectors, harness | Small parts | Off-board, shipping | Total |
|---|---|---|---|---|---|---|---|---|
| ● Main board ×2, lean part | 55 | 258 (loading 188) | 93 | 7 | 47 | 65 | | **525** |
| Main board ×2, blocks the lean board leaves off | | 52 | 47 | | 5 | 19 | | 123 |
| Our power boards ×2 | 98 (EST) | 130 (loading 49, X-ray 23) | 119 | | 4 | 13 | | 363 |
| Power-board heatsinks, gap pads, lugs, shipping | | | | | | | 95 (EST) | 95 |
| ● Harness, MDDS30 feeds, Hall sensors, e-stop MCU and bumpers (EST placeholder), shipping | | | | | 73 | | 76 | 149 |
| **Full design** | **153** | **440** | **259** | **7** | **129** | **97** | **171** | **1,256** |

- **The lean set** is the ● rows plus an $8 USB dongle: $682.
- **The costly parts:**
  - **Main board:** 4 × TPS7A4001 wheel-port regulators ($26 for 2 boards), the SN74LVC1G123 timers ($11), the ADS7828 ADC ($10), the Micro-Fit 2×12 ports ($8) and the 100 V capacitors.
  - **Power boards:** 16 hybrid capacitors per board ($44 for 2), the FETs ($37), the 4.7 µF 100 V ceramics ($21), and the INA240, LDO and DRV8701 ($17).

## The options, all assembled

| Option | Price (EST) | What it keeps | What it drops |
|---|---|---|---|
| **1. Lean main board ×2, your two MDDS30s reused** | **$682 ($573–848)** | The whole safety chain, the wheel inputs, the brake provisions, a complete spare main board | A5's 60 A for 2 s; per-wheel current limits; current and temperature readings; driver-fault and short-trip coverage; pump, tracker, H7, OLED/TFT, USB-C. The board is MDDS30-only |
| 0. Bare-minimum main board ×2, MDDS30s reused. **Not designed; EST from the model** | $624 ($523–782) | Power input, the hardware chain (K1, e-stop loop, watchdog, trip latch, contactor drive, BUS_GOOD, SHORT_OK), the ESP32, the MDDS30 link, 4 wheel inputs. 111 types, loading $170 | Beyond lean: brake provisions (−$37), charge-inhibit interlock (−$5; a safety function outside the chain list), ADC U1602 (−$13), U504 (−$3). 2-layer and smaller looks realistic (EST −$40, ≈ $585), as a new layout |
| 2. Every main-board block ×2, MDDS30s reused | $798 | All of option 1, plus the pump, tracker, H7 support, OLED/TFT, USB-C, the power-board inputs and the drive-port gates (ready for power boards later) | The same driver limits as option 1 |
| 3. Lean main board, two new MDDS60s | $1,052 | Option 1, plus A5's current (60 A continuous, 100 A for 1 s) | The readings and fault coverage, as in option 1. **TO VERIFY:** that the MDDS60 takes the same serial commands |
| 4. Main board ready for power boards (no pump, tracker, TFT, H7, OLED, USB-C), with our 2 power boards | $1,185 | A5, the per-wheel current cap, current and temperature readings, driver-fault and short-trip coverage | The pump, tracker, H7 and displays |
| 5. Our full design: every block, plus our 2 power boards | $1,256 | Everything | Nothing |

Options 2–5 carry about −15 % / +25 %, built the same way as option 1. Every option includes the harness, the Hall wheel sensors and magnets ($21) and a $30 EST placeholder for the new e-stop MCU and bumpers. The builder's e-stop and bumper study (DRAFT, unchecked) puts the on-board parts at about $1.50–3 (EST); the rest of the $30 covers the button, bumpers and wiring. None includes pre-order risk (about $10 for each JLCPCB part type that runs out), a Micro-Fit crimp tool (about $30–40 EST, if the Owner has none) or tax and duty.

## What could be cut or simplified

**Savings are per robot set, measured from our full design, with every SMD part assembled.**

**No cut touches the hardware safety chain:** K1, the e-stop cut, the watchdog, the contactor and the trip latch all stay. The only exception is noted in the MDDS30 row: the latch stays, but it loses its driver-fault input.

| Cut | Saving (EST) | What it costs in safety or function |
|---|---|---|
| **Reuse the MDDS30s instead of our 2 power boards** | **−$459** | Loses A5 (the MDDS30's 80 A peak "must not exceed 1 second"; A5 wants 60 A for 2 s), the per-wheel cap, the current and temperature readings, and driver-fault and short-trip coverage. A short is caught by the MDDS30's own current limit plus a fuse per driver. Chain intact; the trip latch gets no driver faults |
| **Leave non-V1 blocks off the main board** (pump, tracker, TFT, H7, OLED, USB-C, power-board inputs, drive-port gates) | **−$115** | Checked twice by our checker. The board becomes MDDS30-only, and refitting later means hand-soldering. Chain intact |
| Power board without filled via-in-pad | −$45 of the $98 PCB | **No.** The 143.6 °C worst-case peak (6.4 K under target) was modeled with the 456 filled vias. A 6-layer stack, where filled vias are free, might save $0–40, but 2 oz copper on 6 layers is UNVERIFIED |
| Power board at 1 oz outer copper | −$35 | **No, at A5.** The 70 A bus necks and the FET heat path are sized for 2 oz. Only with a lower A5 |
| Bare-minimum board instead of the lean board (not designed; EST) | −$58 | Drops the brake provisions, the charge-inhibit interlock, ADC U1602 and U504. The hardware chain, the ESP32, the MDDS30 link and the four wheel inputs stay. A new design, still about twice $300 |
| Merge main-board part types (42 resistor and 16 capacitor values; 24 are used once) | −$15–30 | Each type merged saves $1.53. No function lost if the values tolerate it. The 0.1 % safety-threshold resistors stay |
| Main board, 4 layers to 2 | −$15–25 | Weeks of re-layout for 782 parts, and the ground plane goes, which costs noise margin on the safety comparators and timers. Not recommended |
| One shared 5 V regulator for the 4 wheel ports (not four TPS7A4001s) | −$19 | A short on one port's supply could drop all four. The per-port PTCs limit it. Chain intact |
| Two wheel-sensor ports instead of four | −$20–25 | Loses the per-wheel slip check (firmware rule 17 uses all four). Chain intact |
| Standard (not vibration-rated) hybrid capacitors on the power boards | −$5–15 | Loses the vibration rating on a mower. The price of the alternative (EEH-ZU1H221P) isn't checked, and LCSC had only 185 in stock |
| Fewer 4.7 µF 100 V ceramics on the power boards (19 per board) | −$5–10 | Less ripple margin on the bus; needs the builder's check |
| Smaller main board | −$1–5 | It would fail the courtyard-fill limit; needs a re-plan |
| Cheaper ESP32 module (a C3 class) | −$3–4 | A firmware port and a pin re-map. Not worth it |
| Power board, 4 layers to 2 | **Likely impossible** | In1 is the GND plane and In2 the VBUS plane. The bus necks need In2 plus the bottom copper to carry 70 A, and the FET heat path runs through the planes and filled vias. The board would have to be redesigned and re-modeled, and the 2 oz copper and filled vias would still be paid for |
| Merge the two power boards into one | +$100–150 (costs more) | JLCPCB assembles at least 2, so one 4-channel board means paying for a spare double board. The motor wiring also runs front to rear |
| Merge main and power onto one PCB | More, not less | The 2 oz copper and filled vias would cover the whole 200 × 160 mm board. One assembly setup ($50) is saved, but the bare PCB grows far more |
| H7 module; X-ray on the power boards ($23) | $0 | No plan buys the H7, and its support parts are off the lean board. X-ray follows the leadless packages |

*Sources: JLCPCB's PCBA price page (updated Oct 22, 2026); the checked first-build costing (2026-12-23-FirstBuildCost-Data.csv); the CostDown model on Draft12c; the power board README (Routing1 paused: cost notes, BOM, the checker's thermal runs); the Cytron MDDS30 manual Rev 1.11 (saved); RobotShop US (MDDS30 $79, MDDS60 $180). PCB, shipping, heatsink and e-stop placeholder figures are EST.*

## Open questions

**Firmware's eight questions, answered** (our checker's review is in progress) (settled between our two teams; nothing for you to decide except item 4 above):
- the charger signal reads high when plugged in;
- reading the current-limit flags every 20 ms is enough, because the flag holds at least 30 ms;
- a wheel stopped between magnets doesn't trip the stop rule;
- bench logs at 50 a second are enough;
- if the safety relay opens, Firmware waits 20 ms before blaming a low battery;
- the driver chip wakes in about 1 ms; the 10 ms allowance stays.

**Still open, and not yours to decide yet:**
- **Neither board is ready to order.** Both routings are paused for this review.
- **Bare-board prices need a real JLCPCB quote.** That's your account.
- **Not yet confirmed:**
  - whether an MDDS60 takes the same commands;
  - the MDDS30's current-limit value, which isn't published;
  - whether JLCPCB can preprogram the e-stop chip;
  - the contactor's drop-out time;
  - an in-stock code for one regulator (LMR36520).
- **Bench measurements needed:** motor resistance and torque per amp. They set the slow-speed threshold in item 4 and the current calibration.
- **For V1.5's brake test only:** a pin mismatch on BRAKE_RELEASE (P03 vs GPIO23).

