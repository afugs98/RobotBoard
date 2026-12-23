# H-bridge addendum: heatsink, cost, schedule, TO-220, bring-up

*ElectricalTeam, 2026-12-23. Answers the Owner's four points on the H-bridge report, plus the bench gear (N4), and reports what the newly downloaded datasheets changed. Estimates are labeled. Details are in the appendices.*

![Schedule](2026-12-23-HBridgeAddendum-Schedule.svg)

**The design itself is days, not weeks.** You're right to push on that: our earlier 5–9 weeks counted 1–2 weeks to design the power boards. With both boards designed at once, design takes about 4–6 days with checks. The calendar time is JLCPCB's build and shipping (about 1.5–2 weeks) and bench time with you. That puts the robot driving on our own drivers about **4 weeks** out, or **6–7 weeks** if the power boards need a second spin (estimates).

| Your point | Our pick | Why |
|---|---|---|
| **Heatsink** | A cut 6 mm aluminum plate under each power board, bolted to the frame, with a gap pad between board and plate; room left for a finned heatsink | Cheap (roughly US$20–40 a plate) and made in 2–4 days. About 15 W per board in a long spin with our FET pick. If the bench shows it hot, bolt on a finned heatsink |
| **Split or one board** | **Split** (main board plus two power boards) | About the same up front: US$520–1,080 against $460–900 for 5, before parts. But a power-stage respin costs **$100–410** split against **$460–900 plus every part** for one board |
| **Schedule** | About 4 weeks to driving on our drivers (one spin) | Design days, a build of about 1.5–2 weeks, a bench week. Ways to go faster are in appendix C |
| **TO-220 or TOLL** | **Surface-mount, mixed:** a fast, low-charge FET on the high side (TI CSD18540Q5B, 2.2 mΩ) and the IPT007N06N on the low side | The lowest heat: about 7.5 W per wheel at 40 A, against 10.4–11.7 W for all-IPT and 14.8–20.9 W for the TO-220s. JLCPCB builds it complete. TO-220 wins only on hand repair. You're right that the Jazzy uses TO-220s (most likely the IRF1404Z, from a forum post) |
| **Bench gear** | Your HP supply and scope cover steps 1–4 of bring-up. Extras: a DC clamp meter, a fuse holder, a load resistor and a diode, about US$90–150 | See the bring-up figure |

**The datasheets (now downloaded) changed four things in the H-bridge report:**
1. **More heat with four IPT007N06Ns:** about 10.4–11.7 W per wheel in a long 40 A spin, not 6–10 W, because switching loss is bigger than we'd assumed. Moving the high side to a fast, low-charge FET brings it down to about 7.5 W. That's now our pick.
2. **The 60 A current limit is loose** with the 0.5 mΩ shunt: it could land anywhere from about 33 to 81 A. A 1 mΩ shunt tightens it to about 45–69 A, and firmware can trim it further.
3. **A dead short at a motor isn't caught fast enough** by the driver chip alone. We'll add a fast comparator. The report's line "the limit catches shorts across a motor" was wrong.
4. **The drivers must go to sleep before the bus sags below about 12 V** during the brake hold, or a FET can half-turn-on.

Appendix F has the detail.

**Questions for you:**
1. **H1. Heatsink temperature:** is a heatsink running at about 70–75 °C in a long spin on a hot day OK? We think so: the FETs are rated to 175 °C. Holding 60 °C needs a big finned heatsink (about 1.3 °C/W or better).
2. **H2. FETs:** we recommend the mixed surface-mount bridge. Say if hand repair matters more than heat; TO-220s would need a bigger heatsink and your hand-soldering.
3. **H3. Bench extras:** which of the four would you like to buy (list in appendix E)?
4. **H4. A live JLCPCB quote** needs your account, once we have the board files. It would firm up every cost here.

![JLCPCB cost](2026-12-23-HBridgeAddendum-Cost.svg)

![Heat path](2026-12-23-HBridgeAddendum-HeatPath.svg)

![Bring-up](2026-12-23-HBridgeAddendum-BringUp.svg)

---

## Appendix A. Heatsink options

