# Checker's review of Draft5 (2026-12-22)

*Independent checker (Opus, high effort), read only. Recorded verbatim. The lead's decisions are in `DesignSpec-V1-Draft.md`, section "Draft 6 changes".*

**Checker report: RobotBoardV1 Draft5 (V1SchematicDraft at 359a318)**

**Verdict: not ready yet, but close.** N1, every Draft4 nit, the K1_SENSE filter and the timer reset FETs are done and work. One should-fix remains:
- The pole-B weld fix only works if K1's other pole (A, the hold contact) actually opens.
- On a G5V-2 that isn't guaranteed. A weld usually holds the whole armature, so pole A stays closed with it.
- The board can then still re-arm without a Start press.

Everything else is nits or existing open items.

**My runs:**
- **ERC:** the same 3 ties.
- **check_netlist:** 449 parts, 250 nets, 0 problems.
- **safety_diagram:** 50 wires, 0 problems.
- **design_calcs:** matches the README.

Scratch files are in /private/tmp/claude-501/s/859286711241/scratchpad/schchk/d5/. I changed nothing.

---

### SHOULD-FIX

**W1. A welded K1 armature still re-arms with no Start press. The README overstates the fix.**
- **What's wrong:** K1_ON senses voltage across K1's coil, not that Start was pressed.
  - The coil is fed from STOP_RET via pole A (K1 pin 4 → pin 8, K1_COIL_HI), and returns via Q703 (WDT) and Q704 (CHG).
  - The G5V-2 is not a forcibly-guided relay, so a pole-B weld (K1 pins 13 → 9) typically holds the armature, and pole A stays closed too. That's one fault, not "a second weld".
- **Failure scenarios with the armature stuck:**
  - **E-stop pressed, then released:** STOP_RET returns, the coil re-energises through the stuck pole A (WDT_OK is high while firmware heartbeats), and K_BUF goes high. The board re-arms with no Start: contactor at 0.63 s, SW_24V at 1.76 s, brakes released ~2 s later if J905 is fitted. This is the very case Draft5 item 5 was written to stop.
  - **Watchdog trip then firmware reboot, or charger unplugged:** when Q703 or Q704 conducts again, the board re-arms with no Start.
- **What Draft5 does fix:** while the watchdog or charger lockout is actively holding the coil off, a welded pole B can't arm anything.
- **Fix, hardware (recommended):** add a Start-set latch to K_BUF's AND: K_BUF = K_SCH AND K1_ON AND ARMED_L.
  - ARMED_L is set by START_GATE and cleared whenever K1_ON is low. Example: a 74LVC1G74 with PRE = NOT START_GATE and CLR = K1_ON.
  - At Start, both inputs are briefly active, so Q is high. K1_ON rises within µs while PRE is still held for ~50 ms, so the latch holds.
  - Any coil-off clears it, and only a new Start sets it. Board power-up clears it, because the coil is off.
  - Cost: 1–2 small logic parts, ~0 idle current.
- **Fix, minimum (firmware, using START_SENSE on GPIO39):**
  - Never start or resume the heartbeat while P2 is high and P7 shows the coil off.
  - If P2 and P7 rise with no Start press seen in the previous ~100 ms, stop the heartbeat. The watchdog then drops the coil in ≤ 0.29 s, before the contactor at ≥ 0.63 s, if P2/P7 are polled at ≥ 20 Hz.
  - Latch that fault until power is cycled.
- **Either way:** correct README lines 98–106 ("Pole A must also close (Start, or a second weld)"). If you skip the hardware latch, the Owner should accept the residual risk knowingly.

---

### Draft4 findings: status

