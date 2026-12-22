# Robot main board V1: options and requirements

*ElectricalTeam, 2026-12-22. Stage 1 of the job card at `~/Initiatives/Projects/ElectricalTeam/Jobs/2026-12-RobotBoard/JobCard.md`. Block diagram: `2026-12-22-RobotBoardBlockDiagram.svg` beside this file. Research notes, with every source: `~/Initiatives/Projects/ElectricalTeam/Jobs/2026-12-RobotBoard/Research/`. Nothing has been bought, installed or ordered.*

## The short version

- **Build the stepping stone first, with the safety built in.** One board holds the ESP32 (the main controller for now), a spot for the dual-core STM32H7 you asked for (left off at first), the switches for the brakes and sprayer, the charge lockout, a low-power idle mode and a hardware stop. It plugs into today's two MDDS30 drivers. The heavy motor current stays on wires, off the board.
- **The safety fix is hardware, not code.** A main contactor cuts power to both drivers, and the brakes grab, if the ESP32 hangs or loses power, the e-stop is hit, a stop wire comes off or the charger is plugged in. Code can't override it.
- **One gap stays open on V1:** if the signal wire to an MDDS30 comes off while the ESP32 is fine, that driver keeps its last speed (it has no timeout). Section 4 says how to close it. Which plug did you pull when it kept going? That decides whether V1 fixes that exact incident.
- **Your "like 10 amps" is right for cruising, not for sizing.** Straight on grass: about 4–11 A per motor. Spinning in place on grass: about 20–40 A. A stalled wheel: about 100 A. All estimates (Pride publishes no motor ratings); we'll measure on the robot.
- **On-board motor drivers wait for V2,** once the motors are measured.
- **A real idle mode:** parked, the board aims to draw under 0.1 mA, far less than the batteries lose on their own, so the robot can stay connected for months instead of a week. That's a design target, to be measured on the built board.

## 1. What the motors really draw

Pride publishes no watts or amps for these motors, so the numbers below come from a similar 24 V wheelchair gearmotor's published test curve, cross-checked against the chair's range. They are **estimates**; we'll measure them.

| Case | Per motor | How sure |
|---|---|---|
| No load (wheels up) | 2–4 A | medium-low |
| Straight on flat grass | 4–11 A | low-medium |
| Spin in place on grass | 20–40 A | low: measure |
| Stalled (curb, stuck) | ~100 A (60–120 A) | low-medium |
| Each brake coil | 0.1–1 A; plan 1 A | medium |

