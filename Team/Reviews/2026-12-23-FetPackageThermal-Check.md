# FET package comparison: checker's check

*Checker (Opus, high effort), 2026-12-23. I checked `Research/FetPackageThermal-2026-12-23.md` and its CSV, the model files `Tools/Thermal/fetpkg-*-2026-12-23.*`, and the new datasheets. Read-only: my scratch work is in `chk-power/fetpkg/` and `chk-power/tools/`. Nothing was installed.*

## Verdict: sound, pass after fixes. No blockers

- **The model** is right and reproduces my run.
- **The numbers** check out against the datasheets and LCSC.
- **The ranking holds.**

Four should-fix items before it goes to the Owner:
1. **The SMD overshoot** needs a design action now, not just a bench question (S1).
2. **Paralleling weakens the driver's VDS short protection** (S2).
3. **The A5 framing:** A5 deserves to be the cost-first recommendation (S3, and my pick below).
4. **The TO-220 overshoot wording** is ambiguous (S4).

**My pick: A5 (two NTMFS5C628NL per high side), on a land that also takes the CSD18540Q5B.**
- **Why:** it's the cheapest option ($219 per 10 boards), the best stocked, and has about 2.4× less turn-off di/dt than A4. Its roughly 9 °C thermal penalty sits inside the I²·duty firmware limit every A option needs anyway.
- **The fallback:** if the bench heat run shows under about 10 °C of margin, fit A4's CSD18540Q5B on the same land, with no respin.

## What I checked

| Item | How | Result |
|---|---|---|
| **1. Model reproduces mine** | Ran `fetpkg-validate` on the shipped `.npz` | Q401 +116.6 against my +114.4 (+1.9 %); Q403 +44.8 against 44.8; heatsink +42.0 against 42.0. **Confirmed within 2 %**, and the excess is in the conservative direction (heat spread uniformly over the pad) |
| **RDS(on) iteration** | Read `loss()` and `rfac()` | Iterated per role, with each part's 25/100/125 °C factors, linear past 125 °C. The CSD18540Q5B reaches ×1.70 at 150 °C, as claimed (from a curve; fair). Done correctly |
| **Heatsink spreading** | Read `build_hs()` and `smd_temps()` | A 100 × 74 × 5 mm, k 200 aluminium base, with a uniform fin-side film fitted to a 2.0 K/W mean. It adds the flux-weighted local rise minus the mean, so there's no double count. **Right.** The base thickness and k are labelled estimates |
| **Paralleled losses** | Read `loss()` with n = 2 | Switching charge doubles at the same IDRIVE, so the transition time and total switching loss double, shared by two dies; conduction is (I/2)²·R per die. **Right** for a constant-current driver |
| **The 2.5 K/W mutual heating** | My model: 1 W in the same VBUS copper 7 mm from Q401's pad, with via-in-pad | **3.2 K/W** at the board edge (self 8.2–10.4). The npz gives 1.0–1.3 K/W between different-net neighbours 9 mm apart. So 2.5 is **slightly optimistic** for a same-net pair. Use 3–3.5: about +1–3 °C on A4/A5's estimates and about −1 A on their limits. The bounds (one pad) are unaffected |
| **DRV8701 limits** | DRV8701 datasheet: IDRIVE table (68 kΩ to AVDD = 300 mA sink), tDRIVE 2.5 µs, hold 6/25 mA, strong pull-down 490 mA, charge pump 10 mA | A4's 82 nC and A5's 104 nC charge in 0.55–0.7 µs at 150 mA, well inside tDRIVE. The IPT's 287 nC max takes 1.9 µs, still inside. The high-side gate's average draw (Qg·f ≈ 1.6–2.1 mA at 20 kHz) is well under the pump's 10 mA. I couldn't find the report's "316 nC at 38 kHz (p29)" rule in my copy, but the conclusion stands on the figures above |
| **A5 part** (`onsemi-NTMFS5C628NL.pdf`) | pdftotext | RDS(on) 2.0/2.4 mΩ at 10 V; RθJC 1.3; Vth 1.2–2.0 V; Qg 52 nC; Qgs 12 and Qg(th) 6, so Qgs2 = 6; Qgd 4.5, so Qsw 10.5; Qrr 60. **All match** the model's table |
| **LCSC, 7 parts** (product JSON, today) | — | Every 30+ price matches (see below). Stock matches, apart from NTMFS5C628NL at 5,836 against the report's 5,876 |

