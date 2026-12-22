# Checker's review of Draft2 (2026-12-22)

*Independent checker (Opus, high effort), read only. Recorded verbatim. The lead's decisions are in `DesignSpec-V1-Draft.md`, section "Draft 3 changes".*

## Checker's re-read: RobotBoardV1 Draft2 (c600e27)

**Verdict:** all three Draft1 blockers are fixed, and the safety chain can now be reviewed. I found no new blockers. The changes did bring 5 new should-fix items; the top two can brake the robot hard while it's driving.

What I did:
- Read the spec's "Draft 2 changes", the README and `design.py`.
- Re-ran ERC and a fresh netlist export with headless kicad-cli. Same 3 errors; `check_netlist` reports 386 parts, 221 nets, 0 problems.
- Traced the new nets in the netlist itself, and checked the pins of the new symbols against KiCad's library.
- Rendered the SafetyChain SVG and sheet 7.

Read-only throughout: the repo is unchanged, and my scratch files are in /private/tmp/claude-501/s/859286711241/scratchpad/schchk/d2/. Thresholds and leakages below are my estimates, mostly from memory of datasheets; I read no datasheets.

### 1. Draft1 findings: what's fixed

| Draft1 | Status | Notes |
|---|---|---|
| B1 SW_24V during precharge | **Fixed** | CHAIN_K AND delay AND comparator, verified in the netlist. New issues: N1 and N4. |
| B2 R723 overload | **Fixed** | ≤ ~1.1 s per arm. If U706 sticks high, or Q708 shorts, R723 is overloaded again. A thermal fuse on R723 is still worth fitting. |
| B3 CHAIN_K negative swing | **Fixed** | D715 GND→CHAIN_K. Q706 drops at once via K_BUF → U705A. D703 is a BAT54S. Q706 Vds ≤ ~69 V even if it opens while CHAIN_K is live. |
| S1 slow brake release | **Fixed** | Gates = (BRAKE_RELEASE OR J905) AND SW24_SENSE, so the coils dump into their own zeners. |
| S2 SW_24V sense | **Fixed** | P6. See N2 for the divider. |
| S3 K1 coil sense | **Fixed** | Opto across the coil drives P7; P2 vs P7 shows a welded pole B. |
| S4 gate drive | **Partly** | R708 is 10 M, and Q706 now has a crisp gate via the Schmitt + AND. The FETs are still TBD (see N6). |
| S5 charge-inhibit input | **Fixed** | 10 k + 5.6 V zener. See N3 on the 5.6 V level. |
| S6 J_STOP pin order | **Fixed** | 8-pin connector with GND guard pins. |
| S7 ratings | **Fixed** | LM74700 + Q719; F1001 is 10 A. |
| S8 back-feed and idle | **Fixed** | Buffers added and the idle audit recounted. C209 (polymer bulk cap) is unchanged, so its leakage risk remains. |
| Nits 12–16 | **Fixed** | 50 ms Start pulse; 15 k 0805 LED resistors (≈50 mW); F102 noted; ~3 s bus-fall wording; TRK_EN 4.7 k. 6d (C0G watchdog cap) and 6f (10 nF heartbeat coupling) are done. |
| Drafting | **Fixed** | See section 4. |

### 2. New problems (should-fix)

