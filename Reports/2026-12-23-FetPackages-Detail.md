# Power-stage FET packages: like-for-like thermal comparison

*ElectricalTeam analyst, 2026-12-23. All options use the same loss model, the same DRV8701 gate drive (68 kΩ IDRIVE, 150/300 mA, 0 Ω gate resistors), the same ~2 °C/W heatsink and the same conditions: 40 A per wheel, 40 °C air, 50 % and 95 % duty, 29.4 V, 20 kHz. Scope widened mid-task (Owner via Wags): TO-220 is kept as a baseline row only, and top-side-cooled packages, lower-resistance parts and paralleled FETs were added.*

**Labels:** "est." means my own arithmetic or judgement. Every other number cites a datasheet (file in `../Datasheets/`, logged in `Downloads.tsv`) with its page, or a model run in `Tools/Thermal/fetpkg-runs-2026-12-23.out`.

**Nothing was installed or ordered, and KiCad wasn't used.** The repos were only read.

## The answer

- **No single FET on the board's via path reaches 40 A at 95 % duty within 125 °C.** The checker's diagnosis holds: the bottleneck is the board path, about 9–11 K/W from pad to heatsink even with via-in-pad.
- **What does work is getting the heat around that path, three ways:**
  - **Spread it over two dies per high-side switch.** Paralleled SMD.
  - **Take it off the top.** Top-cooled TOLT.
  - **Bolt the FET to the heatsink.** TO-220.
- **The lower-resistance SON parts make things worse with this driver.** The DRV8701's 150/300 mA gate drive turns their larger switching charge into more loss than their lower resistance saves.
- **Recommendation: parallel the high side on Layout2.** Use two CSD18540Q5B per high-side switch (option A4), with via-in-pad, both clear of the board edge.
  - **Temperature:** 108 °C at 50 % duty. At 95 % duty, 129 °C as a conservative bound and about 111 °C estimated.
  - **Cost:** about $100 more in FETs per 10 boards.
  - **What it keeps:** stocked parts, a full JLCPCB build, the current mechanics, and the most efficient loss mix (16.4 W per board at 40 A).
  - **Why not the others:**
    - Top-cooled TOLT (option C3) is the coolest, at 105 °C. But it needs about $480 of FETs per 10 boards that LCSC doesn't stock (0 and 17 pieces), plus a new edge-mounted heatsink.
    - TO-220 also meets 125 °C, but it's the dearest, the biggest, hand-built, and has a lead-inductance overshoot problem. Keep it as the baseline only.

| # | Option | Hottest Tj, 50 % / 95 % duty | Current at 95 % duty for Tj ≤ 125 °C | FETs + extras, 10 boards (USD) | LCSC stock (2026-12-23) | JLCPCB builds it? |
|---|---|---|---|---|---|---|
| A0 | Layout1 as placed (HS1 at the edge) + via-in-pad: CSD18540Q5B / IPT007N06N (reference) | 123 / 183 °C | 32 A | ≈ 262 (212 + via-in-pad, est. 20–80) | 445 / 2,016 | Yes |
| **A1** | **(a) Layout2 mixed SMD:** CSD18540Q5B HS / IPT007N06N LS, via-in-pad, HS off the edge | **113 / 161 °C** | **34 A** | ≈ 262 | 445 / 2,016 | Yes |
| A2 | Lower-R SON high side: BSC014N06NS / IPT007N06N | 130 / 162 °C | 33 A | ≈ 200 | 29,834 / 2,016 | Yes |
| A3 | OptiMOS 6 SON high side: ISC007N06NM6 / IPT007N06N | 136 / 153 °C | 33 A | not at LCSC | none found | Not from LCSC stock |
| **A4** | **2 × CSD18540Q5B per HS** / IPT007N06N, via-in-pad | **108 / 129 °C** (two pads, est.: 95 / 111) | **39 A** (est. 44) | ≈ 383 (313 + via-in-pad + X-ray ≈ 20) | 445 (80 needed) / 2,016 | Yes |
| A5 | 2 × NTMFS5C628NL per HS / IPT007N06N | 116 / 142 °C (est. 101 / 120) | 36 A (est. 42) | ≈ 219 | 5,876 / 2,016 | Yes |
| A6 | 2 × BSC028N06NS per HS / IPT007N06N | 124 / 153 °C (est. 108 / 128) | 34 A (est. 39) | ≈ 241 | 12,109 / 2,016 | Yes |
| B1 | **(b) TO-220 baseline:** 8 × CSD18536KCS on Sil-Pad K-10, M3 screw | 95 / 106 °C | 45 A | ≈ 595, plus 3–5 h of hand fitting (est.) | **5** (80 needed) | Solders them; can't bolt; stock short |
| B3 | TO-220 as B1, IDRIVE cut to 100/200 mA for overshoot | 102 / 113 °C | 43 A | as B1 | as B1 | as B1 |
| C1 | **Top-cooled TOLT:** IPTC012N06NM5 HS / IPTC007N06NM5 LS, 0.5 mm 5 W/m·K gap pad | 96 / 108 °C | 46 A | ≈ 499 | **0 / 17** | Places them (Extended); stock short |
| C1b | As C1 with a 1.0 mm gap pad (more height tolerance) | 105 / 120 °C | 41 A | ≈ 499 | 0 / 17 | as C1 |
| C2 | Top-cooled 8 × IPTC007N06NM5, 0.5 mm pad | 112 / 120 °C | 42 A | ≈ 304 | 17 | as C1 |
| **C3** | **As C1 with dispensed gap filler,** 0.25 mm, 3.6 W/m·K | **94 / 105 °C** | **47 A** | ≈ 474 | 0 / 17 | as C1 |
| C4 | Top-cooled TCPAK57: 8 × NTMJST1D4N06CL | 108 / 125 °C | 40 A | not at LCSC | none found | Not from LCSC stock |
| C5 | Top-cooled DirectFET L8: 8 × IRF7749L1 | 138 / 150 °C | 34 A | ≈ 316 | 207 | Yes |

