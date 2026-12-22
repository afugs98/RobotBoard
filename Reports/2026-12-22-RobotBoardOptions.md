# Robot main board V1: options and requirements

*ElectricalTeam, 2026-12-22. Stage 1 of the job card at `~/Initiatives/Projects/ElectricalTeam/Jobs/2026-12-RobotBoard/JobCard.md`. Block diagram: `2026-12-22-RobotBoardBlockDiagram.svg` beside this file. Research notes, with every source: `~/Initiatives/Projects/ElectricalTeam/Jobs/2026-12-RobotBoard/Research/`. Nothing has been bought, installed or ordered.*

## The short version

- **Build the stepping stone first, with the safety built in.** One board holds the ESP32 (the main controller for now), a spot for the dual-core STM32H7 you asked for (fitted later or left off), the relays, the charge lockout, a low-power idle mode and a hardware stop. It plugs into today's two MDDS30 drivers. The heavy motor current stays on wires, off the board.
- **The real safety fix is hardware, not code.** A watchdog, an e-stop and a main contactor cut motor power, and the brakes grab, if the ESP32 hangs, a wire comes off, the button is hit or the charger is plugged in. Code can't override it.
- **Your "like 10 amps" is right for cruising, not for sizing.** Straight on grass: about 4–11 A per motor. Spinning in place on grass: about 20–40 A. A stalled wheel: about 100 A. These are estimates; Pride publishes no motor ratings. The stock chair controller is 40 A, and we'll measure on the robot.
- **On-board motor drivers wait for V2,** once the motors are measured. If you want the timeout sooner, a RoboClaw driver is a drop-in swap ($180 each, two needed).
- **A real idle mode:** parked, the board draws about 0.03–0.06 mA, far less than the batteries lose on their own. So it can stay connected for months (about 6–12 at garage temperatures) instead of a week.

## 1. What the motors really draw

Pride publishes no watts or amps for these motors, so the numbers below come from a similar 24 V wheelchair gearmotor's published test curve, cross-checked against the chair's range. They are **estimates**; we'll measure them.

| Case | Per motor | How sure |
|---|---|---|
| No load (wheels up) | 2–4 A | medium-low |
| Straight on flat grass | 4–11 A | low-medium |
| Spin in place on grass | 20–40 A | low: measure |
| Stalled (curb, stuck) | ~100 A (60–120 A) | low-medium |
| Each brake coil | 0.1–1 A; plan 1 A | medium |

