# Opto inputs on the main board V1 (MainBoardOptoInputs)

*Schematic builder for ElectricalTeam, 2026-12-31. Branch MainBoardOptoInputs, from MainBoardRouteSmall at cff772c. Schematic and netlist only: **the `.kicad_pcb` is unchanged.** Design: `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/2026-12-30-OptoInputReview.md`, with the checker's fixes. Not checked by the team's checker yet.*

## Summary

- **Five inputs now go through an opto:** the e-stop sense contact, the Start button's two contacts and the two bumpers. The Owner said yes through Wags.
- **Every channel fails safe.** With no LED current (dead LED, worn CTR, broken wire, unplugged), each reads its safe state: pressed, no Start or hit. A new `check_netlist` rule enforces this per channel, and flipping any channel's output pull fails it.
- **Polarity is unchanged everywhere,** so Firmware needs no change.
- **Cost:** about **$0.56 a board** (EST, LCSC 10-pc prices) for 15 new parts, with no new BOM line. Three parts are removed. About **350 mm²** of courtyard net.
- **Parked current:** typically no change. The hot worst case rises about 1.2 µA from the pack (EST), to **41.5 µA typ, 53.1–70.4 µA hot**, which already topped the 60 µA target.
- **No galvanic separation.** Every LED loop runs from our rail and returns to our GND (pack negative).
- **Checks:** check_netlist 0 problems; test_pin_rules 59 of 59; ERC only the known U302/U303 tie.
- **Two things for the lead:**
  - **I swapped the Start pins against the note: J701-7 is GND and J701-8 is the LED.** Pin 6 is GND, so with the LED on pin 7 a 6–7 short would read Start. With the swap, only a 7–8 short reads Start, as today.
  - **24 V on J701-7, or on J701-8 while Start is pressed, blows F102** (SMD, not field-replaceable). The note left this as the lead's call, and it's still open.
- **Placement:** there's room beside J402, J2102 and J2103. **There's none near J701:** parts near it must move. See the placement brief.

## What changed, per channel

Every channel uses the same recipe: rail → 330R → BAS416 (reverse guard) → LTV-817S-TA1-C LED → cable pin. The contact returns to GND, a 100 nF sits at the cable pin for ESD, and the output resistor is 10k. The pinout is from the datasheet p.4 (read 2026-12-31): 1 anode, 2 cathode, 3 emitter, 4 collector.

| Channel | Before | Now | Released / idle state | Dark (no LED current) |
|---|---|---|---|---|
| **E-stop sense** (J701-5, return 6) | R713 10k in series, R714 100k pull-up to 3V3_PERIPH, C705, D720 zener | LED from 3V3_PERIPH: R713 is now the 330R, plus D726 and **U723**. Common emitter onto ESTOP_SENSE, **R714 10k** pull-up to 3V3_PERIPH, C705 stays. C742 100 nF at J701-5. **D720 removed** | Released (NC closed) = LED on = LOW, as before | **HIGH = pressed** |
| **Start** (J701-8, return J701-7) | R701 1k from 3V3 to pin 7, button to pin 8 = START_RAW, R702 100k | LED from always-on 3V3: R701 is now the 330R, plus D727 and **U724**. Emitter follower from 3V3 into START_RAW, **R702 10k** pull-down. D725 (REMOTE_START) is unchanged on the logic side. C743 at J701-8. **J701-7 = GND, J701-8 = LED** | Not pressed = LOW, pressed = HIGH, as before | **LOW = no Start** |
| **Start sense** (J402-1, J402-2 = GND) | R410 1k from 3V3, R411 100k, R412 10k to GPIO39 | LED from always-on 3V3: R410 is now the 330R, plus D404 and **U402**. Emitter follower into START_RAW2, **R411 10k** pull-down, R412 stays. C406 at J402-1 | As before (HIGH = pressed = wake) | **LOW = no wake** |
| **Bumper 1 / 2** (J2102-1 / J2103-1, pin 2 GND) | 10k pull-up, 10k series, 100 nF, BAT54S to MOD_3V3 | LED from MOD_3V3: R2149 / R2151 are now the 330R, plus D2132 / D2133 and **U2110 / U2111**. Common emitter onto N_BUMPn, **R2150 / R2152 = 10k pull-up** to MOD_3V3, C2119 / C2120 stay. C2125 / C2126 at the cable pin. **D2102, D2103 removed** | Not hit = LED on = LOW, as before | **HIGH = hit** |