Notes on the table:
- **Costs** are LCSC unit prices at the 30–99 tier on 2026-12-23. For paralleled options, 80 high-side FETs plus 40 low-side FETs.
- **Extras** are estimates and are listed in §6. The heatsink is common to every option and left out.
- **"Two pads, est."** is the paralleled pair on two footprints with an assumed 2.5 K/W mutual heating. The first figure puts both dies on one footprint, which is conservative. See §2.
- **Chart-ready data:** `FetPackageThermal-2026-12-23.csv`, next to this file.

## 1. Method (one model, like for like)

**Losses** use the design_calcs / checker formulas, generalised per part (`fetpkg-thermal-2026-12-23.py`, `loss()`):
- **High side:** D·I²·R(Tj), plus switching ½·V·I·f·Qsw·(1/150 mA + 1/300 mA), with Qsw = Qgs2 + Qgd. Plus the low side's (Qrr + Qoss)·V·f.
- **Low side, same leg:** (1 − D)·I²·R, plus the 0.79 µs dead-time diode term.
- **Low side, other leg:** I²·R.
- **Other heat:** wheel shunts D·I²·1 mΩ, the bus shunt, and 0.6 W per driver.

**RDS(on) is iterated with each FET's own junction temperature**, using its datasheet curve at 25/100/125 °C (linear beyond 125 °C). That replaces the checker's fixed ×1.5.

**Board path (SMD options)** uses the checker's network:
- **Geometry:** Layout1's copper at 488cf33 (`geom-Layout1-488cf33-2026-12-23.json`), on a 0.5 mm grid, with 16 filled 0.3 mm vias added in every high-side drain pad.
- **Superposition:** `fetpkg-board-2026-12-23.py` solves it once per source, so any loss pattern is a sum.
- **Check:** against the checker's own `inpad_duty95` run (same inputs), it gives Q401 +116.6 against +114.4 and Q403 +44.8 against +44.8. That's within 2 %. The small excess is because I spread the heat uniformly over the pad, which is slightly conservative.
- **Layout2 isn't drawn yet.** "High side off the edge" is represented by the HS2 position (Q403/Q503), which already has copper on more sides. The checker suggested that proxy.

**Heatsink:**
- **What's new:** a 3D conduction model of the base, 100 × 74 × 5 mm, 6063-class aluminium at k 200 (thickness and k are estimates).
- **Fins:** modelled as a uniform film on the fin side, set so the mean rise is P × 2.0 K/W.
- **Spreading:** it adds the local hot spot under each heat source, which the checker's isothermal heatsink left out: +2–3 K for the SMD options, +3–4 K for TO-220 and +5–10 K for top-cooled parts.
- **Inputs:** the SMD options use the heat-flux map the board model sends through the gap pad. TO-220 and top-cooled options use their footprints at the positions in §3 and §4.

**Conservative choices for TO-220 and top-cooled:**
- the board's other heat (shunts, drivers, about 3–4 W) is still put into the heatsink;
- the TOLT's bottom-lead path into the board is ignored.

## 2. SMD on the board path: (a), lower-resistance parts, and paralleling