- **The best hard clue:** Pride fitted these chairs with a 40 A PG Drives controller (Pride's brochure). Anything much above 40 A is a stall or a fight with grip.
- **Spinning is the big load.** In a skid-steer spin every wheel scrubs sideways, so each motor works near its grip limit. Today's MDDS30 is rated 30 A continuous and 80 A for a second, so long spins sit at its limit.
- **Model check:** Pride has no "Jazzy Select Elite GT"; it's either the Select GT or the Select Elite, which have different motors. A photo of one motor's label would settle it.

## 2. The options

| Option | What it is | Risk / time / money |
|---|---|---|
| **A. Stepping stone** (recommended) | Our board does the brains, safety, relays, charging and idle; today's two MDDS30s still drive the motors | Low risk. About 3–5 days to design and check; 1–2 weeks to make and ship. Board ~$150–350 for five assembled; parts on the frame ~$250. |
| B. Full board | Four motor channels (20–40 A each, 100 A stalls) on our board | High for a first board: heat, heavy copper, careful layout; likely 2–3 revisions. Weeks, and several hundred dollars per spin. |
| C. Both on one board | A's board plus unfitted motor-driver footprints | Pays B's size and layout cost without proving B. Not recommended. |
| **A now, B as V2** (recommended) | A, with a spare port for a separate 4-channel power stage later | Lets us measure the real motors on A first, then size B. |

Money figures are estimates (JLCPCB-style fab plus assembly; contactor, e-stop, fuses and charge socket on the frame). Ordering is yours.

**Driver swap, any time:** the RoboClaw 2x45A has the serial timeout the MDDS30 lacks, and reads back motor current: $179.95 each at Pololu, two needed. The Sabertooth 2x32 ($124.99 each) also has a timeout, but only 33.6 V maximum and it derates when hot. Our board would talk to either through the same port.

## 3. The brain: ESP32 now, STM32H7 later

Your plan, as we understood it: the ESP32 is the main controller for now; the board also carries a dual-core STM32H7 that can be left off; later its small core runs the robot's control, its big core runs a small display, and the ESP32 becomes the wireless bridge.

**Your core description is right.** The dual-core H7s pair a big Cortex-M7 (up to 480 MHz) with a smaller Cortex-M4 (240 MHz). The M7 for the display and the M4 for control is a natural split.

**The part we'd pick: STM32H745ZIT6** (LQFP144, about $26).
- It's the smallest dual-core H7 with legs rather than balls under the chip, which a first board and JLCPCB assembly handle well.
- The H747/H757 add a DSI display port, but only in bigger or ball-grid packages; a small SPI display doesn't need it. The H755 only adds encryption we don't need.
- **Stock is the catch:** on 2026-12-22 JLCPCB had 1 and LCSC had 0. So on the first boards the STM32 block would be left unfitted anyway, which matches your "no populate".
- We'd run it at 400 MHz, not 480: the top speed needs a cooler chip than an outdoor box guarantees.

**The display:** a 2–3.5" SPI colour screen (320×240, ST7789 or ILI9341 type), driven by the M7. It takes 6–7 pins. A parallel or DSI screen would take 20+ pins or a bigger chip.

**The link between the chips:** SPI, with the ESP32 as master. All three of the ESP32's serial ports are taken (log, modem, GPS), and the STM32's built-in bootloader accepts firmware over the same SPI pins, so the ESP32 can update it. A small I²C chip on the screen bus (TCA9534) drives the STM32's reset and boot pins and reads an "STM32 OK" line.

**Who owns the motor and safety lines.** Exactly one chip is wired to them, chosen by fitting 0 Ω links when the board is built, never by software:

| Mode | MDDS30 commands and heartbeat | ESP32 does | STM32 does |
|---|---|---|---|
| A: ESP32 in charge (V1, now) | ESP32 (pins 25, 33, 4) | Everything, as today | Left off; or fitted to bring up the display, talking slowly over the I²C bus |
| B: STM32 in charge (later) | STM32 (M4 core) | Wireless bridge: Xbox, Wi-Fi, tracker; its pins 25/33/4/13 become the SPI link | Control on the M4, display on the M7 |

- At reset both chips' pins float. Pull-ups keep the MDDS30 lines quiet and the watchdog stays tripped until the chosen chip's firmware is running, so neither chip can glitch a motor at boot.
- The hardware safety chain is the same in both modes: e-stop, charger lockout, latch and contactor don't care which chip is in charge.
- The STM32 block gets its own 3.3 V regulator (it can draw about 0.4 A), left off along with it.
- Moving to mode B is new firmware for the STM32 (weeks, not days) and a change to Firmware's code. It's Firmware's and your call when.

## 4. The safety design

What each layer catches, and what it doesn't:

| Layer | Catches | Doesn't catch |
|---|---|---|
| 1. Firmware stops (today) | Controller lost, B button, a hung control loop (reboots in about 1 s or more) | A hang the firmware doesn't notice, a dead ESP32, a loose signal wire |
| 2. Hardware watchdog (new) | ESP32 hung, crashed, rebooting, browned out, or stuck mid-flash: motor power off in about 0.25 s | Firmware that is alive but sends a wrong speed; a loose signal wire while the ESP32 is fine |
| 3. E-stop button (new) | Anything, when a person hits it | Nobody near the button |
| 4. Charger lockout (new) | Driving with the charger plugged in, even with a firmware bug | — |
| 5. Optional radio stop (new) | Anything, from a distance; opens when its own signal is lost | Depends on the product: see below |
| 6. MDDS30 RC mode (to test) | A loose signal wire: the driver stops after 100 ms with no pulses | Unknown on our board revision until bench-tested |

How it works, plainly:

- **One main contactor** (a big relay on the frame, normally open) feeds both MDDS30s. Its coil only gets power while **every** link in a chain is closed: e-stop not pressed, radio stop OK (or jumpered), watchdog happy, charger not plugged in, ESP32 says "armed".
- **The watchdog:** the ESP32's control loop toggles a pin every 50 ms. A small timer chip (SN74LVC1G123) only stays "happy" while it sees edges. A pin stuck high, stuck low or floating all count as stopped. The timeout starts at about 250 ms and is **adjustable** until Firmware measures the real gaps (Bluetooth pairing writes to flash and can stall the chip).
- **A trip latches.** After any trip the contactor stays open until someone presses a physical **Start** button on the robot. Firmware's lead asked for this: if power came back on its own, the drivers could jump straight back to the old speed. Auto-recover comes only after Firmware handles it safely.
- **The brakes and the pump** are fed from after the contactor, so any trip also drops the brakes on and stops spraying, with no software involved.
- **When the contactor opens while moving,** the motors act as generators. A diode around the contactor lets that current return to the pack, so it can't over-volt the MDDS30s (35 V maximum, no reverse-polarity protection). A small switched resistor charges the drivers' capacitors before the contactor closes, so it doesn't spark.
- **Today's brake wiring stays possible:** a jumper powers the brakes straight from after the contactor (like today's fuse and switch) until Firmware writes brake control. Every brake coil gets a clamp diode.