| Finding | Status | Notes |
|---|---|---|
| N1, U706 power-up race | **Fixed** | R763 is 10 k (τ 1 ms). PD_OK is defined low 0.07 ms after arming, and U706 has no supply until ~0.7 ms, so the margin is ~10×. Dump current through U706's input clamp is ≤ 0.33 mA. Open item 30 covers the TLV7031 power-on behaviour. |
| Tap ripple | **Fixed** | C726, C727 and C728 are 10 nF on the taps. |
| K_BUF glitch lockout | **Fixed** | C729 (10 nF) on K1_SENSE; also C730 (1 nF) on K1_ON_N, so both inputs to K_BUF ignore breaks shorter than ~0.1–0.15 ms. On a longer break, Q724/Q725 reset the timers, U706 stays powered (τ 1 ms), and PW_END goes low and gives a fresh edge. The sequence re-runs instead of locking out. |
| Fast re-arm (item 28) | **Fixed** | See question 4 below. |
| D910 open, R714, PD_OK self-test | **Moved to open items** | Items 32, 34 and 35. Fine. |
| S6 residual single failures | **Unchanged** | As agreed. |

---

### Your question 2: the K1_ON gate

**Wiring:** I checked every connection in the netlist.
- The LED string runs K1_COIL_HI → R751 → U709's LED → U715's LED → K1_COIL_LO. Orientation is right.
- U715's collector is K1_ON_N, pulled up by R768 (100 k) with C730 (1 nF). U716 is a '1G14 Schmitt inverter giving K1_ON.
- U717 is a '1G08: K_SCH AND K1_ON gives K_BUF. Its inputs are both Schmitt outputs, so item 12 holds.
- Q723 makes KB_N (with R767). KB_N drives the gates of Q724/Q725, which sit across TMR_RC and PW_RC.
- Q726 (gate K_BUF) is in series with the sources of Q714 and Q716.
- Pin maps: LTV-817S 1A 2K 3E 4C; '1G08 and '1G14 match DBV.

**Can a single failure turn anything on?** No. I agree with your table.
- Every new part only adds an AND condition, or forces the timers to 0.
- Q723 open, or Q724/Q725 shorted: the timers never run, so it's fail-safe.
- Q723 shorted, or R767 open: you're back to the diode reset.
- An open coil with Start pressed: K1_ON is high for ~50 ms with CHAIN_K dead, so nothing happens.

**Pole-B weld, coil off:** yes, as long as the coil really stays off.
- The contactor stays off (CON_EN = K_BUF AND …).
- No precharge (PRE_WIN comes from K_BUF through R755).
- PRE_DONE stays cleared.
- SW_24V stays off: Q712 is off even though Q711 is on.
- GATE_12V is dead, so the brakes stay engaged with or without J905.
- The bleed is on and MOTOR_BUS drains. SW_24V is fed from PACK_PROT through Q710, not from the bus, and Q710 stays off.

The exception is W1.

**Did gating K_BUF break anything that used it before?** No.
- **Q706 turn-off:** unchanged on a CHAIN_K loss, since the contactor loses its supply anyway. On a coil trip it's faster, because K1_ON falls when the coil voltage reverses into D702.
- **U710's CLR:** fine.
- **Reset diodes:** still connected. See NIT 2.
- **TRIPPED LED and bleed through Q726:** correct. Both turn on whenever K_BUF is low.
  - If Q726 fails open, the bleed stays on while armed: ~1.3 W into R_DIS (470 Ω 5 W, with its PTC). That's survivable.
  - Bleed and precharge can't overlap: precharge needs K_BUF high, and K_BUF high turns the bleed off.

---

### Your question 3: reset FETs, the CON_EN pulse and open item 31

**Is item 6 needed once the item 2 filters are in?** I agree with the builder.
- With the diode reset alone, the timers restart at ~0.4 V while the filtered taps restart from 0 V.
- CON_DLY and PD_OK would then read high for 3–12 ms, and U706 could make a PW_END edge at power-up.
- In a healthy board the real PW_END edge re-samples PD_OK, so that's a nuisance rather than a hazard. Combined with a U706 fault, it reopens N1.
- The FETs make the arming state clean.
- KB_N rises in ~10 µs (R767 into two gates) and K_BUF can't drop for less than ~0.1 ms, so every drop resets the timers fully.

