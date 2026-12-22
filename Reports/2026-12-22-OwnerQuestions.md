# Robot board V1: questions for the Owner

*2026-12-22. One list from ElectricalTeam and Firmware, in the order we'd ask them. It replaces the question lists in the options report (§10) and Firmware's notes. Details are in `Reports/2026-12-22-RobotBoardOptions.md`; section numbers below point there.*

**None of these stops the draft schematic.** It carries our recommended answer for each, so a "yes" changes nothing. The first nine (with 5, 7 and 8 split into parts, to ask one at a time) need an answer **before layout**, because a different answer moves a part, a pin or a connector. The last six **can wait**.

Agreed with Firmware as a safety rule (tell us if you object): a trip **latches** until someone presses Start; it never re-arms by itself. Question 3 ("to unplug it") is answered: it meant unplugging the battery for storage.

## Before layout

1. **Build the stepping stone now, with the board driving today's two MDDS30s, and the on-board drivers as V2?** *Yes, recommended (§2).*

2. **E-stop** *(can be taken last among 1–9, whenever you want the e-stop talk)*. **Is there an e-stop on the robot today?** If so, please send a photo or the model so we can check its rating. You said "I will have an emergency stop button on there, and we'll talk about that later", so there may not be one yet. *Our joint pick, with Firmware, works either way: an e-stop in the motor power line, rated to break up to about 160 A while spinning and about 320 A stall bursts (estimates), with a second small contact that also opens the board's stop circuit. One press drops everything at once, the brakes engage, and the board stays on to log it. If today's switch has the rating and a spare small contact, it costs nothing beyond a diode and some rewiring; if there's none, it's a new switch (price not yet researched).* The alternative is a second main relay in series (about $131, estimate), which catches a single weld. With only the board's stop, a welded main relay would defeat the e-stop (§4, "Today vs V1").

3. **Resetting after a trip: only the Start button on the robot, or also from the controller?** *Button only for V1.* From sleep it takes two presses: one wakes the robot, the second arms it. The screen prompts for the second press (§4).

4. **The brakes:** is today's second relay (GPIO23) the one that releases the brake coils, through a fuse and a switch? *If so, we keep the brakes released whenever the robot is armed, as today, until Firmware drives them. As today, an armed robot standing on a slope can roll. One more risk while the jumper is fitted: a single shorted switch in the board's brake and pump feed would release the brakes on a parked robot, so it could roll on a slope, and the coils would drain the battery within about a day. The board warns at its next wake but can't re-apply the brakes. Both go away once Firmware drives the brakes (jumper out)* (§4, §8).

5a. **The pin plan, agreed with Firmware:** yes? *Yes* (§8).

5b. **Firmware's tracker question (their Q7):** send motor commands with the ESP32's pulse unit, which frees the pins the plan needs. Yes? *Yes.*

6. **The sprayer pump:** model, voltage and amps? *A 24 V pump, if you're choosing.*

7a. **The charger and a broken wire:** the board stops driving while a charger is plugged in. If the wire to the socket's third pin breaks, a backup voltage check still works, but it can't see a charger that's plugged in but switched off. So the robot could drive away with the cable attached. Accept that for V1? *Yes, recommended.* The alternative is a socket with a built-in plug-detect switch (part not yet chosen) (§5).

7b. **While charging,** the robot wakes, checks the battery, then sleeps again. OK? *Yes.*

7c. **Do you leave the charger plugged in for long spells?** *Pride says to unplug it after charging.*

7d. **May we meter your chargers' plug wiring** to confirm the pinout? *Needed before we commit the socket's wiring.*

8a. **The STM32's screen:** is a 2–3.5" colour screen what you meant by "a little display"? *We'd leave the STM32 off the first boards either way* (§3).

8b. **Your debug probe:** ST-LINK or J-Link? *We'd fit the standard 10-pin debug header, which both use.*

9. **The autorouter download:** may we download Freerouting 2.6.0 for Apple silicon (`freerouting-cli-2.6.0-macos-arm64.tar.gz`, about 23 MB, GPL-3.0, from Freerouting's GitHub releases)? *Yes to that file. The Java 25 runtime (about 56 MB, GPLv2 with Classpath Exception) only if it needs an outside Java; the 66 MB jar only if the first file can't run at all* (§11).

## Can wait

10. **When the robot "just kept going", which plug did you pull?** The ESP32's power, which V1 catches, or a driver's signal wire, which V1 doesn't catch yet? It tells us how urgently to close that gap (§4).

11. **Tracking while parked:** should the tracker report now and then while the robot is parked? It costs battery. *Off for V1.*

12. **A radio stop as well as the button** (FORT or Kar-Tech)? *Later. The board has the plug either way* (§4).

13. **A photo of one motor's label and the chair's serial sticker.** It tells us exactly which motor we have.

14. **What Ah is printed on your batteries?** It firms up the parking estimate (§7).

15. **A self-test of the hardware stop:** after the first Start, the board would briefly cut its own heartbeat and check that its safety relay (the small relay that holds the robot armed, not the main relay) drops, before any brake releases. This is new since the report. It proves the watchdog and the arming relay work (pin 35 then shows the main relay opened too), and it costs one extra Start press each time it runs (the screen prompts). Waking from parking already takes two presses, so running it on every wake would make three. *Yes, recommended, run once per battery connection or once a day rather than on every wake (Firmware's proposal; how often is their call unless you mind).*