LCSC detail:

| Part | LCSC | Stock | 30+ price | Notes |
|---|---|---|---|---|
| CSD18540Q5B | C86513 | 445 | $2.523 | 100+ tier $2.158 |
| IPT007N06N | C122552 | 2,016 | $2.778 | — |
| NTMFS5C628NL | C145537 | 5,836 | $0.473 | — |
| CSD18536KCS | C2863602 | 5 | $7.18 | — |
| IPTC007N06NM5 | C20191622 | 17 | $3.60 | — |
| IPTC012N06NM5 | C20191624 | 0 | $8.47 | — |
| BSC014N06NS | C113391 | 29,834 | $0.970 | — |

## Should-fix

**S1. Today's SMD overshoot needs a design action now, not just a bench question.**
- **The report's estimate** of 44–59 V peak assumes a 3–6 nH loop. That's plausible only with ceramics right at each half-bridge. Layout1 has them 8–10 mm away (my Layout1 review, S3).
- **At 6–8 nH (est.)**, a single CSD18540Q5B's turn-off (Qgs2 2.5 nC / 0.3 A ≈ 8 ns, so 4.8 A/ns at 40 A) gives about 29 + 29–38 V = **58–68 V on 60 V parts**: avalanche at every turn-off is possible.
- **Gate resistors are not the lever.** The DRV8701 is a constant-current driver, so a series resistor barely changes di/dt. It matters only for damping between paralleled gates.
- **Paralleling helps a lot,** because the driver now has to move twice (A4) or 4.8× (A5) the Qgs2:

| | Qgs2 total | Turn-off di/dt | Overshoot at 8 nH | Peak |
|---|---|---|---|---|
| A1 (single) | 2.5 nC | 4.8 A/ns | ≈ 38 V | ≈ 68 V |
| A4 | 5 nC | 2.4 A/ns | ≈ 19 V | ≈ 49 V |
| A5 | 12 nC | 1.0 A/ns | ≈ 8 V | ≈ 37 V |

