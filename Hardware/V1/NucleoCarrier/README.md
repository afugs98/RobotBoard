# NucleoCarrier: RETIRED 2026-12-26, its circuits fold into the main board

*ElectricalTeam board builder, 2026-12-26. WIP, stopped on Wags's message: the Owner retired the carrier. The NUCLEO-H755ZI-Q (MB1363) plugs straight onto the main board, and the carrier's circuits move there. No schematic, generator or BOM was built; this file keeps the pin work for the main-board builder.*

**What changed with the retirement (the Owner, via Wags):**
- No soldering on the Nucleo. The 2×4 CN11 strip is dropped, so there is no BOOT0 and no 5V_EXT from the carrier side. The Nucleo is powered through **VIN on Zio CN8-15 (~7.5 V, JP2 on 3–4)**. UM2408 Table 5 p.19: VIN 7–11 V; 450 mA input at 7–9 V.
- Flashing is by ST-LINK USB only. J1501 pin 19 (BOOT0) has no Nucleo pin.
- The motor-driver loop-back (J1501 pins 27/28) is dropped. PE7 and PC7 below are free again.

## Sources and what was checked

- **Zio pins:** ST UM2408 Rev 6, Table 17, p.38–41 (PDF pages), plus footnotes p.42. Read through pdftotext. Every Zio pin below was checked there.
- **Solder-bridge defaults:** UM2408 Table 16, p.32–35. Its bold "default" marks are lost in text extraction, so the defaults were read from the MB1363 schematic, `Datasheets/ST-MB1363-H755ZIQ-C01-Schematic.pdf`, where unfitted parts carry "DNF":
  - SB89 (PA0 to CN10-29): no DNF on p.5, so fitted.
  - SB11/SB96 (PB6/PB7 to D1/D0): no DNF on p.3, so fitted.
  - SB99 (PD10 to D64): DNF on p.5, matching "NC by default".
  - SB62/SB39 (PB9/PB8 to A4/A5): DNF on p.5. So A4/A5 are PC2_C/PF11, and PB8/PB9 reach the Zio only at CN7-4/CN7-2.
- **Alternate functions:** DS12923 (STM32H745xI), Table 9, p.86–92 (PDF pages). pdftotext breaks the AF column layout. So what was checked is that each function appears in that pin's row text. **The AF numbers in the table are from my reading and are TO VERIFY column by column.** PE10 TIM1_CH2N didn't show in the extracted row: TO VERIFY. PE14 SPI4_MOSI and the J1501 SPI4, I2C1, TIM, break and ADC rows were already checked in the main README's H7 pin table (DS12923 Table 8/9). DS12931 (H757) wasn't re-read for this map. DS12923 covers the H745; the H755 is the same die plus crypto, same pinout (ASSUMED, not checked in a separate H755 datasheet).

## Pin map as it stood (TO AGREE with Firmware)

### J1501 (main-board net → Nucleo)

