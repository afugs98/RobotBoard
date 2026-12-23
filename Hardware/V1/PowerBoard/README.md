# Robot power board V1, Draft1 (DRAFT, not for fab)

*Board builder, ElectricalTeam, 2026-12-23. Schematic only; no layout yet. Built from `DesignSpec-PowerBoard-Draft.md` (6dad423) and the drive-port table in `../DesignSpec-V1-Draft.md`, "Draft 7 changes". Two identical boards are fitted, front and rear; each drives one axle's left and right wheels.*

**Where it stands:** every block in the spec is drawn. ERC is clean (0 errors, 0 warnings). The netlist check passes (0 problems). Five builder changes are listed below, each with a reason. Nothing was installed, ordered or signed up for.

## How to regenerate and check

All headless. The KiCad app is never opened.

```
cd Hardware/V1/PowerBoard
python3 Scripts/build_schematic.py                      # writes PowerBoardV1.kicad_pro and the 6 sheets
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$K sch erc --severity-all -o <out>-erc.rpt PowerBoardV1.kicad_sch
$K sch export netlist --format kicadsexpr -o <out>.net PowerBoardV1.kicad_sch
python3 Scripts/check_netlist.py <out>.net              # design vs netlist, port table, pulls, series R, open drain
python3 Scripts/design_calcs.py                         # losses, thresholds, VREF, gate timing, charge pump
python3 Scripts/bom_stock.py <out>-bom-lcsc-stock.tsv   # grouped BOM + live LCSC stock
$K sch export pdf -o <out>-schematic.pdf PowerBoardV1.kicad_sch
```

- `Scripts/` holds copies of the main board's `sexpr.py`, `libquery.py`, `build_schematic.py` and `check_netlist.py`, adapted here. The main board's files are untouched.
- The DRV8701E isn't in KiCad's stock libraries. The builder draws it as a project symbol (`PowerBoardV1.kicad_sym`), with pins from TI's datasheet (SLVSCX5B p3–4).

**Exports** (`Exports/`, dated, never overwritten):

| File | What |
|---|---|
| `PowerBoardV1-Draft1-2026-12-23-schematic.pdf` | All 7 pages |
| `PowerBoardV1-Draft1-2026-12-23-erc.rpt` | ERC report |
| `PowerBoardV1-Draft1-2026-12-23.net` | Netlist |
| `PowerBoardV1-Draft1-2026-12-23-netcheck.txt` | `check_netlist.py` output |
| `PowerBoardV1-Draft1-2026-12-23-calcs.txt` | `design_calcs.py` output |
| `PowerBoardV1-Draft1-2026-12-23-bom-lcsc-stock.tsv` | BOM with LCSC stock on the day |

## The blocks

Reference designators are numbered by sheet: R4xx is on sheet 4, and so on. The `Role` field on each symbol is the name used here.