**N1. The comparator can also turn SW_24V off while driving, so the brakes can bite at speed.**
- **Where:** U707, R742.
- **What's wrong:** the README's 6c says "the comparator only gates turn-on", but that isn't what's drawn. MB_SEL feeds U705B on every cycle, so SW_24V drops whenever MOTOR_BUS < CHAIN_K − ~2.6 V. (I re-derived the ON threshold of CHAIN_K − 0.57 V at 25 V and the OFF threshold of CHAIN_K − 2.57 V. The README's numbers are right.)
- **Why it matters:** the drop across breaker + e-stop heavy contact + contactor + cable at 160–320 A peak could be 1–3 V (estimate). Then hard acceleration at low battery drops SW_24V: the brakes engage at speed and the pump stops. It switches back on at CHAIN_K − 0.6 V with no delay, so the brakes could chatter.
- **Fix:** keep the turn-off (it is useful if the contactor really drops out while armed), but move the OFF threshold much lower, e.g. CHAIN_K − 6 V or an absolute ~60 % of CHAIN_K, by changing R742. Measure the path drop at stall current before choosing.
- **README:** correct the 6c sentence.

**N2. The sense dividers are now too low for a nearly empty pack.**
- **Where:** K1_SENSE (R711/R712 100 k/12 k) and SW24_SENSE (R910/R911 100 k/12 k).
- **The numbers:** at a 20 V pack each gives 2.14 V; at 22 V, 2.36 V.
- **What reads them, and where each fails:**

  | Input | Its threshold | Fails when |
  |---|---|---|
  | TCA9534 P2 and P6 | ~0.7 × VCC = 2.31 V (from memory) | pack below about 21.6 V |
  | U703A Schmitt | VT+ up to ~2.0 V | thin margin at 20 V |
  | U901 pin 6 (no Schmitt input) | VIH 2.0 V | SW_24V below ~18.7 V |

- **Effect near empty, under load sag:**
  - P2 reads "K1 off" while P7 reads "coil on", so firmware sees a false K1 fault;
  - U901 can drop the brake gates mid-drive, and may oscillate while its slow input crosses the threshold.
- **Draft1 vs Draft2:** Draft1's 15 k gave 2.6 V at 20 V. The reason given for the change (keep the clamp idle) only matters while parked, and both rails are dead then.
- **Fix:** about 100 k / 18 k (≈3.0 V at 20 V). At 29.4 V that pushes about 60 µA into 3V3, only while armed, when the ESP32 is awake. Also feed U901 from a Schmitt-buffered SW24_SENSE.

**N3. The 1 M pull-up on ESTOP_SENSE is fighting the 5.6 V zener's leakage.**
- **Where:** R714 (1 M), D720 BZT52C5V6.
- **What's wrong:** a 5.6 V zener has a soft knee. At 3.3 V its leakage can be ~0.1 µA to a few µA, more when hot. 1 µA through 1 M drops 1 V. So with the e-stop pressed, P1 may sit near or below VIH, and the stop-loop-open reading fails.
- **Also:** the zener's own Vz goes up to about 6.0 V, while TCA9534 P1's abs max is about 6 V (from memory). The LVC parts and Q704 on CHG_INH_N are fine. That input has a 100 k pull-up, so its leakage error is small.
- **Fix:** R714 about 220 k (~15 µA on 3V3 while the NC contact is closed, ~3 µA from the pack). Specify the zener's IR at 3.3 V, or use a 5.1 V part with a known IR.

**N4. The 6e minimum (> 1.2 s) has less margin than the table shows.**
- **Hot reset diodes:** D718 and D716 are BAT54 Schottkys. When K_BUF is high they're reverse-biased at 1–3 V, and their hot leakage (µA-class at 60–85 °C, estimate) flows straight into SW_RC, against a 470 k charging current of only ~4 µA. That speeds up the SW delay. The README's 1.3 s minimum ignores it, and LVC input leakage (datasheet maximum ±5 µA) too.
- **A single failure shortens it:** if U706 never fires (dead part, open C_T), Q718 never holds SW_RC low. The SW delay then starts at K_BUF's rise, giving 0.58–1.6 s, which is below 1.2 s. Precharge is also skipped, so the contactor closes into an empty bus.
- **Fix:**
  - low-leakage silicon reset diodes (1N4148W/BAS416 class);
  - R738 ≤ 100 k with a correspondingly larger C;
  - size the SW RC on its own for ≥ 1.2 s minimum, so the total no longer depends on U706.

**N5. The contactor can close after precharge has already stopped.**
- **Timing:** contactor delay max 0.72 s, plus contactor pull-in (~20–50 ms, estimate), against PRE_WIN min 0.73 s. Worst case, precharge stops before the contactor closes, and the contactor then closes into a bus that has started to sag.
- **Fix:** widen the gap, e.g. contactor delay ~0.3 s typ, or a longer PRE_WIN. The bus capacitance is still unmeasured: at ~10 mF, 47 Ω gives τ ≈ 0.5 s, and 0.26 s of precharge would not be enough.

**N6. 100 V FETs with Rds(on) rated at 2.5 V are rare.**
- **Where:** Q706 (contactor) and Q901–Q904 (brakes). The brakes need about 1 A each from a 3.3 V gate.
- **Fix:** take the README's own fallback for the brakes. Level-shift BRAKE_GATE to GATE_12V, which exists only while SW_24V is on, exactly when the brakes may release. Then ordinary 80–100 V logic-level parts will do.

### Nits
- **Comparator margin:** the precharge-only false positive is thin. With the drives drawing almost nothing, two S2M diodes drop only ~0.7–0.9 V, and the loop drop (F102, cable, contacts: ~0.1–0.3 V) lowers CHAIN_K, which eats into the 0.57 V. It only matters if the MDDS30s draw under ~2 mA, and then nothing can drive anyway.
- **Q708 short:** if Q708 shorts drain-to-source, about 57 mA runs while parked, through R723 into the bleed. GPIO35 sees it. This was already true in Draft1.
- **U305 input:** U305's input CH_TXD_R has no pull, so it floats when there's no USB. Add 100 k to GND.
- **Tracker buffers:** they drive 3.3 V. Many modems use 1.8 or 2.8 V UARTs (open item 9).
- **Ideal diode:** check the LM74700's CATHODE negative rating. SW_24V swings to about −1.5 V through the pump's freewheel path when Q710 opens.

### PWR_FLAGs
Both are legitimate:
- **SW_PRE** is driven by Q710 from PACK_PROT.
- **TRK_5V** is driven by the U1101 buck through its inductor, like 3V3_BUCK.

Neither hides an undriven net. The only cost is that ERC would no longer notice if Q710 or the inductor were mis-wired.

### 3. Builder's deviations

| # | Deviation | Verdict |
|---|---|---|
| 1 | Zener clamps to GND instead of BAT54S | Agree with the reason (a parked buck can't sink current), but fix N3. |
| 2 | Comparator on always-on 3V3 | Agree: 0.3 µA, and its output is defined. |
| 3 | Second precharge diode | Agree. The margin argument should also count the loop drop. |
| 4 | Hysteresis while driving | Disagree as drawn: see N1. |
| 5 | U305 RX buffer | Agree. |
| 6 | K_BUF | Agree with the idea; fix its divider (N2). |
| — | Kept from Draft1 | All fine. |

### 4. Can a reviewer follow it?
**Yes.** The SafetyChain SVG is a clear functional diagram keyed to designators, with the sequence and trip text. I checked its key connections against the netlist: K_BUF, SW_RC, CON_RC, PRE_WIN, SW_EN, MB_SEL, CHAIN_K, the K1 coil, P2, P6 and P7. They all match.
- **Caveat:** `safety_diagram.py` draws the boxes and arrows by hand and only looks up designators, so it can drift from the circuit. Re-check it against the netlist at each revision.
- **Sheet 7:** still labelled stubs, but I saw no overlapping text in the sheet-7 render, so it reads as a parts list.

### Firmware notes
- **P7 LOW = coil on.** P2 on while P7 is off = welded pole B. P6 on while P7 is off = SW_24V stuck on.
- **Until N2 is fixed,** P2 and P6 are unreliable below a ~22 V pack.
- **As drawn,** SW_24V can drop while armed, from bus sag or the contactor dropping out. Treat "P6 off while P2 and P7 are on" as its own state.
- **Pull-ups:**
  - with no USB, U0RXD floats, so enable GPIO3's internal pull-up;
  - disable the GPIO27 and GPIO13 pull-ups before sleep.
- **Heartbeat:** toggle it from the CPU only.
- **Self-test deadline:** keep 1.5 s until a board is measured; N4 shortens the hardware minimum.

### Couldn't verify (no datasheets)
- **Function and pinout:**
  - 74LVC1G3208 function: KiCad says OR-AND; pins 1 and 3 OR, 6 AND;
  - LTV-817S pin roles, and its CTR at ~1 mA;
  - LM74700 VCAP placement (should be to ANODE) and its CATHODE negative rating;
  - TLV7031 input range and offset. Pins match KiCad: 3 is +, 4 is −.
- **74LVC1G123:** Schmitt inputs, whether a CLR rising edge triggers when CLR is tied to B (U706), its K factor, and IIK.
- **Thresholds and leakage:**
  - LVC1G17/2G17 VT+;
  - TCA9534 VIH and abs max on the P pins;
  - BAT54 and BZT52C5V6 leakage at 3 V when hot.
- **Pinouts still open from Draft1:** K1 (G5V-2), LMR36520 and TCA4307.