- **The best hard clue:** Pride fitted these chairs with a 40 A PG Drives controller (Pride's brochure). The rating is checked; whether it means 40 A per motor or in total isn't. Either way, normal driving stays well below it.
- **Spinning is the big load.** In a skid-steer spin every wheel scrubs sideways, so each motor works near its grip limit. Today's MDDS30 is rated 30 A continuous and 80 A for a second, so long spins sit at its limit.
- **Model check:** Pride has no "Jazzy Select Elite GT"; it's either the Select GT or the Select Elite, which have different motors. A photo of one motor's label would settle it.

## 2. The options

| Option | What it is | Risk, time, money (estimates) |
|---|---|---|
| **A. Stepping stone** (recommended) | Our board does the brains, safety, switching, charging and idle; today's two MDDS30s still drive the motors | Low risk. About 3–5 days to design and check, 1–2 weeks to make and ship. About $150–350 for five assembled boards, plus about $250 of parts on the frame. |
| B. Full board | Four motor channels (20–40 A each, 100 A stalls) on our board | High for a first board: heat, heavy copper, careful layout; likely 2–3 revisions. Weeks, and several hundred dollars per revision. |
| C. Both on one board | A's board plus unfitted motor-driver footprints | Pays B's size and layout cost without proving B. Not recommended. |
| **A now, B as V2** (recommended) | A, with a spare port for a separate four-channel power stage later | We measure the real motors on A first, then size B. |

Ordering is yours.

**A driver swap is also possible, but it isn't drop-in.** The RoboClaw 2x45A (about $180 each at Pololu, two needed) and the Sabertooth 2x32 (about $125 each) both have the serial timeout the MDDS30 lacks, and both report motor current. But each speaks a different protocol (a Firmware change), and each has more continuous current than the MDDS30 but less peak current and less voltage margin: RoboClaw 45 A continuous, 60 A peak, 34 V maximum; Sabertooth 32 A, 64 A peak, 33.6 V maximum and derates when hot; MDDS30 30 A, 80 A peak, 35 V. Our board talks to any of them through the same port.

## 3. The brain: ESP32 now, STM32H7 later

Your plan, as we understood it: the ESP32 is the main controller for now; the board also carries a dual-core STM32H7 that can be left off; later its small core runs the robot's control, its big core runs a small display, and the ESP32 becomes the wireless bridge.

**Your core description is right.** The dual-core H7s pair a big Cortex-M7 (up to 480 MHz) with a smaller Cortex-M4 (240 MHz). The M7 for the display and the M4 for control is a natural split.

**The part we'd pick: STM32H745ZIT6** (about $26).
- It's the smallest dual-core H7 with pins around the edge rather than solder balls underneath, which suits a first board and JLCPCB assembly.
- The H747/H757 add a special display port (DSI), but only in bigger or ball-underneath packages; a small display doesn't need it. The H755 only adds encryption we don't need.
- **Stock is the catch:** on 2026-12-22 JLCPCB had 1 and LCSC had 0. So the first boards leave it off anyway, which matches your "no populate".
- We'd run it at 400 MHz, not 480: full speed needs a cooler chip than an outdoor box guarantees.

**The display:** a 2–3.5" colour screen (320×240) on a simple 4-wire bus (SPI), driven by the M7. It takes 6–7 pins. Bigger display ports need 20+ pins or a bigger chip.

**The link between the chips:** SPI, a fast 4-wire bus. All three of the ESP32's serial ports are taken (log, modem, GPS). The STM32's built-in loader also accepts new firmware over those same wires, so the ESP32 can update it. A small helper chip on the screen's wires (a TCA9534) can reset the STM32 and read an "STM32 OK" line.

**Who drives the motors and the heartbeat.** Exactly one chip is wired to them. That's chosen by which tiny jumper resistors are fitted when the board is built, never by software.

| Mode | Motors + heartbeat | The chips' jobs |
|---|---|---|
| A: now (V1) | ESP32 (pins 25, 33, 4) | ESP32 does everything, as today. The STM32 is left off; if fitted early for display work, it runs on its own, with no data link to the ESP32 until mode B. |
| B: later | STM32 (M4 core) | STM32: control on the M4, display on the M7. ESP32: Xbox, Wi-Fi, tracker; its pins 25, 33, 4 and 13 become the SPI link (Firmware's OK needed). |

- At reset both chips' pins float. Pull-ups keep the MDDS30 lines quiet, and the watchdog stays tripped until the chosen chip's firmware is running, so neither chip can glitch a motor at boot.
- The hardware safety chain is the same in both modes.
- The STM32 block gets its own 3.3 V supply (it can draw about 0.4 A), left off along with it.
- Fitting the STM32, or any firmware that uses it, needs your yes first. Firmware's notes record your 2026-12-21 word to build for the ESP32 and not design around the STM32; your 2026-12-22 go added the unfitted spot, which costs no parts if it stays empty, only some board space and design time.
- Mode B is new STM32 firmware (weeks, not days) and a change to Firmware's code. It's Firmware's and your call when.

## 4. The safety design

**How it works, plainly:**
- **One main contactor** (a big relay on the frame, normally open) feeds both MDDS30s. Its coil is powered only while **every** link in a chain is closed: e-stop not pressed, radio stop OK (or jumpered), watchdog happy, charger not plugged in.
- **The watchdog:** the ESP32's control loop toggles a pin every 50 ms; that toggling is also the "armed" signal. A small timer chip only stays happy while it sees edges: a pin stuck high, stuck low or floating counts as stopped. The timeout starts at about 250 ms and is **adjustable** until Firmware measures the real gaps (Bluetooth pairing writes to memory and can stall the chip).
- **A trip latches.** After any trip the contactor stays open until someone presses a physical **Start** button on the robot. A fault always wins: Start does nothing while any link in the chain is open, a press during a fault is simply spent, and holding Start can't keep it armed or re-arm it later. From sleep it takes **two presses**: the first wakes the ESP32, whose heartbeat starts about 1.2 s later; the second arms (see question 4). Firmware's lead asked for the latch: if power came back on its own, the drivers could jump straight back to the old speed. **Firmware has to handle "motor power lost" like the B button before the robot drives on V1.**
- **Starting up:** Start first charges the drivers' capacitors through a resistor for about 0.7 s, then closes the contactor, so it doesn't spark. All in hardware. Precharge switches off about 2 s after Start whether or not the contactor closed. The brakes release about 2 s after Start (1.8–2.4 s), once the board has confirmed the contactor really closed, and the robot can drive about 3 s after Start (Firmware adds a 1 s settle). Estimates from the draft schematic, to measure.
- **The brakes and the pump** are fed from a switched 24 V on the board that's on only while the latch is set **and** motor power is actually on. So the brakes don't release during precharge or while the drivers boot, so the robot can't roll while the drivers are still starting up. Any trip drops the brakes on and stops spraying at once, even while the robot coasts.
- **When the contactor opens while moving,** the motors act as generators. A diode around the contactor lets that current return to the pack, so it can't over-volt the MDDS30s (35 V maximum, no reverse-polarity protection).
- **Today's brake wiring stays possible:** a jumper keeps the brakes released whenever the robot is armed and motor power is on (like today's fuse and switch) until Firmware writes brake control. The catch, as today: with the jumper, an armed robot standing still on a slope can roll. An MDDS30 at speed 0 may slow a roll (not checked) but won't hold it. Firmware's brake control (release only while driving) removes that. On a normal trip, the brake and pump feed drops within a few milliseconds of the latch (estimate, to measure), so even with the jumper the brakes engage at once while the robot coasts. One more catch with the jumper: a single shorted switch in the board's brake and pump feed would release the brakes on a parked robot, so it could roll on a slope (the drivers are unpowered), and the four coils (about 4 A, to measure) would drain the pack within about a day. The board senses that feed and warns at the next wake, but neither it nor the firmware can re-apply the brakes. Firmware's brake control (jumper out) removes this too, because two switches in series must then fail.

**What each layer catches, and what it doesn't:**

| Layer | Catches | Doesn't catch |
|---|---|---|
| 1. Firmware stops (today) | Controller lost, B button, a hung control loop (reboot in 1 s or more) | A dead or quietly hung ESP32; a loose signal wire |
| 2. Hardware watchdog (new) | ESP32 hung, crashed, rebooting, browned out, unpowered or mid-flash: power off in about 0.25 s | Firmware alive but sending a wrong speed; a loose signal wire while the ESP32 is fine; a frozen Bluetooth link while the control loop runs* |
| 3. E-stop button (new) | Anything, when a person presses it | Nobody near it; a welded contactor, unless the e-stop also cuts the motor line (our pick, §4)** |
| 4. Charger lockout (new) | Driving with a charger plugged in, even with a firmware bug | A broken wire to the charge socket's third pin; a charger whose plug doesn't tie that pin; a wrong pinout*** |
| 5. Optional radio stop | Anything, from a distance; opens when its own signal is lost | Depends on the product; a welded contactor** |
| 6. MDDS30 RC mode (to test) | A loose signal wire: the driver stops after 100 ms without pulses | Unknown on our driver revision; costs listed below |

\* Firmware's backlog item 2. We recommend the heartbeat only runs while fresh controller data is arriving; that's Firmware's call. The catch: the controller must then be connected before Start, and every Bluetooth dropout means a walk to the robot to press Start, unless a reset from the controller is allowed (question 4).
\** **A welded contactor defeats a coil-only e-stop and the radio stop; the motor-line e-stop (our pick, §4) or the main breaker is then the backstop.** The ESP32 sees motor power still on after it disarmed (or before it ever armed), stops both drivers and warns on the screen, but it can't cut the power. A weld while parked also drains the pack. The two drivers stay powered (no published idle figure; a similar driver lists up to 100 mA each), and the board's bus-drain resistor, which empties the motor supply after a stop, draws about 60 mA. Together that's roughly 60–260 mA: below the 75 % recharge line within about 1–6 days, flat (and damaged) in about 5 days to 3 weeks (estimate). The screen shows it at every wake; leave the e-stop pressed (with our pick, the board's idle mode keeps working) or open the main breaker for storage until it's fixed. See "Today vs V1" under the e-stop options. A Start circuit stuck "pressed" (a rare part failure on the board) is different: the robot would arm without a Start press, for example the moment an e-stop is released. Firmware sees that and drops the arming within about half a second (up to about 0.9 s at the slower watchdog setting), by stopping its heartbeat. In that time the contactor may close, with the drivers told to stop, but the brakes stay on: they release only about 2 s after each arming (at least about 1.8 s), and that wait starts again every time. The robot then stays unarmed, with a warning on the screen, until the part is repaired. Each battery reconnect repeats the brief arm-and-drop, with the brakes still on (estimates, to measure). A welded contact in the board's latch relay (the one Start pulls in, which carries the stop loop on to the contactor) is caught in hardware. Its two contacts aren't mechanically linked, and a weld usually holds both closed. So the contactor, the precharge and the brake feed also need the relay's coil to be on, and a fresh Start press since the coil last dropped. After any trip, e-stop press or charger lockout, a welded relay leaves the robot unarmed with the brakes on, even when the e-stop is released. Firmware sees the weld, warns on the screen and refuses to arm until the battery is reconnected. What's left: the stop loop's 24 V stays live through that relay, and the ARMED light and the board's sense parts on it draw about 2 mA (more when hot), until the e-stop is pressed or the breaker opened. Leave the e-stop pressed until the relay is replaced (estimates, to measure).
\*** If the third-pin wire breaks, or a charger doesn't tie that pin, only a backup check is left: firmware won't arm while the pack sits above about 26.4 V with the motors stopped, a sign of a charger charging or floating (Firmware's figure; the pack rests near 25.4 V and floats at 27.0–27.6 V). Each board is calibrated once against a multimeter. Costs: it refuses to arm for an hour or more after a charge, until the pack settles. **It can't see a charger that's plugged in but off** (no mains, or finished and idle), so with that wire broken the robot could drive away with the cable attached. We'd meter each of your chargers.

**Which unplugged wires stop the robot:**
- **Stop:** the e-stop loop, the contactor coil wire, the watchdog (on the board), and the ESP32's own power.
- **Don't stop:** the signal wire to an MDDS30. If it comes off at either end, that driver keeps its last speed, or may read noise as speed commands.

**Closing the loose-wire gap** (pick later; none is free):
1. **Locking connectors and strain relief** at both ends: cheap, reduces the chance, doesn't catch it.
2. **The MDDS30's RC mode** stops after 100 ms without pulses. Costs: Firmware rewrites the motor output; it needs 4 signal pins instead of 2, which the ESP32 doesn't have (the STM32 does, in mode B); the driver must see "stop" at every power-up; and our driver revision may not have the timeout (bench test, wheels off the ground).
3. **A driver with a serial timeout** (RoboClaw or Sabertooth, section 2): a Firmware change plus about $250–360.

**Parts we'd pick** (prices as listed today; not ordered):

| Part | Pick | Why |
|---|---|---|
| Contactor | TE Kilovac LEV100, 24 V coil, about $131 | Sealed; 100 A continuous, 200 A for 3 min; 0.25 A coil, low enough to run through one e-stop contact |
| E-stop | Schneider XB5AS8444: red mushroom, twist to release, two contacts | One contact cuts the chain, the other tells the ESP32 |
| Watchdog | SN74LVC1G123 timer chip | Needs edges; adjustable time |

**Is the contactor big enough?** Four motors spinning in place draw about 4 × 20–40 A = 80–160 A, against the LEV100's 100 A continuous and 200 A for 3 minutes. Short spins are fine; long ones exceed its continuous rating. Four stalled wheels could reach up to about 320 A for a moment (the MDDS30 limits each channel to 80 A for about a second). So we measure first, then choose: the LEV100, a bigger GV200 (needs a small relay to drive it, which the latch already provides), or one contactor per driver. The main fuse is sized with the wiring in stage 2 (likely 150–200 A class; estimate).

**E-stop options, for you to decide later** (you said you're weighing hardware against software, with no certification needed):
1. **A hardware button on the robot,** wired into the chain: always recommended; nothing in software can block it.
2. **Plus a hardware radio stop:** FORT Wireless E-Stop (built to safety standards, opens 0.33 s after losing signal, price by quote), or Kar-Tech 3A548 (opens on lost link; timeout not published). It plugs into the same chain.
3. **Plus a software stop from the Xbox controller:** B already stops the motors; later it can also stop the heartbeat, which trips the hardware.
4. **Avoid** cheap 433 MHz relay key fobs: as far as we can tell they hold their last state when the signal drops.

The board has a locking connector for the stop loop, so any of these plug in. Unplugged = stopped.

**Today vs V1, for you to decide** (question 5): Firmware's motor rules ask for an e-stop that cuts the pack to both drivers, and Firmware's README says today's does. We haven't seen it, and you said "I will have an emergency stop button on there, and we'll talk about that later", so there may be none yet, or it may be the main breaker, which V1 keeps. With only the board's stop, the e-stop instead drops the contactor's coil, so if the contactor's contacts weld shut, the e-stop can't stop the motors and only the main breaker can. If today's e-stop really cuts the pack, that's a step down; either way, it's short of Firmware's motor rule. Two ways to meet Firmware's motor rule:
- **A second contactor in series,** dropped by the e-stop: two must weld before the e-stop fails. About $131 more for a second LEV100 (estimate). Each coil needs its own e-stop contact (an added contact block) or a small pilot relay, because two coils would load one contact to its limit. Pin 35 would then sense after the second contactor, so a single weld wouldn't show; a second sense point between them is a stage-2 option.
- **A heavy DC-rated switch in the motor power line as well** (today's, or a proper DC e-stop disconnect; parts not yet researched).

**Our joint pick, with Firmware:** an e-stop in the motor power line (today's switch if there is one and it fits, otherwise a new one), beside the board's own stop. It catches a welded contactor mechanically. The second contactor is the fallback. The switch needs these four points:
- **Rated to break the motor current as DC at 24–35 V:** up to about 160 A while spinning in place, and stall bursts up to about 320 A (estimates; section 1).
- **A second, small contact in the board's stop loop** (an auxiliary normally-closed contact on the same button). This matters: if the robot is moving when you press it, the coasting motors keep feeding power back through the drivers, so without that contact the board, the contactor and the brakes would stay on until the robot had nearly stopped. With it, a press drops the latch, the contactor and the brakes at once.
- **Placed between the breaker and the contactor.** The board and the charge socket stay on the pack side, so charging still works with the e-stop pressed.
- **Its own regen diode** across its contacts (in the positive line: anode on the motor side, cathode on the pack side), rated for the full regen current like the contactor's. With the e-stop open, motor current can still return to the pack, but the pack can't feed the motors.

**What a press does:** the latch drops, the contactor opens and the brakes engage at once, at speed if the robot is moving; the heavy contact also opens the motor line, which covers a welded contactor. The board stays alive, so it can show and log the press, and the tracker keeps running. After release, motor power stays off until someone presses Start. Firmware treats a press like the B button (stop sent to both drivers, sprayer off, triggers must be released), so nothing resumes at the old speed (their condition before V1 drives).

**What it costs:** nothing if a switch on the robot today has the rating and a spare small contact; otherwise a rated DC e-stop disconnect with an auxiliary contact (price not yet researched). Either way, the diode and a little frame rewiring.

## 5. Charging while everything stays plugged in

- **The charge socket** (a panel-mount 3-pin XLR, Neutrik NC3FD-L-1, about $4–6 plus a weather gasket) is wired **straight to the pack** through its own 10 A fuse. It doesn't need to touch the board at all, and it works with the breaker open.
- **Charging works with the contactor open,** so the motors are dead and the brakes are on while it charges. Plugging in wakes the brain; it checks the pack, then sleeps and wakes now and then until the charger is unplugged.
- **The lockout:** Pride-style charger plugs tie the XLR's third pin to negative. On the board that pin opens the safety chain in hardware and tells the ESP32 (GPIO34), so the screen can say "charging". It only works with chargers that tie that pin (see layer 4 above). If that wire breaks, a firmware voltage check is the backup, but it can't see a charger plugged in but switched off; a socket with a built-in plug-detect switch would close that gap (part not yet chosen). We recommend accepting the gap for V1.
- **Measure before wiring.** The usual Pride pinout (1 = +, 2 = −, 3 = inhibit) is not certain; one forum post disagrees. We'll meter the robot's socket and each charger plug first. A wrong guess could kill a driver.
- **The brain's few milliamps while charging** probably won't confuse a 5–8 A smart charger (estimate; our notes warn that bigger loads do).

## 6. Switching the brakes and the sprayer

You asked for two relays. On the board we'd use electronic switches (MOSFETs) instead: silent, nothing to wear out, nothing drawn when off.

| Load | Draw | How it's switched |
|---|---|---|
| 4 brake coils | plan 1 A each | From the latch-gated 24 V, one electronic switch per coil, each with a clamp so the brake grabs fast. Bypass jumper for today's always-released wiring. |
| Sprayer pump | unknown; a 24 V Seaflo-type pump draws about 4 A | From the latch-gated 24 V, an electronic switch with soft start, fused at 10–15 A. If your pump is 12 V, we'd suggest its 24 V version rather than tapping half the pack. |
| Contactor coil | 0.25 A | Through the safety chain and latch |

On the new board, a pin that floats means "off" (brakes on, pump off). That's the opposite of today's relay module, so Firmware will pick the board in one setting, and a strap on GPIO13 lets the firmware check which board it's on.

## 7. Low-power idle mode

**The goal:** leave the robot connected to its 24 V pack for weeks to months, as you asked.

**Why it drains today:** everything is on all the time. The two MDDS30s have no published idle current; a similar Cytron driver lists up to 100 mA. Add the ESP32 dev board, the OLED and the relay module. Our guess is 50–200 mA in all (to measure). At that rate the pack is down to 75 % in about 2–7 days and flat in about 1–4 weeks. That's why wheelchairs get unplugged.

**What the new board does when parked:**
- The contactor is open, so the MDDS30s are **completely unpowered**, the brakes are on and the pump is off.
- The ESP32 is in deep sleep (about 10–40 µA for the module). The screen, the tracker and the switches are off. The screen sits behind a small bus switch that opens when its power is off, so the always-on helper chip's I²C pull-ups can't feed it. Every enable line is pulled to "off" by a resistor, and no pull-up feeds a powered-down part.
- One small always-on regulator runs: 24 V straight to 3.3 V, a light-load type (TI LMR36520ADDAR, the light-load version, not the "F" one; 26 µA with no load, rated 65 V).
- The reverse-polarity guard is a plain transistor circuit; its multi-megohm gate bias draws a few µA (estimate), counted in the budget. The guard chip our parts research first picked draws about 0.4 mA, more than everything else together.
- The pack-voltage divider is switched off too.

| Idle at 24 V | Draw | Pack lost per month |
|---|---|---|
| New board, parked (target, to measure) | under 0.1 mA | about 0.2 % or less |
| Lead-acid self-discharge | — | 2–4 % (more when hot) |
| Today's robot (guess, to measure) | 50–200 mA | all of it |

The pack is two 12 V U1 batteries, 30–34 Ah (Pride spec sheet). Parked on the new board, self-discharge sets the limit: about 6–12 months from full down to the 75 % recharge line at 20 °C, roughly half that in a hot garage. A charge before storage and every couple of months keeps it healthy. The big diode around the contactor sits across the pack too, so we'll pick a low-leakage type and count it.

**What wakes it:**
- **The Start button** on the robot (the same one that re-arms after a trip).
- **Plugging in the charger.** It checks the pack, then sleeps; the timer below keeps an eye on it.
- **A timer,** e.g. every few hours, to check the battery and go back to sleep.
- The Xbox controller **can't** wake it: Bluetooth is off while asleep.
- The tracker is off while parked, so it can't report position unless you want that (see questions).

**Fully off** stays the main breaker, as today. A "soft off" chip (LTC2955, about 1 µA) could replace it later, but it sits right at its voltage limit on this pack, so we'd leave it out of V1.

## 8. Pins

Proposed by Firmware's lead, 2026-12-22, **pending your yes through Wags**, with their reviewer's corrections folded in. It assumes Firmware's tracker question Q7 (send motor commands with the ESP32's RMT pulse unit) is a yes.

| ESP32 pin | Job |
|---|---|
| 25, 33 | Front and rear MDDS30 commands, through a small buffer powered from the motor side (after the contactor), so a powered-down driver isn't fed; the reset pull-ups stay on the ESP32 side |
| 21, 22 | OLED screen, plus the helper chip (e-stop pressed, latch state, screen power, STM32 reset) |
| 32 | Sprayer (floats = off) |
| 23 | Brakes (floats = on): **unconfirmed**, see question 6 |
| 16, 17, 26, 27 | Tracker modem (data, power key, power switch) |
| 18, 19 | Tracker GPS |
| 4 | Heartbeat to the watchdog (also means "armed") |
| 34 | Charger plugged in (wakes it) |
| 35 | Motor power on: senses the motor supply after the contactor (tells a trip from a welded contactor) |
| 36 | Pack voltage |
| 39 | Start button (wakes it; read slowly, never as a fast interrupt) |
| 13 | Board-ID strap: a 4.7 kΩ resistor to ground, read once at boot. The pin stays usable afterwards (driving it high costs about 0.7 mA, so it's kept low or an input while asleep); it's the STM32 link in mode B, and Firmware's fallback if Q7 is no |

- Agreed with Firmware's lead by message on 2026-12-22, all still pending your yes: the tracker's power switch is "off" by default; Start goes on 39; wake-up is on 34 and 39; a trip latches until Start; the command buffers and the safety switches' pull-downs; the heartbeat doubling as "armed" (it starts only after every check passes); 32 and 23 high = on, floats = off; the 4.7 kΩ board-ID strap on 13; "motor power lost" handled like B; two presses from sleep, with the screen prompting for the second.
- Firmware's README says "GPIO26/27 kept free for brake coils"; that's stale. The tracker takes 26/27. Firmware will update it once you confirm the brakes' pin.

## 9. What we recommend

1. **Option A now, B as V2.** The stepping-stone board, with the ESP32 in charge and an STM32H745 spot (M7 for a display, M4 for control later) left off the first boards.
2. **A hardware safety chain:** latching contactor, adjustable watchdog, and an e-stop that both opens the board's stop loop and cuts the motor power line (as Firmware's motor rules ask); brakes and pump on the latch-gated 24 V.
3. **The charge socket wired to the pack, with the hardware lockout;** the idle mode on the same board.
4. **Measure the motors on the robot** (clamp meter: cruise, spin, curb) before sizing the contactor or any on-board drivers.
5. **Close the loose-signal-wire gap** with one of the three ways in section 4. We'd bench-test RC mode first; a timeout driver is the sure fix.

## 10. Questions only you can answer

*Superseded on 2026-12-22 by the joint list with Firmware, in the order to ask: `Reports/2026-12-22-OwnerQuestions.md`. Kept here as sent.*

1. **Go with A now, B as V2?** *We recommend yes.*
2. **When it "just kept going", which plug did you pull?** The ESP32's power (V1 catches that) or a driver's signal wire (V1 doesn't, yet)?
3. **Answered on 2026-12-22:** "To unplug it" meant unplugging the 24 V battery for storage ("you have to unplug the 24-volt battery if you're going to leave it sitting for more than a week"). The new idle mode is meant to let it stay connected for months (a target, to be measured on the built board).
4. **How should a trip be reset:** only with the Start button on the robot, or also from the controller? *We recommend the button for V1.*
5. **E-stop:** a button only, or a radio stop as well (FORT or Kar-Tech)? *A button for sure; the radio stop can wait. The board has the plug either way.* And should the e-stop cut motor power even if the contactor welds (section 4, "Today vs V1")? *We recommend yes: a rated e-stop in the motor power line (section 4).*
6. **The brakes:** is the second relay (GPIO23) for the brake coils, and are they released today by a fuse and a switch? *We recommend keeping them always released while armed (the bypass jumper) until Firmware writes brake control, accepting that an armed robot can roll on a slope, as today.*
7. **The pin table:** yes? And Firmware's tracker question Q7: yes? *We recommend yes to both.*
8. **The sprayer pump:** what model, voltage and amps? *A 24 V pump if you're choosing.*
9. **A photo of one motor's label** and the chair's serial sticker? It tells us exactly which motor we have.
10. **Idle:** should the tracker report while parked (say every few hours, which costs extra battery)? *We recommend off for V1.* What Ah is printed on your batteries? Do you want to leave the charger plugged in for long spells? *Pride says unplug after charging; the lockout stops it driving while the charger is in, but we haven't checked long-term float on these chargers.*
11. **The STM32H7:** is a 2–3.5" colour screen what you mean by "a little display"? Which debug probe do you own (ST-LINK or J-Link)? *We'd fit the standard 10-pin debug header, which both use, and leave the STM32 off the first boards.*
12. **The autorouter download:** may we download the files in section 11? *We recommend yes to file 1; to file 3 as well if file 1 needs an outside Java; and to file 2 only if file 1 can't run at all.*

## 11. The autorouter download (for question 12)

Today's toolchain test proved the KiCad link, a headless board build, the autoroute round trip, the DRC check and the preview. But the old Freerouting 1.4 we have **opened a window on your Mac** to route, and it's slow and error-prone on real boards. Version 2.6.0 runs without a window.

All from official GitHub release pages, never committed to the repo (they'd sit in a git-ignored `tools/` folder), and each checked against its published SHA-256 before running:

1. **Freerouting 2.6.0, command-line build for Apple silicon.** `freerouting-cli-2.6.0-macos-arm64.tar.gz`, 22,967,212 bytes (~23 MB), GPL-3.0, released 2026-11-25. https://github.com/freerouting/freerouting/releases/download/v2.6.0/freerouting-cli-2.6.0-macos-arm64.tar.gz (SHA-256 `3ddca951…7a645ff5e`). It likely carries its own jar; whether it needs an outside Java isn't confirmed.
2. **Only if 1 can't run at all: Freerouting 2.6.0 jar.** `freerouting-2.6.0.jar`, 66,225,929 bytes (~66 MB), GPL-3.0. https://github.com/freerouting/freerouting/releases/download/v2.6.0/freerouting-2.6.0.jar (SHA-256 `a2929fe3…7785729`, from GitHub's asset digest; the checksums file covers only the command-line builds).
3. **If 1 needs an outside Java, or with 2: Java 25 runtime (Eclipse Temurin JRE 25.0.5.1+2, Apple silicon).** `OpenJDK25U-jre_aarch64_mac_hotspot_25.0.5.1_2.tar.gz`, 56,303,568 bytes (~56 MB), GPLv2 with Classpath Exception. https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.5.1%2B2/OpenJDK25U-jre_aarch64_mac_hotspot_25.0.5.1_2.tar.gz (SHA-256 `70adbb3c…bd270c5`). The Java 17 we have is too old for the jar. This is the unpacked archive, not the system installer, so it changes nothing system-wide.

## What's checked and what isn't

- **Checked from sources:** the stock 40 A controller rating (not whether it's per motor); the MDDS30's limits and its RC-mode timeout wording (its manual); the driver, contactor, e-stop, watchdog, connector and regulator ratings named above (their datasheets); the STM32H745 facts and stock on 2026-12-22; the Freerouting and Java file details.
- **Estimates:** every motor current; costs; design time; the idle budget (a target until measured); the contactor's sufficiency.
- **Not yet measured:** motor currents, brake coils, the pump, the charger pinout, our MDDS30 revision's RC behaviour, today's idle draw.
- **Not checked live:** most prices and stock (shops block automated reading). Check before any order.
- A separate checker read this report twice before it reached you; its findings from both rounds are fixed.
