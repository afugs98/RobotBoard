# Checker's review of Draft6 (2026-12-22)

*Independent checker (Opus, high effort), read only. Recorded verbatim. Verdict: nothing to fix beyond the open items; ready for the Owner's review, pending datasheets.*

**Checker report: RobotBoardV1 Draft6 (V1SchematicDraft at f36c53a)**

**Verdict: W1 is fixed, and nothing is left to fix beyond the open items.** I agree with both departures. The draft is ready for the Owner's review, pending datasheets: open items 29–37, especially 30, 31, 32 and 37.

There is one behaviour change the Owner should know about; see the note at the end. It is fail-safe and needs no fix.

**My runs** (scratch files in /private/tmp/claude-501/s/859286711241/scratchpad/schchk/d6/; I changed nothing):
- **ERC:** the same 3 ties.
- **check_netlist:** 453 parts, 252 nets, 0 problems.
- **safety_diagram:** 50 wires, 0 problems.
- **design_calcs.py:** timing unchanged from Draft5:
  - contactor 0.63 / 0.71 / 0.79 s;
  - PD_OK 1.25–1.59 s;
  - PRE_WIN 1.72–2.21 s;
  - CHAIN_K → SW_24V 1.76 / 2.02 / 2.33 s;
  - Start → SW_24V up to 2.36 s;
  - arming: TMR_LO leads its timer 0.37 ms after K_BUF rises.

---

### W1: fixed

**Wiring matches the intent in the netlist:**
- U718 ('1G14): START_GATE in, START_GATE_N out.
- U719 ('AUP1G74): pin 7 ~PRE = START_GATE_N; pin 6 ~CLR = K1_ON; CLK (pin 1) and D (pin 2) on GND; Q (pin 5) = ARMED_L; ~Q (pin 3) unconnected.
- U717 is a '1G11: pin 1 K_SCH, pin 3 K1_ON, pin 6 ARMED_L, pin 4 K_BUF. That is the TI DBV pinout, as on U702.
- Both new parts have 100 nF decoupling.

**A welded armature can't re-arm after a coil drop:**
- Every coil drop asserts ~CLR, so ARMED_L goes low and K_BUF goes low. This covers an e-stop press, the watchdog, the charger lockout and a stop-loop break.
- When pole A re-energises the coil, K1_ON rises but ~PRE is not asserted, so ARMED_L stays low and the board stays disarmed.
- Only START_GATE (Start one-shot AND WDT_OK AND CHG_OK) can set the latch. So a watchdog trip or a charger plugged in also blocks the set.
- At power-up, K1_ON is low, so the latch starts cleared.

**The latch sequence at Start is defined:**
1. ~PRE and ~CLR are both low for tens of µs, which gives Q = H in a '74.
2. ~CLR releases first: K1_ON rises within µs through Q702.
3. ~PRE stays asserted for the rest of the ~50 ms pulse. There is no simultaneous release.
4. If the coil never energises, ~PRE releases while ~CLR is still low, so Q = L. Fail-safe.

**The README's single-failure table is correct.** No single failure in the latch arms the board without Start:
- On a healthy relay, the coil can only come back through Start anyway, so the latch matters only on top of a weld.
- Latch faults that hold ARMED_L high (U719 stuck set, U718 stuck low) fall back to Draft5 behaviour.
- One addition: ~PRE open is a floating input, like the ~CLR row. Both are layout faults; keep the traces short.

**Nothing that used K_BUF changes.**
- ARMED_L is high at the moment of Start, milliseconds before pole B closes and K_SCH rises, so it adds no delay.
- The loads on K_BUF are the same as Draft5's.
- R753 and R766 are now 1 k: the dump is ≤ 2.6 mA, and the backup reset takes ~10 ms. Fine.

**The README's corrected weld text is accurate,** including "Start with a welded armature arms normally."

---

### Departures
1. **74AUP1G74 at 3.3 V: fine.**
   - It is rated to 3.6 V, and 3V3 is at most 3.4 V.
   - Its inputs are driven rail to rail by LVC push-pull outputs, so its thresholds (about 2.0 V / 0.9 V at 3.3 V, from memory) aren't a concern.
   - Its ~±4 mA output drives one LVC input.
   - KiCad's pins (1 CLK, 2 D, 3 ~Q, 4 GND, 5 Q, 6 ~CLR, 7 ~PRE, 8 VCC) match TI's DCU pinout as I remember it. The LVC1G74DCU should be pin-compatible.
   - Open item 37 (confirm PRE = CLR = L gives Q = H, and the part to buy) is the right check.
2. **0.37 ms CON_EN pulse: agree.** Q706 conducts for under 0.4 ms against the contactor's ~50 ms pull-in (estimate). Keep C726 at 10 nF for PD_OK's tap.

---

### Behaviour note for the Owner and Firmware (fail-safe, not a fix)
- Any dip in K1_ON now disarms the board until the next Start press, even if K1 stays held. In Draft5 the sequence re-ran by itself. Causes:
  - a stop-loop micro-break longer than ~0.1 ms (C730 filter);
  - a deep pack sag that starves the opto LEDs (my estimate: below roughly 6–8 V at the coil).
- **What firmware sees:** P2 and P7 high, with P6 off beyond ~2.5 s.
- **Firmware:** add "ARMED_L cleared (coil glitch): press Start" to item 21's list of causes for that state, and prompt the user.
- If bumps on the robot cause nuisance trips, raise C730.

---

### Still to verify
- Open item 37: the TI datasheet behaviour above, and the part to buy.
- The earlier open items 29–36: TLV7031 power-on behaviour (30), reset-FET leakage (31), BUK9 VGS rating (32), D715 hot leakage (33), and so on.
- The G5V-2 and LEV100 figures.

All non-SRC figures are my estimates.
