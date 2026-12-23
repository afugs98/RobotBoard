# Check: H-bridge addendum (heatsink, cost, schedule, TO-220, bring-up)

*Independent checker (Opus, high effort), ElectricalTeam, 2026-12-23. Reviewed `Reports/2026-12-23-HBridgeAddendum.md` and its four SVGs (Schedule, Cost, HeatPath, BringUp) at 02304ee on branch HBridgeAddendum. I read them with `git show` only: no checkout, no repo edits. Checked against the parent report (`master:Reports/2026-12-23-HBridgeOptions.md`), the research notes HeatsinkAndTo220, JlcpcbCostAndLeadTime, PowerStageDatasheetChecks (§6 included) and JazzyControllerAndEstops, and the datasheets TI-CSD18540Q5B, TI-DRV8701, Infineon-IPT007N06N and Bourns-CSS2H-2512. Nothing fetched or downloaded. "My calc" means my own arithmetic, and it is an estimate. Line numbers are from the report at 02304ee.*

## Round 1

**Verdict: another round. 3 blockers, 11 should-fixes, 12 nits.** Most numbers match the sources: losses, fees, the current-limit spread, the short-circuit gap, TIDA-00620, and the CSD18540Q5B's 2.2 mΩ and 0.8 °C/W. The figures match the text, with the exceptions listed below. The problems are in the bring-up plan, which has two real hazards, and in the mixed bridge's main argument, which isn't true during regeneration. The headline schedule also leads with the less likely case.

### Blockers

**B1. The diode in the supply lead protects the supply, but it lets the bus pump up past the driver's 47 V rating.** (Line 127, step 4; the "Schottky diode" row on line 137; the BringUp caption.)
- Text: "a load resistor or one free-spinning wheel at the supply's limit, with a diode in the supply lead. A coasting or hand-turned motor makes voltage, and a bench supply can't absorb it." Also: "Protects the bench supply from a coasting motor."
- What's wrong: the DRV8701E in PH/EN mode drives in two quadrants. EN low turns both low-side FETs on, so whenever firmware cuts the duty below the motor's back-EMF (a ramp-down, a speed step or a direction change), current reverses and flows back to the bus through the high-side FET. With the diode blocking the supply, that energy has nowhere to go but the bus capacitors. One power board has about 2.6 mF (six 220 µF per wheel, parent §3), so only about ½ × 2.6 mF × (45² − 24²) ≈ 1.9 J lifts the bus from 24 V to 45 V (my calc). A free-spinning gearmotor and wheel likely stores several to tens of joules (my estimate; the motors' inertia is unknown). The DRV8701's VM is 47 V absolute maximum (PowerStageDatasheetChecks §1.6), and the parent's SMDJ33A clamps at about 53 V, above that (§1.10). Appendix F's own fix says "keep the rail under 45 V", but nothing on the bench does that.
- Fix: in Appendix E and the figure, say that during steps 3–4:
  - firmware caps the duty low, say 25 % or less, so the wheel stores little energy;
  - it stops only by braking (EN low) or by sleep, never by ramping the duty down or reversing while the wheel turns;
  - the scope watches the bus with a trigger at about 35 V;
  - a clamp sits across the bus below 45 V, after the diode. For example, a zener-driven MOSFET that switches in the 10 Ω resistor, or a TVS whose clamping voltage is under 45 V. Price it in the extras.
  Test ramps and reversal only from step 5, on the battery, which takes the energy back. Keep the diode, but don't call it the protection for a coasting motor.

**B2. "Braking current never flows through the high-side FETs" is true only for a full brake, and the mixed-bridge choice rests on it.** (Line 111; Appendix A's "high side only carries drive current".)
- Text: "braking current never flows through the high-side FETs. They only carry drive current (up to the 60 A limit) and do all the switching".
- What's wrong: as in B1, any duty below the back-EMF regenerates through the high-side FET's channel during each on-time. That covers a speed ramp-down, the 0.3 s B-button ramp in question N5, and rolling downhill under drive. The shunt sees that current as negative, so the chopper doesn't limit it. The amplifier's output also bottoms out a few amps negative: VOFF is 50 mV typical, and 50 mV ÷ 20 ÷ 0.5 mΩ ≈ 5 A (my calc). So firmware can't measure it either. A fast ramp can push brake-level current through the high side, estimated at 100–235 A per wheel in Appendix F. The CSD18540Q5B is rated 100 A continuous, package limited, and 400 A pulsed only for pulses of 100 µs or less at 1 % duty (datasheet p1). PWM on-times over a 0.3 s ramp aren't 1 % duty. The IPT never had this problem.
- Fix: reword it to "a full brake (both low-side FETs on) doesn't pass through the high side. Regeneration during a speed ramp does, and nothing limits it." Then add a design rule, to agree with Firmware's lead: a deceleration limit that keeps regen current under about 60 A (the motors' resistance sets this; a bench item), or decelerate by braking (EN low) rather than ramping the duty. Add a bench check of high-side current during a ramp-down, measured with the clamp meter on a motor lead. If the rule can't be met, the IPT on the high side comes back into play. Say so in H2.

**B3. The plan has you scope gate waveforms and dead time, with no rule about where the scope's ground clip goes.** (Lines 15, 123 and 126, step 3; BringUp step 3, "gate waveforms and dead time on the scope".)
- What's wrong: the high-side gate and the switch node float at bus voltage. A bench scope's ground clip is tied to mains earth. If the board's ground is earthed too, the clip on SHx or a high-side source shorts the switch node to ground through the probe lead. The board's ground is earthed whenever USB goes to a mains-powered computer, which steps 1–2 imply. On the bench supply that burns the clip lead or a trace. On the battery (steps 5–6) it can do far worse.
- Fix: add one short rule to Appendix E and the figure: "Scope ground clips go only to the power board's ground. Measure a high-side gate as two channels (gate and switch node) with A − B math, never by clipping ground to the switch node. Run the laptop on battery, or use a USB isolator." If the Owner's scope has only two channels, say that dead time is judged from GL and SH. Add a USB isolator to the extras as optional (rough price, labeled).

### Should-fix

**S1. The headline schedule leads with the less likely case.** (Line 7; Schedule figure; Appendix C.)
- Text: "That puts the robot driving on our own drivers about **4 weeks** out, or **6–7 weeks** if the power boards need a second spin".
- What's wrong: the parent (§8) says "A first power stage most likely needs a second spin". The ask was for expected respins. Neither the report nor the figure says what we expect. The figure's "with one respin: about 6–7 weeks" marker also sits at the end of the respin's build and shipping, with no second bench session after it (the bar ends at 6.1 weeks by the figure's own scale).
- Fix: "About 4 weeks if the first power boards work; we expect one respin, so plan on about 6–7 weeks." Add a short bench bar after the respin in the figure.