| # | Block (spec) | Sheet | What's drawn |
|---|---|---|---|
| 1 | Bus input | 1 | <ul><li>**Terminals:** BUS+ and BUS− (J101, J102), Würth REDCUBE M5 press-fit 7460305; footprint is a placeholder.</li><li>**Ceramics:** 4 × 4.7 µF 100 V plus 100 nF.</li><li>**Clamps:** SMDJ33A TVS (D101), and a DNP footprint for a lower clamp (D102).</li><li>**On the sheet:** the 47 V "TO DECIDE" note.</li></ul> |
| 2 | Bulk | 4, 5 | <ul><li>**Bulk:** 6 × 220 µF 50 V hybrid per wheel (EEH-ZU1H221P).</li><li>**Ceramics:** 2 × 4.7 µF 100 V plus 100 nF at each half-bridge.</li></ul> |
| 3 | Driver | 4, 5 | <ul><li>**The part:** a DRV8701ERGER per wheel.</li><li>**VM:** 1 Ω (1206) from the bus, with 2 × 4.7 µF plus 100 nF.</li><li>**IDRIVE:** 68 kΩ to AVDD (150/300 mA).</li><li>**The datasheet's own caps:** VCP 1 µF to VM, CPH–CPL 100 nF 100 V, AVDD 1 µF, DVDD 1 µF.</li><li>**Inputs:** EN = PWM_x and PH = DIR_x, each through 1 kΩ with a 10 kΩ pull-down. nSLEEP = DRV_SLEEP_EN, shared, 1 kΩ plus 10 kΩ pull-down (sheet 3).</li><li>**nFAULT:** both wire-ORed locally (10 kΩ pull-up to the local rail), then an Ioff open-drain buffer to NFAULT_N.</li><li>**SNSOUT ("at limit"):** 10 kΩ pull-up and a test point. The port has no spare pin.</li></ul> |
| 4 | FETs | 4, 5 | <ul><li>**High side:** 2 × CSD18540Q5B per wheel, each with a 0 Ω gate footprint.</li><li>**Low side:** 2 × IPT007N06N, each with a DNP gate–source C (≤ 10 nF) and no gate resistor.</li></ul> |
| 5 | Current sense | 4, 5 | <ul><li>**The shunt:** 1 mΩ CSS2H-2512R-1L00F in the low-side return.</li><li>**Kelvin sensing:** net ties to SP and SN, plus 1 nF across SP–SN (as TIDA-00620).</li><li>**SO:** to ISENSE_x through 1 kΩ, and to the short comparator.</li><li>**VREF_x:** a 100 kΩ pull-down on the port side, then 10 kΩ / 1 µF at the driver.</li><li>**On the sheet:** the "DAC starts at 0 V" note.</li></ul> |
| 6 | Short comparator | 4, 5 | <ul><li>**The part:** one TLV7021 per wheel (260 ns, open drain), reading SO halved (4.7k/4.7k, 100 pF).</li><li>**Threshold:** SC_TH, about 1.03 V (sheet 2), which is SO = 2.05 V, about 100 A. TO SET.</li><li>**Output:** wire-ORed to SHORT_N.</li></ul> |
| 7 | Bus-current sense | 1 | <ul><li>**The shunt:** 3 × 1 mΩ in parallel in BUS− (0.333 mΩ), with Kelvin taps on the middle one.</li><li>**The amplifier:** INA240A1 (20 V/V), reference at VS/2 (REF1 to VS, REF2 to GND). Its output goes through 1 kΩ to REGEN_I.</li><li>**The flag:** a TLV7021 at about 146 A of regen (TO SET), open drain to REGEN_N.</li><li>**On the sheet:** the pump-up note.</li></ul> |
| 8 | Local logic rail | 2 | <ul><li>**The part:** a TPS7A4001 (100 V input), giving 3.28 V. Bus → 100 Ω → 4.7 µF → LDO → 10 µF.</li><li>**What it feeds:** only what's on this board; it comes from the bus and nothing else.</li><li>**The rule it serves:** every port input has a series R and a pull-down; every output is open drain (Ioff-safe parts) or analog through 1 kΩ.</li></ul> |
| 9 | Temperature | 2 | <ul><li>**The NTC:** 10 kΩ NTCG163JF103FT1S to GND, with 10 kΩ from the local rail and 100 nF.</li><li>**Output:** 1 kΩ to TEMP.</li><li>**Placement:** beside the high-side FETs.</li></ul> |
| 10 | Motor terminals | 4, 5 | <ul><li>**Per wheel:** M+ (SH1) and M− (SH2), REDCUBE M5, labeled J_M+_L, J_M−_L, J_M+_R and J_M−_R.</li><li>**On the sheet:** "A wheel wired backwards makes a side fight".</li></ul> |
| 11 | Drive port | 3 | <ul><li>**The part:** Micro-Fit 3.0, 2×12, 43045-2412.</li><li>**The pinout:** exactly the table; `check_netlist.py` reads it from the main spec file itself.</li><li>**Special pins:** BOARD_PRESENT_N (23) is tied to GND; MDDS_TX (22) is NC.</li></ul> |
| 12 | Mechanical | 6 | <ul><li>**Holes:** 4 × M3 at the corners and 2 × M3 beside the FET row, all non-plated.</li><li>**Test points:** 14, on the key nets.</li></ul> |

