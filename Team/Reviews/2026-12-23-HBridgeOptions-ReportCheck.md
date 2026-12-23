# Check: H-bridge options report and e-stop one-pager

*Checker, ElectricalTeam, 2026-12-23. Reviewed `Reports/2026-12-23-HBridgeOptions.md` and `Reports/2026-12-23-EstopOptions.md` on branch HBridgeOptions at e347578. Checked against the research notes HBridgeGateDrivers, HBridgePowerParts, HBridgeBoardBuild and JazzyControllerAndEstops (all 2026-12-23), MotorCurrent and PinPlanFromFirmware; the 2026-12-22 options report and question list; and Draft6 `design.py` / `design_calcs.py` (V1SchematicDraft, 29eef18). Read only. Nothing fetched, nothing downloaded. "My calc" means my own arithmetic.*

**Verdict: not ready to send. 3 blockers, 12 should-fixes, 10 nits.** The engineering direction is sound and most figures match the notes. The problems are a safety overclaim about welds, a silent change to the e-stop pick we agreed with Firmware, and two places that read as if Firmware has agreed.

## Blockers

**B1. The weld claim says more than the hardware gives.** This appears in the short version ("even if the contactor welds"), the §4 bullets, two §4 table rows ("the drivers now cover the motors", "a weld is now covered too"), one-pager line 10 and one-pager row A ("Yes, now").
- What holds (checked in Draft6): K_BUF = K_SCH AND K1_ON AND ARMED_L. Both of K1's poles are fed from STOP_RET, so an e-stop press drops CHAIN_K, K1's coil and K_BUF, whatever the contactor or K1 is doing. A watchdog or charger trip drops K1's coil, so K1_ON goes low and K_BUF drops even with K1's pole B welded. So the logic does what §4 says.
- What's overclaimed: with a welded contactor, the motor power stays on. Stopping the wheels then rests on electronics alone: one chain of logic (the K_BUF gate, the enable gate and the fan-out buffer), four driver chips and 16 FETs. A stuck logic output or a driver chip failed on lets a wheel run. So do two shorted FETs on opposite corners of a bridge. One shorted FET alone doesn't drive a wheel (my reasoning).
- "The contactor's fuse covers it" is wrong for the case that matters. A wheel driven through shorted FETs draws normal motor current, so the fuse won't blow. The fuse only catches a short across the supply.
- The faults aren't independent. A large fault current, such as a shorted bridge, is one way a contactor welds.
- Suggested wording: "With a welded contactor, an e-stop press still switches every FET off, so the motors stop being driven. But the power stays on, and that now depends on the electronics working. A failed logic part, driver chip or pair of FETs could still let a wheel run, and the fuse wouldn't catch it. Only a mechanical break (one-pager B or C) covers that." In the table, the contactor row's "doesn't catch" should keep "a weld"; the driver row covers it electronically. One-pager row A: "Electronically, yes; mechanically, no."

**B2. The one-pager drops the e-stop pick we made with Firmware without saying so.** On 2026-12-22, OwnerQuestions Q2 recorded "Our joint pick, with Firmware": an e-stop in the motor power line with an aux contact in the stop loop. Draft6's J_STOP note is wired for that. The one-pager now suggests A (button in the stop loop only) for V1, and B "only if a suitable switch turns up". The reason (no switch confirmed to break 160 A DC) is fair, but the Owner and Firmware need to be told it's a change. Fix: one line saying this replaces our earlier joint pick, why, and that Firmware's view is pending (or got, with the date). See also S10: C's argument rests on the same unknown.

**B3. Two places read as if Firmware has agreed, and §7 says nothing is agreed.**
- §9, row 5a: "It's re-proposed with Firmware's agreement (§7)". Change it to "re-proposed to Firmware; their reply is pending (§7)".
- §1 and §7: the "about 2 s" stall rule is called "Firmware's number". I found no such number in PinPlanFromFirmware or the Firmware repo notes. MotorCurrent's "hold no more than 1–2 s" is our own bench advice. Either cite where Firmware gave it, or call it our proposal. The same-side rule in §7 is Firmware's (PinPlanFromFirmware), so that one is fine.

