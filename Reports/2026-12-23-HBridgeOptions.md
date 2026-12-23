# Robot board V1: our own H-bridge motor drivers

*ElectricalTeam, 2026-12-23. A follow-up to `2026-12-22-RobotBoardOptions.md` after your answer to question 1. Research notes, with every source: `~/Initiatives/Projects/ElectricalTeam/Jobs/2026-12-RobotBoard/Research/HBridge*-2026-12-23.md` and `JazzyControllerAndEstops-2026-12-23.md`. The e-stop one-pager is beside this file. Nothing has been bought, installed, downloaded or ordered.*

## The short version

- **Four full H-bridges, one per wheel: 16 MOSFETs and four gate-driver chips.** Our pick is TI's DRV8701 gate driver with 60 V MOSFETs in modern surface-mount packages (Infineon IPT007N06N, TOLL, 0.75 mΩ). Each wheel gets its own current limit, in hardware.
- **We recommend splitting it:** the main board, plus two identical two-wheel power boards (front and rear), each doing one MDDS30's job. The same plug on the main board takes either our power board or an MDDS30. A power board that needs a fix, or fails, is a small board to redo or swap, and the main board is never a loss. Everything on one board also works; it's question N1.
- **It needs a heatsink.** Our parts lose about 6–10 W per wheel in a long spin (estimate), and about 2–4 times that at a stall. That's more than bare circuit board can shed. The Jazzy's own controller uses its aluminum case as the heatsink, so we'd mount the power boards on an aluminum plate or the frame.
- **Safety gets better, not worse.** The safety chain now also switches the drivers off directly, within microseconds, even if the contactor welds. The loose-signal-wire gap from the MDDS30 goes away. The contactor, precharge and e-stop plug stay.
- **The honest cost:** more design time, more risk and more money than the stepping stone. It isn't cheaper than buying MDDS30s; it buys control, current sensing and the safety tie-in. The main board can still drive the robot with today's MDDS30s while the power boards are being proven (§8).
- **Firmware:** motor commands become PWM and direction (MCPWM). The pin plan (questions 5a and 5b) needs re-proposing (§7).

## 1. What we're sizing for (per motor)

You're right that it's four motors. Every figure below is **per motor**. The 160 A and 320 A in earlier notes are the totals for all four. All are estimates (Pride publishes no motor ratings); we'd still like to measure them (question N2).

| Case | Per motor | All four | How sure |
|---|---|---|---|
| Straight on flat grass | 4–11 A | 16–44 A | low-medium |
| Spin in place on grass | 20–40 A | 80–160 A | low: measure |
| Stalled (curb, stuck) | about 100 A (60–120 A) | up to about 400 A | low-medium |