| J1501 pin | Net | Zio pin | MCU pin | AF / use | Note |
|---|---|---|---|---|---|
| 1–2 | MOD_VIN | — | — | — | Now feeds the ~7.5 V for VIN (CN8-15) on the main board |
| 5–6 | MOD_3V3 | CN8-7 (3V3) | — | Nucleo 3V3 output | U11 1300 mA (UM2408 p.23) |
| 7 | M_SCK | CN10-26 (D39) | PE12 | AF5 SPI4_SCK | |
| 8 | M_MISO | CN10-10 (D3) | PE13 | AF5 SPI4_MISO | |
| 9 | M_MOSI | CN10-8 (D4) | PE14 | AF5 SPI4_MOSI | |
| 10 | M_CS | CN10-6 (D5) | PE11 | AF5 SPI4_NSS | |
| 11 | M_HB | CN10-23 (D30) | **PD11** | GPIO out | Moved off PD10 (D64 NC by default; USB power-switch enable) |
| 13 | motor-driver TX L | CN10-18 (D42) | PE8 | AF7 UART7_TX (alt AF1 TIM1_CH1N) | TXINV for the inverting buffer |
| 14 | motor-driver TX R | CN7-1 (D16) | PC6 | AF7 USART6_TX (alt AF3 TIM8_CH1) | TXINV |
| 16 | M_SDA | CN10-16 (D0) | PB7 | AF4 I2C1_SDA | SB96 fitted |
| 17 | M_SCL | CN10-14 (D1) | PB6 | AF4 I2C1_SCL | SB11 fitted |
| 18 | M_NRST | CN8-5 | NRST | — | Reaches the stretcher (checker review) |
| 19 | M_BOOT0 | **none** | BOOT0 | — | Morpho CN11-7 only (Table 19 p.46); dropped with the strip |
| 20 | M_STRAP | CN9-8 (D54) | PD4 | GPIO in | |
| 21 | M_START | CN9-25 (D67) | PD0 | GPIO in, EXTI0 | |
| 22 | M_CHG | CN9-27 (D66) | PD1 | GPIO in, EXTI1 | Wags: add a pull to "charger in" (HIGH, per the main README, TO CHECK there) so an open line reads as plugged in |
| 23 | M_MB | CN9-3 (A1) | PC0 | ADC123_INP10 | |
| 24 | M_PACK | CN9-7 (A3) | PB1 | ADC12_INP5 | |
| 26 | M_MODE | CN9-10 (D55) | PD3 | GPIO in | |
| 27 / 28 | loop-back | (CN10-20 PE7 UART7_RX / CN7-11 PC7 USART6_RX) | — | — | **Dropped** by the Owner |
| 29 | M_WS1 | CN10-29 (D32) | PA0 | AF1 TIM2_CH1 (or AF2 TIM5_CH1) | SB89 fitted |
| 30 | M_WS2 | CN9-24 (D61) | **PF8** | AF9 TIM13_CH1 | **Moved from PB4** to free TIM3 for an encoder |
| 32 | M_WS3 | CN9-28 (D63) | **PF9** | AF9 TIM14_CH1 | **Moved from PD12** to free TIM4 for an encoder |
| 33 | M_WS4 | CN9-18 (D58) | PE5 | AF4 TIM15_CH1 | |
| 34 | M_ATL_F | CN7-16 (D10) | **PD14** | GPIO in, EXTI14 | Moved off PD8 (ST-LINK VCP kept) |
| 35 | M_ATL_R | CN7-18 (D9) | **PD15** | GPIO in, EXTI15 | Moved off PD9 |
| 37 | M_KBUF | CN9-20 (D59) + CN10-4 (D6) | PE6 + PA8, joined | AF1 TIM1_BKIN2 / AF3 TIM8_BKIN2; PE6 = EXTI6 | Pull-down on the board. PE6 is also CN10-28 (D38): leave one unconnected. No other EXTI6 user |
| 38 | M_PERIPH_OK | CN9-2 (D51) | **PD7** | GPIO in, EXTI7 | New, into the M4 |
| 39 | M_K1_ALLOW | CN10-33 (D34) | **PE0** | GPIO out | Wags: plain GPIO, no pull-up at reset (PE0 resets floating), not SWD/PA15/PB3/PB4. Pull-down on the board: a missing Nucleo reads as drop |
| 3, 4, 12, 15, 25, 31, 36, 40 | GND | CN8-11/13, CN9-12/23, CN10-5/17/22/27, CN7-8 | — | — | Use several spread along the headers |

### Expansion, bumpers, display, relay board

