# Robot board V1: our own H-bridge motor drivers

*ElectricalTeam, 2026-12-23. A follow-up to `2026-12-22-RobotBoardOptions.md`, after your answers to questions 1–7. Research notes, with every source: `~/Initiatives/Projects/ElectricalTeam/Jobs/2026-12-RobotBoard/Research/HBridge*-2026-12-23.md` and `JazzyControllerAndEstops-2026-12-23.md`. The e-stop one-pager is beside this file. Nothing has been bought, installed, downloaded or ordered.*

## The short version

- **Four full H-bridges, one per wheel: 16 MOSFETs and four gate-driver chips.** Our pick is TI's DRV8701 gate driver with 60 V MOSFETs in a modern surface-mount package (Infineon IPT007N06N, TOLL, 0.75 mΩ). Each wheel gets its own current limit, in hardware.
- **We recommend splitting it:** the main board, plus two identical two-wheel power boards (front and rear), each doing one MDDS30's job. The same plug on the main board takes either our power board or an MDDS30, so the main board is never a loss. Everything on one board also works; it's question N1.
- **It needs a heatsink.** Our parts lose about 6–10 W per wheel in a long spin (estimate), and about twice that at the current limit. That's more than a bare circuit board can shed. The Jazzy's own controller uses its aluminum case as the heatsink, so we'd mount the power boards on an aluminum plate or the frame.
- **Safety gains a layer.** Any trip now also stops every driver driving, in well under a millisecond, before the contactor opens (an electrical brake then sleep, or straight to sleep; §4). On our drivers the loose-signal-wire gap goes away; in MDDS30 fallback mode it stays as before. The contactor, the precharge and the e-stop plug stay. A welded contactor is still a real fault (§4).
- **The honest cost:** more design time, more risk and more money than the stepping stone. It isn't cheaper than buying MDDS30s; it buys control, current sensing and the safety tie-in. The main board can drive the robot with today's MDDS30s while the power boards are being proven, but Firmware wants a second contactor fitted first in that mode (§8).
- **Firmware:** motor commands become PWM and direction (MCPWM). The interface is agreed with Firmware's lead (§7). Your yes to 5a and 5b covers these redone versions.

## 1. What we're sizing for (per motor)

You're right that it's four motors. Every figure below is **per motor**. The 160 A and 320 A in earlier notes are totals for all four. All are estimates (Pride publishes no motor ratings); we'd still like to measure them (question N2). Firmware's old notes say the motors draw about 10–20 A when loaded, which fits.

| Case | Per motor | All four | How sure |
|---|---|---|---|
| Straight on flat grass | 4–11 A | 16–44 A | low-medium |
| Spin in place on grass | 20–40 A | 80–160 A | low: measure |
| Stalled (curb, stuck) | about 100 A (60–120 A) | up to about 400 A | low-medium |