**S2. "Days" for the design is plausible but rests on assumptions the report doesn't state, and the main board's layout has been folded in at no added time.** (Line 7; Appendix C lines 83–84.)
- Text: "Main board Draft7 and layout | 2–4 days | Already drafted to Draft6".
- What's wrong: the parent gave 2–4 days for the Draft7 *changes* alone. Now the same 2–4 days covers Draft7 plus a 4-layer layout. Draft7 also takes on the H7 option from the architecture page. The parent (§8) said "Laying out the power copper headless, by script, is new for us, and the signal autorouter waits on question 9". That caveat is gone. "Starts from TI's TIDA-00620 layout" means copying from a PDF of a 2-layer, single-bridge board (TIDRI73), not importing a file.
- Fix: keep "days", but state what it assumes: the Owner answers Q9 (autorouter), the headless power layout works the first time, and checker rounds come back fast. Show a range, say 4–8 working days, and say the tools are the main risk. Reword the TIDA note to "copies its placement and sense routing".

**S3. Build plus shipping is optimistic against the source, and the DHL leg may not be available to the Owner.** (Line 7, "about 1.5–2 weeks"; Appendix C lines 86–87; Schedule bar.)
- What's wrong:
  - The cost note's own estimate for a first order is "about 2–4 weeks door to door", with global sourcing (9–15 days, or 9–20 business days on another page), "Pending" holds, and 2 oz/4-layer days that aren't published.
  - The note says DHL Express and FedEx Express are restricted to corporate customers; UPS needs duties prepaid. If the Owner orders as a person, the 3–5 day DHL leg may not apply (EMS is 7–15 business days).
  - The DRV8701E is the critical part and showed out of stock (line 94).
  - A respin ordered in late January runs into Lunar New Year (the note flags mid-February).
- Fix: on page 1, write "about 1.5–2 weeks if every part is in stock and DHL is available; 2–4 weeks otherwise". In Appendix C, ask whether the Owner can ship as a business, and add the Lunar New Year line.

**S4. The heatsink pick isn't quantified, H1 asks about a different heatsink, and the junction chain is missing.** (Line 11; line 26, H1; Appendix A lines 46–54; HeatPath.)
- What's wrong:
  - The pick is "a cut 6 mm aluminum plate ... bolted to the frame". Appendix A says the plate alone runs about 100 °C at 15 W, and that "the frame is what makes it work (not measured)". The research note says not to rely on the frame without a test, and says paint, tube walls and a possible tie to battery negative all count against it. Page 1 says none of that.
  - H1's "about 70–75 °C" is the finned 100×100×25 mm extrusion, not the pick.
  - H1's "the FETs are rated to 175 °C" skips the steps in between. The pick's hottest FET is the CSD18540Q5B at 4.2 W in a 5×6 mm package, a smaller footprint than the TOLL that the research note's pad math used (1.9 W per FET, about 10 °C). My rough calc: a 1 mm, 3 W/m·K pad under about 1–2 cm² of spread copper is about 1.7–3.3 °C/W, plus about 1–2 °C/W for the vias, plus 0.8 °C/W junction to case. That's about 15–25 °C above the plate at 4.2 W. On a 100 °C plate that puts the board copper near 115–125 °C. TIDA-00620 stopped at 127.7 °C as "above the 125 °C operating limit". The hybrid capacitors and the DRV8701 (thermal shutdown at 150 °C, plus its own 20–28 °C rise) share that board.
  - The ask was for a cut plate with sizes. No plate size is given (the note uses 110×130 mm), and there are no links, although the ask said "with links and prices" and the note has them.
  - The column header says "at 20 W", but every value in it is at 15 W.
  - The 0.54 °C/W listing is almost certainly not natural convection. The note says twice the finned area of a 2 °C/W part gives about 1 °C/W. So "About 48 °C" is too firm.
