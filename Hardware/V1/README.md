# Robot main board V1: DRAFT schematic (Draft6, 2026-12-22)

**DRAFT, not for fab.** Before this board drives anything:
- The pins are Firmware's proposal and still need the Owner's yes.
- GPIO23 for the brakes is UNCONFIRMED.
- No driving on V1 until Firmware's "loss of motor power = B" handling is built and reviewed.

**Spec:** `DesignSpec-V1-Draft.md` at commit f509cd4, including "Draft 6 changes" items 1–4 (and "Draft 5 changes" 1–6 with 5a, "Draft 4 changes" 1–13, "Draft 3 changes" 1–12, "Draft 2 changes" 1–17, 6a–6f).

**Checker's reviews:** `Reviews/2026-12-22-Draft1-CheckerReview.md`, `…-Draft2-…`, `…-Draft3-…`, `…-Draft4-…` and `…-Draft5-CheckerReview.md`.

**Datasheet research:** `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/DatasheetChecks-2026-12-22.md` (partial: most PDFs weren't read). Figures from it are marked SRC.

## What's here

| File | What it is |
|---|---|
| `Scripts/design.py` | **Source of truth.** For every part: ref, symbol, value, footprint, LCSC number (or "unknown"), DNP flag, role, note and pin-to-net map. The sheet notes live here too. |
| `Scripts/build_schematic.py` | Generates the KiCad files below from `design.py`. |
| `Scripts/check_netlist.py` | Compares an exported netlist with `design.py`, pin by pin. |
| `Scripts/safety_diagram.py` | One-page functional diagram of the safety chain. It looks up designators from `design.py` by role. Every wire names its net and the parts it joins; the script checks each against the exported netlist and fails (no SVG written) if one doesn't exist. |
| `Scripts/design_calcs.py` | The worst-case numbers in this README (timing, '123 one-shots, sense thresholds, comparators, leakage), with every assumption listed at the top. Renamed from `draft3_calcs.py` in Draft4. |
| `Scripts/sexpr.py`, `Scripts/libquery.py` | S-expression reader/writer, and a library pin lister: `python3 Scripts/libquery.py <Lib>:<Symbol>`. |
| `RobotBoardV1.kicad_pro`, `RobotBoardV1.kicad_sch` | The project and the root sheet (notes plus 14 sheet symbols). |
| `PowerInput … MotorStage.kicad_sch` | One sheet per block. |
| `RobotBoardV1.kicad_sym`, `sym-lib-table` | Project symbols LMR36520ADDAR and TCA4307. **Both are PINOUT TO VERIFY.** |
| `Exports/RobotBoardV1-Draft6-2026-12-22-*` | Draft6 exports: ERC report, PDF, netlist, safety-chain diagram (`-SafetyChain.svg`), PNGs of page 1 and sheet 7. |
| `Exports/RobotBoardV1-Draft5-2026-12-22-*` | Draft5 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft4-2026-12-22-*` | Draft4 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft3-2026-12-22-*` | Draft3 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft2-2026-12-22-*` | Draft2 exports, kept unchanged. |
| `Exports/RobotBoardV1-Draft1-2026-12-22-*` | Draft1 exports, kept unchanged. |

Draft6 has 453 parts (68 DNP), 252 nets and 14 sheets.

**Drawing method.** Every pin is a labelled stub: the sheets show connectivity, not a drawn circuit.
- **Safety chain as a circuit:** read `Exports/RobotBoardV1-Draft6-2026-12-22-SafetyChain.svg`. It uses the schematic's designators.
- **DNP parts** carry `dnp yes`, and " (DNP)" in their Value.
- **Draft1–Draft3 designators are kept** on every surviving part. New parts continue each sheet's numbering.
- **One designator changed job in Draft3:** R742 was the comparator's hysteresis resistor; it is now R_CK_MID, the middle of the CHAIN_K divider (see "Draft3 vs Draft2", item 1).
- **Designators that changed job in Draft4:** U706 ('123 → TLV7031 PRE_WIN comparator); U703B (contactor-delay Schmitt → CHG_INH_N Schmitt copy); R717, R736, R737, R755 (new values or ends, see "Draft4 vs Draft3"); Q704, Q722, D723, U801 (new parts in the same role).
- **Changed in Draft5:** U703A's output is now K_SCH (K_BUF comes from U717); U709 pin 2 is now OPT_B (its LED is in series with U715's); Q714 and Q716 sources go to KOFF_S (Q726); R763 10 k; R765 1.65 M.
- **Changed in Draft6:** U717 is now a 3-input AND (74LVC1G11; pin 3 is K1_ON, pin 6 ARMED_L); R753 and R766 1 k; C727 1 nF. New: U718, U719 and their decoupling caps.
- **Removed parts leave gaps:** D711, D712, R728, R729, R506, R507, J501 and (Draft4) C720.

## Regenerate

Run from `Hardware/V1`. Nothing to install: system `python3` or KiCad's bundled Python both work.

```sh
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
python3 Scripts/build_schematic.py                      # writes .kicad_pro/.kicad_sch/.kicad_sym/sym-lib-table
B=Exports/RobotBoardV1-<Rev>-<yyyy-mm-dd>              # new name each time: never overwrite an export
$K sch erc -o $B-erc.rpt RobotBoardV1.kicad_sch
$K sch export pdf -o $B-schematic.pdf RobotBoardV1.kicad_sch
$K sch export netlist -o $B.net RobotBoardV1.kicad_sch
python3 Scripts/check_netlist.py $B.net                 # expect "0 problems"
python3 Scripts/safety_diagram.py $B.net $B-SafetyChain.svg   # fails if a wire isn't in the netlist
python3 Scripts/design_calcs.py                          # the README's worst-case numbers
qlmanage -t -s 2400 -o Exports $B-schematic.pdf         # PNG of page 1
```

- The revision label is `REV` in `build_schematic.py`.
- Output is deterministic: a re-run gives byte-identical files.

## ERC (Draft6)

**3 errors, 0 warnings.** These are the same three intentional ties as in Draft1–Draft5. No new ERC errors in Draft6.

**Netlist check:** 453 parts, 252 nets, 0 mismatches.

**Diagram check:** `safety_diagram.py` checked 50 wires (100 part-on-net links) and 100 designators against the Draft6 netlist: 0 problems.

**Input audit (Draft4 item 12, re-run):** every LVC/AUP gate input is still driven by a logic output or tied to a rail. The new ones: U717 pin 6 (ARMED_L) from U719's Q; U718's input from U702 (START_GATE); U719's ~PRE from U718, ~CLR from U716 (K1_ON); U719's CLK and D tied to GND.

**Fixed during Draft4:** one new power_pin_not_driven error on U706's supply (PW_VCC, fed from the K_BUF logic output through R763), cleared with a PWR_FLAG.

| Count | Type | Where | Why it's intended |
|---|---|---|---|
| 1 | pin_to_pin (power out ↔ power out) | U302 AP2112 VOUT ↔ U303 CH340C V3 | Running the CH340C at 3.3 V means V3 tied to VCC. KiCad's symbol types V3 as an output. |
| 2 | pin_to_pin (power out ↔ power out) | U1302 STM32 VCAP pins 68/103/140 | The three pins share one set of VCAP capacitors. The block is DNP. |

**Fixed during Draft2:** two new power_pin_not_driven errors, both cleared with PWR_FLAGs:
- SW_PRE, which feeds the LM74700's ANODE through the Q_SW24 P-FET;
- TRK_5V, which feeds the tracker buffers' LDO.

**What ERC can't catch:** topology errors on a labelled-stub drawing (the checker said the same). Review the chain with the SVG.

## Draft6 vs Draft5

All designators below are Draft6's. The spec items are "Draft 6 changes" 1–4 (spec at f509cd4), from the checker's Draft5 review (W1 and its notes).

**1 (W1). A Start-set latch: K_BUF = K_SCH AND K1_ON AND ARMED_L.**
- **Why:** the G5V-2 isn't force-guided. A welded pole B usually holds pole A (the hold contact) closed too, so when the coil's path comes back (e-stop released, watchdog recovered, charger unplugged), the coil re-energises with no Start. In Draft5 K1_ON then went high and the board re-armed by itself. Draft5's README said pole A would need "a second weld"; that was wrong.
- **What changed:**
  - U718 (74LVC1G14, new) makes START_GATE_N = NOT START_GATE.
  - U719 (74AUP1G74 D flip-flop, new, used as a set/reset latch): ~PRE = START_GATE_N, ~CLR = K1_ON, CLK and D tied to GND, Q = **ARMED_L**. So ARMED_L is set only while START_GATE is high, and cleared whenever K1_ON is low: any coil drop, and at power-up (the coil is off, so K1_ON is low).
  - U717 is now a 74LVC1G11 3-input AND: **K_BUF = K_SCH AND K1_ON AND ARMED_L.**
  - Part choice: the checker suggested a 74LVC1G74. KiCad's stock library has no 74LVC1G74 symbol, but it has the 74AUP1G74, so the board uses the SN74AUP1G74DCUR with the pins from that symbol (1 CLK, 2 D, 3 ~Q, 4 GND, 5 Q, 6 ~CLR, 7 ~PRE, 8 VCC). The AUP part runs at 3.3 V, drives one CMOS input, and draws ≤ ~0.5 µA (est). An SN74LVC1G74DCU should be a drop-in, TO VERIFY.
- **The PRE/CLR overlap at Start:** Start raises START_GATE (~50 ms, ≥ 40 ms), so ~PRE goes low at once. ~CLR is still low (coil off), so for a moment both are asserted. In a '74 that gives Q = H (and ~Q = H): a set wins while both are held (TI function table: PRE L, CLR L → Q H, ~Q H; TO VERIFY against the AUP datasheet, open item 37). The coil energises through Q702, U715's LED lights and K1_ON rises within tens of µs (opto turn-on, est), so ~CLR releases while ~PRE is still held for the rest of the ~50 ms pulse: Q stays H with no "both released at once" race. When START_GATE falls, ~PRE releases and Q holds H. ARMED_L is high long before K_SCH rises (pole B closes after the coil operates), so it doesn't move the timing.
- **What a welded armature now does** (pole B welded, and pole A usually held closed with it):
  - At a trip (e-stop press, watchdog, charger), the coil drops, K1_ON falls and clears ARMED_L. K_BUF falls: the contactor opens, precharge, PRE_DONE and SW_24V go off, the bleed comes on, the brakes stay engaged.
  - When the coil's path comes back (e-stop released, watchdog recovered, charger unplugged), pole A re-energises the coil and K1_ON rises, but ARMED_L stays low with no START_GATE. **The board stays disarmed** (contactor open, bleed on, brakes on) until a real Start: the Start button's one-shot, with WDT_OK and CHG_OK.
  - CHAIN_K is live through the weld meanwhile (with the coil on, through pole A too), and the ARMED LED is lit. Firmware sees P2 high and P7 showing the coil on, but no Start on GPIO39: re-arm without Start (see open item 21).
- **What still needs the e-stop:**
  - **Pressing Start with a welded armature arms the board normally.** It can't tell a welded relay from a good one. After that, a coil drop disarms it again (Draft5's K1_ON term), but CHAIN_K stays live through the weld.
  - Removing 24 V from CHAIN_K itself: only opening the stop loop does that.
  - Two faults: the weld plus anything that holds ARMED_L high (U719 stuck set, U718 stuck low, START_GATE stuck high) behaves as Draft5. Plus the Draft5 list (U717 or U703A stuck high, Q706, Q710/Q711 or Q712 shorted).
- **Single failures in the latch** can't arm without Start beyond what a stuck START_GATE already does:

| Failure | Effect |
|---|---|
| U719 Q stuck high, or ARMED_L shorted to 3V3 | Draft5 behaviour (loses only the weld re-arm protection). Firmware's "P2/P7 rising without Start" rule catches the weld case. |
| U719 Q stuck low, U718 stuck high, U719 unpowered | ARMED_L low: never arms. Fail-safe. |
| U718 stuck low (~PRE always asserted) | Q always H (a set wins over a clear): Draft5 behaviour. Same as START_GATE stuck high, which already drives the coil. |
| K1_ON stuck high (U715 shorted, U716 stuck) | ~CLR never asserted, so ARMED_L could stay set: Draft4 behaviour, as Draft5's row. Arming still needs the coil (Start or a weld). |
| U719's ~CLR input open | Floating CMOS input (layout fault): could hold ARMED_L. Keep the trace short; no pull resistor added (K1_ON is a push-pull output). |

- **Idle:** ~0. U718 and U719 sit on always-on 3V3 (≈ 0.1 µA typ each, est); parked, START_GATE is low and K1_ON is low, so nothing else draws.

**2. R753 and R766 are 1 k** (were 100 Ω). Q724/Q725 now do the timer reset; the diodes stay as a backup for a reset FET stuck off. The dump into K_BUF is now ≤ (3.3 − 0.7) V / 1 k ≈ 2.6 mA, inside an LVC output's rating. With the backup alone, the reset takes ~10 ms (5 × 1 k × 2 µF) instead of ~2 ms, and leaves the ~0.4 V residual as before.

**3. C727 is 1 nF** (was 10 nF). `design_calcs.py`, "Arming", with the timers at 0 V: TMR_LO now leads its timer by 10 mV **0.37 ms** after K_BUF rises (was 1.18 ms), so the CON_EN pulse is ≤ ~0.4 ms against the contactor's ~50 ms pull-in. TMR_HI 0.06 ms and PW_TAP 0.03 ms are unchanged.
- **Not the spec's 0.1 ms:** TMR_LO is fed from TMR_HI through R761, and TMR_HI keeps its 10 nF (C726), so TMR_LO follows TMR_HI's slower rise. The model gives 0.11 ms only if C726 is 1 nF too. I kept C726 at 10 nF as written (it filters PD_OK's threshold); say if you want it at 1 nF.
- With the diode backup only (0.4 V residual): TMR_LO 6.4 ms (was 12.4), TMR_HI 3.0 ms, PW_TAP 1.4 ms.
- The tap still settles in < 5 ms, long before any crossing: the delays in the timing table don't move.

**4. Stale text fixed:** open item 21 now says the earliest SW_24V is 1.76 s after CHAIN_K (1.77 s after Start); R723's (R_PRE) note in `design.py` now says ≤ 2.21 s / 36 J.

**Timing:** unchanged from Draft5 (`design_calcs.py` re-run): contactor 0.63 / 0.71 / 0.79 s, PD_OK 1.25 / 1.41 / 1.59 s, PRE_WIN 1.72 / 1.95 / 2.21 s, CHAIN_K → SW_24V 1.76 / 2.02 / 2.33 s, Start → SW_24V 1.77 / 2.04 / 2.36 s.

## Draft5 vs Draft4

All designators below are Draft5's. The spec items are "Draft 5 changes" 1–6, including 5a (spec at 7022b5e).

**5 and 5a. A welded K1 pole B can no longer arm the board.**
- **What changed:**
  - U715 (LTV-817S, new) is a second coil-sense opto. Its LED is in series with U709's, both fed through R751.
  - U716 (74LVC1G14) squares its output into K1_ON, which is high while K1's coil is energised.
  - U717 (74LVC1G08) makes **K_BUF = K_SCH AND K1_ON**, where K_SCH is U703A's Schmitt copy of K1_SENSE.
  - Everything that used K_BUF now needs both CHAIN_K live and the coil energised: the contactor timer and CON_EN, PRE_WIN (and so precharge, Q709), PD_OK, the PRE_DONE latch's CLR, and through PRE_DONE, SW_EN.
  - **5a, bleed:** Q726 (Q_KOFF, new, gate K_BUF) is in series with the sources of Q714 (bleed off) and Q716 (TRIPPED off). The bleed now turns off only while CHAIN_K is live **and** K_BUF is high. Otherwise it's on, and the TRIPPED LED is lit if 3V3_PERIPH is up.
- **What a pole-B weld now does** (stop loop closed, coil dropped by the watchdog, the charger lockout, or an e-stop press then release):
  - CHAIN_K stays live through the weld, but K_BUF stays low.
  - The contactor stays open (Q706 off), precharge doesn't run (PRE_WIN = 0), PRE_DONE stays cleared, SW_24V stays off, and the brakes stay engaged, J905 or not.
  - The bleed is on, so MOTOR_BUS drains and GPIO35 reads off.
  - Firmware sees P2 high (CHAIN_K live) with P7 showing the coil off: a welded pole B. The TRIPPED LED is lit while awake, and the ARMED LED is also lit (it's on CHAIN_K).
  - ~~Releasing the e-stop doesn't re-arm. Pole A must also close (Start, or a second weld) to energise the coil.~~ **Wrong, corrected in Draft6:** the G5V-2 isn't force-guided, so a pole-B weld usually holds pole A closed too; releasing the e-stop (or the watchdog or charger letting go) then re-energises the coil with no Start, and Draft5 re-arms. Draft6's ARMED_L latch closes this; see "Draft6 vs Draft5".
- **What still needs the e-stop:**
  - Removing 24 V from CHAIN_K itself. Opening the stop loop does that, since pole B is fed from STOP_RET.
  - Any **second** fault on top of the weld that makes K_BUF high: U717 or U703A stuck high, or U715/U716 stuck "coil on". Plus Q706, Q710/Q711 or Q712 shorted, as before.
- **Timing:** unchanged. The coil energises before pole B closes, so K1_ON is already high when CHAIN_K arrives, and K_BUF rises with K_SCH as before. On a trip by the coil (watchdog or charger), K1_ON falls as soon as the coil voltage reverses into D702. That's about the contact-opening time sooner than before, so it's faster, not slower.
- **Single failures in the new path** can't turn anything on. U715, U716 and U717 only add a condition to K_BUF, and Q726 only adds one to "bleed off":

| Failure | Effect |
|---|---|
| U715 open, R768 open, U716 or U717 stuck low | K_BUF stays low: no contactor, no precharge, no SW_24V. Fail-safe; P2 + P7 on with nothing happening tells firmware. |
| U715 shorted, U716 stuck "coil on" | K1_ON always high: Draft4 behaviour (loses only the weld protection). |
| U717 stuck high | K_BUF high even with CHAIN_K dead: the contactor and precharge have no supply (CHAIN_K), and Q711 stays off. As Draft4's U703A stuck high. |
| U709's LED open | Both optos dark (series): fail-safe, as above. |
| Q726 open | Bleed always on, also while armed (~1.3 W in R_DIS at 25 V). The bus still charges through the contactor; fail-safe, but measure. |
| Q726 shorted | Draft4 behaviour: the bleed follows CHAIN_K only. |

- **Loads left on CHAIN_K with pole B welded and the coil off** (the parked drain in that fault; Ohm's law, at 25 V / 29.4 V):

| Load | Current |
|---|---|
| ARMED LED D713 via R732 15 k | **~1.5 / 1.8 mA** |
| K1_SENSE divider R711/R712 (100 k / 22 k), clamped by D703 at ~3.55 V | 215 / 259 µA, of which ~50–97 µA into 3V3 through the clamp |
| PRE_ON divider R721/R722 (100 k / 47 k), Q717's gate | 170 / 200 µA |
| SW_ON_K divider R726/R727 (100 k / 47 k), the gates of Q711/Q714/Q716 | 170 / 200 µA |
| Comparator divider R743/R742/R744 (1.06 M) | 24 / 28 µA |
| R757/D721/Q722 (CON_PG): Q721 is off | ~0 (leakage) |
| Q706 (contactor coil) and Q722 off-state leakage | ≤ 1 µA each (est) |
| D715 (Schottky, GND → CHAIN_K) reverse leakage | µA at 25 °C, up to ~0.1–1 mA hot (est, SS16 class; open item 33) |
| K_BUF, the timers, U706, R755, the tap dividers, Q723's pull-up | 0: all on K_BUF or 3V3, and K_BUF is low |
| **Total** | **≈ 2.1 mA at 25 V** (~50 mAh a day), plus D715's leakage. Firmware should alarm on P2-high-with-P7-off rather than let it sit. |

**6. Timer reset FETs (closes open item 28).** Q724 is across C706/C723 (the shared timer) and Q725 across C710/C719 (PRE_WIN). Their gates are KB_N: Q723 inverts K_BUF, with R767 100 k from always-on 3V3. While K_BUF is low, both timers sit at exactly 0 V. KB_N rises in ~20 µs on a drop, and Q724/Q725 then dump the 2 µF in µs. Every re-arm, at any time, gets the full delays: **contactor ≥ 0.63 s, CHAIN_K → SW_24V ≥ 1.76 s.**
- A FET shorted D-S means its timer never runs: no contactor (Q724), or PRE_WIN never ends and so no SW_24V (Q725; F703 then guards R723). Fail-safe.
- A FET stuck off leaves the Draft4 diode reset (D716/D724), with its ~0.4 V residual.
- **Cost:** their off-state leakage discharges the timers, which lengthens the maxima. At 0.1 µA hot (est), PRE_WIN max is 2.21 s and PD_OK max 1.59 s. At 1 µA (a datasheet-style maximum), PRE_WIN max would be 5.1 s and PD_OK 2.9 s. A good arm would then latch 0 (fail-safe, nuisance). Open item 31: pick parts with a low specified IDSS, or measure.
- **Why they're needed with item 2's tap filters:** with only the diode reset, a fast re-arm starts the timers at ~0.4 V while the filtered taps start at 0. Then PD_OK and CON_DLY read falsely high for 3–12 ms (`design_calcs.py`, "Arming"), which is the N1 race again. With the FETs, PD_OK is defined low 0.07 ms after arming, long before U706 has a supply (~0.7 ms through R763).

**1. R763 is now 10 k** (was 100 Ω). U706's supply comes up with τ = 1 ms (R763 × C711), so U706 reaches its 1.6 V minimum ~0.7 ms after K_BUF rises, after PD_OK is defined. On a trip, its input-clamp current is ≤ 0.33 mA. The drop across R763 is ~3 mV at 0.3 µA, or 6 mV at an assumed 0.6 µA maximum Iq (TO VERIFY).

**2. Tap filters:** C726 (TMR_HI), C727 (TMR_LO) and C728 (PW_TAP), each 10 nF C0G. The taps settle in < 50 ms, long before any crossing, so the delays don't move. A 3V3 dip of a few ms no longer moves a threshold. At arming, TMR_LO needs ~1.2 ms to lead its timer by the 10 mV offset. CON_DLY is undefined for that time, which could pulse CON_EN for ≤ ~1 ms; the contactor can't respond to that (50 ms pull-in).

**3. K1_SENSE filter:** C729, 10 nF. With R711/R712 (18 k Thevenin), τ = 0.18 ms. Contact bounce shorter than ~0.15 ms no longer reaches K_BUF. Q711's direct path from CHAIN_K is unchanged.

**Also:** R765 is now 1.65 M (was 1.58 M), moving PRE_WIN to 1.72 / 1.95 / 2.21 s. That keeps 0.13 s between PD_OK's maximum (now 1.59 s, longer with the FET leakage) and PRE_WIN's minimum. R723 now sees up to 16 W × 2.21 s = 36 J.

**P7 opto with two LEDs in series:** 1.26 mA at a 16 V pack, so each opto sinks ≥ 126 µA at 10 % CTR, against 30 µA needed (×4.1).

## Draft4 vs Draft3

All designators below are Draft4's. Numbers come from `Scripts/design_calcs.py` (renamed from `draft3_calcs.py`). Figures marked "SRC" come from the researcher's `ElectricalTeam/Jobs/2026-12-RobotBoard/Research/DatasheetChecks-2026-12-22.md`; everything else is still an estimate, TO VERIFY.

**The big change: the safety-chain timers are now C0G ratio timers read by comparators, not Schmitt gates or a '123.** Items 2, 4, 10, 11 and 12 all pushed the same way:
- the contactor delay needed a min/max ratio of ≤ 2.2 (0.45 s to 1.0 s), and a Schmitt gate's VT+ spread (1.3–2.0 V) alone gives ~2.0, before cap tolerance;
- item 2 needed a second timer with a ≥ 1.2 s minimum, independent of PRE_WIN;
- item 10 rules out the 499 k Rext on U706. At ≤ 200 k, a 1.9 s window needs ~10 µF, and C0G doesn't exist there (X7R's spread would push SW_24V past 2.5 s);
- item 12 rules out RC nodes on standard CMOS inputs.

Each timer is an RC from K_BUF (1 M 1 % and 2 × 1 µF C0G, τ = 2 s) read by a TLV7031 against a 0.1 % tap of K_BUF. The threshold is a fixed fraction of the same K_BUF, so neither 3V3 nor a Schmitt threshold enters the timing: the spread is the cap (±5 %), the resistor (±1.5 %), the comparator offset (8 mV SRC at 25 °C, 10 mV assumed hot) and the reset diode's leakage. No LVC input sits on any timer node any more.

**1. GATE_12V can't back-feed SW_24V (S1).** D1004 (1N4148W, new) is in series with R1004, anode on SW_24V (via net G12_IN). After a trip, C1001/C1002 can no longer lift SW_24V to ~12 V, so SW24_SENSE, U902 and P6 stay low and the brakes stay in their zener clamps. It carries ≤ ~24 mA at 29.4 V. Firmware no longer needs the 50 ms P6 debounce the checker suggested as a stop-gap.

**2. A short PRE_WIN can't break the 1.2 s minimum (S2).**
- U710's D input is now **PD_OK** from U714 (TLV7031, new): high only once the shared timer (R717 1 M, C706 + C723 1 µF C0G) passes 0.506 × K_BUF (taps R760 1.96 M / R761 825 k / R762 1.18 M, 0.1 %). **PD_OK: 1.25 / 1.41 / 1.52 s**, so ≥ 1.25 s at worst case with hot leakage.
- U710 samples PD_OK when PRE_WIN ends. A PRE_WIN that ends early (an open timing part) latches 0, and SW_24V stays off until the next arm. A PRE_WIN that never ends never clocks U710. Both fail safe.
- PRE_WIN's own timer is independent of PD_OK's: different R, C, taps and comparator. PRE_WIN's minimum (1.67 s) is 0.16 s past PD_OK's maximum (1.52 s), so a good arm always latches 1.
- '123 pin leakage: U706 is no longer a '123 (see item 10). The remaining '123s have it in their table (6d): ±0.25 µA SRC.

**3. ESTOP_SENSE: R714 is now 100 k (S3 fallback).** The researcher couldn't find IR at 3.3 V for any candidate zener (BZT52C5V1 or MMSZ4689). With 100 k, P1 reads high up to 9.6 µA of leakage, so D720 may leak ≤ 8.6 µA hot (TCA9534 1 µA, from memory). Cost: 33 µA on 3V3 while the e-stop's 2nd contact sits closed (+18 µA vs 220 k, ≈ +3.4 µA from the pack). See the idle audit.

**4. Contactor delay 0.63 / 0.71 / 0.76 s (S4).** U713 (TLV7031, new) compares the shared timer with 0.298 × K_BUF and drives CON_DLY; U703B no longer does. It ends 0.86 s before PRE_WIN's minimum, even with 50 ms pull-in (0.2 s asked). At 2 mF of bus, 0.63 s is 6.7 τ of precharge; at 10 mF, 1.3 τ (~74 %).

**5. Gate ratings (S5).**
- **Q901–Q904 stay BUK9M120-100EX; their gates are now clamped to ≤ 8.7 V.** VGS max is ±10 V per a DigiKey snippet (unverified), so I designed for ±10 V. Q906 now feeds BRAKE_G12 through R914 (4.7 k, new), and D910 (BZT52C8V2, new) clamps it. A logic-level part is fully on at ~7.5–8 V. It costs ≤ ~1 mA from GATE_12V while the brakes are released, and the gates charge in ~15 µs. I kept the 100 V part rather than a ±20 V BUK7M: the 80 V BUK7Ms in KiCad's library leave little room above the ~56 V coil-clamp peak plus pack transients.
- **Q722 is now a 60 V P-FET (ZXMP6A13F class**, as Q_START and Q_PS), drawn with the generic P-MOS symbol like them.

**6. CON_LSG pull-down:** R759 100 k (new) keeps Q721 off if R735 opens.

**7. D723 is now an ES2D** (2 A 200 V fast silicon, SMA), not the SS36 Schottky. Its hot leakage is µA-class, not mA. **Corrected wording:** D723 carries the brake coils' current, and whatever current the wiring inductance pushes, once SW_24V goes below GND. It doesn't share the pump's freewheel current: that stays in its own loop through D1002.

**8. Q704 is now a BSS138** (Vth 0.8–1.5 V, from memory, TO VERIFY), so the 0.44 V on CHG_INH_N with a charger in keeps it off. 50 V, K1 coil ~21 mA (1152 Ω, SRC snippet).

**9. GATE_12V at a 16 V pack: R1004 is now 680 Ω** (was 1.5 k). At 16 V: (15.7 − 0.7 − 12 V) / 680 Ω ≈ 4.4 mA, against ~1 mA for the brake clamp and BRK_PG, plus the UCC27511's quiescent current and the pump's PWM gate charge (both TO VERIFY: e.g. 60 nC × 20 kHz = 1.2 mA). At 29.4 V: 24 mA, 0.40 W in the 0.75 W 2010 part, 0.29 W in D1001 (1 W) and 24 mA in D1004. If the zener does drop out at 16 V, GATE_12V sags; the brakes still work down to ~5 V of gate, and the clamp then simply doesn't conduct.

**10. Every '123 inside TI's characterised Rext range (≤ 200 k).**
- **U601 (watchdog):** Rt 165 k (was 499 k), **3 × 1 µF C0G** (C602, plus C604 and C605 new). Jumper resistors 165 k (1-2) and 71.5 k (2-3). Timeouts unchanged: ~0.5 s / 0.25 s / 0.15 s. Table in 6d.
- **U701 (Start pulse):** 49.9 k × 1 µF was already inside the range; unchanged.
- **U706 is no longer a '123.** It's the PRE_WIN comparator (TLV7031): R736 1 M (was 499 k Rext), C710 + C719 1 µF C0G between PW_RC and GND, taps R764 1.00 M / R765 1.58 M (0.612 × K_BUF). **PRE_WIN 1.67 / 1.90 / 2.04 s.** C720 is removed (a gap).
- K = 1.0–1.1 is confirmed by SRC at 10 k / 0.1 µF. TI gives no K for Cext ≥ 1 µF, so U601 and U701 still need measuring on the first board (open item 26).

**11. U706 trigger order:** moot, since U706 is no longer a '123. The two remaining '123s have CLR tied to 3V3 and trigger on B alone (U601 from the AC-coupled heartbeat, U701 from the Start debounce RC), so their trigger order is defined.

**12. No slow node into a standard CMOS input.** I audited every LVC gate input against the netlist:

| Input | Driven by | Status |
|---|---|---|
| U705 (2G08): K_BUF, CON_DLY, SW_DLY, MB_SEL | U703A Schmitt; U713 comparator; U704 Schmitt; U712 gate (via R745 0 Ω) | OK. The DNP AUX-contact option (R746) is a contact through a 100 k / 15 k divider with no capacitor: fast but bouncy, so OK. |
| U712 (1G0832): CMP_HOLD, SW_EN, CMP_ON | U711 comparator; U705B gate; U707 comparator | OK |
| U901 (1G3208): BRAKE_RELEASE, BRK_BYP, SW24_BUF | ESP32 GPIO; J905 to SW24_BUF (1 M pull-down); U902 Schmitt | OK |
| U710 (1G175): CLK, D, CLR | **PW_END (U706 comparator; was PRE_WIN_N, a 100 k pull-up node)**; PD_OK (U714); K_BUF | **Fixed** |
| U702 (1G11) pin 6 | **CHG_INH_N, an RC/zener node** | **Fixed:** now CHG_OK_BUF from U703B (Schmitt), freed by item 4 |
| U801 (was 1G04, standard CMOS) | CHG_INH_N | **Fixed:** now a 74LVC1G14 (Schmitt inverter, same pinout) |
| U601, U701 CLR | 3V3 | OK |
| U304/U305/U1103/U1104 (1G125) | GPIO/UART lines; U305 OE from Q303 with a pull-up | OK (logic edges) |

PRE_WIN now drives FET gates only (Q709, Q718, plus R737). It is K_BUF AND NOT PW_END: Q720 pulls it down once the window ends, and R755 (100 k) pulls it up from **K_BUF** (was 3V3). R737 is 10 M (was 100 k) so that it doesn't halve PRE_WIN. U706 is powered from K_BUF through R763 (100 Ω) with its own 100 nF, so PW_END is 0 whenever CHAIN_K is dead.

**13. Relays (SRC snippets, unverified):**
- **G5V-2:** must-operate 18 V (75 %), must-release 1.2 V, 1152 Ω coil. K1 holds through a 16 V sag, but Start may not pull it in below ~18 V. At-rest arming is above 21 V, so this is fine.
- **LEV100:** only the **LEV100H5ANG** (TE 1618412-8) has the SPST-NO aux contact. The LEV100A5ANG has none. Both have a 96 Ω coil (~250 mA at 24 V). **The DNP aux-contact option on J702 3-4 needs the H version.**

**Firmware rules from the checker** (for Firmware):
- P6 coming on less than ~1.3 s after P2 = fault (Q712 or U705B shorted). Drop BRAKE_RELEASE.
- P6 on while GPIO35 shows no bus = contactor-check logic fault.
- GPIO35 stepping from 0 to pack with no ramp = precharge skipped. Log a contactor inrush event and don't drive.
- Draft4's earliest SW_24V is 1.71 s after CHAIN_K, so the 1.3 s rule has 0.4 s of margin. Keep the 1.5 s self-test deadline; SW_24V is on by 2.23 s after Start at worst.

**Other changes:**
- C712 (SW delay) is 1 µF X7R 0805 (was 4.7 µF): PRE_WIN is now longer, and the SW delay only needs to follow it.
- R723's worst case: 16 W for ≤ 2.04 s = 33 J per arm (was 28 J).
- New PWR_FLAG on PW_VCC (U706's supply, fed from K_BUF), to clear ERC's power_pin_not_driven.
- `safety_diagram.py` shows the new timers and the PD_OK path.

## Draft3 vs Draft2

All designators below are Draft3's (history; Draft4 changed some, see above). Numbers came from `Scripts/draft3_calcs.py`, now `design_calcs.py` with Draft4 values.

**1. The brakes can't bite at speed from bus sag (N1).**
- **Two comparators now, plus a latch gate.** U707 (U_CMP) is the ON test: MOTOR_BUS above CHAIN_K − ~0.5 V. U711 (U_CMP_HOLD, new) is the hold test: MOTOR_BUS above 60.5 % of CHAIN_K. U712 (74LVC1G0832, new) makes MB_CMP = CMP_ON OR (CMP_HOLD AND SW_EN).
- So the first turn-on still needs the bus within ~0.5 V of CHAIN_K. Once SW_EN is high, SW_24V drops on sag only below 60.5 % of CHAIN_K: 15.1 V at a 25 V pack, 9.7 V at 16 V, 17.8 V at 29.4 V. It's a true ratio at every pack voltage.
- **Dividers:** R741 64.9 k (was 98.8 k); CHAIN_K divider R743 1 M / R742 24.3 k / R744 39.2 k, all 0.1 %. CK_DIV sits ~1.5 V at 25 V, and CK_DIV60 is the 60.5 % tap. R742 was the 1.65 M hysteresis resistor; it now serves as the divider's middle resistor.
- **Why not just change R742 as the checker suggested:** a single feedback resistor gives a fixed-volt gap, not a ratio. Any fixed gap is ~60 % at one pack voltage only (I tried it: 15–72 % across 16–29.4 V). A switched divider would give a ratio, but a shorted switch would then pass the ON test at 60 % (a false "contactor closed"). In the two-comparator form, a stuck-high CMP_HOLD only loses the sag turn-off; it can never start SW_24V.
- **Parked state:** both comparator inputs sit at 0 V, so their outputs are arbitrary. R747 (MB_SEL pull-down) is now 10 M, so that costs ≤ 0.33 µA. **This was a latent Draft2 idle bug:** with R742 fed back from MB_CMP, a parked comparator could latch high and draw ~35 µA through R747 and R742.
- **Contactor-path drop:** with a 9–12 V gap below CHAIN_K, the OFF test clears any credible breaker + e-stop + contactor + cable drop at stall. It's still an open item to measure (open item 13).
- The README's 6c sentence is corrected (see "Timing").

**2. The senses read correctly down to a 16 V pack (N2, plus the 16 V addition).**
- R712 (K1_SENSE) and R911 (SW24_SENSE) are now **22 k**, not the spec's ~18 k. With 18 k, a 16 V pack gives 2.40 V worst case against the TCA9534's VIH of 2.38 V (0.7 × 3.4 V), which is no margin. With 22 k it's 2.79 V worst case (table below).
- At 29.4 V each divider pushes ~97 µA into the BAT54S clamp and 3V3. That happens only while armed, when the ESP32 is awake and loads 3V3 by mA.
- U902 (74LVC1G17, new) Schmitt-buffers SW24_SENSE into SW24_BUF. SW24_BUF feeds U901's AND input (pin 6) and the bypass jumper J905. U901 no longer sees a slow divider edge.

| Input | Its threshold (TO VERIFY) | 16 V pack | 20 V pack | 29.4 V pack |
|---|---|---|---|---|
| K1_SENSE → TCA9534 P2 | VIH 0.7 × VCC = 2.38 V at 3.4 V | 2.79 V worst (+0.41 V) | 3.49 V (+1.11 V) | clamped ~3.55 V |
| K1_SENSE → U703A (LVC2G17) | VT+ ≤ 2.0 V | 2.79 V (+0.79 V) | 3.49 V (+1.49 V) | clamped ~3.55 V |
| SW24_SENSE → TCA9534 P6 | 2.38 V | 2.79 V (+0.41 V) | 3.49 V (+1.11 V) | clamped ~3.55 V |
| SW24_SENSE → U902 (LVC1G17) | VT+ ≤ 2.0 V | 2.79 V (+0.79 V) | 3.49 V (+1.49 V) | clamped ~3.55 V |
| U901 pin 6 and pin 3 (via J905) | VIH 2.0 V | logic from U902: ~3.3 V | same | same |
| K1_COIL_SENSE → P7 (opto U709) and K1_ON_N → U716 (opto U715), LEDs in series since Draft5 | must sink ≥ 30 µA (100 k to read < 0.4 V) | ≥ 126 µA at 10 % CTR (×4.1) | ≥ 165 µA (×5.5) | ≥ 258 µA (×8.5) |

"Worst" means pack − 0.3 V of path drop at the node, 1 % resistors at their worst, VCC at 3.4 V. The clamp is a BAT54S to 3V3; TCA9534 P-pin abs max is ~6 V and LVC inputs are 5.5 V-tolerant (from memory).

**3. ESTOP_SENSE pull-up vs zener leakage (N3).**
- R714 is now 220 k. It reads high as long as zener + TCA9534 leakage stays ≤ 4.4 µA (VCC 3.2 V). TCA9534 input leakage is ~1 µA (from memory), so **the zener must leak ≤ ~3.4 µA at 3.3 V, hot.** Cost: 15 µA on 3V3 while the e-stop's second contact sits closed (normal parked state).
- D720 is now a **BZT52C5V1**. Its Vz (≤ ~5.4 V at 5 mA, less at the ~2.4 mA a 29 V fault drives through R713) stays under the TCA9534's ~6 V abs max. The BZT52C5V6 could reach 6.0 V.
- **I could not name a zener with IR specified at 3.3 V.** BZT52-class parts quote IR at VR = 2 V (from memory: ~2 µA for C5V1). This is open item 22. Fallback if none fits: R714 = 100 k, which allows ~9 µA but costs ~33 µA when parked.
- **Same check on the other zener-clamped input, CHG_INH_N:** its leakage sum is D802 + two LVC inputs (U702, U801) + Q704's gate + R708. At every datasheet maximum (LVC ±5 µA each) that's ~13.4 µA, and the 100 k pull-up would leave 1.9 V, below VIH. **R802 is now 68 k:** 2.29 V worst case, and 0.44 V low with a charger in (VIL 0.8 V). It costs 49 µA only while a charger is plugged in. D802 stays a 5.6 V part: only LVC inputs (6.5 V abs max) and a gate sit on that net.

**4. The SW_24V minimum holds with leakage, and with U706 dead (N4).**
- D716 and D718 are now **BAS416** low-leakage silicon diodes (SOD-323; KiCad has no BAS416 symbol, so a generic diode carries the value). R753 and R754 (100 Ω, new) are in series with them, which limits each 4.7 µF dump into an LVC output to ~27 mA. Reset takes ~2 ms.
- R717 / C706 and R738 / C712 are both **100 k / 4.7 µF X7R 25 V (1206)**.
- **A missing PRE_WIN now holds SW_RC at zero.** U710 (74LVC1G175 D-FF, new) is clocked by PRE_WIN's falling edge (through Q720 as an inverter, with R755); D and CLR are K_BUF. PRE_DONE is set only when PRE_WIN has really run and ended. It clears at once when CHAIN_K drops. R738 now charges from PRE_DONE, not K_BUF, and Q718 still holds SW_RC at exactly 0 V during PRE_WIN.
- **If U706 never fires** (or sticks high), PRE_DONE never sets and **SW_24V never comes on.** Precharge is also skipped: the contactor still closes 0.17–0.52 s after CHAIN_K, straight onto an empty bus. The inrush is then limited only by the cable, contacts and the drivers' ESR. GPIO35 sees MOTOR_BUS step from 0 to the pack with no ramp, and P6 stays off while P2 and P7 are on. **Firmware should treat both as a fault: no drive, and log a contactor inrush event** (contact wear).
- Hot leakage is in the timing table, including LVC input leakage at its datasheet maximum.

**5. The contactor closes well inside the precharge window (N5).**
- PRE_WIN: U706 with R736 499 k and **3 × 1 µF C0G** (C710, C719, C720) gives 1.26 / 1.50 / 1.75 s. With X7R it would spread −33 / +22 %.
- The contactor delay's maximum (0.52 s, or 0.72 s at every datasheet-max leakage) plus 50 ms pull-in ends **0.69 s (0.49 s) before PRE_WIN's minimum**, against the 0.2 s asked.
- **R723:** into a dead-short bus, it takes 16 W for up to 1.75 s: 28 J per arm, against the spec's "~13 W" estimate. 5 W wirewound parts (e.g. Vishay AC05) are typically rated 5–10× for 5 s; TO VERIFY for the chosen part. **F703 (new) is an axial thermal cutoff** in series, bonded to R723's body (Tf ~130 °C, DC rating TO VERIFY). It opens if U706 sticks high, Q708 shorts, or Start is pressed repeatedly into a dead bus. It's non-resettable, on purpose.
- Bus capacitance is still unmeasured (open item 14). At ~10 mF, 47 Ω gives τ ≈ 0.5 s, and 0.33 s typical of precharge before the contactor closes would leave the bus only ~50 % charged.

**6. FET gate drive (N6).**
- **Brakes:** U901's BRAKE_GATE drives Q905 (logic-level N-FET), which turns on Q906 (BSS84) from GATE_12V. That gives BRAKE_G12, with R913 100 k pull-down, and feeds the four gates through the existing 100 Ω resistors. GATE_12V exists only while SW_24V is on. The draw is ~0.7 mA from GATE_12V while the brakes are released; GATE_12V's 1.5 k feed gives 2.7 mA even at a 16 V pack.
- **Q901–Q904: BUK9M120-100EX** (Nexperia, 100 V, 11.5 A, 119 mΩ, LFPAK33, per KiCad's library data), about 0.15 W each at 1 A. It is a "BUK9" logic-level part, so it would still work if GATE_12V sagged.
- **Q706 (and DNP Q707): DMN10H220L** (Diodes Inc., 100 V, 1.6 A, SOT-23, per KiCad's library data), now with a 12 V gate.
- **The spec's GATE_12V can't drive Q706:** it exists only after SW_24V is on, and SW_24V needs the contactor closed first. Instead, the 12 V comes from CHAIN_K, which is live exactly when the contactor may close. Q721 (logic-level) pulls Q722 (BSS84, with 100 k/47 k and a 15 V Vgs clamp, D721) on. Q722 feeds R758 10 k into CON_G, clamped by D722 BZT52C12. That draws ~1.7 mA at 29.4 V and 0.4 mA at 16 V, only while armed.
- **Turn-off:** when K_BUF falls, CON_EN drops, so Q721 and Q722 turn off and R718 discharges CON_G (~0.3 ms). If CHAIN_K itself collapses, the gate supply goes with it.
- The other 3.3 V-driven FETs (60 V, small current) stay "Rds(on) spec'd at Vgs 2.5 V": those exist.

**7.** R309 (100 k) pulls U305's input CH_TXD_R to GND, so it doesn't float without USB.

**8. LM74700.** I couldn't confirm the CATHODE's negative abs max: no datasheet was read. **D723 (SS36, 3 A 60 V Schottky, new) holds SW_24V above about −0.5 V** when Q710 opens with the pump running. It shares the pump's freewheel current with D1002, so its size is TO VERIFY against the pump. DNP it only if the datasheet allows −2 V on CATHODE. VCAP goes to ANODE (from memory): C716 is already wired that way.

**9.** `safety_diagram.py` checks every wire against the netlist; see "ERC (Draft3)".

**10.** Tracker UART level (1.8 / 2.8 / 3.3 V) stays open. **The buffers' supply sets it:** U1103/U1104 run from TRK_3V3 (U1102). A 1.8 V or 2.8 V module needs a different LDO there. Noted on the parts and in open items.

**11.** R310 (100 k) pulls GPIO3 (U0RXD) up to always-on 3V3 on the ESP32 side of U305. It draws nothing while U305 is high-Z or driving high.

**12. P7 opto.** R751 is now **10 k 1 %, 1206** (was 15 k 0805). At a 16 V pack the LED gets 1.4 mA, so the transistor sinks ≥ 140 µA at a 10 % worst-case CTR, against 30 µA needed (×4.6). That's 80 mW at 29.4 V. Whether K1 and the contactor themselves stay pulled in at ~16 V is open item 23.

**Kept from Draft2 (restated):** SW_24V comes on more than 1.2 s after CHAIN_K at worst case (1.40 s), and every delay resets fully on every CHAIN_K drop. See "Timing" for Start → SW_24V.

## Draft2 vs Draft1

All designators below are Draft2's.

**Blockers**

1. **Precharge timeout (B2).**
   - Precharge now runs only inside a hardware window, PRE_WIN: about 1.1 s from CHAIN_K rising.
   - The window ends at once if CHAIN_K drops.
   - It is also ANDed with CHAIN_K in hardware.
   - Parts:
     - U706 '123: B and CLR = K_BUF;
     - R737: PRE_WIN pull-down;
     - Q709 now gated by PRE_WIN, in series with Q717 gated by CHAIN_K;
     - D717: a second S2M in series, so precharge alone stays at least ~1 V below the pack.

2. **SW_24V needs CHAIN_K AND a delay AND "contactor closed" (B1).** SW_24V comes on only when all three hold.
   - **Delay:** starts only when PRE_WIN ends. RC R738/C712 is held at 0 by Q718 during PRE_WIN, then feeds Schmitt U704.
   - **Contactor closed:** MOTOR_BUS within ~0.6 V of CHAIN_K.
     - Sensed by U707 (TLV7031, nano-power) with ~2 V hysteresis (R742).
     - Dividers R740–R744, 0.1 %.
   - **Selector:**
     - R745 (fitted) takes the comparator;
     - R746 (DNP) takes a contactor AUX contact instead, on J702 pins 3-4, with its parts R748–R750 and D719 also DNP.
   - **AND:** U705B ANDs the delay with "contactor closed" and drives Q712.
   - **Drop-out:** Q711 still drops SW_24V the moment CHAIN_K drops.

3. **CHAIN_K negative swing and Q706 turn-off (B3).**
   - **Clamp:** D715 from GND to CHAIN_K.
   - **Squared-up CHAIN_K:** U703A turns K1_SENSE into K_BUF, a clean 3.3 V copy of CHAIN_K.
   - **Contactor delay:** R717/C706 (now an RC to Schmitt U703B, ~0.5 s), reset at once by D716.
   - **Q706 gate:** CON_EN = K_BUF AND CON_DLY (U705A), through R735.
     - Q706 turns off within gate-delay time when CHAIN_K drops.
     - A fast re-arm restarts the delay.
   - **Q706 rating:** 100 V, logic-level, Vds at most ~65 V.
   - **K1_SENSE:** D703 is now a BAT54S, so it is clamped below GND as well.

**Should-fix**

4. **Brakes engage fast on a trip (S1).**
   - **Gate logic:** U901 (74LVC1G3208): BRAKE_GATE = (BRAKE_RELEASE OR bypass) AND SW_24V-on.
   - **Bypass:** J905 is now a single shunt that drives the brake gates, not the drains.
   - **Release path:** with the FETs off, each coil dumps into its own ES1D plus 24 V zener, never through the pump's diodes.
   - **No series diode in BRAKE_PWR:** it would sit in the conducting direction and change nothing.

5. **SW_24V sense to TCA9534 P6 (S2).**
   - Divider R910/R911, BAT54S clamp D909, filter C902.
   - A second series element in the brake feed is a stage-2 option.

6. **K1 coil sense across the coil, to P7 (S3, 6b).**
   - U709 LTV-817S: its LED and R751 15 k sit in parallel with the coil.
   - Its transistor pulls P7 LOW against R752 (100 k on always-on 3V3). **LOW = coil energised.**
   - Force-guided-contact relays are a stage-2 option.

   **6a.** Every TCA9534 sense now runs on always-on 3V3.
   - Draft1's P1 pull-up R714 was on 3V3_PERIPH. It is now 1 M to 3V3.
   - P2, P6, P7 and the TCA9534 itself are on 3V3.

7. **Gate drive (S4).**
   - **3.3 V-driven FETs** are now "Rds(on) spec'd at Vgs 2.5 V (TBD)": Q402, Q701, Q703, Q704, Q705 (DNP), Q709, Q712, Q715, Q718 and Q303.
   - **R708** is now 10 M, so CHG_INH_N sits at ~3.27 V.
   - **Q706** is logic-level and driven through the Schmitt stage.

8. **Charge-inhibit input protection (S5).**
   - R801 is now 10 k in series, with D802, a 5.6 V zener to GND.
   - Why a zener rather than a BAT54S: see "Deviations".

9. **J_STOP pin order (S6).** J701 is now an 8-pin Micro-Fit:

   | Pin | Signal |
   |---|---|
   | 1 | STOP_OUT |
   | 2 | GND |
   | 3 | STOP_RET |
   | 4 | GND |
   | 5–6 | ESTOP pair |
   | 7–8 | Start |

   ESTOP_SENSE now has R713 (10 k) in series and D720 (5.6 V zener).

10. **Ratings (S7).**
    - **Brake FETs Q901–Q904:** 100 V, logic-level, rated at 2.5 V (TBD).
    - **D712 Schottky replaced** by an ideal diode: U708 LM74700 plus N-FET Q719 and C716. It is powered from SW_PRE, so it draws nothing while parked.
    - **SW_24V budget ≤ 12 A:** F1001 is now 10 A (pump ≤ 8 A); F901 stays 5 A (brakes 4 × 1 A).

11. **No back-feed into unpowered parts (S8).**
    - **ESP32 TX into the CH340C:** U304, an Ioff buffer on USB_3V3, isolates the CH340C's RX from U0TXD.
    - **CH340C TX into the ESP32:** U305 buffers CH340C TXD → U0RXD and goes hi-Z without USB (Q303, R307, R308). This is a builder addition: U0RXD's pull-up would otherwise feed the unpowered CH340C.
    - **Tracker:** MODEM_TX and GPS_TX go through U1103/U1104, powered from a tracker-side LDO (U1102).

**Nits and drafting**

12. Start one-shot R704 = 49.9 k with 1 µF: about 50 ms.
13. LED resistors R732 and R733 are 15 k 0805, about 50 mW at 29.4 V.
14. F102 is noted as not field-replaceable, with a PTC suggested.
15. Bus-fall time reads "about 3 s (depends on the drivers' capacitance; measure)" everywhere.
16. R408 (TRK_EN pull-down) is now 4.7 k, so TRK_EN idles at ~0.3 V. Firmware should disable GPIO27's internal pull-up.
17. Readable safety chain:
    - the SVG above;
    - sheet 7's notes now state the sequence;
    - text overlaps fixed (rotated parts' field justification, and wider cells).

**6c–6f:** see "Timing".
- The watchdog's C602 is now 1 µF C0G (6d).
- The heartbeat coupling cap C601 is now 10 nF (6f).

## Timing

`Scripts/design_calcs.py` prints every figure below. Its inputs:
- **SRC** (researcher's file): '123 K 1.0–1.1 (TI SCES586E, at 10 k / 0.1 µF; not given for Cext ≥ 1 µF); '123 Rext/Cext pin leakage ±0.25 µA; TLV7031 offset 8 mV max at 25 °C (10 mV assumed over temperature), internal hysteresis present (value not found).
- **Estimates, TO VERIFY:** 74LVC1G17/2G17 VT+ 1.3–2.0 V at 3.3 V; X7R −25 % / +10 % (tolerance, temperature and DC bias together); resistors 1 % (taps 0.1 %) at 100 ppm/K; C0G ±5 %; 3V3 3.2–3.4 V; BAS416 reverse leakage 0.1 µA hot; contactor pull-in 50 ms; K1 operate 3–10 ms.

**The comparator timers** (contactor, PD_OK, PRE_WIN): t = τ · ln(1 / (1 − k)), τ = 1 M × 2 µF C0G. The minimum takes the low cap and resistor, the comparator offset against the timer, 3V3 at 3.2 V and the BAS416's leakage charging the node; the maximum the opposite. TLV7031 input bias (pA, est) is negligible. No LVC input sits on these nodes, so the Draft3 "datasheet max" case (LVC ±5 µA) no longer applies to them. It still applies to the short SW RC (R738/C712 into U704).

**6e. SW_24V turn-on, and Start → SW_24V** (min / typ / max). SW_RC starts only once PRE_DONE is set: PRE_WIN has run and ended, and PD_OK was high when it ended.

| Stage | Parts | min / typ / max |
|---|---|---|
| Start → CHAIN_K | debounce R703/C701 into U701, plus K1 operate | 0.01 / 0.02 / 0.03 s |
| Contactor delay | R717 / C706 + C723 shared timer, U713 at 0.298 × K_BUF | **0.63 / 0.71 / 0.79 s** (spec: 0.6–0.8 typ, ≥ 0.45, ≤ ~1.0) |
| PD_OK | same timer, U714 at 0.506 × K_BUF | **1.25 / 1.41 / 1.59 s** (≥ 1.2 s asked) |
| PRE_WIN | R736 / C710 + C719, U706 at 0.623 × K_BUF (Draft5) | **1.72 / 1.95 / 2.21 s** |
| Contactor closed (+50 ms pull-in) before PRE_WIN's minimum, by at least | | **0.88 s** (≥ 0.2 s asked) |
| PRE_WIN's minimum after PD_OK's maximum, by | | **0.13 s** (a good arm always latches 1) |
| SW delay after PRE_WIN | R738 100 k, C712 1 µF X7R, U704 | 0.04 / 0.07 / 0.11 s (0.03–0.15 s at every LVC datasheet max) |
| **CHAIN_K → SW_24V** | | **1.76 / 2.02 / 2.33 s** (2.37 s at every datasheet max) |
| **Start → SW_24V** | | **1.77 / 2.04 / 2.36 s** (2.40 s at every datasheet max) |

- **Draft5 model:** the maxima now include the reset FETs' off-state leakage (0.1 µA hot, est), which discharges the timers. The 10 nF tap filters settle long before any crossing and don't move the delays.
- **Minimum > 1.2 s with two independent timers.** PRE_WIN alone gives ≥ 1.72 s. If PRE_WIN is cut short, PD_OK (≥ 1.25 s) must also be high when it ends, or SW_24V stays off.
- **Firmware's ~2.5 s:** met (2.40 s at worst).
- **Single-part failures in the timers:** an open timing cap halves that timer's τ. The shared timer then gives a 0.32 s contactor delay and PD_OK at 0.6 s, but SW_24V still waits for PRE_WIN (≥ 1.72 s). PRE_WIN's cap open ends the window early, PD_OK is still low, so it latches 0. A shorted cap, an open timing resistor or a lost tap: that timer never fires. The contactor then never closes, or PRE_DONE never sets (SW_24V off), or PRE_WIN never ends (precharge stays on until F703 opens; SW_24V off).
- **Reset on every CHAIN_K drop or coil drop (K_BUF low):** Q724/Q725 hold both timers at 0 V (Draft5); U710's CLR clears PRE_DONE at once; U706 loses its supply (PW_END = 0) and R755 its source (PRE_WIN = 0); U713's output gates nothing once K_BUF is low (U705A). D716 + R753 and D724 + R766 (1 k, Draft6) are the backup dump into K_BUF (~10 ms); D718 + R754 dump C712 into PRE_DONE.
- **Re-arm at any time (Draft5):** the timers start from exactly 0 V, so every re-arm gets the full table above: contactor ≥ 0.63 s, CHAIN_K → SW_24V ≥ 1.76 s. (Draft4's diode-only reset left ~0.4 V, which shortened a fast re-arm; open item 28 is closed.)

**6c. SW_24V turn-off after CHAIN_K drops: about 1–3 ms (estimate),** under the 10 ms target, whatever MOTOR_BUS is doing. (Unchanged mechanism.)

1. CHAIN_K collapses in microseconds: the contactor coil's freewheel through D715 pulls it to about −0.5 V.
2. SW_ON_K follows within a few µs and turns Q711 off. SW_EN drops via K_BUF → PRE_DONE at the same time.
3. R724 (100 k) pulls Q710's gate to its source. For an SQD50P06-class part (~4–5 nF input capacitance) that is about 0.5 ms per time constant, so 1–3 ms to get below threshold.

**Correction to Draft2's 6c:** Draft2 said "the comparator only gates turn-on". That was wrong: MB_SEL fed SW_EN all the time, so a ~2.6 V sag dropped SW_24V. **In Draft3, while armed, the comparator logic drops SW_24V only if MOTOR_BUS falls below 60.5 % of CHAIN_K** (the contactor really dropping out), not on ordinary sag. Once dropped, SW_24V comes back only when the bus is again within ~0.5 V of CHAIN_K. That has no delay, because SW_DLY is still high. The brakes then release with the bus already up.

**Brake gate timing:** on in ~15 µs (Draft4: R914 4.7 k into ~4 nF of gate, clamped at ≤ 8.7 V by D910). Off in ~0.3 ms after BRAKE_GATE falls: R913 plus the four 100 k gate pull-downs discharge the gates. The coil release time dominates.

**6d. Watchdog timeout** (U601; Draft4: R605 165 k, jumper resistors 165 k / 71.5 k, 1 %; C602 + C604 + C605 = 3 µF C0G ±5 %; K 1.0–1.1 SRC; ±0.25 µA pin leakage SRC).

| Jumper | Rt | min / typ / max, −20 to +70 °C |
|---|---|---|
| open (fail-safe) | 165 k | 0.45 / 0.52 / 0.59 s |
| 1-2 (default) | 82.5 k | 0.23 / 0.26 / 0.29 s |
| 2-3 | 49.9 k | 0.14 / 0.16 / 0.18 s |

TI characterises K only up to 0.1 µF; these use K 1.0–1.1 at 3 µF, so **measure on the first board** (open item 26). U701's Start pulse (49.9 k × 1 µF X7R): 0.04 / 0.05 / 0.06 s.

**6f. Heartbeat coupling.**
- **Coupling cap:** C601 is now 10 nF. With R603 (100 k), τ = 1 ms against Firmware's 10 ms toggle, so every rising edge reaches the full 3.3 V.
- **Undershoot:** R604 (1 k) into B limits the falling-edge current to ≤ ~2.6 mA, decaying in ~10 µs, against the '123's IIK rating of −50 mA (SRC).
- **Schmitt trigger on B: confirmed (SRC):** A and B are Schmitt inputs; CLR is not (U601's CLR is tied to 3V3). IIK −50 mA is confirmed too (SRC).

**6b / Draft3 item 12. P7 opto (U709).**
- **R751 is 10 k 1 % (1206).** Draft5: it feeds U709's and U715's LEDs in series. At a 16 V pack the coil sees ~15.5 V, so the LEDs get (15.5 − 2 × 1.4 V)/10.1 k ≈ 1.26 mA.
- **Current P7 needs:** the transistor must sink at least 30 µA (100 k to 3.4 V, read below 0.4 V).
- **Margin:** with CTR derated to 10 % worst case (low LED current, temperature, ageing), each opto sinks ≥ 126 µA at 16 V (×4.1), ≥ 165 µA at 20 V and ≥ 258 µA at 29.4 V.
  - The 50 % minimum CTR at 5 mA comes from KiCad's library description; the 10 % derating is my estimate.
- **Dissipation:** R751 takes 80 mW at 29.4 V; the LED current is 2.7 mA.
- **Reverse voltage:** the LED sees only the 1N4148W's −0.7 V in reverse. If K1's flyback ever gets a zener or TVS, add a diode across the LED.

## Deviations from the spec, and builder additions

**Kept from Draft1:**
- the TRIPPED LED lights only while awake;
- J402, J_START_SENSE, is a separate connector;
- TVS D103 on MOTOR_BUS;
- the CH340C runs at 3.3 V;
- the 74LVC2G66 stays next to the TCA4307;
- the STM32 pin choices are mine;
- the watchdog jumper works as described above;
- ESTOP option B is inverted and draws ~21 µA if fitted.

**New in Draft2:**

1. **5.6 V zener clamps to GND, not BAT54S, on the charge-inhibit and e-stop inputs** (items 8 and 9).
   - At 29 V through 10 k, a BAT54S would push ~2.5 mA into 3V3. While parked, the buck can't sink that, so 3V3 would rise.
   - A BZT52C5V6 sends that current to GND instead.
   - LVC and TCA9534 inputs tolerate 5.5 V (abs max 6.5 V).

2. **The comparator runs from always-on 3V3, not "only while armed"** (item 2).
   - It draws 315 nA (KiCad library description). Its divider inputs sit at 0 V while parked.
   - On a switched rail, its output would be undefined and its inputs would back-feed through the dividers.
   - Thresholds track CHAIN_K (Draft2 values; **superseded in Draft3**, see "Draft3 vs Draft2" item 1):

     | CHAIN_K | ON when MOTOR_BUS is above | OFF when MOTOR_BUS is below |
     |---|---|---|
     | 22 V | CHAIN_K − 0.50 V | CHAIN_K − ~2.5 V |
     | 25 V | CHAIN_K − 0.57 V | CHAIN_K − ~2.6 V |
     | 29.4 V | CHAIN_K − 0.67 V | CHAIN_K − ~2.7 V |

3. **A second precharge diode (D717).**
   - Item 2's argument, "precharge drops at least a diode plus 47 Ω × load", fails when the drives draw almost nothing: one diode at µA drops only ~0.4–0.5 V.
   - With two, precharge alone stays at least ~1.0–1.4 V below the pack.

4. **Hysteresis while driving** (Draft2; **replaced in Draft3** by the 60 % hold comparator).
   - The contactor, cable and fuse drop at 80–160 A could approach 1 V.
   - The ~2 V hysteresis keeps SW_24V on unless that drop exceeds ~2.5 V. **Measure the drop at full current.**
   - The DNP aux-contact option avoids this question entirely.

5. **U305, a buffer from the CH340C's TXD to U0RXD**, goes beyond item 11's TX-only ask.

6. **K_BUF.** All timing RCs charge from a Schmitt-squared copy of CHAIN_K, so the delays don't depend on pack voltage.

**New in Draft3 (where I departed from the spec's wording):**

1. **Item 1: two comparators instead of a bigger R742.** That gives a true 60.5 % ratio, and no single failure can fake "contactor closed". R742 is reused as the divider's middle resistor.
2. **Item 2: 22 k, not ~18 k,** so the senses meet the added 16 V requirement with margin.
3. **Item 3: R802 (CHG_INH_N pull-up) 100 k → 68 k,** from the "same check on every zener-clamped input".
4. **Item 4: both options at once, in effect.** A missing PRE_WIN holds SW_RC at zero (the PRE_DONE latch), and the RCs use 100 R-limited silicon resets. The contactor RC got the same treatment (R717 100 k).
5. **Item 5: PRE_WIN uses C0G** (3 × 1 µF) so its minimum carries the 1.2 s requirement.
6. **Item 6: Q706's 12 V comes from CHAIN_K, not GATE_12V** (GATE_12V doesn't exist until after the contactor closes).
7. **Item 8: D723 is fitted by default,** because the CATHODE rating couldn't be checked.
8. **R747 10 M** (was 100 k): fixes a latent Draft2 idle-current bug (see item 1).

**New in Draft4 (where I departed from the spec's wording):**

1. **Items 2, 4 and 10: comparator ratio timers instead of Schmitt RCs and the U706 '123.** Item 2 asked only for a separate RC on K_BUF into U710's D. But an RC on D would be a slow node on a standard CMOS input (item 12), and a Schmitt RC can't meet item 4's 0.45–1.0 s window. Item 10 then made the '123 PRE_WIN impractical: ~10 µF at ≤ 200 k, no C0G. Three TLV7031s (U713, U714, U706) and two C0G RCs now set all three times, with ±7–11 % spread and no LVC leakage on the nodes. Cost: two more comparators (~0.7 µA on 3V3), four 1 µF C0G, five 0.1 % resistors.
2. **Item 2's RC is shared with the contactor delay** (one 2 µF timer, two taps). PD_OK's job is to back up PRE_WIN, and PRE_WIN's own timer is fully separate, so one failed part can't make both short. The contactor and PD_OK sharing a cap only means an open cap shortens both, which the table covers.
3. **Item 5: the brake gates are clamped to ~8 V** (R914 + D910) rather than divided, or swapped for a BUK7 part. A divider strong enough to switch four gates quickly would take several mA from GATE_12V, which has ~4 mA at a 16 V pack.
4. **Item 9: R1004 680 Ω,** a bit lower than needed on paper, for margin against the unknown pump gate charge.
5. **U703B reused** for the CHG_INH_N Schmitt copy (item 12), and U801 changed to a 74LVC1G14.

## Open items

| # | Item | Kind |
|---|---|---|
| 1 | **LMR36520ADDAR pinout** (U201, U1101, U1301). The project symbol is copied from the LMR36510ADDA. Also check the EN wake threshold against TRK_EN's ~0.3 V. | Unverified pinout |
| 2 | **TCA4307 pinout and unpowered state** (U503, U502). | Unverified pinout |
| 3 | **K1 (G5V-2) NC/NO pin roles.** | Unverified pinout |
| 4 | **LTV-817S pin roles** (1 A, 2 K, 3 E, 4 C; U709 and U715) and their CTR at ~1.26 mA (10 % worst case assumed). | Unverified pinout |
| 5 | **Gate roles read from KiCad graphics:**<br>- 74LVC1G3208 (U901): pins 1 and 3 OR, pin 6 AND;<br>- 74LVC1G0832 (U712): pins 1 and 3 AND, pin 6 OR (standard CMOS inputs: SRC);<br>- 74LVC1G175 (U710): 1 CLK, 3 D, 4 Q, 6 CLR active-low.<br>Check TI's function tables. | Unverified pinout |
| 6 | **LM74700 (U708):**<br>- CATHODE negative abs max: D723 (ES2D, Draft4) is fitted until it's known;<br>- VCAP to ANODE (from memory) and its value;<br>- EN tied to ANODE. | Unverified |
| 7 | ~~SN74LVC1G123 inputs~~ **Closed in Draft4:** B is Schmitt and IIK is −50 mA (SRC); U706 is no longer a '123, so the CLR-with-B question is moot. | Closed |
| 8 | **J_CHG_INH pinout** (meter it) and **XT60 polarity**. | Unverified pinout |
| 9 | **Tracker:**<br>- PWRKEY level;<br>- EN driven from 3.3 V logic;<br>- **UART level (1.8 / 2.8 / 3.3 V): open until the module is picked.** The buffers' supply (U1102, TRK_3V3) sets it. | Unverified interface |
| 10 | **Timing constants:**<br>- '123 K at Cext ≥ 1 µF (U601, U701; K 1.0–1.1 is SRC only up to 0.1 µF);<br>- TLV7031 offset over temperature, its hysteresis value, and its power-up behaviour when fed from K_BUF (U706);<br>- LVC Schmitt VT+ (now only on the SW RC);<br>- BAS416 hot leakage;<br>- contactor pull-in time;<br>- K1 operate time. | Values to verify |
| 11 | **FETs to confirm:**<br>- candidates Q706/Q707 DMN10H220L and Q901–Q904 BUK9M120-100EX: check SOA for the coil flyback, and thermals at the real coil current; BUK9M120 VGS max (±10 V assumed from a snippet; gates now clamped ≤ 8.7 V);<br>- Q704 BSS138 Vth 0.8–1.5 V (from memory); Q722 ZXMP6A13F (60 V);<br>- the small N-FETs marked "Rds(on) spec'd at Vgs 2.5 V (TBD)" (60 V; these exist);<br>- P-FETs Q101, Q710 and Q708;<br>- Q713. | Values to choose |
| 12 | **Other values:**<br>- F702, the PTC (TO SIZE);<br>- 1 µF C0G in 1206 (C602, C604, C605, C706, C723, C710, C719): available? 1210 is the fallback;<br>- C712: 1 µF X7R 0805 loss under DC bias (short SW delay only);<br>- STM32 crystal caps. | Values to choose |
| 13 | **Contactor-path voltage drop at stall current:** measure breaker + e-stop + contactor + cable on the first robot, and confirm the 60.5 % hold threshold clears it. | Measure |
| 14 | **MDDS30 bus capacitance and idle draw.** They set the bleed and decay times (~3 s) and the precharge: at ~10 mF, 47 Ω gives τ ≈ 0.5 s, and then 47 Ω or the window must change. | Measure |
| 15 | **R723 and F703:**<br>- R723's pulse rating for 16 W × 2.04 s (33 J);<br>- F703's trip temperature, DC rating and mounting against R723. | Values to verify |
| 16 | **DNP EN-pulse link (R709/Q705)** conflicts with the watchdog. **J_CONTACTOR2.** | Owner's call |
| 17 | **J_POWERSTAGE:** 13 signals on 10 pins (it's a placeholder). | Simplification |
| 18 | **Footprints:**<br>- HY2.0 (vertical footprint vs right-angle part);<br>- Keystone fuse holder;<br>- HYG025 on TDSON-8-1 (Q1001, Q719);<br>- F703's axial footprint. | Footprint |
| 19 | **Parts with LCSC "unknown"** need a stock check. C1858395 is the wrong LMR36520. | Sourcing |
| 20 | **Bulk-cap leakage** (C101, C209) and **hot FET leakage**, against the idle budget. | Idle budget |
| 21 | **Firmware notes:**<br>- **Draft6 (checker's W1 notes):** no heartbeat while P2 is high and P7 shows the coil off; P2 and P7 rising with no Start seen on GPIO39 = re-arm without Start (a welded K1): stop the heartbeat and latch the fault; poll P2/P7/P6 at ≥ 20 Hz, or use the TCA9534's INT pin;<br>- **Draft5:** P2 high with P7 showing the coil off = welded pole B: alarm; the board stays disarmed (contactor open, bleed on, brakes on) but CHAIN_K draws ~2 mA;<br>- disable the GPIO27 and GPIO13 pull-ups before sleep;<br>- GPIO3 now has an external 100 k pull-up (R310);<br>- keep GPIO25/33 hi-Z or high in sleep;<br>- toggle HEARTBEAT from the CPU;<br>- P7 LOW = coil on;<br>- P6 on while P7 is off = SW_24V stuck on;<br>- P2 on while P7 is off = welded pole B;<br>- P6 off while P2 and P7 are on, beyond ~2.5 s = no SW_24V: a timer or PRE_DONE fault, or the contactor dropped out;<br>- SW_24V can come on from 1.76 s after CHAIN_K (1.77 s after Start);<br>- **checker's rules (Draft4):** P6 less than ~1.3 s after P2 = fault; P6 on with no bus on GPIO35 = fault; GPIO35 stepping from 0 to pack with no ramp = precharge skipped. | Firmware |
| 22 | **Zener leakage at 3.3 V:** Draft4 took the fallback, R714 = 100 k: D720 (BZT52C5V1) must leak ≤ ~8.6 µA hot. IR still unknown (SRC: not found for BZT52C5V1 or MMSZ4689). | Values to verify |
| 23 | **K1 (G5V-2) and the LEV100 contactor at a ~16 V sag:** SRC snippets (unverified): G5V-2 must-operate 18 V, must-release 1.2 V, 1152 Ω; LEV100A5ANG operate 16 V, release 2.4 V; both LEV100 versions 96 Ω. So both hold at 16 V, and Start may not pull K1 in below ~18 V (fine: at-rest arming is above 21 V). Confirm from datasheets. | Values to verify |
| 24 | **TLV7031 offset** (U707, U711, U713, U714, U706): 8 mV max at 25 °C (SRC). On U707 that moves the ON threshold by ±0.13 V at the bus (±0.16 V with 10 mV hot), on top of ±0.06–0.12 V from resistors: ON stays between ~0.1 V (16 V pack) and ~0.9 V (29.4 V) below CHAIN_K. In the timers it's included. | Values to verify |
| 25 | ~~D723 vs the pump~~ **Closed in Draft4:** D723 carries the brake coils' and wiring inductance's current only, not the pump's (checker). ES2D, 2 A. | Closed |
| 26 | **Measure each '123 timing on the first board** (U601 at each jumper, U701): TI gives no K for Cext ≥ 1 µF. | Measure |
| 27 | **Contactor aux option:** the DNP aux contact on J702 3-4 needs the **LEV100H5ANG** (TE 1618412-8); the LEV100A5ANG has no aux (SRC). | Part choice |
| 28 | ~~Fast re-arm~~ **Closed in Draft5:** Q724/Q725 hold the timers at 0 V while K_BUF is low; every re-arm gets the full delays. | Closed |
| 29 | **GATE_12V budget at 16 V:** UCC27511 quiescent current and the pump FET's gate charge × PWM frequency, against ~4.4 mA from R1004. | Values to verify |
| 30 | **TLV7031 power-on:** confirm it holds its push-pull output low during power-on (U706 is powered from K_BUF through R763), and its maximum Iq (R763 drop) and input-clamp current rating. | Values to verify |
| 31 | **Reset FET leakage** (Q724, Q725): at ≤ 2 V Vds and hot it lengthens the timers; at 1 µA PD_OK's maximum would pass PRE_WIN's minimum (a good arm latches 0). Pick parts with a low specified IDSS, or measure on the first board. | Values to choose |
| 32 | **D910 failing open** puts up to 12.7 V (GATE_12V) on the brake gates. That is fine only if the BUK9M120's VGS rating covers it (±10 V assumed from a snippet). Confirm the rating; if it's ±10 V, consider two zeners in parallel or a ±20 V part. | Values to verify |
| 33 | **D715's hot reverse leakage** (Schottky GND → CHAIN_K): it is a parked drain only with a welded pole B, but a silicon fast diode (as D723) would cut it. | Values to choose |
| 34 | **Measure D720's leakage on the first board** (hot). If it allows, return R714 to 220 k or higher (−18 µA on 3V3 parked). | Measure |
| 35 | **Stage 2: a PD_OK self-test input for firmware.** P3/P4 belong to the STM32 option and P6/P7 are used, so it needs a spare input (or a second expander). | Stage 2 |
| 36 | **ARMED LED on CHAIN_K** (D713 via R732, ~1.5 mA): it is lit whenever CHAIN_K is live, including a welded pole B with the coil off (useful as a fault cue, but it is the largest load in that state). Owner's call: leave it, or gate it with K_BUF. | Owner's call |
| 37 | **U719 (74AUP1G74) set/reset behaviour:** confirm from TI's datasheet that ~PRE and ~CLR both low gives Q = H, and that the AUP part (or an SN74LVC1G74DCU drop-in) is the one to buy. KiCad's stock library has no 74LVC1G74 symbol; the pins come from its 74AUP1G74 symbol. | Values to verify |
| 38 | **Stop-loop sensing (held for later, per Wags 2026-12-22).** As fitted (option A), P1 reads only the e-stop's own NC contact 2 (J_STOP 5-6; HIGH = pressed, or wire broken, or J_STOP unplugged). A radio-stop trip, or a loop wire broken in the cable or at the receiver, darkens P2 and P7 while P1 reads released. Firmware can then restart the heartbeat, and on the loop's return, with a welded K1, WDT_OK can stay high for up to about 0.65 s with the watchdog jumper open (one 50 ms poll plus the 0.59 s maximum timeout; about 0.35 s at the default jumper fit), longer if an OLED fault delays the poll. Consequence: SW_24V and the brakes can't come on (they need at least 1.76 s). The contactor coil can be driven for a few ms if a Start comes right at the return (within about 0.01 s); it could close briefly only with a longer delay before WDT_OK falls (a delayed poll). **Option B (DNP)** senses STOP_RET itself (R_ES_B_TOP 1 M / R_ES_B_BOT 150 k; HIGH = loop closed; remove R_ES_A and R_ES_PU) and closes the gap for every break upstream of K1, a blown F_SAFETY included. **As drawn it fails at a low pack:** the ratio of 0.130 gives P1 about 2.09 V at 16 V, below the TCA9534's VIH of 2.38 V, so it reads "loop open" below about an 18.3 V pack. It needs a ratio of about 0.18, for example 1 M / 220 k (2.9 V at 16 V, 5.3 V at 29.4 V, where D720 just starts to clamp; about 13–24 µA). Cost as drawn: about 21–26 µA from the pack whenever the loop is closed, deep sleep included; net about +15 to +20 µA after removing option A's pull-up, which uses up the margin to the 60 µA parked target. P1 would also no longer tell an e-stop press from a radio stop. A higher-value divider (about 5 µA) also needs the ~0.18 ratio, and checking for leakage and noise. Firmware's rule (no heartbeat until P1 has read released for 200 ms) closes the gap for e-stop presses with either option. | Owner's call (later) |

## Idle-current audit

**Draft6 changes to this audit:** U718 and U719 on always-on 3V3, ≈ +0.2 µA typ on 3V3 (est), ≈ +0.04 µA from the pack. Parked, U719 sits cleared (K1_ON low) and U718's input is low: nothing else draws. R753/R766 and C727 draw nothing. The totals below are unchanged.

**Draft5 changes to this audit:** none while parked. U715's LED is dark (no coil current), so R768 draws nothing. R767 (KB_N pull-up) draws nothing (Q723 off). U716 and U717 add ~0.2 µA typ on 3V3 (LVC, est). The reset FETs, tap filters and Q726 add nothing. Net: **≈ +0.04 µA from the pack**, so the totals below are unchanged. While armed: R767 and R768 add 33 µA each on 3V3.

**Draft4 changes to this audit:** R714 100 k (+18 µA on 3V3 while the e-stop's 2nd contact sits closed, ≈ +3.4 µA from the pack); U713 and U714 on always-on 3V3 (+0.67 µA on 3V3); U706 now powered from K_BUF (0 parked). The new taps, timers, R755 and the brake clamp sit on K_BUF or GATE_12V: 0 parked. Net effect: about **+3.5 µA from the pack**.

**Draft3 changes to this audit:** R714 220 k (+11.7 µA on 3V3 while the e-stop's 2nd contact sits closed), U710/U712/U902 and U711, and R747 10 M. The parked-comparator bug is fixed (Draft2 could hide ~35 µA there). Net effect: about +2.5 µA from the pack.

**Conditions:** parked. ESP32 asleep, PERIPH off, CHAIN_K and MOTOR_BUS dead, tracker off, charger unplugged.

**Where the figures come from:**
- **DS:** a datasheet figure quoted in the spec or in KiCad's library description.
- **Ohm's law:** calculated from the resistor values.
- **est:** my estimate. No datasheet was read here.

**3V3 → pack conversion:** 3V3 currents are referred to the pack at 25 V, assuming ~70 % buck efficiency at light load: multiply by about 0.19.

| Item | Idle current | Source |
|---|---|---|
| LMR36520 3V3 buck, no-load Iq | ~26 µA from the pack | spec (a DS figure, not re-read) |
| R101, 4.7 M reverse-FET gate resistor | 2.1 µA at 25 V, 3.1 µA at 29.4 V, from the pack | Ohm's law |
| R201/R202 buck FB divider (1 M / 432 k) | 2.3 µA on 3V3 | Ohm's law |
| R203/R204 TPS2116 PR1 divider | 1.65 µA on 3V3 | Ohm's law |
| R802 (68 k) + R708 (**10 M**) on CHG_INH_N | **0.33 µA** on 3V3 (Draft1: 3.0 µA) | Ohm's law |
| R714, **100 k** ESTOP pull-up (Draft4; on 3V3) | **33 µA** on 3V3 if the e-stop's 2nd contact sits closed (normal parked state); 0 if open | Ohm's law |
| D802 (5.6 V) and D720 (5.1 V) zeners at ≤ 3.3 V | < 0.1 µA each typical (D720 bypassed while the contact is closed) | est |
| ESP32 in deep sleep | ~10 µA on 3V3 | est |
| TPS2116 and TPS22917 (off) | ~2 µA on 3V3 | est |
| TCA9534 standby | ~1 µA on 3V3 | est |
| LVC logic: U601, U701, U702, U703, U704, U705, U710, U712, U716, U717, U801, U502, U901, U902, U305 | ~0.1 µA each typical, ~1.4 µA in total, on 3V3 | est (datasheet max up to ~10 µA each) |
| TLV7031 comparators U707, U711, U713, U714 (U706 is on K_BUF: 0) | 1.3 µA on 3V3 (inputs at 0 V: outputs arbitrary, into LVC inputs only) | SRC ~335 nA typ each |
| R747, 10 M MB_SEL pull-down | ≤ 0.33 µA on 3V3 (parked comparator output is arbitrary) | Ohm's law |
| Tracker LMR36520 in shutdown | ~1 µA from the pack | est |
| SMCJ33A TVS at ≤ 29.4 V | ≤ 1 µA from the pack | est |
| FET off-state leakage at 25 °C (Q710, Q708, Q401, Q702, Q703, Q704, …) | ≤ 1 µA each max, nA typical | est |
| **C101**, 100 µF 63 V electrolytic | a few µA typical; up to 0.01CV ≈ 63 µA | est / DS class |
| **C209**, 470 µF polymer | a few µA typical; up to 0.1CV ≈ 300 µA on 3V3 (~56 µA from the pack) | est / DS class |
| **Hot FET leakage**, Q708 and Q710, in the sun (~60 °C) | 5–20 µA from the pack together, more near 125 °C | est (IDSS rises ~10× per 25–30 °C) |

Where the hot leakage goes:
- **Q710:** into SW_PRE, through Q719's body diode, then into R1004/D1001, the SW24 divider and the brake and pump paths.
- **Q708:** through R723 and the precharge diodes, into the bleed.

**Zero while parked, and why:**
- Pack-sense divider: its top is switched off.
- Motor-sense, comparator and K1 dividers: CHAIN_K and MOTOR_BUS are dead.
- R731, the bleed-gate bias: Q714 is off.
- 1 M brake-bypass resistor: SW24_SENSE is at 0.
- P7 pull-up: the opto is off.
- USB_OE_N pull-up: Q303 is off.
- R310 (GPIO3 pull-up): U305 is high-Z without USB. R309: CH_TXD_R sits at 0 V.
- R755 (PRE_WIN pull-up, Draft4 from K_BUF), the timer taps R760–R762 and R764/R765, U706: K_BUF is 0.
- R914/D910 brake clamp: GATE_12V is dead.
- Q_CON and brake gate drives: CHAIN_K and GATE_12V are dead.
- I²C pull-ups: the bus idles high.
- TCA pull-downs: they hold inputs that are already low.
- '123 Rext resistors: the timing node sits at VCC.
- Tracker-side LDO and buffers: their rail is off.
- SW24 and K1_SENSE dividers: their rails are dead.
- MDDS select pull-ups R1205 and R1206: zero as long as GPIO25/33 are hi-Z or high. They face unpowered Ioff buffers (≤ ±10 µA max each, DS class).

**Totals, from the pack:**

| Case | Total | Breakdown |
|---|---|---|
| Typical, 25 °C | **≈ 44 µA** | 26 buck + 2.6 R101 + 2 C101 + 1 tracker buck + 1 TVS/FETs + ~10 for the 3V3 loads (~53 µA on 3V3, via the buck) |
| Hot (~60 °C) | **≈ 50–60 µA** | adds the hot FET leakage: the top of this range now reaches the 60 µA target |
| At datasheet maximums | **over 60 µA** | the cap leakage alone exceeds the target |

The target is under 60 µA.

**Recommendation:** measure on the first board, or replace C209 with an MLCC bank and choose a low-leakage C101.

**Powered-down loads:** no pull or divider draws current into a powered-down load while parked. The ones that face unpowered parts:
- the MDDS select pull-ups, into Ioff buffers;
- the CH340C and tracker lines, which are now buffered.
