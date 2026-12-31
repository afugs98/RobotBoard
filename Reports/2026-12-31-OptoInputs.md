# Opto inputs on the main board V1 (MainBoardOptoInputs)

*Schematic builder for ElectricalTeam, 2026-12-31. Branch MainBoardOptoInputs, from MainBoardRouteSmall at cff772c. Schematic and netlist only: **the `.kicad_pcb` is unchanged.** Design: `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/2026-12-30-OptoInputReview.md`, with the checker's fixes. First pass 01c8447. It was checked on 2026-12-31 (`Jobs/2026-12-RobotBoard/Reports/2026-12-31-CheckOptoInputs.md`) as **OK with fixes**; a0b9da1 has the fixes and the lead's calls (section 8). The re-check of a0b9da1 was **OK with fixes, nothing blocking the merge**; 05ffdb9 (MainBoardOptoInputs 3) has those fixes (section 9), 631ff5a (MainBoardOptoInputs 4) the lead's PTC follow-up (section 10), and this version (MainBoardOptoInputs 5) the lead's calls on that (section 11).*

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
- **Fixes after the re-check (section 9):**
  - **F102 is now a 60 V PTC,** C56705121 LUTE 1812L100/60GRW: 1.00 A hold, 1.80 A trip, 0.58 A hold at 70 °C against ~0.38 A of worst load (×1.5). It's the part F1501 already uses, so **same footprint, no new BOM line.** A rule pins F102 at ≥ 60 V. Its 10 A fault rating is a quarter of the old part's: open item 69.
  - **The REMOTE_START rule** reads R703 and C701 from the netlist too, and fails below 2.10 V or past 80 ms. The old 1k now fails both.
  - **J701:** U723 goes by J701, U724 ~57 mm away on the bottom edge, C743 at J701-8. No safety-chain part moves.
- **PTC follow-up (section 10):**
  - **F701 (precharge, on the pack) is now the 60 V C56705121 too,** same footprint. Its precharge pulse briefly exceeds the hot hold, but a trip there is fail-safe (the contactor stays open).
  - **F103 is not changed:** it also sees the pack, but a trip there can close the contactor onto an uncharged or shorted bus. Candidate LUTE 2920L200/60GR (2 A, 60 V, 2920): the lead's call, item 70.
  - **F102 options with ≥ 40 A fault current:** LUTE 2512L100/60QR (50 A, fits at F102's spot as a 2512) or Bel Fuse 0ZCF0100AF2A (100 A, 2920, needs re-placing). Not swapped: item 69.
- **The lead's calls on that (section 11):**
  - **F102 → LUTE 2512L100/60QR:** 1 A, 60 V, **50 A fault rating**; 2512, in F102's spot. Item 69 closed; the J701 short stays as a bring-up check.
  - **F103 fails safe:** the BUS_RDY tap (R772) now reads MOTOR_BUS_IN, the J102 side, so a tripped F103 keeps the contactor open. F103 → LUTE 2920L200/60GR (2 A, 60 V, 2920, ×1.14 at 70 °C).
  - **F702 sized:** LUTE 1812L020/60GR, 0.2 A, 60 V (×1.9 over the bleed at 70 °C).
  - The ≥ 60 V rule covers all four pack PTCs, plus ≥ 40 A on F102 and a rule on the BUS_RDY tap.
- **The re-check's fixes on that (section 12):**
  - **MOTOR_BUS_IN is in the Power netclass again:** the `.kicad_pro` pattern is now `MOTOR_BUS_IN` (R772 made it a global net), and a new rule checks every Power net by its full name and its exported class.
  - **R772 goes at the MOTOR_BUS_IN copper,** by J102-1 or F103-1; the long trace is the divided RDY_MB node.
  - **F1101 (tracker feed) → the 60 V 2920 C49326266**, ×1.58 at 70 °C. The PTC rule now finds every fuse on PACK_PROT / MOTOR_BUS* from the netlist (7 today).
  - **F102's bring-up short is stepped up to:** a bare pack short could reach ~250 A, five times its rating.
  - **R740 / R413: analysis only, not netted.** Recommended: leave both, plus one Firmware check. My earlier "U_CMP can't be reached" was wrong at worst case: corrected.
- **F103 is a one-time fuse (section 13, item 72):** Bel 0679L2000-01, 2 A fast-acting, 2410, 10 kA DC at 86 V; not at LCSC. Steady load ~5.3 mA; precharge ~51 % of rating. A rule requires ≥ 1 kA DC breaking.
- **Checks:** check_netlist 0 problems; test_pin_rules 75 of 75; ERC only the known U302/U303 tie.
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
  - **Worst case: ≥ 2.20 V** against U701's VIH of 2.0 V, crossed ≤ ~61 ms after P4 rises (Firmware holds ≥ 100 ms). The inputs: 3V3 at 3.2 V; the TCA's VOH drop of 13 mV; BAS416 VF 0.9 V max at 1 mA (Nexperia, printed p.3); resistors ±1.5 %; 1 µA of U701 leakage; C701 +10 %.
  - **The old 1k gave ~2.06 V and ~93 ms.**
  - A shortfall would mean no remote Start, never a false one.
  - `check_netlist` computes this worst case from the netlist's R769, R702, R703 and C701 values. Since the re-check it fails below **2.10 V** or past **80 ms** (margin on VIH 2.0 V and Firmware's 100 ms), so the old 1k fails.