- Fix:
  - Make the baseline "plate plus the stock finned extrusion" (about 70–75 °C at 15 W, still air), with the frame as a bonus. Or say on page 1 that the pick's temperature is unknown until a bench test.
  - Rewrite H1 around board temperature: plate, plus about 15–25 °C to the hottest FET's copper, against the 125 °C board limit.
  - Give the plate size (for example 110×130 × .250"/6.35 mm 6061-T6, SendCutSend's nearest stock) and the hole pattern.
  - Add the links in Appendix A.
  - Fix the header to "at 15 W", and mark the 48 °C as "if the listing is for still air (doubtful)".

**S5. The mixed bridge's datasheet check isn't finished, and "Safe, as hoped" is too firm.** (Lines 111–114; Appendix F, the "Dead time" row.)
- What's wrong:
  - The §6 loss figures for (e2) were computed before the CSD datasheet arrived, using an assumed Qgs2 of about 5 nC and a ×1.5 hot factor. The datasheet (p3, p6) gives Qgs 8.8 nC and Qg(th) 6.3 nC, so Qgs2 is about 2.5 nC. Its curve gives about ×1.3 at 100 °C. So the 7.3–7.6 W is conservative, which is good, but the report doesn't say it was re-checked. It implies so: "the shunt and CSD18540Q5B sheets are now downloaded".
  - False turn-on: §6 estimates about 0.3 A coupled into the IPT's gate at about 0.7 V/ns. The protection isn't the 690 mA pull-down alone. The IPT's internal gate resistance (up to 2.7 Ω, IPT p4) puts about 0.8 V on the die's gate (my calc), against a hot Vth of 1.2–2 V (IPT Diagram 10). Fast turn-off at 300 mA into a 6.7 nC Qgd is quicker again.
  - The dead-time row says "Safe, as hoped". The source says the handshake's "off" threshold isn't in the datasheet, and that it is a bench item when hot.
  - With the CSD on the high side, the high-side VDS trip is now about 0.8 V ÷ (2.2 mΩ × 1.5–2) up to 1 V ÷ 1.8 mΩ, which is about 180–550 A (my calc). That's not the "600–1,300 A" quoted for "this FET".
- Fix: say that the (e2) figures are now checked against TI's sheet and are conservative. Add footprints for a series gate resistor on each high-side gate (fitted as 0 Ω) and a gate-source capacitor on each low-side gate (not fitted), so the edge can be slowed at the bench without a respin. Change "Safe, as hoped" to "Safe in principle; the bench checks the handshake threshold hot". Give the high-side trip range for the CSD.

**S6. The cost comparison mixes its bases and leaves out shipping.** (Lines 12, 63–67; Cost figure.)
- What's wrong:
  - The split's first order, $520–1,080, uses 4-layer power boards ($370–680). The split's respin, "$100–410", runs from 2-layer to 4-layer. On a 4-layer basis the respin is $220–410 (source §3).
  - "First order, before parts" also leaves out shipping (DHL $40–90, an estimate) and US duties (a 10 % provisional tariff, per the note). The figure says "parts not included" only.
  - The note itself has two cable figures: $150–400 in its summary, and $80–250 plus crimp tooling in §2. The report uses the first without saying so.
- Fix: pick one power-board build (say which, and why; TIDA-00620 is 2-layer 2 oz) and use it for both rows. Label the rows "before parts, shipping and duties", with a shipping line. Cite the $150–400 as including the board-side connectors, or reconcile it with the note.

**S7. New firmware work is written as settled.** (Appendix F: "Firmware latches it"; "plus firmware trimming the setting against the offset it measures"; line 19, "firmware can trim it further"; the fast comparator that "sleeps the driver".)
- What's wrong: none of these is in Firmware's agreed list (parent §7). Latching nFAULT, trimming VREF from a DAC, and a comparator that sleeps the driver are new jobs. The comparator also interacts with the brake-then-coast hold that was agreed with Firmware: does a comparator trip brake first, or sleep at once?
- Fix: "Proposed; to agree with Firmware's lead" on each, and one line on how the comparator trip fits the brake-hold logic.

**S8. The bring-up sequence skips steps that the report's own changes need.** (Appendix E; BringUp steps 5–6.)
- Step 6 jumps from one motor off the ground to "All four motors on the ground". The parent's bench list has "each wheel's direction, wheels off the ground", and a reversed motor makes a side fight itself. Add a step: all four wheels off the ground, direction and same-side pairing per wheel, and an e-stop at speed (brake-then-coast, with the bus sag during the hold on the scope).
- The new fast comparator isn't tested anywhere. The source's bench item 4 is a controlled short at the motor terminals, at low voltage, on the current-limited supply. Test the comparator, by an injected SO signal or a low-voltage short, before the battery.
- "The 60 A limit on a held wheel": say how the wheel is held. It must be chocked against a fixed block, never by a hand or a foot, for 2 s or less per try, with time to cool between tries, and only after the comparator test passes.
- Bus transients (rail under 45 V, VM ramp under 2 V/µs, SHx − VM under 2 V) on contactor close and open and on hard braking: source bench item 5. Add them to step 5.
- The thermal test that decides the heatsink (40 A for some minutes, source bench item 7) isn't defined. Say how it's run (a spin in place on grass, or a held wheel at a set current) and what reads the temperature.
- Steps 2–3: say whether the contactor, precharge and brake feeds are wired on the bench. A contactor coil plus the board may need more than the 0.2–0.3 A limits (unchecked). The drivers can only wake with "contactor closed", so say how that signal is supplied on the bench.

**S9. The bench extras need specs, or they won't do their job.** (Appendix E table; line 15.)
- Fuse: a 20 A or 30 A blade fuse is rated 32 V DC with limited interrupting capacity, and a 29.4 V pack can deliver more than 1 kA into a short. Specify a DC-rated fuse of at least 58 V, with an interrupting rating suited to the pack (MIDI/AMI or MEGA class). Say whether it goes before the robot's own breaker, contactor and precharge or replaces them.
- Clamp meter: stall is about 100 A, and brake and regen peaks are 100–235 A. Specify a DC range of 200–400 A or more (many US$40 meters stop at 100 A).
- Load resistor: 1 Ω at 24 V is 576 W at full duty. A "100 W" aluminum-clad part is rated that way only on a large heatsink. On the bench supply, 1 Ω just drives the supply into its limit and collapses the bus. Drop the 1 Ω, or say it's only for low duty and must sit on the plate.
- "Your HP dual-output supply ... limit 1–3 A (the supply's max)": the 1–3 A is a guess. Ask for the model number, since it sets steps 2–4.
- Step 2: "A short or a wrong part shows up as the supply hitting its limit, not as smoke." At 24 V × 0.2 A = 4.8 W, a small part can still burn. Write "much less likely to smoke", and start at a lower limit, then raise it.
- Step 4's "current reading" at 1–3 A is 1.5 mV × 20 = 30 mV at most, against an offset of up to 250 mV. Say that step checks sign and offset only, and that accuracy waits for step 5 with the clamp meter.

**S10. Some corrections to the parent are missing or overstated.**
- Parent §3 said the CSD18540Q5B "runs about twice as hot". It's now our pick for the high side. Say plainly that this reverses the parent, and why: switching loss dominates, which the parent underestimated.
- Parent §2 put cables and connectors at about $10–20 per robot. The addendum's $150–400 for 5 is $30–80 per robot. Add it to the corrections list.
- Line 14: "You're right that the Jazzy uses TO-220s (most likely the IRF1404Z, from a forum post)". The source has one forum post about a VR2 40 A module, a related PG model, read as "F1404Z". Its package is "not confirmed by a photo", and the note rates it "low-medium" confidence. Write: "Probably: one forum post on a related PG controller names a TO-220 part (likely the IRF1404Z, unverified)."
- Appendix F's "keep the rail under 45 V" has no means: the parent's TVS clamps at about 53 V. Say that a lower clamp, or another way to hold the rail, is an open design item (ties to B1).
- The 1 mΩ shunt doubles the shunt's loss. At 50 % duty that's about 0.8 W against 0.4 W (§6 basis), so the pick is about 7.7–8.0 W per wheel. The Bourns 1L00 is rated 5 W at 70 °C (datasheet), not 6 W, and it derates on a hot board. Update Appendix A and the 15 W per board.

**S11. The TO-220 section is a little loose.** (Appendix D, lines 107–118.)
- "their higher resistance outweighs their lower switching loss": only the STP220N6F7 switches with less loss than the IPT. The FDP020N06B (8.2 W) and IRFB7534 (8.1 W) switch with *more* than the IPT's 6.9 W (§6 table).
- The STP220N6F7-high / IPT-low option (e1, 9.6–10.4 W) is left out. It's the direct "TO-220 where it helps" answer to the Owner's point. Add the row, with its catch: two packages, two heat paths, and two assembly methods.
- "you'd hand-solder 16 FETs (48 joints)" is per robot. For 5 robots it's 80 FETs and 240 joints.
- "about $100–410 more for 5" is board cost only. Add the TO-220 parts, the bigger heatsink and the design days.

### Nits

1. HeatPath says "Aluminum plate, 5–6 mm"; the text says 6 mm. SendCutSend's nearest stock is .250" (6.35 mm).
2. Plate price: the note's guess is $20–45 (tapping costs extra; its example rises from $19.51 to $37.49 with bending and tapping). "Made in 2–4 days" is cutting only, before shipping. An instant quote needs a CAD upload to an account, so that's the Owner's step.
3. Bench extras: the page 1 total is "about US$90–150", and H3 says "which of the four". The table has five rows. Four come to $72–112, and five to $92–132 (my sums).
4. Appendix B mixes two sources: the $3.58 hand-soldering fee is from the price page, and $0.0173 per joint is from the FAQ (which says $3.50). Cite both, or use one.
5. "6.7 nC switching charge against the IPT's 39 nC": both figures are Qgd (gate-drain). The IPT's Qsw is 58 nC. Call it "gate-drain charge".
6. Appendix F "Gate drive": the charge pump's "thin margin" is for an IPT on the high side. With the CSD (Qg 41–53 nC), the high-side pump load is about 1 mA. Say so.
7. "JLCPCB's expedite ... saves a day or two": the page example shows one day.
8. "At the 60 A limit it's more, but only for seconds": give the mixed bridge's 60 A figure, or say it isn't computed.
9. "About 15 W per board" covers the FETs and shunt only. Copper, capacitor ESR and the two drivers (about 0.5–0.8 W each, source §1.10) add to it. Say so.
10. Thermal vias under the FET pads should be filled or tented, so solder doesn't wick and barbs don't puncture the 1 mm pad. That may add a JLCPCB via-in-pad charge to the cost.
11. Infrared thermometers read bare aluminum low. Put tape or a dab of matte paint on the spot.
12. Line 3 says "four points" plus the bench gear. Fine, but the ask numbered five. Consider "five points".

### Checked and fine

- Loss table (Appendix D) against §6: all rows, the 16 kHz column and hottest-FET values match.
- CSD18540Q5B: 2.2 mΩ max at 10 V and 0.8 °C/W (datasheet p3); 445 at LCSC, $2–3 (§6).
- Current-limit spread 33–81 A, 1 mΩ 45–69 A; short-circuit gap 400–500 A; VDS trip for the IPT; brake 100–235 A at about 55 W per FET; brake-hold sag and the 13 A SOA point; IDRIVE timing; pump load; nFAULT retry; VM/SHx limits; TIDA-00620 conditions. All match PowerStageDatasheetChecks.
- JLCPCB fees, the 650 cm² large-board fee ($57.46), the expedite ($47.83 per day), the 5–6 day build, THT +1 day and global sourcing 9–15 days all match the cost note. The figure's bars match the table, to scale.
- Plate heat capacity (208 J/K, 0.5 °C for 100 J), steel at 1/3.3 of aluminum, the extrusion figures and the pad price match the heatsink note, labeled unverified as there.
- Schedule figure: bar positions match Appendix C, apart from the second bench (S1).
- American English throughout. No purchase or account is implied without the Owner, apart from the plate quote (nit 2). Nothing is claimed as Firmware-agreed except the items in S7.

## Round 2

*Independent checker (Opus, high effort), 2026-12-23. Reviewed 2122e01 on branch HBridgeAddendum: the report and its four SVGs, plus `git diff 02304ee 2122e01`. I used read-only git only. Sources were the same as round 1, plus the CSD18540Q5B and CSS2H-2512 PDFs (read with pdftotext) and the parent's §4 and §8. Lines have moved, so references are by section. "My calc" means my own arithmetic.*

**Verdict: pass after fixes. 0 blockers, 6 should-fixes, 12 nits.** All three blockers are fixed. Of the 11 should-fixes, 4 are fixed, 4 mostly fixed and 3 partly fixed. What's left is wording and a few bring-up steps; none of it needs new research. Three items touch safety at the bench: S3, S4 and S6. They should land before the page goes to Wags.

### Round 1 findings

| Finding | Status | Note |
|---|---|---|
| B1 Diode, bus pump-up | **Fixed** | No motor runs on the bench supply. Motors come in at step 5, on the battery, and the contactor's regen diode returns energy to the pack (parent §3). The figure and caption agree. |
| B2 Regen through the high side | **Fixed** | "The catch, regeneration" is correct. The deceleration rule is proposed, and the IPT fallback is stated. Still open: the on-ground check (S3 below), and H2 doesn't mention the fallback (nit 7). |
| B3 Scope ground | **Fixed** | Clips go only to board ground, A − B for the high-side gate, laptop on battery or a USB isolator. The isolator isn't in the extras (nit 9). |
| S1 Headline schedule | **Fixed** | 8–9 weeks planned, about 4.5 without a respin, and a second bench bar. A new page-1 issue is in S2 below. |
| S2 Design days | Partly | The routing risk is now stated (Freerouting 2.6.0 CLI is already in `Tools/`, per Status.md). The range is still "4–6 days with checks", and the TIDA note still says "Starts from TI's TIDA-00620 layout". I've downgraded this to a nit; I won't hold the page for it. |
| S3 Build and shipping | Partly | DHL business-only, Lunar New Year and the DRV8701E stock are now in appendix C. Page 1's "1.5–3 weeks" is still under the note's 2–4 weeks, and the Owner isn't asked whether they can order as a business. See S2. |
| S4 Heatsink | Mostly fixed | The baseline is now the finned extrusion. H1 is about board temperature, the links are in, and the header says 15 W. Still open: the 15 W basis, the mounting orientation and the £ prices (S1 below), and the 48 °C (nit 2). |
| S5 Mixed-bridge check | Partly | "Safe in principle" and the CSD trip range are fixed. The resistance and RthJC re-check is stated correctly. The footprints were added, but the series resistor is on the wrong FET (S4 below). The report doesn't say the switching figures are conservative (nit 5). |
| S6 Cost bases | **Fixed** | Both rows are 4-layer, shipping and duties are labeled, and cables are $80–250 from note §2. Crimp tooling is left out (nit 9). |
| S7 Firmware items | Mostly fixed | All five are marked as proposals, in appendix F and on page 1. Still missing: the line on how a comparator trip fits the brake hold (nit 8). |
| S8 Bring-up steps | Partly | Fixed: the four-wheels-off-the-ground step, the comparator test at step 4, the chocked wheel, and bus transients at step 6. Still open: the thermal test, the chock limits (S5), and the contactor, precharge and driver wake (S6). |
| S9 Bench extras | Mostly fixed | Fixed: the fuse spec, the 200–400 A clamp meter, the 1 Ω resistor dropped, the HP model asked in H3, and step 4 checking sign and offset only. Still open: where the fuse sits relative to the precharge and contactor (S6), and the resistor's mounting (nit 9). |
| S10 Corrections to the parent | Mostly fixed | Fixed: the CSD reversal, cables per robot, the Jazzy wording, the open "under 45 V" item, and the shunt's 5 W rating. Still open: appendix A's 15 W and page 1's 70–75 °C don't include the shunt's extra 0.4 W (S1). |
| S11 TO-220 section | **Fixed** | — |
| Nits 1–12 | 10 fixed or moot, 2 partly | Nits 1 and 2 are moot now that the pick isn't a plate, but the HeatPath caption still says "plate" (nit 1 below). Nit 10 is partly fixed: the vias are filled or tented, but the possible via-in-pad charge isn't mentioned (nit 9 below). The rest are fixed. |

### Blockers

None.

### Should-fix

**S1. Page 1's heatsink temperature is a little low, and it depends on a mounting the report doesn't state.** (Page 1 table; H1; appendix A.)
- The 15 W leaves out the 1 mΩ shunt's extra 0.4 W per wheel (appendix D says so) and the two drivers at 0.5–0.8 W each (note §1.10). Per board that's (7.3–7.6 + 0.4) × 2 + 1.0–1.6 ≈ 16.4–17.6 W. At 1.9–2.2 °C/W in 40 °C air, the heatsink runs about 71–79 °C (my calc). Write "about 70–80 °C" on page 1, in H1 and in appendix A, or say what the 15 W leaves out. Holding 60 °C then needs about 1.2 °C/W, not 1.3.
- The 1.9–2.2 °C/W ratings are for free air with the fins vertical. The heatsink note (§1b) says "Fins vertical matters" and that a board mounted flat inside a closed box does worse. Our pick sits "under each power board", so its base is likely horizontal, and it may be boxed against dirt and rain (note §1a). Add to H1: "in open air with the fins vertical; mounted flat or in a box, it runs hotter, and the bench decides".
- The prices are from UK listings: £17.97 ex VAT and £13.37 inc VAT, two different bases. DigiKey lists the SK 508 100 SA as no longer available, and the Owner is in the US. Give a rough US$ figure and say that no US source has been found yet, or find one.

**S2. Page 1 doesn't say the schedule got longer, and its build time is still at the short end.** (Page 1; appendix C; Schedule figure.)
- The parent gave 5–9 weeks, and that already counted the likely respin (parent §8). Page 1 now opens with "days, not weeks. You're right to push on that", then plans on 8–9 weeks. The Owner will read that as a contradiction. Add one line, for example: "That's later than the 5–9 weeks we gave before. The design is faster, but we'd underestimated the build, shipping and the respin, and the respin now meets Lunar New Year."
- The report gives build plus shipping as "about 1.5–3 weeks". The cost note gives "2–4 weeks door to door" for a first order: 9–15 days for parts, about a week to build, and 3–5 days to ship (§4). If DHL is business-only, EMS takes 7–15 business days. The 4.5-week and 8–9-week totals use about 2.6 weeks (the figure's bar). Either widen to 1.5–4 weeks and the totals to about 4.5–6 and 8–11 weeks, or say "if every part is in stock and DHL is available".
- Ask the Owner whether they can order as a business, so DHL or FedEx Express is available. It could be a new question or part of H4.

**S3. Nothing in the bring-up limits regeneration on the ground until Firmware's rule exists.** (Appendix E, steps 5 and 7; BringUp figure.)
- Step 5 checks "regen while slowing" with the wheel off the ground, where there's almost no stored energy. Step 7 drives on the ground and gives no rule for how to stop. The rule that limits regen through the CSD high side is only a proposal so far.
- Fix: in step 7 and the figure, say that until the deceleration rule is in firmware and measured, the robot stops only by braking (EN low) or by e-stop. No fast duty ramp-down and no reversal at speed. Then raise the ramp rate in steps, with the clamp meter on a motor lead, and stop if regen goes over about 60 A. This is the on-ground check that B2's fix asked for.

**S4. The gate-resistor footprint belongs on the high-side gate, not the low side.** (Appendix D, "Bench checks".)
- Text: "footprints for a gate resistor and a gate-to-source capacitor on each low-side FET."
- What's wrong: a series resistor in the low-side gate weakens the driver's 690 mA hold-off. The Miller current from the fast high-side edge, about 0.3 A (note §6), flows through that resistor plus the IPT's internal gate resistance of up to 2.7 Ω (IPT p4). With 4.7 Ω fitted, that's 0.3 × 7.4 ≈ 2.2 V on the gate (my calc). That's above the IPT's hot Vth of 1.2–2 V (IPT Diagram 10). Fitting the resistor would cause the false turn-on it's meant to prevent.
- Fix:
  - Put a 0 Ω series footprint on each high-side gate, so the bench can slow that edge if it needs to.
  - Put a gate-to-source capacitor on each low-side gate, not fitted. Keep it to about 10 nF or less, so the IPT still turns on inside the driver's 2.5 µs window at maximum gate charge: (2.5 − 1.83 µs) × 150 mA ≈ 100 nC, and 100 nC ÷ 9.5 V ≈ 10 nF (my calc).
  - Optionally, add one line: the DRV8701's constant-current drive makes a series resistor less effective than usual, and lowering IDRIVE isn't an option, because one setting serves both the CSD and the slow IPT.

**S5. The thermal test that decides H1 still isn't defined.** (Round 1 S8; H1; appendix A, "We'll measure it at the bench"; appendix E.)
- No step draws about 40 A for minutes. Wheels off the ground draw little current, and the chocked wheel is a 60 A test lasting seconds.
- Fix: define the test. For example, spin in place on grass with the clamp meter at 30–40 A, or chock a wheel at a set current (within the motor's own heating limits). Run it for 10–15 minutes, or until the heatsink temperature levels off. Read the heatsink and the FET copper with a thermocouple, or with the IR thermometer on a taped spot. Put it in step 7, or in a new step 8.
- In step 6, give limits for the chocked-wheel test: 2 s or less per try, time to cool between tries, and the robot strapped to its stands so the wheel's torque can't move it off them.

**S6. The bring-up doesn't say when the contactor, precharge and brake feeds come in, or how the drivers wake on the bench.** (Round 1 S8 and S9; appendix E, steps 2–5.)
- The drivers can wake only with the chain signal and "contactor closed" (parent §4). Step 2 says "The contactor isn't connected yet", but step 3 checks that the "drivers wake". Say how that works: a bench jumper or a firmware bench mode, removed and checked off before step 5. A forgotten jumper would defeat an interlock.
- Step 5 connects the battery "through a 20 A DC-rated fuse". Say whether the battery goes through the robot's breaker, precharge and contactor. It should: connecting a 29.4 V pack straight onto 2.6 mF sparks, and the inrush may blow the 20 A fuse. Also say whether the motor's brake feed is on, so the wheel can turn. I suggest proving the precharge, contactor and brake feed on the bench supply first, in step 2 or 3, with the limit raised to cover the coil currents.
- Scope the bus from the first contactor close in step 5, not only at step 6. Trigger at about 40 V, and stop if the rail goes over 40 V, because the way to hold it under 45 V hasn't been chosen yet (appendix F, "Driver supply").

### Nits

1. HeatPath caption: "clamp the board, pad and plate together" should say "heatsink".
2. Appendix A, larger extrusion: "About 48 °C" should be "about 48 °C, if the 0.54 °C/W is for still air (doubtful)".
3. A bought extrusion needs six M3 holes drilled and tapped in its base, placed so they land on solid base rather than between fins, plus holes for the brackets. Say who does that.
4. Appendix D says the CSD's high-side trip of 180–550 A is "still too high to catch a motor short". It overlaps the estimated 400–500 A short, so write "may catch some shorts, but can't be relied on". Appendix F's "far above a motor short" needs the same change.
5. Appendix D: say that the CSD's switching figures used a ×1.5 hot factor and an assumed 5 nC Qgs2. The datasheet's Qgs of 8.8 nC and Qg(th) of 6.3 nC (p3) give about 2.5 nC, so the 7.3–7.6 W errs on the safe side.
6. Appendix C says "a respin ordered in mid-January dodges the shutdown". On the plan's own timeline the respin is ordered around 24–26 January, so mid-January works only if the first boards arrive at the fast end. Say so.
7. H2: add "if the deceleration rule can't hold, the high side goes back to the IPT (about 3–4 W more per wheel)". H3 needs a recommendation, for example the clamp meter and the fuse at least (house style: questions come with a recommendation each).
8. S7 left over: add one line on what a comparator trip does during the brake hold (brake first, or sleep at once), and how firmware recovers after one.
9. Extras and cost:
   - add a USB isolator as optional, with a rough price;
   - say the 10 Ω resistor goes on the heatsink if it's run above low duty;
   - the cables row needs "plus crimp tooling if needed" (cost note §2);
   - filled vias in pad may add a JLCPCB charge.
10. Before step 3, and after any re-mount, check with a meter that the bus and switch nodes are open to the heatsink. A via barb or a screw can puncture the pad.
11. The Schedule figure's title says "in calendar days", but the axis is in weeks. "A related Jazzy controller" should be "a related PG Drives controller (a VR2)" (Jazzy note, line 7).
12. The figures are 1,110 px wide with 12 px text, so on a phone the text comes out around 4 px. Larger text, or a narrower layout for BringUp and Schedule, would help (house style: "Reports must read well on a phone"). This was there in round 1 too; I missed it then.

### Checked and fine

- **CSD18540Q5B** (datasheet p1, p3): 2.2 mΩ max at 10 V; RθJC 0.8 °C/W; Qg 41 typ / 53 max nC; Qgd 6.7 nC; 100 A package-limited; 400 A pulsed, only for 100 µs or less. **Bourns 1L00:** 1 mΩ, 5 W at 70 °C.
- **Shunt:** the extra 0.4 W per wheel at 1 mΩ checks out (0.5 × 40² × 0.5 mΩ more). The CSD's high-side VDS trip of about 180–550 A also checks out.
- **Heatsink figures:** 1.9–2.2 °C/W; 70–75 °C at 15 W; 1.3 °C/W for 60 °C at 15 W; £13.37 and £17.97; the RS links; the 0.54 °C/W with unknown conditions; SendCutSend's 2–4 days and account caveat; steel at 1/3.3 of aluminum. All match the heatsink note.
- **Cost figures:** $450–930 is $370–680 plus $80–250. The $220–410 respin, $16–50 per robot for cables, $40–90 shipping, $3.50–3.58 plus $0.0173 per joint, $47.83 per day, 9–20 days of buying in, and DHL/FedEx business-only all match the cost note. The Cost figure's bars match, to scale.
- **Schedule figure:** the bars are to scale (13 px a day): build 18 days, bench 7, respin 26, second bench 4. The markers sit at 4.4 and 8.7 weeks, matching "4.5" and "8–9". Lunar New Year 2027 falls on 6 February (general knowledge; the cost note's "mid-February" is generic), and the report says to check JLCPCB's notice.
- **Loss table:** the new STP220N6F7/IPT row matches note §6 (e1). The TO-220 joint counts are right.
- **Bench extras:** the three items come to $75–150, as on page 1.
- **Regen wording:** a full brake runs through the low sides only, and regen during a ramp-down runs through the high side. Both are now stated correctly.
- **House style:** page 1 is 679 words, plus one table and four figures, inside "two pages plus figures". It leads with a figure and one table. No British spellings found. No purchase, account or order is implied without the Owner: H4 and the SendCutSend caveat both leave those to the Owner.

## Round 3

*Independent checker (Opus, high effort), 2026-12-23. Reviewed d692870 on branch HBridgeAddendum: the full page, the four SVGs and `git diff 2122e01 d692870`. Read-only git only. I checked the Firmware text against `Research/PinPlanFromFirmware.md`, "2026-12-23 (night)", "Power stage", and the schedule line against the H-bridge report's §8 on master. I measured figure text with Helvetica's real glyph widths (PIL). "My calc" means my own arithmetic.*

**Verdict: pass after fixes. 0 blockers, 5 new should-fixes, 10 nits.** Of round 2's six should-fixes, 3 are fixed, 2 mostly fixed and 1 partly fixed. The Firmware text matches their words, with one overstatement (S3 below). All five new should-fixes are in the bring-up and the latch, and all are text changes; none needs new research. They should land before the page goes to Wags. If the lead changes only the lines named here, I don't need another round.

### Round 2 findings

| Finding | Status | Note |
|---|---|---|
| S1 Heatsink temperature, mounting, prices | Mostly fixed | 71–79 °C and 16.4–17.6 W are now on page 1, in H1, appendix A and the HeatPath figure. The pick says "fins vertical and open to the air", and appendix A says flat or boxed runs hotter. The prices are marked "UK listings only", with DigiKey's no-longer-available note; no US$ figure, which I accept. Still open: H1's "about 1.3 °C/W" to hold 60 °C should be about 1.2 at 16–18 W (20 ÷ 17 ≈ 1.2, my calc). |
| S2 Schedule | **Fixed** | Page 1 says the plan got longer and why. The H-bridge report's figures (1–2 weeks to build and ship, 2–3 for a respin) match its §8. 2–4 weeks door to door, 4.5–6 weeks and 8–10 weeks add up (my calc). H5 asks about ordering as a business. |
| S3 Regen limit on the ground | **Fixed** | Step 7 and the figure: stop only by B or e-stop until the limit is set, then raise the ramp in steps and stop above about 60 A. But the heat run now invites the open downhill case (S2 below). |
| S4 Gate-resistor footprint | **Fixed** | 0 Ω in each high-side gate, and an unfitted capacitor of 10 nF or less on each low side, with the reason. |
| S5 Thermal test, chock limits | Partly | The chocked-wheel limits (2 s or less, a minute to cool) and the straps are in. The heat run is defined, but 5 minutes is too short to answer H1, and its 160 A isn't checked against the fuse or contactor (S1 below). |
| S6 Contactor, precharge, brake feed, jumper | Mostly fixed | The jumper is marked and comes out before step 5. Step 5 goes through the breaker, precharge and contactor, with the brake feed on, and the bus is scoped from the first close with a 40 V stop. Still open: proving the interlock once the jumper is out (nit 6). I accept that the precharge is first proved on the battery, since it's scoped. |
| Nit 1 HeatPath "plate" | **Fixed** | — |
| Nit 2 48 °C | **Fixed** | "About 50 °C if that rating holds in still air (doubtful)" checks out (17 × 0.54 + 40 ≈ 49). |
| Nit 3 Drilling the heatsink | Not fixed | Six tapped M3 holes plus the bracket holes; still not said who does it. |
| Nit 4 CSD trip wording | Partly | Appendix D is fixed. Appendix F's Shorts row still says the trip is "far above a motor short". |
| Nit 5 Conservative switching figures | Not fixed | — |
| Nit 6 Respin "dodges the shutdown" | **Fixed** | It's honest now: the respin lands in Lunar New Year, and spares are the hedge. |
| Nit 7 H2 fallback, H3 recommendation | **Fixed** | US$65–130 = $50–100 + $15–30, which checks out. |
| Nit 8 Comparator trip during the brake hold | Mostly fixed | It overrides the hold and latches until motor power is cut. What stops the robot afterward is S4 below. |
| Nit 9 Extras and cost | Not fixed | The USB isolator is mentioned under scope safety, but has no price. The resistor-on-heatsink, crimp tooling and via-in-pad items are all still missing. |
| Nit 10 Meter check, pad isolation | Not fixed | This one is worth doing. A punctured pad puts the bus or a switch node onto the heatsink, and so onto the frame. |
| Nit 11 Schedule title, Jazzy wording | Not fixed | The figure title still says "in calendar days", but the axis is in weeks. The page still says "a related Jazzy controller". |
| Nit 12 Figure text on a phone | Partly | 12 px went to 14 px, but on the same 1,110 px canvas. That's about 4.5 px on a phone (my calc). |

### Firmware text against their words

- **Deceleration limit:** matches, including "under about 60 A on the flat" and the reason not to slow by braking. "Stopping with B or the chain still brakes through the low-side IPTs" matches their item 1.
- **Downhill:** correctly left open. The page doesn't say the sense was Firmware's ask, or that ADS7828 channel 8 is free for it (nit 2).
- **DAC:** matches, but the page leaves out two things Firmware asked for: zero "after its own reset" too, and the readback on every poll, with a mismatch as a latched fault. The first is a part-selection rule (nit 3).
- **Short comparator:** matches. All four coast, the hardware latch holds until motor power is cut, it overrides the brake hold, and it's flagged on the TCA9535.
- **nFAULT into the hardware latch:** marked "(agreed)", but Firmware offered it as an option ("if every one must be caught"). Choosing it is our call. See S3.
- **Low-bus comparator:** matches.
- **Page 1, "Firmware agreed the fixes for items 2–5":** fair. Item 5 above it still reads "We've proposed a deceleration rule" (nit 1).
- **Not answered:** Firmware asked us to confirm that DRIVE_EN gates all four nSLEEPs. The H-bridge report's §4 says it does (chain, contactor closed and drive enable). Answer it in the pin plan; it doesn't need to go on the page.

### Should-fix

**S1. The 5-minute heat run can't answer H1, and its current isn't checked against the fuse or contactor.** (Appendix E, step 7; BringUp figure.)
- Time: by the page's own figures, the heatsink's time constant is about 200 J/K × 2 °C/W ≈ 400 s, roughly 7 minutes. A real 100 mm finned extrusion is probably heavier, so its time constant is longer. After 5 minutes the heatsink has made only about half of its rise: 1 − e^(−0.75) ≈ 0.53, so about 18 of 34 °C (my calc). On a 40 °C day it would read about 58 °C, not about 75 °C, and H1 would look settled when it isn't.
  - Fix: run until the heatsink temperature levels off. That's about 20–30 minutes, or 3–4 time constants. Log it every minute. Stop early if the board passes 100 °C or the motor cases get hot.
- Current: 40 A on all four wheels is about 160 A from the pack. Contactor sizing is still open. The H-bridge report's §4 puts one LEV100 at 100 A continuous and 200 A for 3 minutes. The 20 A bench fuse from step 5 can't carry it either.
  - Fix: say which fuse is in place for steps 6 and 7. For step 6, the 60 A chocked-wheel test needs at least the 30 A fuse, or the robot's own fuse. Say that the heat run waits until contactor and fuse sizing is settled (N2), or keeps within the rating of the contactor that's fitted.

**S2. The heat run suggests a slope, but downhill regen is the open case, and no step tests it.** (Appendix D, "Still open"; appendix E, step 7.)
- Appendix D says "Until then it's a bench test on a slope with the wheels loaded", but appendix E has no such step. And "a slope, or towing a load" sends the robot downhill with nothing limiting regen through the CSD.
- Fix:
  - Run the heat run on the flat, towing a load or spinning in place on grass.
  - Add a downhill step after the decel ramp is set: a gentle slope first, at walking speed, with the clamp meter on a motor lead and the bus on the scope. Stop if regen goes over about 50–60 A or the bus goes over 40 V. Then try steeper slopes in steps.
  - Until the regen sense exists, give the Owner one operating rule: no fast runs down steep slopes.

**S3. nFAULT into the hardware latch needs the same blanking as firmware, or it may latch on every wake.** (Appendix F, Fault output row.)
- Firmware ignores nFAULT until motor power settles, for about 5 ms after DRIVE_EN goes high, and while the bus is low during the brake hold. They do that because nFAULT can assert while the charge pump starts and on undervoltage. A latch that holds until motor power is cut would trip at power-up or during a brake hold, unless it's gated the same way.
- Fix: one line. The latch accepts nFAULT only after the drivers have been awake about 5 ms and while the low-bus comparator says the bus is good. Change "(agreed)" to "(Firmware's suggestion; our choice)". Also add it to the bench list (S5 below).

**S4. The page doesn't say what stops the robot after a short trip coasts it.** (Appendix F, Shorts row; team rule: "say plainly what each safety layer does and doesn't catch".)
- An all-four coast stops the robot swerving, but it doesn't stop it. Until something drops the contactor, the brake feed stays on and the brakes stay released. On a slope the robot rolls freely, and the motors push charge back into the bus through the FETs' body diodes. Until the brakes are wired, the robot rolls even after the contactor opens (H-bridge report §4).
- Fix: one line. "After a short trip, firmware withholds the heartbeat, so the contactor opens and the brake feed drops. Until the brakes are wired, the robot coasts to a stop, or rolls on a slope."

**S5. The new safety hardware isn't in the bring-up.** (Appendix E, step 4; BringUp figure.)
- Step 4 tests only "the new short-circuit comparator, with a test signal", and only on one power board. Add these to steps 3–4, with both power boards connected:
  - one trip coasts all four drivers;
  - the latch holds until the supply is cut, and the TCA9535 flag sets;
  - a brief nFAULT pulse, under 3 ms, is caught;
  - the low-bus comparator sleeps the drivers when the bench supply is turned down through about 12 V;
  - the DAC reads zero at power-up and after its own reset, and the drivers don't drive until firmware writes it.

### Nits

1. Page 1, item 5: "We've proposed a deceleration rule to Firmware" is stale. Say "Firmware will limit the deceleration".
2. Downhill sense (appendix D): say whether "about 50 A" is per board (two wheels summed on the bus input) or per wheel, and what the flag makes firmware do. Mention that Firmware asked for it, and that ADS7828 channel 8 is free.
3. DAC (appendix F): "starts at zero at power-up and after its own reset; firmware reads it back every poll." The first part limits which DAC we can pick.
4. H3: recommend a clamp meter with peak or inrush capture. A plain DC reading can miss a short regen spike during the ramp tests in step 7.
5. BringUp figure, step 3: it says "0.3 A", but the text has step 3 on "the same supply" as step 2's 0.2 A. Make them agree.
6. Step 5: once the jumper is out, prove that the drivers stay asleep with the contactor open, before the contactor first closes. That proves the interlock wasn't left defeated.
7. Schedule figure: the markers sit at the short end of each range (4.4 and 8.7 weeks), and the axis stops at week 9 while the label says 8–10. Shade a band, or say the bars show the shortest case.
8. Appendix C, build-and-shipping row: build plus DHL comes to about 1.5–2 weeks. Say what makes up the rest of the 2–4 weeks: parts bought in, or slower shipping without DHL.
9. H1: change 1.3 to about 1.2 °C/W (from S1 of round 2).
10. Still open from round 2: nits 3, 4 (appendix F), 5, 9, 10, 11 and 12.

### Figures

- **Overlaps:** none. Measured with Helvetica widths, every label clears its neighbor and stays inside its box. The tightest are: BringUp step 5's sub-line ends at x 523, before its "checks" text at 550; step 6's "checks" ends at 1,034, inside the box's 1,090; and on the Schedule figure, "Power boards: schematic + layout" ends at 216, before the bars at 250.
- **Against the page:** every figure matches the text on 16–18 W, 2–4 weeks, 4.5–6 and 8–10 weeks, the costs, the jumper, the 40 V stop, the 2 s chock and stop-by-brake. The mismatches are nit 5 (0.3 A against 0.2 A) and nit 7 (the markers).
- **Text size:** 13–16 px on a 1,110 px canvas (HeatPath: 760 px). It reads fine on a laptop, and at about 4–6 px on a phone (nit 12).