## Assumptions (marked "ASSUMED A<n>" on the sheets)

| Id | Assumed | Where | If the Owner answers differently |
|---|---|---|---|
| **A1** (N1) | Split: main board plus two identical power boards, on locking cables | Root, sheet 1 | **One board:** these sheets drop into the main board almost as they are. The port, its series resistors and pull-downs go; the main board drives EN, PH, nSLEEP and VREF directly. The local LDO can go if the main board has a bus-derived rail. Both bus shunts and the INA240 stay. |
| **A2** (H2) | CSD18540Q5B high side, IPT007N06N low side | Sheets 4, 5 (Q4xx, Q5xx) | <ul><li>**All IPT007N06N:** swap the high-side part; same 0 Ω footprints. About 3–4 W more per wheel (addendum D); 68 kΩ IDRIVE still needed. The charge-pump margin falls to about ×1.2 at the 38 kHz chop rate (datasheet-check note §1.5).</li><li>**TO-220:** a different board; through-hole footprints and a bigger heatsink.</li></ul> |
| **A3** (H1) | Bought finned heatsink about 100×100×25 mm under each board | Sheet 6 | **A plate, or a bigger heatsink:** the board outline and hole pattern follow the heatsink, and a bigger one means a bigger board. The schematic doesn't change. |
| **A5** (N2) | 40 A continuous, 60 A limit per wheel | Sheets 1, 4, 5 | <ul><li>**A higher limit:** VREF is set by the main board's DAC, up to about 72 A typical at 1.5 V. The short threshold (SC_TH, R207/R208) and the regen flag (R105/R106) are then re-set.</li><li>**Lower currents:** the 1 mΩ shunts could rise toward 2 mΩ for better limit accuracy.</li></ul> |

The Owner's H1 answer also decides the hot-day temperature that the shunt and capacitor derating are checked against (open items 6 and 7).

## Builder changes from the spec (BUILDER CHANGE)

1. **The bus-current shunt is three 1 mΩ CSS2H-2512R-1L00F in parallel (0.333 mΩ), not a single 0.1–0.25 mΩ part.**
   - **Why:** the 0.3 mΩ CSS2H-2512R-L300F has no LCSC listing we could find, and the 0.5 mΩ L500F (C2073667) shows 0 in stock. The same 1 mΩ part as the wheel shunts is in stock (2,011), so the BOM shrinks.
   - **Loss:** 0.71 W per resistor at 80 A, and 2.8 W each at 160 A peaks; each is rated 5 W.
   - **Sensing:** the Kelvin taps sit on the middle resistor, so the layout must keep the three symmetric.
2. **SO is not wired to the VREF network.**
   - **The spec says:** "SO output: to the port as ISENSE …, to the short comparator, and to the VREF network."
   - **Why not:** tying the amplifier output into VREF would make the chopping threshold follow the motor current, which defeats the limit.
   - **What it does instead:** SO goes to ISENSE (1 kΩ) and the comparator. VREF comes only from the port through its RC.
   - *If the spec meant something else (for example, a test point near the VREF RC), it's a one-line change.*
3. **The short comparator reads SO halved (4.7k/4.7k) against about 1.03 V, rather than SO against 2.0 V.**
   - **Why:** the comparator runs from the local 3.3 V rail, and its common-mode range ends at VCC + 0.1 V (TLV7021 p7). SO can swing to AVDD (about 4.8 V) in a fault, which would leave the comparator's input range. Halved, it stays at 2.6 V or below.
   - The trip point is still SO = 2.05 V, which is about 100 A (TO SET).
4. **nFAULT goes out through an SN74LVC1G07 open-drain buffer (Ioff-specified) instead of straight from the two driver pins.**
   - **Why:** the DRV8701 doesn't specify how nFAULT behaves unpowered. The main board's pull-up on NFAULT_N must never load a power board whose bus is off. The buffer's Ioff spec covers that (SN74LVC1G07 p1, p6).
   - The buffer adds about 4 ns of delay. It's a builder addition, not a deviation from any stated value.