Parts we'd pick (prices as listed today; not ordered):

| Part | Pick | Why |
|---|---|---|
| Contactor | TE Kilovac LEV100, 24 V coil, ~$131 | Sealed, 100 A continuous, 200 A for 3 min; its 0.25 A coil is low enough to run straight through the e-stop |
| E-stop | Schneider XB5AS8444, red mushroom, twist to release, two NC contacts | One contact cuts the coil, the other tells the ESP32 |
| Watchdog | SN74LVC1G123 timer (or TPS3430 window watchdog) | Needs edges; adjustable time |

**E-stop options, for you to decide later** (you said you're weighing hardware against software, with no certification needed):
1. **A hardware button on the robot**, wired into the coil: always recommended; nothing in software can block it.
2. **Plus a hardware radio stop:** FORT Wireless E-Stop (built to safety standards, opens 0.33 s after losing signal, price by quote), or Kar-Tech 3A548 (opens on lost link, timeout not published). Plugs into the same chain.
3. **Plus a software stop from the Xbox controller:** B already stops the motors; later it can also stop the heartbeat, which trips the hardware.
4. **Avoid** cheap 433 MHz relay fobs: as far as we can tell they hold their last state when the signal drops.

The board has a locking connector for the stop loop, so any of these plug in. Unplugged = stopped.

## 5. Charging while everything stays plugged in

- **The charge socket** (a panel-mount 3-pin XLR, Neutrik NC3FD-L-1, about $10) is wired **straight to the pack** through its own 10 A fuse. It doesn't go through the board's reverse-polarity guard, which would block charge current.
- **Charging works with the contactor open,** so the motors are dead and the brakes are on while it charges. The brain and idle mode keep running.
- **The lockout:** the charger's plug ties the XLR's third pin to negative. On the board that pin opens the safety chain in hardware and tells the ESP32 (GPIO34), so the screen can say "charging".
- **Measure before wiring.** The usual Pride pinout (1 = +, 2 = −, 3 = inhibit) is not certain; one forum post disagrees. We'll meter the robot's socket and a charger plug first. A wrong guess here could kill a driver.
- **Light loads while charging** (the brain, in milliamps) don't confuse a 5–8 A smart charger. Driving while charging is blocked anyway.

## 6. Relays and switching

| Load | Draw | Switch |
|---|---|---|
| 4 brake coils | plan 1 A each | Low-side MOSFETs from after the contactor, each coil clamped with a diode plus a Zener so the brake grabs fast. Bypass jumper for today's always-released wiring. |
| Sprayer pump | unknown; a 24 V Seaflo-type pump draws about 4 A | A MOSFET with a soft start, fused at 10–15 A. If your pump is 12 V, we'd suggest its 24 V version rather than tapping half the pack. |
| Contactor coil | 0.25 A | Through the safety chain, then a MOSFET |

MOSFETs instead of relays here: they're silent, can't wear out, draw nothing when off, and fit the idle mode. GPIO23 (brakes) and GPIO32 (pump) are held "off" while the ESP32 boots.

## 7. Low-power idle mode

**The goal:** leave the robot connected to its 24 V pack for weeks to months, like you asked.

**Why it drains today:** everything is on all the time. The two MDDS30s have no published idle current; a similar Cytron driver lists up to 100 mA. Plus the ESP32 dev board, the OLED and the relay module. Our guess is 50–200 mA in all (to measure), which empties the pack to 75 % in days to weeks. That's why wheelchairs get unplugged.

**What the new board does when parked:**
- The contactor is open, so the MDDS30s are **completely unpowered** (they draw nothing), the brakes are on and the pump is off.
- The ESP32 is in deep sleep (10 µA). The screen, the tracker and the relay drivers are switched off, and every enable line is pulled to "off" by a resistor, so nothing turns on by accident while it sleeps.
- One small always-on regulator (TI LMR36520-class: 26 µA with no load, rated 65 V) is all that runs.
- The pack-voltage divider is switched off too; left across 24 V, it alone would draw more than everything else.

| Idle budget at 24 V (estimates) | Draw | Pack lost per month |
|---|---|---|
| Our board, parked | 0.03–0.06 mA | about 0.1 % |
| Lead-acid self-discharge | — | 2–4 % (more when hot) |
| Today's robot (guess, to measure) | 50–200 mA | most of the pack |

The pack is two 12 V U1 batteries, 30–34 Ah (Pride spec sheet). With the board parked, self-discharge sets the limit: about 6–12 months from full to the 75 % recharge line at 20 °C, half that in a hot garage. A charge before storage and every couple of months keeps it healthy.

**What wakes it:**
- **The Start button** on the robot (the same one that resets a trip).
- **Plugging in the charger** (the ESP32 can show "charging" and log the voltage).
- **A timer,** e.g. every few hours, to check the battery and go back to sleep.
- The Xbox controller **can't** wake it: Bluetooth is off while asleep.
- The tracker can't report while parked unless you want it to; that costs extra (see questions).

**Fully off** stays the main breaker, as today. A "soft off" switch chip (LTC2955, about 1 µA) could replace it later, but it sits right at its voltage limit on this pack, so we'd leave it out of V1.

## 8. Pins

Proposed by Firmware's lead, 2026-12-22, **pending your yes through Wags**, with their reviewer's corrections folded in. It assumes the tracker's motor-signal change (Firmware's question Q7, "RMT") is a yes.

