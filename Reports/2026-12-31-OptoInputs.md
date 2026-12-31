# Opto inputs on the main board V1 (MainBoardOptoInputs)

*Schematic builder for ElectricalTeam, 2026-12-31. Branch MainBoardOptoInputs, from MainBoardRouteSmall at cff772c. Schematic and netlist only: **the `.kicad_pcb` is unchanged.** Design: `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/2026-12-30-OptoInputReview.md`, with the checker's fixes. First pass 01c8447. It was checked on 2026-12-31 (`Jobs/2026-12-RobotBoard/Reports/2026-12-31-CheckOptoInputs.md`) as **OK with fixes**, and this version has the fixes and the lead's calls (section 8).*

## Summary

- **Five inputs now go through an opto:** the e-stop sense contact, the Start button's two contacts and the two bumpers. The Owner said yes through Wags.
- **Every channel fails safe.** With no LED current (dead LED, worn CTR, broken wire, unplugged), each reads its safe state: pressed, no Start or hit. A `check_netlist` rule enforces this per channel, and flipping any channel's output pull fails it.
- **Polarity is unchanged everywhere,** so Firmware needs no change.
- **Cost:** about **$0.56 a board** (EST, LCSC 10-pc prices) for 15 new parts, with no new BOM line. Three parts are removed. About **350 mm²** of courtyard net.
- **Parked current:** typically no change. The hot worst case rises about 1.2 µA from the pack (EST), to **41.5 µA typ, 53.1–70.4 µA hot**, which already topped the 60 µA target. A held or stuck Start draws ~4.8 mA (a fault state, accepted).
- **No galvanic separation.** Every LED loop runs from our rail and returns to our GND (pack negative).
- **Fixes after the check:**
  - **R769 is now 330R**, so REMOTE_START is ≥ 2.20 V worst case against U701's VIH of 2.0 V, crossed ≤ ~61 ms after P4 rises. `check_netlist` enforces it.
  - **F102 is a resettable PTC**, as the documents now say. Open item 67 is accepted with no new part.
- **Checks:** check_netlist 0 problems; test_pin_rules 60 of 60; ERC only the known U302/U303 tie.
- **Start pins:** J701-7 is GND and J701-8 is the LED, swapped against the note. Pin 6 is GND, so with the LED on pin 7 a 6–7 short would read Start; with the swap, only a 7–8 short reads Start, as today. The check agreed.
- **Placement:** there's room beside J402, J2102 and J2103. Near J701 there's room for **one** opto once R701, R702, R713, D725 and R715 (DNP) move. The second needs more moved. See the placement brief.

## 1. What changed, per channel

Every channel uses the same recipe: rail → 330R → BAS416 (reverse guard) → LTV-817S-TA1-C LED → cable pin. The contact returns to GND, a 100 nF sits at the cable pin for ESD, and the output resistor is 10k. The opto pinout is from its datasheet p.4: 1 anode, 2 cathode, 3 emitter, 4 collector.

| Channel | Before | Now | Released / idle state | Dark (no LED current) |
|---|---|---|---|---|
| **E-stop sense** (J701-5, return 6) | R713 10k in series, R714 100k pull-up to 3V3_PERIPH, C705, D720 zener | LED from 3V3_PERIPH: R713 is now the 330R, plus D726 and **U723**. Common emitter onto ESTOP_SENSE, **R714 10k** pull-up to 3V3_PERIPH, C705 stays. C742 100 nF at J701-5. **D720 removed** | Released (NC closed) = LED on = LOW, as before | **HIGH = pressed** |
| **Start** (J701-8, return J701-7) | R701 1k from 3V3 to pin 7, button to pin 8 = START_RAW, R702 100k | LED from always-on 3V3: R701 is now the 330R, plus D727 and **U724**. Emitter follower from 3V3 into START_RAW, **R702 10k** pull-down. D725 stays on the logic side, with **R769 now 330R** (was 1k). C743 at J701-8. **J701-7 = GND, J701-8 = LED** | Not pressed = LOW, pressed = HIGH, as before | **LOW = no Start** |
| **Start sense** (J402-1, J402-2 = GND) | R410 1k from 3V3, R411 100k, R412 10k to GPIO39 | LED from always-on 3V3: R410 is now the 330R, plus D404 and **U402**. Emitter follower into START_RAW2, **R411 10k** pull-down, R412 stays. C406 at J402-1 | As before (HIGH = pressed = wake) | **LOW = no wake** |
| **Bumper 1 / 2** (J2102-1 / J2103-1, pin 2 GND) | 10k pull-up, 10k series, 100 nF, BAT54S to MOD_3V3 | LED from MOD_3V3: R2149 / R2151 are now the 330R, plus D2132 / D2133 and **U2110 / U2111**. Common emitter onto N_BUMPn, **R2150 / R2152 = 10k pull-up** to MOD_3V3, C2119 / C2120 stay. C2125 / C2126 at the cable pin. **D2102, D2103 removed** | Not hit = LED on = LOW, as before | **HIGH = hit** |