## Should-fix

**S1. The bus TVS doesn't protect the gate driver.** The SMDJ33A clamps at about 53 V (a snippet), and the DRV8701's absolute maximum is 47 V. Breakdown starts at 36.7 V minimum, so a big transient can pass 47 V at the driver's supply pin while the FETs (60 V) survive. That makes the driver, not the FETs, the weak point. Fix in §3: the DRV8701's supply gets its own small RC filter and clamp, or the bus clamp is chosen to stay under 47 V. To settle in design. Also note that the parts note marks the 47 V as read from a page where "table numbers not shown", so it's soft.

**S2. The precharge re-size is too narrow, and the resistor's rating changes.**
- "47 Ω suits up to 4.5 mF" checks out: it's 3 time constants inside the 0.63 s minimum contactor delay (my calc). 33 Ω at 5.3 mF gives 3.6 (my calc).
- But 5.3 mF counts only the hybrid capacitors. It leaves out their tolerance (+20 % would be 6.3 mF), the "few 1000 µF-class electrolytics at the battery input" the parts note says the bus still needs, and the MDDS30s' capacitance in fallback, which is still unmeasured (Draft6 open item 14).
- A smaller resistor works harder. Using Draft6's own method (27.6 V into a dead bus) it's 23 W peak and about 51 J over the longest 2.21 s window, against 16 W and 36 J at 47 Ω (my calc). The 5 W wirewound and its thermal cutoff need re-checking.
- The 470 Ω bleed's time constant becomes about 2.5 s, so "falls in about 3 s" becomes about 4–5 s to below 5 V (estimate).
- Fix: "to re-size once the bus capacitance is set; the resistor's power rating and the bleed time change too."

**S3. "Shorts at the motor" is only half true.** A low-side shunt in the bridge return doesn't see a motor lead shorted to battery negative, or to the frame if the frame is grounded. That current runs high-side FET → lead → negative and bypasses the shunt. The DRV8701's own FET-voltage monitor trips at 0.8–1 V, which with these FETs is roughly 700–1,300 A (my calc, 0.75 mΩ cold to 1.2 mΩ hot). In practice only the fuse catches it. Fix: write "shorts across the motor", and add "a motor lead shorted to the negative" to "doesn't catch".

**S4. "Within microseconds" isn't supported.** The gate-driver note gives the DRV8701's sleep entry as 100 µs (page). Say "in well under a millisecond (estimate; datasheet to confirm)". That's still long before the contactor opens. This appears in the short version, §4 (twice), the §4 table and one-pager line 10.

**S5. Don't let the bridges drive before the bus is up.** The enable as described is K_BUF AND Firmware's "drive enable", and K_BUF rises at Start, 0.63–0.79 s before the contactor closes. If the bridges drive during precharge, the motors load the precharge resistor, the bus never charges, and the contactor closes onto a low bus. Suggest adding Draft6's existing "contactor closed" signal to the enable, as the brake feed already does. It costs one gate input.

**S6. Add shoot-through to "one thing to check first".** The DRV8701's gate drive is at most 150 mA source and 300 mA sink (note). With 216 nC, that's about 1.4 µs to turn on and 0.7 µs to turn off (my calc), longer than its 380 ns typical dead time. It's only safe if the chip waits for the gate to fall, which is a datasheet item. Also, the power-parts note's 1.3 W switching loss assumed 1 A of gate current, which the DRV8701 can't supply. The report's wider 1–4 W is the right call, but say why.

**S7. The slope line describes the wrong state.** The robot rolls after a trip: drivers asleep, wheels coasting, no brakes. While armed, Firmware can hold the bridges in braking at zero speed. "Given how hard it is to push" has no source; drop it or label it a guess. Suggested: "Until the brakes are wired, a tripped or parked robot can roll on a slope; the wheels coast."