5. **The VREF pull-down (100 kΩ) sits on the port side of the 10 kΩ RC, not at the driver pin.**
   - **Why:** at the driver pin, a pull-down would divide the DAC's voltage (10k against 100k is 9 %). On the port side it loads only the DAC (15 µA at 1.5 V).
   - A loose cable still pulls VREF to 0 V through 110 kΩ.

**Choices the spec left open:**
- **The local rail is 3.3 V,** not 5 V, so TEMP and REGEN_I stay inside a 3.3 V ADC on the main board.
- **The regen threshold is about 146 A for the board.** The firmware deceleration limit is "about 60 A", which we read as per wheel: two wheels make 120 A, and 146 A is 21 % above it. If it's 60 A per board, change R105 from 39k to 22k (about 92 A).
- **The SMDJ33A is MDD's (C2994125),** because Littelfuse's (C224074) shows 0 in stock.

## Open items

1. **TO DECIDE: keeping the bus under the DRV8701's 47 V.**
   - SMDJ33A clamps at 53.3 V at 56.3 A (Littelfuse SMDJ p2). An SMDJ30A still reaches 48.4 V at 62 A.
   - D102 is a DNP footprint only. A brake chopper or an active clamp is the likely answer; decide after the bench.
   - Until then, bench step 5 stops at 40 V on the bus.
2. **REDCUBE terminals.**
   - The footprint is a placeholder (an M5 plated hole with vias). The press-fit land for 7460305 needs Würth's drawing, and **we.online's datasheet server refused the download** ("Access Denied"); we didn't work around it.
   - The part isn't on LCSC either, so JLCPCB's fitting is TO CONFIRM (global sourcing, or the Owner supplies them).
3. **Ground loop through the drive cable (a system item for the lead; estimate).**
   - The main board's GND reaches the pack on its own lead. Each power board's GND also reaches the pack, through BUS−. So the 8 cable GND pins sit in parallel with each power board's BUS− lead.
   - **With guessed lead resistances** (BUS− lead 1.5 mΩ, the cable's 8 GND contacts about 6.6 mΩ together, the main board's pack lead about 5 mΩ), about 10 % of the bus current returns through the signal cable: roughly 9 A at 80 A. That's about 1.1 A per contact, within Micro-Fit ratings.
   - **What it costs:** a ground offset of tens of mV between the boards, and REGEN_I reading about 10 % low, because that current bypasses the bus shunt.
   - **Options:**
     - a star point at the pack for all negative leads, with short, heavy BUS− leads;
     - measure the offset at the bench;
     - for V2, differential or isolated signalling.

   Nothing on this board is changed for it yet.
4. **Footprints TO VERIFY before layout:**
   - the DRV8701's RGE exposed pad (we used KiCad's RGE0024H, 2.7 mm; TI's mechanical page didn't extract);
   - the CSD18540Q5B on KiCad's TDSON-8-1 (Infineon SuperSO8) land, against TI's "Q5B recommended PCB pattern" (SLPS488B p9);
   - the hybrid capacitors on a 10×14.3 land; the ZU part is 10 × 16.8 mm.
5. **Molex pin numbering.**
   - KiCad's footprint numbers row 1 as 1–12 and row 2 as 13–24, which is Molex's circuit numbering. The table is applied by pin number.
   - **The main board's builder must use the same footprint family and numbering**, or the cable swaps pins. To agree with them.
6. **Shunt derating.**
   - At 60 A for seconds, each wheel shunt takes 3.6 W at 100 % duty (1.8 W at 50 %) against 5 W at a 70 °C terminal.
   - On a board running at 86–104 °C (addendum A), the derating curve may cut that rating; check it with Bourns' curve before layout.
7. **Bulk ripple.**
   - 6 × EEH-ZU1H221P per wheel at about 5.2 A each (report §3; we didn't get Panasonic's datasheet) against about 20 A RMS of ripple.
   - **The stocked alternate EEHZS1H221V** (1,250 in stock) is a lower-ripple series. Using it may need 8 per wheel; that needs its datasheet.