- **REMOTE_START** (U501 P4 → R769 **330R** → D725 → START_RAW, R702 10k):
  - **Typical:** ~2.6 V.
  - **Worst case: ≥ 2.20 V** against U701's VIH of 2.0 V, crossed ≤ ~61 ms after P4 rises (Firmware holds ≥ 100 ms). The inputs: 3V3 at 3.2 V; the TCA's VOH drop of 13 mV; BAS416 VF 0.9 V max at 1 mA (Nexperia, p.2); resistors ±1.5 %; 1 µA of U701 leakage; C701 +10 %.
  - **The old 1k gave ~2.06 V and ~95 ms.**
  - A shortfall would mean no remote Start, never a false one.
  - `check_netlist` now computes this worst case from the netlist's R769 and R702 values and fails below VIH or past 100 ms.
- **The BAS416 datasheet** is now `Datasheets/Nexperia-BAS416-viaLCSC.pdf`, 199,861 bytes, logged in `Downloads.tsv`. Nexperia's own link refused the download (403), so it came through LCSC's copy of the same sheet.
- **CTR margin:**
  - **LED current:** 4.5 mA typical, 5.5 mA maximum, and **3.0 mA at datasheet worst** (BAS416 0.95 V at ~4 mA, between p.2's 0.9 V at 1 mA and 1.0 V at 10 mA; LED 1.25 V, EST).
  - **The rank-C floor governs:** 200 % × 0.85 × 0.70 (85 °C) × 0.5 (aging) = 60 % at 3.0 mA. That sinks 1.79 mA against the 0.33 mA a 10k needs, **×5**.
  - **The board's 10 % rule is met only at typical VF:** at datasheet worst it gives 0.30 mA (×0.91). A shortfall reads the safe state.
- **Dark current:** a hot worst case of ~20 µA (EST) into 10k is 0.2 V. A HIGH stays ≥ 3.0 V against the TCA's VIH of 2.38 V (0.7 × 3.4 V), and a LOW stays ≤ 0.2 V against the '123's VIL of 0.8 V. The opto datasheet gives no hot maximum: open item 66.
- **Not touched:** the contactor aux (J702-3/4, DNP), the charger (J801, U70x, the TLV7031 window, JP701/702/801), the wheel sensors and the e-stop loop (J701-1/3).

## 2. BOM, cost and area

| | Parts | Each (LCSC, 10 pcs, read 2026-12-30) | Per board |
|---|---|---|---|
| LTV-817S-TA1-C, C109227 (Basic, already U709/U715) | U402, U723, U724, U2110, U2111 | $0.0753 | $0.377 |
| BAS416, C89953 (already on the BOM) | D404, D726, D727, D2132, D2133 | $0.0366 | $0.183 |
| 100 nF 0603, C14663 (already on the BOM) | C406, C742, C743, C2125, C2126 | not priced (a fraction of a cent) | ~$0.01 (EST) |
| Resistors | none new. R713, R701, R410, R2149, R2151 and R769 become 330R (C23138); R714, R702 and R411 become 10k (C25804) | | $0 |
| Removed | D720 (BZT52C5V1), D2102 and D2103 (BAT54S) | not priced | small saving |
| **Total** | **+15 parts, −3 parts** | | **≈ $0.56 (EST)** |

- **No new BOM line, and none disappears:** BZT52C5V1 and BAT54S are still used elsewhere, so there's no JLCPCB line fee change.
- **Area:** each channel adds an opto (67.2 mm²), a SOD-323 (6.1 mm²) and a 0603 (4.3 mm²), about 78 mm²; five make ~388 mm². Taking out D720 (~11 mm²) and the two SOT-23s (~13 mm² each) leaves **~350 mm² net** (EST, courtyards), about 0.7 % of the board.

## 3. Parked current

- **The e-stop and bumper LEDs draw 0 parked:** 3V3_PERIPH and MOD_3V3 are off.
- **The two Start LEDs are on always-on 3V3 but draw only while Start is pressed.**
- **Dark current of the two Start optos** (3V3 into the 10k pull-downs): ~0 typically, ~6 µA hot worst on 3V3 (EST), ×0.19 = ~1.1 µA from the pack. The opto datasheet has no hot maximum, so `idle()`'s maximum column now carries the 6 µA estimate too.
- **The idle total from the pack** (`design_calcs.py`) is now **41.5 µA typ, 53.1–70.4 µA hot** (it was 52.7–69.2).
- **A fault state, accepted:** a held or stuck Start contact, a J701 7–8 short or a shorted C743 / C406 draws **~4.8 mA per contact parked**, ~0.9 mA from the pack. Before, it was ~33 µA.
- **Running loads:**
  - ESTOP: ~4.5 mA on 3V3_PERIPH while released.
  - Bumpers: ~4.8 mA each on MOD_3V3 while not hit, which makes MOD_3V3 ~16 mA (EST) against the Nucleo's 450 mA.
  - Start: ~4.8 mA on 3V3, only while pressed.

## 4. What each opto does and doesn't catch, said plainly

- **No galvanic separation, on any channel.** The LED loop is powered from our rail and returns to our GND, and so does every device on these cables. Separation would need an isolated supply for the LED side, which isn't costed.
- **What the opto does catch:**
  - **24 V on a signal cable pin:** the BAS416 (75 V) blocks it from the LED (VR 6 V) and from every logic input and rail. Before, a bumper miswire put ~2 mA into MOD_3V3 through the BAT54S.
  - **Noise:** each input is now a few-mA current loop, so µA-level pickup can't switch it.
  - **Every way the opto itself can fade or die is safe:** dead LED, worn CTR, open wire or unplugged connector.
- **What it doesn't catch:**
  - **ESD.** That's why each cable pin has a 100 nF.
  - **A shorted cable-pin 100 nF reads the unsafe state:** C742 (J701-5), C2125 or C2126 (bumpers) reads "released" or "not hit"; C743 or C406 is a stuck Start or a stuck wake.
    - This is the same class as a cable pin shorted to GND, or C705 / C2119 before.
    - But these caps sit at a connector, where mating forces crack MLCCs. The brief asks to keep them out of the flex zone.
  - **E-stop sense:** a cable short from J701-5 to pin 4 or 6 (both GND), or a collector-emitter short in U723, reads "released". The cable short did so before too. The e-stop loop still drops K1 regardless.
  - **Start:** a 7–8 short, a shorted C743 or a collector-emitter short in U724 is a stuck Start. U701's edge trigger allows one attempt only, as before, and parked it draws ~4.8 mA.
  - **24 V on J701-7 (GND), or on J701-8 while Start is pressed, is a short to GND,** the same as pins 2, 4 and 6.
    - The loop's own 24 V (a pin 1 or 3 wire in the wrong cavity, or a crushed cable) trips F102, a resettable PTC, which resets once the short is gone.
    - 24 V from any other harness is cleared by that source's own fuse through J701-7 and the board GND.
    - So J701-7 must be tied solidly into the GND pour.
  - **Start sense:** a collector-emitter short in U402, or a shorted C406, is a stuck wake. Start itself still needs U724.
  - **Bumpers:** a cable short from pin 1 to pin 2 (GND), a shorted C2125 / C2126, or a collector-emitter short in the opto reads "not hit", as before for the cable short.

## 5. Checks (logs in `Hardware/V1/Exports/RobotBoardV1-MainBoardOptoInputs2-2026-12-31-*`; the first pass's are `…-MainBoardOptoInputs-2026-12-31-*`)

- **check_netlist: 0 problems** (1,014 parts, 582 nets).
  - **`OPTO_IN` rules, per channel:**
    - a fitted LTV-817S;
    - the LED's cathode on the cable pin, and the contact's return on GND;
    - nothing on the cable pin but the LED, the connector and a 100 nF / ESD part to GND;
    - rail → 330R → BAS416 → LED on the stated rail;
    - a common-emitter or emitter-follower output;
    - **the fail-safe direction:** dark reads the safe state;
    - one 10k output pull.
  - **New after the check:** the REMOTE_START worst case, computed from R769 and R702 in the netlist, must reach VIH within 100 ms.
  - The Start-path and bumper rules follow the new topology.
- **test_pin_rules: 60 of 60 as expected** (49 before this branch; 11 new):
  - each channel's output pull flipped, so a dead opto would read the unsafe state;
  - the ESTOP LED fed from always-on 3V3;
  - the Start BAS416 bypassed;
  - the Start-sense pull-down back at 100k;
  - bumper 1's 100 nF removed;
  - bumper 2's pull-up moved onto the cable pin;
  - **R769 at 4.7k** (REMOTE_START worst case 1.53 V, below VIH).
- **ERC: 1**, the known U302/U303 tie.
- Everything ran at nice 20, one check at a time. The `.kicad_pcb` and `.kicad_pro` are unchanged.

## 6. Placement brief for the routing builder

These come from `python3 Scripts/opto_placement_brief.py RobotBoardV1.kicad_pcb`, which reads the board and writes nothing.

- **What "free" means:** no top-side or THT courtyard within 0.5 mm, and a full 1 mm from the edge. The check found the far edges had only 0.5 mm, and that's fixed.
- **Sizes:** the cluster is the opto plus the BAS416 and the 100 nF, with room to route, 15 × 10 mm (EST). The opto alone needs 13 × 6.5 mm.
- Coordinates are board mm. Every footprint is on the top side.
- None of the channel's existing resistors is on a cable net any more, so all of them are free to move.

| Channel | Sit beside | New parts | Suggested free area | Today's parts nearby |
|---|---|---|---|---|
| E-stop sense | J701 pin 5 (130.9, 200.1) | U723, D726, C742 | **None within 35 mm as placed.** **If R713, R714, R715 (DNP), D725, R701 and R702 move:** an opto fits at x 112.5–125.5, y 191.5–198, 6 mm from the pin. Otherwise the nearest is the opto alone at x 152.5–159.0, y 130.5–143.5 (61 mm) | R713 (330R, rail side) 3.6 mm from the pin; R714 / C705 by U501 at (176, 156) |
| Start | J701 pin 8 (121.9, 200.1) | U724, D727, C743 | **None within 35 mm as placed.** **If R701, R702, R713, D725 and R715 move:** an opto fits at x 109.5–122.5, y 191.5–198, 2 mm from the pin. Otherwise the nearest is the opto alone at x 51.5–64.5, y 191.5–198 (57 mm) | R701 (330R, rail side) and R702 (10k, START_RAW) 4–5 mm away; D725 (START_RAW) 4 mm; R703 at (133, 112) |
| Start sense | J402 pin 1 (240.1, 193.9) | U402, D404, C406 | **x 244.5–259.5, y 184.5–194.5**, 4 mm from the pin | R410 (330R) and R411 / R412 sit by the ESP32 at (185–196, 60–64), 140 mm away. Move R410 beside the opto; R411 / R412 can stay |
| Bumper 1 | J2102 pin 1 (309.9, 200.1) | U2110, D2132, C2125 | **x 304.5–314.5, y 181–196** (upright), 4 mm from the pin; includes D2102's spot | R2149 (330R) and R2150 (10k) 5 mm away; C2119 8 mm |
| Bumper 2 | J2103 pin 1 (322.9, 200.1) | U2111, D2133, C2126 | **x 329.5–344.5, y 197–207**, 7 mm from the pin; the opto alone at x 328–341, y 199.5–206 (the edge margin is now 1 mm) | R2151 / R2152 5 mm away; C2120 8 mm |

- **J701 has room for only one opto, not two.**
  - The two areas above overlap, and with those parts moved no 26.5 × 6.5 or 13 × 13.5 mm area fits within 35 mm.
  - So the second J701 opto needs more parts moved (D722, Q706 / Q707 next, which are in the safety chain), or it sits ~57–61 mm away.
  - If one goes far, still put its 100 nF at the pin.
  - A smaller package (SO-4, ~half the area) would fit both, but it's a new BOM line and isn't checked.
- **Keep each opto by its connector.** The cable nets (ESTOP_SNS_RAW, START_SUP, START_SUP2, BUMP1_IN, BUMP2_IN) can carry 24 V on a miswire, so keep them short, with 24 V-class clearance. The output nets are 3.3 V logic on a 10k and can run long.
- **Put each cable-pin 100 nF at its pin,** but out of the connector's flex zone, with its long axis parallel to the board edge.
- **Tie J701-7 (now GND, the Start return) into the GND pour** as solidly as pins 2, 4 and 6. It carries F102's trip current (≥ 4 A, more for ms) or another harness's fuse current.
- **Delete D720 (179.4, 161.6), D2102 (309.7, 196.5) and D2103 (322.7, 196.5),** and set R769 to 330R, when the board is updated from the schematic.
- **Until then, DRC's schematic parity** will list:
  - the 15 new parts and the 3 removed ones;
  - the changed values: the repurposed resistors and R769;
  - the changed nets: J701-7/8 and J402-2.

## 7. Files

- `Hardware/V1/Scripts/design.py`:
  - the channels, the burned designators and the sheet notes;
  - after the check: R769 330R, and the F102 and J701 notes.
- `Hardware/V1/Scripts/check_netlist.py`: the `OPTO_IN` rules, the REMOTE_START worst-case rule, and the updated Start and bumper rules.
- `Hardware/V1/Scripts/test_pin_rules.py`: 11 new cases.
- `Hardware/V1/Scripts/design_calcs.py`: `opto_inputs()` with the BAS416 datasheet figures, the idle line and its maximum column.
- `Hardware/V1/Scripts/safety_diagram.py`: labels.
- `Hardware/V1/Scripts/opto_placement_brief.py`: read-only; after the check, the edge margin is fixed and the movable-part search and layout notes are added.
- `Hardware/V1/README.md`: the "Opto inputs" section; the bumper row; the stuck-Start interlock; the changed designators; open items 22 and 34 (closed), 66 and 68 (open) and 67 (closed: accepted); a correction pointer at the old F102 nit.
- `Hardware/V1/DesignSpec-V1-Draft.md`: the GPIO39, J_STOP and ESTOP-clamp lines are marked superseded.
- `Jobs/2026-12-RobotBoard/Research/2026-12-30-OptoInputReview.md`: correction markers on F102.
- `Jobs/2026-12-RobotBoard/Datasheets/Nexperia-BAS416-viaLCSC.pdf`, plus its `Downloads.tsv` line.
- The regenerated `Esp32`, `SafetyChain`, `NucleoIo` and `PowerInput` sheets, and the exports above.

## 8. The lead's calls after the check (2026-12-31)

1. **F102 is a resettable PTC.** Item 67 is accepted with no new part: the only 24 V on J701 is pins 1 and 3, and 24 V from another harness is cleared by its own fuse. Still TO VERIFY with its datasheet: the 30 V rating against a 29.4 V pack and clamped transients.
2. **R769 is 330R,** using the BAS416's real worst-case VF, with a test that fails below VIH.
3. **The document fixes:** the 10 % CTR claim, the cable-pin caps, the stuck-Start current, DesignSpec, and the `idle()` maximum column.
4. **The placement brief:** the edge fix, the movable parts at J701, and the J701-7 GND tie.

*Not done, from the check's notes:* there's still no `pin_audit.py` row for the LTV-817S (pre-existing, now seven parts), and a D725 bypass is caught only by the pin-by-pin compare (pre-existing).
