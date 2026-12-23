# Controller architecture options: ESP32 and STM32H7 (Q8a, Q8b)

*ElectricalTeam, 2026-12-23. Planning only: nothing is built or ordered. Firmware's view is included with their agreement; the Owner decides. Estimates are labeled. Sources are in the research notes listed at the end.*

## The short version

- **V1 drives from the ESP32**, as the Owner said, with the small 2.5" SPI screen. The H7 is fitted but sits unprogrammed until the Owner wants it.
- **The problem:** today LCSC (JLCPCB's parts store) has **no stock of any leaded (LQFP) dual-core H7**, including our H745ZIT6. Only the ball-grid (TFBGA) versions are stocked, and a ball-grid chip needs a 6-layer board (our judgment, explained in section 2).
- **We recommend putting the H7 on a small plug-in module** that JLCPCB builds and that screws onto the main board. The main board stays 4-layer, and the H7 can't hold up the main board. V2's large screen becomes a module swap. The same socket takes **an adapter for the Owner's discovery board**, so Firmware can start H7 work on the bench before our module exists, with one cable and no hand-wiring.
- **The Owner's condition ("an M7 crash mustn't do something stupid with the robot")** is met in hardware. The ESP32's controller data goes straight to the M4, never through the M7. The M4 drives the same hardware watchdog and safety chain the ESP32 drives today. If the M4 stops for any reason, the chain trips and the wheels brake. Section 6 says what this catches and what it doesn't.
- **Debug:** several options on each chip, so the Owner never has to improvise a cable (section 9). One catch: the Owner's Nucleo-144 boards most likely can't act as an external probe without hardware changes (ST community); Nucleo-64 boards can.
- **What we need from the Owner:** six questions in section 12. The first is which discovery board the Owner has.

## 1. What V1 carries and what waits for V2

| | V1 | V2 |
|---|---|---|
| Brain | ESP32 (drives the H-bridges, Bluetooth, tracker) | H7 M4 in charge (mode B); the ESP32 becomes the wireless bridge |
| H7 | Fitted on a module, unprogrammed until wanted; Ethernet jack on the module | The same, plus the large screen |
| Screen | 2.5" SPI TFT on the ESP32 (LVGL) | About 800×480 RGB panel on the H7's LTDC, with 16-bit SDRAM, a backlight driver and touch |
| Switch-over | Zero-ohm links, one set fitted (mode A from the factory) | The same links |

**Waits for V2:** the LTDC panel connector, the SDRAM, the backlight driver and touch controller, and probably a bigger H7 package. A 16-bit 800×480 frame is about 750 KB, more than any internal RAM block, so external SDRAM is needed. The 60 fps evidence is thin: one H723 LVGL benchmark reached 82 fps, and one H747 TouchGFX report got 30 fps at 90% CPU. Firmware notes that 30 fps with partial redraws looks the same as 60 for status and map screens. We'd prototype this early in V2.

## 2. The stock problem

LCSC stock read on 2026-12-23 (from LCSC's product data):

| Part | Package | LCSC stock | Price, 1 pc |
|---|---|---|---|
| STM32H745ZIT6 (our pick) | LQFP144 | 0 | $26.57 |
| H745IIT6, H745BIT6, H747IIT6, H755ZIT6 | LQFP176/208/144 | 0 | — |
| H745IIT3 (industrial grade) | LQFP176 | 1 | — |
| **H745XIH6** | TFBGA, 265 balls, 0.8 mm pitch | **203** | $15.47 |
| H747XIH6 | TFBGA | 27 | $22.75 |
| H757XIH6 | TFBGA | 574 | $8.71 (real in LCSC's data, but oddly cheap; to verify) |
| H723VGT6 (single-core, for contrast) | LQFP100 | 1523 | $12.40 |

- **No dual-core H7 comes in LQFP100.** They're LQFP144, 176, 208 or ball-grid only.
- **Other stores:** search snippets say DigiKey has about 619 H745ZIT6 and Future Electronics 240 with a 20-week lead (unverified; DigiKey and Mouser refused our reads). JLCPCB can buy from such stores for you ("global sourcing"), or the Owner can send parts in. Either way it's a purchase, so it's the Owner's call.
- **Ball-grid and layers:** JLCPCB's limits are a 0.15 mm via hole with a 0.25 mm pad, and 0.09 mm track and gap; filled, capped vias are standard from 6 layers. A 265-ball chip at 0.8 mm pitch probably fans out on 6 layers with plain vias beside the pads. 4 layers is unlikely once two layers are ground and power. This is our judgment, not a published rule.

## 3. The options

| | What it is | Main board | Risk | Hand work |
|---|---|---|---|---|
| **A. H7 on the main board, LQFP144** | Draft6's block, fitted | 4 layers | **Parts:** needs global sourcing or Owner-sent chips; stock can vanish before the order | None |
| **B. H7 on the main board, ball-grid** | H745XIH6 on our board | **6 layers for the whole board** | Ball-grid fan-out on our first board; the whole main board pays for the H7 | None |
| **C. H7 module (recommended)** | About 50×60 mm, plugged onto the main board with two screws | 4 layers | The module carries the parts risk alone; one more connector in the robot | None (JLCPCB fits both headers) |
| **D. Discovery board as the H7, for development** | The Owner's demo board, through a small adapter and a short ribbon cable to the same socket as C | 4 layers | Bench only; a cable in the robot isn't for driving outdoors | None |
| E. Single-core H7 or two chips | H723 (in stock) for motors, or a second MCU | — | Drops the Owner's dual-core plan | None |

**Option C, in detail.**
- **Two versions of the module, same socket.** Version 1 uses the LQFP144 H745ZIT6 on 4 layers, if global sourcing finds chips. Version 2 uses the stocked H745XIH6 on 6 layers. We'd design whichever the Owner's parts answer allows. The main board doesn't change either way.
- **On the module:** the H7, its 3.3 V supply, the crystal, the Ethernet PHY (LAN8742A, C621424) and RJ45 jack (HR911105A, C12074), the debug and log headers, a reset button, and the BOOT0 jumper.
- **The socket:** a 2×20 2.54 mm header, with a ground beside each fast line, two M3 standoffs and screws. JLCPCB fits the headers on both boards, so nothing is soldered by hand.
- **With no module fitted, the main board works fully in mode A.** The H7 can't stop V1 shipping.
- **For V2:** a new module with the big chip, SDRAM and panel connector plugs into the same socket, if we leave enough spare lines (we'd plan the 40 pins with V2 in mind).
- **Honest downside:** one more connector, which Firmware flagged. It fails safe if it shakes loose (section 6), but it's a fault we'd rather not have. Screws and a header with a ground on every other pin are the mitigation.

**Option D, in detail.**
- The **STM32H745I-DISCO** is the best fit: the same dual-core H745, a 4.3" 480×272 touch screen, SDRAM, Ethernet, Arduino Uno V3 and STMod+ headers, and an official LVGL port. The H747I-DISCO is the runner-up: a bigger screen, but its Ethernet needs solder-bridge changes and ST says it has no LVGL port.
- **Not yet confirmed:** which of its header pins carry two PWM outputs, I²C and SPI free of on-board use. That needs its user manual, a PDF (question 6).
- **Firmware's conditions, which we'd build into the adapter:**
  - about 100 Ω in series on every line;
  - the discovery board powered from its own USB only;
  - a cable under about 30 cm, with the safety I²C bus at 100 kHz.
- **Price:** we found no price on any page we could read. If the Owner already has the board, it costs nothing.

**Our recommendation: C, with D as the bench platform until the module arrives.** It keeps the main board simple and 4-layer, and the H7's stock problem stays off the main board. The Owner gets a screen-equipped H7 to start on without hand-wiring. A is fine too, if global sourcing finds LQFP chips at order time. B puts the whole main board on 6 layers for a chip V1 doesn't use.

## 4. Who does what (agreed with Firmware)

**One rule, in either mode:** one place owns the motors, the heartbeat and the safety I/O, and never parses network data. Everything else asks it for motion through one narrow, checked path, and if that path goes quiet, it stops.

- **Mode A (V1):** the ESP32's top-priority control task owns everything, as today.
- **Mode B (later):**
  - **M4:**
    - motor PWM, the H-bridge directions and enables, and the stall rule;
    - the heartbeat to the hardware watchdog;
    - the safety I²C bus;
    - the Start, charger, bus-sense, pack and mode inputs.

    It runs from its own flash bank and D2 RAM, with no network stack, no heap and its own watchdog. If no valid motion command arrives for about 100 ms, it ramps to a stop.
  - **M7:** Ethernet (lwIP) and, in V2, the big screen. Commands from the Linux computer are checked and rate-limited on the M7, then passed to the M4 through the same mailbox as everything else. The screen only reads a snapshot the M4 publishes.
  - **Why Ethernet sits on the M7:** the M4 can reach the Ethernet hardware (it sits in the M4's domain), but a network stack is big and takes untrusted input. On the M7, the worst case is a frozen screen or a dropped link. This is the Owner's chosen split.
  - **Between the cores:** a small fixed-size mailbox in shared RAM, guarded by the chip's hardware semaphores. Each message carries a sequence number and a checksum.
  - **The ESP32:** the wireless bridge (Bluetooth controller, tracker, GPS). It drives no motors and feeds no heartbeat.
  - **The Linux computer:** a small UDP protocol to the M7, with a ROS2 node on the Linux side. micro-ROS can come later.
- **ESP32 to H7 link:** SPI, with the ESP32 as master. It runs on ESP pins 25, 33, 4 and 14 (SCK, MOSI, MISO, CS) at a few MHz. Every 10 ms there's one fixed-size frame each way with a sequence number and CRC. A 10 kΩ pull-up on CS at the H7 keeps it idle while the ESP32 resets or flashes. Pin 13 stays the board-ID strap (this replaces Draft6's use of 13).
- **Code:** Firmware will own the H7 code, subject to Wags and the Owner. It needs new tools (the Arm GCC toolchain plus STM32CubeProgrammer or OpenOCD), each an install that needs the Owner's yes, and ST's downloads ask for a myST login or email, which is the Owner's. Bring-up would go in stages: blink and log, then the mailbox and SPI link, then Ethernet, then motors last, with the Owner there and the wheels off the ground.

## 5. The small screen on the ESP32 (V1)

- **Pins (Firmware's pick):** SCK on GPIO2, CS on GPIO15, DC on GPIO5, MOSI on GPIO23. The brake output moves from GPIO23 to the TCA9535, with a pull-down so the spring brakes stay on through boot. Never GPIO12 (it selects 1.8 V flash at boot). Reset and backlight go on an expander.
- **Check on the module:** a pull-up on its SCK would hold GPIO2 high and block serial flashing. We'll check the Owner's module.
- **What to expect:** a full 320×240 redraw takes about 31 ms on the wire, so roughly 20–30 fps for full screens and much faster for small updates. LVGL's partial buffer (about 15 KB) should fit in what's left of the ESP32's RAM; Firmware will measure it before promising.

## 6. The Owner's condition: an M7 crash can't do anything stupid

The hardware path: the ESP32's controller frames go straight to the M4 over SPI. The M4 alone drives the PWM and the heartbeat into the same hardware watchdog (the one-shot timer) and latched safety chain the ESP32 uses today. The PWM lines have pull-downs on the bridge side.

| What fails | What happens | What catches it |
|---|---|---|
| M7 hangs or crashes; M4 keeps running | The M7's 10 ms mailbox counter stops. After about 100 ms the M4 treats the M7 as dead and ramps to a stop, whoever is driving (controller or Linux); the small screen shows "M7 DOWN". Then the M7's watchdog (IWDG1, timed longer than the ramp) resets the chip, and re-arming takes the button | Firmware (M4), then the hardware chain on the reset |
| M7's crash takes the M4 down too (shared clocks, bus or memory) | The M4's PWM and heartbeat stop | **Hardware:** the heartbeat timer drops the chain within its timeout (about 250 ms by default); the drivers brake, then sleep |
| A watchdog resets the chip | Both cores restart; the PWM pins go to inputs | **Hardware:** the pull-downs hold PWM low, and no heartbeat trips the chain |
| The module or cable comes loose, or the H7 is blank from JLCPCB | No PWM, no heartbeat | **Hardware:** as above |
| A runaway M7 fakes a healthy M4 (writes the M4's RAM or timers, toggles the heartbeat pin, refreshes the M4's watchdog) | The robot could drive on bad settings with a healthy-looking heartbeat | **Not caught by hardware:** nothing in the H745 separates the cores. Firmware's layers: the M7's tasks run unprivileged behind its memory-protection unit (a fence, not a wall: privileged code can change it, and it doesn't cover DMA); the M4 re-checks its timer, pin and clock settings every tick and times itself against the internal low-speed oscillator; the M4's flash is write-protected; every command carries a sequence number and CRC and is used for at most about 100 ms |

**Firmware's design for an M7 failure** (sent 2026-12-23, reviewed on their side):
- **The controller's path never touches M7 code:** Bluetooth to the ESP32, SPI to a port only the M4 handles.
- **They'd stop the robot when the M7 dies,** rather than keep driving on the controller, because the M7's watchdog reset would cut in a moment later with a hard stop. Restarting the M7 alone isn't safe: its start-up code sets clocks both cores share. If the Owner would rather keep driving, it can be revisited.
- **The M7's watchdog starts at power-up** (an option-byte setting), so nothing can switch it off, and the M7 feeds it only while its own tasks are healthy. Firmware reports that on the H745 this watchdog always resets the whole chip; we couldn't confirm the reset scope ourselves (it needs ST's reference manual).
- **At boot,** the M7 sets the clocks and then starts the M4. If the M7 never gets that far, the M4 never starts the heartbeat, the chain never closes, and the robot can't drive.
- **The M4 never waits on the M7.** A busy mailbox counts as no message.

**Honest limits.**
- **We couldn't confirm the M4 keeps running when the M7 crashes.** ST's community answers disagree on whether a watchdog can reset one core alone, and one user saw the M4 freeze when the M7's domain stopped. Firmware will set every watchdog to reset the whole chip, so a reset always means a stop.
- **This makes M7 crashes safe, not harmless:** a crash can stop the robot. We'd bench-test three things:
  - an M7 stuck in a crash loop;
  - an M7 bus hang;
  - what the PWM pins do on each kind of reset.
- **A hard guarantee would take two separate chips** (option E). That's the Owner's call. We don't think it's needed, because the hardware chain already stops the robot whenever the M4's heartbeat stops.

## 7. Switching from ESP32 to H7

- **Zero-ohm links, one set fitted.** No analog switches in the safety path.
- **Three-pad either/or footprints** on every shared net, so one resistor picks the source and both can't be fitted. This matters most on the heartbeat: in mode A, ESP pin 4 is the heartbeat; in mode B, it's SPI. A wrong fit could let SPI traffic look like a healthy heartbeat.
- **Nets switched (about 12):**
  - PWM left and right;
  - the heartbeat;
  - the safety I²C bus;
  - the Start, charger, bus-sense, pack and mode inputs;
  - ESP pins 25, 33, 4 and 14, which go either to their mode A jobs or to the H7's SPI.

  Draft7 gives the exact list.
- **Both chips check the mode.** The ESP32 reads its ID strap on 13, and the H7 reads its own strap. Each refuses to drive if the strap disagrees with its build, the same rule as the mode jumper.
- **PWM pull-downs (10 kΩ or less) sit on the bridge side of the links,** so a blank H7, an H7 in reset or an unplugged module holds the lines off.
- **Whole-chip resets only** (see section 6).
- **Power:** Draft6 runs the H7 in LDO mode, which allows full speed (480/240 MHz). We'll confirm the supply pins in ST's pin tables (question 6).
- **Open detail for Draft7:** in mode B, the expander that holds the TFT's reset and backlight belongs to the M4. The screen's two lines either move to ESP-owned pins or stay with the M4, and Firmware and we will settle which.

## 8. Routing and layers

| Board | Layers | Note |
|---|---|---|
| Main board | 4 | Unchanged by options C and D |
| Module, LQFP144 | 4 | Straightforward |
| Module, ball-grid | 6 | Freerouting handles ball-grid fan-out poorly, so we'd script the fan-out ourselves and route the rest |
| Option B main board | 6 | The whole board pays for the H7 |

## 9. Debug and log headers (Q8b)

The Owner asked for "a few headers and options so I don't have to ghetto rig something". All of these fit on the module (or the main board in option A):

**H7:**
- **2.54 mm 1×6, in the Nucleo order** (target voltage sense, SWCLK, GND, SWDIO, NRST, SWO), fitted. This takes a Nucleo-64's ST-LINK through its CN4 cable, or the clone's Dupont wires.
- **A 2.54 mm 2×5 matching the Owner's clone dongle,** fitted, with its 3.3 V and 5 V pins left unconnected so the dongle can't power or back-feed the board. Clone pinouts vary, so we'd copy the one printed on the Owner's dongle (question 3).
- **1.27 mm 10-pin Cortex debug header,** fitted (it's small).
- **Tag-Connect TC2030 pads** (no-legs version), footprint only. They cost nothing; the cable is an optional purchase.
- **Two 3-pin UART log headers** (TX, RX, GND), one per core: Firmware's main log path. Any 3.3 V USB-serial adapter or a Nucleo's serial port reads them.
- **Reset button** on NRST with 100 nF. **BOOT0:** pull-down, a jumper to 3.3 V, and an expander line.
- **About 100 Ω in series on the target-voltage pin,** so a probe can't push current into the board.

**ESP32:** Draft6 already has USB-C with a CH340C and auto-reset (no special cable at all), EN and IO0 buttons, and the 5-pin J_UART0 header (TX, RX, EN, IO0, GND, no power pin). We'd add a **2×3 header in Espressif's ESP-Prog order** if room allows (pinout to confirm). **No JTAG on the ESP32:** its JTAG pins (12–15) are all in use.

**H7 quirks with the Owner's probes:**
- **Clone ST-LINK V2s:**
  - They do SWD only and have no SWO, which is fine since Firmware logs over the UART.
  - Their "RST" pin is often wired for STM8, not STM32. The H7 often needs "connect under reset", so the reset button or our NRST pin on the 2×5 covers it.
  - Reaching the M4 core through a clone has been reported to fail. The reported causes were option-byte settings (the M4 not booted), not the probe. That's untested on our hardware.
  - Don't update a clone's firmware with ST's tools.
- **Nucleo boards:**
  - **Nucleo-64 boards (ST-LINK/V2-1)** can debug our board through CN4 after removing the two CN2 jumpers.
  - **Nucleo-144 H7 boards (ST-LINK/V3)**, per ST staff on their forum, can't act as an external probe without hardware changes.

  Which Nucleos the Owner has decides which probe works best (question 4).
- **A discovery board's own ST-LINK V3** debugs its own H7 over the same USB, with SWO and a serial log port: another plus for option D on the bench.

## 10. Cost, risk and schedule (estimates)

| | Option C module (5 made, 2–5 assembled) | Option A (on the main board) | Option D |
|---|---|---|---|
| Parts per H7 set | About US$45 with the LQFP chip (H7 about $27, PHY, RJ45, crystal, supply), or about $35 with the ball-grid chip | About the same | The Owner's board, if already owned |
| Extra boards | A small 4-layer (or 6-layer) board plus JLCPCB's fees for a second design: roughly US$40–130 for 5. That's JLCPCB's published assembly fees (setup $8.18 Economic or $25.56 Standard, stencil $1.53–8.21, $1.53–3.07 per unique Extended part, about 10 here) plus our own bare-board estimate; 6 layers costs more | None | A small 2-layer adapter, about US$30–60 for 5 assembled (estimate), plus a 40-way ribbon cable |
| Design time | About 1–2 days of design, plus checker rounds; done in parallel with the main board | Already drafted (Draft6) | Under a day |
| Fab and shipping | Ordered with the main board, so no added wait | — | — |
| Risk | Low for the main board; the module holds the parts and ball-grid risk | Parts risk at order time | Pin choice needs the manual |

The H7 isn't on V1's critical path: V1 drives from the ESP32, so a late or faulty module delays nothing.

## 11. Agreed with Firmware

Firmware sent their view on 2026-12-23, reviewed on their side. We agree on all of it:

- the core split and the M4 rule;
- the mailbox;
- the SPI link, its pins and the CS pull-up;
- the three-pad links;
- whole-chip resets;
- the TFT pins;
- the debug and log headers (they'd add a second UART so each core logs on its own);
- what happens when the M7 dies (section 6);
- the conditions for using the discovery board.

Firmware owns the code. They'd want the soldered H7 (or a screwed module) for driving outdoors, not a cable; option C's screwed module meets that.

## 12. Questions for the Owner

1. **Which H7 demo board do you have?** The model is printed on the board (for example STM32H745I-DISCO or H747I-DISCO). Firmware's old notes don't name it.
2. **Module or on the main board?** We recommend the plug-in module (C), with your demo board on the bench meanwhile (D).
3. **Your clone ST-LINK's pinout:** a photo of the label on the dongle's case lets us copy it exactly.
4. **Which Nucleo boards do you have?** Nucleo-64s work as external probes; Nucleo-144 H7s most likely don't.
5. **Parts sourcing, if LQFP stays out of stock:** OK to buy H745ZIT6 chips through JLCPCB's global sourcing (from DigiKey or similar), which is a purchase; or should we go straight to the stocked ball-grid H745XIH6 on a 6-layer module?
6. **Downloads (your yes, one by one):**
   - the H745I-DISCO user manual, DM00547983 (about 3.1 MB; the size came from a redirect and may be off), for the adapter's pins;
   - ST's H745 reference manual RM0399 and datasheet (URLs to find), for the watchdog scope and supply pins;
   - the Nucleo-64 manual, UM1724 (size not checked), to confirm the CN4 order.

## What's checked

*(Filled in after the checker's review.)*

## Sources

Research notes in `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/` (2026-12-23):
- `Stm32h7Architecture`: the family, packages, the core split and core fault isolation;
- `Stm32h7Stock`: LCSC stock;
- `H7DevBoardsAndDebug`: discovery boards and probes;
- `DisplayMemoryEthernet`: the panel, SDRAM and PHY;
- `PinPlanFromFirmware`: the agreements with Firmware.

st.com timed out on every read, so many chip facts come from ST's community forum, Zephyr's docs, LCSC and search summaries. The notes mark which is which, and nothing pin-level is final until we read ST's own tables.
