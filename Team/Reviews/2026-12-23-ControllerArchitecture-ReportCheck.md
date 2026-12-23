# Report check: Controller architecture (ESP32 and STM32H7)

*Independent checker (Opus, high effort), 2026-12-23. Reviewed `Reports/2026-12-23-ControllerArchitecture.md` at commit 92482ef, then the follow-up diff 92482ef..b3630dc (section 6's M7-failure design and the second UART header). Read with `git show` and `git diff` only. No checkout, no repo edits. Line numbers are from b3630dc.*

*Sources checked: the Research notes Stm32h7Architecture (including section 7), Stm32h7Stock, H7DevBoardsAndDebug, DisplayMemoryEthernet, JlcpcbCostAndLeadTime, PinPlanFromFirmware (the "2026-12-23 (later)" and "(later still)" sections), plus Draft6's spec (blocks 5, 6, 12, 13 and changes 6e/6f) and the merged H-bridge report.*

## Round 1

### Blockers

**B1. The H7's heartbeat can survive a chip reset, so "a reset always trips the chain" isn't true in hardware.** (§6, rows 1 and 3 and Honest limits; also the summary.)
- Text: line 105, "Then the M7's watchdog (IWDG1 …) resets the chip, and re-arming takes the button | … then the hardware chain on the reset". Line 107, "the pull-downs hold PWM low, and no heartbeat trips the chain". Line 119, "so a reset always means a stop".
- What's wrong: Draft6 block 6 makes the watchdog an SN74LVC1G123 *retriggerable* one-shot, retriggered by rising edges, at about 250 ms by default (jumper 150/250/500 ms). In row 1 the M4 is healthy and keeps toggling the heartbeat right up to the IWDG1 reset. An H7 reset plus reboot takes milliseconds to tens of milliseconds, so if the M4 starts toggling again soon after reset, the '123 never times out. Then K1 never drops, the latch never trips, and nothing forces the button. The ESP32 avoids this only because Firmware starts its heartbeat "~1.2 s or more after reset" (PinPlan, first conditions list). Nothing in the report or in Firmware's "later still" notes gives the M4 the same delay. Also, if the H7's heartbeat pin floats high or is pulled up through reset, the move to high-Z can itself make a rising edge that retriggers the '123.
- Fix: say that the hardware catches a reset **only if** the M4 holds off its first heartbeat edge for longer than the worst-case watchdog window after *any* reset. That's the 500 ms setting at +30%, about 650 ms (Draft6 change 6e), so roughly 1.2 s like the ESP32. Put a pull-down (never a pull-up) on the H7 side of the heartbeat net so a reset can't make a rising edge. Add "scope WDT_OK across an IWDG1 reset" to the bench tests. Firmware has to agree to the hold-off; until they do, list it as an open item.

**B2. The summary says the Owner's condition is "met in hardware", but section 6 now says the worst case isn't caught by hardware.** (Summary; §6 Honest limits.)
- Text: line 10, "is met in hardware … If the M4 stops for any reason, the chain trips and the wheels brake". Line 124, "We don't think it's needed, because the hardware chain already stops the robot whenever the M4's heartbeat stops."
- What's wrong: line 109 (from Firmware's "later still" notes, "the danger is faking a healthy M4") says a runaway M7 can toggle the heartbeat pin, refresh IWDG2 and rewrite the M4's timers, and that this is **not caught by hardware**. That's exactly the "something stupid" the Owner asked about. The hardware chain only covers the cases where the heartbeat stops. Line 124's reasoning for not needing two chips skips the one case two chips would fix. B1 also weakens "for any reason".
- Fix: summary: "Met in hardware for every failure that stops the M4 or resets the chip (given B1's fix). One case is firmware-only: a runaway M7 faking a healthy M4. Firmware has five layers against it (section 6). Only two separate chips would make that hardware-proof." Line 124: say the residual risk plainly and leave option E as the Owner's call, without "we don't think it's needed" resting on the heartbeat argument.

**B3. The report claims Firmware accepts a screwed module, which isn't in their notes.** (§11, §3 Option C.)
- Text: line 207, "They'd want the soldered H7 (or a screwed module) for driving outdoors, not a cable; option C's screwed module meets that." Line 59, "one more connector, which Firmware flagged."
- What's wrong: PinPlanFromFirmware "(later)" says only "for driving outdoors they want the soldered H7". "(or a screwed module)" and "meets that" are our words, not theirs. Our recommended option C is a plug-in module, so this is the one point where our recommendation and Firmware's stated preference differ, and the report hides it. "Which Firmware flagged" appears nowhere in the recorded notes. Line 3's "Firmware's view is included with their agreement" reads as if they signed off on the whole report.
- Fix: "Firmware wants the soldered H7 for driving outdoors. Option C uses a screwed plug-in module instead. We haven't asked whether that meets their condition; we'll ask before Draft7." Either source "Firmware flagged" or drop it. Line 3: "Firmware's view is summarized from their 2026-12-23 messages."

### Should-fix

**S1. §4, line 86: "On the M7, the worst case is a frozen screen or a dropped link."** Section 6 now says an M7 death stops the robot (row 1), and a runaway M7 could fake a healthy M4 (row 5). Fix: "On the M7, a crash stops the robot (section 6) instead of leaving a network stack on the motor core."

**S2. Mixed link fits can still let SPI feed a safety net.** (§7, line 128ff.) "Three-pad either/or footprints … both can't be fitted" protects each net on its own. But a mode change touches about 12 to 14 separate parts, and the ID strap and the H7's strap are separate again. One part in the wrong position can create the hazard Firmware named: the heartbeat net set to "ESP pin 4" while pin 4's own link goes to the H7's MISO. Then the M4's SPI DMA output, which keeps running while the M4 CPU is hung, drives the heartbeat. Or PWM_L set to "ESP 25" while 25 carries SPI clock. JLCPCB fits from the BOM, so the risk comes from BOM errors and rework. Fix: lay the footprints out so a single part per ESP pin picks *both* that pin's destination and the safety net's source wherever possible. Make each chip's mode strap part of the same link set. Add a continuity check for each mode to bring-up. Say what's left over.

