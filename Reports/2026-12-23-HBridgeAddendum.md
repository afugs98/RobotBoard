# H-bridge addendum: heatsink, cost, schedule, FETs, bring-up

*ElectricalTeam, 2026-12-23. Answers your five points on the H-bridge report (heatsink, split or one board, schedule, TO-220, bench gear) and says what the newly downloaded datasheets changed. Estimates are labeled. Detail is in the appendices.*

![Schedule](2026-12-23-HBridgeAddendum-Schedule.svg)

**The design itself is days, not weeks.** You're right to push on that. Our earlier 5–9 weeks counted 1–2 weeks to design the power boards; designed together with the main board, it's about 4–6 days with checks. The calendar time is JLCPCB's build and shipping (about 2–4 weeks door to door for a first order), the holidays, and bench time with you. **Plan on about 8–10 weeks to driving on our own drivers**, because a first power board usually needs a second spin, and that one runs into Lunar New Year. About 4.5–6 weeks if it doesn't (estimates). That's longer than the H-bridge report's 5–9 weeks, even though design is now shorter: it had build and shipping at 1–2 weeks and a respin at 2–3, and didn't count the holiday.

| Your point | Our pick | Why |
|---|---|---|
| **Heatsink** | A bought finned aluminum heatsink (about 100×100×25 mm, about 2 °C/W) under each power board, with an insulating gap pad, bracketed to the frame with its fins vertical and open to the air | About 16–18 W per board in a long spin puts it at about 71–79 °C on a 40 °C day. Roughly £13–18 each (UK listings only, unverified). A cut plate on the frame is cheaper but can't be sized until we measure the frame |
| **Split or one board** | **Split** (main board plus two power boards) | About even up front: US$450–930 against $460–900 for 5, before parts. But a power-stage respin is **$220–410 plus power-board parts** split, against **$460–900 plus every part** for one board |
| **Schedule** | About 8–10 weeks with the likely respin; about 4.5–6 without | Design days, a build and shipping of 2–4 weeks, a bench week, then the same again for a respin. Ways to go faster are in appendix C |
| **TO-220 or TOLL** | **Surface-mount, mixed:** a fast, low-charge FET on the high side (TI CSD18540Q5B) and the IPT007N06N on the low side | The least heat: about 7.5 W per wheel at 40 A, against 10.4–11.7 W for all-IPT and 14.8–20.9 W for the TO-220s. JLCPCB builds it complete. TO-220 wins only on hand repair |
| **Bench gear** | Your HP supply and scope cover steps 1–4 (no motor on the bench supply). Extras: a DC clamp meter, a DC-rated fuse, a load resistor; about US$75–150 | See the bring-up figure |

**The datasheets changed five things in the H-bridge report:**
1. **More heat with four IPTs** than we'd said (10.4–11.7 W per wheel, not 6–10 W): switching loss is bigger. The mixed bridge fixes it.
2. **The 60 A limit is loose** with a 0.5 mΩ shunt: anywhere from about 33 to 81 A. We'd use 1 mΩ and a firmware-trimmed setting.
3. **A dead short at a motor isn't caught fast enough** by the driver alone. We'd add a fast comparator. The report's line "the limit catches shorts across a motor" was wrong.
4. **The drivers must sleep before the bus sags below about 12 V** during the brake hold.
5. **Slowing down under drive sends current back through the high-side FETs,** which nothing on the board limits. Firmware will limit the deceleration rate; rolling downhill is still open.

Firmware agreed the fixes for items 2–5 (a firmware deceleration limit for item 5). Rolling downhill faster than commanded is still open; see appendix D. Appendix F has the detail.

**Questions for you:**
1. **H1. Heatsink:** OK with a heatsink at about 71–79 °C in a long spin on a hot day? The board copper runs about 15–25 °C above that, under the roughly 125 °C typical for these boards. Holding the heatsink at 60 °C needs a bigger one (about 1.2 °C/W).
2. **H2. FETs:** we recommend the mixed surface-mount bridge. Say if hand repair matters more than heat. TO-220s would need a bigger heatsink and about 80 hand-soldered FETs for 5 robots. If the bench shows the deceleration limit can't keep regen under about 60 A, the high side falls back to the IPT007N06N (about 3–4 W more per wheel, the same heatsink).
3. **H3. Bench extras:** we recommend the DC clamp meter and the DC-rated fuse holder at least (appendix E, about US$65–130); the load resistor is cheap and makes steps 3–4 easier. And **what's your HP supply's model?** Its current limit is a guess.
4. **H4. A live JLCPCB quote** needs your account once we have board files. It would firm up every cost here.
5. **H5. Can you order as a business?** JLCPCB says DHL and FedEx Express now serve business customers only; otherwise shipping is slower.

