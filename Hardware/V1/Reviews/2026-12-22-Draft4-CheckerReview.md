# Checker's review of Draft4 (2026-12-22)

*Independent checker (Opus, high effort), read only. Recorded verbatim. The lead's decisions are in `DesignSpec-V1-Draft.md`, section "Draft 5 changes".*

**Checker report: RobotBoardV1 Draft4 (V1SchematicDraft at 1d9215d)**

**Verdict: no blockers.** Draft4 fixes every Draft3 should-fix except S3, which took the spec's fallback, and S6, which is still left to firmware. Switching to comparator timers was the right call, and the result mostly holds up. I found one new should-fix: a power-up race on U706, fixed by changing one resistor value. Everything else is a nit.

I changed nothing. My scratch files are in /private/tmp/claude-501/s/859286711241/scratchpad/schchk/d4/: erc.rpt, d4.net, nets.json, sc.svg and calcs.txt.

**My own runs match yours:**
- **ERC:** the same 3 intentional errors (the CH340C V3 tie U302/U303, and STM32 VCAP ×2).
- **check_netlist:** 433 parts, 244 nets, 0 problems.
- **safety_diagram:** 49 wires, 0 problems.
- **Netlist:** my export is identical to Exports/…Draft4….net apart from the date.

---

### SHOULD-FIX

**N1. U706 can latch PRE_DONE at the instant of arming. This is a µs race, and a single fault turns it into early SW_24V.**
- **What's wrong:** while disarmed, TMR_RC and both taps sit at 0 V, so U714's output (PD_OK) and U713's are undefined, either high or low. After K_BUF rises:
  - TMR_HI charges through ~1 MΩ into pin capacitance, and U714 needs its ~3 µs delay, so PD_OK settles low at about 4–7 µs (estimate).
  - U706 is powered through R763 (100 Ω) and C711 (100 nF), τ 10 µs, so it crosses 1.6 V at about 7 µs.
  - If PW_END rises during U706's power-up, U710 (CLR already released) samples a PD_OK that may still be high.
- **When it happens:** U706's output is stuck high, or R764 is open or R765 shorted (PW_TAP = 0). A healthy TLV7031 is probably safe only if its power-on reset holds a push-pull output low for its delay. I believe it does (from memory), but the researcher never read the TLV7031 datasheet, so TO VERIFY.
- **Failure scenario:**
  1. U706's output is stuck high and the race is lost, so PRE_DONE = 1 at t ≈ 0.
  2. PW_END is high, so Q720 holds PRE_WIN low: no precharge, and Q718 never clamps SW_RC.
  3. SW_DLY is up by about 0.1 s.
  4. The contactor (U713, independent) closes at ≥ 0.63 s onto an empty bus. CMP_ON follows, and SW_24V is on at about 0.7 s, against the ≥ 1.2 s minimum.
  5. Firmware sees it only afterwards: a GPIO35 step and P6 early.
- **Side issue on the same part:** on a trip, PW_VCC collapses in about 10 µs while PW_RC (up to 3.3 V on 2 µF) dumps in about 0.2 ms. U706's + input is then well above its supply, so its input clamp (if it has one to V+, TO VERIFY) shares the dump through R763. My estimate is ~10 mA peak for ~0.2 ms, at the edge of a typical ±10 mA input rating.
- **Fix:**
  - **R763 100 Ω → 10 kΩ.** τ becomes 1 ms, so U706 comes up long after U714 has settled low, and the clamp current drops to ~0.3 mA. Cost: ~3 mV drop at ~0.3 µA Iq, which is TO VERIFY, so confirm U706's maximum Iq.
  - Optional belt and braces: make PD_OK defined while disarmed, e.g. 10 MΩ from TMR_HI to 3V3 (+0.3 µA idle; retune the taps), or tie the divider tops to 3V3.

---

### Draft3 findings: status

| Draft3 finding | Status | Notes |
|---|---|---|
| S1, GATE_12V back-feed | **Fixed** | D1004: anode on SW_24V, cathode on G12_IN, then R1004 to GATE_12V. GATE_12V has no other source in the netlist. |
| S2, a short PRE_WIN breaks 1.2 s | **Fixed** | PD_OK is a separate timer (≥ 1.25 s worst case). One PRE_WIN cap open gives 0.84–1.02 s, so it always latches 0, with 0.23 s margin. See N1 for the power-up hole. |
| S3, zener leakage vs pull-up | **Partly (spec fallback)** | R714 is 100 k. D720's IR is still unknown. |
| S4, contactor minimum | **Fixed** | 0.63 / 0.71 / 0.76 s, ending 0.86 s before PRE_WIN's minimum. |
| S5, gate ratings | **Fixed** | Brake gates clamped ≤ 8.7 V (R914, D910). Q722 is now a 60 V part: pins G1, S2, D3 match ZXMP6A13F SOT-23. Q706 is the DMN10H220L (±20 V), so its 12 V gate is fine. |
| S6, residual single failures | **Unchanged, as agreed** | Q712 short, or U705B / U704 / U707 / U712 stuck high: firmware must catch these. Draft4 adds none. |
| Nit: CON_LSG pull-down | **Fixed** | R759 100 k to GND. |
| Nit: D723 | **Fixed** | ES2D, anode GND, cathode SW_24V. Your corrected wording on the freewheel path is right. |
| Nit: GATE_12V at 16 V | **Partly** | R1004 is 680 Ω, giving ~4.4 mA. Pump gate charge and UCC27511 Iq are still open (item 29). R1004 at 0.40 W in a 0.75 W part and D1001 at 0.29 W are fine. |
| Nit: Q704 Vth | **Fixed** | BSS138 (Vth min 0.8 V, from memory, TO VERIFY). Off at 0.44 V. At 2.29 V (worst-case leakage) it still carries K1's ~21 mA easily (estimate). |