- **REMOTE_START:** with R702 at 10k, P4 → R769 1k → D725 puts **2.45 V** on START_RAW (2.27 V worst, EST; it was ~2.6 V). That's above U701's VIH of 2.0 V and is crossed ~40–51 ms after P4 rises, inside Firmware's ≥ 100 ms hold (`design_calcs.py`, `opto_inputs()`).
- **CTR margin:** the LED current is 3.8 mA minimum, 4.5 mA typical and 5.5 mA maximum (EST). At the rank-C floor (50 %) the opto sinks 1.88 mA against the 0.33 mA a 10k to 3.3 V needs (×5.7). At the board's 10 % rule it sinks 0.38 mA (×1.14), so every channel meets 10 % too.
- **Dark current:** a hot worst case of ~20 µA (EST) into 10k is 0.2 V. A HIGH stays ≥ 3.0 V against the TCA's VIH of 2.31 V, and a LOW stays ≤ 0.2 V against the '123's VIL of 0.8 V. The datasheet gives no hot maximum: open item 66.
- **Not touched:** the contactor aux (J702-3/4, DNP), the charger (J801, U70x, the TLV7031 window, JP701/702/801), the wheel sensors and the e-stop loop (J701-1/3).

## BOM, cost and area

| | Parts | Each (LCSC, 10 pcs, read 2026-12-30) | Per board |
|---|---|---|---|
| LTV-817S-TA1-C, C109227 (Basic, already U709/U715) | U402, U723, U724, U2110, U2111 | $0.0753 | $0.377 |
| BAS416, C89953 (already on the BOM) | D404, D726, D727, D2132, D2133 | $0.0366 | $0.183 |
| 100 nF 0603, C14663 (already on the BOM) | C406, C742, C743, C2125, C2126 | not priced (a fraction of a cent) | ~$0.01 (EST) |
| Resistors | none new: R713, R701, R410, R2149 and R2151 become 330R (C23138); R714, R702 and R411 become 10k (C25804) | | $0 |
| Removed | D720 (BZT52C5V1), D2102 and D2103 (BAT54S) | not priced | small saving |
| **Total** | **+15 parts, −3 parts** | | **≈ $0.56 (EST)** |

- **No new BOM line, and none disappears:** BZT52C5V1 and BAT54S are still used elsewhere. So there's no JLCPCB line fee change.
- **Area:** each channel adds an opto (67.2 mm²), a SOD-323 (6.1 mm²) and a 0603 (4.3 mm²), about 78 mm². Five channels make ~388 mm². Taking out D720 (~11 mm²) and the two SOT-23s (~13 mm² each) leaves **~350 mm² net** (EST, courtyards), about 0.7 % of the board.

## Parked current

- **The e-stop and bumper LEDs draw 0 parked:** 3V3_PERIPH and MOD_3V3 are off.
- **The two Start LEDs are on always-on 3V3 but draw only while Start is pressed.**
- **Dark current of the two Start optos** (3V3 into the 10k pull-downs): ~0 typically, ~6 µA hot worst on 3V3 (EST), ×0.19 = ~1.1 µA from the pack.
- **The idle total from the pack** (`design_calcs.py`) is now **41.5 µA typ, 53.1–70.4 µA hot** (it was 52.7–69.2). D720's leakage line is kept as margin, though it sat at 0 V parked.
- **Running loads:**
  - ESTOP: ~4.5 mA on 3V3_PERIPH while released.
  - Bumpers: ~4.8 mA each on MOD_3V3 while not hit. That makes MOD_3V3 ~16 mA (EST), against the README's old ≤ 7 mA and the Nucleo's 450 mA.
  - Start: ~4.8 mA on 3V3, only while pressed.

## What each opto does and doesn't catch, said plainly

- **No galvanic separation, on any channel.** The LED loop is powered from our rail and returns to our GND, and so does every device on these cables. Separation would need an isolated supply for the LED side, which isn't costed.
- **What the opto does catch:**
  - **24 V on a cable pin.** The BAS416 (75 V) blocks it, so it reaches neither the LED (VR 6 V) nor a logic input or rail. Before, a bumper miswire put ~2 mA into MOD_3V3 through the BAT54S. Now nothing reaches it.
  - **Noise.** Each input is now a few-mA current loop, so µA-level pickup can't switch it.
  - **Every way the opto itself can fade or die is safe:** dead LED, worn CTR, open wire or unplugged connector.
- **What it doesn't catch:**
  - **ESD.** That's why each cable pin has a 100 nF.
  - **E-stop sense:** a cable short from J701-5 to pin 4 or 6 (both GND), or a collector-emitter short in U723, reads "released". The same was true before for the cable short. The e-stop loop still drops K1 regardless.
  - **Start:** a 7–8 short, or a collector-emitter short in U724, is a stuck Start. U701's edge trigger allows one attempt only, as before. 24 V on pin 7, or on pin 8 while pressed, blows F102 (lead's call, item 67).
  - **Start sense:** a collector-emitter short in U402 is a stuck wake. Start itself still needs U724.
  - **Bumpers:** a cable short from pin 1 to pin 2 (GND), or a collector-emitter short in the opto, reads "not hit", as before.

## Checks (logs in `Hardware/V1/Exports/RobotBoardV1-MainBoardOptoInputs-2026-12-31-*`)

- **check_netlist: 0 problems** (1,014 parts, 582 nets, 1,485 structural checks).
  - New `OPTO_IN` rules, per channel:
    - a fitted LTV-817S;
    - the LED's cathode on the cable pin, and the contact's return on GND;
    - nothing on the cable pin but the LED, the connector and a 100 nF / ESD part to GND;
    - rail → 330R → BAS416 → LED on the stated rail;
    - a common-emitter or emitter-follower output;
    - **the fail-safe direction:** dark reads the safe state;
    - one 10k output pull.
  - The Start-path and bumper rules follow the new topology.
