# Checker's review of Draft3 (2026-12-22)

*Independent checker (Opus, high effort), read only. Recorded verbatim. The lead's decisions are in `DesignSpec-V1-Draft.md`, section "Draft 4 changes".*

## Checker's re-read: RobotBoardV1 Draft3 (77821f1)

**Verdict:** no blockers. N1, N2 and N6 are fixed (N6 with one rating to check). N3, N4 and N5 are only partly fixed. Draft3 also brings two new should-fix items, the main one being a back-feed that makes the brake FETs switch on and off for a few ms at every trip.

The 1.2 s minimum holds if U706 stops working (no pulse, or stuck on). It does not hold if U706's pulse comes out short. In my rough check the minimum is above 1.2 s only if the '123's K factor really is ~1; if that fails, nearly every timing on the board moves.

What I did:
- Read the spec's "Draft 3 changes", the README and `design.py`.
- Exported a fresh netlist with headless kicad-cli and traced every new net.
- ERC: 3 errors, the same deliberate ties as before.
- `check_netlist`: 415 parts, 236 nets, 0 problems.
- `safety_diagram.py` against my own export: 48 wires and 95 designators, 0 problems.
- Ran `draft3_calcs.py`; my hand checks agree with its numbers.
- Checked the new symbols' pins in KiCad's library (74LVC1G175 1 C, 3 D, 4 Q, 6 CLR; 74LVC1G0832; BSS84; DMN10H220L; BUK9M120; SS36). They match what `design.py` assumes.

Read-only throughout: the repo is unchanged, and my scratch files are in /private/tmp/claude-501/s/859286711241/scratchpad/schchk/d3/. Figures marked (est) are mine, from memory; I read no datasheets.

### 1. Draft2 findings

| # | Status | Notes |
|---|---|---|
| N1 brakes biting at speed | **Fixed** | ON test at CHAIN_K − 0.51 V, HOLD at 60.5 % of CHAIN_K. I checked both ratios. The latch MB_CMP = CMP_ON OR (CMP_HOLD AND SW_EN) works: if the bus hovers near 60 %, it settles to OFF and doesn't chatter. The README's 6c sentence is corrected, and open item 13 is added. |
| N2 senses near empty | **Fixed** | 22 k gives ≥ 2.79 V at a 16 V pack. U902 feeds U901 a Schmitt-clean SW_24V-on signal. Clamp current ~97 µA each, only while armed. |
| N3 e-stop sense vs zener leak | **Partly** | R714 is 220 k and D720 a 5.1 V part, but the leak budget is likely not met (see S3). |
| N4 SW_24V minimum delay | **Partly** | Silicon reset diodes, 100 k RCs and the PRE_DONE latch are good. A U706 that never fires, or sticks high, now leaves SW_24V off. But a **too-short** PRE_WIN still breaks the 1.2 s minimum (see S2). |
| N5 contactor vs precharge | **Partly** | The contactor now closes well inside the window, and the thermal cutoff F703 is fitted. But the contactor delay minimum dropped to 0.17 s, so there is less precharge than before (see S4). |
| N6 FET gate drive | **Fixed**, ratings to check | See S5. |
| Nits | **Fixed** | R309, R310, D723, the diagram self-check, R751 10 k, the tracker note. |

Also, the builder found a Draft2 idle bug I missed: R747 with the comparator output high drew ~33 µA. Fixed with 10 M.

### 2. New problems and should-fix

**S1. GATE_12V back-feeds SW_24V after every trip, so the brake FETs switch on and off for a few ms (est).**
- **Where:** R1004 (1.5 k, SW_24V → GATE_12V), with C1001/C1002 (~4.8 µF) on GATE_12V. SW_24V has no bulk cap of its own.
- **What happens:**
  1. Q710 opens and the brake coils pull SW_24V to −0.5 V through D723. U902's output goes low and the brakes go into their zener clamps. That part is correct.
  2. Then GATE_12V's capacitor recharges SW_24V through R1004 to ~11.8 V within µs. SW24_SENSE sits at ~2.14 V, which is above U902's VT+.
  3. With BRAKE_RELEASE or J905 set, the brake FETs switch back on through Q905/Q906 from GATE_12V. The coils then freewheel through D723 instead of their zeners.
  4. This repeats until GATE_12V sags below ~9–11 V, about 10 ms by my estimate.