| Use | Zio pin | MCU pin | AF |
|---|---|---|---|
| CAN-FD RX | CN7-2 (D15) | PB8 | AF9 FDCAN1_RX |
| CAN-FD TX | CN7-4 (D14) | PB9 | AF9 FDCAN1_TX; 10k pull-up (recessive, and keeps the bootloader's I2C1 SDA idle) |
| UART A TX / RX | CN9-6 (D53) / CN9-4 (D52) | PD5 / PD6 | AF7 USART2_TX / RX |
| UART B TX / RX | CN8-10 (D47) / CN8-12 (D48) | PC12 / PD2 | AF8 UART5_TX / RX |
| Expansion I²C SCL / SDA | CN9-19 (D69) / CN9-21 (D68) | PF14 / PF15 | AF4 I2C4; 4.7k pull-ups |
| PWM 1 | CN9-15 (D71) | PE9 | AF1 TIM1_CH1 |
| PWM 2 | CN10-24 (D40) | PE10 | AF1 TIM1_CH2N (TO VERIFY) |
| PWM 3 | CN8-2 (D43) | PC8 | AF3 TIM8_CH3 |
| PWM 4 | CN8-4 (D44) | PC9 | AF3 TIM8_CH4 |
| Encoder 1 A / B | CN7-19 (D25) / CN7-13 (D22) | PB4 / PB5 | AF2 TIM3_CH1 / CH2 |
| Encoder 2 A / B | CN10-21 (D29) / CN10-19 (D28) | PD12 / PD13 | AF2 TIM4_CH1 / CH2 |
| Chain OK out | — | — | Buffered copy of M_KBUF (74LVC1G17 class, unpowered = low) |
| Bumper 1 | CN9-14 (D56) | PE2 | GPIO, EXTI2 (PE2 is also CN10-25) |
| Bumper 2 | CN7-7 (D19) | PB12 | GPIO, EXTI12 |
| Display SCK / MOSI | CN8-6 (D45) / CN10-15 (D27) | PC10 / PB2 | AF6 SPI3_SCK / AF7 SPI3_MOSI |
| Display CS | CN7-17 (D24) | PA4 | GPIO; the 10k pull-up also keeps the bootloader's SPI1 deselected |
| Display DC / RST | CN9-16 (D57) / CN9-22 (D60) | PE4 / PE3 | GPIO |
| Display backlight | CN10-7 (A6) | PF6 | AF1 TIM16_CH1 |
| Touch I²C SCL / SDA (shared with the relay board) | CN10-32 (D36) / CN10-34 (D35) | PB10 / PB11 | AF4 I2C2 |
| Touch INT / RST | CN9-11 (A5) / CN10-13 (D26) | PF11 / PG6 | GPIO, EXTI11 / GPIO |
| Relay enable (spare) | CN10-12 (D2) | PG14 | GPIO, pull-down |
| Bootloader pull-ups (10k) | CN7-9 / CN7-3 / CN9-1 | PA15 / PB15 / PA3 | AN2606 rule from the main README |

**Why the PWMs are there:** all four sit on TIM1 or TIM8, so the K_BUF hardware break (PE6 TIM1_BKIN2, PA8 TIM8_BKIN2) stops them too. On the LQFP144 TIM1 has only PE9 free; the other TIM1 channel pins are USB or SPI4.

**Pins avoided:**
- Ethernet: PA1, PA2, PA7, PC1, PC4, PC5, PG11, PG13, PB13.
- USB: PA9–PA12, PG7. SWD/SWO: PA13, PA14, PB3.
- LEDs: PB0, PE1, PB14. B1: PC13. Clocks: PH0/PH1, PC14/PC15.
- PD8/PD9 (ST-LINK VCP), PD10.
- PG8, PG9, PG10, PG12: the external-SMPS pins (UM2408 p.42 notes 2, 3, 12, 14).
- PC11 and PA6: bootloader push-pull MISO.

**Open on this map:**
- **PC9 (PWM 4)** is the bootloader's I2C3 SDA, and the old module plan pulled it up. A PWM line wants a pull-down. Without a START it's harmless; TO AGREE with Firmware.
- WS2 and WS3 moved off Firmware's agreed pins (PB4, PD12).
- Free Zio pins left: PA5, PE15, PF7, PF10, and PE7/PC7 (from the dropped loop-back).

## Circuit picks (not built)

| Block | Pick | JLCPCB / LCSC | Status |
|---|---|---|---|
| Buck from MOD_VIN | LMR36520ADDAR. Copy the main board's U_TRK_BUCK (5 V: 1M/249k, 15 µH 3 A, 2 × 22 µF); for ~7.5 V VIN, re-pick FB (1M/154k ≈ 7.49 V at VFB 1.000 V, TO CHECK) | C2879422 (318 in stock on 2026-12-23, from the main design.py; not re-read today) | Extended |
| Ideal diode on the 5 V feed | Was for 5V_EXT. **No longer needed:** VIN has its own regulator path. Still check whether USB back-feeds VIN (open researcher item) | — | dropped |
| CAN-FD transceiver | TCAN1042V class (VIO pin for 3.3 V logic, 5 Mbps FD) or TJA1051T/3; 120 Ω through a 2-pin jumper; a CAN ESD diode (NUP2105L class) | **not looked up** | open |
| Ioff buffers | SN74LVC125APWR | C7813 (36,095 on 2026-12-23, main design.py) | — |
| 3V3 power mux (if needed) | TPS2116DRL | C3235557 (main design.py) | — |
| J1501 box header | 2×20 shrouded, keyed | **not looked up** | open |
| Polyfuses on the expansion 5 V / 3V3 | — | **not looked up** | open |

## Nucleo mechanics learned

- **Mounting holes:** 5 holes, about 3.3 mm, scaled from UM2408 Fig. 5 (no diameter given). Centers, from the bottom-left corner, component side up, ST-LINK end at the top: (10.87, 105.41), (59.13, 104.16), (43.89, 53.34), (12.14, 29.21), (57.86, 29.21) mm. **ASSUMED** until checked against ST's CAD (research note 2026-12-26, §1).
- **Board:** 70.00 × 133.34 mm (UM2408 p.14).
- **Zio:** female on top, male on the bottom (p.37).
- **Not learned:** the Zio male pin length below the board and the underside clearance. UM2408 gives neither. Get them from ST's CAD or by measuring a board.

## Findings the main-board builder should keep

- **Relay board:** a PCF8574's high output is a weak quasi-bidirectional pull-up of about 100 µA, too weak to drive a ULN2003 input (about 0.9 mA at 3.85 V, TI's ULN2003 sheet, not downloaded: TO VERIFY). It also powers up with its outputs high. Suggest a push-pull expander that powers up as inputs (e.g. MCP23008 in DIP), run at 3.3 V, with pull-downs on the ULN2003 inputs. Or keep the relay-enable line above.
- **Ribbon and pin 22:** Wags's pull on M_CHG, and the pull-downs on M_KBUF and M_K1_ALLOW, now go on the main board, at the Nucleo side of the series resistors.
- **With VIN power,** the Nucleo's 5 V pin (CN8-9) is an output only. Feed the display and expansion 5 V from the main board's own 5 V, not through the Nucleo.
