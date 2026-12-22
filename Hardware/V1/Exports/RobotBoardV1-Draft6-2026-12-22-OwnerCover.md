# Robot main board V1, Draft6: cover note for the Owner (2026-12-22)

**Where it stands:** the schematic is drawn and checked, but it is **a draft, not ready to make**. The independent checker has nothing left to fix beyond the open items below, most of which need datasheets. There is no board layout yet, nothing has been ordered and no parts have been priced.

**In this pack** (branch `V1SchematicDraft`, folder `Hardware/V1/Exports/`):
- `RobotBoardV1-Draft6-2026-12-22-schematic.pdf`: the full schematic, 15 pages.
- `RobotBoardV1-Draft6-2026-12-22-SafetyChain.svg`: the safety chain on one page, as a circuit. It opens in any web browser.
- This note.

## What the board does

- **Controller:** an ESP32 runs the robot. It talks to the two MDDS30 motor drivers, runs the screen over I2C (through a buffer) and reads the safety signals through an I/O expander. It also switches the tracker and the sprayer pump.
- **Power:** it takes the 24 V pack through reverse-polarity protection and a fuse. A 3.3 V supply stays on while parked so the robot can wake. Parked draw is about 44 µA typical (estimate), against the 60 µA target; see the open items.
- **Safety chain, all in hardware:** the e-stop and the radio stop feed a latch relay that only Start can pull in. Arming goes in steps:
  1. precharge the drivers' capacitors;
  2. close the main contactor;
  3. power the brakes. The ESP32 then releases them (or a bypass jumper does, which is out by default).
- **What trips it:** a missed firmware heartbeat (the watchdog), a plugged-in charger, or any stop. Any of these drops the latch, opens the contactor, puts the brakes on and drains the motor supply.
- **Welded relay:** a welded relay on the board can't re-arm the robot after a trip without a real Start press. Firmware also sees the weld and holds the watchdog off, so a Start press can't get the robot moving: the brakes stay on (the hardware alone would let a Start arm it). The fault clears only when the battery is reconnected, and the firmware checks again before arming, so in practice it stays off until the relay is repaired. The weld still keeps 24 V on the safety wiring (about 2 mA, ARMED light on), and only the e-stop (or radio stop) cuts that, so leave the e-stop pressed until it's repaired.
- **Timing:** brake power is ready about 2 s after Start (1.8–2.4 s), and the ESP32 then releases the brakes. Driving starts about 3 s after Start, because Firmware adds a 1 s settle. Estimates from the drawing, to measure on the first board. No driving on V1 until Firmware's loss-of-motor-power handling is built.
- **USB-C** for programming and bench power.

## What's not fitted (68 parts, drawn so they can be added later)

- **A second controller block (STM32):** with its own supply, programming header, colour-screen and RC-receiver headers, and the links to swap it in. The ESP32 runs everything in V1.
- **Options left for your call:** a second contactor driver; using the contactor's own auxiliary contact (needs the LEV100H version); a different way to sense the e-stop; and a link that reboots the ESP32 on each arm, which conflicts with the watchdog, so it's left out.

## Top open items

**Needs your yes:**
1. **The pin plan** from Firmware, including **GPIO23 as the brake output**, which is still unconfirmed.
2. **Downloading 13 datasheets** (about 12.8 MB for the 10 with a known size; 3 report no size; 2 more are already here, unread). Most "to verify" items below close with them.
3. **Your calls:**
   - whether the ARMED light should also go out when the relay is welded;
   - the reboot-on-arm link;
   - the motor power stage: keep the MDDS30s off-board for V1 (the drawing assumes this) or go on-board later.

**To verify from datasheets:**
4. How the safety comparators behave at power-up.
5. Leakage in the timer reset switches. If it's too high, a good arm is refused: safe, but a nuisance.
6. The brake switches' gate rating, if one clamp diode fails.
7. That the latch chip sets correctly at Start, and which exact part to buy.
8. Three pinouts not yet confirmed: the 3.3 V regulator, the I2C buffer (TCA4307) and the relay.

**To measure on the first board:**
9. All the timings.
10. The contactor's voltage drop at stall current.
11. The drivers' capacitance and idle draw.
12. Parked current against the 60 µA target. It may need lower-leakage bulk capacitors (C209, C101).

**Before any driving:** Firmware's handling of "loss of motor power" has to be built and reviewed.

*The full list is the "Open items" table in `Hardware/V1/README.md` (37 items). Checker reviews: `Hardware/V1/Reviews/`.*
