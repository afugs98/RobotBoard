# Cost-down detail: one robot set, 2026-12-23 (revision 3b)

*ElectricalTeam cost engineer. This is the backing for `2026-12-23-CostDown.md`. Every figure has a source or is marked **EST** (our estimate). All prices are US$ before tax, import duty and coupons. Nothing was quoted or ordered, and no accounts were used.*

**Revision 3b (the Owner's assembly rule, via the lead):**
- **JLCPCB assembles every SMD part.** In the Owner's words: "anything SMD has to be done there". The Owner hand-solders only big through-hole parts.
- **The headline is now the lean board with JLCPCB assembling 2: about $682 (EST $573–848).**
- The hand-build routes are ruled out by the Owner. They stay in the CSV, marked so.
- The Owner called the numbers "way out of bounds". This report feeds Saturday's deep dive (2026-12-26), where the decision is made.

**Revision 3a (both checks passed revision 3 with fixes; nothing else changed):**
- The report check ("Cost-down check (rev 3)", `Tools/JlcpcbRules/Review-2026-12-23.md`):
  - honest hand-build time, a first-timer's risk of a second attempt (about $220), a hot plate larger than the board, and paste open time;
  - the MDDS30's 1 s peak limit against A5's 2 s;
  - the freewheel consequence back on page 1;
  - tools $100–250 from nothing, now with a crimp tool and a rework iron or hot air;
  - chart labels that add to the total;
  - the $123 against −$115 squared;
  - the $301 low end explained.
- The DNP check ("Cost-down DNP check (rev 3)": OK):
  - the four new cuts are checked;
  - this build is MDDS30-only (2.1);
  - R308 and R310 stay fitted;
  - flashing uses a 3.3 V dongle on pack power.
- **What moved:**
  - 210 parts left off, not 212;
  - the minimal board is 603 parts;
  - M1 $616.16 → $616.18 and M2 $539.05 → $539.06;
  - tools $60–150 → $100–250.
  - M3 stays $442.03 (EST $301–626).

**Revision 3 (Wags's direction, via the lead: "$750 is still more than twice the $300 target"):**
- **The Owner already has two MDDS30s** on today's robot. Every plan reuses them; no drivers are bought. A spare is shown only as an option ($79).
- **A true minimum line:** one working main board, all-in. Hand-build 1 from 5 bare boards, against JLCPCB assembling 2 with a minimal list.
- **More cuts,** with the safety chain kept: e-stop, K1, watchdog, trip latch, BUS_GOOD, charge inhibit and the wheel inputs.
- **The main checker's "Cost-down DNP check"** passed the revision 2 cut list with fixes, and they're applied here:
  - sheet 10 also makes GATE_12V, so its five parts stay;
  - the MDDS30 wiring is corrected;
  - the ADC bottom legs stay;
  - sheet 12, the interlock and the pin-22 parts stay.
- **New:** an EST placeholder for the Owner's momentary e-stop MCU and bumpers, which the builder is designing now.
- **The checker's costing points are also in:**
  - the spare board's second kit and hours;
  - the pre-order risk (excluded, and said so);
  - the Hall magnets, re-priced.

**Files:**
- `2026-12-23-CostDown-Data.csv`: the waterfall, the ladder, the main-board options, the extras, the drivers and the cuts.
- `2026-12-23-CostDown-Model.py`: the model that makes the CSV and the chart.
  - Run it with `python3 -I 2026-12-23-CostDown-Model.py <dir with design.py> 2026-12-23-FirstBuildCost-Data.csv <out dir>`.
  - `design.py` comes from `git show MainBoardRouting:Hardware/V1/Scripts/design.py` (Draft12c), read-only.
- `2026-12-23-CostDown-Chart.svg`: the chart.

## 0. Method

**Baseline:** option B, re-added from `2026-12-23-FirstBuildCost-Data.csv`:
- main board, 2 assembled: **$641.99**;
- power board, 3 assembled: **$436.40** (2 assembled: $363.49);
- shipping: $35 EST;
- **total $1,113.39**, reported as "about $1,115".

**The $1,115 also left out about $175 (EST)** of items bought elsewhere. That's the checker's $100–250, made up of:
- heatsinks, gap pads and terminal hardware for the power boards, $125;
- cables, crimps, XT60, wire and fuses, $50.

So the full first-report plan was about $1,290.

**Main-board model:** today's design, `design.py` Draft12c, costed with JLCPCB's Standard PCBA fees (price page, last updated Oct 22, 2026).
- **Unit prices:** the CSV's where the value matches; otherwise EST.
- **JLCPCB buys:** a 20-piece minimum plus 10 for attrition on passives, and need + 1 on parts under $0.50.
- **Result:** $648.87, against the report's $641.99. Draft12c has 150 types where the report had 160, but it adds the wheel-speed sheet.
- **The LCSC kit model (EST):**
  - passives: 50-piece cut tape at 1.3× JLCPCB's price break;
  - everything else: need + 1, at 1.15×.

**What the Owner already owns and is assumed reused:**
- the two MDDS30s;
- the motors and battery;
- the contactor (LEV100);
- the e-stop button (unless it latches, see the placeholder);
- the ATO 15 A fuse holder (already marked "hand-fit, Owner-bought" in `design.py`);
- a soldering iron.

None of these is in any total.

## Part 1. What drives the $1,115, line by line (option B)

| Driver | Main (2 assembled) | Power (3 assembled) | Total | Share |
|---|---|---|---|---|
| **Part-type loading fee, $1.53 per SMT type, Basic or Extended** | 160 × = **$244.80** | 32 × = $48.96 | **$293.76** | 26 % |
| Setup + stencil + 2 fixtures, per design ($25.56 + $8.21 + $16.42) | $50.19 | $50.19 | $100.38 | 9 % |
| X-ray ($1.64 each for 1–10 parts, $0.82 for 11–50) | 8 × $1.64 = $13.12 | 42 × $0.82 = $34.44 | $47.56 | 4 % |
| SMT joints, through-hole, confirm, packing | $16.66 | $9.14 | $25.80 | 2 % |
| **Bare PCBs, 5 each (EST)** | $55: 200 × 160 mm, 4 layers, 1 oz | **$98**: 4 layers, 2 oz outer, filled via-in-pad | $153 | 14 % |
| **Parts** | **$262.22** | **$195.67** | **$457.89** | 41 % |
| Shipping, one parcel (EST) | | | $35 | 3 % |
| **Total** | **$641.99** | **$436.40** | **$1,113.39** | |

**The fee lines, item by item:**
- **Assembly setup, stencils and fixtures:** $50.19 per design, whatever the quantity. Two designs come to $100. Unavoidable on Standard PCBA.
- **Part loading:** the biggest single line, and almost all of it is on the main board. 160 types × $1.53 = $245.
  - The main board has 782 placed SMT parts (Draft12c) of 150 types.
  - 74 of those types are used only once on the board, and 99 are used once or twice.
  - So the fee comes from the variety of parts, not their number.
- **Extended-part fees:** none on Standard. Standard charges loading on Basic and Extended alike. Economic charges $3.07 for each Extended type and nothing for Basic, but the ESP32 module rules Economic out (Part 2.6).
- **X-ray:** $48 in all.
  - **Power board:** 14 leadless parts per board (2 VQFN, 8 SO-8FL, 4 HSOF) = $34 for 3 boards.
  - **Main board:** 4 per board = $13.
- **Layer count, copper weight and via-in-pad:** these all sit inside the power board's $98 PCB, which is EST. JLCPCB publishes no price for 2 oz copper or for 4-layer via-in-pad.
  - The report's split (EST): base about $8, 2 oz outer +$35, 1 oz inner +$10, 4-layer via-in-pad +$45.
  - The main board's $55 is mostly fixed charges plus PCBA edge rails. The board area is only about $11 of it.
- **Board size:** at most $1–5 on the main board (main README, "Board size" table).
- **Quantity:**
  - The third power board costs **$73**.
  - The second main board can't be avoided (JLCPCB assembles at least 2). Its cost is one board's parts, about $100–130, plus joints.
  - Bare boards beyond those assembled cost almost nothing extra, because 5 is JLCPCB's minimum anyway.

**The parts themselves (from the CSV):**

| Board | Biggest lines |
|---|---|
| Main ($262) | **140 types had no LCSC code** and were priced by analogue: **$125 EST**. ADS7828 ×4 $20.03; DAC7574 ×2 $19.95; SN74LVC1G123 ×6 $11.17; two pre-order minimums (15 A ATO holder $9.79, LMR36520 $9.32); Micro-Fit 2×12 ×4 $8.39; **ESP32-WROOM-32E ×2 $7.48**; TLV7031 ×18 $6.80 |
| Power ($196) | **48 Panasonic hybrid capacitors $65.55**; **12 IPT007N06N FETs $36.47** and **24 NTMFS5C628NL FETs $12.85**; 57 × 4.7 µF 100 V 1210 ceramics $32.20; TPS7A4001 ×3 $9.67; INA240 ×3 $9.40; shunts $6.67; **DRV8701 gate drivers ×6 $6.50**; Micro-Fit 2×12 connectors ×3 $5.95 |

The connectors and the ESP32 are small lines. The FETs, the capacitors and the 140 uncoded main-board lines are the big ones.

**Outside the $1,115:**
- the bought-elsewhere items, $100–250 (central $175, see above);
- **the H7 module.** It's optional; V1 runs on the ESP32. We didn't price it, because no plan needs it;
- the wheel sensors. The ZF option was $123 for 4; the Owner has since switched to Hall switches, about $21 with magnets (EST, re-priced in revision 3), which is in every total;
- tax and import duty;
- pre-order risk: about $10 or more per line that's out of JLCPCB stock on the day (checker's ceiling: +$290).

## Part 2. What the first robot needs, and the cheapest ways to build it

### 2.1 The minimal main board (MDDS30 mode)

| Block (sheet) | Parts per board | Types removed | Saving at JLCPCB (2 boards) | Safety | What we lose |
|---|---|---|---|---|---|
| Sprayer pump (10), **except the GATE_12V parts** R1004, D1004, D1001, C1001, C1002 | 9 | 5 | $22 | **Checked.** Sheet 10 isn't pump-only: it also makes GATE_12V, the brakes' gate supply. Those five stay (checker F1) | Spraying |
| Tracker supply and header (11), with the GPS and modem UART parts | 31 | 6 | $20 | Checked. Firmware leaves those UARTs off (checker nit 2) | The tracker |
| TFT backlight (19) | 12 | 1 | $4 | Checked | The local display |
| H7 module parts (15), **except the 8 mode-A links** | 58 | 2 | $12 | Checked | Mode B / the H7 |
| Power-board-only inputs (16): U1603 ADC, U1604 DAC, U1605 bus switch, the divider top legs and caps, and the 4 VREF clamps. **The bottom legs R1607, R1609, R1611, R1613, R1615 and R1617 stay**, so unused ADC channels read 0 V (checker nit 1) | 44 | 3 | $37 | Checked | Per-wheel current cap, current, regen and temperature readings. The MDDS30 has none |
| U1606 BUS_LOW inverter (16) | 3 | 0 | $0.2 | **Checked (rev 3).** BUS_LOW goes only to the VREF clamps, which are left off. BUS_GOOD_FAST keeps all its other loads | Nothing |
| OLED isolator and header (5): U502, U503, J502 | 7 | 1 | $4 | **Checked (rev 3).** The ESP32's I²C segment keeps its pull-ups, U504 and the mode-A links | The OLED |
| USB-C programming (3): J301, CH340C, USBLC6, AP2112, auto-reset. **R308 (USB_3V3 pull-down) and R310 (U0RXD pull-up) stay** | 22 | 5 | $14 | **Checked (rev 3).** U202 runs in priority mode, so with VIN2 (USB_3V3) open and held at 0 V by R308, the buck feeds 3.3 V. We flash through J401 with a **3.3 V** USB-UART dongle ($8), **on pack power**; EN and IO0 (R401/R402, SW401/SW402) stay | USB bench power and one-click flashing |
| Power-board drive-port gates (18): U1801–U1806, their caps, the 100R series resistors and pull-downs on the unused lines | 24 | 0 | $5 | **Checked (rev 3).** Not in the pin-22 path; they gate only the power-board lines. **Makes this build MDDS30-only (below).** **Kept:** J1801 and its R1801/R1802, C1801; R1815/R1825 and C1808/C1815 (board present); R1826–R1831 and C1816/C1817 (pin 22); the nFAULT/SHORT pull-ups | The power-board ports, until refitted |
| **Total left off** | **210** | **23** | **$123** | All 9 checked (two DNP checks, fixes applied) | |

**Kept fitted in every plan:**

| Sheet | Block | Why |
|---|---|---|
| 1, 2 | Pack input, protection, 3.3 V, the PERIPH switch | Needed to run |
| 4 | ESP32, the J401 UART header, BOOT and RESET | Needed to run and to flash |
| 5 | TCA9534 (U501) and TCA9535 (U504) | E-stop, K1 and K1-coil sense, SW24, board present, REMOTE_START, CHARGER_PRESENT, AT_LIMIT. R514/R515 stay |
| 6 | Watchdog | Safety |
| 7 | Safety chain: K1, Start logic, contactor, precharge, SW_24V, bus bleed | Safety. **The 0.1 % resistors here set the thresholds and timers.** Switching to 1 % would save cents and move the trip points, so they stay |
| 8 | Charge inhibit | An interlock |
| 9 | Brakes | Not active in V1 (freewheel). Kept for the V1.5 brake test; DNP would save $32 |
| 10 | GATE_12V (5 parts) | The brakes' gate supply |
| 12 | All of it: U1201 (3V3_MOTOR LDO), C1202; U1202/U1203 (MDDS buffers), C1203/C1204; R1209/R1210; R1211 | Needed for MDDS30 mode. 3V3_MOTOR dies with the bus, so MDDS_TX stops too |
| 15 | The 8 mode-A links R1532, R1534, R1536, R1538, R1540, R1542, R1547, R1558 | R1532/R1534 carry the TX bytes; R1558 holds H7_STRAP low |
| 16 | TCA9535 U1601 and ADC U1602 | U1601 reads the brake sense, BUS_GOOD_FAST, DRIVE_EN and SHORT_TRIP. U1602 reads CHG3, the charge-inhibit monitor |
| 17 | Driver enable, trip latch, BUS_GOOD, and the MDDS interlock: U1709, Q1701, Q1702, R1718, D1705 | Safety |
| 18 | J1801, R1801/R1802, R1815/R1825, C1808/C1815, R1829/R1831, C1816/C1817 | Mode select, board present and pin 22 |
| 20 | Wheel-speed inputs | The Hall sensors, and firmware rule 17 |

**What's left:** 603 parts per board: 579 SMT (1,580 pads) and 24 through-hole, of 123 SMT types. All of it at JLCPCB (2 boards) would cost **$525.5**, against $648.9 for everything. That's $123 off today's Draft12c design. The chart's −$115 is measured from the reported $641.99, which had 160 types.

**This build is MDDS30-only** (DNP check rev 3, S-CD3-1). With the port gates off, a power board plugged into J1802/J1803 would get no hardware gating: no PWM AND DRV_RUN, no DIR AND BUS_GOOD, and no DRV_SLEEP_EN pull-down. So:
- **fit J1801 in the MDDS30 position (2-3, MDD_N low)**, and label the board **"MDDS30 ONLY: port gates not fitted"** (silkscreen or label);
- **firmware refuses to arm in on-board mode on this build** (U1601 P04/P05 read J1801). This is for Firmware's lead;
- the power board's own input pull-downs are TO VERIFY by its builder, in case one is ever plugged in.

Running our own power boards later means fitting the gates: 6 SOT-23/VSSOP parts and 12 resistors, by hand.

**Looked at and not cut:**
- **ADC U1602.** It's needed for CHG3. With the bottom legs kept, its other channels read 0 V.
- **The second and third expanders.** U504 and U1601 read safety lines.
- **The p4 0.1 % resistors** (R413, R414, R417, R418): 1 % would do, but the change saves cents.
- **The brakes.**
- **The 3V3_MOTOR LDO.**

**Firmware rules from the checker for MDDS30 mode** (F3 and F4, for Firmware's lead):
- Ignore AT_LIMIT_N (it's TX data), U1602 CH0–CH5, nFAULT and SHORT. They always read OK, and they give no coverage.
- Rule 17's trip in MDDS30 mode: stop, then drop the heartbeat (K1 and the contactor open, the bus falls), then PERIPH off. PERIPH is never cut while the bus is up (decision 9).

### 2.2 Building it under the Owner's rule: every SMD part at JLCPCB

Each total covers one working robot set, all-in, with the extras in 2.3.

| | **MA: JLCPCB assembles 2, every part (headline)** | MB: JLCPCB assembles every SMD part; the Owner fits the through-hole |
|---|---|---|
| JLCPCB assembly, 2 boards | $525.5: loading 123 types × $1.53 = $188.2; setup, stencil, fixtures, joints, through-hole, X-ray = $70.3; parts $212.0; bare boards ×5 $55 (EST) | $471.4: the same without the 24 through-hole parts and their manual-joint fees |
| Through-hole parts from LCSC | none | $75.8 for both boards, plus $20 shipping (EST) |
| JLCPCB shipping (EST) | $25 | $25 |
| Extras (2.3) | $132 | $132 |
| **One working set** | **≈ $682 (EST $573–848)** | ≈ $724 ($591–913) |
| Hand work | none: harness and wiring only | 24 through-hole parts on each of 2 boards, about 2 h |
| Spare | **the second board is complete** | complete once its through-hole parts are fitted |

**MB isn't a saving.** Buying the 24 through-hole parts per board separately (2 Micro-Fit 2×12, 16 small Micro-Fits, the XT60, the relay, two 5 W resistors, the thermal fuse and 4 pin headers) for both boards, plus the LCSC parcel, costs about $40–60 more than JLCPCB fitting them (EST; $42 in our model, about $65 if each board is kitted separately). The checker's rev 3b review caught that an earlier one-board kit understated it. So the headline is MA. The Owner can still fit them if they prefer.

**Ruled out by the Owner** (they put SMD parts on us; kept in the CSV):
- hand-build 1 from 5 bare boards, a stencil and an LCSC kit, ≈ $442;
- JLCPCB places only the fine-pitch parts, ≈ $539;
- JLCPCB places all but 82 SMD parts, ≈ $616.

### 2.3 The extras in every total (EST)

| Item | Central | Range | Arithmetic |
|---|---|---|---|
| Main-board harness | $45 | $30–60 | Micro-Fit housings and crimps for the board's cables, wire, the XT60 plug, blade fuses, the thermal fuse, M3 hardware. The power-board heatsinks and lugs are gone |
| MDDS30 feeds | $20 | $15–30 | 2 inline fuse holders and fuses. Each MDDS30 is fed through its own fuse from the **contactor's load-side bus** (checker F2) |
| Adapter cables | $8 | $5–12 | 2 × Micro-Fit 2×12 housing and crimps, to the MDDS30's IN1/GND. **Pin 22 and GND only; BOARD_PRESENT_N left open** |
| Hall wheel sensors and magnets | $21 | $15–28 | 6 DRV5023-class switches × $0.40–0.49 = $3 (4 + 2 spares). Magnets: 4 wheels × 16 = 64, plus 6 spares, so 70 × 6×3 mm N35 at about $0.20–0.25 each = $14–18. Wire and heat-shrink $3 |
| USB-UART dongle | $8 | $5–10 | Replaces USB-C/CH340. $0 if the Owner has one |
| **E-stop MCU and bumpers: PLACEHOLDER** | **$30** | $15–60 | EST until the builder's design lands: a CH32V003/ATtiny202-class MCU and its few passives (about $1–2); a pulse re-arm path with one or two FETs ($1); the bumper connector, pull-ups and protection ($3–5); a red momentary e-stop button if the Owner's current one latches ($10–25); board-area and loading knock-on at JLCPCB (5–8 new types × $1.53) |
| **Total** | **$132** | $85–200 | |

**The magnet price:** a DigiKey listing for a Radial Magnets 8996 (6.00 × 3.00 mm N35) shows about 0.29–0.33 per piece at 100, in regional currency (search result; the page itself returned 403, and we didn't retry). K&J Magnetics lists N35 disc packs of 100 at $14. So 100 magnets cost about $14–25 and 70 cost about $14–18. **Still EST.**

**MDDS30 wiring (checker F2):**
- **Each MDDS30 is fed through its own fuse from the contactor's load-side bus.** Size the fuse for the MDDS30.
- **The board's MOTOR_BUS is the 2 A sense and precharge net (F103/F701), not a power feed. K1 carries no motor current; the contactor does.**
- The board's MOTOR_BUS input still connects to the same load-side bus. BUS_GOOD, rule 9's checks, the bleed and 3V3_MOTOR depend on it.
- Each adapter cable carries pin 22 and GND only.
  - **BOARD_PRESENT_N stays open.** A cable that grounds it would make the interlock see a power board and hold MDDS_OE_N high. That fails safe, but the robot won't drive.
- Set the DIP switches to Serial Simplified or Packetized.

### 2.4 The ladder, every SMD part at JLCPCB

| Step | Adds | Running total (EST) | Notes |
|---|---|---|---|
| Lean main board ×2 at JLCPCB; reuse the 2 MDDS30s (MA) | | $682 | One robot set plus a complete spare main board |
| Every main-board block fitted | +$115 | $798 | Pump, tracker, H7 support, OLED/TFT, USB-C, the power-board inputs and the drive-port gates (which is why the power-board step needs this one): Draft12c's full $648.9 at JLCPCB, less the dongle |
| Our own 2 power boards | +$459 | $1,256 | $363 PCBA + $85 heatsinks + $10 shipping. Meets A5 and adds the per-wheel cap. The MDDS30s become spares |
| Optional: a spare MDDS30 | +$79 | | RobotShop US, on backorder on 2026-12-23 |

### 2.5 The ranges, and what they leave out

**How the ranges were built:** JLCPCB total −$15 to +$20; JLCPCB parts ±20 %; JLCPCB shipping $20–60; extras $85–200. MB adds the through-hole kit at ±30 % and LCSC shipping at $10–30.

**The low end is every estimate at its cheapest at once.** Plan on the central figure.

**Left out, and said so:**
- **Pre-order risk.** If a part runs out at JLCPCB on the day, a pre-order costs about $10 or more per line. MA has 123 lines; the checker's ceiling is +$290 on the full board. The known one is LMR36520ADDAR: C1858395 (FADDAR) shows 0 stock, so the BOM needs an in-stock code.
- **Tax and duty.**

### 2.6 Economic vs Standard, Basic-only parts, merging part types

- **Economic,** per PRICE and PCBA:
  - setup $8.18, stencil $1.53, no fixtures, free packing;
  - **$3.07 per Extended type**, nothing for Basic;
  - "Standard stack-up only";
  - reflow fixed at 255 ± 5 °C.
- **Main board:** the ESP32-WROOM-32E (C701341) is **"Standard Only"** (`sources/parts/C701341.txt`), which forces Standard.
  - Even with the ESP32 soldered by hand, Economic loses. About 145 of the 160 types are Extended or uncoded: about $445 on Economic, against $295 on Standard (Audit 2026-12-23 §1.2).
  - Soldering the ESP32 by hand is ruled out anyway under the Owner's rule (it's SMD). **Standard.**
- **Power board:** 2 oz outer copper isn't a standard stackup, and the hybrids sit at the edge of their rating at Economic's 255 °C (Audit V2 §2.4). **Standard.**
- **Basic-only parts:** these save cents on Standard, where Basic and Extended pay the same loading fee. None of the expensive parts has a Basic equivalent.
- **Merging part types:**
  - Draft11's merges already took 10 types out ($15).
  - Under the hand-solder plan, most of the remaining near-duplicates (13 different 0.1 % resistors, the single-gate logic) are on the hand list. So merging now saves time at the bench, not money.
  - The two pre-order lines: the ATO holder is already "hand-fit, Owner-bought" in `design.py`. LMR36520 still needs the in-stock ADDAR code; it stays with JLCPCB, because SOT-583 is fine pitch.

### 2.7 Fewer layers, a smaller main board, no via-in-pad

| Change | Saving | Cost to us | Verdict |
|---|---|---|---|
| Main board on 2 layers | EST $15–25 | A full re-layout of 782 SMT parts and about 1,640 connections, and the ground plane goes. Weeks | No |
| Main board smaller than 200 × 160 | $1–5 (main README table) | A re-plan; fails the 50 % courtyard-fill limit | No |
| Power board 4 layers at 1 oz | Part of the EST +$35 for 2 oz | The thermal design (Layout3, checker's runs) assumes 2 oz outer. Re-run the thermal model and the checker | Only with a redesign |
| Power board without via-in-pad | Part of the EST +$45 | The design has 456 filled vias under the FET pads; the thermal margin depends on them | Only with a redesign |
| Power board on 6 layers (via-in-pad is free on 6–20 layers, POFV news) | EST $0–40 | 2 oz on a 6-layer standard stackup is UNVERIFIED | Quote it if we build power boards |

No plan below the power-board step builds power boards, so those rows don't apply yet.

### 2.8 Two bare spares instead of five

**Real saving: $0.** JLCPCB's smallest 4-layer quantity is 5 (`sources/FourLayerPcb.txt`, quantity options start at "5 pcs"). Five is already the minimum, and the 3 spare bare boards cost little. The PCB line is mostly fixed charges.

### 2.9 Off-the-shelf drivers instead of our 2 power boards

**Our motors:** 30–35 A continuous, 60 A peaks of up to about 2 s, 24 V nominal, pack up to about 29 V.

| Driver ×2 | Price ×2 | Continuous | Peak | Voltage | Fit | Source |
|---|---|---|---|---|---|---|
| **Cytron MDDS30** | **$158** | 30 A per channel, "depends on the room temperature" | 80 A, "must not exceed 1 second"; derates to 50 A at 50–70 °C, 40 A at 70–100 °C, 30 A above 100 °C | 7–35 V; stops above 35 V; **no reverse-polarity protection** | **Partly:** 30 A < 35 A, 1 s < 2 s | Manual Rev 1.11 (saved); RobotShop US $79, **on backorder** 2026-12-23 |
| Cytron MDDS60 | $360 | 60 A per channel | 100 A for 1 s | 7–45 V | **Yes:** 60 A continuous covers the 60 A, 2 s peaks; more room for regen | RobotShop US $180, in stock |
| Dimension Engineering Sabertooth 2×32 | $250 | 32 A | 64 A (no duration given) | 6–30 V nominal, **33.6 V absolute maximum** | No: 32 A < 35 A, and the 33.6 V limit is tight above a 29 V pack | DE product page, $124.99 |
| Our power board ×2 (JLCPCB) | $363 + $85 heatsinks | Designed for 35 A, with thermal checks | Designed for 60 A | 24 V, 100 V parts | **Yes** | CSV N = 2 |

**What we lose with any Cytron driver:**
- **The per-wheel current cap and its calibration.** On our board it's the DAC7574 → DRV8701 VREF. The Cytron's own limit is fixed inside it.
- **AT_LIMIT_N.** Pin 22 carries MDDS_TX instead.
- **Per-wheel ISENSE, bus REGEN_I and REF_SENSE,** and the firmware cross-checks built on them: the loose BUS− check and the dead-rail check.
- **The power-board NTC temperatures.** The MDDS30 measures its own temperature but doesn't report it.
- **DRV_SLEEP_EN, the fast hardware sleep.** In MDDS30 mode ONB_OK is low and our drivers aren't there. An MDDS30 stops when its bus drops (K1 opens) or when firmware sends stop.
- **A command timeout.** In serial mode we found none in the manual: the 100 ms timeout described there is for RC/PWM "MCU mode".
  - So if the controller hangs, the MDDS30 keeps obeying its last command until the watchdog reboot sends stop and the safety relay (K1) opens.
  - V1 runs freewheel, so the robot then coasts to a stop. The brakes aren't active in V1.

**At its limit (MDDS30 manual §7):**
- "Current limit protection", plus an OC LED that "light[s] up if overcurrent happened".
- Over temperature, it "will gradually lower down the duty cycle": 80 A below 50 °C, 50 A at 50–70 °C, 40 A at 70–100 °C, 30 A above 100 °C.
- Its only stated shutdowns are over-voltage (above 35 V) and the input check at power-up.
- So at A5's loads it limits and slows. **A performance risk, not a safety one:** the hardware chain (e-stop, watchdog, K1) is unchanged.

**Proven code (Firmware's input, via the lead):** today's firmware already drives two MDDS30s, and it ran on the robot on 2026-12-05. The MDDS30 plans need no new motor firmware.
- **Still open:** whether the MDDS30's RX has its own pull-up, and what it does with RX held low (main README decision 9). Its manual doesn't say. Until that's known, firmware keeps PERIPH on while the bus is up.
- **Still open (MDDS60): is it a drop-in upgrade? TO VERIFY.**
  - We found no MDDS60 manual. RobotShop's page has no documents and says only "UART (serial) command", with the "smart features of MDDS10".
  - Cytron's site returned 403 for the MDDS30, so we didn't try it for the MDDS60.
  - A guessed manual path on Cytron's CDN returned 404.
  - A Farnell datasheet link from a search timed out.
  - So we can't confirm that the MDDS60 takes the MDDS30's Simplified (1 byte: bit 7 channel, bit 6 direction, bits 0–5 speed) or Packetized commands. Check it before choosing MDDS60s.

**Wiring:** see 2.3 (checker F2).

### 2.10 Shipping

| Parcel | EST |
|---|---|
| JLCPCB, assembled boards | $25 ($20–60). JLCPCB's shipping page returned 404 for the costing note |
| LCSC through-hole parts (MB only) | $20 ($10–30). Forum reports put a small parcel to the US at $8–30 |

### 2.11 The full cut list (from the deep-dive pre-read, 2026-12-25)

Savings are per robot set, measured from our full design ($1,256), with every SMD part assembled. **No cut touches the hardware safety chain** (K1, the e-stop cut, the watchdog, the contactor and the trip latch), with two exceptions:
- the MDDS30 swap: the latch stays, but it gets no driver-fault input;
- the bare minimum: it drops the charge-inhibit interlock, and firmware loses three monitoring lines unless they're re-pinned.

| Cut | Saving (EST) | What it costs in safety or function |
|---|---|---|
| **Reuse the MDDS30s instead of our 2 power boards** | **−$459** | Loses A5 (the MDDS30's 80 A peak "must not exceed 1 second"; A5 wants 60 A for 2 s), the per-wheel cap, the current and temperature readings, and driver-fault and short-trip coverage. A short is caught by the MDDS30's own current limit plus a fuse per driver. Chain intact; the trip latch gets no driver faults |
| **Leave non-V1 blocks off the main board** (pump, tracker, TFT, H7, OLED, USB-C, power-board inputs, drive-port gates) | **−$115** | Checked twice by our checker. The board becomes MDDS30-only, and refitting later means hand-soldering. Chain intact |
| Power board without filled via-in-pad | −$45 of the $98 PCB | **No.** The 143.6 °C worst-case peak (6.4 K under target) was modeled with the 456 filled vias. A 6-layer stack, where filled vias are free, might save $0–40, but 2 oz copper on 6 layers is UNVERIFIED |
| Power board at 1 oz outer copper | −$35 | **No, at A5.** The 70 A bus necks and the FET heat path are sized for 2 oz. Only with a lower A5 |
| Bare-minimum board instead of the lean board (not designed; EST; scenario O0 in the model) | −$58 | Drops the brake provisions (−$37), **the charge-inhibit interlock (−$5)**, ADC U1602 (−$13) and U504 (−$3): firmware loses CHARGER_PRESENT, PERIPH_OK and the CHG3 monitor unless re-pinned. U501 and U1601 keep the e-stop, K1, BUS_GOOD and short-trip lines. Priced on 4 layers. A new design, still about twice $300 |
| Small safety-only board from today's circuits (not designed; EST; scenarios S0/S1) | −$150 (set ≈ $530) | Power input, watchdog, K1 and contactor drive, trip latch, BUS_GOOD, MDDS30 link, charger lock-out and 4 wheel inputs: 94 types, on a small 2-layer PCB with ESP32 dev boards. $300–350 needs about 30–40 types |
| Merge main-board part types (42 resistor and 16 capacitor values; 24 are used once) | −$15–30 | Each type merged saves $1.53. No function lost if the values tolerate it. The 0.1 % safety-threshold resistors stay |
| Main board, 4 layers to 2 | −$15–25 (today's 200 × 160 board); about −$40 for a new, much smaller board | Weeks of re-layout for 782 parts, and the ground plane goes, which costs noise margin on the safety comparators and timers. Not recommended. The −$40 for option 0 is a smaller board as well as fewer layers; the ground-plane verdict is the same, so option 0 is priced on 4 layers |
| One shared 5 V regulator for the 4 wheel ports (not four TPS7A4001s) | −$19 | A short on one port's supply could drop all four. The per-port PTCs limit it. Chain intact |
| Two wheel-sensor ports instead of four | −$20–25 | Loses the per-wheel slip check (firmware rule 17 uses all four). Chain intact |
| Standard (not vibration-rated) hybrid capacitors on the power boards | −$5–15 | Loses the vibration rating on a mower. The price of the alternative (EEH-ZU1H221P) isn't checked, and LCSC had only 185 in stock |
| Fewer 4.7 µF 100 V ceramics on the power boards (19 per board) | −$5–10 | Less ripple margin on the bus; needs the builder's check |
| Smaller main board | −$1–5 | It would fail the courtyard-fill limit; needs a re-plan |
| Cheaper ESP32 module (a C3 class) | −$3–4 | A firmware port and a pin re-map. Not worth it |
| Power board, 4 layers to 2 | **Likely impossible** | In1 is the GND plane and In2 the VBUS plane. The bus necks need In2 plus the bottom copper to carry 70 A, and the FET heat path runs through the planes and filled vias. The board would have to be redesigned and re-modeled, and the 2 oz copper and filled vias would still be paid for |
| Merge the two power boards into one | +$100–150 (costs more) | JLCPCB assembles at least 2, so one 4-channel board means paying for a spare double board. The motor wiring also runs front to rear |
| Merge main and power onto one PCB | More, not less | The 2 oz copper and filled vias would cover the whole 200 × 160 mm board. One assembly setup ($50) is saved, but the bare PCB grows far more |
| H7 module; X-ray on the power boards ($23) | $0 | No plan buys the H7, and its support parts are off the lean board. X-ray follows the leadless packages |

## Part 3. Where this leaves us

**The cheapest set with every SMD part assembled at JLCPCB is MA: about $682 (EST $573–848).** The Owner called the numbers "way out of bounds". This report feeds Saturday's deep dive, and the decision is made there.

| Step | Change | Running total |
|---|---|---|
| As reported (option B, JLCPCB only) | | $1,113.39 |
| Bought elsewhere, not in the $1,115 (EST) | +$175.00 | $1,288.39 |
| Reuse the Owner's 2 MDDS30s: no power boards (−$436.40 PCBA, −$125 power hardware, +$28 MDDS30 fuses and adapters) | −$533.40 | $754.99 |
| Main board: only what the first robot needs, still JLCPCB assembling 2 | −$116.51 | $638.48 |
| Shipping and harness for one robot (JLCPCB parcel $25 instead of $35, the main-board harness, a USB dongle) | −$7.00 | $631.48 |
| Hall wheel sensors and magnets (EST, re-priced) | +$21.00 | $652.48 |
| E-stop MCU and bumpers (EST placeholder) | +$30.00 | **$682.48** |

**What would get to $300:** only removing the custom main board.
- That means an ESP32 dev board, a relay for the contactor and direct e-stop wiring, with the two MDDS30s reused.
- It drops the hardware watchdog, the trip latch and BUS_GOOD.
- **We don't recommend it.**

**What the MDDS30 plans give up** (the checker and Wags):
- per-wheel current limits and calibration;
- the current and temperature readings;
- the fast driver shutoff;
- **driver-fault and short-trip coverage.** In MDDS30 mode, nFAULT and SHORT always read OK. The protection against a short is the MDDS30's own current limit plus each driver's fuse.
- If the controller hangs, the MDDS30 keeps obeying its last command until the watchdog reboot sends stop and the safety relay opens.
  - K1 opens, CHAIN_K dies and the contactor opens.
  - The MDDS30s lose their supply, 3V3_MOTOR dies with the bus, and MDDS_TX stops.
- **In V1, an e-stop or watchdog trip opens K1 and the robot coasts to a stop,** because the brakes are on manual freewheel.
- This lean board can't run our own power boards later without fitting the port gates.

**The A5 trade (the Owner's call):** the MDDS30 is rated 30 A continuous and 80 A peaks that "must not exceed 1 second" (manual Rev 1.11), derating to 50 A at 50–70 °C. A5 asks for 30–35 A continuous and 60 A for up to about 2 s, which is outside its rating even at room temperature. At its limit the MDDS30 limits current and slows. That's a performance risk, not a safety one.

**Footnote, the MDDS60:** if A5 must stand without our power boards, two MDDS60s cost $360 (RobotShop US, $180 each, in stock). They're rated 60 A continuous and 100 A for 1 s. Whether they take the MDDS30's serial commands is TO VERIFY.

## What we couldn't price, or didn't verify

| Item | Status |
|---|---|
| Bare PCB prices | Main $55 (with PCBA rails) or $45 (bare): JLCPCB publishes none for these specs. EST |
| Stencil | $10 EST; no saved JLCPCB stencil price |
| Shipping | JLCPCB and LCSC prices weren't verifiable without a cart |
| LCSC kits | EST, by model; no LCSC cart was used. 110 of Draft12c's 150 SMT types have no LCSC code or no match in the checked CSV; their prices are analogues |
| Magnets | EST from search results (DigiKey 403; K&J pack) |
| E-stop MCU and bumpers | **Placeholder** until the builder's design lands |
| The four new cuts (U1606, OLED, USB-C, port gates) | Checked (DNP check rev 3). The build becomes MDDS30-only (2.1) |
| MDDS30 RX | Pull-up and held-low behaviour: not in the manual (decision 9 stays open) |
| MDDS60 | Serial-protocol compatibility: TO VERIFY |
| MDDS30 stock | On backorder at RobotShop US on 2026-12-23 (spare only) |
| Tax and import duty | Not included |
| Micro-Fit crimp tool | Not included: about $30–40 EST if the Owner has none; the harness and adapters need crimping |

## Sources (read 2026-12-23)

| Tag | Source |
|---|---|
| PRICE | JLCPCB, "PCB Assembly Cost", last updated Oct 22 2026: https://jlcpcb.com/help/article/pcb-assembly-price (saved `Tools/JlcpcbRules/sources/PcbAssemblyPrice.txt`) |
| PCBA | JLCPCB PCBA capabilities: https://jlcpcb.com/capabilities/pcb-assembly-capabilities (`PcbaCapabilities.txt`) |
| PROTO | JLCPCB prototype assembly FAQ, "The minimum order quantity is 2 boards" (`PrototypeAssembly.txt`) |
| 4L | JLCPCB 4-layer page: quantities from 5 pcs (`FourLayerPcb.txt`) |
| POFV | JLCPCB, free via-in-pad on 6–20 layers (`NewsFreeViaInPad6to20.txt`) |
| C701341 | JLCPCB part page, ESP32-WROOM-32E-N4, "Standard Only" (`sources/parts/C701341.txt`) |
| MDDS30 | Cytron, *SmartDriveDuo-30 MDDS30 User's Manual*, Rev 1.11, July 2019. Saved as `Jobs/2026-12-RobotBoard/Datasheets/Cytron-MDDS30-UsersManual-Rev1.11.pdf`, logged in `Downloads.tsv` (sha256 7fa61fe9…) |
| RS30 | RobotShop US, SmartDriveDuo 30A: https://www.robotshop.com/products/smartdriveduo-smart-dual-channel-30a-motor-driver ("Price: 79.00 USD", backorder) |
| RS60 | RobotShop US, SmartDriveDuo 60A: https://www.robotshop.com/products/cytron-smartdriveduo-smart-dual-channel-60a-motor-driver ($180.00, in stock, 60 A, 100 A for 1 s, 7–45 V) |
| DE | Dimension Engineering Sabertooth 2×32: https://www.dimensionengineering.com/products/sabertooth2x32 ($124.99; 32 A continuous, 64 A peak; 33.6 V absolute maximum) |
| CSV | `2026-12-23-FirstBuildCost-Data.csv` (the checked costing) |
| REVIEW | `Tools/JlcpcbRules/Review-2026-12-23.md`, "Costing check" (bought-elsewhere EST, pre-order ceiling) |
| AUDIT | `Tools/JlcpcbRules/Audit-2026-12-23.md` and `-V2.md` (Economic vs Standard, ESP32, hybrid reflow) |
| DESIGN | Main: `Hardware/V1/Scripts/design.py`, README and DesignSpec on MainBoardRouting (17d69ba). Power: `Hardware/V1/PowerBoard/README.md` on PowerBoardRouting (4b916e7). Both read-only |
| HALL | DRV5023AJQDBZRQ1, LCSC C2863758, about $0.40 each at 1 (web search of lcsc.com, 2026-12-23); DigiKey listing $0.49 |
| MAGNET | Search results, 2026-12-23: DigiKey, Radial Magnets 8996, 6.00 × 3.00 mm N35, about 0.29–0.33 each at 100 in regional currency (page 403, not retried); K&J Magnetics N35 disc packs of 100 at $14. EST |
| CHECK | `Jobs/2026-12-RobotBoard/Reviews/2026-12-23-MainBoard-Draft11-CheckerReview.md`, "Cost-down DNP check" (fixes F1–F4, nits 1–3) and "Cost-down DNP check (rev 3)" (S-CD3-1, nits 1–3) |
| REVIEW3 | `Tools/JlcpcbRules/Review-2026-12-23.md`, "Cost-down check (rev 3)" |
| ESTOP | The Owner's decision via the lead, 2026-12-23: momentary e-stop with a small e-stop MCU, remote re-arm pulse, NC bumpers. Not yet designed |
| FW | Firmware's input, via the lead: today's firmware drives two MDDS30s, ran on the robot 2026-12-05 |
