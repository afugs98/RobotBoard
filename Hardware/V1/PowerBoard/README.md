# Robot power board V1, Draft8 + Layout3b, Routing1 paused (DRAFT, not for fab)

*Board builder, ElectricalTeam, 2026-12-23. Schematic Draft8 (one DNP footprint added to Draft7) and layout stage 2 placement (Layout3b = Layout3 plus that footprint): placement, planes, outline, holes, vias. Not routed.*
- *Built from:* `DesignSpec-PowerBoard-Draft.md` (6dad423), the drive-port table (**our copy**, `DrivePortTable.md`), the checker's Layout2 and Layout3 reviews (`Jobs/2026-12-RobotBoard/Reviews/2026-12-23-PowerBoard-Layout2-CheckerReview.md`, "Layout3 review" section) and the lead's messages. Earlier: the Layout1 review, the FET package check and the lead's Draft6 messages.
- *What it is:* two identical boards are fitted, front and rear; each drives one axle's left and right wheels.

**Where it stands:**
- **Routing1 is paused for the Owner's review and is NOT CLEAN: 14 unconnected, 147 DRC violations.** See "Routing1" below, which also has the cost notes.
- **Layout3 passed the checker's review with no blockers: ready for stage-2 routing.** Draft8 / Layout3b make the review's small fixes (see "Draft8 vs Draft7").
- **Heat (the checker's runs on the Layout3 copper; the builder ran no model, per the lead's CPU rule):**
  - 35 A per wheel continuous at 95 % duty, 40 °C air: hottest junction **96–107 °C** (2.0–2.5 °C/W heatsink). Firmware's limit is 125 °C.
  - 60 A × 2 s from that state: **127–135 °C on 2.0 °C/W, 136–144 °C on 2.5 °C/W.** Worst case 143.6 °C (55/45 sharing on 2.5 °C/W), **6.4 K under the 150 °C target.** The via fix is verified in the model; the bench heat run is still to come.
  - Junction over the NTC at 35 A: 19 K (hs1), 24–26 K (hs2). Firmware's peak gate is in "Notes for Firmware".