8. **A figure to correct in the addendum.**
   - Appendices A and D give about 0.4 W per wheel in the 1 mΩ shunt. At 40 A and 50 % duty it's 0.8 W (1.6 W at 100 %); 0.4 W was the 0.5 mΩ figure.
   - With our datasheet-based re-run, the per-wheel total is **7.4–7.7 W** against the addendum's 7.3–7.6 W, so the conclusion doesn't move (design_calcs §1).
9. **Thresholds TO SET on the bench:**
   - the short trip (R207/R208), and the comparator filter (C409/C509, 100 pF);
   - the regen flag (R105/R106);
   - the VREF/DAC trim, which firmware does against the measured VOFF.
10. **Inputs while this board is unpowered.**
    - **DIR:** the main board can hold DIR high from the TCA9535 while the bus is off, so up to about 3.3 mA flows through 1 kΩ into an unpowered driver's PH pin. The DRV8701 rates its control pins −0.3 to 5.75 V referenced to GND (p5) but doesn't say whether unpowered pins clamp.
    - **The other lines:** PWM and DRV_SLEEP_EN are low whenever the contactor is open (main spec item 9).
    - **Fix:** ask Firmware and the main board to idle DIR low while the bus is down. Otherwise accept the 3.3 mA, or raise the series R to 4.7 kΩ (PH still sees 2.1 V).
11. **ISENSE can reach about AVDD (4.8 V) in a fault.** The 1 kΩ limits the current; the main board's ADC input must clamp or tolerate it (main spec item 12).
12. **VM ramp.**
    - The DRV8701 allows 2 V/µs at most on VM (p5). The 1 Ω and 9.5 µF filter (9.5 µs) would let a hard 29 V step through at about 3 V/µs.
    - The precharge makes the bus rise over seconds, so this holds only with the precharge working. Scope it at bench step 5.
13. **Estimates in the loss sums.**
    - The CSD18540Q5B's hot RDS(on) factor (×1.5) is ours; the datasheet gives it only as a curve.
    - The dead-time model (0.79 µs per period) is a constant-current estimate.
    - The real handshake threshold isn't specified (datasheet-check note §1.3). Bench.
14. **Datasheets not obtained:**
    - **Würth REDCUBE 7460305:** access denied by we-online.com.
    - **Littelfuse's own SMDJ PDF:** access denied; we used Farnell's copy of the same Littelfuse datasheet.
    - **Panasonic EEH-ZU:** only a product-introduction PDF turned up; it isn't a datasheet, so we didn't keep it.
    - **TDK NTCG163JF103FT1S:** not found as a direct PDF. Its B25/85 = 3435 K is from DigiKey's listing; LCSC lists 3380 K, which is B25/50.
15. **Spec item not possible as written:** SNSOUT ("at limit") can't reach the main board, because all 24 port pins are allocated. It goes to test points TP605/TP606. Adding it needs a port change on both boards.

## DRV8701E supply

- **Stock today:** the DRV8701E is **in stock: DRV8701ERGER C90964, 8,985** (2026-12-23). The H-bridge report's "out of stock" came from a search snippet; it isn't true today.
- **Stocked equivalent: the DRV8701PRGER (C114178, 7,842 in stock).** It's the same die and the same pinout; only pins 14 and 15 change, from EN/PH to IN2/IN1. What would change:
  - **Gates:** keeping our PWM/DIR port needs two gates per wheel, IN1 = NAND(PWM, ¬DIR) and IN2 = NAND(PWM, DIR): a 74LVC2G00 plus an inverter, from the local rail.
  - **With PWM low:** (1, 1) brakes, the same as the E with EN low.
  - **A loose cable** still means asleep (nSLEEP pull-down).
  - **No other changes:** gain, current limit, IDRIVE and charge pump are identical (datasheet-check note §1.2).
- **No other part** is a near equivalent. The DRV8706-Q1 has a 40 V abs max and no built-in chopper.

## BOM per board (LCSC stock read 2026-12-23 from LCSC's product API)

Quantities are per board. Five robots take 10 boards. Nothing is out of stock for 10 boards except the REDCUBE terminals (not at LCSC) and the parts we replaced. The full list with designators is in `Exports/PowerBoardV1-Draft1-2026-12-23-bom-lcsc-stock.tsv`.