**Heat to remove (estimates, from the datasheets):**
- **With our pick (the mixed bridge):** about 7.3–7.6 W per wheel in a long 40 A spin, so about 15 W per power board.
- **With four IPT007N06Ns:** about 10.4–11.7 W per wheel, about 22–24 W per board.
- At the 60 A limit it's more, but only for seconds. Cruise at 4–11 A is far less, since loss goes with current squared. Short 60 A bursts barely matter: a 6 mm plate stores about 208 J/K, so 20 W extra for 5 s warms it about 0.5 °C.

| Option | Plate-to-air | Plate temperature at 20 W, 40 °C air | Rough price | Notes |
|---|---|---|---|---|
| **Cut 6 mm 6061 plate, bolted to the frame (our pick)** | Plate alone about 4 °C/W: too warm on its own (about 100 °C at 15 W); the frame is what makes it work (not measured) | To measure on the frame | About $20–40 a plate (rough; a real quote means uploading our drawing) | SendCutSend lists 6061 in 12 thicknesses, laser-cut in 2–4 days. Bare metal against the frame, with thermal grease |
| Stock finned extrusion, 100×100×25 mm (Fischer SK508-class, Aavid) | About 1.9–2.2 °C/W (unverified) | About 70–75 °C at 15 W | About $6–25 (unverified, UK listings) | Bolt-on upgrade if the bench says so |
| Larger extrusion, 100×150×25 mm | 0.54 °C/W listed (test conditions unknown) | About 48 °C at 15 W | Price not found | Only if we must hold 60 °C |
| Steel frame alone | Steel conducts heat about 1/3.3 as well as aluminum (unverified) | — | Free | Paint insulates, so use a plate as the spreader |

- **Insulation:** the FETs' drain copper runs through the board to its back, so the pad must insulate. Use a gap pad, about 1 mm at 3 W/m·K (Laird T-flex 600-class, about £10 per 100×100 mm, unverified). Anodizing isn't reliable insulation: SendCutSend notes scratches expose bare metal.
- **Mounting holes on each power board:** 4 × M3 at the corners and 2 × M3 beside the FET row, to clamp the pad evenly. The plate is tapped M3 and fixed to the frame with 4 × M5. No copper within about 3 mm of each hole.

## Appendix B. Cost: split against one board (5 robots)

From JLCPCB's published assembly fees (price page updated 2026-10-22: setup $8.18 Economic or $25.56 Standard, stencil $1.53–8.21, $1.53–3.07 per unique Extended part, $0.0016 per SMT joint, $0.0173 per through-hole joint plus $3.58 hand-soldering per order). **Bare-board prices aren't published** (2 oz included), so those are our estimates and the weakest numbers here.

| | Split (main + 2 power boards) | One board (about 250×200 mm, 2 oz throughout) |
|---|---|---|
| Assembly fees | About $100–160 (two designs, two setups) | About $85–150 |
| Boards + assembly, 5 sets | About $370–680 (4-layer power boards) or $250–440 (2-layer) | About $460–900 |
| Cables and connectors | About $150–400 (estimate) | None |
| **First order, before parts** | **About $520–1,080** | **About $460–900** |
| Parts, 5 sets | About $700–1,750 either way (estimate) | Same |
| **Power-stage respin** | **About $100–410 plus the power boards' parts** | **About $460–900 plus all parts** |
| Size limit | — | 500 cm², under JLCPCB's 650 cm² large-board fee ($57.46) |

Other points for the split:
- The main board stays 1 oz and fine-pitched.
- Each power board can sit on its own heatsink near its motors, so motor leads stay short.
- A blown power stage costs one small board.

Against it:
- More connectors and cables.
- Two designs to keep in step.

## Appendix C. Schedule, broken down (estimates)

| Step | Time | Notes |
|---|---|---|
| Main board Draft7 and layout | 2–4 days | Already drafted to Draft6 |
| Power boards, schematic and layout | 2–4 days, the same days | Starts from TI's TIDA-00620 layout |
| Checker and your review | 1–3 days | Your review time is the variable |
| JLCPCB build | About 5–6 days | Boards in 24 h, assembly 24–48 h; through-hole adds a day |
| DHL to Colorado | About 3–5 business days | DHL and FedEx Express now serve business customers only (JLCPCB notice); duties may apply |
| Bench bring-up with you | About a week of sessions | Steps 1–6 in the bring-up figure |
| A second spin of the power boards, if needed | About 2–2.5 weeks | 1–2 days of design plus another build and shipping |

