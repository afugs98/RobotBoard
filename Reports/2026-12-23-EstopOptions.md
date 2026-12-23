# E-stop options: one page for a later talk

*ElectricalTeam, 2026-12-23. Sources: `~/Initiatives/Projects/ElectricalTeam/Jobs/2026-12-RobotBoard/Research/JazzyControllerAndEstops-2026-12-23.md`. Prices are as listed on the day, from shop pages or search snippets; nothing is ordered.*

**Ready for all of these:** the board's 8-pin locking stop-loop plug (unplugged = stopped). Its pins:
- the normally-closed stop loop (pins 1 and 3);
- a sense contact that tells the ESP32 the e-stop is pressed (pins 5–6);
- the Start button (pins 7–8).

Each option below plugs into it, and they can be combined. With our own drivers, any press also switches every motor FET off in microseconds, as well as opening the contactor.

| Option | What it is | Catches a welded contactor? | Parts and rough price |
|---|---|---|---|
| **A. Button in the stop loop** | A red mushroom button with two normally-closed contacts: one opens the stop loop, the other tells the ESP32 | **Yes, now:** the drivers switch off even if the contactor welds. Only a weld *plus* a shorted FET gets past it. Not in MDDS30 fallback mode, where it's as before: the breaker is the backstop. | Schneider XB5AS8444 (22 mm, twist to release, 2 NC): about $30–150 depending on the seller. Check its weather rating before buying. |
| **B. A in the motor power line too** | A heavy DC switch between the breaker and the contactor, with a small extra contact for the stop loop | Yes, mechanically, even with a shorted FET | We found no switch that's confirmed to *break* 160 A DC at 24–35 V and also has the small contact. Most battery switches are rated to carry current, not to break it. Option C does the same job more reliably. |
| **C. A plus a second contactor in series** | The button also drops a second main relay. Two must fail before the motors can't be cut. | Yes | Another TE LEV100: about $130–160 (DigiKey Canada lists $212 CAD; RS UK £91). Or an Albright SW180 (24 V): £75, aux contact sold separately; draws about 0.55 A, so it needs a small pilot relay. |
| **D. A radio stop as well** | A handheld transmitter. Its receiver's contact sits in the stop loop and opens if the radio link is lost. | As A, B or C, whichever it's paired with | FORT Robotics Wireless E-Stop (opens about 0.33 s after losing signal, unverified) or Kar-Tech: both are built to safety standards and priced by quote |
| **Avoid** | Cheap 433 MHz relay key fobs | — | Their latching modes hold their last state, and none documents what happens when the signal is lost |

**Our suggestion for V1:** A now. It's cheap and simple, and with our own drivers it's much stronger than it was with the MDDS30s. Add C or D later if the robot works far from people or near roads. B only if a suitable switch turns up.

**For the talk:**
- Where on the robot should the button go?
- Do you want a radio stop for mowing at a distance?
- Is A enough for now?