| Part | LCSC | Stock | Qty | Note |
|---|---|---|---|---|
| DRV8701ERGER | C90964 | 8,985 | 2 | Alternative: DRV8701PRGER C114178 (7,842) |
| CSD18540Q5B (high side, A2) | C86513 | 445 | 4 | 40 for 10 boards: fine, but the thinnest stock of the semiconductors |
| IPT007N06N (low side, A2) | C122552 | 2,016 | 4 | |
| CSS2H-2512R-1L00F, 1 mΩ 5 W | C4175647 | 2,011 | 5 | 2 wheel shunts plus 3 bus shunts |
| INA240A1PWR | C93965 | 1,468 | 1 | |
| TLV7021DBVR | C2860939 | 16,914 | 3 | |
| TPS7A4001DGNR | C55006 | 3,867 | 1 | |
| SN74LVC1G07DBVR | C7829 | 38,360 | 1 | |
| SMDJ33A (MDD) | C2994125 | 520 | 1 | **Littelfuse C224074: 0 in stock** |
| EEH-ZU1H221P, 220 µF 50 V hybrid | C6843593 | 185 | 12 | 120 for 10 boards: just covered. Alternative: EEHZS1H221V C454279 (1,250; see open item 7) |
| 4.7 µF 100 V X7S 1210 | C694475 | 998 | 17 | Alternative: C329955 (403) |
| 100 nF 100 V X7R 0603 | C15725 | 345,650 | 18 | |
| 1 µF 50 V 0603 | C15849 | 340,200 | 8 | |
| 10 µF 25 V 0805 | C15850 | 1,811,100 | 1 | |
| 10 nF / 1 nF / 100 pF 0603 | C1589 / C1588 / C14858 | 705,000 / 57,150 / 1,806,100 | 1 / 2 / 2 | |
| NTCG163JF103FT1S, 10 kΩ NTC | C406719 | 40,890 | 1 | |
| Micro-Fit 3.0, 2×12 vertical, 43045-2412 | C503479 | 261 | 1 | Right-angle 43045-2400: C277384 (686) |
| Resistors, 0603 1 % (0 Ω, 100 Ω, 1k, 4.7k, 10k, 22k, 39k, 68k, 100k, 180k) | C21189, C22775, C21190, C23162, C25804, C31850, C23153, C23231, C25803, C22827 | all ≥ 23,400 | 39 | |
| 1 Ω 1206 | C17928 | 39,500 | 2 | |
| REDCUBE WP-BUTR M5 press-fit, Würth 7460305 | not found at LCSC | — | 6 | JLCPCB fitting TO CONFIRM |
| **DNP:** 4 × gate–source C (≤ 10 nF), 1 × lower clamp | — | — | 0 | Footprints only |