**S3. A loose or chattering connector can fake heartbeat edges.** (§3 C line 59 "It fails safe if it shakes loose"; §6 row 4.) The '123 is retriggered by any rising edge. If the M4 stops with its heartbeat pin high and the socket or ribbon contact chatters under vibration, the pull-down and the bouncing contact make edges. Fix: list this under "not caught". Mitigations: the screws; heartbeat on two adjacent pins, or looped back to the M4; a minimum edge spacing on the watchdog side. Option D on the bench has the same exposure.

**S4. Row 2 (line 106): "The M4's PWM and heartbeat stop."** A stalled M4 core doesn't stop its timers. PWM carries on at the last duty until the chain trips, up to about 250 ms. Only a software-toggled heartbeat stops. Fix: "The M4's heartbeat stops; PWM may run on at the last duty until the chain trips." Also state the rule that the heartbeat is toggled by M4 code in the control loop, never by a timer, PWM or DMA (this also answers the "SPI faking a heartbeat" question).

**S5. Section 9 is missing Firmware's NRST/BOOT0 expander point.** Firmware ("later", Debug): "Draft6's expander pins for NRST and BOOT0 are gone (P4 is now REMOTE_START), so they need new homes", and NRST is firmware-driven too (pull low or input only). Line 163 lists "an expander line" for BOOT0 only and says nothing about NRST or the move. Fix: add both lines and note that they need new expander pins in Draft7. Also say which chip drives them in each mode.

**S6. The 2×5 clone header goes against the research note, and the Owner has several clones.** Line 159. H7DevBoardsAndDebug, header item 3: "do not mirror it (pinout varies, and it carries 3.3 V/5 V outputs…)". With 3.3 V and 5 V unconnected on our side, a clone with a *different* pinout could still put its 5 V on our SWDIO or NRST. Fix: say the research advised against this. Use a shrouded, keyed header labeled with the one pinout. Ask in question 3 whether all the Owner's clones share one pinout.

**S7. "Global sourcing from DigiKey" is stated as fact, and its lead time is missing.** Line 40 and Q5 (line 215). The Stm32h7Stock note says "JLCPCB assembly can't use DigiKey stock unless the Owner supplies the parts (consigned)". The cost note confirms only that a global-sourcing service exists: 9–15 days (another page says 9–20 business days), and "cannot be cancelled once paid". Future's 20-week lead also bears on it. Fix: label which distributors it reaches as unverified, and add the 9–20 days and the no-cancel term to Q5.

**S8. The schedule says "no added wait", but that isn't shown.** §10 line 188. If the module needs global sourcing (9–20 days), a 6-layer board, or through-hole headers and an RJ45 (THT is "SMT time + 1 day"), it can hold up a shared order. Fix: give the module's own lead-time range (estimate), and say to order it separately if it would delay the main board.

**S9. Option A's "Already drafted (Draft6)" is overstated.** §10 line 187. Draft6 block 13 has no Ethernet PHY or RJ45. It uses pin 13 for SPI, not 14, uses two-part select links rather than three-pad ones, and has a single 1.27 mm SWD header. Fix: "Partly drafted; needs the PHY, RJ45, new links and headers, about 1 day (estimate)." This keeps the A-versus-C comparison fair.

**S10. §1, line 18: "V2 | H7 M4 in charge (mode B); the ESP32 becomes the wireless bridge".** This is presented as decided. The ask moves the big screen to V2 and Ethernet to a future computer, but who drives in V2 is the Owner's call. Fix: "Likely V2 (Owner's call)".

**S11. §1, line 23: "Firmware notes that 30 fps with partial redraws looks the same as 60."** Firmware wrote: "30 fps with partial redraws is fine for status and map screens." Fix: quote that.

**S12. The module's power source and parked current aren't stated.** Section 3 C says the module carries its own 3.3 V supply but not which rail feeds it. An unprogrammed H745 plus the PHY still draws current, and the H-bridge report (line 105) holds the parking budget only if nothing on the main board's always-on 3.3 V feeds another board. Unpowered-module back-feed through the SPI lines and the CS pull-up also needs a line. Fix: name the feed (for example the switched peripheral rail), give a parked-current estimate, and add a back-feed note for the socket lines.

### Nits