**The ≤ 1.2 ms CON_EN pulse at arming:** harmless.
- R758 charges Q706's gate in ~10 µs, so Q706 can be on for ≤ 1.2 ms. The contactor needs ~50 ms to pull in (estimate).
- It happens on every arm or never, depending on U713's offset sign.
- Optional fix: C727 could be 1 nF (TMR_LO τ ~0.8 ms) to shorten the pulse to ~0.1 ms.

**Open item 31, reset-FET leakage:** the leakage can only lengthen the timers.
- The 1.2 s and 0.63 s minimums are therefore never eroded.
- The worst outcome is a good arm latching 0, or SW_24V arriving after firmware's deadline. Both are fail-safe nuisances.
- Q724 and Q725 are the same part at the same board temperature, so their leakages largely track each other.
- Keep the item. Datasheet IDSS is specified at full VDS, so it will look far worse than the real leakage at 3 V.

---

### Your question 4: timing on every re-arm

**Yes, both minimums hold on every re-arm.** The timers start from exactly 0 V after any K_BUF drop.
- **Contactor:** min 0.63 s, max 0.79 s (≤ 1.0 s).
- **PD_OK:** 1.25–1.59 s.
- **PRE_WIN:** 1.72–2.21 s, with 0.13 s margin over PD_OK's maximum.
- **CHAIN_K → SW_24V:**
  - min 1.76 s (1.75 s at datasheet maximums), up from 1.71 s;
  - max 2.33 s (2.37 s at datasheet maximums).
- **Start → SW_24V:** max 2.36 s (2.40 s at datasheet maximums).

---

### NITs (Draft5)
1. **Margin to firmware's ~2.5 s deadline:** only 0.10–0.14 s now, before any extra FET leakage. Suggest firmware's "P6 off beyond … = fault" deadline be ~3.0 s.
2. **Reset-diode dump into K_BUF:**
   - D716/R753 and D724/R766 each dump ~26 mA into U717's output for the first ~10–20 µs, until the FETs take over. That's ~52 mA peak against a ±50 mA rating.
   - K_BUF may sit at ~0.6–0.8 V for those µs. This was the same into U703A in Draft4; I missed it then.
   - The FETs now do the reset, so make R753/R766 1 k. That keeps the diodes as a backup for a FET stuck off, at ~2.6 mA.
3. **Stale text:**
   - README open item 21 says "SW_24V can come on from 1.71 s"; it is now 1.76 s.
   - R_PRE's note in design.py line 489 still says ≤ 2.04 s / 33 J. The README is correct at 2.21 s / 36 J.
4. **Parked drain with a welded pole B:** ~2.1 mA plus D715's leakage. Open items 33 and 36 cover it. With W1's latch the state can't be armed, but it still drains the pack; firmware should alarm on it.

---

### Firmware notes
- **Add W1's rules:**
  - no heartbeat while P2 is high and P7 shows the coil off;
  - P2 and P7 rising with no Start seen on GPIO39 = re-arm without Start: stop the heartbeat and latch the fault.
- **Keep:** the three Draft4 rules and the README's item 21 rules, with 1.76 s as the earliest SW_24V.
- **Polling:** poll P2/P7/P6 at ≥ 20 Hz, or use TCA9534's INT.

### What I couldn't verify (TO VERIFY)
- **TLV7031:** power-on behaviour, maximum Iq and input-clamp rating (open item 30).
- **Reset FETs:** IDSS at low VDS and hot.
- **G5V-2:** how its contacts behave when welded. I'm assuming no forced guidance, which is what that part class normally is.
- **LEV100:** pull-in time.
- **BUK9M120:** VGS rating.
- **D715:** hot leakage.

All figures not marked SRC are my estimates.

---

**Bottom line for the coordinator:** fix or consciously accept W1, and correct the README wording. With that done, I have nothing beyond the open items, and the draft would be ready for the Owner's review, pending datasheets.