- **Layout3 (from the checker's Layout2 review):** 20 filled vias in each high-side drain pad, two rows of vias beside it, 5.8× the bare bottom VBUS copper, a 0.5 mm ≥ 5 W/m·K gap pad, and a distance check (S6) built from the netlist for **every IC**. See "Layout3 vs Layout2".
- **Draft8 (schematic):** one new part, C215, a **DNP** 1 nF at U205's A input (SNSOUT), to fit if the bench shows false AT_LIMIT_N triggers. 227 parts (15 DNP), 103 nets.
- **A5 DECIDED (Owner, 2026-12-23):** 30–35 A continuous per wheel, 60 A peaks for up to about 2 s. The FET pick (H2b) and the heatsink (H1) stay ASSUMED.
- **Port pin 22 = AT_LIMIT_N** (Draft6, lead + Firmware). **The main spec's pin-22 row still says NC: the main board must change too.**
- **Checks:**
  - ERC 0 errors, 0 warnings.
  - Netlist check 0 problems; pin-map mutation test PASS.
  - Layout distance checks (S6) **135 of 135** pass (94 hand rows, 41 every-IC rows; C215 is 1.32 mm from U205's A pin). Broken copy: exit 3, 3 of 3 caught; moving C215 alone: exit 3, caught.
  - Rules canary PASS.
  - DRC: no clearance, courtyard, hole, ring, zone, mask or starved-thermal errors. 258 unconnected (unrouted; C215 adds one), 23 silk warnings.
- **Stock (LCSC, 2026-12-23):** nothing fitted is out of stock. Lowest: J301's Micro-Fit, 261 (10 needed). C215 is C1588, 48,800. **The gap pad is an off-board line; its part number is still to pick, before ordering.**
- No thermal model run, no downloads this round. Nothing was installed, ordered or signed up for.

## Draft8 vs Draft7 (2026-12-23, checker's Layout3 review)

| Item | Draft7 / Layout3 | Draft8 / Layout3b |
|---|---|---|
| **S3: SNSOUT filter footprint** | None. SNSOUT is a 40–68 mm open-drain net from the two drivers into U205's edge-triggered A input | **C215, 1 nF 0603, DNP** (C1588), SNSOUT to GND at U205 pin 1 (1.32 mm). With the 5 k of pull-ups, τ ≈ 5 µs (estimate) against the 25 µs chop (tOFF, SLVSCX5B p8). Fit it only if the bench shows false triggers (a spike would hold AT_LIMIT_N ~47 ms). Written last on sheet 2, so no other reference moved |
| S6 placement rule | A support part on a net shared by ICs is placed and checked at the nearest IC on that net | **At the IC(s) on its own sheet when there are any** (C215 at U205, not at a driver's SNSOUT pin). No existing row changed (`LayoutChecks.txt` diff: only the C215 row) |
| **S1: README heat figures** | Layout2's, "to re-run on Layout3" | **The checker's Layout3 runs** ("Thermal", calcs §12, "Notes for Firmware", open item 16). Firmware's gate as agreed; the "≤ ~30–32 A before a peak" and "I² × duty" lines deleted; the in-peak offset is about 31–37 K, not ~50 K |
| **S2: block table, FETs** | "2 × CSD18540Q5B per wheel, each with a 0 Ω gate footprint" (Draft5) | 2 × NTMFS5C628NL per high side on the dual land (CSD18540Q5B fallback), with a 2.2 Ω gate resistor per die |
| N2: gap pad | "Part TBD" | **Part number still to pick, before ordering** (README, BOM line, fab note) |
| N3: bench | Thermocouples on Q405, Q503 and both dies of the hot pair | **Q503 and Q506 named** (Q503 is the hottest die) as well as Q405; plus a false-trigger check for C215 |
| Title block / fab note | Draft7 / LAYOUT3 | Draft8 / LAYOUT3b |

Not changed: every other part, value and net; the copper, vias, mask openings and rules (`LayoutStats.json` is byte-identical). N1 (the checker measures 2,862 mm² of bare area against the README's 2,941, and 2,190 against 2,280 for VBUS) is left as is: the checker says it doesn't matter.

## Routing1: paused for the Owner's review (2026-12-23), NOT CLEAN

**Routing is half done and paused on the Owner's word (via the lead), with a cost study pending. The board is not DRC-clean. Don't fab it.**

- **What's routed:** `Scripts/route_board.py` (headless A* grid router, pcbnew Python only; nothing installed) routed 243 of 257 connections. **14 unconnected remain:** CPL_L, GL2_L at U401, GL2_R (Q504 gate and C515), NFAULT_LOC at U501, REF_MID (TP615), SHORT_LOC (R209), SLEEP_IN at U401, SNK_L (NT402), SO_R at U501, SPK_L, SPK_R, VREF_F_L (TP607), and one GND via (R208).
- **DRC** (`--refill-zones --exit-code-violations --severity-all`, `Exports/PowerBoardV1-Routing1-2026-12-23-drc.rpt`): **147 violations, 14 unconnected.**
  - 64 clearance (89 of the items involved are vias), 18 shorting items, 2 tracks crossing, 4 hole-to-hole, 1 copper sliver, 23 dangling tracks, 12 starved thermals; plus the known 23 silk-over-copper warnings.
  - **Cause, mostly:** the rip-up step in that run checked a new via against other nets' tracks on the via's two path layers only, not every layer. It's fixed in the script now (rip-up checks every via site on all three layers) but not yet re-run. Dangling tracks are the stubs that ripped nets left behind.
  - Before rip-up was added (the run without it), DRC was clean apart from 21 unconnected and 7 starved thermals.
- **Starved thermals:** the routing leaves some small GND pads with one spoke. `--solid=REF.PAD,...` connects named pads solid; the list changes from run to run, so it's set last.
- **Necks** (`Scripts/neck_widths.py`, `Exports/PowerBoardV1-Routing1-2026-12-23-necks.txt`; all estimates):
  - **VBUS:** 0.99 mm² at Layout3b (In2 + B only) → **1.49 mm²** with the new F BUS+ column pour (F 7.2 + In2 9.4 + B 9.4 mm at y 76.9), over 8.1 mm.
    - At 70 A continuous: 47 A/mm², **0.8 K above its ends** (short-neck conduction).
    - At 120 A for 2 s: 2.3 K.
    - IPC-2221 long-conductor figures: 31 K and 105 K.
  - **BUS−:** 2.31 mm² before routing → **1.93 mm²** routed (a routed track nearby pulled the F and B pours back).
    - 0.3 K at 70 A; 0.9 K at 120 A.
    - IPC-2221: 21 K and 73 K.
  - **Which applies:** the short-neck figure, for the neck's own rise. Each neck is 6.5–8 mm long between large copper (the terminal pad and the planes), and its time constant is 0.04–0.06 s, so its heat conducts to its ends well within a 2 s peak.
  - IPC-2221 (§6.2 fit) is for a long isolated trace and is a loose upper bound here. IPC-2152 isn't in our document set.
  - The ends' own temperature (terminal, lug contact, planes) comes from the whole-board heat model: the checker's re-run.
- **Crossings:** these follow the lead's rules.
  - Signals cross VBUS only on F in the capacitor field (y ≤ 58.85) or on the In2 VBUS plane.
  - Only a half-bridge's own gate line may run over its phase on In2, and only above y 64.6.
  - The necks, BUS−, LSS, the phase copper below the source row and the bare bottom copper stay closed.
  - Vias landing in bare bottom copper get a tented mask hole.
  - `Scripts/route_cuts.py ROUTED UNROUTED` lists every crossing and each pour's lost copper for the checker. **It has not been run on Routing1.**
- **Other checks:** rules canary PASS. S6 distance check 135/135 at build (routing adds copper only; no part moved). Silk: "L = ROBOT'S LEFT MOTOR" / "R = ROBOT'S RIGHT" beside the outer terminals, pair labels below the rings, BUS+/BUS− above.
- **What's safe to repeat:**
  - `build_layout.py <net>` rebuilds the unrouted board.
  - `route_board.py --board=<copy>` routes a copy. Run it on a copy, never the committed board; a full run is about 30 min at `nice -n 20`.
  - DRC, `neck_widths.py` and the canary are read-only.
- **Next, when routing resumes:**
  1. Re-run from the unrouted board with the fixed rip-up.
  2. Clear the 14 unconnected. Most sit at the DRV8701E pin fields (consider routing those pins by hand-written script) and at the low-side gate and Kelvin corridors either side of the heatsink clamp hole H605/H606.
  3. Set the solid-pad list. Run `route_cuts.py`, DRC to zero, the exports, and the checker.

### Cost notes for the cost study (builder's view; estimates, no prices checked this round)

The board features most likely to drive the price, costliest first as far as I can judge:
1. **Filled and capped via-in-pad (IPC-4761 VII, JLCPCB POFV):** 456 filled vias under the FET drain pads (20 per high-side die, 74 per TOLL tab). A paid option on 4 layers. The heat margin depends on it: the checker's 143.6 °C worst case at 60 A × 2 s is with it.
2. **2 oz outer copper on a 4-layer board, with 1 oz inner** (not JLCPCB's thin default inner). It also sets the 0.16 mm spacing and the 0.3 mm via floor.
3. **The 4-layer stack itself.** In2 carries the VBUS plane and In1 the GND plane, which the necks and the heat path use.
4. **Parts per board:**
   - 16 × 220 µF 50 V hybrid caps, vibration-proof (EEHZS1H221V): probably the dearest BOM line.
   - 4 × TOLL IPT007N06N and 8 × NTMFS5C628NL (two dies per high side).
   - 5 × 1 mΩ 5 W 2512 shunts, 19 × 4.7 µF 100 V 1210.
   - Each board is built twice per robot (front and rear).
5. **Assembly:** bottom-terminated parts (TOLL, SON 5×6, the DRV8701E QFN) usually call for X-ray inspection. The Micro-Fit is through-hole.
6. **Off-board:** the gap pad, the 100 × 74 mm heatsink (H1), and the bolts, lugs and washers.

## Routing plan (stage 2, branch PowerBoardRouting, 2026-12-23)

*Plan first, per the lead. Placement is closed (Draft8 / Layout3b passed the checker): routing adds copper only, no part moves.*

**Approach (headless, nothing installed):**
- A new script, `Scripts/route_board.py`, run with KiCad's bundled Python after `build_layout.py`. It's a grid maze router (A*, 0.05 mm grid, 45° moves, vias) written for this board. It uses pcbnew for the geometry and numpy for the grid, which KiCad already bundles.
- No Freerouting. `/usr/bin/java` exists, but it isn't used: the lead's rule is to ask first.
- Clearances come from the board rules: 0.2 mm (net class), JLCPCB V3, 0.3/0.6 mm vias. Every obstacle is the item's own outline grown by the clearance plus half the track width (pcbnew's `TransformShapeToPolygon`). DRC is the final word.

**Layer use (2 oz outer, 1 oz inner):**
- **F.Cu:** the power pours as placed (VBUS, phases, LSS, BUS−), plus a new VBUS strip up the BUS+ column (below), and most signals. GND fill everywhere else.
- **In1:** the solid GND reference plane, with no signal tracks. The BUS− island at the terminal stays as it is.
- **In2:** the VBUS plane, the phases to their terminals, and GND fill elsewhere. Signals only in its GND-fill areas (the top strip), and only where the outer layers are full.
- **B.Cu:** the heatsink copper (bare VBUS and phase areas) and GND fill. Signals stay out of every mask opening and every power pour.
- **Power pours are protected:** a signal may enter a power pour only within 2.5 mm of its own pad (gate resistors and Kelvin parts sit inside pours, by design). It never crosses the bus or phase paths to the terminals.
- **Widths:**
  - logic signals 0.2 mm;
  - gate nets 0.3 mm (150/300 mA IDRIVE peaks);
  - 3V3_PB, VM, LDO_IN, AVDD, DVDD and VCP 0.4 mm.
  - Power current stays in pours, never in tracks.

**Order:**
1. **Power:** the neck pours (below). Pads not reached by a pour get a via to their plane: GND to In1; VBUS to the In2 VBUS plane, or a short wide track to the nearest VBUS pour.
2. **Gate and sense nets:**
   - Gate loops kept short: each GHx/GLx from the driver to its gate resistors in the gate lanes, with SHx routed beside GHx as its return.
   - The SW node area stays as small as placed: the phase pours aren't grown, and signals don't run under them.
   - The wheel Kelvin pairs SP/SN routed together from the net ties to the driver, with the 1 nF at the driver.
   - The INA240 pair BSNS_P/BSNS_N routed together from the averaging resistors to U101: the second track is drawn to the first.
3. **Logic:** 3V3_PB, the flags, the port lines, then the rest.

**The bus necks (checker S5/S7):** 70 A continuous and 120 A for 2 s on the bus (A5).
- **Where they are:**
  - **VBUS:** the BUS+ column (x 38.8–49.2 mm, y 65–84), today on B.Cu (10.4 mm) and In2 (10.4 mm) only. The top VBUS stops at y 80, and In1 is GND.
  - **BUS−:** the island from J102 up to the three shunts (x 50.4–61.4, y 77–85), on all four layers. On F.Cu, R110–R112 cut it down to about 4 mm.
- **What I'll add (copper only, in `build_layout.py`'s pours):**
  - a **F.Cu VBUS strip** up the BUS+ column, from the terminal to the top VBUS pour, around D101, C104 and C416's GND pads;
  - **B.Cu VBUS widened** to the right, over the empty band above the BUS− island (y 61–76.5);
  - the exact widths measured after the fill.
- **How the rise is judged (estimates, with sources):**
  - **IPC-2221** (§6.2 curve fit, calcs §9) for a long conductor of the neck's cross-section. It's very conservative here: IPC-2152 isn't in our document set, and it mostly allows more current for the same rise. Today's VBUS (B + In2) gives about 80 K at 70 A by this measure.
  - **A short neck between large copper:** 1D conduction with uniform Joule heating, ΔT_max = J²ρL²/(8k) above its ends (k = 390 W/m·K, ρ = 1.72e-8 Ω·m; the standard plane-wall result with heat generation, e.g. Incropera §3.5). The neck's own time constant is L²/(π²α) ≈ 0.05–0.3 s, so a 2 s peak reaches steady state there.
  - **Adiabatic bound for 2 s:** J²ρ·t/(ρ_m·c), with no conduction at all.
  - **Targets:** at 120 A, the neck itself ≤ ~10 K above the copper at its ends, and the IPC-2221 figures reported alongside. The board-level heat (the pours and terminals) is the checker's model, after routing.

**Checks:**
- DRC with `--refill-zones --exit-code-violations --severity-all`: 0 unconnected at the end, and no new violations.
- The S6 distance check and the rules canary, as before.
- One heavy job at a time, under `nice -n 15`. No thermal model runs.
- If anything needs a design or placement change, I stop and report to the lead.

## Layout3 vs Layout2 (2026-12-23, checker's Layout2 review)

`PowerBoardV1.kicad_pcb` is still generated by `Scripts/build_layout.py` from the netlist (Draft7; Draft8 for Layout3b). Same outline, FET block, holes, rules (JLCPCB V3; canary PASS) and 1.6 mm board.

| Item | Layout2 | Layout3 | Check |
|---|---|---|---|
| **B1: via-in-pad, high side** | 12 per die (0.3/0.6 mm, 1.0 mm pitch) | **20 per die**: 5 × 4 at 0.9 mm pitch, same filled-and-capped option (POFV). Every die: Q401, Q403, Q405, Q406, Q501, Q503, Q505, Q506 = 20 | `LayoutStats.json` `inpad.per_fet` |
| **B1: via-in-pad, low side** | 44 per TOLL tab (1.2 mm pitch) | **74 per TOLL tab** (0.9 mm pitch, as many as fit): Q402, Q404, Q502, Q504 = 74. 456 filled vias in all (was 272) | same |
| **B1: vias beside each high-side drain pad** | A few field vias (7 + 18 in the two VBUS strips) | **Two rows of standard 0.3/0.6 mm vias** in the VBUS pour around each die's drain land (fingers included), 0.6 and 1.5 mm off its edge, 0.9 mm pitch. **Per die: Q401 21, Q405 14, Q403 15, Q406 19, Q501 13, Q505 14, Q503 11, Q506 24** (131 in all) | `beside_per_fet`, `beside_sides` |
| **B1: fit check, beside** | — | **The side toward the hybrids takes both rows** (11–18 of 18 spots). The gap between a pair's dies holds its 100 nF and gate resistor, so 0 fit there. The outer sides hold the NTC (Q401: 3), the gate lane, or the S3 4.7 µF (Q406 3, Q506 7, Q501 0). So it's about 2 mm of clear pour on one side, not three. More would mean moving the S3 parts | same |
| **B1: bare bottom contact** | VBUS strip under the high sides, y 59.2–64.6 (394 mm²), plus the phase pads (661 mm²) | **The whole bottom VBUS pour inside the heatsink margin** is bare: y 25.7–64.6 under the hybrids and the high sides, less the drivers' GND column. **VBUS 2,280 mm²** (5.8×); 2,941 mm² bare in all. No extra vias there. Other-net vias inside get a tented mask hole, as before | `masks` in `LayoutStats.json`; S6 "bare copper" rows; DRC mask 0 |
| **B1: gap pad** | "1 mm insulating" (ASSUMED H1) | **Specified: 0.5 mm, ≥ 5 W/m·K, electrically insulating, 100 × 74 mm.** In the fab notes, the sheet notes and the BOM (an off-board line; part number to pick before ordering). Layout2's what-if gave ~4 K for this change | Fab notes; BOM |
| Board thickness | 1.6 mm | **1.6 mm** (lead: keep for now) | — |
| **B2: U204** | ~70 mm from U102, its divider in the logic corner | **Beside U102** in the centre column (U102 50.0, 41.6; U204 54.4, 41.6, turned over so its RG_IN pin faces U102's). C109 is 3.3 mm from both RG_IN pins; R210/R211/C211 1.3–3.0 mm from U204's OC_TH pin; C210 1.57 mm from its VCC | S6 rows |
| **B2: U205 / U206** | R212/C212 31–43 mm away; nearest 3V3 cap 31–35 mm | In the logic corner: R212 1.85 mm, C212 2.0–2.7 mm from their pins; C213 1.33 mm from U205's VCC; C214 1.34 mm from U206's | S6 rows |
| **B2: U102 moved** | Beside the INA240 (57.6, 64.4), boxed in | **Up into the centre column** with its threshold divider (R105/R106/C108, 1.6–3.2 mm) and C107 (1.81 mm). The INA240's output runs up to it through R113/C109 at U102 | S6 rows |
| **B2: every IC's capacitor** | Some ICs had none within 13–55 mm (the old list didn't cover them) | **Every IC's power pins** have their own capacitor within 2 mm: the logic parts 1.26–1.81 mm, the DRV8701s' VM/VCP/AVDD/DVDD 1.83–1.87 mm (laid out by hand round the QFN) | S6 every-IC rows |
| **S6 for every IC** | 93 hand-listed rows | **+40 every-IC rows built from the netlist** (below), +1 hand row (C109 at U204). 134 in all | `LayoutChecks.txt` |
| **Bottom mask openings with tented holes** | Holes added to the opening's polygon | **Subtracted from it** (boolean). In the first Layout3 build a hole that crossed an opening's edge made an invalid polygon, and KiCad dropped two of the right wheel's new openings; the bottom render showed it. Fixed before export | Bottom render, `masks` |
| Starved thermals | Fixed by name | The every-IC clusters' GND pads connect solid (all 0603 or smaller), so a tight cluster can't starve a relief | DRC 0 |
| Silk | 23 + 1 overlap | 23 (stock TOLL and test-point footprints; stage 2 silk pass) | DRC |

**The every-IC rows (`build_layout.py`, checker B2).** Built from the netlist on every run, so a new IC is covered the moment it's in the schematic:
- **D:** every IC pin that KiCad types power_in or power_out (not GND) has its **own capacitor on that net within 2.0 mm** (pad centre to the pin's copper). Each capacitor counts for one pin only, nearest first. 20 power pins on 13 ICs today.
- **S:** every R or C on an **IC-local net** (a net that reaches only IC pins, R, C and test points: no connector, FET, diode or net tie) is **within 5.0 mm of the nearest IC pin on that net**. 20 parts today.
- **Not given an S row, each listed with its reason in `LayoutChecks.txt`:**
  - parts with a hand-table row (checked there, against their own anchor);
  - a pull-up, pull-down or divider resistor to GND or 3V3_PB on a net shared by two or more ICs (one per net; at DC its place doesn't matter);
  - the resistors on a "line": an IC-local net with a series resistor to a connector net (the port's inputs and outputs, the LDO's feed from VBUS). Those may sit at the connector. The capacitors on a line still get rows.
- **The same rows place the parts:** each IC's capacitors, then its other parts, go at its pins. An IC not placed by hand goes next to a part or IC of its own sheet that it shares a local net with, else into its sheet's region with a ring of free space.
- **Proof (broken copy):** `build_layout.py <net> --out=<scratch> --break=C214,R212,C211` moves U206's capacitor, U205's Rext and U204's divider cap 30 mm. None of the three was in any hand list. The script **exits 3** and names all three (`Exports/…-Layout3-…-s6-mutation.txt`). `--break` refuses to write the project board.

**Optional should-fix items:**
- **S3 (55/45 current sharing):** not modelled by the builder (no model runs). The checker's Layout3 run gives 143.6 °C at the peak on 2.5 °C/W ("Thermal"). Thermocouple both dies of the hot pair in the heat run (bench list).
- **S6 (dual-land DFM):** in the fab notes: window the paste stencil on the dual-land drain pads, and ask JLCPCB's DFM check about voiding over the filled vias.
- **S7 (bus necks):** still open, for stage-2 routing (agreed).
- **N2 (DRC ignore "Footprint has no courtyard defined"):** the net ties (NT101–106, NT401/402, NT501/502) are KiCad's stock NetTie footprints and have none. Every project footprint has one. The S6 placement treats net ties as having no area.

## Draft7 vs Draft6 (schematic)

Notes only; no part, value or net changes (226 parts, 14 DNP; 103 nets).

| Item | Draft6 | Draft7 |
|---|---|---|
| U204 note (checker S4) | "Catches high-side faults that return through the board's GND" | **Catches a phase or heatsink shorted to the board's GND at about 202 A** (and both wheels far over their limit); not a motor lead to the pack's BUS−. **OC_TH 3.0 V is only ~0.1 V under the INA240's top swing (VS − 0.2 V)** |
| AT_LIMIT_N stretch (checker S5) | ≥ ~38 ms worst case | **≥ 30 ms worst case, 47 ms nominal** (2026-12-25; Draft7 said ≥ ~35 ms): K 1.0–1.1 (SCES586E p7), R −1 %, C −10 %, −10 % DC bias (EST), −15 % X7R class limit and −5 % aging (EST) = 30.4 ms. The ≥ ~35 ms figure used about −8 % typical X7R drift at 85 °C and no aging. Also in `DrivePortTable.md` |
| Gap pad (checker B1) | "insulating 1 mm" | **0.5 mm, ≥ 5 W/m·K, insulating** (part number to pick before ordering) |
| Title block | Draft6 | Draft7 |

## Draft6 vs Draft5 (schematic)

Refs mostly stable; new parts were appended. 220 → **226 parts** (14 DNP), 91 → **103 nets**.

| Item | Draft5 | Draft6 | Why / notes |
|---|---|---|---|
| **High-side FETs (ASSUMED H2b, lead; pending the Owner)** | 1 × CSD18540Q5B per switch | **2 × NTMFS5C628NL per switch** (Q401/Q405, Q403/Q406, Q501/Q505, Q503/Q506; LCSC C145537, 5,836) | The FET package check. The **CSD18540Q5B drops onto the same land** as the fallback (C86513) |
| **Dual SON 5×6 land** | KiCad TDSON-8-1 | Project footprint `SON5x6_DualLand_NTMFS5C628NL_CSD18540Q5B`, the union of both lands | onsemi 488AA (98AON14036D, p6) and TI Q5B (SLPS488B p9). Pins 1–3 S, 4 G at x −3.46..−2.08 mm; drain one pad "5". Both datasheets' pinouts agree (pin-map audit) |
| Gate resistors | 0 Ω, one per switch | **2.2 Ω 0603 per die** (8 × C112307, Yageo, 468,400 in stock), each at its own die's gate | Lead. GH and SH reach both dies of a pair symmetrically (stage 2 routing rule below) |
| **Low-side snubbers (checker S1)** | — | **DNP R + C across each low side** (R419/C429, R421/C430, R519/C529, R521/C530; 4.7 Ω 1206 + 4.7 nF 100 V to start) | Footprints only, values TO SET on the bench |
| IDRIVE | R402/R502 68 k to AVDD | **Unchanged**: the footprint is already there (150/300 mA, Table 5 p20) | Checker S1 asked for one |
| **Bus drive overcurrent (checker S2)** | — | **U204 TLV7021** on RG_IN against OC_TH (R210/R211 + 100 nF), open-drain onto SHORT_LOC | Trips at ~202 A drive (calcs §11). **Draft7 correction:** it catches a phase or heatsink shorted to board GND at about 202 A (and both wheels far over their limit), not a motor lead to the pack's BUS− (protection table below). The lead kept it (Layout3) |
| **NTC re-bias (lead)** | 10 k pull-up | **1.2 k** (R204, C22765) | 60–120 °C now reads 2.33–1.11 V at the port, mid-scale. Open NTC = 3V3_PB, short = 0 V. Full curve in calcs §10 and "Notes for Firmware" |
| **AT_LIMIT_N (lead + Firmware)** | SNSOUT to two test points; pin 22 NC | **SNSOUT wire-ORed → SN74LVC1G123 monostable (U205) → SN74LVC1G06 open-drain (U206) → pin 22** | Section "AT_LIMIT_N" |
| R_VM (R401, R501) | C17947 | **C137327** | C17947 out of stock (2026-12-23) |
| Bolt-terminal stitching rings | M5 r 4.4, M6 r 5.3 | **M5 r 5.1, M6 r 6.0** (checker nit) | No via under the Nord-Lock washers |
| Port table source | Main spec, read live | **`DrivePortTable.md`, our copy** | The main spec is the main board's file. check_netlist checks against our copy and prints each row that differs from the main spec as a NOTE |
| A5 | ASSUMED, 40 A / 60 A limit | **DECIDED (Owner)**: 35 A continuous, 60 A peaks ~2 s | Sheets, fab notes, calcs |

**Kept from Draft4–5 (lead's item 7):** REF_SENSE and REGEN_I are read single-ended, back to back, and zeroed at PWM 0 ("Notes for Firmware"). The short-trip margin is stated against the firmware-capped chop level: at least 77 A against 60 A, ≥ 1.24× (protection table).

## AT_LIMIT_N (Draft6, lead + Firmware)

**Why:** during the DRV8701's current-limit chopping (slow decay, both low sides on), the motor current recirculates past the wheel shunt, so ISENSE reads low exactly when the wheel is at its limit.

**Circuit (sheet 2):**
- **Wire-OR:** both drivers' SNSOUT (open-drain, low while chopping; SLVSCX5B §7.3.4.1) on one net, SNSOUT, with R_SNSOUT_L/R (10 k each, 5 k total). That's 0.66 mA, inside the 2 mA VOL spec (p6).
- **Stretch:** U205, SN74LVC1G123DCUR (C352969, 2,769 in stock), a retriggerable monostable with Schmitt inputs (SCES586E p1).
  - A = SNSOUT; each chop's falling edge triggers it. B and CLR are held high (p3).
  - tw = K × Rext × Cext = 100 k (R212) × 470 nF (C212) = **47 ms nominal, ≥ 30 ms** worst case: K 1.0–1.1 (p7), R −1 %, C −10 %, −10 % DC bias (EST), −15 % X7R class limit and −5 % aging (EST) = 30.4 ms (2026-12-25, to agree with the main board. Draft7, checker S5, said ≥ ~35 ms with about −8 % typical drift at 85 °C; Draft6 said ≥ ~38 ms, without the drift).
  - One 25 µs chop (tOFF, DRV8701 p8) is enough to trigger it. While chopping continues it keeps retriggering, so the output stays low and then holds ~47 ms more.
  - TI's DCU land (SCES586E p27, 0.3 mm pads) as `TI_DCU0008A_Land`: KiCad's 0.35 mm pads leave 0.15 mm, under JLCPCB's 0.16 mm for 2 oz.
- **Out:** U206, **SN74LVC1G06DBVR** (C840103, 4,545 in stock), drives pin 22.
  - **BUILDER CHANGE from the lead's "SN74LVC1G07":** the '123 has only a Q output, high while at the limit. The 1G06 is the 1G07's inverting twin (same family, same SOT-23-5, Ioff specified, SCES295AB p6), so AT_LIMIT_N is low at the limit with one part. With a 1G07 it would need a third chip.
  - check_netlist's Ioff list now has both.
- **Port:** pin 22 = AT_LIMIT_N, open-drain, pull-up on the main board. `DrivePortTable.md` row: "22 | AT_LIMIT_N (power board) / MDDS_TX (MDDS30 mode only) | in".
  - **For the lead:** the main spec's row 22 still reads MDDS_TX, NC on the power board. The main board must not drive MDDS_TX into pin 22 while a power board is connected.
- **What it doesn't say:** which wheel is chopping (the two are ORed). It also misses chopping when 3V3_PB is dead: the 1G06 is then high-Z, which reads "not at limit". That's the same blind spot as the other flags ("Dead local rail"), so the dead-rail check covers it.
- **Test points:** SNSOUT and AT_LIMIT_LOC, taking the two former SNSOUT_L/R test points.
- **Draft8 (checker S3): C215, a DNP 1 nF at U205's A input.** τ ≈ 5 µs with the 5 k of pull-ups (estimate), against the 25 µs tOFF. Fit it if the bench shows false triggers.

## Pin-map audit (Draft6, lead)

After the main board's TO-277A anode/cathode swap (it passed ERC, the netlist check and four reviews), every non-trivial symbol-to-pad map here was checked against the maker's datasheet. The table lives in `Scripts/pinmap_audit.py`; check_netlist section H enforces it on every build.

| Part (refs) | Package / footprint | Map (pin: function) | Datasheet page | Result |
|---|---|---|---|---|
| DRV8701E (U401, U501) | VQFN-24 RGE; KiCad Texas_RGE0024H | 1 VM, 2 VCP, 3 CPH, 4 CPL, 5 GND, 6 VREF, 7 AVDD, 8 DVDD, 9 nFAULT, 10 SNSOUT, 11 SO, 12 IDRIVE, 13 nSLEEP, 14 EN, 15 PH, 16 GND, 17 GH1, 18 SH1, 19 GL1, 20 SN, 21 SP, 22 GL2, 23 SH2, 24 GH2, 25 PPAD; CCW from pin 1 top-left | SLVSCX5B p3 (DRV8701E pinout), p4 (table) | OK |
| INA240A1 (U101) | TSSOP-8 PW | 1 NC, 2 IN+, 3 IN−, 4 GND, 5 VS, 6 REF2, 7 REF1, 8 OUT | SBOS662C p3 (PW column) | OK. KiCad's symbol names pin 1 "GND"; the datasheet says NC, "connect to ground or leave floating"; it's on GND |
| TPS7A4001 (U201) | MSOP-8 DGN; TI land | 1 OUT, 2 FB, 3 NC, 4 GND, 5 EN, 6 NC, 7 NC, 8 IN, 9 PowerPAD (GND) | SBVS162B p3; land p22 | OK (KiCad's TPS7A4101DGN symbol, same pinout) |
| TLV7021 (U102, U204, U402, U502) | SOT-23-5 DBV | 1 OUT, 2 VEE, 3 IN+, 4 IN−, 5 VCC | SLVSDM5F p3 (SOT-23 column) | OK (KiCad's TLV7041DBV symbol, same pinout) |
| SN74LVC1G07 (U103, U202, U203) | SOT-23-5 DBV | 1 NC, 2 A, 3 GND, 4 Y, 5 VCC | SCES296AG p3 | OK |
| SN74LVC1G06 (U206, new) | SOT-23-5 DBV | 1 NC, 2 A, 3 GND, 4 Y, 5 VCC | SCES295AB p3 | OK (KiCad's symbol has no pin 1; pad 1 on the NC list) |
| SN74LVC1G123 (U205, new) | VSSOP-8 DCU; TI land | 1 A, 2 B, 3 CLR, 4 GND, 5 Q, 6 Cext, 7 Rext/Cext, 8 VCC | SCES586E p3; land p27 | OK |
| NTMFS5C628NL / CSD18540Q5B (Q401, Q403, Q405, Q406, Q501, Q503, Q505, Q506) | SON 5×6, dual land | 1–3 S, 4 G, 5 D (pad; CSD pins 5–8) | onsemi NTMFS5C628NL/D Rev 3 p1, land p6; TI SLPS488B p1 (top view), land p9 | OK, both parts |
| IPT007N06N (Q402, Q404, Q502, Q504) | TOLL PG-HSOF-8-1 | 1 G (end lead), 2 S (leads 2–8, one comb pad), 3 D (tab) | Infineon Rev 2.3 p1 | OK |
| SMDJ30A TVS (D101; D102 DNP) | SMC DO-214AB | 1 K (to VBUS), 2 A (to GND); cathode bar on pad 1's side (silk and fab) | JKSEMI p1 (symbol), p5 (outline) | OK. JKSEMI's drawing shows no band, so "band = cathode" is the DO-214 convention: **check on the reel** |
| Micro-Fit 43045-2412 (J301) | 2 × 12, 3.00 mm | Circuits 1–12 on the row away from the pegs, 13 opposite 1 | **Molex drawing not obtained** (molex.com reset the connection) | Matches KiCad's stock Molex footprint. **TO CONFIRM**, and the main board must number its header the same way |

Two-pin passives, the bolt terminals and test points have no polarity to audit; the NTC is unpolarised.

**New check_netlist rules (Draft6):**
- **G. Every numbered footprint pad has a net**, unless `pinmap_audit.NC_OK` lists it with a reason. That's 7 today: the LDO's three NCs, the three LVC1G07 NCs and the LVC1G06 NC. It also fails a pad on the NC list that is wired, and a symbol pin with no pad. Footprints are read from the project library and KiCad's own.
- **H. Each audited part's map matches the table:**
  - the symbol's pin names by number (from the netlist's libparts);
  - where the footprint puts each numbered pad (its copper centre must sit in the box the datasheet's pinout gives);
  - the diode's cathode bar on pad 1's side.
- **Proof** (`Scripts/test_pinmap_checks.py`, output `Exports/PowerBoardV1-Draft6-2026-12-23-pinmap-mutations.txt`): **PASS.** The unbroken netlist passes, and each broken copy fails with the right message:
  - U201 pad 8 left without a net;
  - U201's NC pad 3 wired to GND;
  - the TVS symbol's K and A swapped;
  - the high-side land with its gate and source pads renumbered (the TO-277A failure, footprint side);
  - the TOLL symbol's S and D swapped.

## Layout2 vs Layout1 (2026-12-23)

`PowerBoardV1.kicad_pcb` is still generated from the netlist by `Scripts/build_layout.py`: placement, planes, outline, holes and vias. **No signal routing** (stage 2). The rules are unchanged (JLCPCB V3 copy; canary PASS).

| Item | Layout1 | Layout2 | Check |
|---|---|---|---|
| **B1 heat: via-in-pad** | Thermal vias beside the drain pads only | **Filled and capped via-in-pad** (IPC-4761 type VII, JLCPCB "via-in-pad"/POFV) under every FET drain: 12 per NTMFS die, 44 per TOLL tab (272 in all), plus 90 beside the pads | **Cost tier:** a paid option on 4 layers, price not published. In the fab notes |
| **B1: high sides off the edge** | Drain fields at the board edge | FET block centred per wheel (parametric, below). The outer die's drain copper has a 2.89 mm margin to the edge; **copper on all 4 sides**, though the outer strip is thin | `FET block: … outer copper margin L 2.89 mm, R 2.89 mm` |
| **B1: NTC** | By the logic | **TH201 on the drain copper of the hottest pair**, 2.17 mm from Q401's drain (Q405, its pair, is the hottest die in the model) | S6 row "NTC beside the hottest high side" |
| **B2 driver parts** | 12–19 mm from their pins | Every DRV8701 support part within 5 mm of its pin: VM 100 nF 1.84 mm, VM filter 3.1–3.2 mm, VCP 3.2 mm, … | S6 (93 rows) |
| **B2 gate loops** | Gate paths crossed drains | Each die's 2.2 Ω sits 2.1–2.6 mm from its own gate, in the lane beside the pair or the gap between its dies. GH/SH routed along the phase row or In1, **never across the die's own drain** (stage 2 rule) | S6 rows |
| **B3 sense parts** | R107–R112 at y 7–10, 60–84 mm from their ties; R113/C109 57 mm from U102 | R107–R112 each 1.1–1.25 mm from its net tie; R114 1.47 mm from U101 pin 5; R116 at the divider; R113 3.3 mm from U102 | S6 rows |
| **S6 distance check** | None | `build_layout.py` checks every part above (93 rows), writes `LayoutChecks.txt` and **exits 3 on any miss** | 93 pass, 0 fail |
| **S1 heatsink (ASSUMED H1)** | 100 × 100 assumed, 6 holes | **100 × 74 mm heatsink**, y 9.6–83.6. **4 clamp holes inside it**, 6.8–26 mm in from its edges: H605/H606 in the low-side channels, H607/H608 between the bridges. HS dies 11–17 mm from the nearest screw. Bare copper ≥ 2 mm inside the heatsink edge; terminal washers ≥ 3 mm outside it | S6 rows "clamp hole edge", "high side within 20 mm" |
| **S2 Kelvin ties** | Zone-connected | NT101–NT106, NT401/402, NT501/502: **no zone connection**, 0.5 mm from their shunt pads; the Kelvin track leaves from the shunt pad | S6 rows |
| **S3 ceramics** | 4.7 µF a few mm off | **100 nF between each pair's two dies** (rotated, GND via tented in the bare VBUS pad), and **4.7 µF at each half-bridge**, 2.5–4.9 mm from the drain | S6 rows |
| **S4 1 oz inner** | In the README only | In the fab notes: "order 1 oz inner (JLCPCB's 4-layer default is 0.5 oz)" | — |
| **S5 peaks** | 160 A peaks | A5 DECIDED: about 70 A continuous and 120 A for ~2 s on the bus. Calcs §9: VBUS and BUS− necks ~15 °C at 70 A and ~53 °C at 120 A, steady-state, long-trace basis (EST). **Not widened in Layout2.** A VBUS-corridor / In1-neck widening was drafted but not applied; stage 2 | Calcs §9 |
| Bus shunts | x 50–60 | Moved 1 mm left (x0 49.4) to clear the clamp; BUS− island follows | DRC |
| **Tented vias in bare pads** | GND vias kept off bare masks | Foreign-net vias inside a bare heatsink pad get a 12-sided **tented mask hole**, so the gap pad can't bridge them | DRC mask 0 |
| Starved thermals | 2 | **0**: the squeezed GND pads connect solid (C201, U202, U205, the VM 100 nF caps, R_REF_BOT, the shunt and S3-cap GND pads) | DRC |
| Silk | 23 warnings | 23 silk-over-copper (stock TOLL and test-point footprints) + 1 silk overlap (U103/D101). Removing them by script broke the footprint links (181 mismatches), so it was reverted. **Stage 2 silk pass** | DRC |
| **N1 determinism** | — | Rebuilds are **semantically identical, not byte-identical**: KiCad gives new UUIDs and item order on every run. Compare with a canonical dump (the checker's method), not a checksum | Checker N1 |

**Parametric FET area (lead):** `build_layout.py` places the FET block from `FET_CFG`: package, dies per switch, gate-resistor footprint, columns, gaps and lanes. Command-line overrides: `--hs-per-switch=N`, `--rg-fp=0402|0603`, plus `--out=DIR` for a fit study, which never overwrites the board.

**Fit study (lead; "don't commit to the part yet"):** two 5 × 6 SON per high side plus a TOLL low side **fit on 100 × 100 with the 4 heatsink holes.** What it costs:
- the outer copper margin is only ~2.9 mm (0603 gate resistors; 0402s give ~3.9 mm);
- the clamps had to move into the low-side channels;
- the inner 4.7 µF sits 7–8 mm from its die.

The lead then picked this layout (H2b).

**Hot loop (checker S1), estimate:** high-side pair → phase → TOLL → LSS → 1 mΩ wheel shunt → GND → In1 return under the column → 100 nF between the dies → VBUS. **About 3–6 nH** (EST), of which:
- packages: SON pair ~0.5, TOLL ~1;
- shunt 2512: ~1;
- 0603 ESL: ~0.6;
- top-to-In1 return, 0.21 mm apart and ~20 mm long: ~0.7;
- vias: ~0.2.

At 40 A switched in ~60 ns (0.7 A/ns), that is a 2–4 V overshoot, ringing at tens of MHz against the TOLL's Coss. Bench item: scope SHx at 40 A and tune the DNP snubber.

**Stage 2 routing rules added:** GH and SH to both dies of a pair symmetrically (equal-length branches from the driver lane); GL with LSS as a pair; nothing across a die's own drain; no track across the bus and phase necks.

**Corrections to Layout1's README (checker B2/B3):** Layout1's README said the Kelvin 10 Ω parts sat "at their own shunt pads" and the driver parts "at their pins". **Neither was true in Layout1:**
- the 10 Ω parts were 60–84 mm away in the top logic band;
- R113/C109 were 57 mm from U102;
- the driver strip was 12–19 mm from its pins.

Layout2 places them as described, and the S6 check now fails the build if any drifts.

## Thermal (Layout3: the checker's runs; A5 DECIDED)

### Layout3 (the checker's runs on the Layout3 copper, 2026-12-23)

*From the checker's Layout3 review. The builder ran no thermal model (the lead's CPU rule). Setup: geometry from the Layout3 board with the real mask polygons; gap pad 0.5 mm, 5 W/m·K; 40 °C air, 95 % duty, 29.4 V, 20 kHz, 0.5 mm grid. Each high side: 20 vias in each drain pad; side vias 21 / 14 / 15 / 19 / 13 / 14 / 11 / 24, as built.*

**35 A per wheel steady, then 60 A for 2 s:**

| Case | 35 A, 2.0 °C/W | 60 A × 2 s, 2.0 °C/W | 35 A, 2.5 °C/W | 60 A × 2 s, 2.5 °C/W | Rise in 2 s |
|---|---|---|---|---|---|
| hs2, 50/50 (Q503) | **95.8 °C** | **126.8 °C** | 104.5 °C | **135.5 °C** | 31.0 K |
| hs1, 50/50 (Q501) | **95.6 °C** | **126.9 °C** | 104.3 °C | **135.6 °C** | 31.3 K |
| **hs2, 55/45 on the hottest dies** (Q503/Q403) | **98.3 °C** | **134.9 °C** | **107.0 °C** | **143.6 °C** | 36.6 K |

- **Steady state at 35 A: 96–107 °C.** Firmware's limit is 125 °C.
- **Peaks: 127–135 °C on 2.0 °C/W, 136–144 °C on 2.5 °C/W.** The worst case (55/45 on 2.5 °C/W) is **143.6 °C, 6.4 K under the 150 °C target** (FET limit 175 °C, NTMFS5C628NL p1).
  - That's over the lead's 5 K line, so neither the 1.0 mm board nor moving caps for more side vias is needed now.
  - If the bench takes margin away, the 1.0 mm board is the bigger lever: −9 to −10 K at the peak (checker, Layout2 geometry).
  - hs1 wasn't run at 55/45; expect the same +2.5 K steady and +8 K at the peak (checker).
- **Junction over the NTC at 35 A / 95 % (2.0 °C/W):** hs1 **19.2 K**; hs2 **23.7 K** (50/50), **26.0 K** (55/45). The NTC is on the left wheel only: with the right wheel loaded alone, about 24–25 K, about 27 K at 55/45 (checker's estimate, not a run). Firmware's 30 K covers all of them with about 3 K to spare.
- **Decay after a peak:** 12 K × e^(−t/0.28 s) + 19 K × e^(−t/1.44 s) (checker, Layout2-geometry run). Firmware's single τ = 1.6 s errs safe.
- **The peak gate holds:** 105 + 36.6 = 141.6 °C, 8 K of margin. On 2.5 °C/W the 35 A steady state (104–107 °C) sits right at the gate, so peaks straight from full continuous load may be blocked there. That errs safe.
- Against the Layout2 geometry with the checker's modelled via fix (130–131 °C at 50/50), Layout3 is about 4 K better, even with fewer side vias: the 0.5 mm gap pad and the larger bare area more than make up for them.
- **Limits (checker):** 0.5 mm grid; heat capacities are estimates; RDS(on) held at one temperature per run; 55/45 run in hs2 only.
- The bench heat run is still the final check ("Bench").

### Layout2 (the builder's runs, kept for the record; superseded above)

*The "pair 3.5 K/W" rows are removed (checker S1): on Layout2 the model's own pair coupling is 1.5 K/W, so they double-counted. The heatsink (2.0 / 2.5 °C/W) brackets the result instead.*

**Model:** `Scripts/thermal_model.py`, the checker's independent board model (copied, with builder additions). It runs on the Layout2 copper (`Scripts/export_thermal_geom.py`), on a 0.25 mm grid, 4 layers, with the via-in-pad. Gap pad: 1 mm at 3 W/mK. Isothermal heatsink: 2.0 °C/W (ASSUMED H1) and 2.5 °C/W (conservative, lead). Losses come from the FET package report's model, with RDS(on) iterated on each die's temperature (`Scripts/thermal_cases.py`).

**Superposition:** one unit-watt solve per loss group; then every current, duty and heatsink case. Two drive directions, hs1 and hs2. The model's own die-to-die coupling is 1.2–1.5 K/W over the heatsink (Layout2 ran a "pair 3.5 K/W" variant from the FET package report too; dropped, see the note above). Results: `ThermalLayout2.json`, calcs §12, export `…-Layout2-…-thermal.txt`.

**Design case: 35 A per wheel continuous, 95 % duty, 40 °C air, 29.4 V, 20 kHz** (A5 DECIDED):

| Heatsink | Coupling | Hottest die | Tj | Heatsink | TEMP (NTC) reads | Junction − NTC |
|---|---|---|---|---|---|---|
| 2.0 °C/W | model | Q405 (hs1) / Q503 (hs2) | **112 °C** | 71 °C | 84 / 73 °C | 28 / 39 K |
| 2.5 °C/W | model | same | **122 °C** | 81 °C | 94 / 83 °C | 29 / 40 K |

Board total ~17.3–17.8 W; 2.24–2.33 W per high-side die.

**The lead's earlier cases (40 A):**
- 50 % duty: Tj 109–124 °C;
- 95 % duty: Tj 131–154 °C.

Junction − NTC is 25–59 K, larger at 95 % and in the hs2 direction (the NTC is at the hs1 pair).

**Sustained high duty: the current at which the hottest Tj = 125 °C at 95 %:**

| | 2.0 °C/W | 2.5 °C/W |
|---|---|---|
| Model coupling | 38.5 A (NTC 79–92 °C) | 35.6 A (NTC 84–95 °C) |

**60 A for 2 s from the 35 A steady state (Layout2; Layout3's answer is above).** Layout2 figures (a transient solve: `thermal_model.py step=`, implicit Euler, drive hs1; heat capacities EST; the watts are taken at the bound's temperatures, so slightly high):

| Heatsink | Coupling | 0.5 s | 1 s | 2 s |
|---|---|---|---|---|
| 2.0 °C/W | model | 137 °C | 147 °C | **161 °C** |
| 2.5 °C/W | model | 147 °C | 157 °C | **171 °C** |

The checker's own Layout2 run of the same peak gave 155–157 °C (2.0 °C/W) and about 164 °C (2.5 °C/W), against a 150 °C target. Each high-side die takes ~6.1–6.5 W at 60 A. The NTMFS5C628NL's limit is 175 °C (p1). A simple bound (heatsink frozen, the full over-heatsink resistance at once) gives 181–203 °C. The simulation replaces it.

**Time constants** (the transient; heating and cooling alike, since the network is linear):
- **FET area:** the hottest die reaches 35 % of its over-heatsink rise in 0.5 s and 71 % in 2 s. A single-pole fit gives **τ ≈ 1.2–1.6 s**.
- **Heatsink:** R × C ≈ 2.0 K/W × ~270 J/K (EST, ~0.3 kg aluminium) ≈ **9 min**.
- **Bus necks:** ~0.02 s along the copper; the board around them ~1–3 s (EST).
- **What that means for Firmware:** TEMP tracks the heatsink's slow drift well but lags a 2 s peak. During a 60 A, 2 s peak the junction − NTC offset grows by about 31–37 K (the checker's Layout3 "rise in 2 s", above).

**What it means (builder's reading, for the lead):**
1. **On Layout2, 35 A continuous at 95 % held 125 °C only on the 2.0 °C/W heatsink.** Layout3 holds it at 96–107 °C on either heatsink (checker, above).
2. **60 A for 2 s from a hot 35 A steady state landed at 155–171 °C** on Layout2 (target 150 °C, FET limit 175 °C). **Layout3's via changes fixed it: 127–144 °C in the checker's runs**, verified in the model; the bench heat run is still to come. Firmware's peak gate adds margin ("Notes for Firmware").
3. **The die's own path to the heatsink dominates:** 14–16 K/W per die over the heatsink, against RthJC 1.3.
   - **Not the gap pad:** the what-if below gains only ~4 K.
   - **The vias are the bottleneck:** 12 vias of 0.3 mm under each die, plated 18 µm (JLCPCB average; the epoxy fill counted as 0), come to roughly 20 K/W in parallel through 1.6 mm (EST). So most of the heat first spreads sideways through the top copper.
   - **Levers:**
     - **applied in Layout3:** 20 vias in each drain pad (0.9 mm pitch: the pads weren't full after all, checker), two rows beside each pad, more bare copper, the 0.5 mm gap pad;
     - not applied: a thinner board (1.0 mm cuts the via and FR4 path ~40 %, EST; the lead keeps 1.6 mm for now), conductive via fill, top-side-cooled packages with the heatsink on top (a different layout).
4. The NTC is beside the hs1 pair, so the hs2 direction reads lower for the same junction (Layout3: 19 K hs1 against 24–26 K hs2). Firmware's 30 K × (I/35) covers both.

**What-if: thinner gap pad** (0.5 mm at 5 W/mK instead of 1 mm at 3 W/mK; drive hs1; `Exports/…-Layout2-…-thermal.txt`):
- 35 A at 95 %: Tj 108 °C (2.0 °C/W) and 118 °C (2.5 °C/W) with the model's coupling, against 112 and 122 °C;
- the 95 % limit rises to 39.8 A and 36.8 A;
- the die's self resistance over the heatsink falls only from 14.2 to 13.2 K/W.

Worth ~4 K, not a fix on its own. Layout3 specifies this gap pad anyway (checker B1).

## Draft5 vs Draft4

Refs stay stable: two holes were appended (H607, H608); the rest are footprint changes.

| Item | Draft4 | Draft5 | Notes |
|---|---|---|---|
| **LEAD CHANGE (JLCPCB fit): bus and motor terminals** | Würth REDCUBE press-fit (M5 7460305; M6 TO PICK), placeholder footprints | **Bolt-through plated holes**, project footprints `BoltTerminal_M6_Plated` (BUS+, J101) and `BoltTerminal_M5_Plated` (BUS−, J102 and the 4 motor terminals) | <ul><li>**Holes:** M6 6.4 mm, a **routed** plated hole (JLCPCB drills to 6.3 mm; the lead kept the standard 6.4 mm). M5 5.3 mm, drilled. The two sizes still stop a swapped bus lead.</li><li>**Pads:** 14 mm (M6) and 12 mm (M5) on every copper layer, with 16 and 12 stitching holes (0.4 mm drill, 0.95 mm pad: ring 0.275 mm over JLCPCB's 0.254 mm).</li><li>**Current path:** the clamped pads on both faces, plus the stitching to the inner layers. JLCPCB's plating is 18 µm average (Capabilities 1.4), so the barrel isn't a current path (Audit V2 §2.3). Pours connect solid, with no thermal reliefs.</li><li>**Hardware (bought separately, not at LCSC):** bolt, ring lug on top, Nord-Lock or serrated washer and nut underneath, torque stripe (B2). Nord-Lock sizes are estimates (NL5 9.1 mm, NL6 10.8 mm OD).</li><li>Closes open item 3; the Würth datasheet search is moot.</li></ul> |
| Heatsink clamp holes | 6 × M3 | **8 × M3:** H607, H608 added beside the FET fields (ASSUMED H1) | Layout puts 4 at the corners, 2 beside the FET rows (H605, H606) and 2 between the bridges (H607, H608) |
| TPS7A4001 land (U201) | KiCad DGN0008B, 0.5 mm pins, EP vias | **TI's own land** (SBVS162B p22, "Land pattern example": 1.4 × 0.45 mm pins), `TI_DGN0008B_Land` | KiCad's 0.5 mm pins leave 0.15 mm between pads, under JLCPCB's 0.16 mm for 2 oz. EP vias go in at routing |
| DRV8701 land (U401, U501) | KiCad RGE0024H with 0.2 mm EP vias | **Same land without the built-in vias** | 0.2 mm holes are under the 2 oz floor (0.3 mm, BoardSetup V2). PowerPAD vias go in at routing (layout rule 9) |
| Micro-Fit 2×12 land (J301) | KiCad's, 1.5 mm pads on 1.02 mm holes | `MicroFit3_43045-2412_2x12_JLC2oz`, **1.6 mm pads** | The ring was 0.24 mm, under JLCPCB's 0.254 mm for 2 oz; now 0.29 mm. Hole, pitch and pegs unchanged. TO CONFIRM against Molex's 43045 drawing (not in our set) |
| Hybrid land | `CP_Panasonic_G16_VibrationProof` | **Renamed** `CP_HybridG16_VibrationProof`, same land | Done while V2's QFN/DFN/SON rule matched "Pana**son**ic" (case-insensitive `*SON*`). V3 (`*SON-*`) fixed that; the rename is harmless |
| Parts | 197 (6 DNP), 91 nets | **199 (6 DNP), 91 nets** | +2 holes |

## Layout stage 1 (Layout1, 2026-12-23; superseded by Layout2 above)

`PowerBoardV1.kicad_pcb` is generated by `Scripts/build_layout.py` from the netlist, so it can be rebuilt from scratch. It's placement, planes, outline and holes only: **no signal routing** (stage 2).

**Rules:**
- **Rules file source:** `PowerBoardV1.kicad_dru` is an **identical** copy of `Tools/JlcpcbRules/JLCPCB-2oz-2026-12-23-V3.kicad_dru` (V3, final, 2026-12-23), copied by `build_layout.py`. V3's canary fails on any difference, so this note lives here, not in the file.
- Board Setup is set by the script per `BoardSetup-2026-12-23-V2.md`:
  - clearance 0.16 mm; hole 0.30 mm; via 0.60 mm; via ring 0.15 mm;
  - mask web 0.20 mm; mask expansion 0; mask-to-copper 0.09 mm; silk clearance 0;
  - Default class 0.20 mm clearance, 0.6/0.3 mm vias.
- **Power net class:** VBUS, BUS_NEG, SH1/SH2, LSS. Its clearance is 0.20 mm, the most the DRV8701's SH pins allow (0.20 mm to its exposed pad). That's above IPC-2221 B4, 0.13 mm for 31–50 V coated (the standard isn't in our set: TO CONFIRM). Pours keep 0.40 mm.
- **Canary** (`test/RunTest-V3.sh` on our copy): **PASS.** Identical to the master; 30 and 48 hits; every rule fired; the HV class still enforced.
- **Through vias only:** 385 vias, all 0.3/0.6 mm through vias.

**DRC** (`Exports/PowerBoardV1-Layout1-2026-12-23-drc.rpt`, rules V3, run with `--refill-zones --exit-code-violations --severity-all`; exit 5):

| Item | Count | What it is |
|---|---|---|
| JLC rule lines in the report | 23 (`JLC silkscreen to pads`) | Proof the rules file is live |
| **Unconnected pads** | **219** | Expected: not routed |
| Clearance, courtyard / assembly spacing, hole, ring, zone, mask | **0** | — |
| Starved thermal (error) | 2 | C201 pad 2 and U202 pad 3 (GND) in the dense logic corner get one spoke. A GND via each at routing |
| Silk to pads (warning) | 23 | All from KiCad's stock test-point and TOLL footprints, their own silk on their own pads. Silk pass in stage 2 |

**Placement** (top side only, SMT; the Micro-Fit and the terminals are the only through-hole parts). Bands, top to bottom; the right wheel mirrors the left about x = 50:

| y (mm) | What |
|---|---|
| 0.6–12.4 | Port J301 at the top edge, centred, facing the main board (**assumed**: that the main board sits on that edge). Local rail and logic in the left corner; test points in the right |
| 12.6–25.4 | Each wheel's slow signals: inputs, VREF RC, short comparator. Centre column: buffers, the regen flag, REF_MID |
| 25.4–58.8 | **8 hybrids per wheel**, 3 × 3 grid, symmetric about the bridge. The ninth slot (bottom middle) holds the **DRV8701** with its pin parts, about 12–19 mm from its FETs |
| 58.9–62.7 | The bridge ceramics (4 × 4.7 µF) and the wheel shunt, between the hybrids and the FETs |
| 62.8–76.7 | **FET row HS1, LS1, LS2, HS2.** Each half-bridge sits straight above its own terminal. The LS sources meet in the middle at the shunt; each HS drain faces open VBUS copper for its via field. Centre: the INA240 (U101) just above the three bus shunts, away from the switch nodes, with the Kelvin net ties at the shunt pads |
| 81–95 | Terminals: L M+, L M−, BUS+ (M6), BUS− (M5), R M−, R M+ |

**Planes and pours:**
- **In1:** solid GND.
- **In2:** a VBUS plane from the hybrids through the FET field to BUS+ (y 25–80), GND under the logic, and the phase nodes under the terminals.
- **Top:**
  - VBUS over the hybrids and down both HS drain columns;
  - an LSS strip across the LS sources to the shunt;
  - SH1 and SH2 from the FETs straight down to the terminals;
  - BUS+ and BUS− islands;
  - GND fill, with GND patches (vias to In1) at each hybrid and bridge-ceramic return that sits inside a VBUS or LSS pour.
- **Bottom:**
  - bare heatsink pads under the FETs: VBUS under each HS, SH1 and SH2 under the LS tabs;
  - the phase and bus pours carried to the terminals;
  - GND fill elsewhere.
- **Sizing** (calcs §9: IPC-2221 as a conservative proxy; IPC-2152 isn't in our set). The narrowest necks, steady-state rise:

| Path | Copper at the neck | Rise |
|---|---|---|
| Phase node SH1 | top 11.2 + bottom 6.3 mm, 2 oz | 11 °C at 40 A; 29 °C at 60 A |
| Phase node SH2 | top 9.7 + bottom 9.6 mm | 10 °C at 40 A; 24 °C at 60 A |
| VBUS | top 10.6 + bottom 14.2 (2 oz) + In2 14.2 mm (1 oz) | 21 °C at 80 A |
| BUS− | 10.8 mm on all four layers | 21 °C at 80 A |

  Both bus paths reach about 100 °C rise at 160 A steady state. That overstates a peak of seconds, but **160 A must stay a short peak**. The necks are a few mm long, so the real rise is lower (estimate).

**Heat path (ASSUMED H1; calcs §9, estimates):**
- FET → top copper → thermal vias → bare bottom pad → 1 mm gap pad → 2 °C/W heatsink.
- **Thermal vias:** 0.3/0.6 mm, beside the pads, never in them. Tented on top (KiCad's default, JLCPCB's default). Open on the bottom, where the heatsink pad's mask opening exposes them. Not plugged. **Standard price.**
- **Junction rise over the heatsink at 40 A, 29.4 V, counting each FET's own pad only:**
  - **HS FETs (TDSON): about 63–65 °C**, 32–35 vias each;
  - LS FETs (TOLL): about 19–24 °C.
- **Heatsink:** up to 19 W, so about 38 °C over ambient. At 25 °C ambient the HS junctions reach about 128 °C; at 40 °C, about 143 °C (limit 150 °C).
- That's worse than the addendum's HeatPath figure (copper 15–25 °C over the heatsink), but conservative: it ignores spreading into the big VBUS pour and the In2 plane.
- **Option for the Owner's quote:** via-in-pad (filled and capped, a paid option on 4 layers) under the HS drain pads would remove most of the lateral-spreading term.

**Holes:** 501 per board (385 vias, 106 plated pad holes, 10 non-plated), well under the ~1,500 where JLCPCB starts charging extra (Audit V2 §2.4).

**Doesn't fit 100 × 100:**
- **The heatsink.** The terminal strip (y 81–95) carries nuts, washers and lug bolts on the bottom, and they're live. So the heatsink can't cover the whole board.
  - The contact area is drawn on F.Fab as **y 8–82 mm (100 × 74 mm)**.
  - So HeatPath's 100 × 100 × 25 mm heatsink must be **100 × 74 mm, or relieved** under the terminal strip.
  - The Micro-Fit's pins (y 1–5) are outside the area too.
  - **Owner decision, H1.**
- **Everything else fits.** The logic corners and driver strips are densely packed (0.25 mm grid): routing will show whether they need 2–4 mm more height.

**Assumptions** (also in the fab notes, F.Fab, right of the board):
- **H1:** heatsink and gap pad; the bare bottom pads are at VBUS and phase potential, so the gap pad must insulate. Meter the heatsink to the bus and to each terminal after assembly.
- **H2:** mixed FETs, two packages.
- **A5:** 40 A continuous, 60 A limit per wheel.
- **Stackup:** JLCPCB's 2 oz stackup is UNVERIFIED. 1 oz inner is the lead's choice; JLCPCB's standard 4-layer inner copper is thinner (BoardSetup V2 §B), so confirm it in the quote.
- **Port edge:** assumed to face the main board.

**For stage 2 (routing):**
- gate loops (GH/SH and GL/LSS pairs);
- Kelvin pairs from the net ties;
- the PowerPAD vias under the DRV8701 and the TPS7A4001;
- a GND via at C201 and U202;
- the ground star by the bus shunts (layout rule 8);
- the silk pass;
- keep the pour necks above: no tracks across them.

## Draft4 vs Draft3

Refs stay stable: parts were appended at the end of each sheet. Only net names changed on existing parts.

| Item | Draft3 | Draft4 | Notes |
|---|---|---|---|
| **R1:** Kelvin averaging net ties | R107–R109 on plain GND, R110–R112 on plain BUS_NEG | **Six net ties, NT101–NT106**, one at each bus-shunt pad: GND → KP1–3_PAD → 10 Ω → BSNS_P, and BUS_NEG → KN1–3_PAD → 10 Ω → BSNS_N | Layout can no longer join an averaging resistor to other copper. Rule F now checks that each 10 Ω reaches its rail only through its own tie (mutation-tested) |
| **R2:** hybrid supportive-terminal pads | TO DRAW | **Drawn** from Panasonic's land sheet (`Hybrid_landP_e.pdf` p1, downloaded and logged): vibration-proof, size G. Each terminal gets one cross-shaped land: a 4.4 × 2.5 mm strip plus a 1.3 × 4.7 mm bar for the supportive terminals | **TO CONFIRM with Panasonic:** the sheet says size code "G", not G12/G16. The ZS sheet gives G16 the same 10.3 mm base, 3.2 × 1.2 mm terminals and 4.6 mm pitch. By my reading of its drawing (estimate), the supportive terminals sit about 3.45–4.8 mm from centre; the bar covers 3.15–4.45 mm. Open item 4 |
| **REF_SENSE source** (lead, from the main board's review) | 5k divider + 4.7k 1 % = 9.7k, against REGEN_I's 10k 1 % | **10.00k each.** R104 is 10k 0.1 % (C95204). R116 is 5.00k 0.1 % (C862232, Yageo RT0603BRE075KL, 159,000 in stock), after the 10k/10k 0.1 % divider's 5.00k | Residual: ±20 Ω tolerance, ±31 Ω tempco over ±50 K (estimate), so ±0.51 % worst case. With a 10k load on the main board, a 0.3 V ground shift leaves 0.77 mV (0.12 A), against 4.5 mV (0.68 A) in Draft3 (calcs §4). Rule F checks the match and the 0.1 % parts |
| C110 on REF_MID | 100 nF fitted | **DNP** | Fitted, it makes REF_SENSE a 5k source at PWM frequencies, against REGEN_I's 10k (the checker's 2× ripple point). Unfitted, REF_SENSE is a flat 10k source and follows 3V3_PB noise just as the INA240's own VS/2 does. Fit it only if the bench shows noise |
| **SHORT_N, REGEN_N** (lead, from the main board's review) | Straight from the TLV7021 open-drain outputs (Ioff only inferred) | **Through SN74LVC1G07 buffers, as NFAULT_N does.** U103 for REGEN_N (sheet 1); U203 for SHORT_N (sheet 2). Both wheels' comparators wire-OR onto SHORT_LOC. Each local node has a 10k pull-up (R117, R209) and each buffer its own 100 nF | The LVC1G07's Ioff is specified: ±10 µA at VCC = 0 (SN74LVC1G07 p6). It adds about 4 ns (LCSC listing). Rule E now accepts only parts with a specified Ioff on open-drain port outputs (the TLV7021 fails it; mutation-tested) |
| **N4:** port GND count | — | **Settled: 7 ground-return contacts** (pins 2, 4, 8, 11, 14, 17, 21). The netlist has 8 pins on GND: those 7 plus pin 23 (BOARD_PRESENT_N). It matches the table | Pin 23 is a pull-up input on the main board, so it carries no ground current. The cable estimate is now one figure: 3.6 mΩ (estimate), replaced by bench step 5 |
| **N1:** VM tracking | — | On the record: τ ≈ 31 µs, so SHx ≤ VM + 1.2 V needs the bus to rise slower than about 38 V/ms (calcs §7) | Bench list and open item 7: scope VM against VBUS during the regen test |
| **REF_SENSE conditions** | — | New section below | For the main-board builder and Firmware |
| Parts | 185 (5 DNP), 83 nets | **197 (6 DNP), 91 nets** | +6 net ties, +2 buffers, +2 pull-ups, +2 100 nF; C110 now DNP |

## Draft3 vs Draft2

| Item | Draft2 | Draft3 | Notes |
|---|---|---|---|
| **LEAD CHANGE (vibration):** bulk hybrids | 6 × EEH-ZU1H221P per wheel (standard), plus 2 DNP footprints | **8 × EEHZS1H221V per wheel, all fitted** (C454279): Panasonic ZS, vibration-proof. Refs C420–C425 and C427/C428 (C520–C525, C527/C528) | <ul><li>**Why:** this is a mower. Panasonic's vibration test is 30 G for the vibration-proof parts against 9.1 G for standard ones (ZU p4).</li><li>**Ripple:** 3.7 A at 100 kHz / 125 °C × 0.85 at 20 kHz = 3.15 A each (ZS p2). 8 give **25.2 A against about 20 A RMS at 40 A (×1.26)**; 19 % over at 60 A, for seconds.</li><li>**Stock:** 160 for 10 boards, against 1,250 on 2026-12-23.</li><li>**Kept as the noted alternative:** the ZU (EEH-ZU1H221P, standard, 185 in stock; 6 per wheel would do).</li></ul> |
| Hybrid land | KiCad CP_Elec_10x14.3 | **Its own land:** project footprint `PowerBoardV1:CP_Panasonic_G16_VibrationProof` (`PowerBoardV1.pretty`, written by build_schematic.py, with an `fp-lib-table`) | <ul><li>**Main pads:** copied from CP_Elec_10x14.3; they cover the G16 terminals (I 3.2, W 1.2, P 4.6 mm, ZS p1).</li><li>**Not drawn: the supportive-terminal pads.** ZS p1 gives only their sizes (R 0.70, S 6.9, T 1.3 mm), not a land drawing. They're **TO DRAW before layout**, from Panasonic's mounting spec or land drawing (not in our set).</li></ul> |
| Bulk capacitance | 12 × 220 µF = 2.64 mF per board; 5.28 mF for two | **16 × 220 µF = 3.52 mF per board; 7.04 mF for two** | **For the main-board builder:** the main spec's precharge is sized for 5.3 mF. This is ×1.33: a longer precharge time, and 3.0 J per charge in its resistor instead of 2.3 J (3.7 J at +20 % tolerance; calcs §7). It needs re-checking. |
| Board area | 12 hybrids, about 17 % of 100 × 100 mm | 16 hybrids at about 12 × 12 mm each, **about 23 % of the board**, all on top (the heatsink is underneath), 16.8 mm tall | Layout rule 13. If it doesn't fit, the board grows or some hybrids sit beyond the heatsink's footprint |
| **Regen threshold** | Basis "to confirm" | **Closed.** Firmware confirmed the ~60 A decel limit is per wheel, so 120 A per board. The ~146 A flag stands, about 20 % above it | The bench checks the margin once REGEN_I is calibrated |
| **Spec line** for SO | "…and to the VREF network" | `DesignSpec-PowerBoard-Draft.md` now reads: SO goes to the port (ISENSE) and the short comparator only, and VREF comes from the port. Marked "(corrected 2026-12-23; the Draft1 builder caught it)" | The only edit to that spec |
| **DIR idling low** | Open item | **Closed on this side.** Per the lead, the main board's Draft7 ANDs DIR, DRV_SLEEP_EN and PWM with BUS_GOOD, and clamps VREF when the bus is low | Pointer: the main board's Draft7 (main-board builder's branch). It isn't in the `DesignSpec-V1-Draft.md` copy here |
| H-bridge report §4 | Flagged | The lead carries the correction | No edit here |
| DNP count | 9 | 5 (4 gate–source C, 1 lower clamp) | — |

## Draft2 vs Draft1

New parts were added at the end of each sheet, so every Draft1 reference designator still points at the same part. Only the Kelvin net ties on the bus shunt (NT101, NT102) are gone.

| Item | Draft1 | Draft2 | Why |
|---|---|---|---|
| **B1** VM supply | 1 Ω (R401/R501), 2 × 4.7 µF + 100 nF | **2.2 Ω** (C17947), **3 × 4.7 µF** + 100 nF (C426/C526 added) | <ul><li>**Capacitance:** 9.4 µF nominal was under the DRV8701's 10 µF minimum (SLVSCX5B p3). It's 14.1 µF now.</li><li>**Ramp:** a hard 29.4 V step now reaches VM at 0.9–1.9 V/µs (nominal down to −50 % DC bias), under the 2 V/µs abs max (p5).</li><li>**Drop:** VM falls 34 mV at 15 mA.</li></ul> |
| **B2** loose BUS− | Not covered | A README section, plus REF_SENSE (below) | Locking lug hardware, the firmware cross-check, and a bench test. No schematic change was needed beyond REF_SENSE |
| **Lead + Firmware: port pin 24** | GND | **REF_SENSE**: a copy of the INA240's VS/2 reference. A 10k/10k 0.1 % divider (R114/R115, C110) feeds 4.7 kΩ (R116) to the port | <ul><li>**Why:** with BUS− lifted, the cable's ground pins shift this board's ground by about REGEN_I's own mV per amp, which would blind the check.</li><li>**What the main board does:** it reads REGEN_I − REF_SENSE. REF_SENSE against its own ground shows the shift.</li><li>**Ground pins:** 7 remain.</li></ul> |
| **S1** protection layers | No table | Table below | Team rule for anything that drives |
| **S2** dead local rail | Not covered | README note and sheet 2 note; firmware check; bench test | — |
| **S3** bus-shunt Kelvin | Net ties on the middle shunt only | **Averaged:** 10 Ω from every shunt pad (R107–R112) | A tenth of a milliohm of copper difference had been a 10 % error |
| **S4** TVS | MDD SMDJ33A (53.3 V clamp) | **JKSEMI SMDJ30A** (C5267378, 5,050 in stock) | <ul><li>**Ratings:** VR 30 V, above the 29.4 V full charge. VC 48.4 V max at 62 A (JKSEMI p2).</li><li>**Not used:** MDD's SMDJ30A shows 0 in stock, and the SMDJ28A's 28 V standoff is under 29.4 V.</li><li>**Kept:** the DNP lower-clamp footprint.</li></ul> |
| **S5** bulk ripple | 5.2 A each, unverified | Panasonic's ZU and ZS datasheets fetched. 6 ZU per wheel kept; **2 DNP footprints added per wheel** (C427/C428, C527/C528) | <ul><li>**ZU:** 4.42 A each at 20 kHz, 125 °C, so 6 give 26.5 A against 20 A RMS at 40 A.</li><li>**ZS:** 3.15 A each, so it needs 8.</li></ul> |
| **S6** addendum comparison | "The addendum's 0.4 W shunt is wrong" | Corrected (open item 9) | No addendum figure is wrong |
| **S7** analog outputs | 1 kΩ (R104, R205, R410, R510) | **10 kΩ** on TEMP, REGEN_I and ISENSE; REF_SENSE is 9.7 kΩ | <ul><li>**Back-feed** into a parked main board is ≤ 0.17 mA (≤ 0.48 mA from ISENSE at a 4.8 V fault level).</li><li>**Filtering:** the 10 kΩ can be the R of the main board's 200 Hz RC.</li></ul> |
| **S8** "VREF 0 V = no drive" | Wrong | Corrected in design_calcs §2, on sheets 4–5 and here | — |
| Nit 1 | C203 alone | C208, a second 10 µF on 3V3_PB | Keeps COUT above 4.7 µF after DC bias |
| Nit 3 | TLV7021 called Ioff-safe | Marked **inferred** (check_netlist and here) | — |
| Nit 4 | Regen comparator unfiltered | R113 1k / C109 10 nF into U102 IN+ (10 µs) | Stops REGEN_N chatter |
| Nit 5 | BUS+ and BUS− both M5; motor terminals "keyed" | **BUS+ M6, BUS− M5** (placeholders). Motor terminals are "colored", not keyed | A reversed bus lead can't be bolted on |
| Nit 6 | SP/SN straight from the net ties | 0 Ω footprints R416/R417, R516/R517 | Room for an RC if the bench shows spikes |
| Nits 2, 7–12 | — | Fixed in this README and on the sheets (see "The 12 nits") | — |

**Also changed:**
- `../DesignSpec-V1-Draft.md`: the pin-24 row only, in this worktree. The main-board builder makes the identical change on their branch.
- `check_netlist.py`:
  - **E:** analog outputs now need ≥ 4.7 kΩ in series and a source impedance of 9–20 kΩ.
  - **F (new):** the bus-shunt taps must be averaged by three equal resistors each, and REF_SENSE must come from an equal divider across the INA240's own supply.

  We broke a copy of the netlist (REF_SENSE renamed) and it failed 5 ways.

## How to regenerate and check

All headless. The KiCad app is never opened.

```
cd Hardware/V1/PowerBoard
python3 Scripts/build_schematic.py                      # writes PowerBoardV1.kicad_pro and the 6 sheets
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$K sch erc --severity-all -o <out>-erc.rpt PowerBoardV1.kicad_sch
$K sch export netlist --format kicadsexpr -o <out>.net PowerBoardV1.kicad_sch
python3 Scripts/check_netlist.py <out>.net              # design vs netlist, port table, pulls, series R, open drain, Kelvin, REF_SENSE
python3 Scripts/design_calcs.py                         # losses, thresholds, VREF, gate timing, charge pump, rails, protection
python3 Scripts/bom_stock.py <out>-bom-lcsc-stock.tsv   # grouped BOM + live LCSC stock
$K sch export pdf -o <out>-schematic.pdf PowerBoardV1.kicad_sch
# layout stage 1 (KiCad's bundled Python, for pcbnew):
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
    Scripts/build_layout.py <out>.net      # writes PowerBoardV1.kicad_pcb, .kicad_dru, LayoutStats.json; sets Board Setup
zsh ~/Initiatives/Projects/ElectricalTeam/Tools/JlcpcbRules/test/RunTest-V3.sh <scratch dir> $PWD/PowerBoardV1.kicad_dru   # canary: must print PASS
$K pcb drc --refill-zones --exit-code-violations --severity-all --format report -o <out>-drc.rpt PowerBoardV1.kicad_pcb
$K pcb render --side top --quality basic -o <out>-render-top.png PowerBoardV1.kicad_pcb
```
Run `design_calcs.py` after `build_layout.py`: section 9 reads `LayoutStats.json` (thermal-via counts).

**Draft6 / Layout2 additions:**
```
python3 Scripts/test_pinmap_checks.py <out>.net <scratch dir>   # G/H mutation proof: must print PASS
$B Scripts/build_layout.py <out>.net [--hs-per-switch=N --rg-fp=0402|0603 --out=DIR]   # exits 3 on an S6 miss; --out for fit studies
# thermal (system python3; numpy/scipy). Geometry from the board, then one basis run per drive direction (~25 min each)
$B Scripts/export_thermal_geom.py PowerBoardV1.kicad_pcb <geom>.json
python3 Scripts/thermal_model.py <geom>.json basis_hs1 basis=1 drive=hs1 fets='<json>' legs='<json>' hs_y0=9.6 hs_y1=83.6 \
        probe=2.04,63.48 mutual=Q401 > basis_hs1.out        # and drive=hs2 mutual=Q403 > basis_hs2.out
python3 Scripts/thermal_model.py <geom>.json step_hs1 basis=1 drive=hs1 fets=... legs=... hs_y0=9.6 hs_y1=83.6 \
        only_step=1 step=<dP.json> t_end=2.0 > step_hs1.out  # the 60 A x 2 s transient
python3 Scripts/thermal_cases.py basis_hs1.out basis_hs2.out ThermalLayout2.json step_hs1.out
```
The inputs used are in `ThermalInputs/`: `fets.json` (die → [drain net, RthJC]: NTMFS 1.3 K/W p1, IPT 0.4), `legs.json` (wheel → [HS1 dies, LS1, HS2 dies, LS2]) and `dp_hs1.json` (the 60 A step's extra watts per loss group, from `thermal_cases.step()`). Pass the first two as their contents: `fets="$(cat ThermalInputs/fets.json)"`.

- `Scripts/` holds copies of the main board's `sexpr.py`, `libquery.py`, `build_schematic.py` and `check_netlist.py`, adapted here.
- The DRV8701E is a project symbol (`PowerBoardV1.kicad_sym`), with pins from SLVSCX5B p3–4.

**Draft7 / Layout3 additions:**
```
$B Scripts/build_layout.py <out>.net --out=<scratch> --break=C214,R212,C211   # S6 proof: must exit 3 naming all three
$B Scripts/build_layout.py <out>.net --out=<scratch> --break=C215              # Draft8: must exit 3 naming C215 at U205 pin 1
```
The thermal commands above are unchanged; for Layout3 pass `gap_t=0.5 gap_k=5` (the specified gap pad). Not run by the builder this round (CPU rule).

**Exports** (`Exports/`, dated, never overwritten). The Draft1–Draft7 and Layout1–Layout3 sets stay as they were.

| File | What |
|---|---|
| `PowerBoardV1-Draft7-2026-12-23-schematic.pdf` | All 7 pages |
| `PowerBoardV1-Draft7-2026-12-23-erc.rpt` | ERC: 0 errors, 0 warnings |
| `PowerBoardV1-Draft7-2026-12-23.net` | Netlist |
| `PowerBoardV1-Draft7-2026-12-23-netcheck.txt` | `check_netlist.py`: 0 problems |
| `PowerBoardV1-Draft7-2026-12-23-pinmap-mutations.txt` | `test_pinmap_checks.py`: PASS |
| `PowerBoardV1-Draft7-2026-12-23-calcs.txt` | `design_calcs.py` (§12 without the pair-3.5 rows) |
| `PowerBoardV1-Draft7-2026-12-23-bom-lcsc-stock.tsv` | BOM with LCSC stock on the day, plus the gap pad (off-board) |
| `PowerBoardV1-Layout3-2026-12-23-drc.rpt` | Layout3 DRC (rules V3) |
| `PowerBoardV1-Layout3-2026-12-23-checks.txt` | The S6 checks (134 rows) and the every-IC exemptions |
| `PowerBoardV1-Layout3-2026-12-23-s6-mutation.txt` | The broken copy: exit 3, 3 misses named |
| `PowerBoardV1-Layout3-2026-12-23-render-top.png`, `-render-bottom.png` | 3D renders |
| `PowerBoardV1-Layout3-2026-12-23-top-copper-fab.svg`, `-bottom-copper-mask.svg` | Top copper with the assembly drawing and fab notes; bottom copper with the mask openings |
| `PowerBoardV1-Draft8-2026-12-23-schematic.pdf` | All 7 pages (C215 on sheet 2) |
| `PowerBoardV1-Draft8-2026-12-23-erc.rpt` | ERC: 0 errors, 0 warnings |
| `PowerBoardV1-Draft8-2026-12-23.net` | Netlist |
| `PowerBoardV1-Draft8-2026-12-23-netcheck.txt` | `check_netlist.py`: 0 problems |
| `PowerBoardV1-Draft8-2026-12-23-pinmap-mutations.txt` | `test_pinmap_checks.py`: PASS |
| `PowerBoardV1-Draft8-2026-12-23-calcs.txt` | `design_calcs.py` (§12 leads with the checker's Layout3 table) |
| `PowerBoardV1-Draft8-2026-12-23-bom-lcsc-stock.tsv` | BOM with LCSC stock on the day, plus the gap pad (off-board, part to pick) |
| `PowerBoardV1-Layout3b-2026-12-23-drc.rpt` | Layout3b DRC (rules V3) |
| `PowerBoardV1-Layout3b-2026-12-23-checks.txt` | The S6 checks (135 rows) and the every-IC exemptions |
| `PowerBoardV1-Layout3b-2026-12-23-s6-mutation.txt` | The broken copy (exit 3, 3 misses named) and `--break=C215` (exit 3, named) |
| `PowerBoardV1-Layout3b-2026-12-23-render-top.png`, `-render-bottom.png` | 3D renders |
| `PowerBoardV1-Layout3b-2026-12-23-top-copper-fab.svg`, `-bottom-copper-mask.svg` | Top copper with the assembly drawing and fab notes; bottom copper with the mask openings |
| `PowerBoardV1-Draft6-2026-12-23-schematic.pdf` | All 7 pages |
| `PowerBoardV1-Draft6-2026-12-23-erc.rpt` | ERC: 0 errors, 0 warnings |
| `PowerBoardV1-Draft6-2026-12-23.net` | Netlist |
| `PowerBoardV1-Draft6-2026-12-23-netcheck.txt` | `check_netlist.py`: 0 problems (with G and H) |
| `PowerBoardV1-Draft6-2026-12-23-pinmap-mutations.txt` | `test_pinmap_checks.py`: PASS |
| `PowerBoardV1-Draft6-2026-12-23-calcs.txt` | `design_calcs.py`, sections 1–12 |
| `PowerBoardV1-Draft6-2026-12-23-bom-lcsc-stock.tsv` | BOM with LCSC stock on the day |
| `PowerBoardV1-Layout2-2026-12-23-drc.rpt` | Layout2 DRC (rules V3) |
| `PowerBoardV1-Layout2-2026-12-23-checks.txt` | The S6 distance checks (93 rows) |
| `PowerBoardV1-Layout2-2026-12-23-thermal.txt` | `thermal_cases.py` output (all cases) |
| `PowerBoardV1-Layout2-2026-12-23-render-top.png`, `-render-bottom.png` | 3D renders |
| `PowerBoardV1-Layout2-2026-12-23-top-copper-fab.svg`, `-bottom-copper-mask.svg` | Top copper with the assembly drawing and fab notes; bottom copper with the mask openings |
| `PowerBoardV1-Draft5-2026-12-23-schematic.pdf` | All 7 pages |
| `PowerBoardV1-Draft5-2026-12-23-erc.rpt` | ERC: 0 errors, 0 warnings |
| `PowerBoardV1-Draft5-2026-12-23.net` | Netlist |
| `PowerBoardV1-Draft5-2026-12-23-netcheck.txt` | `check_netlist.py`: 0 problems |
| `PowerBoardV1-Draft5-2026-12-23-calcs.txt` | `design_calcs.py`, with section 9 (layout) |
| `PowerBoardV1-Draft5-2026-12-23-bom-lcsc-stock.tsv` | BOM with LCSC stock on the day |
| `PowerBoardV1-Layout1-2026-12-23-drc.rpt` | Layout stage 1 DRC (rules V3) |
| `PowerBoardV1-Layout1-2026-12-23-render-top.png`, `-render-bottom.png` | 3D renders |
| `PowerBoardV1-Layout1-2026-12-23-top-copper-fab.svg`, `-bottom-copper-mask.svg` | Top copper with the assembly drawing and fab notes; bottom copper with the mask openings (bare heatsink pads) |
| `PowerBoardV1-Draft4-2026-12-23-schematic.pdf` | All 7 pages |
| `PowerBoardV1-Draft4-2026-12-23-erc.rpt` | ERC: 0 errors, 0 warnings |
| `PowerBoardV1-Draft4-2026-12-23.net` | Netlist |
| `PowerBoardV1-Draft4-2026-12-23-netcheck.txt` | `check_netlist.py`: 0 problems |
| `PowerBoardV1-Draft4-2026-12-23-calcs.txt` | `design_calcs.py` |
| `PowerBoardV1-Draft4-2026-12-23-bom-lcsc-stock.tsv` | BOM with LCSC stock on the day |

## The blocks

Reference designators are numbered by sheet: R4xx is on sheet 4, and so on. The `Role` field on each symbol is the name used here.

| # | Block | Sheet | What's drawn |
|---|---|---|---|
| 1 | Bus input | 1 | <ul><li>**Terminals (Draft5, LEAD CHANGE):** BUS+ (J101) an M6 bolt-through plated hole (6.4 mm, routed), BUS− (J102) M5 (5.3 mm).</li><li>**Ceramics:** 4 × 4.7 µF 100 V plus 100 nF.</li><li>**TVS:** SMDJ30A (D101).</li><li>**DNP footprint** for a lower clamp or brake-chopper tap (D102).</li></ul> |
| 2 | Bulk | 4, 5 | <ul><li>**Bulk:** 8 × 220 µF 50 V vibration-proof hybrid per wheel (EEHZS1H221V; LEAD CHANGE, vibration), on its own land (Panasonic's vibration-proof land, size G; G vs G16 TO CONFIRM).</li><li>**Ceramics:** 2 × 4.7 µF 100 V plus 100 nF at each half-bridge.</li></ul> |
| 3 | Driver | 4, 5 | <ul><li>**The part:** a DRV8701ERGER per wheel.</li><li>**VM:** 2.2 Ω from the bus, with 3 × 4.7 µF plus 100 nF.</li><li>**IDRIVE:** 68 kΩ to AVDD (150/300 mA, HS OCP on; Table 5 p20).</li><li>**Datasheet caps:** VCP 1 µF to VM, CPH–CPL 100 nF 100 V, AVDD and DVDD 1 µF each.</li><li>**Inputs:**<ul><li>EN = PWM_x and PH = DIR_x, each through 1 kΩ with a 10 kΩ pull-down.</li><li>nSLEEP = DRV_SLEEP_EN, shared: 1 kΩ plus 10 kΩ pull-down (sheet 3).</li></ul></li><li>**nFAULT:** both wire-ORed locally (10 kΩ pull-up), then an Ioff buffer (SN74LVC1G07) to NFAULT_N.</li><li>**SNSOUT (Draft6):** both drivers wire-ORed with their 10 kΩ pull-ups, stretched by a monostable to AT_LIMIT_N on port pin 22.</li></ul> |
| 4 | FETs | 4, 5 | <ul><li>**High side (ASSUMED H2b):** 2 × NTMFS5C628NL per high side on the dual land (CSD18540Q5B fallback), with a 2.2 Ω gate resistor per die (Draft6).</li><li>**Low side:** 2 × IPT007N06N, each with a DNP gate–source C.</li><li>The bridge is written out as text on each wheel sheet (nit 8).</li></ul> |
| 5 | Current sense | 4, 5 | <ul><li>**The shunt:** 1 mΩ in the low-side return.</li><li>**Kelvin taps:** net ties, then 0 Ω to SP and SN, with 1 nF across SP–SN.</li><li>**SO:** to ISENSE_x through 10 kΩ, and to the short comparator.</li><li>**VREF:** a 100 kΩ pull-down on the port side, then 10 kΩ / 1 µF at the driver.</li></ul> |
| 6 | Short comparator | 4, 5 | <ul><li>**The part:** a TLV7021 reading SO halved (4.7k/4.7k, 100 pF).</li><li>**Threshold:** SC_TH 1.03 V (sheet 2), which is SO = 2.05 V, about 100 A (TO SET).</li><li>**Output:** both wheels wire-ORed on SHORT_LOC (10k pull-up), then an SN74LVC1G07 to SHORT_N (D4).</li></ul> |
| 7 | Bus-current sense | 1 | <ul><li>**The shunt:** 3 × 1 mΩ in parallel **in BUS−** (0.333 mΩ), with Kelvin taps averaged through six 10 Ω resistors, each behind its own net tie at its pad (D4).</li><li>**The amplifier:** INA240A1 (20 V/V), reference VS/2. Its output goes through 10.0 kΩ 0.1 % to REGEN_I.</li><li>**REF_SENSE:** a matched 0.1 % divider, then 5.00 kΩ 0.1 %: a 10.00 kΩ source like REGEN_I's.</li><li>**The flag:** a TLV7021 with a 10 µs input RC, at about 146 A of regen (TO SET), then an SN74LVC1G07 to REGEN_N (D4).</li></ul> |
| 8 | Local logic rail | 2 | <ul><li>**The part:** a TPS7A4001 (100 V input), giving 3.28 V.</li><li>**The path:** bus → 100 Ω → 4.7 µF → LDO → 2 × 10 µF.</li><li>**What it feeds:** only this board.</li></ul> |
| 9 | Temperature | 2 | <ul><li>**The NTC:** NTCG163JF103FT1S, 10 kΩ to GND, on the drain copper of the hottest high-side pair (TH201), with **1.2 kΩ** from the rail (Draft6 re-bias) and 100 nF.</li><li>**Output:** 10 kΩ to TEMP.</li></ul> |
| 10 | Motor terminals | 4, 5 | <ul><li>**Per wheel:** M+ (SH1) and M− (SH2), M5 bolt-through plated holes (Draft5), with red and black colored marks.</li></ul> |
| 11 | Drive port | 3 | <ul><li>**The part:** Micro-Fit 3.0, 2×12.</li><li>**The pinout:** the Draft 7 table, with pin 24 = REF_SENSE; `check_netlist.py` reads it from the spec file.</li><li>**Special pins:** pin 22 = AT_LIMIT_N (Draft6; our copy, `DrivePortTable.md`), pin 23 tied to GND.</li></ul> |
| 12 | Mechanical | 6 | <ul><li>**Holes:** 8 M3: 4 corners and 4 heatsink clamps (Layout2).</li><li>**Test points:** 15 (REF_MID added).</li><li>**On the sheet:** the ground-star note.</li></ul> |

## Assumptions (marked "ASSUMED A<n>" on the sheets)

| Id | Assumed | If the Owner answers differently |
|---|---|---|
| **A1** (N1) | Split: main board plus two identical power boards, on locking cables | **One board:**<ul><li>these sheets drop into the main board;</li><li>the port, its series resistors, pull-downs and REF_SENSE go;</li><li>the loose-BUS− cable problem (B2) goes away;</li><li>both bus shunts and the INA240 stay.</li></ul> |
| **A2** (H2, now **H2b**, lead) | **2 × NTMFS5C628NL per high side on a dual land (CSD18540Q5B fallback)**, IPT007N06N low side. Pending the Owner | **All IPT007N06N:**<ul><li>about 3–4 W more per wheel;</li><li>charge-pump margin about ×1.2 at the 38 kHz chop rate;</li><li>the HS VDS-OCP trip moves to about 800–1,500 A;</li><li>same footprints.</li></ul>**TO-220:** a different board. |
| **A3** (H1) | Bought finned heatsink, 2.0 °C/W, with a **100 × 74 mm** contact area under the board (Layout2: HeatPath's 100×100×25 mm must be 100 × 74 or relieved under the terminal strip) | The outline and hole pattern follow the heatsink. It also sets the hot-day temperature for the shunt and capacitor derating. |
| **A5** (N2) — **DECIDED (Owner, 2026-12-23)** | **30–35 A continuous (35 A design point at 95 % duty, 40 °C air), 60 A peaks for up to ~2 s per wheel** | <ul><li>**Higher limit:** VREF now reaches ~2.15 V (main board gain 0.625), so the hardware allows a chop level of ~78 A worst-case, ~121 A best-case; above the 60 A cap, re-set the short trip (R207/R208) and the regen flag (R105/R106) first.</li><li>**Higher continuous current:** the bulk ripple margin is ×1.44 at 35 A (8 ZS give 25.2 A); 60 A peaks run 19 % over for 2 s (calcs §7). Above 35 A continuous it needs more hybrids, and the FETs (Thermal section) are already at their limit.</li></ul> |

## Builder changes from the spec (BUILDER CHANGE)

1. **The bus shunt is three 1 mΩ CSS2H-2512R-1L00F in parallel** (0.333 mΩ, in BUS−), not one 0.1–0.25 mΩ part.
   - **Why:** the L500F shows 0 in stock and the L300F isn't at LCSC.
   - **Draft2:** the Kelvin taps are averaged over all three (S3).
2. **SO is not wired to the VREF network.** That would make the limit follow the current. The checker agreed, and the spec line was corrected in Draft3.
3. **The short comparator reads SO halved (4.7k/4.7k)** against about 1.03 V, so its input stays inside the TLV7021's 3.3 V common-mode range (p7).
4. **nFAULT goes out through an SN74LVC1G07** (Ioff specified, p1 and p6). It adds a blind spot when the rail is dead; see "Dead local rail".
5. **The VREF pull-down sits on the port side,** so it doesn't divide the DAC's voltage.

**Other choices:**
- **The local rail is 3.3 V.**
- **The regen threshold:** about 146 A board total. Firmware confirmed the ~60 A decel limit is per wheel (120 A per board), so the flag sits about 20 % above it. The bench checks the margin.
- **The TVS** is JKSEMI's SMDJ30A (MDD's is out of stock); Jingdao's C438162 (2,885) is a second source.

## Protection layers: what each catches and misses

All figures are from `design_calcs.py` §2–§4 and §8.

| Layer | Trips at (this board) | Speed | Catches | Misses |
|---|---|---|---|---|
| Driver current chopper (VREF) | VREF 1.25 V = 60 A typ, 45–69 A worst | Each cycle: 2 µs blank, 25 µs off (p8) | Overloads and stalls; terminal-to-terminal shorts with some wiring inductance | <ul><li>Current that doesn't flow through the low-side shunt: braking and recirculation, and a lead to BUS−.</li><li>A bolted short with about 1 µH of wiring ratchets toward 400–500 A (datasheet-check note §1.9).</li><li>**VREF = 0 V is not off:** about 7 % drive remains (S8).</li></ul> |
| Short comparator (SHORT_N) | SO 2.05 V = 100 A typ, 77–120 A worst. At firmware's calibrated 60 A cap (VREF ≤ 1.57 V) the trip is ≥ 1.24 × the chop level: at least 77 A against 60 A. **Uncapped**, the main board's VREF (gain 0.625, up to ~2.15 V) puts the chop level at ~78 A worst-case, ~121 A best-case, which can sit above the trip: SHORT_N would fire in normal chopping, so the firmware cap is required (calcs §2–3) | About 0.5 µs to SHORT_N; then the main board's latch drops DRV_SLEEP_EN, and **sleep takes up to 100 µs** (tSLEEP, p7) | Motor terminals shorted together; a motor lead to BUS+; shoot-through. Drive phase only | **A motor lead to BUS−, or to a frame bonded to it:** that current bypasses both the wheel shunt and the bus shunt |
| Driver VDS OCP, high side | 0.8–1.0 V (p8) across **two paralleled NTMFS5C628NL**, 1.0–1.9 mΩ = **about 414–1,000 A** (Draft6; Draft5's single CSD: 240–560 A; the CSD-pair fallback: 485–1,111 A) | After tOCP 4.5 µs. The bridge goes off, nFAULT pulls low (so the main board latches), and it retries every 3 ms (p8, p21) | **A motor lead shorted to BUS−**, eventually; any high-side overcurrent above about 414 A | Anything below about 414 A. **Paired high sides halve its sensitivity (checker S2)** |
| **Motor lead shorted to BUS− (or a frame bonded to it), Draft6 row (checker S2)** | Only the high-side VDS monitor: **about 414–1,000 A** with paired dies (calcs §8) | 4.5 µs, then 3 ms retries | A bolted short, eventually | **Everything below ~414 A:** that current leaves through a high side and returns to the pack's BUS− outside the board, so it crosses neither the wheel shunt nor the bus shunt. The pack fuse / breaker is the real backstop. Catching it lower needs a high-side shunt or a VDS threshold the DRV8701 doesn't offer (fixed 0.8–1.0 V), so not in V1 |
| **Bus drive overcurrent U204 (Draft6, checker S2; kept, Layout3)** | ~202 A drive on the bus shunt (OC_TH 2.985 V; calcs §11). **OC_TH is only ~0.1 V under the INA240's top swing** (VS − 0.2 V = 3.1 V, 216 A; SBOS662C p5): little headroom for a low 3V3_PB or offset. TO SET on the bench | 10 µs RC + 260 ns, then SHORT_LOC → SHORT_N → the main board's latch | Overcurrent returning through the board's GND and BUS− that misses both wheel shunts (e.g. a phase shorted to board GND or the heatsink if it's bonded to GND), and both wheels together far above their limits | **The S2 case above** (it never crosses the bus shunt); anything under ~202 A. Added because it's 4 parts; the lead can drop it |
| **AT_LIMIT_N (Draft6, lead + Firmware)** | Either driver's chopper active (SNSOUT) | Immediate; held ≥ 30 ms worst case, 47 ms nominal, after the last chop | Firmware's "at limit" view, since ISENSE reads low during slow-decay chopping | Which wheel; a dead 3V3_PB (reads "not at limit"; the dead-rail check covers it). Not a protection layer: information for Firmware |
| Driver VDS OCP, low side | 0.8–1.0 V across an IPT at 0.66–1.0 mΩ = about 800–1,500 A | 4.5 µs | Bolted faults only | Practically everything else |
| Driver SP OCP | 0.8–1.0 V on 1 mΩ = 800–1,000 A (p8) | — | Nothing useful | Everything |
| Regen flag (REGEN_N) | 146 A board total (TO SET) | 10 µs RC + 260 ns | Pump-up while rolling downhill; firmware brakes | One wheel regenerating while the other drives (the total masks it) |
| Bus-current sense (REGEN_I − REF_SENSE) | — | Main board's 200 Hz RC | Total board current from the bus | <ul><li>Current that doesn't return through BUS−: a loose BUS− (next row).</li><li>A motor lead to the frame, if the frame isn't BUS−.</li></ul> |
| Firmware loose-BUS− cross-check (to agree with Firmware) | See "A loose BUS− lead" | About 100 ms | A lifted or loose BUS− | Small partial loosening below its threshold. It relies on firmware |
| Firmware dead-rail check (to agree with Firmware) | TEMP, REGEN_I or REF_SENSE under about 0.1 V | ADC rate | A dead LDO, an open R201, a loose BUS+ | — |
| TVS D101 SMDJ30A | 33.3–36.8 V starts; 48.4 V max at 62 A | Instant | Short transients | <ul><li>Sustained pump-up: 8 W steady at most (JKSEMI p1).</li><li>It keeps VM below 47 V only up to about 55 A of clamp current (estimate).</li></ul> |
| Pack fuse / breaker (system) | Per the main spec | Slow | Sustained overcurrent on the pack lead | The loose-BUS− case: total current looks normal |

**For the lead:** the H-bridge report's §4 table says a motor lead shorted to the negative is caught only by the fuse. With paired high sides that's nearly true: the high-side VDS monitor catches it only at about 414 A and up (240 A with Draft5's single CSD). That report is outside this folder, so I haven't edited it.

## A loose BUS− lead (checker B2)

**What happens:**
- Board GND reaches the pack two ways: through the bus shunt and BUS−, and through the drive cable's **7 GND pins** (2, 4, 8, 11, 14, 17, 21) to the main board's own pack lead.
- If BUS− loosens or lifts, all of this board's motor current comes back through the signal cable: up to 35 A per wheel continuous, 60 A per wheel peaks (A5 DECIDED; earlier drafts said 40 A and 160 A).
  - That's about 11 A per pin at 80 A, against the header's 8.5 A per position (LCSC's listing, as quoted in the checker's review; less with all 24 loaded). The cable, the header and the main board's ground copper overheat.
  - The ground shift between the boards rises to tenths of a volt: about 0.29 V at 80 A.
- With BUS− intact, about 10 % of the bus current still shares the cable (estimate from guessed lead resistances): about 29 mV at 80 A.
- **The cable figure (N4, settled):** 7 ground-return contacts plus wire at about 25 mΩ each, so about **3.6 mΩ (estimate)**. Draft1's 6.6 mΩ for 8 contacts is withdrawn. Pin 23 is on GND here too, but the main board's end is a pull-up input, so it carries no ground current. Bench step 5 replaces the estimate with a measurement.

**What the signals show (Draft2, with REF_SENSE):**

| Signal | Normal | BUS− lifted |
|---|---|---|
| REGEN_I − REF_SENSE (bus current; ground shift cancelled) | Matches the wheels' drive current | **About 0 A**: the bus shunt carries nothing |
| REF_SENSE against the main board's ground | 1.64 V ± tens of mV | **1.64 V + hundreds of mV** |
| ISENSE_x | Motor current × duty | Reads high by the ground shift; firmware can correct it with (REF_SENSE − 1.64 V) |
| Flags | Quiet | Still quiet |
| Pack fuse | — | Sees normal current |

**The fix has three parts. The lead is taking the firmware part to Firmware.**

1. **Firmware cross-check, latched as a fault.**
   - When the averaged ISENSE_L + ISENSE_R shows drive current but REGEN_I − REF_SENSE sits near 0 A for more than about 100 ms, drop DRV_SLEEP_EN and open the contactor.
   - Also trip on REF_SENSE, but **not against a fixed threshold**: its nominal 1.642 V is only known to ±2 % (±33 mV, the rail), and a 0.1–0.15 V threshold only works above about 40 A. Instead (checker's suggestion, for Firmware):
     - store REF_SENSE at idle (PWM 0, no current) at each power-up, and trip on the change from that; or, better,
     - trip on the shift per amp of wheel current. Normal is about 10 % of the lifted figure, so a ratio threshold works at any load.
   - **Why the comparison works:** averaged ISENSE is motor current × duty, which is the bus current each wheel draws. So with BUS− intact the two should roughly agree.
2. **Mechanical rules:**
   - bus lugs with locking hardware (wedge-lock or serrated washers, or a nut with a locking insert) on the bolt-through terminals (Draft5);
   - a torque stripe;
   - a "BUS− tight and marked" line in the bring-up checklist.
3. **Bench test** (bring-up step 5, current-limited supply): lift BUS−.
   - **Record:** REGEN_I, REF_SENSE and the ground offset (main-board GND to power-board GND).
   - **Confirm:** the cross-check trips.

## REF_SENSE: what it needs to work (checker re-check, Draft4)

REF_SENSE cancels the ground shift between the boards at DC and low frequency. That rests on four things, and the last three are on the main board and in firmware:

1. **R114 and R115 are taken at U101's pins:** R114 from 3V3_PB at pin 5, and R115 to GND at pin 4 (layout rule 7). Then REF_SENSE copies the INA240's own VS/2 (0.1 % max, SBOS662C p5), and the rail's ±2 % cancels too.
2. **The main board reads REGEN_I and REF_SENSE single-ended, a fraction of a millisecond apart, and firmware subtracts** (lead, 2026-12-23).
   - Not as a differential pair: the main board's ADS7828 needs its −IN within ±0.2 V of ground, and REF_SENSE sits near mid-rail.
   - Back-to-back reads still cancel the ground shift, because both lines sit behind the same 203 Hz filter and the shift barely moves in that time.
   - Use matched RC parts on both lines. Both sources are now 10.00 kΩ (0.1 %), so the main board's dividers scale both alike (calcs §4).
   - This needs about 3 more ADC channels across the two boards, which means the second ADC (checker N2, for the main-board builder).
3. **The zero calibration at PWM 0 is essential, not optional.** The main board's ADC leakage (±1 µA per pin through 10 kΩ, so up to ±10 mV per line, ±3 A between two lines that don't track) is far bigger than this board's ±4 mV (±0.6 A). It's static, so a zero at PWM 0 removes it.
4. **A lifted BUS− is judged against the stored idle REF_SENSE or the shift per amp,** not a fixed threshold (previous section).

## Dead local rail (checker S2)

**What goes wrong:**
- **The cause:** a failed LDO, an open R201 or a loose BUS+ (on the main board's side) leaves VM alive but 3V3_PB dead.
- **What still runs:** the drivers keep driving on PWM and DRV_SLEEP_EN.
- **What goes quiet:** the comparators (U102, U402, U502) and the three buffers (U103, U202, U203) are unpowered, so the buffers' outputs go high-Z (Ioff specified). The main board's pull-ups then make **NFAULT_N, SHORT_N and REGEN_N read healthy**. The buffers are what put these three in this set.
- **What protection is left:** short protection on that board is down to the driver's VDS OCP.

**The signature is on the port:**
- TEMP falls to 0 V (it reads as very hot);
- REGEN_I falls to about 0 V (about −246 A, off the scale);
- REF_SENSE falls to 0 V.

**Firmware requirement (with Firmware):** TEMP, REGEN_I or REF_SENSE under about 0.1 V on a board means a fault: drop DRV_SLEEP_EN.

**Bench test:** lift R201 with the bus up and confirm the check trips.

## Back-feed and the main board's inputs (checker S7)

**The resistors:**
- TEMP (R205), REGEN_I (R104) and ISENSE (R410/R510) now leave through 10 kΩ.
- REF_SENSE leaves through 5.00 kΩ after a 5.00 kΩ divider (10.00 kΩ, D4: matched to REGEN_I).

**What a parked main board sees** (power board powered, main board not):
- **TEMP, REGEN_I and REF_SENSE** (about 1.6 V) push ≤ 0.17 mA each into its unpowered ADS7828 inputs, down from about 1 mA.
- **An ISENSE fault level of 4.8 V** pushes ≤ 0.48 mA, down from 4.8 mA.

**The ADC side:**
- **Source impedance:** fine as long as the main board's 200 Hz RC has its capacitor at the ADC. The ADS7828 samples onto 25 pF (SBAS181C p3); against 82 nF that's 0.03 % kickback.
- **Leakage:** ±1 µA (p3) through 10 kΩ is up to 10 mV, or 0.5 A on ISENSE. It's mostly common to REGEN_I and REF_SENSE.
- **ISENSE filter:**
  - The 10 kΩ here can be the R of the main board's 200 Hz RC: 82 nF there gives about 194 Hz.
  - If the main board keeps its own R, the corner just drops.
  - Agree this with the main-board builder; it doesn't hurt the filter either way.
- **TEMP:** its source is 11–20 kΩ, depending on the NTC.

## Open items

1. **TO DECIDE: keeping the bus under the DRV8701's 47 V.**
   - **The fitted SMDJ30A:** 48.4 V max at 62 A. That's under the hybrids' 50 V (surge 62.5 V, ZS p1) and the FETs' 60 V, but **over 47 V at full pulse current**. By a straight-line estimate it stays under 47 V up to about 55 A of clamp current.
   - **SMDJ28A** (45.4 V at 66.1 A) has a 28 V standoff, below 29.4 V, so it isn't fitted.
   - **What a TVS can't do:** take sustained pump-up (8 W steady).
   - **The real answer:** a brake chopper, an active clamp or firmware braking on REGEN_N. D102 is a DNP footprint for that.
   - **Bench:** step 5 stops at 40 V until this is decided. Also measure D101's leakage at 29.4 V (spec: 2 µA at 30 V).
2. **The loose-BUS− cross-check and dead-rail check** need Firmware's agreement (sections above). The lead has these.
3. **Closed (Draft5): REDCUBE terminals.** The lead replaced them with bolt-through plated holes (LEAD CHANGE, JLCPCB fit), so Würth's drawings, the M6 part number and JLCPCB fitting no longer matter. Still open: torque values for the M5/M6 hardware into 2 oz pads (mechanical check, stage 2).
4. **Footprints TO VERIFY:**
   - **The DRV8701's RGE exposed pad:** our datasheet copy has only TI's generic RGE view (p39).
   - **Draft6: the dual SON 5×6 land** is drawn from onsemi's 488AA recommended footprint (p6) and TI's Q5B land (SLPS488B p9), as their union; the pin maps of both match (pin-map audit). TO CONFIRM with an assembler's DFM check: the union pads are larger than either maker's own.
   - **The vibration-proof hybrid land (Draft4; renamed in Draft5):** `PowerBoardV1:CP_HybridG16_VibrationProof`.
   - **Draft5:** the Micro-Fit's 1.6 mm pads against Molex's 43045 drawing; TI's DGN land (from SBVS162B p22) is TI's own.
     - **Drawn from Panasonic's land sheet** (`Datasheets/Panasonic-Hybrid-LandPattern.pdf`, from industrial.panasonic.cn, `Hybrid_landP_e.pdf` p1), vibration-proof, size G: a 3.9, b 4.4, c 4.7, d 1.3, e 1.2, f 1.9, g 1.1, h 2.5 mm. Each terminal is one cross-shaped land (strip at ±4.15 mm, bar at ±3.8 mm), both parts pad 1 or pad 2.
     - **TO CONFIRM with Panasonic:**
       - that size code G's land applies to the ZS G16 (same base, terminals and pitch per ZS p1; the land sheet doesn't name G12/G16);
       - the supportive-terminal position: my reading of the ZS drawing (estimate) puts them about 3.45–4.8 mm from centre, against the bar's 3.15–4.45 mm.
       - The document that settles both is Panasonic's mounting specification for the ZS vibration-proof G16 (the ZS sheet says "please refer to the page of the mounting specification"; not found online).
     - The pads sit inside the courtyard copied from CP_Elec_10x14.3 (base 10.3 mm). Confirm 16.8 mm of height clearance.
5. **The main-board builder must match:**
   - Molex numbering (row 1 = 1–12, 13 opposite 1);
   - **pin 24 = REF_SENSE**;
   - the analog RC (section above);
   - **about 3 more ADC channels** for REGEN_I rear and two REF_SENSE lines, read single-ended back to back (checker N2);
   - **the ISENSE RC with this board's 10k** (checker N3): agree it in writing, alongside pin 24 and the precharge.
6. **Inputs while unpowered: CLOSED (Draft3).** Per the lead, the main board's Draft7 ANDs DIR, DRV_SLEEP_EN and PWM with BUS_GOOD, and clamps VREF while the bus is low. So no port input sits high into an unpowered power board. Pointer: the main board's Draft7, on the main-board builder's branch.
7. **The VM ramp** is under 2 V/µs on a hard step even at −50 % DC bias (calcs §7). TDK's DC-bias curve for C3225X7S2A475K wasn't fetched. Scope VM at bench step 5.
   - **The cost (checker N1):** VM now tracks the bus with τ ≈ 31 µs, so SHx ≤ VM + 1.2 V (p5) needs the bus to rise slower than about 38 V/ms while a high side is on. Losing the battery during 140 A of regen into 3.52 mF is about 40 V/ms. That's rare (the contactor's regen diode and brake-on-trip stop it). Scope VM against VBUS during the regen test; if it fails, 1.5 Ω fails the ramp limit at −50 % bias, so the trade-off is real either way.
8. **Estimates:**
   - the high side's hot RDS(on) factor (NTMFS5C628NL ×1.61 at 125 °C, read from its curve, calcs §1; the CSD18540Q5B fallback ×1.5);
   - the dead-time model;
   - **IDRIVE has no min or max** in the datasheet (p7–8), so all gate-timing margin rests on typical 150/300 mA;
   - the IPT's 0.66 mΩ is typical (Infineon p4).
9. **The addendum comparison (corrected, S6; Draft5 figures with the single CSD18540Q5B, kept for the record).** With the paired NTMFS5C628NL (Draft6), calcs §1 gives 6.1–6.6 W per wheel and 13.6–15.1 W per board at 35 A.
   - **What the addendum says:** its 7.3–7.6 W per wheel already includes 0.4 W for a 0.5 mΩ shunt (datasheet-check note §6). Appendix D's "the 1 mΩ shunt adds about 0.4 W" is the increment. So the addendum's figure at 1 mΩ is **7.7–8.0 W**.
   - **Ours:** 7.4–7.7 W, about 0.3 W lower.
   - **The gap:** the CSD's real switching charge, Qgs − Qg(th) = 2.5 nC (SLPS488B p3), against the note's assumed 5 nC. Re-running with 5 nC gives 7.7–8.0 W, matching (calcs §1).
   - **No addendum figure is wrong.** A wording fix only: appendix D could say "raises the shunt to 0.8 W".
   - **Per board** at 40 A: 16.4–17.5 W, including drivers and the bus shunt (0.5 W at a 40 A bus, 2.1 W at 80 A).
10. **Thresholds TO SET on the bench:**
    - the short trip (R207/R208) and its filter (C409/C509);
    - the regen flag (R105/R106);
    - REGEN_I − REF_SENSE zero, calibrated at PWM 0;
    - the VREF/DAC trim.
11. **Datasheets not obtained:**
    - Würth REDCUBE (access denied; moot since Draft5);
    - TDK's NTC (B value from DigiKey, TO VERIFY);
    - TDK's DC-bias curve for the 4.7 µF.
12. **Closed (Draft6): SNSOUT** is now AT_LIMIT_N on port pin 22. **The main spec's pin-22 row still says NC (main board builder).**
13. **Vibration-proof capacitors: DECIDED (LEAD CHANGE, Draft3).**
    - The fit is 8 × EEHZS1H221V per wheel (1,250 in stock; 160 for 10 boards).
    - The spec's own EEH-ZU1H221V shows 0 at LCSC (C7182696).
    - What's left is the land (item 4) and the main board's precharge for 7.04 mF (item 14).
14. **The main board's precharge** was sized for 5.3 mF; the two power boards now hold 7.04 mF nominal. **Main-board builder to re-check** the precharge time and resistor energy (calcs §7).
15. **For a V2 port table:** PWM_L (1) faces ISENSE_R (13), and PWM_R (3) faces TEMP (15). That's fine with the 200 Hz filters; note it for V2.
16. **Thermal margin at A5 (Draft6; Layout3 fix verified in the model, Draft8):** on Layout2, 35 A continuous at 95 % held 125 °C only with a 2.0 °C/W heatsink, and 60 A × 2 s from that hot state reached 155–171 °C (target 150 °C, FET limit 175 °C). Layout3 added the checker's via changes, more bare copper and the 0.5 mm, 5 W/m·K gap pad. **The checker's Layout3 runs verify the fix in the model:** 35 A steady 96–107 °C; the peak 127–135 °C on 2.0 °C/W and 136–144 °C on 2.5 °C/W; worst case 143.6 °C, 6.4 K under 150 °C. **Still to come: the bench heat run** ("Bench"). Firmware's peak gate is in "Notes for Firmware". Still open: a verified heatsink (H1) and the gap pad's part number (to pick before ordering).
17. **Micro-Fit drawing:** Molex's 43045 drawing wasn't obtained (molex.com reset the connection, 2026-12-23); the numbering is KiCad's stock footprint's. TO CONFIRM.

**Closed: shunt derating.** Bourns' curve (p3, read by eye): 100 % at a 70 °C terminal, falling linearly to 0 at about 170 °C.

| Terminal | Allowed | Against |
|---|---|---|
| 100 °C | About 3.5 W | 3.6 W at 60 A, full duty: marginal, and seconds only |
| 140 °C | — | 40 A (1.6 W) still has margin |

The short-time overload test is 5 × rated power for 5 s (p1).

## Notes for Firmware (via the lead)

- **ISENSE:**
  - Averaged on the main board, it's motor current × duty (drive phase only, p16), not motor current.
  - At PWM 0 it reads VOFF: use that to trim.
  - REF_SENSE − 1.64 V gives the ground shift to subtract.
- **VREF = 0 V is not an off switch.** The 2 µs blanking still drives about 7 % of each cycle with EN high. PWM 0 and DRV_SLEEP_EN low are what hold the motors.
- **REGEN_I:** read it as REGEN_I − REF_SENSE (0 A = 0 V; 6.67 mV/A; regen negative).
- **The two checks above:** the loose-BUS− cross-check (stored idle REF_SENSE or shift per amp, not a fixed threshold) and the dead-rail check.
- **REGEN_I and REF_SENSE:** read them single-ended, back to back (a fraction of a millisecond apart), subtract, and zero at PWM 0 every time (section "REF_SENSE: what it needs to work").
- **Draft6: AT_LIMIT_N (pin 22, open-drain, active low):** low while either wheel's driver is chopping at its current limit, and for ~47 ms (≥ 30 ms worst case, 47 ms nominal; 2026-12-25, was ≥ ~35 ms in Draft7) after the last chop.
  - While it's low, ISENSE under-reads: the recirculating current bypasses the wheel shunt.
  - It doesn't say which wheel.
  - Needs a pull-up on the main board, like NFAULT_N.
- **Draft6: TEMP (NTC with a 1.2 k pull-up), port volts after the 10 k series R, at the main board's 1M/1M divider** (calcs §10):

  | °C | 20 | 40 | 60 | 80 | 100 | 120 | 150 |
  |---|---|---|---|---|---|---|---|
  | Port V | 2.97 | 2.70 | 2.33 | 1.90 | 1.47 | 1.11 | 0.71 |

  - 60–120 °C spans 2.33–1.11 V, about 21 mV/K at 80–90 °C.
  - **Faults:** an open NTC reads 3V3_PB (ratio ≥ 0.98); a shorted NTC or a dead rail reads 0 V (< 0.05). The valid window for 0–150 °C is a ratio of 0.22–0.96.
  - Read it ratiometric against REF_SENSE × 2 (= 3V3_PB). Below about −10 °C a cold board looks like an open NTC: treat "above 0.98" as "open or very cold", never as cool enough to run hot.
  - The B value (3435) is TO VERIFY against TDK's datasheet.
- **The heat limits (A5 DECIDED; the checker's Layout3 runs, "Thermal" section; Draft8):**
  - **Junction − TEMP offset at 35 A, 95 % duty (2.0 °C/W):** **19 K** in the hs1 direction, **24–26 K** in hs2 (26 K with 55/45 sharing). A right-wheel-only load: about 24–25 K, about 27 K at 55/45 (checker's estimate). The NTC is on the left wheel only.
  - **Steady state at 35 A, 95 %:** hottest junction **96–107 °C** (2.0–2.5 °C/W), under Firmware's 125 °C.
  - **Peaks:** 60 A for 2 s from that steady state reaches **127–135 °C on 2.0 °C/W and 136–144 °C on 2.5 °C/W** (worst case 143.6 °C, 55/45 sharing; target 150 °C, FET max 175 °C).
  - **The peak gate, as agreed with Firmware:**
    - **junction estimate = TEMP + 30 K × max(I/35, 0.46 (I/35)² (D/0.95) + 0.49 (I/35) + 0.05)**, with I the wheel current in A and D the duty;
    - a peak is allowed only while the estimate is **at most about 105 °C**, and after **at least about 10 s at ≤ 35 A** since the last peak;
    - the offset term **rises instantly** with the current and **falls with τ = 1.6 s**;
    - **there is no in-peak ceiling**: the gate decides whether a peak may start; it sets no temperature limit during one.
    - The 30 K covers both directions, 55/45 sharing and a right-wheel-only load, with about 3 K to spare. Margin: 105 + 36.6 = 141.6 °C, 8 K under 150 °C.
    - On a 2.5 °C/W heatsink the 35 A steady state (104–107 °C) sits right at the gate, so a peak straight from full continuous load may be refused there. That errs safe.
    - Layout2's "no 60 A peak above TEMP ~75 °C" is withdrawn: it fails in the hs2 direction at 35 A (checker S2).
  - **Time constants:**
    - The offset decays after a peak as 12 K × e^(−t/0.28 s) + 19 K × e^(−t/1.44 s) (checker, Layout2-geometry run), so τ = 1.6 s errs safe. During a 60 A, 2 s peak the offset grows by about 31–37 K, which TEMP doesn't see.
    - Heatsink ≈ 9 min (EST).
    - Bus necks ≈ seconds (EST).

## DRV8701E supply

- **In stock:** DRV8701ERGER, C90964, 8,985 (2026-12-23).
- **Stocked equivalent:** DRV8701PRGER (C114178, 7,842). Same pinout; pins 14/15 become IN2/IN1.
  - **What changes:** keeping the PWM/DIR port needs IN1 = NAND(PWM, ¬DIR) and IN2 = NAND(PWM, DIR): a 74LVC2G00 plus an inverter. The checker confirmed this against Table 2 (p14).
  - **What doesn't:** with PWM low, (1, 1) still brakes.

## BOM per board

Stock is quoted from `Exports/PowerBoardV1-Draft8-2026-12-23-bom-lcsc-stock.tsv` (read 2026-12-23 from LCSC's product API by `Scripts/bom_stock.py`): nothing fitted is out of stock. The tightest are J301's Micro-Fit (261 for 10 boards) and the 4.7 µF 1210 (998 for 190). Five robots take 10 boards. Quantities are per board.

| Part | LCSC | Stock | Qty | Note |
|---|---|---|---|---|
| DRV8701ERGER | C90964 | 8,945 | 2 | Alternative: DRV8701PRGER C114178 (7,842) |
| **NTMFS5C628NL (high side, ASSUMED H2b)** | C145537 | 5,836 | 8 | 2 per high side on the dual land (Q401/Q405, Q403/Q406, Q501/Q505, Q503/Q506), each with its own 2.2 Ω gate resistor. Fallback on the same land: 1 × CSD18540Q5B per high side (C86513; not in the TSV, stock not re-read this round) |
| IPT007N06N (low side, ASSUMED A2) | C122552 | 2,016 | 4 | Q402, Q404, Q502, Q504; each with a DNP gate–source C |
| CSS2H-2512R-1L00F, 1 mΩ 5 W | C4175647 | 2,007 | 5 | 2 wheel shunts plus 3 bus shunts |
| INA240A1PWR | C93965 | 1,382 | 1 | — |
| TLV7021DBVR | C2860939 | 16,904 | 4 | U102 (regen), U204 (bus overcurrent), U402/U502 (short comparators) |
| TPS7A4001DGNR | C55006 | 3,852 | 1 | — |
| SN74LVC1G07DBVR | C7829 | 38,250 | 3 | NFAULT_N, SHORT_N, REGEN_N |
| SN74LVC1G123DCUR | C352969 | 2,749 | 1 | U205, the AT_LIMIT_N monostable (Draft6) |
| SN74LVC1G06DBVR | C840103 | 4,545 | 1 | U206, drives AT_LIMIT_N (Draft6) |
| **SMDJ30A (JKSEMI)** | C5267378 | 5,050 | 1 | Second source: Jingdao C438162 (2,885). MDD C2994123: **0** |
| **EEHZS1H221V, 220 µF 50 V hybrid, vibration-proof** (LEAD CHANGE) | C454279 | 1,250 | 16 | 160 for 10 boards. Noted alternative: EEH-ZU1H221P C6843593 (185; standard). ZU …221V: **0** (C7182696) |
| 4.7 µF 100 V X7S 1210 | C694475 | 998 | 19 | 190 for 10 boards. Alternative: C329955 (403) |
| 100 nF 100 V 0603 | C15725 | 343,750 | 24 | Plus C110 DNP |
| 1 µF 50 V 0603 | C15849 | 318,000 | 8 | — |
| 10 µF 25 V 0805 | C15850 | 1,799,820 | 2 | — |
| 470 nF 25 V 0603 | C1623 | 97,350 | 1 | C212, the monostable's Cext |
| 10 nF / 1 nF X7R, 100 pF C0G, 0603 | C1589 / C1588 / C14858 | 703,900 / 48,800 / 1,790,000 | 2 / 2 / 2 | Plus C215 (1 nF) DNP |
| NTCG163JF103FT1S | C406719 | 40,885 | 1 | — |
| Micro-Fit 3.0 2×12, 43045-2412 | C503479 | 261 | 1 | Right-angle 43045-2400: C277384 |
| **10k 0.1 % 25 ppm thin film** (REF_SENSE divider and R104) | C95204 | 336,040 | 3 | — |
| **5k 0.1 % 50 ppm thin film** (R116, D4) | C862232 | 158,980 | 1 | Yageo RT0603BRE075KL |
| **2.2 Ω 1206** (VM) | C137327 | 53,520 | 2 | Yageo RC1206FR-072R2L (Draft6; C17947 was out of stock) |
| **2.2 Ω 0603** (one per high-side die, Draft6) | C112307 | 468,400 | 8 | — |
| **10 Ω 0603 1 %** (Kelvin averaging) | C22859 | 166,500 | 6 | — |
| Other 0603 resistors (0 Ω, 100 Ω, 1k, 1.2k, 4.7k, 10k, 22k, 39k, 68k, 100k, 180k) | C21189, C22775, C21190, C22765, C23162, C25804, C31850, C23153, C23231, C25803, C22827 | all ≥ 23,100 | 44 | — |
| **Bolt-through terminals (Draft5, LEAD CHANGE):** plated holes, M6 ×1 (6.4 mm, routed) and M5 ×5 (5.3 mm) | n/a (PCB feature) | — | 6 | Bought separately, not at LCSC: M6 ×1 and M5 ×5 bolts, ring lugs, Nord-Lock or serrated washers and nuts |
| M3 holes | n/a | — | 8 | 4 corners, 4 heatsink clamps (ASSUMED H1) |
| Net ties | copper | — | 10 | NT101–NT106 (D4), NT401/402, NT501/502 |
| Test points | copper | — | 15 | TP601–TP615 |
| **Gap pad (off-board, Layout3)** | not LCSC | — | 1 | 0.5 mm, ≥ 5 W/m·K, insulating, 100 × 74 mm. **Part number still to pick, before ordering** |
| **DNP** | — | — | 0 | 15 parts: 4 × gate–source C, 4 × snubber R and 4 × C (bench), 1 × lower clamp (D102), C110 (D4), C215 (Draft8) |

**Out of stock today, none of them fitted:**
- MDD SMDJ30A (C2994123);
- EEH-ZU1H221V (C7182696);
- Littelfuse SMDJ33A (C224074);
- CSS2H-2512R-L500F (C2073667).

## Layout rules

1. **Start point:** TI's TIDA-00620 layout notes (design guide TIDUAW3 §9.5 and §4, p9, p14, p53). It's a reference, not proof.
2. **Stack-up:**
   - 4 layers with 2 oz outer copper.
   - Wide pours for VBUS, GND and SHx, repeated on inner layers with many vias.
3. **Power loops:**
   - Half-bridge ceramics right at the high-side drain and the low-side source.
   - Hybrids as close to the bridges as they fit (TIDA-00620 p9, p14).
4. **Gate loops:**
   - GHx with SHx as a pair through each die's 2.2 Ω gate resistor (Draft6; Draft5 had a 0 Ω).
   - GLx with LSS as a pair.
   - A short low-side source loop: SHx may swing to only −2 V for 10 µs (p5).
5. **Wheel Kelvin sensing:** SP and SN leave each shunt's pads through the net ties, then the 0 Ω (R416/R417, R516/R517). Run them as a pair to the driver, with the 1 nF at the driver pins.
6. **Bus-shunt Kelvin averaging (D2):**
   - Each 10 Ω (R107–R112) sits **at its own shunt pad**, behind its own net tie (NT101–NT106, D4): R107–R109 on the board-side (GND) pads, R110–R112 on the terminal-side (BUS−) pads. Put each tie on its pad.
   - Join them into BSNS_P and BSNS_N, and run those as a pair to the INA240.
   - Keep the three shunts symmetric.
7. **REF_SENSE divider:** take R114 from 3V3_PB **at U101 pin 5**, and R115 to GND **at U101 pin 4**, so it copies the INA240's own reference.
8. **Ground star (nit 9):** join the port's GND pins, the logic ground and the driver GND to power GND **at one point, beside the bus shunt's board-side pads**. Keep motor return current out of the port and logic area.
9. **The driver:**
   - PowerPAD to the GND plane with vias.
   - VM 2.2 Ω and its three caps, VCP, CPH–CPL, AVDD, DVDD and the IDRIVE resistor all at their pins.
   - Keep it out of the FETs' hot copper.
10. **Analog:**
    - Keep SO, VREF_F, SC_IN, RG_IN, REF_MID and the thresholds away from SHx and the gates.
    - The VREF 1 µF and the comparators go by their driver.
11. **Bus input:** the TVS and the four 4.7 µF at the terminals.
12. **Thermal:**
    - FETs on top with thermal vias.
    - The heatsink underneath on an insulating gap pad, 0.5 mm, ≥ 5 W/m·K (Layout3 spec; Layout1–2 assumed 1 mm, 3 W/m·K). After assembly, meter from the heatsink to the bus and to each motor terminal.
    - The NTC goes on the drain copper of the hottest high-side pair (Layout2: TH201 beside Q401/Q405).
13. **Mechanical:**
    - About 100 × 100 mm.
    - **Draft3:** the 16 vibration-proof hybrids (about 12 × 12 mm each with spacing, 16.8 mm tall) take about 23 % of the board, all on top.
      - Check the fit early.
      - If they don't fit, grow the board or place some beyond the heatsink's footprint.
      - The supportive-terminal pads are drawn (Panasonic size G); confirm G vs G16 with Panasonic before fab (open item 4).
      - Keep the 8 symmetric about the half-bridges, or check capacitor temperature in the heat run: the nearest ones carry more ripple (checker).
    - 4 corner M3 holes + 4 heatsink clamp holes inside the 100 × 74 mm heatsink (Layout2), with no copper within 3 mm.
14. **Terminals:**
    - **BUS+ is M6 and BUS− is M5**, so they can't be swapped. Draft5: bolt-through plated holes, solid pour connections, stitching to every plane.
    - Motor pairs silkscreened "L M+ / L M−" and "R M+ / R M−" below the pads. JLCPCB silk is one colour, so the spec's red and black dots aren't on the board; mark the lugs instead.
    - **Routing (lead): "L = ROBOT'S LEFT MOTOR" and "R = ROBOT'S RIGHT"** sit beside the outer terminal of each pair (the band above the rings is too tight for 1.0 mm text), with "BUS+" and "BUS−" above the bus terminals. Text is 1.0 mm high with a 0.16 mm stroke (JLCPCB minimums: 1.0 mm and 0.15 mm).
    - **Harness:** the rear board is mounted turned 180°, so its L terminals sit on the robot's right. The harness crosses: rear L goes to the robot's left rear motor.
15. **Test points:** all 15 reachable with the heatsink fitted.

## Bench list (additions in Draft2 and Draft4)

- **Step 5, lift BUS−** (current-limited):
  - record REGEN_I, REF_SENSE and the ground offset (main-board GND to power-board GND), plus the cable's GND current if possible;
  - confirm the firmware cross-check trips.
- **Bus up, lift R201:** confirm the dead-rail check trips (TEMP, REGEN_I and REF_SENSE near 0 V).
- **D101 leakage** at 29.4 V.
- **Scope VM** on a bus step.
- **Scope VM against VBUS during the regen test (D4, checker N1):** τ ≈ 31 µs, so SH ≤ VM + 1.2 V needs the bus to rise slower than about 38 V/ms.
- **Hybrid temperature** in the heat run, nearest the bridges first.
- **Zero** REGEN_I − REF_SENSE at PWM 0 (essential), and record REF_SENSE at idle and its shift per amp.
- **The short trip, the regen flag and the comparator filters** (open item 10).
- **Draft6: scope SHx at 40 A** (both directions) for the hot-loop ring; fit and tune the DNP snubbers (R419/C429 etc.) if the overshoot approaches the FETs' 60 V or the DRV8701's SH limits.
- **Draft6: AT_LIMIT_N:** force chopping (low VREF, stalled wheel) and check pin 22 goes low within a chop and stays low ~47 ms after the last one.
- **Draft6: U204 bus overcurrent:** check OC_TH (2.985 V) and that SHORT_N fires on a bench current source above ~200 A equivalent (inject at RG_IN).
- **Draft6: heat run at 35 A, 95 % duty** with thermocouples on Q405, Q503 and the heatsink, TEMP logged: confirm the junction − NTC offsets (Layout3, checker: 19 K hs1, 24–26 K hs2) and the ~1.2–1.6 s FET-area time constant.
- **Layout3: the heat run adds a 60 A × 2 s pulse from hot**, and thermocouples on **both dies of the hot pair** (checker S3: current sharing).
  - **Draft8 (checker N3): thermocouple Q503 and Q506** (hs2's pair; **Q503 is the hottest die** in the Layout3 model) **as well as Q405.** Check the peak against 127–144 °C and the offset after it against Firmware's τ = 1.6 s.
- **Draft8: AT_LIMIT_N false triggers (checker S3):** with the motors running but not at the limit, log AT_LIMIT_N for spurious lows. If any, fit C215 (1 nF, DNP, at U205's A input).
- **Layout3: U204 and contactor inrush (checker S4):** close the contactor onto the discharged bus and confirm SHORT_N doesn't fire. It probably can't, since 3V3_PB isn't up yet, but check.

## The 12 nits

| # | What was done |
|---|---|
| 1 | Second 10 µF on 3V3_PB (C208) |
| 2 | Land citation corrected (open item 4) |
| 3 | **Superseded in Draft4:** the TLV7021 no longer drives the port; SN74LVC1G07 buffers do. Draft2 marked its Ioff-safety **inferred**. The evidence: OUT may sit at 6 V regardless of VCC (SLVSDM5F p5), and its power-on state is high-Z (§7.4, p15) |
| 4 | Regen comparator RC (R113/C109) |
| 5 | BUS+ M6 / BUS− M5; motor terminals "colored" |
| 6 | SP/SN 0 Ω footprints |
| 7 | BOM stock quoted from the dated TSV |
| 8 | Each wheel sheet now has a one-line bridge map (HS/LS FET → node → terminal → shunt). **Not done: a drawn bridge sketch.** The generator places parts in a grid, so a drawn H needs hand placement, which belongs with the layout review. Flagged for that review |
| 9 | Ground-star rule (layout rule 8 and sheet 6) |
| 10 | Crosstalk noted (sheet 3 and open item 15) |
| 11 | Derating numbers given; open item closed |
| 12 | IDRIVE (open item 8) and the ISENSE × duty note for Firmware |

## What's checked

- **ERC:** 0 errors, 0 warnings, with KiCad 10.0.6 headless and every severity on (Draft6).
- **Netlist check:** 0 problems (Draft6).
  - **Design vs netlist:** all 226 parts (14 DNP), 103 nets.
  - **Draft6, G:** every one of 554 numbered footprint pads is on a net, except 7 listed NC pins with reasons.
  - **Draft6, H:** 28 parts of 11 audited types match the datasheet pin-map table (names and pad positions); mutation test PASS (section "Pin-map audit").
  - **Draft6, B:** the port is checked against `DrivePortTable.md`; pin 22 differs from the main spec (printed as a NOTE).
  - **The port:** the 24-pin table, read from the spec file (pin 24 REF_SENSE).
  - **Inputs and drivers:** each input has a series R and a pull-down; the DRV8701 pins have their pull-downs.
  - **Open-drain outputs:** they touch only open-drain pins of parts with a specified Ioff (the SN74LVC1G07, D4; the SN74LVC1G06, Draft6).
  - **Analog outputs:** ≥ 4.7k in series and a 9–20k source.
  - **Bus-shunt taps:** averaged, each 10 Ω reaching its rail through its own net tie (D4).
  - **REF_SENSE:** from an equal divider across the INA240's supply, with a source equal to REGEN_I's within 0.1 %, all 0.1 % parts (D4).
  - **Mutation tests (D4):** a TLV7021 on SHORT_N, R116 back to 4.7k 1 %, a tie replaced by a resistor, and R104 or R114 at 1 % each make the check fail.
- **Draft8 (2026-12-23):** ERC 0 / 0; netlist check 0 problems (227 parts, 15 DNP; 556 pads, 7 NC); pin-map mutation test PASS; calcs run; BOM: nothing fitted out of stock.
- **Layout3b (2026-12-23):** DRC as Layout3 plus one unconnected (C215): 258 unconnected, 23 silk-over-copper, nothing else; canary PASS. S6 135 of 135 (41 every-IC rows: 13 ICs, 20 power pins, 21 support parts). Broken copy exit 3, 3 of 3 named; `--break=C215` exit 3, named against U205 pin 1.
- **Draft7 (2026-12-23):** ERC 0 / 0; netlist check 0 problems; pin-map mutation test PASS; calcs run; BOM: nothing fitted out of stock.
- **Layout3 DRC** (`Exports/PowerBoardV1-Layout3-2026-12-23-drc.rpt`): JLCPCB rules V3, canary PASS; 0 clearance, courtyard, hole, ring, zone, mask and starved-thermal errors; 257 unconnected (not routed), 23 silk-over-copper warnings. 884 holes (768 vias, of which 456 filled; 116 pad holes).
- **Layout3 distance checks (S6):** 134 of 134 pass, with 40 every-IC rows built from the netlist (13 ICs, 20 power pins, 20 support parts). Broken copy (`--break=C214,R212,C211`): exit 3, all three named.
- **Layout2 DRC** (`Exports/PowerBoardV1-Layout2-2026-12-23-drc.rpt`): JLCPCB rules V3, canary PASS; 0 clearance, courtyard, hole, ring, zone, mask and starved-thermal errors; 257 unconnected (not routed), 23 silk-over-copper and 1 silk-overlap warnings. 594 holes (478 vias, 106 plated pad holes, 10 non-plated).
- **Layout2 distance checks (S6):** 93 of 93 pass (`LayoutChecks.txt`; the build exits 3 on a miss).
- **Layout1 DRC:** JLCPCB rules V3, canary PASS; 0 clearance, courtyard, hole, ring, zone and mask errors; 219 unconnected (not routed), 2 starved thermals, 23 silk warnings (section "Layout stage 1").
- **Checker (Layout3 review, 2026-12-23):** Draft7 + Layout3 reproduced and passed, no blockers; the thermal re-run on Layout3 done ("Thermal").
- **Not yet checked:** a checker look at Draft8 / Layout3b (small fixes), routing, and the bench.