---

### The new timers (your questions 2 and 3)

**Wiring is correct in the netlist:**
- U713: + on TMR_RC, − on TMR_LO, output CON_DLY.
- U714: + on TMR_RC, − on TMR_HI, output PD_OK.
- U706: + on PW_RC, − on PW_TAP, output PW_END. Its supply is PW_VCC.
- U710: CLK = PW_END, D = PD_OK, CLR = K_BUF.
- PRE_WIN: R755 from K_BUF, Q720 to GND, R737 10 M. It drives only the gates of Q709 and Q718.
- The three reset diodes and their 100 Ω resistors dump into K_BUF.

**Minimums, re-derived independently:**
- My worst case: τ = 1.87 s; K_BUF 3.2 V; 10 mV offset; 0.1 µA leakage into the node.
- That gives PD_OK 1.25 s, PRE_WIN 1.67 s and contactor 0.63 s, matching design_calcs.py.
- The offset barely matters: 10 mV moves the times by 9–16 ms.
- 0.1 µA for BAS416 at 70 °C is conservative (estimate).

**Single failures:**
- **Shared timer:**
  - One cap open shortens the contactor delay to ~0.3 s (below the 0.45 s minimum; GPIO35 shows the inrush) and PD_OK to ~0.7 s, but SW_24V still waits for PRE_WIN.
  - A shorted cap, open R717, R760 shorted, or R762 open: the contactor never closes and SW_24V never comes on. Fail-safe.
  - R761 shorted: PD_OK and the contactor both at ~0.94 s. The backup is weakened, silently.
  - R762 shorted or R760 open: the contactor closes at once (GPIO35 step), and PD_OK is at ~0.7 s or immediate.
- **PRE_WIN timer:**
  - One cap open latches 0.
  - R736 open, a cap shorted, or R765 open: the window never ends. Precharge stays on (R723 matters only with a shorted bus) and SW_24V stays off.
  - U706 stuck high, R764 open, or R765 shorted: no precharge, plus the N1 race.
- **Q720 shorted or R755 open:** no precharge, normal SW_24V timing, GPIO35 step.
- **U710 Q stuck high:** Q718 still holds SW_RC at 0 until PRE_WIN ends, so the 1.2 s minimum holds.
- **Not observable by firmware:** U714 stuck high, and R761 or R762 shorted (as listed above), silently weaken the PD_OK backup.

**Fast re-arm (open item 28):** I recomputed the worst case with 0.3–0.45 V left on the timers at an immediate re-arm.
- PRE_WIN minimum is ≥ 1.40 s, so **the 1.2 s minimum holds.**
- PD_OK minimum is 0.98 s and the contactor minimum 0.36 s; the bus is still charged at that point.
- A PRE_WIN cap open still latches 0, with ~0.1 s margin.
- A good arm latches 1, with ~0.08 s margin if both diodes leave similar residuals. Same part, so they should.
- Your numbers are right. Accepting this is reasonable.

**SW_24V early or staying on:**
- **Turn-off has two independent paths:**
  - Q711 (SW_ON_K, straight from CHAIN_K);
  - Q712: K_BUF → U710 CLR → D718/R754 dump SW_RC in ~0.1 ms → U704 → U705B.
- **Early turn-on paths:** only the S6 set and N1.

