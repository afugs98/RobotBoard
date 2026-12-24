# Cost-down detail: one robot set, 2026-12-23

*ElectricalTeam cost engineer. This is the backing for `2026-12-23-CostDown.md`. Every figure has a source or is marked **EST** (our estimate). All prices are US$ before tax, import duty and coupons. Nothing was quoted or ordered, and no accounts were used.*

**Revision 2 (the lead's changes, 2026-12-23):**
- The wheel-speed inputs stay in every plan, for the Owner's new Hall switches. Their cost is in every total.
- The brakes aren't active in V1, which runs freewheel. Their parts stay fitted for the V1.5 test.
- A5 is set out as an Owner decision.
- Firmware's input: the MDDS30 code is already proven on the robot.

The totals below are revision 2's.

**Files:**
- `2026-12-23-CostDown-Data.csv`: the waterfall, the options, the drivers, the main-board cuts and plans.
- `2026-12-23-CostDown-Model.py`: the model that makes the CSV and the chart. Run it with `python3 -I 2026-12-23-CostDown-Model.py <dir with design.py> 2026-12-23-FirstBuildCost-Data.csv <out dir>`.
  - `design.py` comes from `git show MainBoardRouting:Hardware/V1/Scripts/design.py` (Draft12c), read-only.
- `2026-12-23-CostDown-Chart.svg`: the chart.

## 0. Method, and a check that the model reproduces the report

**Baseline:** option B, re-added from `2026-12-23-FirstBuildCost-Data.csv`:
- main board, 2 assembled: **$641.99**;
- power board, 3 assembled: **$436.40** (2 assembled: $363.49);
- shipping: $35 EST;
- **total $1,113.39**, reported as "about $1,115".

**Main-board model:** I re-costed the main board from today's design, `design.py` Draft12c on branch MainBoardRouting. The method is the same as the costing note:
- **Fees:** JLCPCB Standard PCBA fees (price page, last updated Oct 22, 2026).
- **Unit prices:** the CSV's, where the part value matches. Otherwise EST.
- **Buy quantities:** passives carry a 20 minimum plus 10 attrition; other parts are need + 1 if they're under $0.50.
- **Result:** $648.87, against the report's $641.99 (+$6.9).
  - Draft12c has **150** SMT part types, against 160 in the report. Draft11's merges took 10 out (−$15).
  - But Draft12c adds the wheel-speed sheet, with four TPS7A4001s at $3.22 each (+$22).
  - So the model tracks the report closely. Every main-board saving below is a difference inside this model.

**The bought-elsewhere items (EST)** come from the checker's list (Review-2026-12-23 "Costing check", item 2), split two ways:

| Group | Option B (3 power boards) | 2 power boards | Cytron drivers |
|---|---|---|---|
| Power-board items: heatsinks ($45–120 for 3), gap pads ($15–45 for 3), terminal bolts, lugs and washers ($15–30) | $125 | $85 | $20: drive-fuse holders, fuses and ring lugs (EST) |
| General: cable halves, crimps, XT60 plug, wire ($30–60), thermal fuse (< $10), blade fuses | $50 | $50 | $50 |
| **Total** | **$175** (checker: $100–250) | **$135** | **$70** |

The MDDS30 has its own heatsink, plus a header for an optional 5 V fan ("not included", manual §5). So no heatsink is bought for it.

**Wheel sensors, in every plan (EST $10, range $7–14):**
- 4–5 DRV5023-class Hall switches at about $0.40–0.49 each (LCSC C2863758, the DRV5023AJQDBZRQ1, about $0.40; DigiKey $0.49);
- plus magnets for the Owner's printed targets (EST $5–10).
- The ZF GS100502 ($123 for 4) is dropped (the Owner's call).
- Firmware rule 17 also uses the wheel inputs.
- The board's 5 V per-channel supply and its pull-up suit an open-drain Hall switch (sheet 20 note). The builder should confirm the DRV5023's 2.5–38 V supply and open-drain output against sheet 20 before ordering.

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
- **Extended-part fees:** none on Standard. Standard charges loading on Basic and Extended alike. Economic charges $3.07 for each Extended type and nothing for Basic, but the ESP32 module rules Economic out (Part 2.3).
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
- the wheel sensors. The ZF option was $123 for 4; the Owner has since switched to Hall switches, about $10 with magnets (EST), which revision 2 adds to every total;
- tax and import duty;
- pre-order risk: about $10 or more per line that's out of JLCPCB stock on the day (checker's ceiling: +$290).

## Part 2. Options, each costed for one robot set

### 2.1 Hand-soldering the big or through-hole parts

| What we solder by hand | Main-board saving | Hand work |
|---|---|---|
| Through-hole only (25–31 parts) | **≈ $6** (model: $648.9 → $642.9 with the parts bought at LCSC). Confirms the report's "about $9, not worth it" | 1 h EST |
| Through-hole + types used once (55–66 SMT) | ≈ $85 before LCSC shipping, ≈ $65 after. Lean plan: $547.9 → $496.6 | 3–4 h EST |
| **Through-hole + types used once or twice (87–104 SMT)** | ≈ $110 before LCSC shipping, ≈ **$90** after. In the lean plan: $547.9 → $477.3 = **$71** | **about 5 h EST** |
| Through-hole + types used up to four times (138–147 SMT) | ≈ $130 before LCSC shipping, ≈ $110 after. Lean plan: $453.0 | 6–7 h EST |

**Why it saves:**
- Each type taken off JLCPCB's list saves $1.53 in loading.
- It also saves the JLCPCB part minimums: 20 + 10 on passives, for parts we'd only need 2 of.
- We buy those parts at LCSC instead, for **one** board, with spares. The LCSC kit model (EST):
  - passives: 50-piece cut tape at about 1.3× JLCPCB's price break;
  - everything else: need + 1 at 1.15×.
- Plus LCSC shipping, about $20 EST ($10–30).

**What's in the recommended hand list,** on the lean set (87 SMT + 25 through-hole, including the 4 wheel-sensor connectors):

| Package | Parts |
|---|---|
| 0603 resistors | 27 |
| SOT-23-6 | 7 |
| SOT-23 | 6 |
| 0805 capacitors | 6 |
| SOT-23-5 | 4 |
| 0805 resistors | 4 |
| SOD-123 | 4 |
| TO-252 | 3 |
| 2 each | SMB, 1812 fuses, 1206 resistors, LEDs, tactile switches, test pads, the two SMDIP-4 optocouplers |
| 1 each | SOIC-16, SOT-223, SMC, SMA, 2010, 0603 and 1206 capacitors, the two electrolytics, the inductor, the blade-fuse holders |

**What stays with JLCPCB:**
- every fine-pitch or hidden-pad part (VSSOP, TSSOP, SC-70, MSOP, SOT-583, TDSON, TO-277, LFPAK33, the ESP32, USB-C);
- every type used 3 times or more.

**The power board:**
- Soldering J301 (through-hole) by hand saves **$4**.
- The FETs (HSOF/TOLL, SO-8FL), the VQFN gate drivers and the DRV8701 need reflow on 2 oz copper. That's not iron work.
- The 16 hybrids per board could be hand-soldered, but that saves only $1.53 in loading. Not worth it.

**What it costs us:**
- A wrong value in the wrong place is the main risk: 87 different small parts. Kit them by reference designator.
- The spare main board stays without the hand-soldered parts.
- If nobody wants to solder, JLCPCB places them for about **+$75**.

### 2.2 Assembling only the minimum

- **2 per design is JLCPCB's floor:**
  - PCBA capabilities page: "Order Volume: 2 - 50 pcs" (Economic), "2 - 80000 pcs" (Standard).
  - Prototype assembly page: "The minimum order quantity is 2 boards".
- **"Assemble 2 of 5" exists,** through the shortage setting (checker, Costing check §1). Keep "Require Full Quantity", so the 3 bare spares ship.
- **"Assemble 1" doesn't exist.**
  - **Panels don't get around it.** Each extra design in a panel is charged $25.56 on Standard ($8.18 on Economic) (PRICE, "Panel" row), and the 2-board minimum still applies.
  - **Economic PCBA has the same minimum of 2.**
  - The "single board assembly surcharge" ($0.48) is a bulk-order rule, not a 1-board option.
- **Saving from 3 power boards to 2: $72.91** (CSV), plus one fewer heatsink set (EST $40).

### 2.3 Economic vs Standard, Basic-only parts, merging part types

- **Economic,** per PRICE and PCBA:
  - setup $8.18, stencil $1.53, no fixtures, free packing;
  - **$3.07 per Extended type**, nothing for Basic;
  - "Standard stack-up only";
  - reflow fixed at 255 ± 5 °C.
- **Main board:** the ESP32-WROOM-32E (C701341) is **"Standard Only"** (`sources/parts/C701341.txt`), which forces Standard.
  - Even with the ESP32 soldered by hand, Economic loses. About 145 of the 160 types are Extended or uncoded: about $445 on Economic, against $295 on Standard (Audit 2026-12-23 §1.2).
  - In the lean plan, 59 types go to JLCPCB: 10 Basic, 18 Extended, 31 with no code yet.
  - Economic might come out even there, but only with the ESP32 soldered by hand and the uncoded types checked. **Not worth the risk.**
- **Power board:** 2 oz outer copper isn't a standard stackup, and the hybrids sit at the edge of their rating at Economic's 255 °C (Audit V2 §2.4). **Standard.**
- **Basic-only parts:** these save cents on Standard, where Basic and Extended pay the same loading fee. None of the expensive parts has a Basic equivalent.
- **Merging part types:**
  - Draft11's merges already took 10 types out ($15).
  - Under the hand-solder plan, most of the remaining near-duplicates (13 different 0.1 % resistors, the single-gate logic) are on the hand list. So merging now saves time at the bench, not money.
  - The two pre-order lines: the ATO holder is already "hand-fit, Owner-bought" in `design.py`. LMR36520 still needs the in-stock ADDAR code; it stays with JLCPCB, because SOT-583 is fine pitch.

### 2.4 Fewer layers, a smaller main board, no via-in-pad

| Change | Saving | Cost to us | Verdict |
|---|---|---|---|
| Main board on 2 layers | EST $15–25 | A full re-layout of 782 SMT parts and about 1,640 connections, and the ground plane goes. Weeks | No |
| Main board smaller than 200 × 160 | $1–5 (main README table) | A re-plan; fails the 50 % courtyard-fill limit | No |
| Power board 4 layers at 1 oz | Part of the EST +$35 for 2 oz | The thermal design (Layout3, checker's runs) assumes 2 oz outer. Re-run the thermal model and the checker | Only with a redesign |
| Power board without via-in-pad | Part of the EST +$45 | The design has 456 filled vias under the FET pads; the thermal margin depends on them | Only with a redesign |
| Power board on 6 layers (via-in-pad is free on 6–20 layers, POFV news) | EST $0–40 | 2 oz on a 6-layer standard stackup is UNVERIFIED | Quote it if we build power boards |

In P3 no power boards are built now, so the power-board rows don't apply yet.

### 2.5 Two bare spares instead of five

**Real saving: $0.** JLCPCB's smallest 4-layer quantity is 5 (`sources/FourLayerPcb.txt`, quantity options start at "5 pcs"). Five is already the minimum, and the 3 spare bare boards cost little. The PCB line is mostly fixed charges.

### 2.6 The H7 module

- **It's already outside the $1,115,** and V1 runs on the ESP32 (sheet 15 note: "the board runs fully in mode A without it").
- **Leaving its support parts off saves $12:** 58 parts per board (the socket, module power, buffers and series resistors).
- **The mode-A links stay fitted:** R1532, R1534, R1536, R1538, R1540, R1542, R1547, R1558.
- No cheaper module is needed for V1.

### 2.7 Parts bought elsewhere and hand-assembled (P4)

**The whole lean main board built by hand,** from bare boards and a stencil, with parts from LCSC (EST):

| Item | Cost |
|---|---|
| Bare main boards × 5, no PCBA rails | $45 |
| Stencil | $10 (no saved JLCPCB stencil price) |
| LCSC kit, 648 parts | **$230** (model) |
| LCSC shipping | $20 |
| Hot plate, solder paste and flux | $60 (Owner's purchase) |
| **Main board** | **≈ $365**, against $477 in P3 |

- **P4 total, with the MDDS30s:** **≈ $635 ($525–785)**.
- **What it costs us:**
  - About 648 parts and 1,760 SMD pads placed by hand.
  - That includes 0.5 mm-pitch VSSOP/MSOP, the SOT-583 buck and the ESP32's ground pad.
  - Two to three days of careful work.
  - A first-pass defect rate that has to be debugged on a safety board.
- **AliExpress:** fine for heatsinks, lugs, crimp tools and wire. **Not for the safety-chain ICs or the FETs** (fake-part risk).

### 2.8 Scope cut: what can be left off the first main board

Costs are from the Draft12c model, with everything else placed at JLCPCB. Each saving is for 2 assembled boards (parts, loading, joints).

| Block (sheet) | Parts per board | Types removed | Saving | Touches safety? | What we lose |
|---|---|---|---|---|---|
| Sprayer pump (10) | 14 | 7 | $26 | No (it's fed from SW_24V; leaving it off removes a load) | Spraying |
| Tracker supply and header (11) | 31 | 6 | $20 | No | The tracker |
| TFT header and backlight (19) | 12 | 1 | $4 | No | The local display |
| H7 module parts (15; the mode-A links stay) | 58 | 2 | $12 | No, in mode A. M_KBUF goes only to the module | Mode B / the H7 |
| Wheel-speed inputs (20): **kept in every plan** | 83 | 4 | (would be $47) | No | Kept: the Owner's Hall switches, and firmware rule 17 uses them |
| Brake switches and sense (9): **kept fitted** | 69 | 7 | (would be $32) | Not active in V1, which runs freewheel on the manual levers | Kept for the V1.5 brake test: the Owner said "don't add cost", not "remove". DNP-able for $32 if the Owner wants |
| Power-board-only inputs (16): U1603 ADC, U1604 DAC, U1605 bus switch, the ISENSE/TEMP/REGEN/REF dividers, the 4 VREF clamps | 50 | 3 | **$37** | Only in P3 or P2, where there's no power board. **Keep them for P1** | The per-wheel cap, current, regen and temperature readings (the Cytron drivers don't provide them anyway). Refitting later means hand-soldering TSSOP and VSSOP parts |
| **The five we leave off** (pump, tracker, TFT, H7, power-board-only) | 165 | 20 | **$101** | | |

**Must stay (safety, or needed to run):**

| Sheet | Block | Why |
|---|---|---|
| 1 | Pack input and protection | Needed to run |
| 2 | 3.3 V and the PERIPH switch | Needed to run |
| 3 | USB programming | Needed to flash firmware |
| 4 | ESP32 | Needed to run |
| 5 | TCA9534 on the safety bus | Reads ESTOP_SENSE and the mode bits |
| 6 | Watchdog | Safety |
| 7 | Safety chain | K1, Start logic, contactor, precharge, SW_24V, bus bleed |
| 8 | Charge inhibit | An interlock; only $4 to keep |
| 9 | Brakes | Kept fitted for the V1.5 test; not active in V1 (freewheel) |
| 12 | 3V3_MOTOR and the MDDS buffers | Needed in MDDS30 mode |
| 16 | TCA9535 0x21 (U1601) | Reads the brake sense, BUS_GOOD_FAST, DRIVE_EN and SHORT_TRIP |
| 16 | ADS7828 U1602 | Also reads the charge-inhibit sense |
| 17 | Driver enable, trip latch, BUS_GOOD | Safety |
| 18 | Drive ports | MDDS_TX leaves on pin 22 |
| 20 | Wheel-speed inputs | The Hall sensors; firmware rule 17 |

- **With MDDS30s, the trip latch gets no driver-fault signals,** because the MDDS30 has no fault outputs. It stays fitted and works as before for everything else.
- **TO CHECK before the BOM goes out:** the builder and the checker should confirm that each left-out block leaves no safety input floating. One example: with the ISENSE and TEMP dividers out, U1602's channels for them float. Firmware must ignore those channels.
- **This list is a costing proposal, not a checked design change.**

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

**Proven code (Firmware's input, via the lead):** today's firmware already drives two MDDS30s, and it ran on the robot on 2026-12-05. P3 needs no new motor firmware.
- **Still open:** whether the MDDS30's RX has its own pull-up, and what it does with RX held low (main README decision 9). Its manual doesn't say. Until that's known, firmware keeps PERIPH on while the bus is up.
- **Still open (MDDS60): is it a drop-in upgrade? TO VERIFY.**
  - We found no MDDS60 manual. RobotShop's page has no documents and says only "UART (serial) command", with the "smart features of MDDS10".
  - Cytron's site returned 403 for the MDDS30, so we didn't try it for the MDDS60.
  - A guessed manual path on Cytron's CDN returned 404.
  - A Farnell datasheet link from a search timed out.
  - So we can't confirm that the MDDS60 takes the MDDS30's Simplified (1 byte: bit 7 channel, bit 6 direction, bits 0–5 speed) or Packetized commands. Check it before choosing P2.

**Wiring, for both Cytron drivers:**
- each driver: an adapter cable from the drive port's Micro-Fit 2×12 (pin 22 and GND) to IN1/GND;
- a fused feed from MOTOR_BUS (after K1);
- DIP switches set to Serial Simplified or Serial Packetized.

### 2.10 Shipping

| Parcel | EST |
|---|---|
| JLCPCB, one design instead of two | $25 ($20–60). JLCPCB's shipping page returned 404 for the costing note |
| LCSC kit | $20 ($10–30). Forum reports put a small parcel to the US at $8–30 |
| RobotShop | $10 ($0–20). Its free-shipping threshold is unconfirmed |

## Part 3. Recommendation

**P3 if the Owner accepts less than A5's current: lean main board + 2 Cytron MDDS30s, about $750 (EST $620–925).**

| Step | Change | Running total |
|---|---|---|
| As reported (option B, JLCPCB only) | | $1,113.39 |
| Bought elsewhere, not in the $1,115 (EST) | +$175.00 | $1,288.39 |
| Hall wheel sensors and magnets (EST) | +$10.00 | $1,298.39 |
| Spare power board off (assemble 2, not 3), and one fewer heatsink set | −$112.91 | $1,185.48 |
| 2 MDDS30s instead of our 2 power boards: −$363.49 PCBA, −$85 heatsinks and hardware, +$158 drivers, +$10 shipping, +$20 fuses and lugs, −$10 lighter JLCPCB parcel | −$270.49 | $914.99 |
| Main board: leave out the five blocks (includes the +$6.9 Draft12c drift) | −$94.13 | $820.86 |
| Main board: hand-solder the through-hole parts and the types used once or twice: JLCPCB $341.8 + LCSC kit $115.5 + $20 shipping | −$70.59 | **$750.27** |

**The P3 main board at JLCPCB:**

| Line | Cost |
|---|---|
| 59 part types × $1.53 | $90.27 |
| Setup, stencil and fixtures | $50.19 |
| Other fees | $12.39 |
| Parts for 2 boards | $133.9 |
| Bare PCB (EST) | $55 |
| **Total** | **$341.8** |

**How the range was built:**
- main PCB $40–75;
- JLCPCB parts ±20 %;
- LCSC kit ±30 %;
- LCSC shipping $10–30;
- JLCPCB shipping $20–60;
- driver shipping $0–20;
- general bought-elsewhere items $35–75;
- Hall sensors and magnets $7–14.

**Risks the range doesn't cover:**
- pre-orders, if a part runs out at JLCPCB (about $10 per line);
- the MDDS30 backorder at RobotShop US;
- tax and duty.

**P2 if A5 must stand: about $950 ($825–1,130).** It's the same plan with MDDS60s, which meet A5. Whether it's a drop-in for the MDDS30 code is TO VERIFY.

**After that:** P1, at about $1,060 ($865–1,315), keeps every feature of our power boards. P4, at about $635, is cheaper than P3, but only if someone wants to hand-build a 648-part safety board.

**What would get to $300:** only removing the custom main board. That means an ESP32 dev board, the two MDDS30s ($158), a relay for the contactor and direct e-stop wiring. It drops the hardware watchdog, the trip latch and BUS_GOOD. **We don't recommend it.** The lean main board alone is about $477: about $342 at JLCPCB plus the $135 hand-solder kit.

## What we couldn't price, or didn't verify

| Item | Status |
|---|---|
| Bare PCB prices | Main $55, power $98: JLCPCB publishes none for these specs. The Owner's quote replaces them |
| Shipping | JLCPCB, LCSC and RobotShop prices weren't verifiable without a cart |
| Cytron's own store | The MDDS30 page returned **403**, and we didn't retry. Prices come from RobotShop, and the specs from the manual (Cytron's Shopify CDN) |
| MDDS30 stock | **On backorder** at RobotShop US on 2026-12-23. RobotShop UK showed 13 in stock (search result, £73.26) |
| MDDS60 | Serial-protocol compatibility: TO VERIFY |
| MDDS30 RX | Pull-up and held-low behaviour: not in the manual |
| LCSC kit, stencil, hot plate | EST, by model; no LCSC cart was used |
| Main-board lines not priced from a part page | 110 of Draft12c's 150 SMT types have no LCSC code or no match in the checked CSV. Their prices are analogues (EST) |
| The H7 module | Not priced; not needed |
| Tax and import duty | Not included |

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
| ZF | Wheel-sensor check (Review-2026-12-23, "Wheel sensor check"): ZF GS100502 5-off $30.69, Master Electronics. Now dropped |
| HALL | DRV5023AJQDBZRQ1, LCSC C2863758, about $0.40 each at 1 (web search of lcsc.com, 2026-12-23); DigiKey listing $0.49. Magnets EST |
| FW | Firmware's input, via the lead: today's firmware drives two MDDS30s, ran on the robot 2026-12-05 |