**(a) Layout2 (A1), path to the hottest junction, Q503, at 95 % duty:**

| Step | Rise |
|---|---|
| Air | 40 °C |
| Heatsink mean | +45.4 K |
| Heatsink spreading | +3.3 K |
| Board: pad copper, vias and gap pad | +66.6 K |
| Junction to case (7.2 W × 0.8 K/W) | +5.8 K |
| **Junction** | **161 °C** |

At 50 % duty: 40 + 30.5 + 2.0 + 37.0 + 3.1 = **113 °C**.

**Against the checker's 116 / 154 °C:**
- **At 50 % duty it's cooler** because of the move off the edge. A0, the same parts at the edge, is 123 °C.
- **At 95 % duty it's hotter** for two reasons:
  - self-consistent RDS(on): the CSD18540Q5B's curve gives ×1.7 at about 150 °C (SLPS488B p6, Fig. 8);
  - heatsink spreading.
- **The board's self-resistance** from the high-side pad to the heatsink is 8.7 K/W in the HS2 position and 10.8 K/W at the edge (run file).

**Lower-resistance parts in the same packages (A2, A3)** don't help with this driver:
- **BSC014N06NS:** 1.45 mΩ, but Qsw 26 nC (Infineon-BSC014N06NS.pdf p5–6). Its switching loss is 3.1 W, against 1.1 W for the CSD18540Q5B (Qsw 9.2 nC, SLPS488B p3).
  - At 50 % duty it's 17 °C hotter.
  - At 95 % duty, where conduction dominates, it's no better.
- **ISC007N06NM6:** 0.75 mΩ, Qsw 38 nC (Infineon-ISC007N06NM6.pdf p5–6). The best of the SON parts at 95 % duty (153 °C), the worst at 50 % (136 °C), and not at LCSC.
- **Low side:**
  - The IPT007N06N runs at about 58 °C and never sets the limit, so nothing needs changing there.
  - The researcher found nothing below 0.75 mΩ in 60 V TOLL. The onsemi NTBLS0D7N06C is marked discontinued (`onsemi-NTBLS001N06C.pdf` is the active 0.9 mΩ sibling, LCSC stock 0).
- **The trade-off with the DRV8701:** every 10 nC of Qsw costs about 1.2 W at 40 A and 20 kHz. On the high side, low Qsw matters as much as low RDS(on).

**Two FETs per high-side switch (A4–A6):**
- **Why it works:** it halves the conduction loss per die and spreads it over two pads. Total switching loss doubles (twice the Qsw at the same gate current), but it's shared between the two.
- **Bounds:**
  - *Conservative bound:* both dies' heat into one footprint. Each die keeps its own RθJC.
  - *Estimate:* two footprints, each with the measured 8.7 K/W self-resistance, plus an assumed 2.5 K/W mutual resistance. For reference, the model's mutual resistance between FETs 10 mm apart is about 1 K/W.
  - For A4 that's 129 °C conservative and 111 °C estimated at 95 % duty. The real figure depends on Layout2 giving each footprint its own via-in-pad field and copper on three sides.
- **DRV8701 limits:**
  - **Gate charge:**
    - A4's two CSD18540Q5B are 82 nC; A5 is 104 nC and A6 is 74 nC (SLPS488B p3 and the onsemi/Infineon sheets).
    - That's well under the charge-pump rule (Qg < 316 nC at the 38 kHz chop rate, DRV8701 p29) and the tDRIVE limit (150 mA × 2.5 µs = 375 nC, DRV8701 p19).
    - The low-side IPT is 216 nC typical, 287 nC maximum, also under 375 nC.
  - **Switching:** slows to about 17 ns per current edge (est.), still fast.
- **Current sharing (est.):**
  - **Static:** RDS(on) rises with temperature (×1.4 at 100 °C), so sharing is self-correcting. The CSD18540Q5B's typical-to-maximum spread (1.8–2.2 mΩ, SLPS488B p3) gives at worst about 55/45.
  - **During the 8–17 ns edges:** the lower-threshold die takes more of the switching energy.
  - **To manage it:** a symmetric layout, a separate gate track to each die from one split point, and a 1–2.2 Ω resistor in each gate (replacing the 0 Ω). The resistors damp oscillation between the paralleled gates. They barely slow the edge, because the DRV8701 drives a constant current: 2 Ω × 4 nF ≈ 8 ns.
  - Keep one 0 Ω footprint pattern per die.