- **With our own drivers, we choose the stall figure.** Each wheel's driver limits its own current, cycle by cycle, in hardware. We'd start at **about 60 A per wheel**, adjustable by a resistor, so a stall burst is at most about 240 A in total. Firmware also cuts a wheel that sits at its limit for more than a couple of seconds (Firmware's number). For comparison, the MDDS30 allows 80 A per channel for about a second.
- **Our design point:** 40 A per wheel continuous (a long spin) and 60 A for a few seconds. We'd raise the limit only after thermal tests on the built board.
- **The Jazzy's own controller,** as a reference: a PG Drives GC2 or GC3, rated 40 A. We couldn't confirm whether that's per motor or in total. One forum post (unverified) says the 40 A unit uses eight 40 V TO-220 MOSFETs (likely Infineon IRF1404Z, 3.7 mΩ) clamped to the finned aluminum case. So you're right that they're ordinary power MOSFETs, but they do have a heatsink: the case. Modern surface-mount parts can do the same job with a quarter of the resistance.

## 2. Two ways to build it

| | **Main board + two power boards** (recommended) | Everything on one board |
|---|---|---|
| What it is | Main board (Draft6's brains and safety, plus the motor interface). Two identical power boards, front and rear, each driving two wheels. Each plugs into the main board with a locking cable. | One board with the main board's circuits and all four H-bridges |
| If a driver fails | Swap or fix that power board. Or plug an MDDS30 into the same port and keep driving. | Rework the board, or unbolt its motor wiring and run MDDS30s from its fallback port |
| A design mistake in the power stage | Redo one small board; the main board isn't touched | Redo the whole board, logic included |
| Heavy copper (2 oz) | Only on the small power boards | On the whole, bigger board |
| Heatsink | Each power board on a plate or the frame, like the Jazzy's controller | The whole board on a plate |
| Schedule | The main board can be made first and drive the robot with MDDS30s while the power boards are proven | Nothing ships until the power stage is ready |
| Cost | A bit more in connectors and one cable per board (about $10–20 per robot, estimate) | One board, but a bigger 2 oz board for everything |
| Loose cable | The power board turns its drivers off if its cable comes off (pull-downs), unlike the MDDS30 | No cable |

Both meet your two goals: our own drivers, and a board that isn't a loss if a driver fails. We recommend the split because a first power stage is the part most likely to need a second spin, and the split keeps that away from everything else.

## 3. The power stage, one wheel at a time

| Part | Pick | Why, and the alternatives |
|---|---|---|
| Topology | Full H-bridge, 4 N-channel MOSFETs, PWM at about 20 kHz (above hearing), with the low-side FETs switched in sync | Standard for brushed motors; drives and brakes both ways |
| MOSFETs (4 per wheel, 16 in all) | **Infineon IPT007N06N**: 60 V, 0.75 mΩ max, TOLL package (surface mount), at LCSC | Lowest loss we found. Runner-up: onsemi NTMFS5C604NL (1.2 mΩ, 5×6 mm). Easiest to buy: TI CSD18540Q5B (2.2 mΩ max, in JLCPCB's library), but it runs about twice as hot. |
| Voltage class | **60 V** | 40 V leaves too little room over 29.4 V on charge plus regen and ringing; 80 V costs resistance |
| Gate driver (1 per wheel) | **TI DRV8701**: one chip per H-bridge, 5.9–45 V (47 V absolute maximum), built-in current limit, shunt amplifier and fault output | It has the most voltage margin of the single-bridge chips, and needs no software setup. It goes to sleep with all FETs off when its enable pin is low, and it has an internal pull-down, so a floating pin means off. Runner-up: DRV8706-Q1 (better diagnostics, but 40 V absolute maximum and no built-in current limit). |
| Current limit | The DRV8701's own chopper: if the current passes the set level, it switches the FETs off for a fixed time, each cycle | About 60 A per wheel to start (§1). The exact setting formula needs the datasheet. |
| Current sensing | A 0.5 mΩ shunt resistor in each bridge's return (Bourns CSS2H-2512R-L500F, rated 6 W), read by the DRV8701's amplifier | It feeds both the hardware limit and Firmware's current readings. It only sees current while the bridge is driving, which is enough for limits and stall detection. Alternatives: an in-line amplifier (TI INA241) or a Hall sensor (Allegro ACS772), both later if needed. |
| Bulk capacitors | About six 220 µF 50 V hybrid capacitors per wheel (Panasonic EEHZU1H221V, 5.2 A ripple each), plus ceramics at the FETs | The switching ripple is up to about 20 A per wheel. Ordinary electrolytics would need 13–19 per wheel. |
| Bus clamp | One TVS diode across the motor supply (SMDJ33A class: 33 V standoff, about 53 V clamp) | Catches spikes; it can't absorb sustained regen, which the contactor's diode returns to the pack, as in Draft6 |
| Motor and supply terminals | Bolt-on press-fit terminals (Würth REDCUBE, M5 or M6, rated 130–250 A by Würth, conditions not stated) | Plug-style parts (XT90 board version 30–40 A, PowerPole 45 A) are too small for 60 A bursts. Whether JLCPCB fits press-fit parts is unconfirmed. |
| Copper | 2 oz outer copper; wide pours plus soldered copper bus bars on the high-current paths | 40 A needs about 16 mm of 2 oz copper for a 20 °C rise (our IPC-2221 estimate). JLCPCB offers 2 oz outer copper on multilayer boards; heavier copper only on 2-layer boards. |

**Heat** (estimates; the FET's own thermal figures need its datasheet):
- Per wheel, at 40 A continuous: about 4 W in the FETs, 0.8 W in the shunt, and 1–4 W of switching loss. **About 6–10 W per wheel, or 25–40 W for four, in a long spin.** At the 60 A limit, about twice that, for seconds.
- A surface-mount FET on bare 2 oz copper sheds about 1–2 W (our estimate). So the power boards need a path to metal: an insulated thermal pad from the board's underside to an aluminum plate or the frame. A fan is a fallback (a failure point and a dust trap on a mower). We'd put a temperature sensor on each power board, so Firmware can derate when hot.
- **One thing to check first:** this FET has a large gate charge (216 nC). At 20 kHz the DRV8701 has to supply about 4–9 mA of gate current, and its limited drive strength slows the switching. Both need the datasheet. If it's tight, we'd use a smaller FET or drop the PWM to about 16 kHz.

**Precharge needs re-sizing.** Draft6's 47 Ω precharge suits up to about 4.5 mF of motor-side capacitance. Four wheels' bulk capacitors come to about 5.3 mF, so the resistor drops to about 33 Ω (to check in the next draft). The timing and the brake feed are otherwise unchanged.

## 4. How it ties into the safety chain, brakes and e-stop

**What's new:**
- **The drivers' enable comes from the safety chain.** It's the same latched signal that allows the contactor, ANDed with a firmware "drive enable". With pull-downs, a floating, unpowered or reset pin means off. Any trip (e-stop, stop loop open, watchdog, charger plugged in, latch relay drop) puts all four drivers to sleep with every FET off, **within microseconds**, before the contactor has even started to open. The wheels coast.
- **So a welded contactor no longer defeats the e-stop on its own.** The press still switches every FET off. Only a weld *plus* a shorted FET gets past that, and the contactor's fuse or a motor-line e-stop covers it. We'd also take the e-stop's sense contact straight to the enable, as a second path that doesn't depend on the latch relay.
- **The loose-signal-wire gap closes.** There's no driver signal wire left to come off: on one board it doesn't exist, and on power boards a missing cable means drivers off.
- **Fault reporting:** each DRV8701 reports overcurrent, undervoltage and overheating to Firmware.

**What stays the same:** the main contactor and its precharge (re-sized, §3); the latch with Start; the watchdog; the charger lockout; the brake and pump feed, which is on only while armed with motor power on; the regen diode around the contactor; the stop-loop plug, ready for any e-stop on the one-pager.

**Brakes:** as you said, they aren't wired yet, and we'd run without them until you've tested them at the bench (the short test is on the bench list, §10). The board keeps its brake feed as designed. Without brakes an armed robot could roll on a steep slope, a small risk given how hard it is to push.

| Layer | Catches | Doesn't catch |
|---|---|---|
| Driver disable from the chain (new) | Every chain trip, in microseconds; a welded contactor | A shorted FET; a driver chip failed on (contactor and fuse are the backstop) |
| Per-wheel current limit (new) | Stalls and shorts at the motor, cycle by cycle | Slow overheating just below the limit: Firmware's temperature derating and the driver's own thermal shutdown cover it |
| Contactor (as before) | Cuts all motor power on any trip | A weld (the drivers now cover the motors in that case) |
| Watchdog, e-stop, charger lockout (as before) | As in the 2026-12-22 report | As before, but a weld is now covered too |

## 5. The fallback to MDDS30s, and how you pick

- **The port:** each drive port on the main board (front and rear) carries both our power board's signals and the MDDS30's serial line. An MDDS30 plugs in with a short adapter cable. On the one-board option, the same port sits on the board edge.
- **Picking between them: a 3-pin jumper (recommended).**
  - In "on-board" position: our drivers' enable is allowed, and the MDDS30 outputs are held off in hardware.
  - In "MDDS30" position: our drivers are held off in hardware, and the MDDS30 outputs work exactly as in Draft6 (serial on pins 25 and 33).
  - With no jumper, both are off.
  - Firmware reads the jumper at boot, picks the matching output, and won't arm if it reads anything odd.
- **Not zero-ohm links:** changing them needs a soldering iron.
- **Not firmware alone:** a bug could then send MDDS30 serial bytes into our bridges as PWM, or the reverse. The jumper makes the hardware refuse the wrong one.
- **Switching over** also means moving the motor wires and the contactor's output from our power stage to the MDDS30s (a few bolts on the frame).

## 6. Re-arming from the controller (your answer to question 3)

- **The board:** Firmware gets a "remote Start" line into the same Start circuit as the button.
  - It's AC-coupled, so only a fresh off-to-on edge makes one Start pulse. A stuck pin can't arm, and can't arm twice.
  - It goes through the same hardware gate as the button, so it can't arm while the e-stop or stop loop is open, the charger is in, or the watchdog isn't happy.
  - A trip still latches until a deliberate re-arm. The Start button stays.
- **Firmware owns the sequence** and which trips may be re-armed from the controller. Some faults (a welded relay, a stuck Start) should still need the button. Their answer is pending (§7).
- **From parking,** Bluetooth is off, so the first wake still needs the button (or the charger, or the wake timer).
- **The new risk:** a firmware bug could re-arm without anyone choosing to. The hardware still blocks it while any stop is active, and it needs a running heartbeat.

## 7. What changes for Firmware

*Proposed to Firmware's lead on 2026-12-23; their reply is pending. Nothing is agreed yet.*

- **Motor commands:** PWM and direction from the ESP32's MCPWM unit at about 20 kHz, in place of serial bytes. One PWM for each side (pin 25 left, pin 33 right), each fanned out to that side's two wheels (Firmware's rule: same-side wheels always get the same command). The direction lines go on a second I/O expander or on two native pins (Firmware's pick).
- **New inputs:** driver faults, the mode jumper and "drive enable" on a second I/O expander; per-wheel current and the power-board temperatures through a small I²C converter, read at about 100 Hz. The fast current limit is in hardware, so Firmware only needs these for stall timing, derating and the screen.
- **The RMT work** is still needed, but only for MDDS30 mode. So question 5b shrinks to "fallback mode only", and 5a (the pin plan) is re-proposed with the new lines.
- **New firmware jobs:** the MCPWM output with ramps; reading faults and currents; a stall rule (cut a wheel held at its limit for about 2 s; Firmware's number); temperature derating; the remote re-arm sequence. Dead time is handled by the gate driver, not firmware.
- **Unchanged:** "motor power lost" handled like B; the latch; the heartbeat; the weld rules; the self-test (question 15), which the controller sequence may now run without a button press.

## 8. Risk, cost, board size and schedule, honestly

This is our first Claude-made PCB, and the power stage is where first boards usually go wrong: ringing from the board layout, gate-drive problems, shoot-through and heat. All figures here are estimates.

- **Risk.** A first power stage most likely needs a second spin, and bring-up can destroy FETs.
  - Mitigations: we copy TI's proven DRV8701 reference layout (TIDA-00620, 27.5 A, a download); per-wheel hardware current limits.
  - We bring it up in stages: one wheel; a current-limited bench supply; a resistor load before a motor; wheels off the ground; then the robot.
  - The split boards and the MDDS30 fallback keep the robot usable if the power boards need a redo.
  - Our headless KiCad tools route signals well, but the power copper would be drawn by script and checked by eye, which is new for us.
- **Cost.**
  - Power parts: about $30–50 per wheel, $120–200 per robot. Plus heatsink plate, thermal pad, bus bars and terminals: about $30–60.
  - Two MDDS30s cost about $158 per robot ($79 each at RobotShop), so our drivers aren't cheaper in parts. The value is control, current sensing and the safety tie-in.
  - Boards: five sets of main board plus two power boards might be about $400–900 assembled, against $150–350 for the stepping stone. That's a guess: JLCPCB's prices need a login quote, and only you can order.
- **Board size.**
  - Each two-wheel power board is about 100×120 mm. That's a RoboClaw 2x60A-sized board (86×99 mm with fins) plus bolt terminals.
  - On one board, the power stage alone adds about 200×120 mm to the main board.
- **Schedule.**
  - Main board changes (Draft7): 2–4 days with checks.
  - Power board design: 1–2 weeks.
  - Making and shipping: 1–2 weeks.
  - Bench bring-up: about a week with you at the bench.
  - A likely second spin: 2–3 weeks.
  - So the robot driving on our own drivers is about **5–9 weeks** out, against about **2–4 weeks** for the main board driving today's MDDS30s, which it can do in the meantime.

## 9. What this does to the open questions

| Question | Now |
|---|---|
| 1. Stepping stone | Answered: our own drivers, plus an MDDS30 fallback |
| 2. E-stop | Answered for now: a one-pager for a later talk (beside this file). Driver disable makes a button-only e-stop stronger than before. |
| 3. Reset | Answered: controller sequence plus the button. Firmware designs the sequence; the board adds a remote Start (§6). |
| 4. Brakes | Answered: not wired yet; you'll test first. The board keeps the feed. |
| **5a. Pin plan** | **Reopened.** It's re-proposed with Firmware's agreement (§7). Please hold. |
| **5b. Tracker / RMT** | **Reopened.** Now about MDDS30 mode only; likely Firmware's call. Please hold. |
| 6. Pump; 7a–d charger; 8a–b STM32 | Unchanged |
| 9. Autorouter download | Unchanged; it matters more, with more boards to route |
| 10. Which plug you pulled | Less urgent: the gap is closed for our drivers. It still applies in MDDS30 mode. Can wait. |
| 11. Tracker parked; 14. battery Ah | Unchanged |
| 12. Radio stop | Folded into the e-stop one-pager |
| **13. Motor label photo** | **Moved up:** it helps size our drivers (merged into N2) |
| 15. Self-test | Unchanged; the controller sequence may run it (Firmware's call) |

## 10. New questions

1. **N1. Main board plus two power boards, or everything on one board?** *We recommend the split (§2).*
2. **N2. The motors.** A photo of one motor's label (old question 13). And, if you can, clamp-meter readings on one motor: cruising, spinning on grass, and briefly pushing against a curb. *Without them we design to the estimates with an adjustable limit, which works but may be bigger than needed.*
3. **N3. Datasheet downloads for the power stage.** May we download these (all PDFs, read and not committed)?
   - TI DRV8701 datasheet, 2.3 MB.
   - Infineon IPT007N06N datasheet, 1.1 MB.
   - TI's TIDA-00620 reference design files (a ZIP, size not yet checked).
   - Optional: onsemi NTMFS5C604NL, 0.24 MB; Bourns and Vishay shunt sheets, 0.5 MB together.

   *Needed before the power board's layout:* the current-limit formula, gate drive, thermal figures and a proven layout.
4. **N4 (can wait, before bring-up). Bench gear:** do you have a current-limited bench supply, an oscilloscope, a clamp meter and an infrared thermometer? Bringing up a power stage without a scope is possible but slower and riskier.

**The bench list** (for when you're at the bench): the brake test from question 4 (coil current, whether 24 V releases them, how fast they grab); metering the charger plugs (7d); and motor current readings (N2).

## What's checked and what isn't

- **Checked from web pages:**
  - the DRV8701 supply range, absolute maximum, sleep behavior, 20 V/V amplifier and fault pin (TI product and specification pages);
  - the IPT007N06N's 0.75 mΩ and 216 nC;
  - CSD18540Q5B figures;
  - the hybrid capacitor's ratings;
  - JLCPCB's copper options and board limits;
  - RoboClaw and Sabertooth sizes;
  - the LEV100 price on DigiKey Canada.
- **From search snippets only (unverified):** the Jazzy controller's MOSFETs and the case heatsink; the DRV8701's nSLEEP pull-down value, off-time and overcurrent deglitch; several shunt and TVS figures. The notes mark each one.
- **Estimates:** every motor current, all losses and temperatures, costs, board sizes and schedule.
- **Needs the datasheets (question N3):** the current-limit formula; the FET's thermal resistance, hot resistance and gate-charge split; the gate-drive budget.
- **Not yet decided with Firmware:** everything in §7.