- **Out of stock at LCSC today:** Littelfuse SMDJ33A (C224074, 0; replaced by MDD's), CSS2H-2512R-L500F (C2073667, 0; not used), CSS2H-2512R-1L00FE (C2093666, 0; not used; the F suffix is used).
- **How stock was read:** with LCSC's public product-detail endpoint. Their search endpoint answered 403 to automated requests, so the C-numbers came from web search and were confirmed by model name on each detail page.

## Layout rules (for the next step)

**Start point:** TI's TIDA-00620 reference design and its layout notes (design guide TIDUAW3 §9.5 and §4, p9, p14, p53) are the starting point. It's a reference, not proof: it ran only 10 s bursts, from cold, without a heatsink.

1. **Stack-up and copper:**
   - 4 layers with 2 oz outer copper (JLCPCB's multilayer limit).
   - VBUS, GND and each SH node as wide pours, repeated on the inner layers with many vias. 40 A needs about 16 mm of 2 oz copper for a 20 °C rise (report §3, IPC-2221 estimate).
   - Soldered bus bars stay an option.
2. **Power loops:**
   - Each half-bridge's ceramics (2 × 4.7 µF plus 100 nF) go right at the high-side drain and the low-side source, keeping the high-frequency loop small.
   - The bulk hybrids go as close to the bridges as they fit, on the high-side drain side (TIDA-00620 p9, p14).
3. **Gate loops tight:**
   - Route GHx and SHx as a pair, from the driver to each high-side FET, through its 0 Ω.
   - Route GLx with its return (LSS, the low-side source) as a pair.
   - Keep the low-side source-to-driver ground loop short: SHx may only swing to −2 V for 10 µs (DRV8701 p5), and the body diode already takes about 1 V of that.
4. **Kelvin sensing:**
   - SP and SN leave each 1 mΩ shunt's pads through the net ties (NT4xx, NT5xx), run as a pair to the driver, with the 1 nF at the driver pins.
   - The bus shunt's taps come off RS_BUS2 (the middle one, NT101/NT102) as a pair to the INA240.
   - Lay the three bus shunts out symmetrically, so they share current.
   - Keep the shunts in a large GND pour, away from the switch nodes (TIDA-00620 §4).
5. **The driver:**
   - PowerPAD to the GND plane with vias.
   - The VM 1 Ω and its caps, the VCP, CPH–CPL, AVDD and DVDD caps, and the IDRIVE resistor all at their pins.
   - Keep the driver out of the FETs' hot copper: at about 0.5–0.8 W it already runs 20–28 K above its board (datasheet-check note §1.10).
6. **Analog:**
   - Keep SO, VREF_F, SC_IN, REGEN_I_LOC and the thresholds away from SHx and the gate traces.
   - The VREF 1 µF and the comparators go next to their driver.
7. **Bus input:** the TVS and the four 4.7 µF go at the BUS+/BUS− terminals. The LDO's 100 Ω and 4.7 µF go there too.
8. **The port and its logic:** the Micro-Fit and the local 3.3 V parts go on the quiet edge, away from the switch nodes.
9. **Thermal:**
   - The FETs sit on top, with many thermal vias under each, filled or tented (addendum A).
   - The heatsink (A3) sits underneath on a 1 mm insulating gap pad, so the bottom copper under it carries drain potential.
   - After assembly, meter from the heatsink to the bus and to each motor terminal.
   - The NTC (TH201) goes beside the high-side FETs.
10. **Mechanical:**
    - About 100 × 100 mm (A3).
    - 4 × M3 at the corners, plus 2 × M3 beside the FET row to clamp the pad evenly.
    - No copper within 3 mm of any hole.
11. **Terminals:**
    - The REDCUBE M5 lands follow Würth's press-fit guide (still to get).
    - Silkscreen each wheel's pair as "L M+ / L M−" and "R M+ / R M−".
    - Color dots (red +, black −) and a key, because a wheel wired backwards makes a side fight.
12. **Test points:** the 14 test points stay reachable with the heatsink fitted.

## What's checked

- **ERC:** 0 errors, 0 warnings, with KiCad 10.0.6 headless and every severity on (`-erc.rpt`).
  - The builder's ignored-check list is KiCad's default (single global labels, four-way joins, SPICE, footprint filters), as on the main board.
  - Power-only nets fed through resistors or terminals carry PWR_FLAGs: VBUS, GND, BUS_NEG, LDO_IN, VM_L and VM_R.
- **Netlist check** (`-netcheck.txt`): 0 problems.
  - **Pin by pin:** all 163 parts, against design.py.
  - **The port:** the 24-pin table, read from `../DesignSpec-V1-Draft.md` itself.
  - **The inputs:** PWM, DIR, DRV_SLEEP_EN and VREF each go through exactly one series R to a pull-down and the right DRV8701 pin.
  - **The drivers:** every nSLEEP, EN and PH has a pull-down, 10k on nSLEEP and EN.
  - **The outputs:** NFAULT_N, SHORT_N and REGEN_N touch only open-drain output pins of Ioff-safe parts, with no pull-up here. ISENSE, TEMP and REGEN_I each pass through exactly one series R.
  - **The checker itself:** we broke a copied netlist twice (renamed PWM_L; changed the buffer's output pin type) and it failed both times.
- **Not yet checked:** an independent checker review (the team's checker reads it next), and anything at the bench.