- **A5 (NTMFS5C628NL)** is the cheapest pair at $149 per 10 boards, but runs about 9–13 °C hotter than A4:
  - its RθJC is 1.3 K/W (`onsemi-NTMFS5C628NL.pdf` p1);
  - it's logic level (Vth about 1.2–2.0 V), which leaves less margin against dv/dt turn-on;
  - its Qoss isn't in the sheet (I estimated it).

## 3. (b) TO-220 baseline: 8 × CSD18536KCS bolted to the heatsink

**Why this part:**
- It's TI's TO-220 version of the NexFET family: 60 V, 1.6 mΩ max at 10 V, Qg 108 nC, Qgd 14 nC, RθJC 0.4 K/W (`TI-CSD18536KCS.pdf` p3).
- It beats the team's earlier TO-220 list on both resistance and switching charge: STP220N6F7, FDP020N06B, IRFB7534 and IRFB7530 (`PowerStageDatasheetChecks` §4).
- The CSD18535KCS (2.0 mΩ, Qgd 10.4 nC, RθJC 0.5, `TI-CSD18535KCS.pdf` p3) is the cheaper alternative. LCSC has 9 at $4.37.

**Path at 95 % duty, hottest is the HS1 position:**

| Step | Rise |
|---|---|
| Air | 40 °C |
| Heatsink mean (25.4 W) | +50.7 K |
| Spreading under the tab | +3.7 K |
| Sil-Pad K-10 (5.45 W × 1.8 K/W) | +9.8 K |
| RθJC | +2.2 K |
| **Junction** | **106 °C** |

At 50 % duty: **95 °C**.

**It needs more heat out of the heatsink than the SMD options:** 22 W per board against 17 W at 40 A and 50 % duty. Two reasons:
- the TO-220's low side has 1.6 mΩ against the IPT's 0.75 mΩ;
- its Qrr + Qoss is larger: 323 + 230 nC.

**The drain tab is live,** so each FET needs its own insulator:
- The four high-side tabs are all at VBUS. The four low-side tabs sit at four different switch nodes (SH1/SH2 on each wheel).
- Floating the heatsink can't fix that: it would short the switch nodes together. So every FET gets its own pad and an insulating shoulder washer, and the heatsink stays at frame potential.
- After assembly, meter each tab to the heatsink.
- The only uninsulated variant would be the four high sides on a separate VBUS bar. That's a live bar, which I wouldn't put on a mower.

**Pads, per FET** (case to heatsink; Tj from the same model, 40 A, at 50 / 95 % duty, and the 95 % duty current limit):

| Interface | R_cs (K/W) | Source | Tj, 50 / 95 % duty | Limit |
|---|---|---|---|---|
| Bare, greased, **no isolation** (floor) | 0.50 | IRFB7530 sheet, "flat greased surface" (`Infineon-IRFB7530PBF.pdf` p2) | 90 / 99 °C | 48 A |
| Hi-Flow 300P, 1 mil polyimide phase-change | 0.92 at 50 psi | Bergquist guide p43 | 92 / 101 °C | 47 A |
| Alumina washer, 1 mm, greased | ≈ 1.0 (est.; AN1040 Fig. 4 has TO-3 data only) | onsemi AN1040 p5 | 92 / 102 °C | 47 A |
| Greased mica, 0.05–0.08 mm | 1.2 (AN1040 Fig. 6 reads 1.5–1.65 at 6 in-lb with its own fixture; AND9859 gives 0.10 °C·in²/W) | AN1040 p5; AND9859 p2 | 93 / 103 °C | 47 A |
| Sil-Pad 1500ST | 1.46–1.51 | Bergquist guide p60 | 94 / 105 °C | 46 A |
| **Sil-Pad K-10 (Kapton-based), screw** | **1.76 at 200 psi** | Bergquist guide p66 | **95 / 106 °C** | **45 A** |
| Sil-Pad K-10, clip | 2.01 at 50 psi | same | 96 / 108 °C | 45 A |
| Greased Kapton / Thermafilm, 0.05 mm | ≈ 2.2 at 6 in-lb | AN1040 p5, Fig. 6 | 97 / 109 °C | 44 A |
| Sil-Pad 900S | 2.90 at 50 psi | Bergquist guide p56 | 100 / 113 °C | 43 A |

- **The pad hardly decides it:** 0.5 to 2.9 K/W moves Tj only 14 °C. The heatsink's own rise (about 50 K) dominates.
- **Pick:** Sil-Pad K-10 (6,000 Vac, p66). It's dry, tough against burrs, and has no grease to dry out. Greased mica is a few degrees better but messy and brittle.
- **The Bergquist guide is dated 2006.** Henkel may have renamed or dropped products since. Prices weren't checked.

