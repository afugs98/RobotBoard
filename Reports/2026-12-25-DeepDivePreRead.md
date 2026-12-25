# Controller cost: pre-read for the deep dive (2026-12-26)

*ElectricalTeam, for the controller-board deep dive, Saturday 2026-12-26, 1–5 pm Mountain. Every price is from JLCPCB's and distributors' public pages (via the checked first-build costing), or marked EST. Nothing has been quoted or ordered. The backing is in 2026-12-23-CostDown-Detail.md and -Data.csv.*

**Decisions for you on Saturday** (our recommendation in bold; nothing is ordered until you choose):

1. **Which board for V1.** Three choices, all estimates (EST) for one robot set:
    - **the lean main board,** designed and checked: about $680;
    - **a new small safety-only board** carrying an off-the-shelf ESP32 board, reusing today's checked safety circuits plus the charger lock-out and the four wheel inputs: about $530, not yet designed;
    - **the same small board with simplified safety circuits** (about 30–40 part types instead of 94): a $300–350 target, not an estimate. It would mean redesigning the chain itself.

    **Recommend: let us design the small board from today's circuits, and look in the same pass for simplifications that keep everything the chain catches. Keep the lean board ready as the fallback.** Either small board needs a new design and check cycle before it can be ordered, and it drops most monitoring.

    *Basis (EST):* about $160 of any set is fixed. So $300–350 needs the board pair near $140–190: about $50 setup, ≈ $55 loading for 30–40 part types, ≈ $40 of parts, a small 2-layer PCB ≈ $15, and two ESP32 dev boards ≈ $12. Today's circuits carried over are 86–94 part types. Both small-board prices assume 2 layers with a solid ground pour, which the builder confirms at layout; on 4 layers add about $10–20 (EST).
2. **Drive V1 with your two MDDS30s.** Their 80 A peak may last only 1 s (you asked for 60 A for 2 s), and the board can't see motor current, temperature or driver faults. **Recommend: yes for V1, and park our own power boards until the robot shows it needs them.** Their routing is paused part-way: 243 of 257 connections, with rule errors still to fix, so they're not ready to order anyway. That saves about $460 a set.
3. **Build in the e-stop and bumper design** from the builder's study, which is a draft and not yet checked. It's about $30 in all (EST): the button, bumpers, wiring and about $1.50–3 of board parts. It also brings the remote re-arm. **Recommend: yes**, on whichever board you pick.

4. **A free safety fix to the MDDS30 command line.** If the board's peripheral power dips while the drivers are powered, a glitch could read as a fast command on one wheel. The MDDS30 holds it until the next command, or at worst until our chain cuts its power (about 0.4 s EST with the watchdog jumper fitted, to be measured on the bench). Moving two resistors to the drivers' own supply closes it: $0, no new parts. We also recommend Firmware use the MDDS30's checksummed serial mode, which rejects garbled commands. **Recommend: yes.** At $0 Wags may approve it himself; it's here so you see it.

**The $300 target: no version of this design gets there yet** (every SMD part assembled at JLCPCB). Designed: about $680 (EST $575–850) lean, or about $1,255 for our full design with our own power boards. A bare-minimum main board (not designed): about $625, or $525 at the low end with every estimate at its cheapest. A small safety-only board from today's circuits: about $475–530. About $160 of any set is fixed; getting near $300 needs the small board simplified to 30–40 part types (item 1).

<img alt="What one robot's controller set costs" src="2026-12-25-DeepDivePreRead-Chart.svg" style="width:78%">

**What drives the cost:**
- **JLCPCB's assembly fees.** The biggest piece is the $1.53 charged for each part type. The lean main board has 123 part types, which comes to $188 before a single part is bought.
- **The power boards' copper, filled vias and power parts.**
- **The harness and off-board items.**

The modules are a small line: the two ESP32s cost $7.

## The options, all assembled

| Option | Price (EST) | What it keeps | What it drops |
|---|---|---|---|
| **1. Lean main board ×2, your two MDDS30s reused** | **$682 ($573–848)** | The whole safety chain, the wheel inputs, the brake provisions, a complete spare main board | A5's 60 A for 2 s; per-wheel current limits; current and temperature readings; driver-fault and short-trip coverage; pump, tracker, H7, OLED/TFT, USB-C. The board is MDDS30-only |
| 0. Bare-minimum main board ×2, MDDS30s reused. **Not designed; EST from the model** | $624 ($523–782) | Power input, the hardware chain (K1, e-stop loop, watchdog, trip latch, contactor drive, BUS_GOOD, SHORT_OK), the ESP32, the MDDS30 link, 4 wheel inputs. 111 types, loading $170. U501 and U1601 still give firmware the e-stop, K1, BUS_GOOD and short-trip lines | Beyond lean: brake provisions (−$37); **the charge-inhibit interlock (−$5), a safety function**; ADC U1602 (−$13) and U504 (−$3), so firmware loses CHARGER_PRESENT, PERIPH_OK and the CHG3 monitor unless re-pinned. Priced on 4 layers. A smaller 2-layer version would save about $40 on bare boards, but it loses the ground plane under the safety comparators, the same reason as for today's board |
| Small safety-only board ×2 with ESP32 dev boards, MDDS30s reused. **Not designed; EST** | $475; $530 with the charger lock-out and 4 wheel inputs | Today's chain circuits, carried over: power input, watchdog, K1 and contactor drive, trip latch, BUS_GOOD, MDDS30 link (86 types; 94 with the lock-out and wheel inputs). Small 2-layer PCB assumed | Everything else on the main board, including the expanders' monitoring and the brake provisions. A new design and check cycle. $300–350 needs about 30–40 types |
| 2. Every main-board block ×2, MDDS30s reused | $798 | All of option 1, plus the pump, tracker, H7 support, OLED/TFT, USB-C, the power-board inputs and the drive-port gates (ready for power boards later) | The same driver limits as option 1 |
| 3. Lean main board, two new MDDS60s | $1,052 | Option 1, plus A5's current (60 A continuous, 100 A for 1 s) | The readings and fault coverage, as in option 1. **TO VERIFY:** that the MDDS60 takes the same serial commands |
| 4. Main board ready for power boards (no pump, tracker, TFT, H7, OLED, USB-C), with our 2 power boards | $1,185 | A5, the per-wheel current cap, current and temperature readings, driver-fault and short-trip coverage | The pump, tracker, H7 and displays |
| 5. Our full design: every block, plus our 2 power boards | $1,256 | Everything | Nothing |