- **Effects:** slower brake engagement after a trip, and P6 shows "on" in glitches after the trip. Firmware could read that as "P6 on while P7 off", i.e. a false "SW_24V stuck on". The 8 mA available through 1.5 k can't release a brake.
- **Fix:** a diode in series with R1004, anode on the SW_24V side, so GATE_12V can't feed back.
- **Also:** Draft2 had this back-feed too; I missed it then.

**S2. A short PRE_WIN still breaks the 1.2 s minimum.**
- **What's covered:** PRE_DONE stops SW_24V if U706 never fires or sticks high.
- **What isn't:** a short window still sets PRE_DONE early:
  - an open solder joint on U706's Cext or Rext pin gives a µs-long pulse. SW_24V then comes on 0.17–0.52 s after CHAIN_K, as soon as the contactor closes, and precharge is skipped;
  - one of the three paralleled C0G caps open gives 2/3 of the window: the minimum becomes ~0.84 + 0.17 ≈ 1.0 s.
- **Fix:** feed U710's D input from a separate ≥ 1.2 s-minimum RC on K_BUF, rather than K_BUF directly. An early clock edge then latches 0, which fails safe.
- **Also:** the README treats PRE_WIN as having "no RC node". U706's Rext/Cext pin draws only ~6 µA through 499 k, so pin leakage matters there too. Include it.

**S3. The ESTOP_SENSE zener's leakage will probably beat the 220 k pull-up.**
- **Where:** D720 BZT52C5V1, R714 220 k.
- **What's wrong:** a 5.1 V zener has a soft knee. At 3.3 V and hot, I'd expect its leakage near or above the ~3.4 µA budget. That is my estimate; BZT52 datasheets only quote IR at 2 V. The README rightly lists this as open item 22.
- **Fix, either:**
  - a low-current zener specified at 50 µA (1N46xx/MMSZ46xx class), checked for IR at 3.3 V;
  - or the 100 k fallback, at ~6 µA from the pack while parked.

**S4. The contactor can now close with little precharge.**
- **Where:** R717 100 k and C706 4.7 µF give a contactor delay of 0.17–0.52 s.
- **What's wrong:** at ~2000 µF of bus capacitance, 0.17 s is only ~1.8 τ (~84 % charged). At 10 mF it's ~30 %.
- **Fix:** there's room to delay more, since PRE_WIN's minimum is 1.26 s. Set the delay to about 0.6–0.8 s typical, with a minimum ≥ 0.45 s and a maximum ≤ ~1.0 s. Re-run the calcs.

**S5. Gate-voltage ratings on the new parts.**
- **BUK9M120-100E (Q901–Q904):** I believe Nexperia's logic-level "BUK9" parts are rated VGS ±10 V (from memory). BRAKE_G12 is ~12 V, up to ~12.7 V with the zener's tolerance. Verify. If it is ±10 V, divide the gate drive down to ~8 V, or use a standard-level BUK7 part.
- **BSS84 Q722:** rated −50 V, but it sees CHAIN_K, which can reach ~53 V during a pack transient at the SMCJ33A clamp. Use a 60 V part such as the ZXMP6A13F already on the board. Q906 only sees GATE_12V, so it's fine.

**S6. Some single failures still turn SW_24V on at arm. Firmware can catch them.**
- **Early SW_24V:** if Q712 shorts drain-to-source, or U705B's output sticks high, SW_24V comes on as soon as CHAIN_K is live. That skips the delay and the contactor check. With J905 fitted, the brakes release before the contactor closes.
- **Contactor check skipped:** if U707 or U712 sticks high, SW_24V comes on at the end of the delay without the contactor test. It's hazardous only together with a failed contactor.
- **Keeping it on after a trip:** I found no single failure in the new parts that does this. Q711, and PRE_DONE through the SW RC, both remove it independently. Q710 shorted is the remaining case, and P6 shows it.
- **Fix:** none needed in hardware; see the firmware notes.