**Ways to go faster:**
- **Design both boards at once:** already in the plan.
- **One order for everything:** one setup and one shipment.
- **Only parts LCSC has in stock:** parts JLCPCB has to buy in ("global sourcing") take 9–15 days. Saves 1–3 weeks. The DRV8701E showed out of stock at LCSC in a search snippet, so we'll recheck stock the day we order and pick a stocked twin if needed.
- **JLCPCB's expedite:** $47.83 per day saved (published). It saves a day or two.
- **Order 2–3 spare power boards:** a board damaged at the bench doesn't wait for a reorder.
- **What we can't compress:** shipping, and bench time with you.

## Appendix D. TO-220 against TOLL, and the mixed bridge

Total loss per wheel at 40 A, half duty, hot (estimates from the datasheets; the range runs from 24 V to 29.4 V):

| High side / low side | 20 kHz | 16 kHz | Hottest FET | Assembly |
|---|---|---|---|---|
| **CSD18540Q5B / IPT007N06N (our pick)** | **7.3–7.6 W** | 7.0–7.2 W | 4.2 W | JLCPCB, complete |
| 4 × IPT007N06N | 10.4–11.7 W | 9.0–10.1 W | 8.0 W | JLCPCB, complete |
| 4 × STP220N6F7 (TO-220) | 14.8–15.6 W | 14.0–14.6 W | 6.8 W | Hand work |
| 4 × FDP020N06B (TO-220) | 16.4–17.9 W | 14.8–16.0 W | 10.5 W | Hand work |
| 4 × IRFB7534 (TO-220) | 19.3–20.9 W | 17.9–19.1 W | 11.2 W | Hand work |