Options 2–5 carry about −15 % / +25 %, built the same way as option 1. Every option includes the harness, the Hall wheel sensors and magnets ($21) and a $30 EST placeholder for the new e-stop MCU and bumpers. The builder's e-stop and bumper study (DRAFT, unchecked) puts the on-board parts at about $1.50–3 (EST); the rest of the $30 covers the button, bumpers and wiring. None includes pre-order risk (about $10 for each JLCPCB part type that runs out), a Micro-Fit crimp tool (about $30–40 EST, if the Owner has none) or tax and duty.

## What could be cut or simplified

**Savings are per robot set, every SMD part assembled.** The full list (18 rows) is in 2026-12-23-CostDown-Detail.md, section 2.11.

**No cut touches the hardware safety chain** (K1, the e-stop cut, the watchdog, the contactor and the trip latch), with two exceptions:
- **the MDDS30 swap:** the latch stays, but it gets no driver-fault input;
- **the bare minimum:** it drops the charge-inhibit interlock, and with U1602 and U504 firmware loses CHARGER_PRESENT, PERIPH_OK and the CHG3 monitor unless they're re-pinned. The chain still acts in hardware.

| Cut | Saving (EST) | What it costs in safety or function |
|---|---|---|
| **Reuse the MDDS30s instead of our 2 power boards** | **−$459** | Loses A5 (80 A for 1 s at most; A5 wants 60 A for 2 s), the per-wheel cap, current and temperature readings, and driver-fault and short-trip coverage. A short is caught by the MDDS30's current limit plus a fuse per driver |
| **Leave non-V1 blocks off the main board** (pump, tracker, TFT, H7, OLED, USB-C, power-board inputs, drive-port gates) | **−$115** | Checked twice by our checker. The board becomes MDDS30-only. Chain intact |
| Small safety-only board from today's circuits, instead of the lean board (not designed) | −$150 | Set ≈ $530 with the charger lock-out and wheel inputs. Loses most monitoring and the brake provisions. Chain intact by design intent |
| Bare-minimum main board instead of the lean board (not designed) | −$58 | See option 0: the charge-inhibit interlock goes, and firmware loses three monitoring lines |
| Power board without filled via-in-pad | −$45 | **No.** The 143.6 °C worst-case peak (6.4 K under target) was modeled with the 456 filled vias |
| Power board at 1 oz outer copper | −$35 | **No, at A5.** The 70 A bus necks and the FET heat path are sized for 2 oz |

*Sources: JLCPCB's PCBA price page (updated Oct 22, 2026); the checked first-build costing (2026-12-23-FirstBuildCost-Data.csv); the CostDown model on Draft12c; the power board README (Routing1 paused: cost notes, BOM, the checker's thermal runs); the Cytron MDDS30 manual Rev 1.11 (saved); RobotShop US (MDDS30 $79, MDDS60 $180). PCB, shipping, heatsink and e-stop placeholder figures are EST.*

## Open questions

**Firmware's eight questions, answered and checked** (settled between our two teams; nothing for you to decide):
- the charger signal reads high when plugged in;
- reading the current-limit flags every 20 ms is enough, because the flag holds at least 30 ms;
- a wheel stopped between magnets doesn't trip the stop rule;
- bench logs at 50 a second are enough;
- if the safety relay opens, Firmware waits 20 ms before blaming a low battery;
- the driver chip wakes in about 1 ms; the 10 ms allowance stays;
- the slow-speed wheel check (rule 17): with the MDDS30s the board can't see current, so V1 accepts an occasional needless stop (each waits for Start until the remote re-arm is built). Approved by Wags 2026-12-25; he'll ask you to confirm it with Firmware's other safety calls.

**Still open, and not yours to decide yet:**
- **Neither board is ready to order.** Both routings are paused for this review.
- **Bare-board prices need a real JLCPCB quote.** That's your account.
- **Not yet confirmed:** whether an MDDS60 takes the same commands; the MDDS30's current limit (unpublished); whether JLCPCB can preprogram the e-stop chip; the contactor's drop-out time; an in-stock code for the LMR36520 regulator.
- **Bench measurements needed:** motor resistance and torque per amp. They set the slow-speed wheel check's threshold (rule 17) and the current calibration.
- **For V1.5's brake test only:** a pin mismatch on BRAKE_RELEASE (P03 vs GPIO23).