The table is estimates; the switching-loss cost is already in the model's Qsw.
- **Actions for Layout2:**
  - ceramics directly across each half-bridge (100 nF plus 4.7 µF);
  - a DNP RC snubber footprint across each low-side FET (SHx to LSS), sized at the bench (start near the report's 4.7 nF / 4.7 Ω);
  - one IDRIVE resistor footprint, so a slower setting is a part swap.
- **The bench:** scope SHx at 40 A before running continuous.
- **An 80 V part:** not needed now. Parallel the high side first.

**S2. Paralleling halves the high side's short-circuit sensitivity. Say so.**
- **Where it matters:** a motor terminal shorted to BUS− or ground while the high side is on bypasses the wheel shunt, which sits in the low-side return. Only the DRV8701's VDS monitor sees it: 0.8–1 V for 4.5 µs.
- **With one CSD18540Q5B** that trips at about 210–450 A (0.8–1 V over 2.2 mΩ max, hot ×1.7 to cold). **With two in parallel** it's about 430–900 A (est.).
- **To do:**
  - add the case to the protection-layer table (README);
  - check it against the FETs' pulse rating and the cabling;
  - consider a drive-direction overcurrent comparator on the INA240's bus signal (it only flags regen today).
- This applies to A4, A5 and A6 alike.

**S3. A5 is framed as second-best on temperature alone. Weigh it on the Owner's criteria.**
- **On cost and stock:** it's the cheapest option ($219 against A1's $262 and A4's $383) and the best stocked (5,836 against 445).
- **On thermal:** about 9 °C hotter than A4 at 95 % duty (est. 120 against 111 °C; bounds 142 against 129). At 50 % duty both are ≤ 101 °C est.
- **On overshoot (S1):** clearly better.
- **Its downsides:**
  - RθJC 1.3 K/W;
  - logic-level Vth (1.2–2.0 V, −5 mV/°C). On the high side that's covered by the DRV8701's 490 mA strong pull-down, and the low side stays a standard-level IPT;
  - an estimated Qoss.
- **Both A4 and A5 need the same firmware I²·duty limit.**
- **Suggested change:** recommend A5 on a land that also fits the CSD18540Q5B. Both are 5×6 power SO-8 with pins 1–3 S, 4 G and 5–8 D; check the two lands overlay. Keep A4 as the no-respin fallback if the bench heat margin is under about 10 °C.

**S4. The TO-220 overshoot wording.** "Overshoot ≈ L·di/dt ≈ 70–85 V" is the rise above the bus. The SMD figure (44–59 V) is the peak, bus included.
- 35 nH × 2.4 A/ns ≈ 84 V gives a **peak of about 100–115 V**.
- Make the two consistent (peak, bus included).
- The conclusion (avalanche every turn-off) only gets stronger.

## Nits

| # | Nit | Fix |
|---|---|---|
| N1 | The 2.5 K/W mutual heating is slightly optimistic (3.2 K/W measured at the edge) | Quote "2.5–3.5" and the small range it gives |
| N2 | A4's 80 CSD18540Q5B fall in LCSC's 100+ tier at quantity: $2.158 makes A4's FETs about $29 cheaper | Optional; it doesn't change the ranking |
| N3 | Static current sharing: a die at the low end against one at 2.2 mΩ max gives nearer 58/42 than 55/45 (est.) | Make it "55/45 to 60/40"; the thermal coupling self-corrects it either way |
| N4 | Paralleled gates: the report's 1–2.2 Ω per gate is fine | Fit 0603 footprints, start at 2.2 Ω, and keep each GH/SH pair symmetric to both dies. Also one bridge ceramic per high-side pair |
| N5 | The heatsink is 2.0 K/W for every option, though the real sink is now 100 × 74 mm, smaller than the addendum's | Note that every option moves together (+7 °C at 2.5 K/W, from my Layout1 run) |
| N6 | The "charge-pump rule 316 nC at 38 kHz, p29" | Cite the pump's 10 mA capacity (DRV8701 IVCP table) and Qg·f instead, or give the exact page |

## The top-cooled rows and TO-220 (focus 4): fair

- **C1–C3:**
  - Same loss model; the TIM includes its fringe; the bottom-lead path is ignored (conservative); the board heat is dumped into the sink (conservative).
  - Edge-strip placement, with its 5–10 K spreading cost, honestly stated.
  - The stock problem (0 and 17), the mechanics change and the height-tolerance problem are all stated.
  - C3's gap filler with hard stops is the right pick within C.
- **B1–B3:**
  - Fair, and if anything kind to TO-220: the pad sweep, the live-tab insulation logic, hand fitting, 5 in stock, and 22 W against 17 W per board.
  - Only the overshoot wording needs S4.
- **The ranking:**
  - **C3** is coolest but costly and not in stock.
  - **TO-220** is a baseline only.
  - **The paralleled SMD options** are the practical answer.

## For the lead

1. **The Owner:** A5 as the cheap, modern pick (with A4 as the same-land fallback), or A4 for more thermal margin at about $16 more per board. Either way, via-in-pad on the quote and the firmware I²·duty limit.
2. **The builder (Layout2):**
   - a dual land per high-side switch;
   - ceramics and a DNP snubber at each half-bridge (S1);
   - 2.2 Ω gate resistor footprints;
   - via-in-pad with copper on three sides.
3. **The analyst:** S1–S4 into the report; then it's ready for the Owner.

## One-pager read (2026-12-23)

Read-only: `FetPackages:Reports/2026-12-23-FetPackages.md` and `-Chart.svg` at 2da71d4, plus `Tools/Scripts/mk_fet_chart.py` and the Research CSV it reads. Checked against `Research/FetPackageThermal-2026-12-23.md`/`.csv` and this check.

**Verdict: nearly there. Three factual fixes, then a few things the Owner should see.**

**What's right:**
- **The widened A4/A5 95 % figures** (111–114 and 120–123 °C) match my mutual-heating note. The CSV's estimates are 110.8 and 119.5; 3–3.5 K/W adds about 1–3 °C.
- **"30–35 A continuous" for A5** is faithful and conservative. At 95 % duty for Tj ≤ 125 °C the report gives 36.4 A at the model's bound and 41.5 A at the two-pad estimate. My mutual note takes about 1 A off each, so the range sits at or under the bound.
- **Every other temperature and cost matches the CSV:** A1 113/161 at $262; A4 108 at $383; A5 116 at $219; C3 94/105 at $474; B1 95/106 at $595 plus 3–5 h.
- **TO-220 overshoot wording** matches S4: the peak is about 100–115 V (est.) on a 60 V part.

**Fix (factual):**
1. **"Cheapest" and "best stocked" are only true with a qualifier.** A2 is $200 with 29,834 in stock, and A6 has 12,109. Both run over 150 °C at 95 % duty. My S3 made the same slip. Say "the cheapest and best stocked of the options that stay under the 150 °C limit".
2. **The firmware paragraph contradicts the report.**
   - The report says the I² × duty limit "stays in all cases" until the bench heat run. The one-pager says every option except top-cooled and TO-220 needs it.
   - The report's limit is I² × duty, set from the chosen option's current limit. The one-pager describes a board-temperature rule instead.
   - **The "stops above about 100 °C" figure has no firmware source I could find.** The only 100 °C stop is the bench heat run's rule in the HBridgeAddendum check.
   - A board sensor also lags the junction by seconds, so a board-temperature stop alone doesn't protect the junction.
   - Use the report's wording, or get a sourced threshold from Firmware.
3. **The chart and the table disagree.**
   - The chart's dots read "111 (est.)" and "120 (est.)"; the table reads 111–114 and 120–123. Change the chart labels to match the table, or add a note to the chart.
   - The chart says "Today's mixed SMD"; the table says "Today's single SMD". Use one name. A1 is today's parts with the high side moved off the edge (Layout2 placement), not Layout1 as placed.

**Add (missing for the Owner):**
4. **The pick's worst case.** The 95 % model bound for A5 is 142 °C (A4: 129), and 120–123 is the two-pad estimate. Saying so is honest, and it's the reason the firmware limit and the bench heat run matter. It also clashes with "every temperature comes from the model, not a hand estimate": the two-pad figures are an estimate on top of the model.
5. **Heatsink (H1).** Every figure assumes 2 °C/W. My N5: at 2.5 °C/W everything rises about 7 °C. That puts A5 at about 127–130 °C (est.) at 95 % duty, and its bound near 149 °C. The Owner is being asked to approve H1, so this belongs next to item 2 of "Waiting on the Owner".
6. **"The same pads also take the CSD18540Q5B"** isn't verified yet. My check said to confirm that the two lands overlay. Write "the land will be drawn to take either part". "Swap parts, not boards" holds for boards not yet built. Built boards would need rework.
7. **Short protection.** "Caught later" is vague. Say the driver's own check trips at roughly double the current, about 430–900 A instead of 210–450 A (est.). My S2 said "consider" the comparator. If the lead has decided to add it, it has to be on the Layout2 list.
8. **"60 A peaks"** come from the H-bridge addendum's current limit and its 2-second chocked-wheel test. Add "for up to about 2 s".

**Nits:**
- LCSC showed 5,836 NTMFS5C628NL when I checked, not 5,876. "About 5,800" covers both.
- One line for the pick on overshoot would help the Owner: paired FETs switch more gently, about 37 V peak against about 68 V for one FET (est., S1). The ceramics at each half-bridge and the spare snubber pads are in the next pass.

With 1–3 fixed and 4–5 added, it's fit for the Owner.