- **With our own drivers, we choose the stall figure.** Each wheel's driver limits its own current, cycle by cycle, in hardware. We'd start at **about 60 A per wheel**, adjustable by a resistor, so a stall burst is at most about 240 A in total. We also propose that firmware cuts a side that sits at its limit for about 2 s (Firmware's starting setting). For comparison, the MDDS30 allows 80 A per channel for about a second.
- **Our design point:** 40 A per wheel continuous (a long spin) and 60 A for a few seconds. We'd raise the limit only after thermal tests on the built board.
- **The Jazzy's own controller,** as a reference: a PG Drives GC2 or GC3, rated 40 A. We couldn't confirm whether that's per motor or in total.
  - One forum post (unverified, about a related PG model) says the 40 A unit uses eight 40 V TO-220 MOSFETs (likely Infineon IRF1404Z, 3.7 mΩ), clamped to the finned aluminum case.
  - So they're ordinary power MOSFETs, as you remember, but the case is their heatsink.
  - A second search for board photos found none with readable part numbers. The eBay listings with photos refused automated reading, and Firmware's old notes don't have it either.
  - Our pick has about 20–40 % of their resistance per switch, depending on whether they're paralleled.

## 2. Two ways to build it

| | **Main board + two power boards** (recommended) | Everything on one board |
|---|---|---|
| What it is | Main board (Draft6's brains and safety, plus the motor interface), and two identical power boards, front and rear, each driving two wheels. Each plugs into the main board with a locking cable. | One board with the main board's circuits and all four H-bridges |
| If a driver fails | Swap or fix that power board. Or plug an MDDS30 into the same port and keep driving. | Rework the board, or unbolt its motor wiring and run MDDS30s from its fallback port |
| A design mistake in the power stage | Redo one small board; the main board isn't touched | Redo the whole board, logic included |
| Heavy copper (2 oz) | Only on the small power boards | On the whole, bigger board |
| Heatsink | Each power board on a plate or the frame, like the Jazzy's controller | The whole board on a plate |
| Schedule | The main board can be made first and drive the robot with MDDS30s while the power boards are proven | Nothing ships until the power stage is ready |
| Cost | A bit more in connectors and one cable per board (about $10–20 per robot, estimate) | One board, but a bigger 2 oz board for everything |
| Loose cable | The power board's drivers stay asleep if its cable comes off (pull-downs), unlike the MDDS30 | No cable |
| Contactor | One per power board becomes an easy option (§4) | One shared |

Both meet your two goals: our own drivers, and a board that isn't a loss if a driver fails. We recommend the split because a first power stage is the part most likely to need a second spin, and the split keeps that away from everything else.

## 3. The power stage, one wheel at a time

| Part | Pick | Why, and the alternatives |
|---|---|---|
| Topology | Full H-bridge, 4 N-channel MOSFETs, PWM at about 20 kHz (above hearing), low-side FETs switched in sync | Standard for brushed motors; drives and brakes both ways |
| MOSFETs (4 per wheel, 16 in all) | **Infineon IPT007N06N**: 60 V, 0.75 mΩ max, TOLL (surface mount); at LCSC (figures from LCSC's listing) | Lowest loss we found. Runner-up: onsemi NTMFS5C604NL (1.2 mΩ, 5×6 mm). Easiest to buy: TI CSD18540Q5B (2.2 mΩ max, in JLCPCB's library), which runs about twice as hot. |
| Voltage class | **60 V** | 40 V leaves too little room over 29.4 V on charge plus regen and ringing; 80 V costs resistance |
| Gate driver (1 per wheel) | **TI DRV8701E**: one chip per H-bridge, 5.9–45 V (47 V absolute maximum, from a page whose tables didn't render fully), built-in current limit, shunt amplifier, a fault output and (we believe) an "at the limit" output, to confirm in the datasheet | The most voltage margin of the single-bridge chips, and no software setup. Its sleep pin has an internal pull-down: low or floating means asleep, all FETs off. LCSC showed the DRV8701 out of stock (snippet), a supply risk to check before ordering. Runner-up: DRV8706-Q1 (better diagnostics, but 40 V absolute maximum and no built-in current limit). |
| Current limit | The DRV8701's chopper: past the set level, it switches the drive off for a fixed time, every cycle | About 60 A per wheel to start (§1). The exact setting formula needs the datasheet. |
| Current sensing | A 0.5 mΩ shunt in each bridge's return (Bourns CSS2H-2512R-L500F, rated 6 W), read by the DRV8701's amplifier, then filtered (about 200 Hz) to an 8-input I²C converter | It feeds the hardware limit and Firmware's readings. It sees current only while the bridge drives, not while it brakes. That's enough for limits and stall timing. Alternatives later if needed: an in-line amplifier (TI INA241) or a Hall sensor (Allegro ACS772). |
| Bulk capacitors | About six 220 µF 50 V hybrid capacitors per wheel (Panasonic EEHZU1H221V, 5.2 A ripple each), plus ceramics at the FETs, plus some larger electrolytics at the supply input | The switching ripple is up to about 20 A per wheel. Ordinary electrolytics alone would need 13–19 per wheel. |
| Clamps | A TVS across the motor supply (SMDJ33A class, clamps at about 53 V, below the FETs' 60 V). Plus a small filter and clamp on each driver chip's supply, because 53 V is above the driver's 47 V. | A TVS catches spikes; it can't absorb sustained regen, which the contactor's diode returns to the pack, as in Draft6 |
| Motor and supply terminals | Bolt-on press-fit terminals (Würth REDCUBE, M5 or M6, rated 130–250 A by Würth, conditions not stated), each wheel's pair labeled M+ and M− and keyed or color-coded | Plug-style parts (XT90 board version 30–40 A, PowerPole 45 A) are too small for 60 A bursts. Whether JLCPCB fits press-fit parts is unconfirmed. A motor wired backwards would make that side's wheels fight, so polarity must be hard to get wrong. |
| Copper | 2 oz outer copper; wide pours plus soldered copper bus bars on the high-current paths | 40 A needs about 16 mm of 2 oz copper for a 20 °C rise (our IPC-2221 estimate). JLCPCB offers 2 oz outer copper on multilayer boards; heavier only on 2-layer boards. |

**Heat** (estimates; the FET's own thermal figures need its datasheet):
- Per wheel, at 40 A continuous: about 4 W in the FETs and 0.8 W in the shunt. Switching loss is 1–4 W: the DRV8701's modest gate drive (at most 150 mA on, 300 mA off) switches this large FET slowly. **So about 6–10 W per wheel, or 25–40 W for four, in a long spin.** At the 60 A limit, about twice that, for seconds.
- A surface-mount FET on bare 2 oz copper sheds about 1–2 W (our estimate). So the power boards need a path to metal: an insulated thermal pad from the board's underside to an aluminum plate or the frame. A fan is a fallback, but it's a failure point and a dust trap on a mower. Each power board gets a temperature sensor, so Firmware can derate when hot.

**Two things to check first, in the datasheets (question N3):**
- **Gate drive:** this FET's large gate charge (216 nC) takes about 1.4 µs to switch on and 0.7 µs to switch off with the DRV8701. That's longer than its typical 380 ns dead time, so it's safe only if the chip waits for each gate to fall before turning the other on.
- **Gate current:** about 4–9 mA at 20 kHz, from the chip's charge pump.

If either is tight, we'd use a smaller FET or drop the PWM to about 16 kHz.

**Precharge gets re-sized once the bus capacitance is set.** Draft6's 47 Ω suits up to about 4.5 mF. Our bridges' hybrid capacitors alone come to about 5.3 mF, plus tolerance, the input electrolytics, and the MDDS30s' unmeasured capacitance in fallback mode. A smaller resistor (about 33 Ω, say) also works harder: about 23 W peak and 51 J into a dead bus, against 16 W and 36 J now. So its rating and thermal cutoff get re-checked, and the bus takes about 4–5 s rather than 3 s to drain after a stop (estimates).

## 4. How it ties into the safety chain, brakes and e-stop

**What's new:**
- **The drivers' sleep pins follow the safety chain.** A driver can wake only when all three are true:
  - the latched chain signal that allows the contactor;
  - Draft6's "contactor closed" signal, so the bridges can't load the precharge;
  - Firmware's "drive enable".

  The e-stop's own sense contact also goes straight to the enable, as a second path that doesn't depend on the latch relay.
- **What a trip does:** e-stop, stop loop open, watchdog, charger lockout or latch relay drop stops all four drivers driving in well under a millisecond, long before the contactor opens. Our joint recommendation with Firmware is that it forces an electrical brake and the drivers sleep up to about 1 s later (below). If you prefer plain coast, the drivers go straight to sleep (the datasheet gives 100 µs to enter sleep).
- **With a welded contactor,** an e-stop press still switches every FET off, so the motors stop being driven. But the power stays on, and stopping the wheels now depends on the electronics working. A failed logic part, a driver chip failed on, or two shorted FETs on opposite corners of a bridge could still let a wheel run, and the fuse wouldn't catch it, because a running motor draws normal current. The faults can share a cause, too: a big fault current is one way a contactor welds. **Only a mechanical break covers that:** a second contactor or a motor-line e-stop (one-pager options B and C).
- **The loose-signal-wire gap closes on our drivers.** On one board there's no driver wire. On power boards, a missing cable leaves the drivers asleep. In MDDS30 fallback mode the gap is as before.
- **Faults:** each DRV8701 reports overcurrent, undervoltage and overheating, plus (we believe) an "at the limit" signal, to Firmware.
- **Brake or coast on a trip** (our joint recommendation with Firmware's lead, for your yes):
  - Firmware's zero command brakes electrically: both low-side FETs on.
  - For a trip, we propose **brake, then coast**, in hardware:
    - Each side's PWM passes through an AND gate with the chain, and the e-stop's sense path feeds the same gate. Any trip, an e-stop press included, forces an electrical brake at once.
    - Every input to the drivers' sleep pins (the chain, "contactor closed" and the e-stop sense) goes through a hold on its way down only, so the drivers stay awake to brake. Then they sleep and the wheels coast. The hold aims for about 1 s, and is at least 0.5 s. On the way up there's no added delay: firmware waits about 5 ms after motor power returns.
    - The bus capacitors power the drivers during the hold. Draft6's bus drain switches on at the trip and would sag the bus to the drivers' 5.8 V cut-out in about a second, so in Draft7 the drain waits out the same hold. If the bus sags early anyway, the drivers simply let go and the wheels coast.
    - While the brakes aren't wired, that's the only thing that actively slows the robot on an e-stop at speed.
    - If the brake part fails, the robot coasts, no worse than plain coast. If the AND gate failed stuck on, the drive would carry on for up to that 1 s, on whatever charge is left in the bus capacitors once the contactor opens.
  - If you prefer plain coast, the hold goes and the drivers sleep at once.
  - **Pushing the robot** after a trip, with the contactor open and the breaker closed: the motors charge the bus through the FETs, and the contactor's regen diode passes anything above the pack voltage back into the pack. So the bus can't rise much above the pack, even rolling downhill. With the breaker open, only the bus drain and the TVS hold it down. So the old rule stays: don't push the robot with the breaker open.
  - Braking current skips the shunt, so the current limit doesn't see it. From top speed it starts near 80 A per wheel and falls as the robot slows. How long it lasts depends on the robot's weight and speed. On grass, a hard brake on all four wheels will likely skid, and it jolts the gearboxes and a full tank. (Estimates; the FETs' rating to confirm.)
  - The same goes for Firmware's B stop. Whether B stops at once or ramps over about 0.3 s is your call (question N5).

**What stays the same:** the latch with Start; the watchdog; the charger lockout; the brake and pump feed, on only while armed with motor power on; the regen diode around the contactor; and the stop-loop plug, ready for any e-stop on the one-pager.

- **Re-sized:** the precharge (§3).
- **Still open, and sharper now:** contactor and fuse sizing. The design point is 160 A in a long spin and 240 A in bursts, against the LEV100's 100 A continuous and 200 A for 3 minutes. With two power boards, one contactor per board is a natural option. We'd settle it after the motor measurements (N2).
- **Back-feed:** nothing from the main board's always-on 3.3 V (pull-ups, I²C or enable lines) may feed a power board while parked. The parking budget holds only if that's true.

**Brakes:**
- You'll wire and test them first. The board keeps its brake feed as designed, and adds a sense on each brake.
- Awake, the sense tells whether each coil is powered, unpowered or not connected (a broken wire). It can't tell from the wiring whether the brake has mechanically released.
- Firmware's old notes put each coil at 20–100 Ω, so four could draw up to about 5 A, right at Draft6's 5 A brake fuse. We'll re-check the fuse after the bench test.
- Which of your scope readings means which state goes on the bench list.
- Until the brakes are wired, a tripped or parked robot can roll on a slope, because the wheels coast.

| Layer | Catches | Doesn't catch |
|---|---|---|
| Driver stop from the chain (new) | Every chain trip, in well under a millisecond, on our drivers. With a welded contactor, it still stops the motors being driven. | A failed logic part, a driver chip failed on, two shorted FETs in a bridge; MDDS30 mode |
| Per-wheel current limit (new) | Stalls and shorts across a motor, cycle by cycle | A motor lead shorted to the negative or frame, which only the fuse catches; slow overheating just below the limit (Firmware's derating and the chip's thermal shutdown); braking current |
| Contactor (as before) | Cuts all motor power on any trip | A weld |
| Watchdog, e-stop, charger lockout (as before) | As in the 2026-12-22 report | As before |

## 5. The fallback to MDDS30s, and how you pick

- **The port:** each drive port on the main board (front and rear) carries both our power board's signals and the MDDS30's serial line. An MDDS30 plugs in with a short adapter cable. Pins 25 and 33 carry PWM in on-board mode and serial in MDDS30 mode, depending on the jumper.
- **Picking: a 3-pin jumper, labeled "change only with power off"** (agreed with Firmware):
  - "On-board": only our drivers can wake.
  - "MDDS30": the jumper itself holds our drivers asleep, and only the MDDS30 outputs work.
  - No jumper: both are dead in hardware.
  - Firmware reads the jumper twice: on a native pin (GPIO14, through 47 kΩ and a small filter capacitor, since that pin may toggle at boot) and on the I/O expander. If the two disagree, or the jumper moves while powered, firmware stops the heartbeat so the contactor drops. It then refuses to arm until a reboot.
  - It drives our bridges only after both copies read "on-board" and its PWM runs at 0 %.
- **Why not zero-ohm links:** changing them needs a soldering iron.
- **Why not firmware alone:** running in the wrong mode is dangerous either way. Serial's idle-high looks like full speed to our bridges, and PWM looks like random commands to an MDDS30. The jumper makes the hardware refuse the wrong one.
- **Pin pulls** (agreed with Firmware): pins 25 and 33 get a 4.7 kΩ pull-down, strong enough to beat the ESP32's own internal pull-up, so a floating pin is 0 % on our bridges. The MDDS30 path goes through an inverting buffer, so a resting pin still looks like serial idle to an MDDS30, and firmware sends inverted serial. Firmware sets the invert from the board-ID strap, so the same firmware still runs today's robot. A side benefit: serial reaching our bridges by mistake now idles at 0 %, not full speed.
- **Switching over** also means moving the motor wires and the contactor's output from our power stage to the MDDS30s: a few bolts on the frame. The MDDS30s' motor power comes from after the contactor, as today.

## 6. Re-arming from the controller (your answer to question 3)

Agreed with Firmware's lead; the sequence and lists are theirs, for you to confirm.

- **The board:** a "remote Start" line from the first I/O expander, with a pull-down, into the same Start circuit as the button.
  - Only a fresh off-to-on edge makes one Start pulse. Firmware holds it high for at least 100 ms, then low for at least 500 ms before the next request. A stuck line, a reset or a power-up makes no edge.
  - It goes through the same hardware gate as the button: no arming while the e-stop or stop loop is open, the charger is in, or the watchdog isn't happy.
  - A trip still latches until a deliberate re-arm, and the Start button stays.
  - The hardware can't tell this pulse from the button, so only firmware keeps some re-arms button-only.
- **Firmware's sequence:**
  - After a trip, with the controller connected and both triggers released, B released and both sticks centered, hold **View and Menu** (the small buttons either side of Share) for **2 s**.
  - The controller rumbles twice and firmware sends the pulse.
  - Letting go early, or touching a trigger, B or a stick, cancels it.
  - When motor power returns, the motors stay at zero until the usual "let go".
  - The screen says which re-arm is allowed: "HOLD VIEW+MENU 2s" or "PRESS START AT ROBOT".
- **Button only** (Firmware's list):
  - the first arm after any reset, power-on or wake from parking;
  - any latched fault (a weld, precharge, the brake and pump feed, an arming timeout), the latch relay pulling in with no Start seen, or a stuck Start;
  - an e-stop press (needs the e-stop's own sense contact, option A);
  - a charger unplug;
  - a second trip within 10 s of a controller re-arm;
  - anything firmware can't explain.
- **The controller may re-arm** after a radio stop is released, a healed break in the stop loop, a brief dip of the latch relay with no board reset (firmware calls it a "power blip"), or a heartbeat trip from a stalled control loop. The last one is worth your view: the loop stalled once, so a remote re-arm trusts it to run again.
- **The new risk:** a firmware bug could re-arm without anyone choosing to. It's narrowed three ways:
  - only the 2 s two-button hold makes the pulse;
  - the hardware still refuses while any stop is active;
  - the motors stay at zero until "let go".
- **The self-test** (question 15) can now be re-armed from the controller.

## 7. What changes for Firmware

**Agreed with Firmware's lead (2026-12-23), pending your yes:**
- **Motor commands:** two PWM signals from the ESP32's MCPWM unit at about 20 kHz, pin 25 for the left side and pin 33 for the right. Each is fanned out to that side's two wheels, so the same-side rule holds in hardware.
- **Direction:** on a second I/O expander (a 16-input TCA9535). Firmware changes a side's direction only at zero, reads it back, and drives only once it matches. Direction lines and "drive enable" are pulled to off.
- **Inputs on that expander:** each side's fault and "at the limit" lines, the two jumper bits and the four brake senses. Per-wheel current, the power-board temperatures and the charger's third pin go through an 8-input I²C converter, read at about 100 Hz in a background task. The fast current limit is in hardware, so firmware needs these only for stall timing, derating and the screen.
- **Remote Start** on the first expander's spare pin (§6). The jumper's native sense goes on GPIO14.
- **The RMT motor output** (Firmware's branch `RmtMotorOutput`, built and reviewed, not yet run on hardware) becomes MDDS30 mode on V1.
- **New firmware jobs:**
  - the MCPWM output with ramps;
  - direction through the expander;
  - a per-side stall rule and temperature derating;
  - current and temperature telemetry;
  - logging the brake senses, which gate nothing until you decide what they should do;
  - the remote re-arm.

  Per-wheel direction swapping becomes a per-side setting, because the board fixes each wheel's pairing. A per-wheel direction check, wheels off the ground, goes on the bench list.
- **Charging:** while a charger is present, the board stays fully awake at its normal rhythm (status every 2 s), often for a day or two (your answers to 7b and 7c). The awake draw is roughly 0.1 A at 24 V (estimate, more while the tracker transmits).
  - A charger in float covers that easily.
  - A charger that switches fully off when done doesn't. The pack then drains about 2–3 Ah a day: about 15 % of a 30–34 Ah pack over two days, so it's no longer full when you come back, though it isn't harmed.
  - A 0.1 A load is probably too small to stop a smart charger from finishing (estimate; we'd check with your chargers on the bench).
  - Firmware will spot that: if a charger is still detected but the pack stays below about 26.4 V for a while, the board goes back to its normal sleep cycling (the exact timing gets settled in their code).
- **Unchanged:** "motor power lost" handled like B; the latch; the heartbeat; the weld rules.

Also agreed: the pin pulls with an inverting MDDS30 buffer (§5), and brake-then-coast on a trip (§4) as our joint recommendation.

## 8. Risk, cost, board size and schedule, honestly

This is our first Claude-made PCB, and the power stage is where first boards usually go wrong: ringing from the layout, gate-drive problems, shoot-through and heat. All figures here are estimates.

- **Risk.** A first power stage most likely needs a second spin, and bring-up can destroy FETs.
  - We start from TI's DRV8701 reference layout. That's TIDA-00620, a download: a starting point, not proof, since it's rated 27.5 A without a heatsink.
  - Per-wheel hardware current limits.
  - Bring-up in stages: one wheel, a current-limited bench supply, a resistor load before a motor, wheels off the ground, then the robot.
  - The split boards and the MDDS30 fallback keep the robot usable if the power boards need a redo.
  - Our tools are a known weak spot. Laying out the power copper headless, by script, is new for us, and the signal autorouter waits on question 9.
- **Cost.**
  - Power parts: about $30–50 per wheel, $120–200 per robot.
  - Heatsink plate, thermal pad, bus bars and terminals: about $30–60.
  - Two MDDS30s cost about $158 per robot ($79 each at RobotShop), so our drivers aren't cheaper in parts. The value is control, current sensing and the safety tie-in.
  - Boards: five sets of a main board plus two power boards might be about $400–900 assembled, against $150–350 for the stepping stone. That's a guess; JLCPCB's prices need a login quote, and only you can order.
- **Board size.**
  - Each two-wheel power board: about 100×120 mm. That's a RoboClaw 2x60A-sized board (86×99 mm with fins) plus bolt terminals.
  - On one board, the power stage adds about 200×120 mm to the main board.
- **Schedule.**

  | Step | Time |
  |---|---|
  | Main board changes (Draft7) | 2–4 days with checks |
  | Power board design | 1–2 weeks |
  | Making and shipping | 1–2 weeks |
  | Bench bring-up, with you at the bench | about a week |
  | A likely second spin | 2–3 weeks |

  So the robot driving on our own drivers is about **5–9 weeks** out. The main board driving today's MDDS30s is about **2–4 weeks** out, and it can do that in the meantime.
  - **One condition from Firmware:** in MDDS30 mode, a welded contactor leaves only firmware's stop command, so they want a second contactor (one-pager option C) fitted before V1 drives in that mode. That's about US$115–155, plus a button contact or a small pilot relay, unless you decide otherwise.

## 9. Your answers, and what they reopen

| Question | Now |
|---|---|
| 1. Stepping stone | Answered: our own drivers, plus an MDDS30 fallback |
| 2. E-stop | **Deferred** to a later talk; the one-pager is ready. It changes our earlier joint pick with Firmware (see the one-pager). |
| 3. Reset | Answered: the controller sequence plus the button (§6) |
| 4. Brakes | Answered: keep the feed, add per-brake sensing; you'll test first |
| 5a. Pin plan, 5b. RMT | Yes from you, once redone. The redone plan is now agreed with Firmware (§7). RMT now serves MDDS30 mode only. |
| 6. Pump | Answered: the board's existing electronic switch (not a relay) feeds your 24-to-12 V converter, about 4.6 A at 100 W, within its 10 A fuse. We'll size it for the converter's switch-on surge. |
| 7a, 7d. Charger pin | Answered: the third pin comes in on a 2-way screw terminal from your terminal strip. The board reads it both as a wake input and as a voltage, so the bench can show what it does. The hardware lockout gets a link, fitted with the lockout active, so it can be bypassed if the pin isn't an inhibit. The backup voltage check stays. Drive-away with the cable attached stays possible if that pin isn't an inhibit; noted, not designed around. |
| 7b, 7c. Awake while charging | Answered: fully awake at the normal 2 s rhythm, for a day or two at a time (§7) |
| 8a–b, 9, 11, 14, 15 | Unchanged. Question 9 (the autorouter) matters more now, with more boards to lay out. |
| 10. Which plug you pulled | Less urgent: the gap is closed on our drivers. It still applies in MDDS30 mode. |
| 12. Radio stop | Folded into the e-stop one-pager |
| 13. Motor label photo | Moved up into N2 |

## 10. New questions

1. **N1. Main board plus two power boards, or everything on one board?** *We recommend the split (§2).*
2. **N2. The motors.** A photo of one motor's label (old question 13). And, if you can, clamp-meter readings on one motor: cruising, spinning on grass, and briefly pushing against a curb. *Without them we design to the estimates with an adjustable limit, which works but may be bigger than needed. They also size the contactor.*
3. **N3. Datasheet downloads for the power stage.** May we download these (all PDFs, read and not committed)?
   - TI DRV8701 datasheet, 2.3 MB;
   - Infineon IPT007N06N datasheet, 1.1 MB;
   - TI's TIDA-00620 reference design files (a ZIP, size not yet checked);
   - optional: onsemi NTMFS5C604NL, 0.24 MB; Bourns and Vishay shunt sheets, 0.5 MB together.

   *Needed before the power board's layout:* the current-limit formula, the gate-drive timing, the "at the limit" output, the thermal figures and a proven layout.
4. **N4 (can wait until bring-up). Bench gear:** do you have a current-limited bench supply, an oscilloscope, a clamp meter and an infrared thermometer? Bringing up a power stage without a scope is possible, but slower and riskier.
5. **N5 (can wait). The B button:** stop the wheels at once (a hard electrical brake; whether the MDDS30 does that today isn't checked), or ramp to a stop over about 0.3 s? *A short ramp is gentler on the gearboxes and the grass.*

**The bench list** (for when you're at the bench):
- the brake test: coil current (and so the brake fuse), whether 24 V releases them, and which scope reading is engaged and which released;
- the charger plugs and the third pin, with your chargers and spare sockets (7a, 7d);
- motor currents (N2);
- each wheel's direction, wheels off the ground.

## What's checked and what isn't

- **Checked from web pages:**
  - the DRV8701's supply range, sleep behavior and pull-down, amplifier and fault pin (TI's product and specification pages);
  - the IPT007N06N's 0.75 mΩ and 216 nC (LCSC's listing);
  - the CSD18540Q5B's figures;
  - the hybrid capacitor's ratings;
  - JLCPCB's copper options and board limits;
  - the RoboClaw and Sabertooth sizes.
- **From search snippets only (unverified):** the Jazzy controller's MOSFETs; the DRV8701's off-time and overcurrent figures and its LCSC stock; several shunt and TVS figures. The notes mark each one.
- **Estimates:** every motor current, all losses and temperatures, the braking current, costs, board sizes and the schedule.
- **Needs the datasheets (N3):** the current-limit formula; the FET's thermal resistance, hot resistance and gate-charge split; the gate-drive timing and dead time; the FETs' rating for braking current.
- **Firmware's view** on the e-stop change is quoted in the one-pager.
- A separate checker read this report before it reached you; its findings are fixed.