- **The BAS416 datasheet** is now `Datasheets/Nexperia-BAS416-viaLCSC.pdf`, 199,861 bytes, logged in `Downloads.tsv`. Nexperia's own link refused the download (403), so it came through LCSC's copy of the same sheet.
- **CTR margin:**
  - **LED current:** 4.5 mA typical, 5.5 mA maximum, and **3.0 mA at datasheet worst** (BAS416 0.95 V at ~4 mA, between p.3's 0.9 V at 1 mA and 1.0 V at 10 mA; LED 1.25 V, EST).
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

## 5. Checks (logs in `Hardware/V1/Exports/RobotBoardV1-MainBoardOptoInputs7-2026-12-31-*`; 9a56599's are `…-MainBoardOptoInputs6-…`, 7732b9b's are `…-MainBoardOptoInputs5-…`, 631ff5a's are `…-MainBoardOptoInputs4-…`, 05ffdb9's `…-MainBoardOptoInputs3-…`, a0b9da1's `…-MainBoardOptoInputs2-…`, the first pass's `…-MainBoardOptoInputs-2026-12-31-*`)

- **check_netlist: 0 problems** (1,014 parts, 582 nets).
  - **`OPTO_IN` rules, per channel:**
    - a fitted LTV-817S;
    - the LED's cathode on the cable pin, and the contact's return on GND;
    - nothing on the cable pin but the LED, the connector and a 100 nF / ESD part to GND;
    - rail → 330R → BAS416 → LED on the stated rail;
    - a common-emitter or emitter-follower output;
    - **the fail-safe direction:** dark reads the safe state;
    - one 10k output pull.
  - **New after the check, tightened after the re-check:** the REMOTE_START worst case, computed from R769, R702, R703 and C701 in the netlist, must reach 2.10 V and cross VIH within 80 ms.
  - **New after the re-check, extended in the follow-ups:** F_SAFETY (F102), F_PRE (F701), F_MBUS (F103) and PTC_DIS (F702) must be rated ≥ 60 V, and F102 ≥ 40 A fault current. The ratings come from a table of LCSC codes with a datasheet on file (`PTC_RATING`); an unknown code fails.
  - **New in MainBoardOptoInputs 5:** the BUS_RDY tap must come from MOTOR_BUS_IN (J102 side of F103), with nothing from the board-side MOTOR_BUS reaching RDY_MB.
  - **New in MainBoardOptoInputs 6:** the PTC rule finds every fuse on PACK_PROT / MOTOR_BUS / MOTOR_BUS_IN from the netlist (≥ 60 V; F2001 ≥ 41 V); every Power net must match a Power netclass pattern by its full name and export as Power.
  - The Start-path and bumper rules follow the new topology.
- **test_pin_rules: 75 of 75 as expected** (49 before this branch; 26 new):
  - each channel's output pull flipped, so a dead opto would read the unsafe state;
  - the ESTOP LED fed from always-on 3V3;
  - the Start BAS416 bypassed;
  - the Start-sense pull-down back at 100k;
  - bumper 1's 100 nF removed;
  - bumper 2's pull-up moved onto the cable pin;
  - **R769 at 4.7k** (REMOTE_START worst case 1.53 V, below 2.10 V);
  - **R769 back at the old 1k** (2.06 V and ~93 ms: fails both limits);
  - **C701 at 4.7 µF** (the timing branch: VIH after ~129 ms);
  - **F102 back on the 30 V C960026,** and F102 on a code with no rating on file;
  - **F701 back on the 30 V C960026** (follow-up);
  - F102 back on the 10 A 1812 part, F103 back on the 30 V part, F702 with no code, and the BUS_RDY tap back on the board-side MOTOR_BUS (MainBoardOptoInputs 5);
  - F1101 back on the 30 V part, F2001 on a 30 V part, F2002 moved onto PACK_PROT (found by net), MOTOR_BUS_IN with a sheet-local name, and MOTOR_BUS_IN exported as Default (MainBoardOptoInputs 6);
  - F103 back on the PTC C49326266, no breaking capacity (MainBoardOptoInputs 7).
- **ERC: 1**, the known U302/U303 tie.
- Also run: `design_calcs.py` (`f102_hold()` now covers F102, F701, F103, F702 and the moved BUS_RDY tap), `safety_diagram.py` (0 problems) and the placement brief. Everything ran at nice 20, one check at a time. The `.kicad_pcb` and `.kicad_pro` are unchanged.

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

- **J701 has room for only one opto, not two.** With R701, R702, R713, D725 and R715 moved, no 26.5 × 6.5 or 13 × 13.5 mm area fits within 35 mm.
- **The assignment at J701 (the lead's call after the re-check):** no safety-chain part moves, and no new BOM line. The brief prints this as "Assignment at J701".
  - **U723 (e-stop sense)** with D726 and R713 goes in the free slot by J701: **x 112.5–125.5, y 191.5–198**, 5.8 mm from J701-5. D725, R701 and R702 move out of it; the brief reads their board nets (RS_D / START_RAW, 3V3 / START_SUP, GND / START_RAW) and none is in the safety chain. R715 (DNP) isn't in the slot and stays.
  - **U724 (Start)** with D727, R701 and R702 goes **~57 mm away on the bottom edge: x 51.5–64.5, y 191.5–198**, free today. START_SUP runs along the edge to the LED cathode (U724 pin 2), with 24 V-class clearance, away from the 3.3 V logic it passes, and clear of J701's flex zone. START_RAW then runs back to R703 and D725 as a 3.3 V net.
  - **C743 stays at J701-8:** the nearest free 0603 spot with U723 placed is x 126–129, y 194–196, 5.8 mm from the pin. START_SUP should leave for U724 only after it.
  - **C742** at J701-5: x 126.5–129.5, y 196–198, 2.5 mm from the pin.
  - **F701 and F702 keep their 1812 footprint.**
  - **Footprint changes (MainBoardOptoInputs 5):** F102 is now a **2512**: free room x 139–147, y 192.5–196.5 covers its spot at (143.0, 195.25), clear of U723, C742 and C743. F103 is now a **2920**: free room x 56.5–66, y 132–138 covers its spot at (66.0, 138.0). Re-place each in its own spot.
  - **Net change:** R772 pin 1 moves to MOTOR_BUS_IN. R772 sits at (157.0, 184.8), ~58 mm from J102-1 (101.1, 200.1). Run a thin µA sense trace from the J102-1 / F103-1 copper with 24 V-class clearance, never from the board-side MOTOR_BUS.
  - A smaller package (SO-4, ~half the area) would fit both optos at J701, but it's a new BOM line and isn't checked.
- **Keep each opto by its connector.** The cable nets (ESTOP_SNS_RAW, START_SUP, START_SUP2, BUMP1_IN, BUMP2_IN) can carry 24 V on a miswire, so keep them short, with 24 V-class clearance. The output nets are 3.3 V logic on a 10k and can run long.
- **Put each cable-pin 100 nF at its pin,** but out of the connector's flex zone, with its long axis parallel to the board edge.
- **Tie J701-7 (now GND, the Start return) into the GND pour** as solidly as pins 2, 4 and 6. It carries F102's fault current (1.8 A trip, up to its 10 A rating for ≤ 0.3 s) or another harness's fuse current.
- **Delete D720 (179.4, 161.6), D2102 (309.7, 196.5) and D2103 (322.7, 196.5),** and set R769 to 330R, when the board is updated from the schematic.
- **Until then, DRC's schematic parity** will list:
  - the 15 new parts and the 3 removed ones;
  - the changed values: the repurposed resistors and R769;
  - the changed nets: J701-7/8 and J402-2.

## 7. Files

- `Hardware/V1/Scripts/design.py`:
  - the channels, the burned designators and the sheet notes;
  - after the check: R769 330R, and the F102 and J701 notes;
  - after the re-check: F102 is the 60 V PTC C56705121 (value 1A, same F1812 footprint).
- `Hardware/V1/Scripts/check_netlist.py`: the `OPTO_IN` rules, the REMOTE_START worst-case rule (the RC from the netlist and the 2.10 V / 80 ms margin since the re-check), the F_SAFETY ≥ 60 V rule, and the updated Start and bumper rules.
- `Hardware/V1/Scripts/test_pin_rules.py`: 15 new cases (4 after the re-check).
- `Hardware/V1/Scripts/design_calcs.py`: `opto_inputs()` with the BAS416 datasheet figures (printed p.3), the idle line and its maximum column; `f102_hold()`.
- `Hardware/V1/Scripts/safety_diagram.py`: labels (F102 1 A 60 V PTC).
- `Hardware/V1/Scripts/opto_placement_brief.py`: read-only; after the check, the edge margin is fixed and the movable-part search and layout notes are added; after the re-check, the J701 assignment.
- `Hardware/V1/README.md`: the "Opto inputs" section; the bumper row; the stuck-Start interlock; the changed designators; open items 22 and 34 (closed), 66, 68 and 69 (open) and 67 (closed: accepted); a correction pointer at the old F102 nit; the F102 bullet.
- `Hardware/V1/DesignSpec-V1-Draft.md`: the GPIO39, J_STOP and ESTOP-clamp lines are marked superseded; item 14 (F102) has a correction marker.
- `Jobs/2026-12-RobotBoard/Research/2026-12-30-OptoInputReview.md`: correction markers on F102.
- `Jobs/2026-12-RobotBoard/Datasheets/Nexperia-BAS416-viaLCSC.pdf` and `LUTE-1812L-viaLCSC.pdf` (456,090 bytes, from LCSC's datasheet link for C56705121); in the follow-up `LUTE-2512L-viaLCSC.pdf` (1,068,143), `BelFuse-0ZCF-viaLCSC.pdf` (565,584; Bel's own sheet, Rev. Apr2023) and `LUTE-2920L-viaLCSC.pdf` (1,125,489). Each has its `Downloads.tsv` line.
- The regenerated `Esp32`, `SafetyChain`, `NucleoIo` and `PowerInput` sheets, and the exports above.

## 8. The lead's calls after the check (2026-12-31)

1. **F102 is a resettable PTC.** Item 67 is accepted with no new part: the only 24 V on J701 is pins 1 and 3, and 24 V from another harness is cleared by its own fuse. ~~Still TO VERIFY with its datasheet: the 30 V rating against a 29.4 V pack and clamped transients.~~ Settled by the re-check: F102 becomes a 60 V part (section 9).
2. **R769 is 330R,** using the BAS416's real worst-case VF, with a test that fails below VIH.
3. **The document fixes:** the 10 % CTR claim, the cable-pin caps, the stuck-Start current, DesignSpec, and the `idle()` maximum column.
4. **The placement brief:** the edge fix, the movable parts at J701, and the J701-7 GND tie.

*Not done, from the check's notes:* there's still no `pin_audit.py` row for the LTV-817S (pre-existing, now seven parts), and a D725 bypass is caught only by the pin-by-pin compare (pre-existing).

## 9. The lead's calls after the re-check of a0b9da1 (2026-12-31)

1. **The REMOTE_START rule** reads R703 and C701 from the netlist (by net: the one resistor START_RAW → START_DB, the caps START_DB → GND) and fails below **2.10 V** worst or past **80 ms**. Today: 2.20 V, ~61 ms. Must-fail cases: R769 at 1k (2.06 V, ~93 ms) and C701 at 4.7 µF (~129 ms).
2. **F102 → C56705121 LUTE 1812L100/60GRW,** a resettable PTC rated 60 V.
   - **Datasheet** (`Datasheets/LUTE-1812L-viaLCSC.pdf`, 1 page, logged): 1.00 A hold and 1.80 A trip at 25 °C; 60 V max; 10 A max fault current; ≤ 0.30 s to trip at 8 A; R1max 0.35 Ω. Hold derates to 0.65 A at 60 °C, 0.58 A at 70 °C, 0.46 A at 85 °C.
   - **Load,** from design.py (everything on SAFETY_24V, STOP_RET and CHAIN_K), at 29.4 V with cold coils: the contactor coil ~340 mA (0.25 A nominal, TO VERIFY, LEV100 sheet unread); K1's coil 28 mA; the TRIP_A and ARM_A LEDs, the coil-sense opto string, DZ_CON_G and the dividers ~11 mA. **~0.38 A worst: ×1.5 at 70 °C, ×1.2 at 85 °C** (`design_calcs.py`, `f102_hold()`). Precharge is on F701; SW_24V is fed by Q_SW24 from PACK_PROT, not this fuse.
   - **In stock** at LCSC (1,480 on 2026-12-31) and already on this board as F1501 (F_MOD), so **no new BOM line and the same F1812 footprint.** Nothing to re-place.
   - **`check_netlist` pins F102 at ≥ 60 V** by its LCSC code, with two must-fail cases.
   - **Watch (open item 69):** the 10 A fault rating is a quarter of the old part's 40 A. A hard J_STOP short from the pack is limited only by wiring and F101 (15 A), so it can exceed 10 A for the ≤ 0.3 s before the PTC trips. A PTC that fails open drops K1 (safe). Bench a J701-1-to-GND short on the first board, or take a stocked 60 V 2920 part with a higher fault rating if the lead prefers. I couldn't search LCSC's catalog from here, only look up known codes.
   - **Not changed:** F103 (MOTOR_BUS) and F701 (precharge) still use the 30 V C960026, with the same 30 V vs 29.4 V question.
3. **The second J701 opto:** U723 by J701, U724 ~57 mm away on the bottom edge, C743 at J701-8; no safety-chain moves, no new BOM line (section 6).
4. **Small fixes:** DesignSpec item 14 (F102) has a correction marker; the BAS416 VF citations now say printed p.3 ("3 / 10") in `design_calcs.py`, `check_netlist.py`, the README and this report.

## 10. The lead's PTC follow-up (2026-12-31)

1. **F701 and F103 both see the pack.** F701 sits on PACK_PROT. F103 is the pack through the contactor, plus regen up to the SMBJ33A's clamp. Tripped, either one has the whole voltage across it. Both carry the precharge current: ~1.0 A peak at 29.4 V through R_PRE 27R (two ~1 V diodes), τ 0.23 s, and 1.0 A for the whole 2.21 s window into a dead-short bus. The C56705121's hold is 0.58 A at 70 °C, so **its hold doesn't cover the peak in either place.** What a trip does decides it:
   - **F701 → C56705121 (done).** It has no steady load. The peak sits above the hot hold for ~0.13 s, so a trip is unlikely, but the datasheet has no trip curve to prove it (EST). **A trip is fail-safe:** precharge stops, BUS_RDY never rises (the contactor closes only at ≥ ~85 % of CHAIN_K), and the contactor stays open. Into a dead-short bus it may trip, which spares R_PRE. **Bench:** precharge the full bus at 70 °C ambient with no trip. Same 1812 footprint, no new BOM line. `check_netlist` now holds F_SAFETY and F_PRE at ≥ 60 V; must-fail case: F701 back on C960026.
   - **F103 is left on C960026 (30 V) and flagged, open item 70.** **A trip there is not fail-safe.** U_BUS_RDY senses the board-side MOTOR_BUS, downstream of F103. With F103 tripped, the precharge current charges only the board side, BUS_RDY rises, and the contactor closes onto an uncharged bus, or onto the dead short. So F103 needs a hold above ~1.0 A when hot. **Candidate: LUTE 2920L200/60GR, C49326266** (15,305 in stock): 2.00 A hold, 4.00 A trip, 60 V, 40 A, ≤ 4.5 s at 8 A; 1.16 A at 70 °C (×1.14 the peak), 0.90 A at 85 °C (below it). It means a **2920 footprint** (room at F103's spot, per the brief) and a new BOM line, so it's the lead's call. Either way, a review point: any F103 trip during precharge fools BUS_RDY. F103 isn't in the ≥ 60 V rule yet: add `F_MBUS` to `PTC_60V_ROLES` when it changes.
   - Also seen, not changed: PTC_DIS (F702, the bleed fuse) is "0.1A 35V (TO SIZE)" on the same bus.
2. **F102's fault rating (item 69).** LCSC's catalog (searched through JLCPCB's parts search, then LCSC's own part pages) has no 1812 part at 60 V with ≥ 40 A above 0.75 A hold. That's ×1.1 hot, too thin. Found, with datasheets:
   - **(a) LUTE 2512L100/60QR, C41414038** (14,180 in stock): 1.00 A hold, 1.80 A trip (as today), 60 V, **50 A**, ≤ 0.5 s at 8 A, 0.54 A at 70 °C (×1.42 the 0.38 A load), 0.50 A at 85 °C (×1.32). Footprint **1812 → 2512** (Fuse_2512_6332Metric), which **fits at F102's current spot.** My pick, as the smallest change.
   - **(b) Bel Fuse 0ZCF0100AF2A, C3202936** (8,179): 1.00 A hold, 2.00 A trip, 60 V, **100 A**, ≤ 0.5 s at 8 A, 0.56 A at 70 °C (×1.47), 0.43 A at 85 °C (×1.13). AEC-Q, UL and TÜV. Footprint **2920** (Fuse_2920_7451Metric; Bel's pads 2.30 × 5.60 mm with a 5.10 mm gap). There's no free 9.2 × 6.0 mm area within 20 mm of F102 today, so it needs re-placing near J701.
   - (c) LUTE 2920L100/60GRL, C18198350: 1.10 A, 2.20 A trip, 60 V, 40 A, 0.64 A at 70 °C; 2920.
   - **Not swapped**, as asked. `PTC_VMAX` already carries their 60 V ratings, so a swap passes the rule once the LCSC code changes.
   - **If F102 stays,** the first-board bench test: short J701-1 to GND from a charged pack, at room temperature and hot. It must show the peak current (near or within the 10 A rating), that F102 trips and K1 drops, that F102 doesn't smoke or crack, and that it then resets to ≤ 0.35 Ω (R1max) and holds the stop loop again. Repeat a few times.

## 11. The lead's calls on the PTC follow-up (MainBoardOptoInputs 5, 2026-12-31)

1. **F102 → C41414038 LUTE 2512L100/60QR,** in place.
   - 1.00 A hold and 1.80 A trip, as before; 60 V; **50 A fault rating**; ≤ 0.5 s at 8 A (`LUTE-2512L-viaLCSC.pdf` p.1). 0.54 A at 70 °C (×1.42 the 0.38 A load), 0.50 A at 85 °C (×1.32) (p.3).
   - 2512 footprint, placed in F102's spot. New BOM line.
   - `check_netlist` keeps ≥ 60 V and adds a ≥ 40 A fault rating for F_SAFETY. Must-fail case: F102 back on the 10 A 1812 part.
   - Item 69 is closed as "fault rating 50 A, datasheet". The J701-1 short stays as a bring-up check (item 69).
   - The Owner's pages say "1 A, 60 V": still true.
2. **F103 fails safe.**
   - **(a) The sense first:** R772 (R_RDY_MB_TOP) pin 1 moves from the board-side MOTOR_BUS to **MOTOR_BUS_IN** (J102 side of F103). It was clean: one pin, one net.
     - **Netlist diff** against MainBoardOptoInputs4, all of it (`Exports/…-MainBoardOptoInputs5-2026-12-31-netlist_diff.txt`):
       ```
       part F102: 1A, Fuse_1812_4532Metric, C56705121 -> 1A, Fuse_2512_6332Metric, C41414038
       part F103: 2A, Fuse_1812_4532Metric, C960026   -> 2A, Fuse_2920_7451Metric, C49326266
       part F702: PTC 0.1A 35V (TO SIZE), Fuse_1812_4532Metric, unknown -> PTC 0.2A 60V, Fuse_1812_4532Metric, C20608683
       pin R772-1: MOTOR_BUS -> MOTOR_BUS_IN
       ```
     - **What it does:** with F103 tripped, precharge can charge only the board side. The real bus stays low, RDY_MB stays low, BUS_RDY never rises, and the contactor stays open. Before, the board side alone could close it.
     - **What it doesn't do:** with the J102 wire open and F103 intact, MOTOR_BUS_IN still follows the board side through F103, as before.
     - **Timing and threshold:** the divider ratio (R772 / R773, 1M / 64.9k, 0.1 %), the hysteresis (R776 4.7M) and the pull-down (R777) are unchanged. At the 85.4 % crossing, 35–107 mA flows (16–29.4 V pack). Across F103's ≤ 0.12 Ω that's ≤ 13 mV, so BUS_RDY rises ~1 ms later, against ~0.5–0.6 s to the crossing (`design_calcs.py`). The contactor waits for BUS_RDY anyway.
     - **What else uses MOTOR_BUS** (unchanged, still board side): D_PRE2 (the precharge feed), TVS_MBUS D103, PTC_DIS F702 and the bleed, U1201 (3V3_MOTOR) and C1201, R413 (MOTOR_POWER_SENSE to GPIO35), R740 (U_CMP and U_CMP_HOLD, the contactor-closed test for SW_24V), and R1707 / R1710 (sheet 17 senses). None of them can close the contactor. ~~U_CMP needs MOTOR_BUS within ~0.5 V of CHAIN_K, which precharge through two diodes can't reach, so a tripped F103 can't fake "contactor closed" for SW_24V either.~~ **Wrong at worst case; corrected in section 12.** MOTOR_BUS_IN now carries only J102-1, F103-1 and R772.
     - **New rule:** the tap must come from MOTOR_BUS_IN, and nothing from MOTOR_BUS may reach RDY_MB. Must-fail case: the tap moved back. R772's precision entry follows the new net.
     - **Layout:** R772 is at (157.0, 184.8), ~58 mm from J102-1. It needs a thin MOTOR_BUS_IN sense trace (brief). That's a net change for the finishing branch and the router run.
   - **(b) The part: F103 → C49326266 LUTE 2920L200/60GR** (`LUTE-2920L-viaLCSC.pdf`).
     - 2.00 A hold, 4.00 A trip, 60 V, 40 A, ≤ 4.5 s at 8 A.
     - **Against the precharge current** (~1.01 A peak at 29.4 V, τ 0.23 s; and 1.01 A for the 2.21 s window into a dead-short bus): ×1.97 at 25 °C, ×1.30 at 60 °C, **×1.14 at 70 °C (1.16 A)**, ×0.89 at 85 °C. At 85 °C it may trip on a dead-short bus, which is now safe.
     - 2920 footprint, placed in F103's spot. New BOM line.
3. **F702 (PTC_DIS) → C20608683 LUTE 1812L020/60GR** (`LUTE-1812L020-viaLCSC.pdf` p.2, p.8). It was "0.1A 35V (TO SIZE)" with no code.
   - 0.20 A hold, 0.40 A trip, 60 V, 40 A, ≤ 0.04 s at 8 A, 0.35–5 Ω.
   - **Load:** the bleed, 29.4 V / 470R = 63 mA. It's continuous with a welded contactor or Q726 open: ×3.2 at 25 °C, **×1.9 at 70 °C**, ×1.6 at 85 °C. A normal or stuck bleed never trips it; a shorted R_DIS or Q_DIS does. The drop is ≤ 0.3 V.
   - Same 1812 footprint. It came off `LCSC_TO_FIND`.
   - **The ≥ 60 V rule now covers F102, F701, F103 and F702.** Must-fail cases: F103 back on C960026; F702 with no code.
4. **Datasheet logged:** `LUTE-1812L020-viaLCSC.pdf`, 1,225,979 bytes, from LCSC's datasheet link for C20608683.
5. **Also seen, not changed:** F2001 (F_SENS, C19723490 LUTE 1812L110/48QR, 48 V) sits on PACK_PROT. 48 V clears the pack but not the SMCJ33A clamp (~53 V). It may be worth the same 60 V rule. *(Section 12: the rule now covers it, with a 41 V floor.)*

## 12. The re-check of 7732b9b: fixes and the R740 / R413 analysis (MainBoardOptoInputs 6, 2026-12-31)

*The check (`Jobs/2026-12-RobotBoard/Reports/2026-12-31-CheckOptoInputs.md`, "Re-check (7732b9b)") said OK with fixes. Logs: `Hardware/V1/Exports/RobotBoardV1-MainBoardOptoInputs6-2026-12-31-*`. Numbers: `design_calcs.py`, `bus_taps()`.*

### Fixes made

1. **Must-fix: MOTOR_BUS_IN is in the Power netclass again.**
   - R772 reaches MOTOR_BUS_IN from sheet 7, so KiCad made it a global net, named `MOTOR_BUS_IN` with no sheet path. The `.kicad_pro` pattern `/1. Pack input and protection/MOTOR_BUS_IN` stopped matching, and 7732b9b's export put the net in the Default class.
   - The pattern is now `MOTOR_BUS_IN`; `MOTOR_BUS` is kept. The new export shows `(class "Power")` for both. That one line is the only `.kicad_pro` change.
   - `build_layout.py` writes these patterns from the netlist's full names, so a future run there gets it right on its own.
   - **New rule:** every net in `layout_placement.POWER_NETS` must match a Power pattern by its full netlist name, and must export as class Power (KiCad's own match). Must-fail cases: MOTOR_BUS_IN given a sheet-local name, and MOTOR_BUS_IN exported as Default (7732b9b's state). The rule fails on 7732b9b's netlist, as it should.
2. **R772's placement (brief):** put R772 at the MOTOR_BUS_IN copper, by J102-1 or F103-1, with a short stub. The brief prints the nearest free 0603 spot at each, and how far RDY_MB then runs to U720. Route the divided RDY_MB node (61 kΩ source; ~30 µA into a short). C738 and R773 stay at U720. There's no long MOTOR_BUS_IN trace.
3. **F1101 (F_TRK) → C49326266 LUTE 2920L200/60GR** (was the 30 V C48985875).
   - Load: U_TRK_BUCK at its 2 A output limit, 5 V, 85 % (EST): **0.74 A in at 16 V**, 0.40 A at 29.4 V. Hold 1.16 A at 70 °C and 0.90 A at 85 °C: **×1.58 / ×1.22**.
   - No 60 V 1812 on file holds it: the best, 1812L100/60GRW, holds 0.58 A at 70 °C.
   - Footprint 1812 → 2920, in F1101's own spot (brief). Same BOM line as F103.
4. **The ≥ 60 V rule now finds its fuses from the netlist:** every F-part with a pin on PACK_PROT, MOTOR_BUS or MOTOR_BUS_IN. Today that's F102, F103, F701, F702, F1101, F1501 and F2001.
   - **Floors:** 60 V everywhere except **F2001 (F_SENS) at 41 V**, above the SMCJ33A's 40.6 V VBR max (the checker's call). F2001 is a 48 V part, and it isn't on the safety chain.
   - C19723490's rating (48 V, 40 A) now comes from the 1812L family table in `LUTE-1812L020-viaLCSC.pdf`.
   - A guard fails if any of the seven named roles drops off those nets, so a renamed net can't empty the rule.
   - Fault current is pinned only for F_SAFETY. **F1501 (F_MOD) has only 10 A**, ahead of a buck's input MLCCs; noted, not changed.
   - Must-fail cases: F1101 back on the 30 V part; F2001 on a 30 V part; F2002 (on no list) moved onto PACK_PROT, which shows the rule finds fuses by net.
5. **Stale notes:** item 68 and the brief now give F102's 2512, F103's and F1101's 2920, R772's re-net and placement, and MOTOR_BUS_IN's rename and netclass. The brief's J701-7 note now gives F102's real figures (1.8 A trip, ≤ 0.5 s at 8 A, 50 A rating) and the ~250 A prospective short.
6. **F102's bring-up short is stepped up to** (item 69, F102's note):
   1. a current-limited bench supply;
   2. then the pack through ~0.5 Ω (~50 A, the rating), recording the peak;
   3. then measure the real loop and work out the bare-short peak before trying one. A bare pack short could reach ~250 A (loop ~0.11 Ω, EST). If the real figure is over 50 A, stop and bring it to the lead.
   - J701-7's GND path carries the same pulse. F101 (15 A ATO) is the backstop.

### Corrections

- **"Nothing on the board side can fake 'contactor closed'" was wrong at worst case.**
  - At the end of a precharge the two diodes carry ~1 mA and drop only ~0.8–1.0 V (EST). U707's ON threshold at 29.4 V can be as low as CHAIN_K − 1.02 V. So CMP_ON can read "closed" with the contactor open.
  - **What it can and can't start:** see the analysis below.
- **The checker's "an unplugged J102 now keeps BUS_RDY low" holds only with F103 open.**
  - With F103 intact, R772 sees the board side through F103 (0.02–0.12 Ω). So with J102 unplugged, precharge charges MOTOR_BUS_IN with the board side, BUS_RDY rises as usual, and the contactor closes onto the unprecharged motor bus.
  - That's pre-existing, the same as before the tap move, and the move doesn't change it. My earlier wording stands. The Firmware check below catches it.

### Analysis, not netted: R740 and R413 on MOTOR_BUS_IN? (the lead's call)

**(a) What each one feeds (design.py):**
- **R740** (R_MB_TOP, 1M / R741 64.9k → MB_DIV) feeds:
  - **U707** CMP_ON: MOTOR_BUS > CHAIN_K − ~0.6 V at 29.4 V;
  - **U711** CMP_HOLD: > 60.5 % CHAIN_K;
  - then U712: MB_CMP = CMP_ON OR (CMP_HOLD AND SW_EN), through R_SEL_CMP to MB_SEL;
  - then SW_EN = SW_DLY AND MB_SEL, which turns on SW_24V (the brakes and the pump).
- **R413** (140k / R414 10k → MOTOR_POWER_SENSE, ÷15) feeds:
  - **ESP32 GPIO35**: rule 9's bus check and the weld check;
  - through LNK_MB_B and R1521, **M_MB** on CN9-3 (the M4's PC0): Firmware's `WeldedContactorCheck` rules 1 and 4.
- **R1707** (LB_DIV → U1704) makes **BUS_GOOD_FAST**: DRV_RUN, the DIR and DSE gates, and weld rule 2. **R1710** (MB5_DIV → U1705) makes **MB_GT5**, the trip-latch clear.
- **SW_24V itself is fed from PACK_PROT** (Q_SW24), not from the motor bus.

**(b) Motor-side decay with the contactor open:**
- **With F103 intact (the normal case), the bleed reaches the drivers' caps through F103.** F103 is 0.02–0.12 Ω against R_DIS's 470 Ω, so τ = 3.3 s nominal, 4.2 s worst (7.04 mF +20 %, 470 Ω +5 %), as Firmware assumes.
  - Board side and motor side read within ~10 mV (62 mA × 0.12 Ω), whichever net a tap is on.
  - **So Firmware's 250 ms / 2 s timings hold in every option below.**
- **With F103 open, the bleed (on the board side) can't reach them.** Only the taps on MOTOR_BUS_IN and the drivers' own standby draw discharge them:
  - R772/R773 alone (today): τ ≈ 2.1 h;
  - with R740 and R413 moved there too: τ ≈ 14 min.
- **The MDDS30's input capacitance and idle current aren't documented.** Cytron's user's manual Rev 1.11 (already in `Datasheets/`) gives only 7–35 V and the current ratings. The power boards' standby draw is open item 52 (to measure).
- **The bleed could move to the motor side** (F702 pin 1 → MOTOR_BUS_IN), and then it would work with F103 open. The cost:
  - F702's 40 A fault rating becomes the only fuse between the contactor-fed bus and a shorted Q_DIS or R_DIS, with no F103 ahead of it;
  - F702 would have to be placed at the MOTOR_BUS_IN copper.
  - With F103 intact, it behaves the same as today.

**(c) The options, with F103 open** (they're all the same with F103 intact):

| Option | False "closed" (SW_24V with the contactor open) | Weld detection | Firmware changes |
|---|---|---|---|
| **1. Leave both** (today) | **At arm:** CMP_ON may read "closed" during precharge. But SW_24V's delay starts only when PRE_WIN ends, which also stops precharge, and the board side (~0.15 µF on ~107 kΩ) then falls below 60.5 % in ~8 ms and is at ~2.4 V by the delay's 40 ms minimum. **So SW_24V can't come on.** **Mid-run F103 open:** the board side collapses, so SW_24V drops (brakes on) and BUS_GOOD_FAST drops (drivers stop). That's a fail-safe stop. | No false weld: the board side bleeds at once. A weld plus F103 open (a double fault) goes unreported; SW_24V can't come on then either. | None needed. **Add rule 9's upper bound** (below), which catches F103 open and J102 unplugged at arm. |
| **2. Move both, and the bleed to the motor side** | At arm: none. **Mid-run F103 open:** SW_24V stays on (the contactor really is closed) while BUS_GOOD_FAST (R1707, board side) drops and the drivers stop. Firmware must apply the brakes on BUS_GOOD_FAST low. | No false weld: the bleed reaches the motor side. A real weld is seen. | Rule 9 now fails at 0.3 s for F103 open (better diagnosis). New: BUS_GOOD_FAST low with M_MB ≥ 13 V means F103 open. Timings unchanged. Layout: R740, R413 and F702 move to the MOTOR_BUS_IN copper. |
| **3. Move both, bleed stays** | As option 2. | **After a run in which F103 opened: a false weld.** The motor side holds (τ ~14 min), so rule 1 latches at 2 s. That fails closed (no re-arm), but it's mislabeled, and Firmware's timings no longer hold in that case. | Tell "F103 open" from a weld (BUS_GOOD_FAST low with M_MB high). The 250 ms / 2 s timings don't apply with F103 open. |
| **4a. Move R740 only** | At arm: gains nothing (SW_24V already can't start). Mid-run: as option 2, so SW_24V stays on with the drivers stopped. | As option 1. | As option 2's brake rule. |
| **4b. Move R413 only** | As option 1. | As option 3: a false weld after a mid-run F103 open. Rule 9 fails for F103 open at arm. | As option 3. |

**Recommendation: option 1, leave both on MOTOR_BUS, and don't net anything.**
- With F103 intact (the normal case), every option reads the same.
- With F103 open, option 1 gives the fail-safe mid-run stop (SW_24V and the drivers both drop) and no false weld, and it needs no layout change.
- **Add one Firmware check to rule 9:** GPIO35 ≥ 70 % of PACK_SENSE 50 ms after K_BUF's edge (as Firmware sees it) means the bus caps aren't there (J102 unplugged or F103 open): drop the heartbeat, a failed arm.
  - A healthy precharge is ≤ ~40 % then (27 Ω −5 %, 7.04 mF −20 %, τ ≥ 0.144 s, allowing a 10 ms poll; EST). With J102 or F103 open, the board side alone charges in ~20 µs.
  - The contactor's 0.63 s minimum leaves room to drop K1 first.
- **Second choice: option 2,** if the lead wants weld detection to see the real bus even with F103 open.

**Separate, and independent of which side R740 taps: a contactor that fails to close.**
- If the coil, its wiring or the contacts are open while precharge fills the whole bus (F103 intact), the bus sits 0.8–1.0 V below the pack on 7 mF.
- It decays only slowly after PRE_WIN ends, so CMP_ON can read "closed" when SW_DLY rises at worst case (29.4 V, hot, tolerances stacked; EST). SW_24V then comes on, and CMP_HOLD keeps it on until the bus falls below 60.5 %.
- **Options for the lead:**
  - fit the contactor aux contact (R_SEL_AUX / CON_AUX, DNP today);
  - or a Firmware ratio check before any brake release: M_MB / M_PACK ≥ ~0.985 (precharged ≤ ~0.97 at 29.4 V). That needs the M4's ADC path to be good to ~±0.5 %, which isn't checked yet.
  - A third precharge diode doesn't work: at a 16 V pack it would leave the precharge under BUS_RDY's 85 %.
- Item 71.

### Also found, not changed

- **F103's 40 A fault rating** against a board-side short (D103, C1201, U1201) with the contactor closed. That short is fed by the pack through the contactor, possibly at F102's ~250 A class (EST, not measured). The breaker is the backstop. Measure the motor-bus loop at bring-up (item 72).

### Checks

- check_netlist **0 problems** (1,014 parts, 582 nets).
- test_pin_rules **74 of 74** (5 new).
- ERC **1**, the known U302/U303 tie.
- safety_diagram **0 problems**.
- design_calcs and the placement brief ran.
- Netlist diff against MainBoardOptoInputs5: F1101's value, footprint and LCSC only, no pin moves (`…-netlist_diff.txt`).
- The `.kicad_pcb` is unchanged. The `.kicad_pro` changes one pattern, on purpose.
- Everything ran at nice 20, one check at a time.

## 13. F103 becomes a one-time fuse (MainBoardOptoInputs 7, the lead's call on item 72, 2026-12-31)

*Research: `Jobs/2026-12-RobotBoard/Research/2026-12-31-F103Fuse.md`. Datasheet: `Datasheets/BelFuse-0679L-Series.pdf` (already logged; nothing new downloaded). Logs: `Hardware/V1/Exports/RobotBoardV1-MainBoardOptoInputs7-2026-12-31-*`.*

1. **The part: Bel Fuse 0679L2000-01.**
   - Ratings: 2 A fast-acting, 2410 ceramic SMD, 125 V AC/DC. **300 A DC at 125 V; 10 kA DC at 86 V** (p.1). 100 % for ≥ 4 h, 200 % in ≤ 5 s. 0.035 Ω cold, 0.24 V at 2 A, 0.48 W max (p.2).
   - **Why:** a board-side short (D103, C1201, U1201) with the contactor closed is fed by the pack through the contactor, possibly at F102's ~250 A class (EST), and F103 has to clear it. The PTC's 40 A fault rating wasn't enough.
   - **BOM:** value "2A fast 125V". The LCSC field reads "NOT AT LCSC: Bel Fuse 0679L2000-01 (…). JLC global sourcing or hand-fit (Owner's purchase)". The MPN is in that field. It's also in the README's sourcing notes (hand-fit list and BOM fixes).
   - **Footprint:** new project footprint `RobotBoardV1:Fuse_BelFuse_0679L_2410_6125Metric`. KiCad has no stock 2410 fuse.
     - Pads 1.96 × 3.15 mm with a 2.95 mm gap, from Bel's recommended pad layout (p.4), so the centres are ±2.455 mm. Body 6.10 × 2.54 mm. Courtyard = pads + 0.25 mm (7.38 × 3.66 mm).
     - `kicad-cli fp export svg` reads it without error.
   - **Placement brief:** F103's 2410 goes in its own spot. Bel rates the fuse on 1 oz copper, 5 mm wide (p.2), so give its pads that much copper. R772's search keeps clear of the new spot.
2. **F103's real load** (`design_calcs.py`, `f102_hold()`; everything on the board-side MOTOR_BUS in design.py):
   - **Steady, contactor closed: ~5.3 mA.**
     - Dividers: R413/R414 0.196 mA, R740/R741 0.028 mA, R1707/R1708 0.027 mA, R1710/R1711 0.024 mA.
     - U1201 (LM2936) and 3V3_MOTOR: ~5 mA, EST. That covers the two 1G240s, R1211, R1828/R1830 pulled low, and Iq.
     - D103 leakage: ~1 µA.
     - C1201: 0.
     - The precharge feed: ~0 once the bus is at the pack, and Q_PRE is off after PRE_WIN.
     - The bleed: off while CHAIN_K is live.
     - **That's 0.27 % of ~1.97 A at 70 °C** (EST, from the curve on p.3).
   - **Bound:** the LM2936 at its 50 mA rating plus a stuck-on bleed (63 mA) gives ~113 mA, 5.7 %.
   - **Precharge:** ~1.01 A for ≤ 2.21 s is ~51 % of 2 A (51.5 % of 1.97 A). The datasheet's no-blow floor is 100 % for 4 h.
   - **One transient goes through it:** regen into D103. It only happens with the pack cut off (contactor open, wheels driving the bus over ~37 V). A long clamp can blow F103: a service event, and fail-safe. Not quantified, because the drivers' regen isn't documented.
   - The F103 PTC hold checks are gone. The BUS_RDY tap figure uses the fuse's 0.035 Ω (≤ 4 mV now).
3. **Rules:**
   - The fuse rule still finds F103 by net, and holds it at ≥ 60 V. The rating is looked up by MPN when the LCSC field isn't a C-code: "0679L2000" is 125 V.
   - **New:** F_MBUS must break ≥ 1 kA DC (`FUSE_BREAK`: 10 kA at 86 V. EST: the 86 V rating is taken to cover 29.4 V; the sheet gives no 29 V figure, and a fuse clears more easily at a lower voltage). A PTC has no breaking-capacity figure, so it fails.
   - New must-fail case: F103 back on the PTC C49326266.
4. **Notes:**
   - README items 70 and 72 now give the new part and why.
   - **A blown F103 needs a replacement.** With F103 blown, precharge can't reach the motor bus, so the contactor can't close onto an uncharged bus (it may close onto one still charged, which is harmless); either way SW_24V and the drivers stay off, so nothing moves.
   - **Service with F103 blown:** the board's bleed doesn't reach the motor bus, which can stay charged (under 60 V) for hours, and the weld detection is blind. Meter the bus before touching it, and replace F103 before driving.
   - **Regen assumes the 24 V lead-acid pack, with no BMS.** If a lithium pack with a charge-refusing BMS is ever fitted, regen into a full pack can blow F103 through D103, and Firmware must taper regen above about 28.5 V first.
   - The BOM exporter (not written yet; README) must treat "NOT AT LCSC" like "HAND-FIT", never as a part code.
   - *Wording and service notes from the re-check of 420d28d (documents only). The F103 note in design.py still says "keeps the contactor open"; it changes with the next schematic build.*
   - Item 70's bench step is now "with F103 removed".
   - Item 71's analysis still applies to "F103 open". A blown F103 is that case, and it lasts until the fuse is replaced.
5. **Checks:**
   - check_netlist **0 problems**.
   - test_pin_rules **75 of 75**.
   - ERC **1**, the known U302/U303 tie.
   - safety_diagram **0 problems**.
   - design_calcs and the brief ran.
   - Netlist diff against MainBoardOptoInputs6: F103's value, footprint and LCSC only.
   - The `.kicad_pcb` is unchanged.