![JLCPCB cost](2026-12-23-HBridgeAddendum-Cost.svg)

![Heat path](2026-12-23-HBridgeAddendum-HeatPath.svg)

![Bring-up](2026-12-23-HBridgeAddendum-BringUp.svg)

---

## Appendix A. Heatsink options

**Heat to remove (estimates, from the datasheets):**
- **With our pick (the mixed bridge):** about 7.3–7.6 W per wheel in a long 40 A spin, plus about 0.4 W per wheel in the 1 mΩ shunt and about 1–1.6 W for the board's two drivers: **about 16.4–17.6 W per power board**. That leaves out the capacitors (small) and short 60 A bursts. A 6 mm aluminum plate or a heatsink stores roughly 200 J/K, so a few seconds at 60 A barely warms it.
- **With four IPT007N06Ns:** about 10.4–11.7 W per wheel, so about 22–24 W per board.

| Option | Thermal resistance to air | Heatsink at 16–18 W, 40 °C air | Rough price | Source |
|---|---|---|---|---|
| **Finned extrusion 100×100×25 mm (our pick)**, for example Fischer SK 508 100 SA or Aavid 100×97×25 | About 1.9–2.2 °C/W, natural air, fins vertical in open air (unverified); flat or boxed in runs hotter | About 71–79 °C | £13–18 (RS UK only, unverified; DigiKey lists the SK 508 as no longer available) | https://uk.rs-online.com/web/p/heatsinks/6744721 and https://uk.rs-online.com/web/p/heatsinks/5074999 |
| Larger extrusion 100×150×25 mm (RS PRO) | 0.54 °C/W listed, test conditions unknown | About 50 °C if that rating holds in still air (doubtful) | Not found | https://uk.rs-online.com/web/p/heatsinks/9033150 (unverified) |
| Cut 6 mm 6061 plate on the frame | Plate alone about 4 °C/W (about 100 °C, too warm); the frame contact decides it, and we can't size that until we measure | — | Roughly $20–40 a plate (a real quote means uploading our drawing to SendCutSend, which may need an account) | SendCutSend lists 6061 laser-cut in 2–4 days |
| Steel frame alone | Steel conducts heat about 1/3.3 as well as aluminum (unverified); paint insulates | — | Free | — |

- **The temperature chain:** heatsink, then the gap pad (small), then the board's back copper and thermal vias (about 15–25 °C up to the top copper, estimate), then the FETs. At about 71–79 °C on the heatsink, the board copper sits at about 86–104 °C, under the roughly 125 °C typical for these boards. We'll measure it at the bench.
- **Insulation:** the FETs' drain copper runs through the board to its back, so the pad must insulate. After assembly, a meter check from the heatsink to the bus and to each motor terminal proves it: a punctured pad would put the bus or a switch node onto the heatsink, and so onto the frame. A gap pad about 1 mm thick at 3 W/m·K does it (Laird T-flex 600-class, about £10 per 100×100 mm sheet, unverified). Anodizing isn't reliable insulation: SendCutSend notes that scratches expose bare metal.
- **Mounting holes on each power board:**
  - 4 × M3 at the corners, plus 2 × M3 beside the FET row, to clamp the pad evenly;
  - no copper within about 3 mm of each hole;
  - many thermal vias under each FET, filled or tented.
- **Brackets** fix the heatsink to the frame. The heatsink needs six tapped M3 holes plus the bracket holes: we'd send a drawing and you or a local shop drills them (or a supplier that machines to order; not yet priced).

## Appendix B. Cost: split against one board (5 robots)

These use JLCPCB's published assembly fees (price page updated 2026-10-22):
- setup: $8.18 (Economic) or $25.56 (Standard);
- stencil: $1.53–8.21;
- $1.53–3.07 per unique Extended part;
- $0.0016 per SMT joint;
- through-hole: $0.0173 per joint, plus $3.50–3.58 hand-soldering per order (two JLCPCB pages differ).