**Mounting:**
- **Screw:** M3 with an insulating shoulder washer and a flat washer, plus a Belleville washer to hold the clamp force.
- **Torque:** 0.6–0.7 N·m (6–7 kgf·cm). onsemi recommends 6–8 kgf·cm for TO-220 and found 7 kgf·cm to be the maximum before die damage (`onsemi-AND9859-HeatsinkMounting.pdf` p3–5). IR allows 1.1 N·m on its own parts (IRFB7530 p2), but use the lower figure with a plastic bushing.
- **A clip is better on a mower.** It gives constant force, centred over the die (AND9859, clip-mounting section).
  - A screwed silicone pad relaxes: in one onsemi study the torque fell from 6 to 3 in-lb over 1,000 h (AN1040 p6).
  - Clip force wasn't sourced: about 50–90 N (est.).

**Lead inductance, switching loss and ringing at 20 kHz:**
- **The package:** a TO-220 adds 4.5 nH at the drain and 7.5 nH at the source, typically, measured 6 mm from the body (`Infineon-IRF540NPBF.pdf` p2; same package, IR's standard figure).
- **The loop:** two TO-220s in the commutation loop, plus bent legs and board, come to about 30–40 nH (est.). For the SMD half-bridge it's about 3–6 nH (est.).
- **The overshoot:**
  - With the DRV8701's constant-current turn-off at 300 mA, the high side's current falls in roughly Qgs2 / 0.3 A. For the CSD18536KCS that's about 5 nC by Ciss × ΔV (est.); the datasheet's Qgs − Qg(th) gives only 1 nC.
  - That's about 17 ns, or ≥ 2.4 A/ns, so overshoot ≈ L·di/dt ≈ 70–85 V (est.).
  - That would take a 60 V part into **avalanche every turn-off.**
  - Ringing would be at about 21 MHz (35 nH against Coss of about 1.6 nF).
- **The fixes, and what they cost:**
  - **Ceramics** right at the legs remove the board part of the loop, but not the package's 24 nH.
  - **An RC snubber per half-bridge:** about 4.7 nF and 4.7 Ω, about 0.1 W (est.).
  - **Slower gate drive:**
    - IDRIVE 100/200 mA makes switching ×1.5 (option B3: +7 °C, and the limit drops to 43 A). That still isn't enough on its own.
    - 25/50 mA would be ×6, about 10.6 W of switching per high side, which isn't viable.
  - **An 80–100 V TO-220 part,** at higher RDS(on).
  - The bench decides.
- **The same arithmetic for today's SMD design** gives about 44–59 V peak on a 60 V part (CSD18540Q5B Qgs2 = 8.8 − 6.3 = 2.5 nC, SLPS488B p3; 3–6 nH, est.). That's an open question below.

**Layout and mechanics:**
- **Arrangement:** two rows of four TO-220s lie flat on the heatsink along its left and right edges, one row per wheel. The legs are bent up into the board edges, and the board sits on standoffs about 5 mm above the sink.
  - The model places each wheel's four FETs along one edge, ordered HS1, LS1, LS2, HS2.
  - The tall hybrids stay on top, unaffected.
  - The board no longer touches the heatsink, so the shunts and drivers cool into the board and air.
- **Loop area:** each half-bridge loop now includes about 10–15 mm of leg per FET, and the ceramics have to sit at the legs.
- **Space:** each TO-220 takes about 10 × 15 mm of sink plus a hole.
- **Holes:** the heatsink needs 8 extra tapped M3 holes.
- **Count:** 8 FETs per board, 80 for 10 boards.
- **Footprints:** the TO-220 rows and leg holes replace the eight 5×6 and TOLL pads. The board area they free goes to leg clearance and the ceramics.

**JLCPCB:**
- **Soldering:** it can solder TO-220s as through-hole: $0.0164 per joint plus $3.58 per order (`Tools/JlcpcbRules/JlcpcbCapabilities-2026-12-23.md` §2.5). Parts overhanging the board edge need a fixture.
- **Bolting:** it can't bolt. Soldering first and bolting afterwards strains the joints, so plan on **hand fitting:**
  1. bolt the FETs to the sink;
  2. drop the board on;
  3. solder 24 joints per board.
  - About 20–30 min per board (est.).
- **Stock:** LCSC has only **5** CSD18536KCS (C2863602, $7.18 at 30+). Its JLCPCB assembly type wasn't checked. DigiKey showed it on backorder (search result).

**Vibration (mower):**
- The legs are the compliant link between a bolted body and a board on standoffs. If the board and heatsink move relative to each other, the legs and joints fatigue.
- **Mitigations:**
  - tie the board to the sink with standoffs right beside each FET row;
  - keep the leg bend as strain relief;
  - use clips or Belleville washers, and thread-lock.
- The individual insulators are also four more ways per wheel for a switch node to reach the frame if a pad is cut.

## 4. Top-side-cooled packages

**Candidates found** (the researcher's datasheets, logged):
- **Infineon TOLT** (PG-HDSOP-16, about 10 × 15 mm over the leads, top pad about 8.3 × 5.7 mm):
  - **IPTC012N06NM5:** 1.2 mΩ, Qsw 32 nC, RθJC to the top 0.7 K/W max (`Infineon-IPTC012N06NM5.pdf` p3–4).
  - **IPTC007N06NM5:** 0.75 mΩ, Qsw 57 nC, RθJC 0.4 (`Infineon-IPTC007N06NM5.pdf` p3–4).
- **onsemi TCPAK57 NTMJST1D4N06CL:** 1.49 mΩ, Qsw ≈ 17 nC, RθJC 0.3. But its top pad is only about 4.1 × 3.6 mm (`onsemi-NTMJST1D4N06CL.pdf` p1–2, p6).
- **Infineon DirectFET L8 IRF7749L1:** 1.5 mΩ, but Qsw 65 nC (`Infineon-IRF7749L1.pdf` p4–5).
- **Not available:**
  - No 60–80 V QDPAK turned up.
  - LFPAK88 is bottom-cooled only.
  - Nexperia's CCPAK is 80 V only, and its site blocked us (403).
  - The Toshiba TPW1R306PL datasheet was blocked (403).
  - Vishay's SiDR626LDP has a source-side top and 1.4 K/W.

**Path, C1 at 95 % duty, hottest is LHS1:**

| Step | Rise |
|---|---|
| Air | 40 °C |
| Heatsink mean | +47.3 K |
| Spreading in the edge strip | +5.8 K |
| Gap pad (6.55 W × 1.61 K/W) | +10.6 K |
| RθJC | +4.6 K |
| **Junction** | **108 °C** |

- **The gap pad:** 0.5 mm at 5 W/m·K over the pad plus a 0.5 mm fringe (est.). Gap Pad 5000S35 class: 5 W/m·K, 0.508 mm minimum, > 5,000 Vac (Bergquist guide p22).
- **C3 (dispensed gap filler)** gives 105 °C: 0.25 mm at 3.6 W/m·K, Gap Filler 3500S35 (p27), 1.12 K/W.
- **The high side sets the limit.** The IPTC012's Qsw of 32 nC is 3.8 W of switching. All-IPTC007 (C2) is 6.7 W, so 120 °C.

**The top tab is live:** it's the drain on every candidate except the Vishay (IPTC sheets p1, "Tab = drain"; NTMJST p1).
- The high-side tops sit at VBUS and the low-side tops at the switch nodes, so a single heatsink needs an insulating TIM across all eight.
- Gap pads and gap fillers are kV-rated; the risk is a cut from a burr or a mis-seated part. Meter after assembly, as for the current bottom-pad design.

**Height tolerance across 8 parts:**
- TOLT is 2.25–2.35 mm (±0.05, IPTC012 p10).
- Add solder under the leads (about 0.05–0.1 mm, est.) and local board bow, and the tops spread by about 0.2 mm (est.).
- A 0.5 mm pad compresses only about 0.05–0.1 mm at gentle pressure (est.). So, either:
  - **a 1.0 mm pad** (C1b): 3.2 K/W, which costs 12 °C and brings it to 120 °C;
  - or, my pick, **a dispensed gap filler** with a bond line set by hard stops at 0.25 mm (C3). The heatsink is held by standoffs to the board in the FET band, at the band's ends and its middle.
- Don't mix package heights under one sink: TCPAK57 is 1.35 mm and DirectFET 0.7 mm.

**Layout and mechanics:** this is the big change.
- **The problem:** the heatsink sits on top of the FETs, but the 16 hybrids are 16.8 mm tall, and the terminal strip is on top too. A 100 × 74 mm heatsink can't lie over them.
- **What works with the same heatsink:**
  - put all 8 FETs in **one band along a board edge**: 8 × 12 mm pitch, about 96 mm;
  - the heatsink clamps onto that band and **overhangs the board edge**, bracketed to the frame;
  - the board hangs from the heatsink by the band's standoffs.
- That's what the model assumes. The FETs sit in a strip at the sink's edge, so spreading costs 5–10 K, more than for the other options.
- **Knock-on changes:**
  - the terminal strip moves to another edge;
  - gate loops get longer for the far FETs;
  - the board no longer needs its bottom gap pad, the bare bottom pads or via-in-pad.
- **Other routes:** a pedestal heatsink over the hybrids, or a larger board with a low-parts zone. Both are custom metalwork or a new outline.

**JLCPCB and stock:**
- All are Extended SMT parts in JLCPCB's library: C20191624, C20191622 and C520641 (page data `componentLibraryType: expand`, read 2026-12-23).
- **But LCSC has 0 IPTC012N06NM5 and 17 IPTC007N06NM5.** Ten boards need 40 of each.
  - That means JLCPCB global sourcing or consigned parts, with an added 9–20 days per the addendum.
  - DigiKey and Mouser stock wasn't checked.
- The NTMJST1D4N06CL isn't at LCSC.

**Vibration:**
- The heatsink's mass must be carried by the standoffs and the frame bracket, never by the FETs.
- A soft pad or filler decouples small motions.
- The board and heatsink must move as one, so put a standoff at every few FETs.
- This is better than TO-220 legs, but needs more care than today's flat board-on-heatsink.

## 5. Current limits (hottest Tj = 125 °C at 95 % duty, 40 °C air)

| Option | Limit |
|---|---|
| A0 | 32 A |
| A1 | 34 A |
| A2 | 33 A |
| A3 | 33 A |
| **A4** | **39 A** (est. 44 on two pads) |
| A5 | 36 A (est. 42) |
| A6 | 34 A (est. 39) |
| B1 | 45 A |
| B2 | 47 A |
| B3 | 43 A |
| C1 | 46 A |
| C1b | 41 A |
| C2 | 42 A |
| **C3** | **47 A** |
| C4 | 40 A |
| C5 | 34 A |

**At 50 % duty and 40 A,** every option stays at or below 125 °C except A2, A3 and C5. A0 only just makes it, at 123 °C.

**Firmware's sustained I² × duty limit stays in all cases** until the bench heat run. Set it from the chosen option's limit, for example about 36–39 A at high duty for A4.

## 6. Cost per 10 boards (USD; heatsink common and excluded)

| Option | FETs (LCSC, 2026-12-23, 30–99 tier) | Other changes (est. unless cited) | Total (est.) |
|---|---|---|---|
| A1 | 40 × CSD18540Q5B $2.52 + 40 × IPT007N06N $2.78 = $212 | Via-in-pad, a paid 4-layer option, **unpublished**: $20–80 per order (est.) | ≈ $262 |
| A2 | 40 × $0.97 + $111 = $150 | Via-in-pad | ≈ $200 |
| A4 | 80 × $2.52 + $111 = $313 | Via-in-pad; X-ray on 40 more leadless parts ≈ $20 ($0.49 each, Audit V2 §2.2); SMT joints trivial | ≈ $383 |
| A5 | 80 × $0.47 + $111 = $149 | as A4 | ≈ $219 |
| A6 | 80 × $0.75 + $111 = $171 | as A4 | ≈ $241 |
| B1 | 80 × CSD18536KCS $7.18 = $574 | <ul><li>Insulators, shoulder washers, M3 hardware and Belleville washers: $40–80</li><li>No via-in-pad</li><li>No X-ray on the 80 SMT FETs: −$39</li><li>8 tapped holes per sink</li><li>**3–5 h of hand fitting**</li></ul> | ≈ $595 + labour |
| C1 / C3 | 40 × IPTC012 $8.47 + 40 × IPTC007 $3.60 = $483 | <ul><li>Gap pad strip or filler, $30–80</li><li>Edge-mount standoffs and bracket</li><li>No via-in-pad</li><li>Gull-wing leads likely need no X-ray: −$39</li></ul> | ≈ $474–499 |
| C2 | 80 × $3.60 = $288 | as C1 | ≈ $304 |
| C5 | 80 × IRF7749L1 $3.75 = $300 | as C1 | ≈ $316 |

## 7. Recommendation

**Layout2: parallel the high side, A4.**
- **Parts:** two CSD18540Q5B per high-side switch (12 FETs per board), each pair with its own via-in-pad field and copper on three sides, clear of the board edge. The low side stays IPT007N06N.
- **Temperature:** 108 °C at 50 % duty; 111–129 °C at 95 % duty; a limit of 39–44 A.
- **Cost:** about $120 more than A1 per 10 boards (FETs plus X-ray).
- **What it keeps:** stocked parts, a full JLCPCB build and today's mechanics.

**Why:**
- It's the cheapest way to get around the board-path bottleneck without new metalwork.
- It keeps the lowest loss per board (16.4 W).
- It doubles a part we already know, rather than adding a new one.

**Keep top-cooled TOLT with a dispensed gap filler (C3) as the V2 route** if the bench heat run falls short, once IPTC parts are in stock. It's the coolest option, at 105 °C and 47 A, but it costs about twice as much in parts and needs an edge-mounted heatsink.

**TO-220 is the baseline only.** It meets 125 °C, but costs the most, takes the most room and labour, and its lead inductance probably needs a snubber, slower edges or a 100 V part.

## Open questions

1. **Builder, Layout2:** can two 5×6 footprints per high-side switch each get via-in-pad, copper on three sides and an edge-free position (about 12 × 6 mm per pair plus via fields)? A Layout2 file would let `fetpkg-board` replace the "two pads, est." with a real number.
2. **Owner, quote:** the 4-layer via-in-pad ("Via Covering") price is unpublished.
3. **Bench, switch-node overshoot on today's SMD design:** my estimate is about 44–59 V peak at a 40 A turn-off on 60 V parts. Scope SHx against the bus at 40 A, and check the S3 ceramic placement. It also decides whether TO-220 is viable at all.
4. **How long the 95 % duty, 40 A case really lasts** (a hill climb). The heatsink's time constant is minutes, but the junction-to-heatsink part responds in seconds. That decides whether the firmware limit is on sustained I² × duty or on peaks.
5. **Stock outside LCSC:** IPTC012N06NM5, IPTC007N06NM5 and CSD18536KCS at DigiKey and Mouser. Not checked.
6. **The CSD18536KCS's real Qgs2:** its datasheet arithmetic gives 1 nC, which looks wrong. It sets the TO-220's di/dt.

## What wasn't done or is uncertain

- **Layout2 doesn't exist yet.** The off-edge figure uses the HS2 position. The paralleled figures use bounds, and one assumed mutual resistance (2.5 K/W).
- **The heatsink base** (5 mm, k 200, uniform film on the fin side) is an estimate. So are the TO-220 and top-cooled positions on the sink.
- **Interface values are the makers' figures from their own test fixtures,** which differ: AN1040 reads about 0.45 K/W higher than the IRFB sheet for the same greased joint. The alumina value and every gap-pad fringe are estimates.
- **Estimated charges:** Qoss for the NTMFS5C628NL and NTMJST1D4N06CL, and the CSD18536KCS's Qgs2 for the di/dt. The dead time is the checker's 0.79 µs for every pairing.
- **Blocked sites:** Toshiba, Nexperia and the LCSC search endpoint (403). No site was worked around.

## Files

**Model** (`Tools/Thermal/`):
- `fetpkg-board-2026-12-23.py`: board unit responses.
- `fetpkg-thermal-2026-12-23.py`: losses, heatsink, options, limits.
- `fetpkg-pairs-2026-12-23.py`: paralleled two-pad estimate.
- `fetpkg-validate-2026-12-23.py`: the check against the checker's run.
- `fetpkg-runs-2026-12-23.out`: every result above.
- `fetpkg-infl-inpad-dx05-2026-12-23.npz`: the board responses.
- `geom-Layout1-488cf33-2026-12-23.json`: the checker's geometry export, copied so the model survives.

To re-run:
```
python3 fetpkg-board-2026-12-23.py geom-Layout1-488cf33-2026-12-23.json infl.npz dx=0.5 inpad=1    # about 5 min
python3 fetpkg-thermal-2026-12-23.py infl.npz outdir                                               # about 6 min
python3 fetpkg-pairs-2026-12-23.py infl.npz
```

**Data:** `FetPackageThermal-2026-12-23.csv`.

**Datasheets** added to `../Datasheets/` and logged in `Downloads.tsv` (2026-12-23):
- TI-CSD18536KCS, TI-CSD18535KCS;
- Bergquist-ThermalSelectionGuide-2006-viaFarnell;
- onsemi-AN1040-MountingPowerSemis, onsemi-AND9859-HeatsinkMounting;
- Infineon-IRF540NPBF (the TO-220 lead-inductance reference);
- Infineon-BSC014N06NS, Infineon-BSC028N06NS, Infineon-ISC007N06NM6;
- onsemi-NTMFS5C628NL, onsemi-NTBLS001N06C;
- Infineon-IPTC012N06NM5, Infineon-IPTC007N06NM5;
- onsemi-NTMJST1D4N06CL, Infineon-IRF7749L1.

**Stock and prices:** LCSC's product JSON and JLCPCB's part pages, read 2026-12-23.