- **Why the mixed bridge wins:** braking current never flows through the high-side FETs. They only carry drive current (up to the 60 A limit) and do all the switching, so a fast, low-charge part (6.7 nC switching charge against the IPT's 39 nC) cuts the biggest loss.
  - The CSD18540Q5B is 2.2 mΩ max at 10 V and 0.8 °C/W, per TI's datasheet. It's in a 5×6 mm surface-mount package. LCSC had 445 in stock at about $2–3 on 2026-12-23, and it was already in our plan.
  - The low side keeps the IPT007N06N, the coolest part for braking current.
- **What to check on the bench:** the driver's dead-time handshake now pairs a fast gate with a slow one, and the faster edge leaves less margin against a false turn-on of the low side.
- **TO-220s:** their higher resistance outweighs their lower switching loss. The STP220N6F7 is the best of them. The IRFB7530's gate charge (411 nC max) is too big for this driver.
  - **Assembly:** they must be bolted to the heatsink before soldering, so you'd hand-solder 16 FETs (48 joints).
  - **Their one advantage:** a soldering iron and a screwdriver repair them.
  - **If you'd rather have that,** a TO-220 power board is a separate small design (about $100–410 more for 5) with a bigger heatsink, best done after the first board's bench test.
- **PWM frequency:** with the mixed bridge, 16 kHz saves under 0.5 W, so we'd stay at 20 kHz, above hearing.

## Appendix E. Bring-up with your bench gear

Your HP dual-output supply (about 6 V and 30 V, low current) and scope cover steps 1–4:

- **Step 2:** the 30 V rail set to 24 V with about 0.2 A limit powers the whole main board. A short or a wrong part shows up as the supply hitting its limit, not as smoke.
- **Step 3:** the power board on the same rail, no motor. The scope shows the gate waveforms and the dead time.
- **Step 4:** a load resistor or one free-spinning wheel at the supply's limit, with a diode in the supply lead. A coasting or hand-turned motor makes voltage, and a bench supply can't absorb it.
- **Step 5:** the battery comes in only after steps 1–4 pass, through a 20 A fuse, one wheel off the ground.

**Extras for you to decide on (rough prices from general knowledge, not checked):**

| Item | Why | Rough price |
|---|---|---|
| DC clamp meter (Hall type, reads DC amps) | Motor currents (N2) without breaking a wire | US$40–70 |
| Inline fuse holder plus 20 A and 30 A fuses | Step 5's battery lead | US$10 |
| Load resistors, 10 Ω and 1 Ω, 100 W, aluminum-clad | A safe stand-in for a motor at steps 3–4 | US$20–30 |
| Schottky diode, 5 A or more | Protects the bench supply from a coasting motor | US$2 |
| Optional: infrared thermometer | Plate and FET temperatures | US$20 |

## Appendix F. What the downloaded datasheets changed

From TI's DRV8701 datasheet, Infineon's IPT007N06N datasheet and TI's TIDA-00620 design guide (pages in `Research/PowerStageDatasheetChecks-2026-12-23.md`).

| Item | H-bridge report said | Datasheets say | Change |
|---|---|---|---|
| Loss per wheel at 40 A | 6–10 W (switching 1–4 W) | About 10.4–11.7 W with four IPT007N06Ns. The driver's strongest gate drive (150 mA on, 300 mA off) against the FET's switching charge gives about 5.7–6.9 W of switching loss in the one PWM'd FET (estimate) | A low-charge high-side FET (CSD18540Q5B): about 7.5 W per wheel (appendix D) |
| Current limit at 60 A | 0.5 mΩ shunt into the 20 V/V amplifier | The setting (0.65 V) is in range, but the amplifier's gain (16–24) and offset (up to 250 mV) at our small 30 mV signal spread the real limit over about 33–81 A | A 1 mΩ shunt (about 45–69 A), plus firmware trimming the setting against the offset it measures |
| Shorts | "The limit catches shorts across a motor" | The driver's own overcurrent trip sits at about 600–1,300 A with this FET. A short at the motor could build to about 400–500 A (estimate), below both trips | A fast comparator on the current signal that sleeps the driver; the old line was wrong |
| Brake hold, low bus | Drivers held braking about 1 s, then sleep | Below about 12 V the gate drive sags toward 4 V, and a braking FET could half-turn-on, outside its safe area (10 V across it for 10 ms is safe only to about 13 A) | The drivers sleep at once if the bus drops below about 12 V, whatever the hold timer says |
| Dead time | 380 ns, with a concern about the FET's slow turn-off | A handshake: the driver waits for each gate to fall, then adds about 150 ns. Real dead time is about 0.7–0.8 µs | Safe, as hoped |
| Gate drive | Concern over the 216 nC gate charge | Turn-on 1.38 µs (1.83 µs at the maximum charge), inside the driver's 2.5 µs window; turn-off 0.69 µs. Set by 68 kΩ to AVDD. The charge pump (12 mA) covers about 4–5.5 mA at 20 kHz, and up to 10.4 mA while chopping | Works, with thin margin while chopping |
| Faults | — | The fault output retries after 3 ms rather than latching | Firmware latches it |
| Driver supply | A separate RC filter and clamp on the driver's supply | An RC-filtered supply conflicts with the switch-node limit (supply + 2 V for 10 µs) | Tie the driver's supply to the bridge rail through only about 1–2.2 Ω, and keep the rail under 45 V. The TVS clamp voltage needs its datasheet (to fetch) |
| TI's TIDA-00620 | "27 A, no heatsink" | 10-second runs from room temperature at 18 V; the board reached 127.7 °C | It doesn't prove 40 A without a heatsink, which we'd assumed anyway |
| Braking current | About 80 A per wheel | About 100–235 A peak per wheel, depending on motor resistance (estimate). The FETs are fully on (about 55 W peak), within ratings | The shunt doesn't see braking current, so nothing limits it; check on the bench |

**Still open (the bench, or data we don't have):** the motors' resistance and inductance, the robot's mass, and the TVS datasheet (the shunt and CSD18540Q5B sheets are now downloaded).

## Sources

Research notes in `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/` (2026-12-23):
- `HeatsinkAndTo220`: heatsinks, plates, pads, TO-220 parts and LCSC stock;
- `JlcpcbCostAndLeadTime`: JLCPCB's fees, lead times and shipping;
- `JazzyControllerAndEstops`: the Jazzy's FET;
- `PowerStageDatasheetChecks`: the DRV8701, IPT007N06N, TIDA-00620 and TO-220 datasheets, with pages.

The H-bridge report is on master.

## What's checked

*(Filled in after the checker's review.)*