| ESP32 pin | Job |
|---|---|
| 25, 33 | Front and rear MDDS30 serial, pulled up so they idle "quiet" through reset |
| 21, 22 | OLED screen |
| 32 | Sprayer (held off through boot) |
| 23 | Brakes, the "second relay" (held off through boot) |
| 16, 17, 26, 27 | Tracker modem (data, power key, power switch) |
| 18, 19 | Tracker GPS |
| 4 | Heartbeat to the watchdog |
| 34 | Charger plugged in |
| 35 | Motor power on (so it can tell a trip) |
| 36 | Pack voltage |
| 39 | Start button (wakes it from idle) |
| 13 | Spare, kept for Firmware |

Two board changes are proposed to Firmware and pending their OK: the Start button on 39, and the tracker's power switch made "off" by default so nothing wakes while the ESP32 sleeps.

The README's "GPIO26/27 kept free for brake coils" is stale: the tracker takes 26/27 and the brakes are on 23. Firmware will update its README once you confirm GPIO23 is the brakes.

## 9. What we recommend

1. **Option A now, B as V2.** The stepping-stone board, with the ESP32 in charge and an STM32H745 spot (M7 for a display, M4 for control later) left unfitted on the first boards.
2. **Hardware safety chain** with a latching contactor, an adjustable watchdog and an e-stop button; brakes and pump fed after the contactor.
3. **Charge socket wired to the pack with the hardware lockout;** idle mode on the same board.
4. **Measure the motors on the robot** (clamp meter: cruise, spin, curb) before designing any on-board motor drivers.
5. **Bench-test the MDDS30's RC-mode 100 ms stop** with the wheels off the ground; if it works, it closes the loose-wire gap for free.

