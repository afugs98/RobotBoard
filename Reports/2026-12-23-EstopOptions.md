# E-stop options: one page for a later talk

*ElectricalTeam, 2026-12-23. Sources: `~/Initiatives/Projects/ElectricalTeam/Jobs/2026-12-RobotBoard/Research/JazzyControllerAndEstops-2026-12-23.md`. Prices are as listed on the day, from shop pages or search snippets; nothing is ordered.*

**Ready for all of these:** the board's 8-pin locking stop-loop plug (unplugged = stopped). It carries:
- the normally-closed stop loop (pins 1 and 3);
- a sense contact that tells the ESP32 the e-stop is pressed (pins 5–6);
- the Start button (pins 7–8).

Each option plugs into it, and they can be combined. On our own drivers, any press also stops every motor driver driving in well under a millisecond, before the contactor opens. That's electronic, and it doesn't apply in MDDS30 fallback mode.

| Option | What it is | Covers a welded contactor? | Parts and rough price |
|---|---|---|---|
| **A. Button in the stop loop** | A red mushroom button with two normally-closed contacts: one opens the stop loop, the other tells the ESP32 | **Electronically yes, mechanically no.** The drivers stop driving, but the motor power stays on. A failed driver chip or logic part, or two shorted FETs, could still let a wheel run. Not covered in MDDS30 mode. | Schneider XB5AS8444 (22 mm, twist to release, 2 NC): about $30–150 depending on the seller. Check its weather rating before buying. |
| **B. A, plus a heavy DC switch in the motor power line** | Between the breaker and the contactor, with a small extra contact for the stop loop | Yes, mechanically | We found no switch confirmed to *break* 160 A DC at 24–35 V that also has the small contact. Most battery switches are rated only to carry current. |
| **C. A, plus a second contactor in series** | The button also drops a second main relay. Both must fail before the motors can't be cut. | Yes, mechanically | Another TE LEV100: about US$115–155 (RS UK £91; DigiKey Canada $212 CAD). Or an Albright SW180 (24 V): £75, aux contact sold separately, coil about 0.55 A. Either needs a third button contact or a small pilot relay, because both of A's contacts are in use. |
| **D. A radio stop as well** | A handheld transmitter. Its receiver's output sits in the stop loop and opens if the radio link is lost. | As A, B or C, whichever it's paired with | FORT Robotics Wireless E-Stop (opens about 0.33 s after losing signal, unverified) or Kar-Tech (solid-state outputs): both built to safety standards, priced by quote |
| **Avoid** | Cheap 433 MHz relay key fobs | — | Their latching modes hold their last state, and none documents what happens when the signal is lost |

**Breaking ratings:** neither the LEV100 nor most battery switches publish a DC breaking rating on the pages we could read. Only the SW180 has one (1000 A at 48 V, from a snippet). One point in C's favor: on our drivers, the FETs switch off first, so a contactor normally opens with almost no current flowing. It has to break real current only in the fault case.

**This changes our earlier pick.** On 2026-12-22, Firmware and we jointly picked B: an e-stop in the motor power line. We now suggest A for V1, and C later if you want a mechanical break for a weld plus a failed driver. The reason is that no B switch is confirmed to break the current. Firmware's lead's view, in their words, for you to decide: "in on-board mode, (A) meets our motor rule (a hardware e-stop contactor on the pack, with no firmware in the path), on four conditions: the contactor's datasheet rates it to break about 320 A DC at 35 V; the MDDS30 connector's motor power also comes from after the contactor; a detected contactor weld latches and blocks every arm, Start included, until it's fixed; and the main breaker stays within reach. In MDDS30 mode a weld leaves only firmware's stop command, so we'd want (C) fitted before V1 drives on the floor in that mode."

**Their first condition isn't met yet:** the LEV100's pages publish no breaking rating. Checking it needs the LEV100 datasheet (a download, for your yes) or a different contactor that has one.

**For the talk:**
- Is there an e-stop on the robot today?
- Where should the button go?
- Do you want a radio stop for mowing at a distance?
- Is A enough for now, or do you want C from the start?