### Nits
- **CON_LSG (Q721's gate)** has no pull-down. If R735 opens, the gate floats and Q706 could close the contactor with no delay. Add 100 k.
- **Q706 turn-off:** fine. When CHAIN_K drops, Q722's body diode and R758 dump CON_G into CHAIN_K in µs, and D722 holds CON_G ≥ −0.7 V. Vds stays well under 100 V.
- **D723 (SS36):** a Schottky leaks mA-class at 29 V when hot, while armed (est). It costs no idle current, but a silicon diode (e.g. ES2/S3) would also do. It isn't really "sharing the pump's freewheel": the pump's current stays in its own loop through D1002. D723 carries the brake coils' current, and any current the wiring inductance pushes, once SW_24V goes below GND.
- **GATE_12V at a low pack:** at 16 V, R1004 supplies only ~2.5 mA. Pump PWM gate charge plus the brake shift may need more. The brakes still work down to ~5 V of gate drive.
- **Q704 Vth:** with a charger in, its gate sits at 0.44 V. Pick a part with Vth(min) ≥ 0.7 V.
- **Comparator false positive with precharge only:** the margin is still thin. It needs drives drawing almost nothing; unchanged from Draft2.

### 3. Builder's departures

| # | Departure | Verdict |
|---|---|---|
| 1 | Two comparators | Agree. Better than my R742 suggestion: a true ratio, and a stuck-high HOLD can't start SW_24V. |
| 2 | 22 k | Agree. |
| 3 | R802 68 k | Agree. |
| 4 | PRE_DONE latch plus silicon resets | Agree, with S2 added. |
| 5 | C0G PRE_WIN | Agree. Verify K (see below). |
| 6 | Q706's 12 V from CHAIN_K | Agree with the reasoning, but change BSS84 to a 60 V part (S5). |
| 7 | D723 fitted by default | Agree as a precaution. |
| 8 | R747 10 M | Agree. |

### 4. Timing
The table's arithmetic checks out:
- CHAIN_K → SW_24V: 1.43 / 1.82 / 2.27 s with real leakage, 1.40 s minimum with every datasheet maximum.
- Start → SW_24V: 1.44 / 1.85 / 2.31 s.

The 1.2 s minimum **holds** with hot leakage, and with U706 stuck low or high: SW_24V then never comes on. It **fails** with a short or shrunken PRE_WIN (S2).

Everything rests on the '123's K factor being ≈ 1.0 at Cext ≥ 1 µF. If K were HC-like (~0.45), PRE_WIN and the watchdog timeouts would roughly halve. This is the single most important number to confirm from the datasheet.

### Firmware notes
- **SW_24V too early:** treat P6 coming on less than ~1.3 s after P2 as a fault (Q712 or U705B), and drop BRAKE_RELEASE.
- **P6 on while GPIO35 shows no bus:** contactor-check logic fault.
- **GPIO35 stepping from 0 to pack with no ramp:** precharge was skipped. Log a contactor inrush event and don't drive.
- **Until S1 is fixed:** debounce P6 for ~50 ms after any trip.
- Keep the 1.5 s self-test deadline. P7 LOW = coil on.

### Couldn't verify (no datasheets)
- **'123:** K factor; the Rext/Cext pin leakage of SN74LVC1G123.
- **Power parts:** LM74700 CATHODE negative rating; BUK9M120 VGS max; TCO DC interrupt rating; R723 pulse rating.
- **Logic parts:** truth tables of the 74LVC1G0832 and 1G175 (pins match KiCad); TLV7031 offset and any built-in hysteresis.
- **Leakage:** BZT52C5V1 IR at 3.3 V.
- **Relays:** G5V-2 and LEV100 hold voltage at 16 V (open item 23).
- **Still open from earlier drafts:** K1 NO/NC, LMR36520 and TCA4307 pinouts.