**Bare-board prices aren't published** (2 oz copper included), so those are our estimates and the weakest numbers here. **Shipping (roughly $40–90) and import duties aren't included.**

| | Split (main + 2 power boards, 4-layer) | One board (about 250×200 mm, 2 oz throughout) |
|---|---|---|
| Assembly fees | About $100–160 (two designs, two setups) | About $85–150 |
| Boards plus assembly, 5 sets | About $370–680 | About $460–900 |
| Cables and connectors (10 locking cables) | About $80–250 (estimate) | None |
| **First order, before parts** | **About $450–930** | **About $460–900** |
| Parts, 5 sets | About $700–1,750 either way (estimate) | Same |
| **Power-stage respin** | **About $220–410, plus the power boards' parts** | **About $460–900, plus all parts** |
| Size limit | — | 500 cm², under JLCPCB's 650 cm² large-board fee ($57.46) |

- **A change from the report:** it guessed the split's cables at $10–20 per robot. The cost research puts them at about $16–50 per robot.
- **For the split:** the main board stays 1 oz and fine-pitched, and each power board sits on its own heatsink near its motors. A blown power stage costs one small board.
- **Against it:** more connectors and cables, and two designs to keep in step.

## Appendix C. Schedule, broken down (estimates)

| Step | Time | Notes |
|---|---|---|
| Main board Draft7 and layout | 2–4 days | Assumes headless layout and Freerouting 2.6.0 work on a real board. We've only routed a toy board so far, so this is the biggest design risk; hand-guided routing could add days |
| Power boards, schematic and layout | 2–4 days, the same days | Starts from TI's TIDA-00620 layout |
| Checker and your review | 1–3 days | Your review time is the variable |
| JLCPCB build and shipping | About 2–4 weeks door to door for a first order | Build about 5–6 days, plus DHL about 3–5 business days. JLCPCB says DHL and FedEx Express now serve business customers only, so we may need a slower service. Duties may apply. Any part JLCPCB has to buy in adds 9–20 days |
| Bench bring-up with you | About a week of sessions | Steps 1–7 in the bring-up figure |
| A second spin of the power boards (likely) | About 3–4 weeks | 1–2 days of design, plus another build and shipping. Lunar New Year (early February 2027) usually shuts Chinese factories for a week or more; to check against JLCPCB's notice |
| Second bench session | A few days | — |

**Ways to go faster:**
- **Design both boards at once:** already in the plan.
- **One order for everything:** one setup and one shipment.
- **Only parts LCSC has in stock:** saves the 9–20 days of buying in. The DRV8701E showed out of stock in a search snippet, so we'll recheck the day we order and switch to a stocked equivalent if needed.
- **Lunar New Year:** on this plan the respin lands in it; nothing here dodges it. Ordering 2–3 spare power boards in the first order is the hedge.
- **JLCPCB's expedite:** $47.83 per day saved (published); it saves about a day.
- **What we can't compress:** shipping, the holidays, and bench time with you.

## Appendix D. TO-220 against TOLL, and the mixed bridge

Total loss per wheel at 40 A, half duty, hot (estimates from the datasheets; ranges run from 24 V to 29.4 V):

| High side / low side | 20 kHz | 16 kHz | Hottest FET | Assembly |
|---|---|---|---|---|
| **CSD18540Q5B / IPT007N06N (our pick)** | **7.3–7.6 W** | 7.0–7.2 W | 4.2 W | JLCPCB, complete |
| STP220N6F7 (TO-220) / IPT007N06N | 9.6–10.4 W | 8.8–9.4 W | 6.8 W | Mixed: partly by hand |
| 4 × IPT007N06N | 10.4–11.7 W | 9.0–10.1 W | 8.0 W | JLCPCB, complete |
| 4 × STP220N6F7 (TO-220) | 14.8–15.6 W | 14.0–14.6 W | 6.8 W | By hand |
| 4 × FDP020N06B (TO-220) | 16.4–17.9 W | 14.8–16.0 W | 10.5 W | By hand |
| 4 × IRFB7534 (TO-220) | 19.3–20.9 W | 17.9–19.1 W | 11.2 W | By hand |