**S8. Q2 isn't answered.** The Owner said "we'll talk about that later", and "is there an e-stop on the robot today?" is still open. Change the row to "Deferred to a later talk; the one-pager is ready."

**S9. The loose-wire and press claims need "except in MDDS30 mode".** The short version says the loose-signal-wire gap "goes away", and one-pager line 10 says any press switches every FET off. Neither is true in MDDS30 fallback. §9 Q10 and one-pager row A already say so; make these two lines match.

**S10. One-pager C against B: same unknown.** B is set aside because no switch is confirmed to break 160 A DC. But the parts note says the LEV100 page gives "no breaking current figure" either. Only the Albright SW180 has one (1000 A at 48 V), and that's from a snippet. So "Option C does the same job more reliably" isn't backed by data. A fair point in C's favour: with our drivers, the FETs switch off first, so a contactor normally opens with almost no current flowing. It only has to break real current in the fault case (shorted FETs). Also, C needs a third contact or a pilot relay for the LEV100 too (12-22 report §4; Draft6 J_CONTACTOR2), because the XB5AS8444's two NC contacts are both in use.

**S11. Nothing should back-feed the power boards while parked.** The power boards sit on the motor bus, so they're off while parked. Their nFAULT pull-ups, the I²C lines to their current and temperature converter, and the enable lines must not be fed from the main board's always-on 3.3 V (round 2's I²C lesson). Add one line, and say the idle budget is unchanged only if this holds.

**S12. Contactor and fuse sizing is still open, and the new numbers make it sharper.** §4 lists the contactor as unchanged. But the design point is 4 × 40 A = 160 A for a long spin and 4 × 60 A = 240 A in bursts. The LEV100 is rated 100 A continuous and 200 A for 3 minutes (12-22 report: "we measure first, then choose"). With two power boards, one contactor per board becomes a natural option. Add it to §9 or to §4's "stays the same" with that caveat.

## Nits

1. Short version: "2–4 times that at a stall" doesn't fit the 60 A limit. At 60 A against 40 A it's about twice (§3 says so). Make them match.
2. §8: TIDA-00620 is rated 27.5 A on a 2-layer board with no heatsink, tested at 18 V. Our 40 A and 60 A are beyond it. Call it "a starting layout", not proof at our current.
3. §8 risk: LCSC showed the DRV8701 out of stock (snippet). That's a supply risk for JLCPCB assembly; mention it.
4. §8: "Our headless KiCad tools route signals well" overstates. The 12-22 report called the old autorouter "slow and error-prone on real boards", and the new one waits on Q9.
5. "What's checked": the IPT007N06N's 0.75 mΩ and 216 nC come from LCSC's listing, not Infineon. Say so.
6. §1: "a quarter of the resistance". If PG puts two FETs in parallel per switch (the note's inference), it's 1.85 mΩ against 0.75 mΩ, about 40 %.
7. §5: say plainly that pins 25 and 33 carry PWM or serial depending on the jumper. As written, §5 ("serial on 25 and 33") and §7 ("PWM on 25 and 33") look like they clash.
8. §6: the hardware can't tell a remote Start from the button, so only Firmware can keep weld or stuck-Start re-arms button-only. One clause.
9. One-pager C: £91 is about US$115 and $212 CAD about US$150, so "about US$115–155" (converted, estimate). The note says the earlier $131 matched no page.
10. One-pager D: Kar-Tech's receiver has solid-state outputs, not a contact; say "output". Optional for §9: with the ESP32 short of pins, the STM32 question (8a–b) may matter more, since its timers suit four bridges.

## Checked and fine

- Per-motor currents match MotorCurrent; 160 A and 320 A are the four-motor totals.
- Loss: 0.75 mΩ × 1.6 hot × 2 FETs × 40² ≈ 3.8 W, plus 0.8 W in the shunt, plus switching, gives 6–10 W per wheel and 25–40 W for four. This matches the note's 5.9 W (my calc).
- Gate current: 216 nC × 20 kHz ≈ 4.3 mA per switching FET, two per cycle ≈ 8.6 mA, so "4–9 mA" is right (my calc).
- 60 A × 0.5 mΩ × 20 V/V = 0.6 V, inside the 0.3 V to AVDD reference range, if the formula is the usual one (datasheet item).
- Capacitance: 6 × 220 µF × 4 ≈ 5.3 mF.
- Draft6's J_STOP: pins 1 and 3 are the loop, 5–6 the sense contact, 7–8 Start; unplugged means stopped. Taking the e-stop's sense contact straight to the enable is fail-safe, because an open wire reads "pressed".
- §6's gate claims match Draft6: START_GATE = pulse AND WDT_OK AND CHG_OK, and Q_START is fed from STOP_RET.
- Terminals, copper width, JLCPCB copper, RoboClaw size, MDDS30 price, TIDA rating, Jazzy controller, e-stop prices and the FORT timeout all match the notes and are labeled.
- §7 is clearly marked pending.
- Q3, Q4, Q12 and Q13 are handled as the Owner answered.
- House style is good: no "autonomous", no misused CRITICAL, estimates labeled, plain English.

## Round 2

*Checker, 2026-12-23. Branch HBridgeOptions at e860fa3, plus ad12368 (the charging line in §7 and the 7b/7c row in §9). Checked against round 1 above, `ElectricalTeam/Updates/2026-12-23.md` (the summary of Firmware's messages) and Draft6. Read only.*

**Verdict: nearly there. 1 new blocker, 3 should-fixes, 8 nits.** All 3 round-1 blockers, all 12 should-fixes and nits 1–9 are fixed. Nit 10's radio and Kar-Tech wording is fixed too; the STM32 point was left out on purpose, which is fine.

### Round-1 items: fixed
- B1: the weld wording in the short version, §4, the table and one-pager row A now matches what the hardware gives.
- B2: the one-pager's "This changes our earlier pick", and §9 row 2.
- B3: §9 row 5a, and §1 "our number; Firmware will set it".
- S1 to S12: all in place. That covers the driver-supply clamp, the precharge paragraph with its 23 W, 51 J and 4–5 s figures, shorts across a motor against a lead to the negative, "well under a millisecond", "contactor closed" in the enable, the gate-drive check, the slope line, Q2 deferred, "except in MDDS30 mode", C's breaking rating and third contact, back-feed, and contactor sizing.

### New blocker

**R2-B1. Brake-then-coast contradicts the fast-sleep claim.** In four places the report says every trip puts the drivers to sleep in well under a millisecond: the short version, §4's "What a trip does", the §4 table's first row, and one-pager line 10. But §4's new brake-then-coast proposal keeps the drivers awake and braking for about 1 s, with sleep following after. Both can't hold.
- §4's first bullet makes the sleep pins follow the latched chain signal AND "contactor closed" AND drive enable. The chain signal drops at once on a trip, and "contactor closed" drops when the contactor opens, tens of milliseconds later. Either one would put the drivers to sleep long before the 1 s brake ends.
- So brake mode needs its own ~1 s hold on the sleep path, and the report should say so.
- It should also say what the e-stop's direct sense path does. If it goes straight to sleep, an e-stop press coasts at once with no brake, while other trips brake first.
- Fix: describe the fast action as "the drive stops at once: a forced electrical brake if Firmware agrees (sleep about 1 s later), otherwise sleep". Mark it pending everywhere it appears, not only in the brake bullet. The welded-contactor wording still holds either way.

### Should-fix

**R2-S1. Firmware's agreements aren't in the written record.** §5 and §7 say these are agreed with Firmware's lead:
- two PWMs;
- direction on a TCA9535;
- the jumper design, read twice, with GPIO14 as the native sense;
- the "controller may re-arm" list, "B released", the rumble and the screen texts in §6.

`Updates/2026-12-23.md` records only the REMOTE_START interface, the sequence and the button-only list (line 11), plus "Firmware told" about brake sensing and the pump (line 12). Add the rest, with the date, before this goes out. The house rule is "write things down", and the report's "agreed" needs something behind it. The report wording itself is fine.

**R2-S2. The brake fuse is now marginal.** Firmware's old notes put each brake coil at about 20–100 Ω, which is about 0.25–1.2 A at 24 V. Four brakes can then draw up to about 4.8 A, against Draft6's 5 A brake fuse (F_BRAKE), which was budgeted at 4 × 1 A. At 25 V it's about 5 A (my calc). Add "brake fuse re-checked after the bench test" to §4's brake bullets or the bench list. The pump side is fine: about 4.6–5.3 A on its own 10 A fuse. Brakes and pump together come to about 10 A, inside Draft6's 12 A budget for the switched 24 V feed (my calc).

**R2-S3. Say where the braking figures come from, and what a full-speed brake is like.**
- 80 A checks out: about 20 V of back-EMF across 0.24 Ω, plus a few mΩ of FETs and wiring, is about 75–83 A (my calc). That fits MotorCurrent's implied 0.22 Ω.
- "Well under a second" depends on the robot's weight and speed, not on the electrics. Near-stall braking torque on all four wheels at once will likely skid the wheels on grass, with a jolt to the gearboxes and to a full 25-gallon tank (my judgment).
- That's probably no worse than today's stop, but "as the MDDS30 does now" (N5) has no source in our notes. Firmware's driving guide says B stops "instantly"; it doesn't say whether the MDDS30 brakes or coasts at zero. Label it "we believe", or check it at the bench.

### Nits
1. §3, gate-driver row: "LCSC showed it out of stock" now follows the DRV8706 sentence, so "it" reads as the DRV8706. Name the DRV8701.
2. §3 and §7: the DRV8701's "at the limit" output (I believe it's its SNSOUT pin) isn't in the gate-driver note. Add it to the N3 list of things to confirm.
3. §6 and §7: REMOTE_START sits on a TCA9534 pin, and those pins float at power-up (I believe the TCA9534 has no internal pull-ups). Give the line a pull-down, so "a power-up makes no edge" holds in hardware.
4. §5: on many ESP32 modules GPIO14 briefly drives a signal at boot (from memory). Read the jumper through a series resistor, so it can't short the pin.
5. §4, brakes: "tells released, engaged" really means coil powered, unpowered or open, as the next sentence admits. Say "powered, unpowered or open coil".
6. §9, 7a/7d: say the lockout bypass link ships in the "lockout active" position.
7. §6: "a brief power blip" may re-arm from the controller, but "any reset" is button-only. Say which blip is meant: a motor-supply dip, not a board reset. Also flag "a heartbeat trip from a stalled loop" for the Owner. That's the firmware re-arming itself after it misbehaved, though the 10 s second-trip rule limits it.
8. "A separate checker read this report… its findings are fixed" is true only once R2-B1 is fixed.

### The charging diff (ad12368): fine
- 0.1 A × 24 h ≈ 2.4 Ah a day. Over two days that's about 4.8 Ah, or 14–16 % of a 30–34 Ah pack (my calc), so "about 15 %" is right.
- The 0.1 A awake draw is labeled an estimate. It's likely on the high side, because drive is locked out while charging, so the relay and contactor coils are off.
- "Isn't harmed" is fair for a couple of days at about 85 %.
- Dropping the sleep-cycling line matches the Owner's choice.
- The 7b/7c row and the "unchanged" row are both updated correctly.

### Other new material: checked and fine
- §6's sequence, timing (100 ms high, 500 ms low, P4) and button-only list match Firmware's summary (Updates line 11).
- §9: 5a/5b "yes once redone" and Q6 (100 W at about 90 % efficiency ≈ 4.6 A) match the Owner's answers. Q7a/7d (screw terminal, wake plus voltage read, backup check kept, drive-away noted) also matches.
- N5 is one question with a recommendation, and correctly marked "can wait".
- The §5 jumper logic is sound: two reads, a mismatch stops the heartbeat, and the bridges get 0 % until both copies agree. The pending pin pulls are marked pending.
- House style is still good.

## Round 3

*Checker, 2026-12-23. Diff ad12368 → dbfb22b. The report's "agreed" claims checked against `Research/PinPlanFromFirmware.md`, section "2026-12-23", and `Updates/2026-12-23.md`. Read only.*

**Verdict: OK to send.** No blockers and no should-fixes. Everything from round 2 is fixed. Three small nits are optional.

### Round-2 items: fixed
- **R2-B1, fixed.** The short version, §4's "What a trip does", the table's first row (now "Driver stop") and one-pager line 10 all say "stops driving", with brake-then-sleep or straight to sleep, and pending Firmware.
  - The new design text closes both gaps I raised: every input to the sleep pins (the chain, "contactor closed" and the e-stop sense) gets a ~1 s hold on the way down, and the e-stop sense feeds the PWM AND gate, so an e-stop press brakes too.
  - The added stuck-gate sentence is honest. With a welded contactor, a stuck AND gate would let the drive run for that 1 s; the weld bullet already covers "a failed logic part".
- **R2-S1, fixed.** Firmware's agreements are now recorded, dated, in PinPlanFromFirmware, and summarized in Updates line 14.
- **R2-S2, fixed.** The brake fuse note is in §4, and the bench list now includes the brake fuse.
- **R2-S3, fixed.** The braking text is now framed by weight, speed and skid, and N5 says the MDDS30's behavior isn't checked.
- **Nits 1–7, fixed.** Nit 8 stays as written, as agreed.

### "Agreed" claims against Firmware's record: they match
- **§7.** Two PWMs on 25/33, fanned out per side; direction on the TCA9535; change only at zero, with read-back; lines pulled to off. The expander inputs (faults, at-limit, jumper bits, brake senses), the 8-input converter read at about 100 Hz in a background task, REMOTE_START on P4, GPIO14, the RMT branch as MDDS30 mode, the new firmware jobs and the per-side direction setting all match the record.
- **§5.** The jumper: on-board, MDDS30 and no jumper. GPIO14 through a resistor (4.7 kΩ in the record). The 10 ms cross-check, holding the heartbeat on a mismatch, PWM at 0 % before DRIVE_EN, and the "power off" label all match.
- **§6.** The pulse timing, the View+Menu 2 s hold with triggers, B and sticks released, the two-pulse rumble, the screen texts and the controller re-arm cases (all a K1 drop with no press, reset or latched fault) match.
- **Pending items.** The pin pulls and inverting buffer, brake-then-coast, and the e-stop pick change match the record's "pending" list.

### Nits (optional)
1. §1: Firmware's record now takes 2 s at the limit as its starting setting. "Our number; Firmware will set it" could become "Firmware's starting setting".
2. §6's button-only list leaves out two items in Firmware's list: "a stuck Start" and "K1 latched with no Start". Neither is clearly a "latched fault", so add them. The record also says a Start-button arm clears these, except latched faults; that's optional.
3. §4's "Faults" bullet states the "at the limit" signal as fact, while §3 says "we believe". Firmware's record names SNSOUT, so it's probably right, but match the wording or leave it to N3.

## Round 4

*Checker, 2026-12-23. Diff dbfb22b → 35421d7: 30ffc8c (round 4), 3e8879d (the optional nits) and 35421d7 (the charger fallback). Checked against PinPlanFromFirmware.md, section "Agreed later the same day". Read only.*

**First, a git problem, and I caused it.** In round 2 I ran `git checkout e860fa3` in this shared worktree to read the commit. That was a mistake under my read-only brief. It left the worktree on a detached HEAD, so the five commits since (ad12368, dbfb22b, 30ffc8c, 3e8879d, 35421d7) are on no branch. `refs/heads/HBridgeOptions` still points at e860fa3, and the reflog confirms it. Nothing is lost yet: HEAD is at 35421d7. But the branch needs moving before any merge or push: `git branch -f HBridgeOptions 35421d7 && git checkout HBridgeOptions`. I haven't touched it; that's the lead's call. From now on I read with `git show` and `git diff` only.

**Verdict: OK to send once two one-line should-fixes are in and the branch is fixed.** All three round-3 optional nits are done.

### New claims against Firmware's record: they match
- **Pin pulls.** 4.7 kΩ pull-downs (the record says 10 kΩ or less), the inverting buffer, and inverted serial with the invert set from the ID strap. The side benefit, a pin resting low (0 % on our bridges), matches the record's "the pin rests low".
- **GPIO14.** 47 kΩ plus about 1 nF, matching the record's correction of the earlier 4.7 kΩ.
- **Brake-then-coast.** It's now the joint recommendation. The hold is on the trip edge only, with about a 5 ms wait on the way up, the Draft7 bleed waits it out, and pushing with the breaker open stays forbidden. One thing isn't in the record: "at least 0.5 s" (nit 3).
- **Firmware's e-stop view.** The quote matches the record's four conditions and the MDDS30-mode point.
- **Charger fallback.** This is sound: a charger that has switched off leaves the pack resting at about 25.5 V, below the 26.4 V line, so the board drops back to sleep cycling.

### The bleed-sag arithmetic
- 470 Ω at 26 V is 55 mA. Adding about 40 mA for four drivers (an estimate; it isn't in the gate-driver note) gives about 95 mA, or about 18 V/s on 5.3 mF. That's about 1.1 s to 5.8 V as a straight line.
- But the resistor's share falls as the bus falls. Done properly, the bus is at about 18 V after 0.5 s and about 11 V after 1 s, and reaches 5.8 V at about 1.5 s. With 80 mA of drivers instead, it's about 0.95 s (my calc).
- So "about a second" is a fair, slightly pessimistic round figure, and the decision to make the bleed wait is right.
- With the bleed waiting, the drivers alone take the bus from 26 V to about 18.5 V in 1 s: plenty of margin.

### Should-fix
1. **Firmware's first e-stop condition isn't met by anything we have.** It asks for a contactor rated to break about 320 A DC at 35 V. The one-pager's own "Breaking ratings" paragraph says the LEV100 publishes no breaking rating. Add one line under the quote: A meets Firmware's rule only once we have a contactor with a published breaking rating. That means the LEV100 datasheet (a download) or a different part. Without that line, the Owner may read A as meeting the rule today.
2. **Firmware wants C before V1 drives in MDDS30 mode, and the main report's interim plan doesn't say so.** That plan is in the short version, §2 and §8: the main board drives today's MDDS30s for about 2–4 weeks while the power boards are proven. Add a line to §8, under schedule or cost: per Firmware, that interim needs a second contactor fitted (about US$115–155, plus a contact or pilot relay), unless the Owner decides otherwise.

### Nits
1. The short version still says 5a/5b apply "once we've finished agreeing them", but §7 and §9 now say the plan is agreed. Drop the clause.
2. The weld check that watches motor power fall after a disarm needs to allow for the bleed starting up to about 1 s later (Draft7). A Firmware note.
3. Add "at least 0.5 s" and the ~40 mA driver draw (as an estimate) to the record or Draft7's calcs, so the figures have a home.
4. The charger fallback: a deeply flat pack sits below 26.4 V for a long stretch while charging normally. Firmware's "for a while" should be longer than that, or the board will sleep-cycle through a good charge. That's harmless, just less reporting. It's for their code.

## Round 4 fixes

*Checker, 2026-12-23. Read with `git diff 35421d7 70dd044` only.*

All three fixes are in. Should-fix 1: the one-pager now says Firmware's first condition isn't met yet, and that checking it needs the LEV100 datasheet (a download, for the Owner's yes) or another contactor. Should-fix 2: Firmware's condition that C be fitted before driving in MDDS30 mode is now in the short version and §8, with the cost. Nit 1: the stale clause is gone. Nits 2–4 are handled outside the report, as the lead says. HBridgeOptions is back on the branch at 70dd044. **Verdict: passed; OK to send to Wags.**
