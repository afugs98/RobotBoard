# H757 module V1: PAUSED 2026-12-26 (Nucleo option under assessment)

*ElectricalTeam board builder, branch H757Module (from MainBoardRouting 422d543). Paused by the lead on 2026-12-26: the Owner proposes plugging a whole NUCLEO-H755ZI-Q into the main board instead of a custom module. Nothing here is designed yet: no schematic, no scripts, no BOM.*

## Done before the pause

- Read the order-ready plan (Phase 2), the checked sizing page, the main-board README (J1501 pinout, the H7 pin table, the break rule, the bootloader pins, mode B, module power) and the research notes (part and layers, Ethernet, display, Firmware's pin plan).
- Downloaded ST DS12931 Rev 5 (STM32H757xI datasheet, January 2026) to `Jobs/2026-12-RobotBoard/Datasheets/ST-STM32H757xI-Datasheet-DS12931.pdf` (5,089,324 B; logged in `Downloads.tsv` with sha256). **Not yet compared** with DS12930's TFBGA-265 pinout.
- Not started: the leaded dual-core H7 stock read (the Owner prefers leaded, accepts BGA), the BOM, the pin plan.

## What the main board expects at J1501 (from `Hardware/V1/README.md` and `Scripts/design.py`, sheet 15)

These hold for any module, custom or Nucleo-based:

- **Connector:** J1501 is a 2×20 2.54 mm gold socket with two M3 standoffs (H1501/H1502). The module plugs in with a 2×20 male header, same pin numbers. The clearance on the main board is **56 × 65 mm** (x 104–160, y 58–123); only small SMT parts sit under it.
- **MOD_VIN (pins 1–2) is the pack voltage**, not 5 V: PACK_PROT (24 V nominal, ≈ 29.4 V full for a 7S pack, EST) through F1501 (1 A) and the P-FET switch Q1501, enabled from U504 P0 (pull-down to off). Whatever plugs in needs its own regulator from about 18–30 V.
- **MOD_3V3 (pins 5–6) is an OUTPUT of the module:** it powers the main board's Ioff buffers (U1501–U1505, U1503) and the mode-B pull-ups (safety-bus pull-ups, strap). No MOD_3V3, no inputs reach the module.
- **GND:** pins 3, 4, 12, 15, 25, 31, 36, 40.
- **Signals:** 7–10 SPI link (ESP32 master), 11 heartbeat, 13/14 PWM L/R (now to become the two motor-driver UART TX lines, inverted in firmware), 16/17 safety I²C, 18 NRST (open-drain from the main board, 100 Ω), 19 BOOT0 (through an Ioff buffer), 20 strap, 21 START, 22 CHG, 23/24 analog MB/PACK (330 Ω, divider /15), 26 MODE, 27/28 PWM read-back, 29/30/32/33 wheel sensors, 34/35 AT_LIMIT_N, 37 M_KBUF (chain closed, for the TIM1/TIM8 breaks), 38/39 spare. Every line has 330 Ω in series on the main board.
- **NRST and K1:** in mode B, any falling edge on the H7's NRST fires the stretcher and Q727 drops K1. So every H7 reset, including one from a debugger, stops the robot (fails safe). A board with its own NRST button or debugger reset behaves the same.

## Learned so far that bears on a Nucleo plug-in

1. **The existing pin table already targets the Nucleo's package.** The Draft12c "H7 pin table for the plug-in module" in `Hardware/V1/README.md` was drawn for the **STM32H745ZIT6 in LQFP144** (ST DS12923). The NUCLEO-H755ZI-Q carries an **STM32H755ZIT6, also LQFP144**; the H755 is the H745 plus crypto (family pattern in `Research/Stm32h7.md`; TO VERIFY in DS12919). So that table, its AF numbers, the break rule and the bootloader-pin analysis are the starting point, not the H757 BGA.
2. **But the table must be re-checked against what the Nucleo already wires on board.** From memory of ST's NUCLEO-H7 144-pin user manual (UM2408; **not read today, TO VERIFY**): the ST-LINK virtual COM port is on USART3 PD8/PD9, which the table uses for AT_LIMIT_N front/rear; RMII uses PA1, PA2, PA7, PC1, PC4, PC5, PG11, PG13 and PB13; user LEDs sit on PB0, PE1 and PB14; the user button on PC13; USB on PA11/PA12. Each clash needs a solder-bridge change or a pin move.
3. **Pins 13/14 change anyway:** the plan makes them the two motor-driver UART TX lines (Packetized serial, inverted in firmware), not TIM1/TIM8 PWM. Firmware's note: keep the motor-driver TX, the heartbeat and any PWM off PA13, PA14, PA15, PB3 and PB4 (SWD/JTAG).
4. **Power:** a Nucleo can't take MOD_VIN directly. An adapter needs a 24 V → 5 V buck feeding the Nucleo's external 5 V input (which input and its rules: TO VERIFY in UM2408). The main board's LMR36520 (C2879422, 60 V) would do, as on sheet 2. The Nucleo's 3.3 V would then supply MOD_3V3.
5. **Size:** a Nucleo-144 board is about 133 × 70 mm (EST, from memory; TO VERIFY in UM2408). It won't fit the 56 × 65 mm clearance, so it needs either a carrier board on J1501 or a re-placed socket on the main board. It connects through its two ST morpho 2×35 headers (or the Zio headers), not a 2×20.
6. **The Nucleo covers only part of the module list:** H7, crystal, Ethernet (it has a LAN8742A and RJ45 on board, from memory, TO VERIFY), SWD (its ST-LINK). Still needed on a carrier: the 24 V → 5 V supply, the J1501 mapping, the display header, the expansion headers (CAN-FD transceiver, UARTs, I²C, PWM, encoders, chain OK), the bumper inputs and the relay-board connector.
7. **Power mode:** the "-Q" Nucleo runs the H7 from its internal SMPS. Firmware noted direct SMPS caps the cores at 400/200 MHz (LDO is needed for 480/240); either is fine for them. A wrong supply setting in firmware can lock an H7 until it's recovered (sizing page, dev-board flag).

## If we stopped right now

- Branch H757Module holds only this README. Safe to delete the folder or resume from it.
- Next, if the custom module resumes: compare DS12931 with DS12930 (TFBGA-265 pinout), read leaded H7 stock, then the schematic per the order-ready plan's Phase 2.