- **test_pin_rules: 59 of 59 as expected** (49 before; 10 new):
  - each channel's output pull flipped, so a dead opto would read the unsafe state;
  - the ESTOP LED fed from always-on 3V3;
  - the Start BAS416 bypassed;
  - the Start-sense pull-down back at 100k;
  - bumper 1's 100 nF removed;
  - bumper 2's pull-up moved onto the cable pin.
- **ERC: 1**, the known U302/U303 tie.
- **safety_diagram: 0 problems**, with labels updated for U723 and U724.
- Everything ran at nice 20, one check at a time. The schematic regenerates byte-identically. `build_schematic.py` doesn't write the board, and the `.kicad_pro` didn't change.

## Placement brief for the routing builder

These come from `python3 Scripts/opto_placement_brief.py RobotBoardV1.kicad_pcb`, which reads the board and writes nothing. A "free" area has no top-side or THT courtyard within 0.5 mm and is 1 mm from the edge. Every footprint on this board is on the top side. The cluster is the opto plus the BAS416 and the 100 nF, with room to route: 15 × 10 mm (EST). The opto alone needs 13 × 6.5 mm. Coordinates are board mm.

| Channel | Sit beside | New parts | Suggested free area | Today's parts that stay with it |
|---|---|---|---|---|
| E-stop sense | J701 pin 5 (130.9, 200.1) | U723, D726, C742 | **None within 35 mm.** Nearest: cluster x 191.5–201.5, y 155.5–170.5 (67 mm away); opto alone x 152.5–159.0, y 130.5–143.5 (61 mm) | R713 (330R) 3.6 mm from the pin; R714 / C705 by U501 at (176, 156) |
| Start | J701 pin 8 (121.9, 200.1) | U724, D727, C743 | **None within 35 mm.** Nearest: cluster x 51–66, y 156.5–166.5 (65 mm); opto alone x 51.5–64.5, y 191.5–198 (57 mm) | R701 (330R) and R702 (10k) 4–5 mm from the pin; D725 4 mm; R703 far at (133, 112) |
| Start sense | J402 pin 1 (240.1, 193.9) | U402, D404, C406 | **x 244.5–259.5, y 184.5–194.5**, 4 mm from the pin | R410 (330R) and R411 / R412 sit by the ESP32 at (185–196, 60–64), 140 mm away. Move R410 beside the opto; R411 / R412 can stay |
| Bumper 1 | J2102 pin 1 (309.9, 200.1) | U2110, D2132, C2125 | **x 304.5–314.5, y 181–196** (upright), 4 mm from the pin; includes D2102's spot | R2149 (330R) and R2150 (10k) 5 mm from the pin; C2119 8 mm |
| Bumper 2 | J2103 pin 1 (322.9, 200.1) | U2111, D2133, C2126 | **x 328–343, y 199.5–209.5**, 5 mm from the pin | R2151 / R2152 5 mm from the pin; C2120 8 mm |

- **Keep each opto by its connector,** so the cable net (24 V-exposed) stays short. Put the 100 nF right at the cable pin. The output net is 3.3 V logic on a 10k and can run long, as ESTOP_SENSE and START_RAW do today.
- **J701 is crowded.** Within 15 mm of its pins are R713, R715 (DNP), R701, R702, D722, Q707, D725, F102, J801, R718, Q706 and J1801. J801, K1, J1802 and J701 have big courtyards next to it. Making room there (for example by moving R715, D722 or Q706/Q707) is better than putting the J701 optos 60 mm away. If they must go far, at least put C742 and C743 at the pins (the map shows a thin free strip at y ~192–196 left of J701 that fits 0603s; check it).
- **Delete D720 (179.4, 161.6), D2102 (309.7, 196.5) and D2103 (322.7, 196.5)** when the board is updated from the schematic.
- **Until then, DRC's schematic parity** will list the 15 new parts, the 3 removed ones, and the changed values and nets (J701-7/8, J402-2 and the repurposed resistors).

## Files

- `Hardware/V1/Scripts/design.py`: the channels, the burned designators and the sheet notes.
- `Hardware/V1/Scripts/check_netlist.py`: the `OPTO_IN` rules and the updated Start and bumper rules.
- `Hardware/V1/Scripts/test_pin_rules.py`: 10 new cases.
- `Hardware/V1/Scripts/design_calcs.py`: `opto_inputs()` and the idle line.
- `Hardware/V1/Scripts/safety_diagram.py`: labels.
- `Hardware/V1/Scripts/opto_placement_brief.py`: new, read-only.
- `Hardware/V1/README.md`: a new "Opto inputs" section, and updates to the bumper row, the stuck-Start interlock, the changed designators, open items 22 and 34 (closed) and 66–68 (new).
- The regenerated `Esp32`, `SafetyChain` and `NucleoIo` sheets, and the exports above.