**Behaviour change (NIT, fail-safe):**
- K1_SENSE has no filter. So a chain micro-break shorter than ~0.1–0.15 ms (e-stop contact bounce, with K1 staying in) clears PRE_DONE but may not discharge PW_RC below the tap.
- U706 then never makes a new PW_END edge, so SW_24V stays off while K1 and the contactor stay in, until a full re-arm. In Draft3, the '123 restarted the sequence on K_BUF's return.
- Either accept it and let firmware recover (below), or add ~10 nF on K1_SENSE (≈ sub-ms filter; Q711's direct path is unaffected).

---

### Schmitt-input audit (item 12)

I went through every LVC input, comparator input and TCA9534 pin in the netlist, and found nothing you missed.
- U705, U712, U901, U710 and U702 are fed only by gates, comparators, Schmitt outputs or static resistor links.
- CHG_INH_N now goes only into Schmitt inputs (U703B and U801 '1G14).
- U601 and U701 have CLR on 3V3, and their RCs go to B, which is a Schmitt input (SRC).
- U1202 and U1203 inputs are static resistor links. U305's OE comes from Q303 with a pull-up, which is not a safety path.

**NIT, on the comparator inputs:** the ratio idea holds only for slow changes in K_BUF.
- K_BUF is a 3V3-referenced LVC output. A 3V3 dip (e.g. an ESP32 Wi-Fi burst) moves the taps at once, while the RC nodes don't move.
- My estimate: 30 mV of dip makes a crossing ~8 / 19 / 29 ms early (contactor / PD_OK / PRE_WIN).
- With the TLV7031's hysteresis unknown, an output can chatter at the crossing. Mostly harmless, but CON_DLY chatter would toggle Q706's gate.
- Fix: 10 nF on each tap (TMR_HI, TMR_LO, PW_TAP), τ ≈ 6–10 ms. The taps then still lead the RC nodes at arming.

---

### Brake clamp and R714 (your question 5)

**R914 / D910 (BZT52C8V2):** wired correctly (Q906 → BRK_HSD → R914 → BRAKE_G12; the zener's cathode is on BRAKE_G12). At ~0.8 mA the zener sits below its 5 mA test point, so expect ~7.3–8.4 V (estimate). That is still fully on for a BUK9. Turn-on in ~15–20 µs and turn-off in ~0.3 ms both look right.
- **NIT:** D910 failing open puts GATE_12V, up to ~12.7 V, on gates assumed rated ±10 V. That is a latent fault. Accept it, and confirm the VGS rating; today it's a DigiKey snippet.

**R714 100 k:** this is the spec's fallback, so it's acceptable. It costs 33 µA on 3V3 while parked (≈ +6 µA from the pack, as I estimate it), which puts your hot idle case right at the 60 µA target.
- **NIT:** measure D720's leakage on the first board and go back to 220 k or higher if it allows.

---

### Departures (your question 6)

All five are sound.
1. **Comparator timers.** Your reasoning holds:
   - item 2's guard needs PD_OK's maximum below PRE_WIN's minimum, and a Schmitt RC's ~1.9× spread pushes SW_24V past 2.5 s;
   - item 4's ≤ 2.2 ratio is borderline even with C0G;
   - item 10 at ≤ 200 k needs ~10 µF of X7R.
2. **Shared contactor / PD_OK timer.** Acceptable: a single fault only shortens both, and PRE_WIN still guards SW_24V. Its costs are the latent-backup case above and a ~0.3 s contactor delay with one cap open.
3. **Clamp instead of divider.** The right trade at ~4 mA of GATE_12V.
4. **R1004 680 Ω.** Fine.
5. **U703B reuse and the '1G14.** Fine.

---

### Other NITs
- **Self-test for PD_OK:** TCA9534 P3/P4 have only resistors on them. If either is spare, PD_OK on it (through ~10 k) would let firmware check, on each arm, that PD_OK is low when P2 rises and high before P6. That catches the latent backup failures.
- **Pre-arm glitch on CON_EN:** U713's undefined pre-arm state can pulse CON_EN for ~5 µs at arming. Through R758 (10 k) into Q706's gate that does nothing (estimate). No action.

---

### Firmware notes
- **Keep these three:**
  - P6 less than ~1.3 s after P2 = fault;
  - P6 on with no bus on GPIO35 = fault;
  - GPIO35 stepping from 0 to pack = precharge skipped.
- **Margins:** on a fast re-arm, P6 can come ~1.44 s after CHAIN_K, so the 1.3 s rule has only ~0.14 s of margin. Time-stamp P2 and P6 from the TCA9534 INT pin, or poll at ≥ 20 Hz, so polling lag doesn't cause false faults.
- **New rule:** if P2 is high but P6 is off more than ~2.5 s after P2 rose, or P6 drops while P2 stays high, stop the heartbeat to drop K1 and ask for a re-arm (log it). This covers the micro-break lockout and the stuck-precharge cases.

---

### What I couldn't verify (none of these are in hand; all TO VERIFY)
- **TLV7031:**
  - how it behaves at power-on;
  - its hysteresis value;
  - its input clamp structure and maximum input current;
  - its offset over temperature;
  - its maximum Iq.
- **Other ratings and values:**
  - BUK9M120-100E VGS maximum;
  - BSS138 Vth;
  - BZT52C8V2 voltage at low current;
  - BAS416 hot leakage;
  - D720's leakage at 3.3 V.
- **Pinouts and parts:**
  - the 74LVC1G175 and 74LVC1G0832 pinouts. KiCad's match my memory: '175 is CLK1 D3 Q4 CLR6, with CLR active-low;
  - that 1 µF C0G 25 V 1206 is in stock (I believe it is).
- **Unknowns:**
  - how much 3V3 ripple there really is;
  - K1 and LEV100 figures;
  - '123 K at ≥ 1 µF.
- **Not checked at all:** no layout exists, and I did not re-check SVG readability this round.

All times and currents not marked SRC are my estimates.
