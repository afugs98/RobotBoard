# Controller architecture: ESP32 and STM32H7 (Q8a, Q8b)

*ElectricalTeam, 2026-12-23. Planning only: nothing is built or ordered. This page is ours; Firmware's views are quoted where used. Estimates are labeled. Detail is in the appendices.*

![Block diagram](2026-12-23-ControllerArchitecture-Blocks.svg)

**V1 drives from the ESP32, as you said.** The H7 module is fitted on the development robot only, and sits unprogrammed until you want it, and the small 2.5" screen hangs off the ESP32. The big screen waits for V2.

**The snag:** today LCSC (JLCPCB's parts store) has **no leaded (LQFP) dual-core H7 in stock**, ours included; one industrial-grade H745IIT3 shows a single piece. Only the ball-grid versions are stocked, and we judge a ball-grid chip needs a 6-layer board.

| Option | Main board | Main risk | Extra cost, 5 robots (estimate) | Our view |
|---|---|---|---|---|
| A. H7 on the main board, leaded | 4 layers | Chips must be bought in or sent by you; stock can vanish; buying in adds 9–20 business days to the whole board | None beyond parts | Fine if chips turn up |
| B. H7 on the main board, ball-grid | **6 layers** | Ball-grid on our first board; the whole board pays for the H7 | The whole main board at 6 layers | No |
| **C. H7 on a plug-in module** | 4 layers | One more connector in the robot | About US$40–130 in boards plus about $35–45 of parts per module; 1–2 days' design | **Our pick** |
| **D. Your discovery board as the H7, on the bench** | 4 layers | A cable; bench only | About US$30–60 for adapters; under a day | **Yes, until the module exists** |
| E. Two separate chips | — | Drops the dual-core plan | Not costed | Only if you want a hard guarantee (below) |

No option needs hand wiring. The H7 isn't on V1's critical path, since V1 drives from the ESP32.

**Your condition, that an M7 crash can't do anything stupid:**
- **In hardware:** controller commands never pass through the M7: they go straight from the ESP32 to the M4. In mode B, if the M4 stops or the H7 resets for any reason, the safety chain trips and the wheels brake.
- **Not in hardware:**
  - **A runaway M7 could, in principle, scribble on the M4's settings while the M4 keeps its heartbeat going,** because nothing in this chip walls the cores apart. Firmware's guards cover it: memory fences, the M4 re-checking itself every tick, and write-protected M4 code. Only two separate chips (E) would close it in hardware.
  - **Future Linux commands do pass through the M7** (checked there, then the mailbox). A runaway M7 forwarding bad ones isn't caught in hardware either; the M4's own limits and the 100 ms command timeout bound it. We don't think that's needed, but it's your call.
  - **One loose PWM pin on the module** brakes one side while the other drives. We propose two read-back lines so the M4 catches it.

  Appendix D has every case.

**Questions for you:**
1. **Which H7 demo board do you have?** The model is printed on it (for example STM32H745I-DISCO).
2. **Module (C) with your demo board on the bench meanwhile (D)?** That's our recommendation.
3. **Your clone ST-LINKs:** a photo of each dongle's label. If they all share one pinout, we'll fit a matching header.
4. **Which Nucleo boards do you have?** Nucleo-64s work as debug probes for our board; ST staff say Nucleo-144 H7 boards can't without hardware changes.
5. **H7 chips, if LQFP stays out of stock:** buy them in (JLCPCB's global sourcing, 9–20 business days, and a paid order can't be canceled; or you send chips to JLCPCB), or go to the stocked ball-grid chip on a 6-layer module? **We'd pick the ball-grid module** if there's still no leaded stock when Draft7 is done: only the small module pays for 6 layers, and nothing waits on a purchase.

**Nothing to download:** ST's reference manual, datasheet, errata, dual-core safety manual and the discovery and Nucleo-64 manuals are already fetched under your standing yes. If your board isn't the H745I-DISCO, we'll fetch its manual.

---

## Appendix A. Stock (LCSC, 2026-12-23)

| Part | Package | Stock | Price, 1 pc |
|---|---|---|---|
| STM32H745ZIT6 (our pick) | LQFP144 | 0 | $26.57 |
| H745IIT6, H745BIT6, H747IIT6, H755ZIT6 | LQFP | 0 | — |
| H745IIT3 (industrial grade) | LQFP176 | 1 | — |
| **H745XIH6** | Ball-grid, 265 balls, 0.8 mm pitch | **203** | $15.47 |
| H747XIH6 | Ball-grid | 27 | $22.75 |
| H757XIH6 | Ball-grid | 574 | $8.71 (real in LCSC's data, oddly cheap) |
| H723VGT6 (single-core, for contrast) | LQFP100 | 1523 | $12.40 |

- **No dual-core H7 comes in LQFP100,** per LCSC's listings and our own knowledge; ST's package table timed out.
- **Elsewhere:** search snippets (unverified) say DigiKey has about 619 H745ZIT6 and Future 240 with a 20-week lead.
- **Buying them in:** JLCPCB's global sourcing buys parts in for you in 9–20 business days, and a paid order can't be canceled; or you can send chips to JLCPCB yourself. Either way it's a purchase.
- **Layers:** JLCPCB's limits are a 0.15 mm via hole with a 0.25 mm pad and 0.09 mm track and gap. Filled, capped vias are standard from 6 layers. A 265-ball chip at 0.8 mm probably fans out on 6 layers with vias beside the pads; 4 layers is unlikely. This is our judgment, not a published rule.

## Appendix B. The options in detail

**C. The module (our pick).**
- **About 50×60 mm, plugged onto the main board on a 2×20 2.54 mm header** (size an estimate) with two M3 screws. Pin budget (estimate): about 18 signals, 4 power, 8 grounds spread along it (Firmware asked for "several"), about 10 spare for V2. JLCPCB fits the headers on both boards.
- **Two possible builds, the same socket:**
  - the leaded H745ZIT6 on 4 layers, if chips can be bought in;
  - the stocked ball-grid H745XIH6 on 6 layers.
- **On the module:**
  - the H7, the crystal and the Ethernet chip and jack (LAN8742A, HR911105A);
  - its own 3.3 V supply, fed from the battery side **before** the contactor through a load switch the ESP32 turns on when the robot wakes, in both modes. Parked, the ESP32 turns it off, so it adds only the switch's and the third expander's leakage (a few µA) to the parked drain. The enable sits on an always-powered expander the ESP32 owns, with a pull-down, so the module is off at battery connect. An ESP32 crash in mode B leaves the module powered (the expander holds its outputs), and the M4 sees the link go quiet, ramps to a stop, then withholds the heartbeat so K1 drops and latches until Start. With the robot stopped, the ESP32 can power-cycle the module to recover a hung H7 (agreed with Firmware). It mustn't hang off the contactor's switched 24 V: in mode B, arming needs the M4's heartbeat, so the robot could never arm.
  - **Power-up order in mode B:** the ESP32 powers the module, the H7 boots, Firmware's 1.2 s hold-off passes, the heartbeat starts, and only then does Start arm the chain. The H7's power-on reset happens before arming, so the stretcher's trip is harmless;
  - the debug and log headers, the reset button and the BOOT0 jumper.

  While the module is off, every line into it goes through a small series resistor (about 100–330 Ω, kept small against the 10 kΩ pull-downs), and Draft7 checks each for back-feed, as for the tracker.
- **With no module fitted, the main board runs fully in mode A.** The H7 can't hold up V1. Our default: the module is fitted on the development robot only, until you choose mode B.
- **For V2:** a new module with the big chip, memory and panel connector can use the same socket if we plan the 40 pins with V2 in mind.
- **Downside:** one more connector in the robot. Firmware now accepts a screwed module for driving outdoors (they'd first asked for a soldered H7), on these conditions, all of which we adopt:
  - a two-row, gold-contact header;
  - threadlocker or locking nuts on the screws;
  - several ground pins spread along the header;
  - the pull-downs and reset stretcher, so a pulled module fails to a stop;
  - a shake test at the bench, wheels off the ground.
- **A loose pin, case by case:** see appendix D. The bad case is one PWM pin: that side brakes while the other drives, so the robot swerves. **We'd spend two spare pins** reading each PWM line back on the bridge side, so the M4 sees the mismatch and brakes both sides.

**D. Your discovery board on the bench.**
- **Best fit:** the STM32H745I-DISCO. It has the same dual-core chip, a 4.3" 480×272 touch screen, memory, Ethernet, Arduino and STMod+ headers, and an official LVGL port. The H747I-DISCO is the runner-up: a bigger screen, but its Ethernet needs solder-bridge changes and ST says it has no LVGL port for it.
- **The setup:** a small adapter on its headers, with a 40-way ribbon to the module socket.
- **The adapter must:**
  - put about 100 Ω in series on every line;
  - power the board from its own USB only;
  - carry a ground with each fast line;
  - keep the cable under about 30 cm, with the safety I²C bus at 100 kHz.

  These are Firmware's conditions. The board's ground ties to ours only through the ribbon, and we'll check that a powered main board can't feed an unpowered discovery board. The adapter leaves the board's Arduino 3V3 and 5V pins unconnected. If the discovery board's USB goes to a mains-powered laptop, that laptop's ground joins the robot's, so the laptop runs on battery or uses a USB isolator. The discovery board needs its own firmware build.
- **Pins (from its manual, UM2488):**
  - PWM on D4 (TIM1) and D9 (TIM8), with their break inputs on D3 and D2;
  - a private I²C on D5 plus STMod+ pin 20 (D14/D15 is shared with the touch panel and audio);
  - an SPI slave on D10–D13;
  - spare GPIOs on D7, D8, A0, A1 and STMod+ 17–19;
  - NRST on the Arduino header, for the stretcher.

  Its Ethernet works as shipped. It runs from its switching regulator, so 400 MHz at most. A few pins need its schematic to confirm.

**A** is fine if leaded chips can be bought in. It isn't "already drafted": Draft6's block lacks the Ethernet chip and jack, uses ESP pin 13 rather than 14 for the link, and has the older two-pad links.

## Appendix C. Who does what

**Firmware's rule, in either mode:** one place owns the motors, the heartbeat and the safety I/O, and it never parses network data.

- **Mode A (V1):** the ESP32's top-priority control task.
- **Mode B (whenever you choose; not decided for V2):**
  - **M4:**
    - motor PWM, the H-bridge directions and enables, and the stall rule;
    - the heartbeat: a pin write by M4 code at the end of each control tick, only after that tick's checks pass; never a timer, PWM or DMA (agreed with Firmware; the same rule holds for the ESP32);
    - its own watchdog at about 100 ms, shorter than the chain's shortest 150 ms setting, so a stalled M4 usually resets the chip first;
    - PWM on the advanced timers (TIM1 and TIM8), whose outputs ST promises go off when a debugger halts the M7 (not the M4 alone; to bench-test), and which have a hardware "break" input we can feed from the chain (an extra; the board's gates already cover it);
    - the safety I²C bus;
    - the Start, charger, bus-sense, pack and mode inputs.

    No network stack, no heap. Nothing writes the M4's flash while armed, since a flash write stalls it for longer than its watchdog. With no valid command for about 100 ms, it ramps to a stop, then withholds the heartbeat so K1 drops and latches until Start.
  - **M7:** Ethernet and, in V2, the big screen. Linux commands are checked on the M7 and passed through the same mailbox. The screen only reads a snapshot the M4 publishes.
  - **Why Ethernet sits on the M7:** a network stack is big and takes untrusted input, so it's kept away from the motor core. An M7 failure is still covered in appendix D.
  - **The ESP32:** the wireless bridge (Bluetooth controller, tracker, GPS). It drives no motors and feeds no heartbeat.
- **The ESP32–H7 link:** SPI with the ESP32 as master, on ESP pins 25, 33, 4 and 14 at a few MHz (estimate). Pin 14 toggles at ESP32 boot; the H7 ignores frames until the link checksum passes. One checked frame each way every 10 ms. A 10 kΩ pull-up on chip-select at the H7. Pin 13 stays the board-ID strap.
- **The Linux link:** a small UDP protocol to the M7, with a ROS2 node on the Linux side.
- **Code:** Firmware owns it, subject to Wags and you. It needs new tools (the Arm GCC toolchain plus ST's programmer or OpenOCD), each an install needing your yes; ST's downloads may ask for an account. Bring-up order: blink and log, then the link, then Ethernet, then motors last, with you there and the wheels up.

## Appendix D. When something fails

| What fails | What happens | What catches it |
|---|---|---|
| The M7 core hangs; the M4 runs on | The M7's 10 ms mailbox counter stops. After about 100 ms the M4 ramps to a stop whoever is driving, and the screen shows "M7 DOWN". Then **the M4 resets the chip itself** (ST's safety manual, UM2840 CoU_14, asks the core that feeds the external watchdog to do this; agreed with Firmware), with the M7's watchdog as a backstop | Firmware first, then hardware on the reset |
| The M7 wedges the shared bus, or rewrites clocks, voltage or flash settings | The M4 fetches its code through the M7's domain and shares the clock controller, so it may stall too | **Hardware, if the M4 stalls:** the heartbeat stops and the chain trips. **If the M4 keeps running on bad settings,** only its own per-tick checks of clock and timer settings catch it (firmware) |
| The H7 resets (any watchdog, brown-out, NRST) | Both cores restart within milliseconds | **Hardware:** every chip-wide reset pulses NRST low for at least 20 µs (RM0399). An edge-triggered one-shot with a high-impedance Schmitt input holds the chain's watchdog gate off for a fixed time, longer than K1's drop-out and shorter than the 1.2 s hold-off, so every reset drops K1; the chain's own latch then holds the stop until Start. It's enabled only in mode B (through the mode links); in mode A, or with no module fitted, a weak pull-up (about 100 kΩ, checked for back-feed) on the main board keeps its input idle, so H7 resets never stop a robot the ESP32 is driving. Whether a 20 µs pulse reaches a valid low through the reset capacitor isn't settled by ST's documents, so we plan 10 nF rather than 100 nF and scope both. Waking from Standby doesn't pulse NRST, so Firmware sets the option bytes that turn a domain's accidental Stop or Standby into a full reset (agreed). A single core stopping while its domain stays awake causes no reset; it just goes silent, which the M7-hang row above and the M4-stall row below catch. Without the stretcher, a heartbeat that resumes within the timer's 250 ms could leave the chain closed. **Firmware, as a second layer (agreed), and the one that's sure:** no heartbeat edge for at least 1.2 s after any reset, on the ESP32 too. To scope at the bench across each kind of reset |
| The M4 stalls | Its timers keep running, so PWM carries on at the last setting, but the code-driven heartbeat stops | **The M4's own watchdog (about 100 ms)** resets the chip; PWM falls to its pull-downs, which brakes both sides. **Hardware backstop:** the heartbeat timer drops the chain |
| The M4 locks up (a fault inside its fault handler) | The core stops dead | **In the chip:** a lockup routed to the PWM timers' break input (set once at boot) turns the outputs off at once, and they stay off until code re-enables them; to bench-test, since ST's timer chapter names only the M7's lockup. Then the watchdog and chain as above |
| The module or ribbon comes out | No heartbeat; PWM held off by pull-downs | **Hardware** |
| The ESP32 crashes or reboots (mode B) | The module stays powered and the chain stays armed; controller frames stop | **Firmware, then hardware on the M4's command:** after about 100 ms with no good frame, the M4 ramps to a stop, then withholds the heartbeat, so the chain drops K1 and latches until Start at the robot (agreed with Firmware). The hardware step acts on the M4's command; it isn't an independent backstop here. Each frame's counter is advanced by the ESP32's control task every tick, so a hung task re-sending its last frame counts as quiet; a rebooted ESP32 is caught by the timeout and by its frames saying "just booted" until the M4 confirms a re-arm (agreed). A lost Bluetooth controller with the ESP32 still running is different: ramp to a stop, and resume once it reconnects with the triggers released, no Start needed (Firmware's existing rule; up to about 1 s to notice). The e-stop and the radio stop (if fitted) work throughout; the controller's B button doesn't, since it comes in through the ESP32 |
| One PWM pin loose | That side brakes, the other drives: a hard swerve, with the heartbeat still healthy | **Not caught by the chain.** With the two read-back lines we propose, the M4 sees it and brakes both sides; otherwise the operator presses B |
| The NRST pin loose | The stretcher can't see a reset | Firmware's 1.2 s hold-off still trips the chain on any reset |
| A supply pin loose | The module browns out and resets | **Hardware:** the stretcher drops K1 |
| A chattering contact on the heartbeat line | Could look like heartbeat edges | **Not caught by hardware.** Screws, spread grounds, and a short cable keep it unlikely |
| One ground pin loose | Nothing; the other grounds carry it | Spread grounds. If every ground went, the module loses power and the rows above apply |
| A runaway M7 fakes a healthy M4 (rewrites the M4's timers, toggles the heartbeat pin, refreshes the M4's watchdog) | Could drive on bad settings with a healthy-looking heartbeat | Also: a runaway M7 forwarding bad Linux commands through the mailbox. **Not caught by hardware.** ST's safety manual says the two cores have no hardware separation and mustn't be counted as redundant. Firmware's layers: the M7's tasks run behind its memory fence (privileged code can still change it, and it doesn't cover DMA); the M4 re-checks its timer, pin and clock settings every tick; the M4's flash is write-protected; each command is used for at most about 100 ms |

- **Resets, settled from ST's manual (RM0399) and errata (ES0445):**
  - Both independent watchdogs always reset the whole chip, and so does a software reset from either core. There's no supported way to reset one core alone.
  - The window watchdogs reset only their own core by default, and erratum 2.3.1 says that can lock the bus, so Firmware sets them to whole-chip.
  - Erratum 2.3.7: at the top two voltage-scaling settings (480 MHz included) the window watchdog is unreliable below 2.7 V. We rely on the independent watchdogs and the chain, with the brown-out level set highest.
- **The M4 runs on through an M7 core hang** if it keeps the flash interface awake itself (Firmware sets FLITFEN), but not through a bus or clock fault (row 2).
- **Bench tests:**
  - an M7 crash loop;
  - an M7 bus hang;
  - the PWM pins and the chain across each kind of reset.
- **Debugger note:**
  - The watchdogs' debug-freeze bits survive every reset except power-off, so after a debug session the robot is power-cycled before it drives, and production code clears them at boot.
  - When the M4 alone is halted, ST doesn't promise the PWM outputs go off; bench-test it. The heartbeat covers it anyway.

## Appendix E. Switching from ESP32 to H7

- **Zero-ohm links, one set fitted.** No analog switches in the safety path.
- **Three-pad either/or footprints on each shared net,** so one resistor picks the source and both can't be fitted. On the heartbeat this matters most: in mode A, ESP pin 4 is the heartbeat; in mode B, it's SPI.
- **Across the whole set,** a single wrong link could still let an SPI line (whose hardware keeps clocking even if the M4 hangs) reach the heartbeat or a PWM net. So:
  - where possible, one part sets both ends of a path;
  - the mode straps sit in the same link group;
  - bring-up includes a continuity check of every link against the mode.
- **About 14 nets switch:**
  - PWM left and right;
  - the heartbeat;
  - the safety I²C pair;
  - the Start, charger, bus-sense, pack and mode inputs;
  - ESP pins 25, 33, 4 and 14;
  - the NRST stretcher's mode-B enable.

  Draft7 lists them exactly.
- **Both chips check the mode** (the ESP32 from its strap on 13, the H7 from its own) and refuse to drive on a mismatch.
- **PWM pull-downs (10 kΩ or less) and a heartbeat pull-down** sit on the bridge side, so a blank, reset or unplugged H7 holds everything off.
- **Expander pins for the H7's NRST and BOOT0** need new homes, since Draft6's TCA9534 pin is now Start-by-controller. **They stay ESP32-owned in both modes,** so the ESP32 can always reset or recover a hung H7, used only with the robot stopped (agreed with Firmware). The TCA9535 moves to the M4 in mode B with the safety I²C bus, and the ESP32 has no free pins, so these two and the module's power enable go on **a small third expander on the ESP32's own I²C segment** (the ESP32 side of the mode links), which it keeps in both modes (Firmware's preference; no extra module-header pins). Draft7 picks a part that holds its outputs through an ESP32 reset: no reset pin tied to the ESP32, no internal pull-ups, and boot code that never rewrites the enable low. The NRST one may only ever pull low (open-drain, or an input when idle); driving it high would fight the chip's own reset pulse and hide it from the stretcher.
- **In mode B,** the expander holding the small screen's reset and backlight belongs to the M4. Those two lines move to ESP-owned pins or stay with the M4; to settle with Firmware.
- **Power mode:** Draft6 runs the H7 from its internal regulator (LDO mode). Full speed (480/240 MHz) needs:
  - that mode;
  - a die temperature of 105 °C or less;
  - silicon revision V or later (check the chip marking);
  - firmware set to match.

  The LQFP144 part does have the switching-regulator pins: for LDO-only they're grounded with the switch pin left open, per ST's figure (to confirm against an ST reference schematic). A firmware/board mismatch on supply mode locks out the debugger, so the BOOT0 jumper stays.
- **Ethernet on the LQFP144 must be RMII** (erratum 2.3.11). The LAN8742A is RMII, so nothing changes.

## Appendix F. The small screen on the ESP32 (V1)

- **Pins (Firmware's pick):** SCK GPIO2, chip-select GPIO15, DC GPIO5, MOSI GPIO23. The brake output moves to the TCA9535, with a pull-down so the spring brakes stay on through boot. Never GPIO12.
- **Check the screen module:** a pull-up on its SCK would block serial flashing.
- **Speed:** a full 320×240 redraw takes about 31 ms on the wire at 40 MHz SPI, so roughly 20–30 fps for full screens, much faster for small updates. LVGL's partial buffer (about 15 KB) should fit; Firmware will measure before promising.

## Appendix G. Routing and layers

| Board | Layers |
|---|---|
| Main board (options C, D) | 4 |
| Module, leaded chip | 4 |
| Module, ball-grid chip | 6. Freerouting handles ball-grid fan-out poorly (our judgment, untested), so we'd script the fan-out and autoroute the rest |
| Option B main board | 6, the whole board |

## Appendix H. Debug and log headers (Q8b)

You asked for "a few headers and options so I don't have to ghetto rig something". On the H7 (module, or main board in option A):

| Header | Fitted? | Takes |
|---|---|---|
| 2.54 mm 1×6, Nucleo order (target-voltage sense, SWCLK, GND, SWDIO, NRST, SWO) | Yes | A Nucleo-64's ST-LINK (with both CN2 jumpers removed), or a clone's own jumper wires. Order confirmed in ST's Nucleo-64 manual (UM1724 Table 5, which covers MB1136 boards; to check your model). To use our NRST pin, the Nucleo's SB12 must be open; SWO through a Nucleo isn't promised (marked "Reserved") |
| 2.54 mm 2×5 matching your clones | Only if your clones share one pinout | Your clone's ribbon directly, on a shrouded, keyed header. Its 3.3 V and 5 V pins are left unconnected |
| 1.27 mm 10-pin Cortex debug | Footprint; fitted if there's room on the module | A standard ARM debug cable |
| Tag-Connect TC2030 pads | Footprint only | Its cable, an optional purchase |
| Two 3-pin UART log headers (TX, RX, GND) | Yes | Any 3.3 V USB-serial adapter or a Nucleo's serial port; one per core |
| Reset button (NRST, 10 nF; see appendix D) and BOOT0 jumper with pull-down | Yes | — |

- **A 100 Ω resistor in series on the target-voltage pin,** so no probe can push current into the board.
- **ESP32:** Draft6 already has USB-C with auto-reset (just a USB cable), EN and IO0 buttons, and the 5-pin UART header. We'd add a 2×3 header in Espressif's ESP-Prog order if room allows (pinout to confirm; the ESP-Prog itself would be a purchase). There's no JTAG on the ESP32: pins 13–15 are in use and 12 is a boot strap we keep clear.

**Quirks with your probes:**
- **Clone ST-LINK V2:** SWD only, no SWO (fine: Firmware logs over the UART). Its "RST" pin is often wired for STM8 parts, so "connect under reset" may need the reset button. Reaching the M4 core through a clone has been reported to fail, but the causes found were the M4 not being started, not the probe; untested here. Don't update a clone's firmware with ST's tools.
- **Nucleo-64 (ST-LINK/V2-1):** works through CN4 after removing the two CN2 jumpers. A 6-wire jumper lead is needed; the board doesn't come with one.
- **Nucleo-144 H7 (ST-LINK/V3):** ST staff on their forum say it can't act as an external probe without hardware changes.
- **A discovery board's own ST-LINK V3** debugs its own H7 over USB, with SWO and a serial port.

## Appendix I. Cost and schedule (estimates)

| | Module (C) | On the main board (A) | Discovery board (D) |
|---|---|---|---|
| Parts per H7 set | About US$45 with the leaded chip, about $35 ball-grid | About the same | Your board, if owned |
| Extra boards | Roughly US$40–130 for 5: JLCPCB's published assembly fees (setup $8.18–25.56, stencil $1.53–8.21, $1.53–3.07 per unique Extended part, about 10 here, plus $3.58 and about $0.02 per joint for the two through-hole headers and the Ethernet jack) and our bare-board estimate; 6 layers costs more | None | A small adapter, about US$30–60 for 5 assembled, plus a ribbon cable |
| Design time | About 1–2 days plus checks, alongside the main board | Draft6's block needs updating (Ethernet, links, pins) | Under a day |
| Build time | Same order as the main board. Bought-in chips (9–20 days), 6 layers or through-hole parts (the two headers and the Ethernet jack) could add days; ball-grid on JLCPCB's cheaper Economic assembly is unverified | Bought-in chips could add 9–20 days to the whole main board | — |

The H7 isn't on V1's critical path: V1 drives from the ESP32.

## Appendix J. Firmware's input

Firmware sent their view and their M7-failure design on 2026-12-23, both reviewed on their side. We've adopted:
- the core split and the M4 rule;
- the mailbox and the SPI link with its pins;
- three-pad links and whole-chip resets;
- the screen pins and the debug and log headers;
- the conditions for the discovery board.

Also agreed (Firmware's answers to our checker):
- an NRST stretcher (agreed first as a latch, then as the one-shot below) plus a 1.2 s heartbeat hold-off after any reset;
- the code-only heartbeat and a 100 ms M4 watchdog;
- PWM on TIM1 and TIM8;
- a screwed module for driving outdoors, on their conditions.

- from ST's documents:
  - the M4 resets the chip after the ramp when the M7 goes silent;
  - the Stop/Standby option bytes;
  - FLITFEN;
  - clearing the watchdog freeze bits at boot, and a power cycle after any debug session;
  - the M4's lockup and its fault handler wired to the PWM timers' break input, with the timers' lock level 3.

Agreed later the same night (Firmware's answers to our checker's round 2):
- the module's power from an ESP32-controlled switch before the contactor, with a pull-down to off, and the mode-B power-up order;
- the stretcher as a one-shot gated to mode B, with 10 nF on NRST;
- NRST, BOOT0 and the module enable owned by the ESP32 in both modes, on a third small expander.

Agreed after our checker's round 4:
- in mode B, a lost ESP32 link latches in the M4 (ramp, then the heartbeat withheld so K1 drops) until Start at the robot;
- a per-tick frame counter set by the ESP32's control task.

Optional, our call: the PWM read-back lines (we recommend them).

On the V2 screen, Firmware said 30 fps with partial redraws is fine for status and map screens.

**V2 big screen (later):** an 800×480 16-bit frame is about 750 KB, more than any internal RAM block, so it needs external memory. The 60 fps evidence is thin: one H723 benchmark reached 82 fps; one H747 report got 30 fps at 90% CPU.

## Sources

Notes in `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/` (2026-12-23):
- `Stm32h7Architecture`: including core fault isolation;
- `Stm32h7Stock`;
- `H7DevBoardsAndDebug`;
- `DisplayMemoryEthernet`;
- `JlcpcbCostAndLeadTime`;
- `PinPlanFromFirmware`: the agreements;
- `Stm32h7DocsChecked`: ST's manuals, errata and safety manual.

Resets, NRST, supply mode, errata and the discovery and Nucleo pins are now checked against ST's own documents (`Stm32h7DocsChecked-2026-12-23.md`, with pages). Earlier facts from ST's forum, Zephyr's docs, LCSC and search summaries are marked in the notes.

## What's checked

ElectricalTeam's independent checker (Opus, high effort) reviewed this page in five rounds on 2026-12-23. The review is in `Team/Reviews/2026-12-23-ControllerArchitecture-ReportCheck.md`.
- **Round 1:** another round (3 blockers: a fast reset might not trip the chain; "met in hardware" was overclaimed; Firmware's acceptance of a screwed module was stated before they gave it). All three were fixed, and Firmware then answered.
- **Round 2:** another round (1 blocker: the module was powered from the contactor's switched 24 V, which would deadlock mode B). Fixed.
- **Round 3:** pass after fixes. The fixes were applied in 328a116.
- **Round 4 (3ad134e, Firmware's later answers):** pass after fixes, applied in the next commit. It added the ESP32-crash row.
- **Round 5 (0b58c1e, Firmware's yes on that row):** pass after fixes, applied before merging.

ST facts were checked against ST's own documents (RM0399, ES0445, UM2840, UM2488, UM1724). Firmware's agreements are quoted from their messages. Three board items raised in round 2 were agreed by Firmware afterwards (appendix J). Two items from round 4 were then agreed by Firmware (the ESP32-crash row in appendix D).

**Not checked:** anything at the bench, the live stock, and prices beyond JLCPCB's published fees.