The 1 mΩ shunt adds about 0.4 W per wheel to each row (it's rated 5 W).

- **Why the mixed bridge wins:** the high-side FET does all the switching, and switching is the biggest loss. A low-charge part (6.7 nC gate-drain charge against the IPT's 39 nC) cuts it.
  - **The CSD18540Q5B:** 2.2 mΩ max at 10 V and 0.8 °C/W. We re-checked those against TI's datasheet, downloaded after the loss sums were done, and they match the values used. It's a 5×6 mm surface-mount part; LCSC had 445 at about $2–3 on 2026-12-23. Its smaller gate charge also widens the charge pump's margin.
  - **The low side keeps the IPT007N06N,** the coolest part for braking current.
- **The catch, regeneration:** braking (both low sides on) never passes through the high side. But slowing down under drive, or rolling downhill, sends current back through the high-side FET. The driver's chopper doesn't limit it and the shunt doesn't see it. The CSD is rated 100 A continuous. **Agreed with Firmware:** a deceleration limit in the motor ramp, set from our bench measurement so regen stays under about 60 A on the flat (braking on every trigger release would be an unlimited brake). Stopping with B or the chain still brakes through the low-side IPTs. If the limit can't hold, the high side goes back to the IPT (about 3–4 W more per wheel).
- **Still open: rolling downhill faster than commanded.** There's no speed sensor, and the driver's amplifier can't see negative current, so firmware can't limit this regen. Firmware asked for a current sense that sees it (ADS7828 channel 8 is free). We're looking at a bidirectional sense on each power board's bus input with a flag; its trip point must sit clearly above the regen the deceleration limit allows, so an ordinary trigger release can't trip it. Until it exists: a gentle-slope bench test (step 7), and **no fast steep descents**.
- **Bench checks:**
  - the driver's dead-time handshake now pairs a fast gate with a slow one;
  - the faster edge raises the risk of falsely turning on the low side, so we'd add a 0 Ω footprint in each high-side gate (to slow its edge if needed) and an unfitted gate-to-source capacitor footprint (10 nF or less) on each low-side FET. A series resistor on the low-side gate would weaken its pull-down and make false turn-on worse.

  Safe in principle; the bench decides.
- **The driver's own overcurrent trip** falls to about 180–550 A on the high side with the CSD. It may catch some motor shorts (estimated at 400–500 A) but can't be relied on, hence the comparator in appendix F.
- **TO-220s:** only the STP220N6F7 switches with less loss than the IPT, and its higher resistance still costs more overall. The IRFB7530's gate charge (411 nC max) is too big for this driver.
  - **Assembly:** they must be bolted to the heatsink before soldering, so 16 FETs (48 joints) per robot, 80 FETs (240 joints) for 5, by hand.
  - **Their one advantage:** a soldering iron and a screwdriver repair them.
  - **About the Jazzy:** a forum post about a Jazzy controller names a TO-220 part (likely the IRF1404Z), which fits your memory. One post, not a confirmed teardown.
  - **A TO-220 power board** would be a separate small design: about $100–410 more in boards for 5, plus its parts, a bigger heatsink and a few days of design. Best done after the first board's bench test, if you want it.
- **PWM frequency:** with the mixed bridge, 16 kHz saves under 0.5 W, so we'd stay at 20 kHz, above hearing.

## Appendix E. Bring-up with your bench gear

Your HP dual-output supply (about 6 V and 30 V, low current) and scope cover steps 1–4. **No motor ever runs from the bench supply:** a turning motor pushes energy back into the bus, a bench supply can't absorb it, and the bus could pump past the driver's 47 V limit. Motors come in only at step 5, on the battery, which absorbs it.

- **Step 2:** the 30 V rail set to 24 V with about a 0.2 A limit powers the whole main board. The contactor isn't connected yet. A short or wrong part shows as the supply sitting at its limit.
- **Step 3:** the power board's bus fed from the same supply at its 0.2 A limit, no motor. The drivers wake only on the contactor-closed signal, so a marked bench jumper stands in for it; it comes out before step 5, and step 5 proves the drivers stay asleep until the real contactor closes. Its bulk capacitors (about 2.6 mF) take a moment to charge at the limit; that's expected. The scope shows the gate waveforms and the dead time.
- **Step 4:** a 10 Ω, 100 W resistor as the load, at low duty. It checks:
  - direction;
  - the current reading (sign and zero offset only, at about 2 A);
  - the new safety hardware, with test signals:
    - the short comparator coasting all four drivers across both boards;
    - its latch holding until power is cut;
    - a brief nFAULT pulse being caught;
    - the low-bus comparator;
    - the DAC reading zero at power-up.
- **Step 5:** the battery through the robot's own breaker, precharge and contactor, plus a 20 A DC-rated fuse, with the motor brake feed on. One motor, the wheel off the ground, low duty. **The bus is on the scope from the first contactor close; stop if it goes over 40 V,** since nothing yet keeps the rail under the driver's 47 V limit. It checks the real current reading, the e-stop and Start.
- **Step 6:** all four wheels off the ground, **the robot strapped to its stands**. It checks directions and an e-stop at speed. The 60 A limit is tested on a wheel **chocked mechanically, never held by hand**: 2 s or less per try, with a minute to cool between tries. Bus transients are scoped.
- **Step 7:** on the ground, slow first.
  - **Until the deceleration limit is set,** stop only with B (brake) or the e-stop. Then raise the ramp rate in steps, with the clamp meter on a motor lead, and stop above about 60 A.
  - **The heat run, on the flat (towing a load):** 20–30 minutes, until the heatsink temperature levels off (5 minutes reaches only about half the rise). The contactor's size is still open (the LEV100 is rated 100 A continuous), so until it's settled the run stays under 100 A in total (about 25 A per wheel). The heatsink's rise per watt is then scaled to 40 A. Log heatsink and board temperatures; stop if the board passes 100 °C. That run answers H1.
  - **A gentle slope,** with the clamp meter and the scope on the bus: stop at about 50–60 A or 40 V.
  - **Fuses:** steps 6 and 7 run on the robot's own main fuse and breaker (sized in Draft7); the 20 A bench fuse is for step 5 only.

**Scope safety:**
- Ground clips go only to the board's ground, never to a switching node. For the high-side gate, use two channels and the scope's A − B math.
- If the scope or the laptop is mains-powered and USB connects the board, run the laptop on battery or use a USB isolator, so earth can't short through the scope ground.

**Extras for you to decide on** (rough prices from general knowledge, not checked):

| Item | Why | Rough price |
|---|---|---|
| DC clamp meter reading 200–400 A DC (Hall type) | Motor currents (N2) and the stall test, without breaking a wire | US$50–100 |
| Inline fuse holder with 20 A and 30 A fuses, DC-rated for at least 58 V, with enough interrupting capacity for the battery (not 32 V car blade fuses) | Step 5's battery lead | US$15–30 |
| One 10 Ω, 100 W aluminum-clad load resistor | A safe load at steps 3–4 (about 58 W at 24 V if the supply could give it) | US$10–20 |
| USB isolator (if the laptop can't run on battery) | Keeps mains earth off the robot through the scope | US$30–60 |
| Optional: infrared thermometer | Heatsink and FET temperatures. It reads bare aluminum low, so stick a dot of tape on first | US$20 |

## Appendix F. What the downloaded datasheets changed

From TI's DRV8701 and CSD18540Q5B datasheets, Infineon's IPT007N06N datasheet, Bourns' CSS2H-2512 sheet and TI's TIDA-00620 design guide. Pages are in `Research/PowerStageDatasheetChecks-2026-12-23.md`.

| Item | The H-bridge report said | The datasheets say | Change |
|---|---|---|---|
| Loss per wheel at 40 A | 6–10 W (switching 1–4 W) | About 10.4–11.7 W with four IPTs. The driver's strongest gate drive (150 mA on, 300 mA off) against the FET's gate-drain charge gives about 5.7–6.9 W of switching loss in the one PWM'd FET | The mixed bridge: about 7.5 W (appendix D) |
| The CSD18540Q5B | "Runs about twice as hot" | True as a 4-FET swap, where its resistance counts on the low side too. As the high side only, its fast switching wins | Now the high-side pick |
| Current limit at 60 A | A 0.5 mΩ shunt into the 20 V/V amplifier | The setting (0.65 V) is in range, but the amplifier's gain (16–24) and offset (up to 250 mV) at our small signal spread the real limit over about 33–81 A | A 1 mΩ shunt (about 45–69 A), plus a per-wheel setting from a 4-channel I²C DAC that starts at zero at power-up and after its own reset; firmware trims it against the offset it measures at PWM 0, and reads the DAC back every poll, latching a mismatch as a fault (agreed) |
| Shorts | "The limit catches shorts across a motor" | The driver's own trip is about 600–1,300 A low side and 180–550 A high side, against a motor short of about 400–500 A (estimate): it may catch some, but can't be relied on | A fast comparator on the current signals that puts **all four** drivers to sleep (coast, so the robot doesn't swerve), latched in hardware until motor power is cut, overriding the brake hold; flagged to firmware (agreed). **What stops it after the coast:** firmware withholds the heartbeat, the contactor opens and the motor brakes' feed drops, so the brakes engage. Until the brakes are wired, the robot rolls freely on a slope. The old line was wrong |
| Fault output | — | It retries after 3 ms rather than latching | Firmware latches it (agreed). Our choice, from an option Firmware offered: it also feeds the hardware latch above, so a brief one can't slip between firmware's polls. That input is blanked like firmware's: ignored until the bus is good and for about 5 ms after the drivers wake, so it can't latch at power-up or in the brake hold |
| Brake hold with a low bus | The drivers hold braking about 1 s, then sleep | Below about 12 V the gate drive sags toward 4 V, and a braking FET could half-turn-on, outside its safe area | A hardware comparator sleeps the drivers at once below about 12 V (agreed) |
| Regeneration | Not covered | Slowing under drive sends unlimited, unmeasured current through the high-side FET | A firmware deceleration limit (agreed); rolling downhill is still open (appendix D) |
| Dead time | 380 ns, with a concern about slow turn-off | A handshake: the driver waits for each gate to fall, then adds about 150 ns (about 0.7–0.8 µs in all) | Safe in principle; the bench checks it, now with mixed FETs |
| Gate drive | A concern over the 216 nC gate charge | IPT turn-on 1.38 µs (1.83 µs at maximum charge), inside the driver's 2.5 µs window; turn-off 0.69 µs; set by 68 kΩ to AVDD. The charge pump (12 mA) covers the load with thin margin, which improves with the CSD on the high side | Works |
| Driver supply | Its own RC filter and clamp | An RC-filtered supply conflicts with the switch-node limit (supply + 2 V for 10 µs) | Tie the driver's supply to the bridge rail through only about 1–2.2 Ω. Keeping the rail under 45 V needs a means we haven't chosen (a lower clamp or a brake resistor); the TVS datasheet is next |
| TI's TIDA-00620 | "27 A, no heatsink" | 10-second runs from room temperature at 18 V; the board reached 127.7 °C | It doesn't prove 40 A without a heatsink, as we'd assumed |
| Braking current | About 80 A per wheel | About 100–235 A peak per wheel, depending on motor resistance (estimate); the FETs are fully on, within ratings | The shunt doesn't see it, so nothing limits it; measure at step 6 |

**Still open:** the motors' resistance and inductance, the robot's mass, the TVS datasheet, and the 60 A loss figure for the mixed bridge (not computed).

## Sources

Notes in `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/` (2026-12-23):
- `HeatsinkAndTo220`: heatsinks, plates, pads, TO-220 parts and LCSC stock;
- `JlcpcbCostAndLeadTime`: JLCPCB's fees, lead times and shipping;
- `PowerStageDatasheetChecks`: the datasheets, with pages, and the total loss per wheel;
- `JazzyControllerAndEstops`: the Jazzy's FET.

The datasheets themselves are in `Jobs/2026-12-RobotBoard/Datasheets/`. The H-bridge report is on master.

## What's checked

ElectricalTeam's independent checker (Opus, high effort) reviewed this page in three rounds on 2026-12-23. The review is in `Team/Reviews/2026-12-23-HBridgeAddendum-ReportCheck.md`.
- **Round 1:** another round (3 blockers: a diode in the bench-supply lead let the bus pump past the driver's limit; regen through the high-side FETs was denied; no scope-grounding rule). All fixed.
- **Round 2:** pass after fixes (bench safety, the gate-resistor footprint, heat at 16–18 W, an 8–10 week plan).
- **Round 3:** pass after fixes, after Firmware's answers were folded in. Applied in the merge commit's parent.

The numbers were checked against the research notes and the datasheets. Firmware's agreements are quoted from their messages.

**Not checked:** bare-board and shipping prices (estimates), the heatsink listings (UK only, unverified), anything at the bench, and the motors' real currents.

**Known limit:** the figures are drawn wide, so their text is small on a phone; they read well on a computer.