- **Line 8:** "no stock of any leaded (LQFP) dual-core H7". The table shows the H745IIT3 at 1 piece. Say "none in useful numbers".
- **Line 39:** "No dual-core H7 comes in LQFP100." The stock note says this comes from LCSC alternates and its own knowledge; ST's package matrix timed out. Label it.
- **Line 10:** "the safety chain the ESP32 drives today". It's V1's design, not today's robot. Say "drives in V1".
- **Line 106:** "the drivers brake, then sleep". Brake-then-coast is still a joint recommendation awaiting the Owner's yes (H-bridge report §4). Add "(if the Owner approves brake-then-coast)".
- **Line 90:** "A 10 kΩ pull-up on CS … keeps it idle while the ESP32 resets or flashes." GPIO14 can toggle at ESP32 boot (Firmware's original pin plan lists it as "boot PWM"; the H-bridge report line 128 says it "may toggle at boot"). Say that the CRC and sequence number reject any frames this causes.
- **Line 59 vs line 56:** "a ground on every other pin" vs "a ground beside each fast line". Pick one. Ground on every other pin leaves about 20 signal pins for roughly 18 needed plus power, with little spare for V2.
- **Line 130:** "about 12" nets. The list adds up to 14 if 25, 33, 4 and 14 count separately. Make it match.
- **Line 158:** "the Nucleo order … fitted". Firmware says "check the order against the manual", and Q6 is there to confirm CN4. Add "(order to confirm, Q6)". "Its CN4 cable": a Nucleo-64 comes with no such cable. Say "a 6-wire female-to-female lead, pin for pin". Research also flags SB12 for an external NRST.
- **Line 160:** the 1.27 mm header "fitted". Firmware and the research both say footprint only, and none of the Owner's probes mates with it without buying a cable. Make it footprint only, or say why it's fitted.
- **Line 166:** the ESP-Prog is a probe the Owner doesn't own; buying one is their call. "JTAG pins (12–15) are all in use": 12 is off-limits (strap) rather than in use. Also tell the Owner that a Nucleo's ST-LINK serial port works with J_UART0 plus the EN and IO0 buttons, so their own tools cover the ESP32 side too.
- **Line 11 vs line 176:** Nucleo-144 is "most likely can't" in one place and "can't, per ST staff" in the other. The source is an ST community best answer plus a user report. Use one wording.
- **Unlabeled estimates:** the module's "about 50×60 mm", "at a few MHz", §8's Freerouting remark, and the "$27" LQFP chip price in §10 (LCSC price with 0 in stock; the global-sourcing price is unknown). Line 3 promises estimates are labeled.
- **Section 5, line 97:** "31 ms" assumes Firmware's 40 MHz SPI clock. Say so.
- **Section 10, line 188:** "Ordered with the main board". Make it "if the Owner orders it with the main board". The TC2030 cable and the 40-way ribbon are purchases too: "Owner's call".
- **Section 10:** the module's fees leave out the THT charge ($3.58 plus about $0.017 per joint) for the 2×20 headers and the RJ45. Ball-grid on Economic assembly is unverified; assume Standard.
- **Question 6:** the H745I-DISCO manual only applies if question 1's answer is that board. Make it depend on question 1. Consider adding UM2408 (Nucleo-144, for question 4) and the research's UM2840 dual-core safety manual and AN5557, which bear directly on the Owner's condition.
- **Line 91:** "ST's downloads ask for a myST login or email". This isn't in any research note. Source it or soften it.
- **Option D:** the ribbon ties the robot's ground to the laptop's USB ground. The main board's pull-ups can also back-feed an unpowered discovery board. Add a line to the adapter conditions.
- **New firmware bullet (b3630dc):** a power-up (hardware) IWDG1 keeps running while a debugger halts the core unless the debug freeze bit is set. Say so for bench work.
- **Rules:** no "autonomous" anywhere, American spelling throughout, and nothing implies an order or install without the Owner's yes. All three pass.

### What checks out

The LCSC stock and price table matches the stock note. So do the 0.8 mm TFBGA pitch (two sources), the JLCPCB via and track limits, the published assembly fees, and the PHY and RJ45 part numbers. Firmware's core split, mailbox, SPI pins, CS pull-up, three-pad links, whole-chip resets, TFT pins, discovery-board conditions and the b3630dc M7-failure design all match PinPlanFromFirmware. The b3630dc row 5 is honest: it says hardware doesn't catch it and that the MPU doesn't cover DMA. The watchdog's "about 250 ms by default" matches Draft6 block 6. Section 6's honest limits match the research's section 7. Question numbering (1–6) and option letters (A–E) are consistent.

### Verdict

**Another round.** B1 and B2 change how the Owner's condition is answered, and B3 misstates Firmware's position on the recommended option. After the restructure, please send the new page back with these fixed. The diagram and the lead table will need the same wording, especially the "met in hardware" claim.

## Round 2

*Independent checker (Opus, high effort), 2026-12-23. Reviewed `Reports/2026-12-23-ControllerArchitecture.md` and its figure at 8a42ed2, then the follow-up commit cf7037d (Firmware agreed the ST-derived items). Read with `git show` and `git diff b3630dc cf7037d` only. No checkout, no repo edits. Line numbers are from cf7037d (they match 8a42ed2 above line 238).*

*Sources checked: PinPlanFromFirmware ("evening" and "late" sections), Stm32h7DocsChecked-2026-12-23 (with its ST page references), HouseStyle "Reports: diagrams first", and Draft6's spec on `V1SchematicDraft` (power rails table, blocks 5, 6, 13, changes 6d/6e and the Start-set latch).*

### Round 1 findings

| Finding | Status | Note |
|---|---|---|
| B1 reset gap | **Fixed** | Stretcher on NRST, Firmware's agreed 1.2 s hold-off, heartbeat pull-down, scope test. See new S3/S4 on how the stretcher clears and the NRST capacitor |
| B2 "met in hardware" | **Fixed** | Page 1 splits "in hardware" and "not in hardware"; E is left as the Owner's call |
| B3 Firmware and the screwed module | **Fixed** | Firmware's "evening" item 3 now accepts it; conditions match |
| S1 "worst case is a frozen screen" | Fixed | |
| S2 mixed link fits | Fixed | |
| S3 chattering contact | Fixed | Listed as not caught. (In practice IWDG2 resets the chip within about 110 ms of an M4 stall and the stretcher drops K1, so this case is narrower than the row says; optional to mention) |
| S4 M4 stall and PWM | Fixed | |
| S5 NRST/BOOT0 expander | **Partly** | Lines added (E, line 167), but not who drives them in each mode; see S6 below |
| S6 clone 2×5 header | **Partly** | Now fitted only if the clones share one pinout (good). Still no shrouded, keyed header or one-pinout label, and no note that the research advised against mirroring |
| S7 global sourcing | Fixed | |
| S8 "no added wait" | Fixed | |
| S9 option A "already drafted" | Fixed | |
| S10 V2 who drives | Fixed | |
| S11 30 fps quote | Fixed | |
| S12 module supply and back-feed | **Fixed as asked, but the rail named breaks mode B**: see B4 |
| Nits | Mostly fixed | Still open: GPIO14 boot toggling vs the CS pull-up (line 116); "31 ms" without "at 40 MHz" (line 182); "JTAG pins (12–15) are all in use" (12 is a strap, line 207); Nucleo-144 "likely don't" (Q4) vs "ST staff say it can't" (line 212); unlabeled "about 50×60 mm", "a few MHz" and the Freerouting remark; the RJ45 is through-hole too and ball-grid on Economic assembly is unverified (Appendix I); option D still doesn't mention the laptop's USB ground tying to the robot's |

### Blockers

**B4. The module's supply as written can never come on in mode B, and its power-up would trip the chain if it did.** (Appendix B, line 63: "its own 3.3 V supply, fed from a switched 24 V that's off when the robot is parked".)
- The only switched 24 V in Draft6 is SW_24V, and the rails table says it's "on only while the latch is set (CHAIN_K live) AND MOTOR_BUS is up", at least 1.2 s after arming (6e).
- In mode B the heartbeat comes from the M4. Draft6's Start pulse is ANDed with WDT_OK (block 6), so K1 can't arm until the heartbeat is running. With the module fed from SW_24V there's no heartbeat before arming, so mode B can never arm.
- Even if it did arm, the H7's power-on reset pulses NRST, the stretcher drops K1, SW_24V drops, and the module loses power again.
- Fix: feed the module from a rail that's on **before** arming and off when parked: for example the module buck's enable from an ESP32-owned output (PERIPH_EN or a new expander pin), which stays with the always-on ESP32 in **both** modes, since the M4 can't switch on its own supply. State the order: module on, H7 boots, 1.2 s hold-off, heartbeat runs, then Start can arm. Recheck the parked-drain claim against whatever rail is chosen.

### Should-fix

**S1. Failure table row 2 overclaims "Hardware".** (Line 125.) "The M7 … rewrites clocks, voltage or flash settings" → "Hardware: the heartbeat stops". That holds only if the M4 stalls. Wrong wait states, VOS or clocks can also leave the M4 running wrongly, with its heartbeat still going. ST's note says "stall or misbehave", and Firmware's "late" item 3 says only that it "can still stall". Fix: "If the M4 stalls: hardware (heartbeat). If it keeps running on bad settings: the M4's per-tick clock and VOS checks (firmware only, as in the last row)."

**S2. Appendix C contradicts appendix D and ST on halting the M4.** Line 108 says the TIM1/TIM8 outputs "go off when a debugger halts the M4". Line 147 and the ST check (RM p3362) say ST promises that only for an M7 halt; for an M4 halt the RM says only "frozen". Fix line 108: "TIM1 and TIM8, whose outputs ST says go off when the M7 is halted (bench-test an M4 halt)".

**S3. Say how the stretcher clears, and what it does in mode A or with no module.** (Line 126; Appendix E.)
- "Edge-triggered, latching" with no clear named could read as latched until Start. Start is gated by WDT_OK, so that would be circular. Draft6 doesn't need it to latch: its Start-set latch (ARMED_L, cleared when K1_ON dips) already keeps the board disarmed until the next Start. Fix: "captures the 20 µs pulse and holds the watchdog gate off for a fixed time after NRST goes high, longer than K1's drop-out; Draft6's Start latch then holds the stop."
- In mode A (V1, with the H7 fitted and Firmware maybe trying code on it), every H7 reset would stop a robot the H7 isn't driving. And with no module, the NRST net floats into the stretcher. Fix: make the stretcher's output part of the mode-B link set, and give the main board's NRST net a defined idle level, with its back-feed into an unpowered module checked like the other lines.

**S4. The 20 µs NRST pulse versus the 100 nF on NRST.** (Line 126 and Appendix H line 204, "Reset button (NRST, 100 nF)".) The ST check lists it as **not settled**: ST gives no pull-down strength, so a 20 µs internal pulse may not pull 100 nF to a valid low. The RM allows 10–100 nF. Fix: add the caveat to row 3, plan 10 nF (or scope both), and keep "scope NRST on a software reset" in the bench tests. Until then the 1.2 s hold-off is the layer that's sure.

**S5. The figure overclaims.** It's the first thing the Owner sees.
- "M7 core … never touches the motors" is the design intent, not a hardware fact. Page 1 itself says nothing walls the cores apart, and Firmware's "late" item 5 says a runaway M7 can reset the M4's timer through the RCC. Say "no motor job" or "motor commands don't pass through it".
- The key box says "If the driver goes quiet or the H7 resets: the chain trips". "Driver" reads as the H-bridge driver; say "the chip in charge". Add one line: "Not hardware-proof: a runaway M7 faking a healthy M4 (see text)".
- Optional: draw the NRST-to-chain line, since "H7 resets → chain trips" depends on it.

**S6. Who drives the H7's NRST and BOOT0 in mode B.** (Line 167.) The TCA9535 is on the safety I²C bus, which moves to the M4 in mode B (line 109). Then the H7 holds its own reset and BOOT0 lines, and the ESP32 can't reset or recover a hung or bricked H7. Say which chip owns them in each mode. A recommendation: keep them with the ESP32, like the module's power enable in B4.

**S7. The 2×20 pin budget doesn't fit "a ground on every other pin".** (Line 57.) That leaves 20 non-ground pins. Mode B needs about 18 signals: PWM ×2, heartbeat, I²C ×2, five inputs, SPI ×4, NRST, BOOT0 and two PWM read-backs. Add the supply feed (B4) and an enable, and there are no spares, while line 68 says V2 should reuse the same socket. Firmware asked for "several ground pins spread along the header", not every other pin. Fix: give a pin count, or use "a ground beside each fast line" and leave spares for V2.

**S8. House style: page 1 has no numbers, and Q5 has no recommendation.** The house style asks for "the numbers that matter" on page 1 and a recommendation with each question. Add a cost/time column to the option table (from Appendix I: for example C "about $40–130 for 5, 1–2 days' design"; A "chips 9–20 days if bought in"). Give Q5 a pick, for example "ball-grid on a 6-layer module if no LQFP by Draft7".

### Nits

- **Line 126 (cf7037d):** "which the rows above catch". The M4 case is the "M4 stalls" row, which is below. Firmware's wording was "item 1 (M7) or IWDG2 plus the chain (M4)". Also, "Without it" now has no clear antecedent after the new sentence; say "Without the option bytes".
- **Line 107:** "100 ms, shorter than the chain's shortest 150 ms setting, so a stalled M4 resets the chip first". With LSI ±10% and the '123's spread (Draft6 6d, not yet stated) that's not guaranteed at 150 ms. Either outcome is safe; say "usually first".
- **Line 139:** erratum 2.3.7 applies at VOS0 **or VOS1**, not only 480 MHz, so the DISCO at 400 MHz is affected too.
- **Line 138:** the window watchdogs **default** to one core; say "default to one core and must be set to whole-chip".
- **Line 199:** UM1724 covers only MB1136 Nucleo-64 boards. Add "if yours is an MB1136 (Q4)".
- **Line 201:** "Footprint (fit if room)" is ambiguous; Firmware asked for the footprint. Say "Footprint, if room".
- **Appendix B, D adapter:** add "leave the DISCO's Arduino 3V3 and 5V pins unconnected" (ST check, §6) and note it needs its own firmware build (direct-SMPS setting).
- **Line 66:** series resistors into the module plus ≤10 kΩ PWM pull-downs form a divider; keep the series value small (for example ≤1 kΩ) so the high level stays valid.
- **Appendix D:** Firmware named "a loose ground" as "the one to design out"; add a row, or a line under the loose-pin rows.
- **Q6** isn't a question. Make it a note under the list.
- **Lines 32, 51:** "cancelled" → "canceled" (American). And "9–20 days" is business days on one JLCPCB page; say so.
- **Line 7:** "The H7 is fitted" while the pick is a plug-in module. Say whether V1 ships with the module plugged in or just the socket.
- **Appendix J (cf7037d):** the new list matches Firmware's "late" section, items 1–5. Firmware's own caveat in item 5 ("a runaway M7 can reset the timer via the RCC") could go into the last row of Appendix D for completeness.

### What checks out

- **Against ST's documents:** whole-chip IWDG and software resets, no supported one-core reset, the WWDG erratum 2.3.1, the 20 µs NRST pulse, the Standby exceptions and the option-byte fix, FLITFEN and the D1 flash path, the M4 lockup to break (with "bench-test" kept), CoU_14, the debug freeze bits surviving every reset but power-off, the LDO-only wiring, VOS0 needing the LDO, revision V, the RMII erratum, the DISCO pins and SMPS limit, and the Nucleo CN4 order with SB12 and SWO. All are stated correctly, with the open points marked "to bench-test" or "to confirm".
- **Against Firmware:** the hold-off, the code-only heartbeat, IWDG2 at about 100 ms, TIM1/TIM8, the screwed module and its conditions, the loose-pin cases, and the cf7037d "agreed" labels (including the per-domain option bytes) all match their "evening" and "late" sections. Nothing is labeled agreed that they didn't agree.
- **Page 1 against the appendices:** the uncaught cases (runaway M7, one loose PWM pin) match Appendix D. The chattering contact is only in D, which is fine given "Appendix D has every case".
- **House style:** a figure and one table lead. Page 1 is about one and a half phone pages. Detail is in appendices A–J. No "autonomous". American spelling, apart from "cancelled".

### Verdict

**Another round, a short one.** B4 is a real design conflict: the named supply would leave mode B unable to arm. S1–S4 touch the safety wording in Appendix D. These need a recheck, but only B4, S1–S6 and the figure. The rest (S7, S8 and the nits) can land with them without a separate look.

## Round 3

*Independent checker (Opus, high effort), 2026-12-23. Scope: the round 2 findings and anything new in the fix commit 3cfd280 (`git diff cf7037d 3cfd280`, plus the full page and figure at 3cfd280). Read with `git show` and `git diff` only. No checkout, no repo edits. The figure was rendered to a PNG in the scratchpad to check the layout. Line numbers are from 3cfd280.*

### Round 2 findings

| Finding | Status | Note |
|---|---|---|
| B4 module supply | **Fixed** | Line 65: fed from the battery side before the contactor through an ESP32-switched load switch, in both modes; the reason SW_24V can't work is stated. Line 66 gives the mode-B order (power, boot, 1.2 s hold-off, heartbeat, then Start), and the power-on stretcher trip happens before arming. Parked drain rechecked against the new rail. Small nits below |
| S1 row 2 overclaim | **Fixed** | Line 128 splits "if the M4 stalls" (hardware) from "keeps running on bad settings" (firmware only). Nit: the checks named are "clock and timer settings"; the row's own cause includes voltage and flash settings |
| S2 M4 halt | **Fixed** | Line 111 now matches line 151 and the RM: ST promises outputs off only on an M7 halt |
| S3 stretcher clear, mode A, no module | **Fixed** | Line 129: a one-shot for a fixed time longer than K1's drop-out, then the chain's latch holds the stop. Gated to mode B through the mode links, with a main-board pull-up idling its input in mode A or with no module. Two nits below (the link isn't in Appendix E's list; the pull-up's back-feed) |
| S4 NRST capacitor | **Fixed** | 10 nF planned, both scoped, the 1.2 s hold-off named as "the one that's sure"; Appendix H line 208 matches |
| S5 figure | **Partly** | "No motor code (design rule)", "if the motor code stops", and the not-caught line are all in, and the box still fits (checked in a render). But "Motor commands never pass through the M7" is wrong for the Linux path, and I suggested that wording in round 2; see N1 |
| S6 NRST/BOOT0 owner | **Fixed** | Line 171: ESP32-owned in both modes. Nit below on the "if" |
| S7 pin budget | **Fixed** | Line 59: 18 signals + 4 power + 8 spread grounds + about 10 spare = 40, labeled an estimate. "Every other pin" is gone from lines 59 and 136 |
| S8 page-1 numbers, Q5 | **Fixed** | A cost column on page 1 that matches Appendix I; Q5 recommends the ball-grid module if there's no leaded stock by Draft7 |
| Nit: "rows above", "Without it" | Fixed | Line 129. "Without the stretcher" is the right antecedent; my "option bytes" suggestion was wrong |
| Nit: IWDG "usually first" | Fixed | |
| Nit: erratum 2.3.7 VOS0/VOS1 | Fixed | |
| Nit: WWDG default | Fixed | |
| Nit: UM1724 MB1136 | Fixed | |
| Nit: Cortex footprint | Fixed | |
| Nit: DISCO 3V3/5V and own build | Fixed | Line 89, with the laptop ground too |
| Nit: series resistor size | Fixed | 100–330 Ω |
| Nit: loose ground row | Fixed | Line 137 |
| Nit: Q6 as a note | **Partly** | Now a note, but line 35 has no blank line before it, so Markdown runs it into item 5 |
| Nit: "canceled"; "9–20 days" business days | **Partly** | Spelling fixed. "Business days" still missing on lines 13, 34, 53 and Appendix I |
| Nit: line 7 "The H7 is fitted" | **Not fixed** | Line 7 still says the H7 is fitted, while line 70 now says the module goes on the development robot only. Say "the module socket is fitted; the module goes on the development robot only" |
| Nit: RCC caveat in the last row of D | Not done | It was optional |
| Older nits: GPIO14, 31 ms, JTAG pins, Nucleo-144, sizes and MHz labeled, RJ45 and Economic assembly, laptop ground | Fixed | Still unlabeled: the Freerouting remark (line 194). Tiny |
| Round 1 S6, clone 2×5 header | Still partly | Line 204 is unchanged: no shrouded, keyed header or one-pinout label. Not blocking |

### Firmware agreement

Nothing in 3cfd280 claims Firmware agreed to the three new items: the module power order (lines 65–66), the stretcher as a one-shot gated to mode B (line 129), and the ESP32-owned NRST/BOOT0 (line 171). The "(agreed)" labels on line 129 are on the option bytes and the 1.2 s hold-off, which Firmware did agree.

Two things could still mislead; see N2. Appendix J line 240 lists "the NRST stretcher" as agreed, but what Firmware agreed was the earlier latching stretcher, not this one. And the page never says these three items are with Firmware now.

### New findings

**N1 (should-fix). Linux commands do pass through the M7.** Page 1 line 22 and the figure's key box say "motor commands never pass through the M7". But line 116 says "Linux commands are checked on the M7 and passed through the same mailbox", and line 127 has the M4 stopping "whoever is driving". The figure itself draws Linux → Ethernet → M7 → mailbox → M4. So once Linux drives, a runaway M7 could pass wrong but plausible drive commands. That's the same uncaught case as the last row of D, but page 1 presents it as a hardware guarantee. I proposed this wording in round 2 (S5) and missed it. Fix:
- Line 22: "The controller's commands go straight from the ESP32 to the M4 and never pass through the M7. Commands from the Linux computer (future) do pass through it. The M4 checks them and stops if they go quiet, but a runaway M7 could pass wrong ones; that isn't caught in hardware (see below)."
- Figure: "Controller commands never pass through the M7."
- Appendix D, last row: add "or forwards bad Linux commands" to what the runaway M7 can do.

**N2 (should-fix). Mark what's still with Firmware.** Appendix J (lines 239–243) lists agreed items, and "the NRST stretcher" there now covers a design that has changed. Add a short list: "Sent to Firmware 2026-12-23, awaiting their answer: the module's power order and ESP32-switched supply; the stretcher as a one-shot enabled only in mode B; NRST and BOOT0 owned by the ESP32 in both modes." Change line 240 to "the NRST stretcher (the earlier latching form; the one-shot is with them now)" or similar. Firmware owns pins and interfaces (team CLAUDE.md), so this matters more than a nit.

### New nits

- **B4 follow-on, line 65:** name the load-switch enable's default state. If it's pulled off, an ESP32 reboot in mode B cuts the module and stops the robot. That's safe, but the Owner should know. Also, "adds nothing to the parked drain" should be "adds only the switch's leakage".
- **B4 follow-on, line 66:** the order needs the stretcher's fixed time to be shorter than the 1.2 s hold-off, or Start has to wait longer. State it, or let Draft7 set it.
- **S3 follow-on, Appendix E lines 161–166:** the stretcher's mode-B link isn't in the list of switched nets. Add it, so the continuity check covers it.
- **S3 follow-on:** the main-board pull-up on NRST is a pull-up, not a driven line, so a series resistor doesn't limit its back-feed into an off module. Name it in the Draft7 back-feed check, with a weak value (for example 100 kΩ, about 33 µA at most).
- **S6 follow-on, line 171:** the "if" isn't needed. Line 112 already gives the safety I²C bus to the M4 in mode B, so NRST and BOOT0 go to ESP32 pins or an ESP-owned expander. Count them with the module's power enable: three ESP32-owned lines Draft7 must find, on an ESP32 whose spare pins are scarce (line 211).
- **Figure key box:** "or the H7 resets: the chain trips" now holds in mode B only, since the stretcher is gated. For example: "If the motor code stops, or (mode B) the H7 resets".
- **Appendix J line 242:** "TIM1 or TIM8" vs line 111 "TIM1 and TIM8". Pick one; "and" matches the two PWM sides and the DISCO pins.

### Verdict

**Pass after fixes.** B4 is properly fixed and the safety wording in Appendix D (S1–S4) is now right. N1 and N2 are wording fixes, not design changes. The lead can confirm them against this list without another checker round, unless Firmware's answer changes the power order, the stretcher or the NRST/BOOT0 owner. In that case, recheck the lines involved.

## Round 4 (3ad134e)

*Independent checker (Opus, high effort), 2026-12-23. Scope: commit 3ad134e on ArchitectureFirmwareAnswers (`git diff master 3ad134e -- Reports/2026-12-23-ControllerArchitecture.md`, 6 lines changed), read against the full page at 3ad134e. Source: PinPlanFromFirmware, "2026-12-23 (night)", under "Module power and NRST". Read with `git show` and `git diff` only. No checkout, no repo edits. Line numbers are from 3ad134e.*

### Against Firmware's words

| Page claim | Firmware (night) | Match |
|---|---|---|
| Line 67: enable on an always-powered, ESP32-owned expander with a pull-down; module off at battery connect | Item 1: "an expander the ESP32 owns in both modes, on the always-on 3.3 V, with a pull-down to off" | Yes |
| Line 67: an ESP32 crash in mode B leaves the module powered; the M4 sees the link go quiet and ramps to a stop | Item 1, nearly word for word | Yes |
| Line 67: power-cycle to recover a hung H7, with the robot stopped | Item 1: "only with the robot stopped, and needs no back-feed into the module" | Yes. The back-feed condition isn't repeated here, but line 71's back-feed check covers it |
| Line 174: NRST and BOOT0 ESP32-owned in both modes (agreed) | Item 3: agreed | Yes. Firmware also said "used only with the robot stopped"; the page says "always" (nit below) |
| Line 174: a small third expander on the ESP32's own I²C segment, labeled "Firmware's preference; no extra module-header pins" | Item 3: preference (a); (b) needs four more header pins | Yes, and correctly labeled a preference |
| Lines 255–258 (Appendix J): module power with pull-down and the power-up order; one-shot gated to mode B with 10 nF; ESP32 ownership on a third expander | Items 1–3 | Yes. Item 2 agreed "10 nF and scoping both values", and the page already scopes both (line 131) |
| Line 286: three round-2 items agreed afterwards | Items 1–3 | Yes |

Nothing is called agreed that Firmware didn't agree. The third expander is Firmware's own proposal, not something they agreed to; line 174 labels it right, and listing it under "Agreed" in J is fair, since ElectricalTeam adopts it on line 174.

### Consistency after the change

- **Mode-B power order (line 68):** still right. The ESP32 powers the module, the H7 boots, the 1.2 s hold-off passes, then the heartbeat starts, and Start arms last. The third expander changes where the enable sits, not the order. Round 3's nit is fixed: row 3 (line 131) now makes the one-shot "shorter than the 1.2 s hold-off".
- **Parked drain (line 67):** "adds only the switch's leakage" is now slightly short, because the third expander is always powered too. That's a few µA of quiescent current, and nothing flows through the pull-down while the pin is low. Nit.
- **Failure table (Appendix D):** no row is now wrong. But the ESP32-crash case has no row, and its catch has moved from hardware to firmware (S1).
- **ESP32 crash case:** the old text (an ESP32 reboot cuts the module, so the chain stops the robot) is gone from line 67, and nothing else on the page or in the figure relied on it (checked: no other "reboot" or ESP32-crash claim, and the figure's key box speaks only of the M4 and the H7).
- **Appendix E, line 174:** contradicts itself. See S2.

### Findings

**S1 (should-fix). An ESP32 crash in mode B is now caught by firmware only. Say so in Appendix D, and settle the restart with Firmware.**
- Before this commit, an ESP32 reboot (including its own watchdog's reboot after a hang) cut the module. The heartbeat then stopped, and the chain tripped in hardware, latched until Start. Now the module stays powered, the M4 stays healthy and keeps its heartbeat going, and **the chain stays armed**. The only stop is the M4's command timeout (about 100 ms, line 117): firmware. That's a reasonable design, since in mode B the ESP32 is just a command source, like a radio dropout, and Firmware agreed it. The hardware stops that don't depend on the ESP32 (the e-stop, and the radio stop if fitted) still work. But the controller's B button doesn't, since it comes in through the ESP32. Appendix D "has every case" (line 28), so add a row, for example: "The ESP32 crashes or reboots (mode B) | The module stays powered and the chain stays armed; commands stop | **Firmware only:** the M4's command timeout ramps to a stop. Not hardware. The e-stop (and the radio stop, if fitted) still work; the controller's B button doesn't."
- **Two points to send to Firmware (mark them pending, not agreed):**
  - **Restart.** With the chain still armed, drive could resume without Start at the robot once the ESP32 comes back and the controller reconnects, perhaps with the trigger held. Before, the chain's latch forced a Start. Ask that a lost link latch in the M4 until Start at the robot (as they already do for nFAULT), or at least until a neutral command.
  - **Freshness.** "The link goes quiet" must also cover a stuck ESP32. On a dual-core ESP32, a hung command task while the SPI sender keeps re-sending the last valid frame would pass the checksum (line 121). Ask for a frame counter that the producing task advances each tick, like the M7 mailbox counter (line 129) and the code-only heartbeat rule (line 111), with a repeated counter counting as quiet.
- No other new safety gap. A crashed ESP32 leaves NRST as an input and BOOT0 held. If it crashes holding NRST low, the H7 stays in reset with no heartbeat, which is the safe side.

**S2 (should-fix). Line 174 contradicts itself.** It still says "Draft7 places them, likely on the TCA9535", then that they go on a third expander because the TCA9535 moves to the M4. Drop "likely on the TCA9535" (for example: "Draft7 places them on a small third expander; see below").

### Nits

- **Line 174, "so the ESP32 can always reset or recover a hung H7":** Firmware's condition is "used only with the robot stopped". Add it, as line 67 does for the power cycle. Also, BOOT0 is "high or an input" (Firmware); one clause would do.
- **Line 67, "the expander holds its outputs":** that's true only if the part has no reset pin tied to the ESP32's reset, and the ESP32's boot code reads and keeps the enable rather than rewriting it low (Draft6's TCA9534 practice is to rewrite every register on each poll). Otherwise a reboot cuts the module. That's also safe, but it's the opposite of what line 67 says. For Draft7: pick a part with no internal pull-ups (some, like the PCA9554 and TCA9555, have about 100 kΩ, which would fight a weak pull-down) and with outputs that power up as inputs. The TCA953x power up with the output register at 1, so the NRST pin must only ever be set as an output after a 0 is written. Line 174's rule covers that in words.
- **Line 174, "the ESP32's own I²C segment":** the page doesn't define it yet. Say it's on the ESP32 side of the mode links (pins 21/22, with its own pull-ups on the always-on 3.3 V), so in mode B the links take the safety pair away but not this segment. Draft7 should check the address against the safety bus's devices, since in mode A they share one bus.
- **Line 67, parked drain:** "adds only the switch's leakage and the third expander's standby current (a few µA)".
- **Line 243:** "an NRST stretcher (agreed in its earlier latching form)" can now say "superseded by the one-shot below".
- **Lines 281–286, "What's checked":** update to four rounds, and replace "a later commit" with 3ad134e and this round.

### Verdict

**Pass after fixes.** The diff matches Firmware's words, and nothing is overclaimed. The power order, the stretcher row and the parked drain stay consistent, apart from the small drain nit. The ESP32-crash change is a deliberate trade that Firmware agreed, not a hidden hole. But it moves that case from a hardware stop to a firmware stop, so it needs a row in Appendix D (S1). The restart and frame-freshness points go to Firmware as pending items. With S1 and S2 in, the lead can confirm the rest against this list without another checker round, unless Firmware's answer on restart or freshness changes the design.

## Round 5 (0b58c1e)

*Independent checker (Opus, high effort), 2026-12-23. Scope: commit 0b58c1e on ArchitectureEsp32Crash (`git diff master...0b58c1e -- Reports/2026-12-23-ControllerArchitecture.md`, 3 lines changed: the ESP32-crash row in appendix D, a line in appendix J, and "What's checked"), read against the full page at 0b58c1e. Source: PinPlanFromFirmware, "2026-12-23 (night, last)". Read with `git show` and `git diff` only. No checkout, no repo edits. Line numbers are from 0b58c1e.*

### Against Firmware's words

| Page claim (line 135, unless noted) | Firmware (night, last) | Match |
|---|---|---|
| After about 100 ms with no good frame, the M4 ramps to a stop, then withholds the heartbeat, so K1 drops | Item 1, word for word | Yes |
| Only Start at the robot re-arms (agreed) | Item 1: "only Start at the robot re-arms" | Yes |
| Each frame's counter is advanced by the ESP32's control task every tick | Item 2: "advanced by the ESP32's control task each tick, never by the SPI driver or DMA" | Yes |
| A hung task re-sending its last frame counts as quiet (agreed) | Item 2: "a repeat, a step back or a big jump counts as no frame" | Yes |
| "...or a rebooted ESP32, counts as quiet" (credited to the counter) | Item 1's backup: after a reboot the frames say "just booted" until the M4 confirms a re-arm, and the M4 treats that like a lost link | **Partly.** The outcome is right, but Firmware's mechanism for a reboot is the 100 ms timeout plus the "just booted" flag, not the counter. See S1 |
| Line 260 (appendix J): the latch until Start, and a per-tick frame counter set by the control task | Items 1 and 2 | Yes |
| Line 289: two round-4 items were then agreed by Firmware | "yes to both" | Yes |

Nothing is called agreed that Firmware didn't agree.

### What catches it

The sequence is right: firmware first (the M4's timeout and ramp), then hardware (the heartbeat timer drops K1 and the chain's latch holds the stop until Start), once the M4 withholds the heartbeat. The ramp finishes before the heartbeat is withheld, so K1 drops with the wheels already stopped. One thing the label doesn't say: the hardware step here acts on the M4's decision. Unlike the M4-stall row, there's no hardware path that trips on its own if the M4 is healthy but its link-loss code is wrong. That's the same pattern as the M7-hang row ("Firmware first, then hardware on the reset"), so the page is consistent with itself, but a few words would make it plain (nit below). The e-stop, and the radio stop if fitted, are the only stops independent of the M4 in this case, and the page says so, apart from S2.

### Consistency after the change

- **Line 67** ("the M4 sees the link go quiet and ramps to a stop") and **line 117** ("with no valid command for about 100 ms, it ramps to a stop") are still true but now stop short: in mode B the M4 also drops K1 and latches until Start. Not wrong; nit.
- **Line 68 (mode-B power-up order):** consistent. After an ESP32 reboot, K1 is already down and the "just booted" frames keep it down until Start, which is the same order as a fresh power-up.
- **Line 22, line 120:** unaffected. The ESP32 still feeds no heartbeat; the M4 does.
- **Appendix J, line 256–260:** the new bullet sits under "Firmware's answers to our checker's round 2", but it answers round 4. And the bullet before it ends with a full stop while the new one starts in lower case.
- **Bluetooth-controller loss** (ESP32 alive, frames marked "controller lost"): Firmware keeps today's rule, ramp to stop and resume after reconnect with the triggers released, no Start. The page has no line on it, so a reader could take row 135's "only Start re-arms" to cover every controller dropout. Nit below.
- **No other row or the figure** relied on the old "pending" wording (checked: "radio", "Bluetooth", "reboot", "quiet", "counter", "Start at").

### Findings

**S1 (should-fix). Line 135 credits the counter with catching a reboot.** Firmware's reboot catch is the lost link itself (about 100 ms without a good frame) plus the backup flag: frames say "just booted" until the M4 confirms a re-arm, and the M4 treats that as a lost link. Suggested: "Each frame's counter is advanced by the ESP32's control task every tick, so a hung task re-sending its last frame counts as quiet; after a reboot, the ESP32's frames say "just booted" until the M4 confirms a re-arm, which the M4 treats as a lost link (both agreed)."

**S2 (should-fix). Line 135, "the radio stop work throughout":** the radio stop isn't fitted; you deferred it ("Later. The board has the plug either way", OwnerQuestions #12). Say "the radio stop, if fitted", as round 4 suggested.

### Nits

- **Line 135, "Firmware first, then hardware":** say "Firmware, then the chain on the M4's command", so it's clear the hardware step isn't an independent backstop here.
- **Line 135, "What happens":** "the chain stays armed" reads oddly next to "K1 drops"; "the chain stays armed at first".
- **Line 135, add one clause on a lost Bluetooth controller (ESP32 alive):** the M4 ramps to a stop and resumes after reconnect with the triggers released, no Start needed (Firmware's existing rule). Firmware also sets the Bluetooth supervision timeout under 1 s, so that case can take up to about 1 s to be noticed.
- **Lines 67 and 117:** add "then drops the chain until Start (appendix D)" in mode B.
- **Line 256–260:** move the new bullet under its own lead-in ("Agreed after round 4:"), or change the heading to cover rounds 2 and 4; fix the full stop and capital.
- **Line 260 wording:** "...until Start at the robot; and a frame counter the ESP32's control task advances every tick, with a repeat, a step back or a big jump counted as no frame."
- **Lines 283–289, "What's checked":** five rounds; add "Round 5 (0b58c1e): pass after fixes".

### Verdict

**Pass after fixes.** The diff matches Firmware's answer, and nothing is overclaimed except that a reboot is credited to the counter rather than Firmware's "just booted" flag (S1). The stop is described correctly: firmware ramps, then withholds the heartbeat, then the chain drops K1 and latches until Start. S2 is a one-word fix so the page doesn't imply a radio stop is fitted. With S1 and S2 in, the lead can confirm the nits against this list and merge without another checker round.
