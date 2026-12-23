# Robot power board V1, Draft4 (DRAFT, not for fab)

*Board builder, ElectricalTeam, 2026-12-23. Schematic only; no layout yet.*
- *Built from:* `DesignSpec-PowerBoard-Draft.md` (6dad423), the drive-port table in `../DesignSpec-V1-Draft.md` ("Draft 7 changes", with pin 24 changed to REF_SENSE; see below), the checker's review of Draft1 and its re-check of Draft2/Draft3 (`Jobs/2026-12-RobotBoard/Reviews/2026-12-23-PowerBoard-Draft1-CheckerReview.md`, both "pass after fixes"), the lead's decisions on Draft2, and the lead's Draft4 list (including two items from the main board's review).
- *What it is:* two identical boards are fitted, front and rear; each drives one axle's left and right wheels.

**Where it stands:**
- **Draft4:** the checker's re-check items (R1, R2, N1, N4, REF_SENSE conditions) and the lead's two main-board items (matched REF_SENSE source, buffered SHORT_N and REGEN_N) are in (next section).
- **Draft3:** the lead's five decisions on Draft2 are in (next section).
- **Draft2:** every checker item is fixed or answered (B1–B2, S1–S8, all 12 nits), and so is the lead's REF_SENSE change (agreed with Firmware).
- **Checks:** ERC is clean (0 errors, 0 warnings). The netlist check passes (0 problems).
- Nothing was installed, ordered or signed up for.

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
```

- `Scripts/` holds copies of the main board's `sexpr.py`, `libquery.py`, `build_schematic.py` and `check_netlist.py`, adapted here.
- The DRV8701E is a project symbol (`PowerBoardV1.kicad_sym`), with pins from SLVSCX5B p3–4.

**Exports** (`Exports/`, dated, never overwritten). The Draft1, Draft2 and Draft3 sets stay as they were.

| File | What |
|---|---|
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
| 1 | Bus input | 1 | <ul><li>**Terminals:** BUS+ (J101, Würth REDCUBE M6, part TO PICK) and BUS− (J102, REDCUBE M5 7460305). Footprints are placeholders.</li><li>**Ceramics:** 4 × 4.7 µF 100 V plus 100 nF.</li><li>**TVS:** SMDJ30A (D101).</li><li>**DNP footprint** for a lower clamp or brake-chopper tap (D102).</li></ul> |
| 2 | Bulk | 4, 5 | <ul><li>**Bulk:** 8 × 220 µF 50 V vibration-proof hybrid per wheel (EEHZS1H221V; LEAD CHANGE, vibration), on its own land (Panasonic's vibration-proof land, size G; G vs G16 TO CONFIRM).</li><li>**Ceramics:** 2 × 4.7 µF 100 V plus 100 nF at each half-bridge.</li></ul> |
| 3 | Driver | 4, 5 | <ul><li>**The part:** a DRV8701ERGER per wheel.</li><li>**VM:** 2.2 Ω from the bus, with 3 × 4.7 µF plus 100 nF.</li><li>**IDRIVE:** 68 kΩ to AVDD (150/300 mA, HS OCP on; Table 5 p20).</li><li>**Datasheet caps:** VCP 1 µF to VM, CPH–CPL 100 nF 100 V, AVDD and DVDD 1 µF each.</li><li>**Inputs:**<ul><li>EN = PWM_x and PH = DIR_x, each through 1 kΩ with a 10 kΩ pull-down.</li><li>nSLEEP = DRV_SLEEP_EN, shared: 1 kΩ plus 10 kΩ pull-down (sheet 3).</li></ul></li><li>**nFAULT:** both wire-ORed locally (10 kΩ pull-up), then an Ioff buffer (SN74LVC1G07) to NFAULT_N.</li><li>**SNSOUT:** pull-up and a test point.</li></ul> |
| 4 | FETs | 4, 5 | <ul><li>**High side:** 2 × CSD18540Q5B per wheel, each with a 0 Ω gate footprint.</li><li>**Low side:** 2 × IPT007N06N, each with a DNP gate–source C.</li><li>The bridge is written out as text on each wheel sheet (nit 8).</li></ul> |
| 5 | Current sense | 4, 5 | <ul><li>**The shunt:** 1 mΩ in the low-side return.</li><li>**Kelvin taps:** net ties, then 0 Ω to SP and SN, with 1 nF across SP–SN.</li><li>**SO:** to ISENSE_x through 10 kΩ, and to the short comparator.</li><li>**VREF:** a 100 kΩ pull-down on the port side, then 10 kΩ / 1 µF at the driver.</li></ul> |
| 6 | Short comparator | 4, 5 | <ul><li>**The part:** a TLV7021 reading SO halved (4.7k/4.7k, 100 pF).</li><li>**Threshold:** SC_TH 1.03 V (sheet 2), which is SO = 2.05 V, about 100 A (TO SET).</li><li>**Output:** both wheels wire-ORed on SHORT_LOC (10k pull-up), then an SN74LVC1G07 to SHORT_N (D4).</li></ul> |
| 7 | Bus-current sense | 1 | <ul><li>**The shunt:** 3 × 1 mΩ in parallel **in BUS−** (0.333 mΩ), with Kelvin taps averaged through six 10 Ω resistors, each behind its own net tie at its pad (D4).</li><li>**The amplifier:** INA240A1 (20 V/V), reference VS/2. Its output goes through 10.0 kΩ 0.1 % to REGEN_I.</li><li>**REF_SENSE:** a matched 0.1 % divider, then 5.00 kΩ 0.1 %: a 10.00 kΩ source like REGEN_I's.</li><li>**The flag:** a TLV7021 with a 10 µs input RC, at about 146 A of regen (TO SET), then an SN74LVC1G07 to REGEN_N (D4).</li></ul> |
| 8 | Local logic rail | 2 | <ul><li>**The part:** a TPS7A4001 (100 V input), giving 3.28 V.</li><li>**The path:** bus → 100 Ω → 4.7 µF → LDO → 2 × 10 µF.</li><li>**What it feeds:** only this board.</li></ul> |
| 9 | Temperature | 2 | <ul><li>**The NTC:** 10 kΩ to GND, with 10 kΩ from the rail and 100 nF.</li><li>**Output:** 10 kΩ to TEMP.</li></ul> |
| 10 | Motor terminals | 4, 5 | <ul><li>**Per wheel:** M+ (SH1) and M− (SH2), REDCUBE M5, with red and black colored marks.</li></ul> |
| 11 | Drive port | 3 | <ul><li>**The part:** Micro-Fit 3.0, 2×12.</li><li>**The pinout:** the Draft 7 table, with pin 24 = REF_SENSE; `check_netlist.py` reads it from the spec file.</li><li>**Special pins:** pin 22 NC, pin 23 tied to GND.</li></ul> |
| 12 | Mechanical | 6 | <ul><li>**Holes:** 4 + 2 M3.</li><li>**Test points:** 15 (REF_MID added).</li><li>**On the sheet:** the ground-star note.</li></ul> |

## Assumptions (marked "ASSUMED A<n>" on the sheets)

| Id | Assumed | If the Owner answers differently |
|---|---|---|
| **A1** (N1) | Split: main board plus two identical power boards, on locking cables | **One board:**<ul><li>these sheets drop into the main board;</li><li>the port, its series resistors, pull-downs and REF_SENSE go;</li><li>the loose-BUS− cable problem (B2) goes away;</li><li>both bus shunts and the INA240 stay.</li></ul> |
| **A2** (H2) | CSD18540Q5B high side, IPT007N06N low side | **All IPT007N06N:**<ul><li>about 3–4 W more per wheel;</li><li>charge-pump margin about ×1.2 at the 38 kHz chop rate;</li><li>the HS VDS-OCP trip moves to about 800–1,500 A;</li><li>same footprints.</li></ul>**TO-220:** a different board. |
| **A3** (H1) | Bought finned heatsink, about 100×100×25 mm | The outline and hole pattern follow the heatsink. It also sets the hot-day temperature for the shunt and capacitor derating. |
| **A5** (N2) | 40 A continuous, 60 A limit per wheel | <ul><li>**Higher limit:** VREF up to 72 A typ at the DAC's 1.5 V; re-set the short trip (R207/R208) and the regen flag (R105/R106).</li><li>**Higher continuous current:** the bulk ripple margin is ×1.26 at 40 A (8 ZS give 25.2 A), so it needs more hybrids.</li></ul> |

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
| Short comparator (SHORT_N) | SO 2.05 V = 100 A typ, 77–120 A worst; always ≥ 1.56 × the chop level | About 0.5 µs to SHORT_N; then the main board's latch drops DRV_SLEEP_EN, and **sleep takes up to 100 µs** (tSLEEP, p7) | Motor terminals shorted together; a motor lead to BUS+; shoot-through. Drive phase only | **A motor lead to BUS−, or to a frame bonded to it:** that current bypasses both the wheel shunt and the bus shunt |
| Driver VDS OCP, high side | 0.8–1.0 V (p8) across a CSD at 1.8–3.3 mΩ = **about 240–560 A** | After tOCP 4.5 µs. The bridge goes off, nFAULT pulls low (so the main board latches), and it retries every 3 ms (p8, p21) | **A motor lead shorted to BUS−**, eventually; any high-side overcurrent above about 240 A | Anything below about 240 A |
| Driver VDS OCP, low side | 0.8–1.0 V across an IPT at 0.66–1.0 mΩ = about 800–1,500 A | 4.5 µs | Bolted faults only | Practically everything else |
| Driver SP OCP | 0.8–1.0 V on 1 mΩ = 800–1,000 A (p8) | — | Nothing useful | Everything |
| Regen flag (REGEN_N) | 146 A board total (TO SET) | 10 µs RC + 260 ns | Pump-up while rolling downhill; firmware brakes | One wheel regenerating while the other drives (the total masks it) |
| Bus-current sense (REGEN_I − REF_SENSE) | — | Main board's 200 Hz RC | Total board current from the bus | <ul><li>Current that doesn't return through BUS−: a loose BUS− (next row).</li><li>A motor lead to the frame, if the frame isn't BUS−.</li></ul> |
| Firmware loose-BUS− cross-check (to agree with Firmware) | See "A loose BUS− lead" | About 100 ms | A lifted or loose BUS− | Small partial loosening below its threshold. It relies on firmware |
| Firmware dead-rail check (to agree with Firmware) | TEMP, REGEN_I or REF_SENSE under about 0.1 V | ADC rate | A dead LDO, an open R201, a loose BUS+ | — |
| TVS D101 SMDJ30A | 33.3–36.8 V starts; 48.4 V max at 62 A | Instant | Short transients | <ul><li>Sustained pump-up: 8 W steady at most (JKSEMI p1).</li><li>It keeps VM below 47 V only up to about 55 A of clamp current (estimate).</li></ul> |
| Pack fuse / breaker (system) | Per the main spec | Slow | Sustained overcurrent on the pack lead | The loose-BUS− case: total current looks normal |

**For the lead:** the H-bridge report's §4 table says a motor lead shorted to the negative is caught only by the fuse. The high-side VDS OCP does catch it, at about 240 A and up. That report is outside this folder, so I haven't edited it.

## A loose BUS− lead (checker B2)

**What happens:**
- Board GND reaches the pack two ways: through the bus shunt and BUS−, and through the drive cable's **7 GND pins** (2, 4, 8, 11, 14, 17, 21) to the main board's own pack lead.
- If BUS− loosens or lifts, all of this board's motor current comes back through the signal cable: 40 A per wheel continuous, 160 A peak.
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
   - bus lugs with locking hardware (wedge-lock or serrated washers, or a nut with a locking insert) on the REDCUBE terminals;
   - a torque stripe;
   - a "BUS− tight and marked" line in the bring-up checklist.
3. **Bench test** (bring-up step 5, current-limited supply): lift BUS−.
   - **Record:** REGEN_I, REF_SENSE and the ground offset (main-board GND to power-board GND).
   - **Confirm:** the cross-check trips.

## REF_SENSE: what it needs to work (checker re-check, Draft4)

REF_SENSE cancels the ground shift between the boards at DC and low frequency. That rests on four things, and the last three are on the main board and in firmware:

1. **R114 and R115 are taken at U101's pins:** R114 from 3V3_PB at pin 5, and R115 to GND at pin 4 (layout rule 7). Then REF_SENSE copies the INA240's own VS/2 (0.1 % max, SBOS662C p5), and the rail's ±2 % cancels too.
2. **The main board samples REGEN_I and REF_SENSE together, ideally as a differential pair.**
   - Two single-ended reads milliseconds apart cancel only a shift that's steady between them.
   - The ADS7828's differential mode (SBAS181C p11) puts both lines on one channel pair, so the sample itself cancels the shift. It reads 0 to +Vref only, so regen needs a second conversion with the pair reversed.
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
3. **REDCUBE terminals:**
   - The press-fit lands need Würth's drawings; we.online refused the download ("Access Denied").
   - The M6 part number for BUS+ is TO PICK.
   - The parts aren't at LCSC, so JLCPCB fitting is TO CONFIRM.
4. **Footprints TO VERIFY:**
   - **The DRV8701's RGE exposed pad:** our datasheet copy has only TI's generic RGE view (p39).
   - **The CSD18540Q5B land:** SLPS488B §7.2 (p9) gives no land pattern; it points to SLPA005, and §7.3 has only the stencil. Check KiCad's TDSON-8-1 against TI's Q5B land drawing (not in our set). Its pads (1–3 S, 4 G, 5 drain pad) do match the pin map (p1).
   - **The vibration-proof hybrid land (Draft4):** `PowerBoardV1:CP_Panasonic_G16_VibrationProof`.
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
   - **about 3 more ADC channels** for REGEN_I rear and two REF_SENSE lines, preferably differential pairs (checker N2);
   - **the ISENSE RC with this board's 10k** (checker N3): agree it in writing, alongside pin 24 and the precharge.
6. **Inputs while unpowered: CLOSED (Draft3).** Per the lead, the main board's Draft7 ANDs DIR, DRV_SLEEP_EN and PWM with BUS_GOOD, and clamps VREF while the bus is low. So no port input sits high into an unpowered power board. Pointer: the main board's Draft7, on the main-board builder's branch.
7. **The VM ramp** is under 2 V/µs on a hard step even at −50 % DC bias (calcs §7). TDK's DC-bias curve for C3225X7S2A475K wasn't fetched. Scope VM at bench step 5.
   - **The cost (checker N1):** VM now tracks the bus with τ ≈ 31 µs, so SHx ≤ VM + 1.2 V (p5) needs the bus to rise slower than about 38 V/ms while a high side is on. Losing the battery during 140 A of regen into 3.52 mF is about 40 V/ms. That's rare (the contactor's regen diode and brake-on-trip stop it). Scope VM against VBUS during the regen test; if it fails, 1.5 Ω fails the ramp limit at −50 % bias, so the trade-off is real either way.
8. **Estimates:**
   - the CSD hot RDS(on) factor (×1.5);
   - the dead-time model;
   - **IDRIVE has no min or max** in the datasheet (p7–8), so all gate-timing margin rests on typical 150/300 mA;
   - the IPT's 0.66 mΩ is typical (Infineon p4).
9. **The addendum comparison (corrected, S6).**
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
    - Würth REDCUBE (access denied);
    - TDK's NTC (B value from DigiKey, TO VERIFY);
    - TDK's DC-bias curve for the 4.7 µF.
12. **SNSOUT ("at limit")** has no port pin; it goes to test points only.
13. **Vibration-proof capacitors: DECIDED (LEAD CHANGE, Draft3).**
    - The fit is 8 × EEHZS1H221V per wheel (1,250 in stock; 160 for 10 boards).
    - The spec's own EEH-ZU1H221V shows 0 at LCSC (C7182696).
    - What's left is the land (item 4) and the main board's precharge for 7.04 mF (item 14).
14. **The main board's precharge** was sized for 5.3 mF; the two power boards now hold 7.04 mF nominal. **Main-board builder to re-check** the precharge time and resistor energy (calcs §7).
15. **For a V2 port table:** PWM_L (1) faces ISENSE_R (13), and PWM_R (3) faces TEMP (15). That's fine with the 200 Hz filters; note it for V2.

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
- **REGEN_I and REF_SENSE:** sample them together, ideally as a differential pair, and zero at PWM 0 every time (section "REF_SENSE: what it needs to work").

## DRV8701E supply

- **In stock:** DRV8701ERGER, C90964, 8,985 (2026-12-23).
- **Stocked equivalent:** DRV8701PRGER (C114178, 7,842). Same pinout; pins 14/15 become IN2/IN1.
  - **What changes:** keeping the PWM/DIR port needs IN1 = NAND(PWM, ¬DIR) and IN2 = NAND(PWM, DIR): a 74LVC2G00 plus an inverter. The checker confirmed this against Table 2 (p14).
  - **What doesn't:** with PWM low, (1, 1) still brakes.

## BOM per board

Stock is quoted from `Exports/PowerBoardV1-Draft4-2026-12-23-bom-lcsc-stock.tsv` (read 2026-12-23 from LCSC's product API). Five robots take 10 boards.

| Part | LCSC | Stock | Qty | Note |
|---|---|---|---|---|
| DRV8701ERGER | C90964 | 8,985 | 2 | Alternative: DRV8701PRGER C114178 (7,842) |
| CSD18540Q5B (high side, A2) | C86513 | 445 | 4 | — |
| IPT007N06N (low side, A2) | C122552 | 2,016 | 4 | — |
| CSS2H-2512R-1L00F, 1 mΩ 5 W | C4175647 | 2,007 | 5 | 2 wheel shunts plus 3 bus shunts |
| INA240A1PWR | C93965 | 1,468 | 1 | — |
| TLV7021DBVR | C2860939 | 16,914 | 3 | — |
| TPS7A4001DGNR | C55006 | 3,857 | 1 | — |
| SN74LVC1G07DBVR | C7829 | 38,360 | 3 | NFAULT_N, SHORT_N, REGEN_N (D4: 2 more) |
| **SMDJ30A (JKSEMI)** | C5267378 | 5,050 | 1 | Second source: Jingdao C438162 (2,885). MDD C2994123: **0** |
| **EEHZS1H221V, 220 µF 50 V hybrid, vibration-proof** (LEAD CHANGE) | C454279 | 1,250 | 16 | 160 for 10 boards. Noted alternative: EEH-ZU1H221P C6843593 (185; standard). ZU …221V: **0** (C7182696) |
| 4.7 µF 100 V X7S 1210 | C694475 | 998 | 19 | 190 for 10 boards. Alternative: C329955 (403) |
| 100 nF 100 V 0603 | C15725 | 345,150 | 20 | Plus C110 DNP |
| 1 µF 50 V 0603 | C15849 | 340,150 | 8 | — |
| 10 µF 25 V 0805 | C15850 | 1,811,040 | 2 | — |
| 10 nF / 1 nF / 100 pF 0603 | C1589 / C1588 / C14858 | 704,950 / 57,150 / 1,806,000 | 2 / 2 / 2 | — |
| NTCG163JF103FT1S | C406719 | 40,890 | 1 | — |
| Micro-Fit 3.0 2×12, 43045-2412 | C503479 | 261 | 1 | Right-angle 43045-2400: C277384 |
| **10k 0.1 % 25 ppm thin film** (REF_SENSE divider, R104) | C95204 | 368,120 | 3 | — |
| **5k 0.1 % 50 ppm thin film** (R116, D4) | C862232 | 159,000 | 1 | Yageo RT0603BRE075KL |
| **2.2 Ω 1206** (VM) | C17947 | 1,600 | 2 | — |
| **10 Ω 0603 1 %** (Kelvin averaging) | C22859 | 174,120 | 6 | — |
| Other 0603 resistors (0 Ω, 100 Ω, 1k, 4.7k, 10k, 22k, 39k, 68k, 100k, 180k) | C21189, C22775, C21190, C23162, C25804, C31850, C23153, C23231, C25803, C22827 | all ≥ 23,400 | 45 | — |
| REDCUBE M5 (7460305) ×5, M6 (TO PICK) ×1 | not at LCSC | — | 6 | JLCPCB fitting TO CONFIRM |
| Net ties | copper | — | 10 | NT101–NT106 (D4), NT401/402, NT501/502 |
| **DNP** | — | — | 0 | 4 × gate–source C, 1 × lower clamp, C110 (D4) |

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
   - GHx with SHx as a pair through the 0 Ω.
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
    - The heatsink underneath on a 1 mm insulating gap pad. After assembly, meter from the heatsink to the bus and to each motor terminal.
    - The NTC goes beside the high sides.
13. **Mechanical:**
    - About 100 × 100 mm.
    - **Draft3:** the 16 vibration-proof hybrids (about 12 × 12 mm each with spacing, 16.8 mm tall) take about 23 % of the board, all on top.
      - Check the fit early.
      - If they don't fit, grow the board or place some beyond the heatsink's footprint.
      - The supportive-terminal pads are drawn (Panasonic size G); confirm G vs G16 with Panasonic before fab (open item 4).
      - Keep the 8 symmetric about the half-bridges, or check capacitor temperature in the heat run: the nearest ones carry more ripple (checker).
    - 4 + 2 M3 holes, with no copper within 3 mm.
14. **Terminals:**
    - **BUS+ is M6 and BUS− is M5**, so they can't be swapped.
    - Motor pairs silkscreened "L M+ / L M−" and "R M+ / R M−", with red and black dots (colored, not keyed).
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

- **ERC:** 0 errors, 0 warnings, with KiCad 10.0.6 headless and every severity on.
- **Netlist check:** 0 problems.
  - **Design vs netlist:** all 197 parts (6 DNP), 91 nets.
  - **The port:** the 24-pin table, read from the spec file (pin 24 REF_SENSE).
  - **Inputs and drivers:** each input has a series R and a pull-down; the DRV8701 pins have their pull-downs.
  - **Open-drain outputs:** they touch only open-drain pins of parts with a specified Ioff (the SN74LVC1G07; D4).
  - **Analog outputs:** ≥ 4.7k in series and a 9–20k source.
  - **Bus-shunt taps:** averaged, each 10 Ω reaching its rail through its own net tie (D4).
  - **REF_SENSE:** from an equal divider across the INA240's supply, with a source equal to REGEN_I's within 0.1 %, all 0.1 % parts (D4).
  - **Mutation tests (D4):** a TLV7021 on SHORT_N, R116 back to 4.7k 1 %, a tie replaced by a resistor, and R104 or R114 at 1 % each make the check fail.
- **Not yet checked:** a checker glance at Draft4 (the re-check asked for one on R1), layout, and the bench.