## 10. Questions only you can answer

1. **Go with A now, B as V2?** *We recommend yes.*
2. **How should a trip be reset:** only by a Start button on the robot, or also from the controller? *We recommend the button for V1.*
3. **E-stop:** button only, or a radio stop as well (FORT or Kar-Tech)? *Button for sure; the radio stop can wait. The board has the plug either way.*
4. **The sprayer pump:** what model, voltage and amps? *A 24 V pump if you're choosing.*
5. **A photo of one motor's label** and the chair's serial sticker? It tells us exactly which motor we have.
6. **The brakes:** is the second relay (GPIO23) for the brake coils, and are they released today by a fuse and a switch? Firmware needs your word before changing its notes.
7. **The pin table above:** yes? And Firmware's tracker question Q7 (send motor commands with the RMT unit): yes?
8. **Idle mode:** should the tracker keep reporting while parked (say hourly)? *We recommend off when parked for V1; it can be added later.* And what Ah is printed on your batteries?
9. **The STM32H7:** is a 2–3.5" SPI colour screen what you mean by "a little display"? Which debug probe do you own (ST-LINK or J-Link), so we fit the right header? *We'd leave the STM32 off the first boards (it's out of stock anyway).*
10. **Autorouter:** may we download Freerouting 2.6.0 (free, GPL-3.0) from its official GitHub release page? Details are below.
11. **Your words "To unplug it, which is a massive pain":** we read this as unplugging the battery for storage or charging, which the idle mode and the charge socket now cover. Tell us if you meant something else.

## 11. The autorouter download (for question 10)

- **What:** Freerouting v2.6.0, released 2026-11-25, licence GPL-3.0. Official page: https://github.com/freerouting/freerouting/releases/tag/v2.6.0
- **Simplest file for this Mac (Apple silicon):** `freerouting-cli-2.6.0-macos-arm64.tar.gz`, 22,967,212 bytes (~23 MB). We haven't yet confirmed it carries its own Java; if not, see the next line.
- **Or:** `freerouting-2.6.0.jar`, 66,225,929 bytes (~66 MB), sha256 `a2929fe3…7785729`. It needs **Java 25** (the Java 17 we have is too old), so that's a second download: a Temurin 25 JRE from adoptium.net.
- It would live in a git-ignored `tools/` folder in the RobotBoard repo, never committed. We'd check the published checksum before running it.
- **Today's toolchain test:** the KiCad link, a headless board build, the autoroute round trip, the DRC check and the preview all work. The old Freerouting 1.4 needs to open a window and is slow and error-prone on real boards; 2.6.0 runs with no window.

## What's checked and what isn't

- **Checked from sources:** the stock 40 A controller; the MDDS30's limits and its RC-mode timeout wording (from its manual); the driver, contactor, e-stop, connector and regulator ratings named above (from their datasheets); the Freerouting release details.
- **Estimates:** every motor current; board and frame costs; design time; the idle budget.
- **Not yet measured:** motor currents, brake coil current, the pump, the charger's XLR pinout, our MDDS30 revision's RC behaviour.
- **Not checked live:** most prices and stock (the shops block automated reading); check them before any order.
- This report was read by a separate checker before it reached you.
