# Coil-chain FET for Q703, Q727, Q704, Q729

*Parts researcher, ElectricalTeam, 2026-12-28. Stock was read about 9:50 am Mountain from JLCPCB's parts API (`stockCount`, `componentLibraryType`) and LCSC's product JSON (`wmsc.lcsc.com/ftps/wm/product/detail?productCode=C…`, `stockNumber`, `smtLabel`). Datasheet values were read from the PDFs in `../Datasheets/` with `pdftotext`. "p." means the PDF page. Nothing was installed or run except curl, pdftotext and small Python filters.*

## Bottom line

- **Only two parts meet every must-have, and neither is in stock at JLCPCB.** They are Diodes **DMN62D0U** and its sibling **DMN62D2U**. DMN62D0U-7 (C151421) shows 3 at JLCPCB and 0 at LCSC. DMN62D0U-13 (C156342) shows 5 and 0. DMN62D2U-7 (C26229904) shows 0.
- **The best stocked part fails one must-have.** Nexperia **NX138BK** (C551588, 4,863 at JLCPCB) is rated 5 Ω max at VGS = 2.5 V. The rule is ≤ 3 Ω. Using it needs a waiver from the lead or Wags.
- **No part meets the ≤ 0.5 Ω preference.** I found no 60 V SOT-23 part with a max RDS(on) at 2.5 V under 0.5 Ω that also meets VDS ≥ 60 V and VGS(th) ≤ 1.5 V. The one that claims it (Winsok WST6066A) is rejected below.
- **All candidates share one footprint:** SOT-23 with G = 1, S = 2, D = 3. The schematic and layout can go ahead now. The part choice can wait until the BOM is ordered.

## Candidates

| | **Diodes DMN62D0U-7** (pick on spec) | Diodes DMN62D2U-7 (same-maker alternate) | Nexperia NX138BKR (stocked fallback, needs waiver) |
|---|---|---|---|
| VDS max | 60 V (p.2) | 60 V (p.2) | 60 V (p.3) |
| VGS max | ±20 V (p.2) | ±20 V (p.2) | ±20 V (p.3) |
| VGS(th) | 0.5–1.0 V @ 250 µA (p.2) | 0.5–1.0 V @ 250 µA (p.2) | 0.5–1.5 V @ 250 µA (p.7) |
| RDS(on) max @ 2.5 V | **2.5 Ω** @ 50 mA (p.2) | **2.5 Ω** @ 50 mA (p.2) | **5 Ω** @ 75 mA (p.7): fails ≤ 3 Ω |
| RDS(on) max @ 1.8 V | 3.0 Ω @ 50 mA (p.2) | 4.0 Ω @ 50 mA (p.2) | not specified |
| IDSS @ 25 °C | 1.0 µA @ 60 V (p.2) | 1.0 µA @ 60 V (p.2) | 1 µA @ 60 V (p.7) |
| IDSS hot | UNCONFIRMED: not in the datasheet | UNCONFIRMED: not in the datasheet | UNCONFIRMED: not in the datasheet |
| Pinout | G-S-D. The top view (p.1) shows G bottom-left, S bottom-right and D at the top. That is pins 1/2/3 by standard SOT-23 numbering, but the pins aren't numbered in the drawing. | Same SOT23 drawing (p.1) | Pin 1 G, 2 S, 3 D (p.2, Table 2) |
| Gate ESD diode | Yes, 1 kV (p.1) | Yes (p.1) | (not checked) |
| LCSC code, JLC type | C151421, Extended | C26229904, Extended | C551588, Extended |
| JLCPCB stock, 2026-12-28 | 3 (and 5 of the -13 reel, C156342) | 0. JLCPCB lists it with a 441-piece minimum at $0.0205, which looks like a pre-order. Lead time UNCONFIRMED. | 4,863 |
| LCSC stock, 2026-12-28 | 0 (C151421), 0 (C156342) | No LCSC listing returned. The Q version (C19949906) shows 0. | 4,860 |
| Price | JLCPCB $0.3633 for 1. LCSC $0.3653 at 5. | JLCPCB $0.0205 (441 minimum) | LCSC $0.0315 at 20 |
| Status | No NRND notice. Datasheet DS38023 Rev. 3-2, March 2025. | No NRND notice. DS44892 Rev. 3-2, 2025. Diodes names it as the replacement for DMN61D9U. | Datasheet dated 29 January 2016. Status not checked (nexperia.com returned 403). |

## Notes

1. **Relay coil current.** The brief's 8–10 mA fits the high-sensitivity **G5V-2-H1** DC24: 8.33 mA and 2,880 Ω. The standard **G5V-2** DC24 draws **20.8 mA** at 1,152 Ω. Must-operate is 75% of rated voltage (18 V), and the maximum coil voltage is 120% (Omron-G5V-2.pdf p.2, coil ratings table). Check which relay is on the BOM. The numbers below assume the worst case: a standard coil at 120%, about 25 mA.
2. **The four FETs are in series, so the top one gets less gate drive.** This assumes each gate is driven relative to ground. Each FET below the top one drops I × RDS(on). With DMN62D0U that's at most 25 mA × 2.5 Ω = 63 mV each. So the top FET sees at least 2.5 − 3 × 0.063 ≈ 2.31 V. DMN62D0U is still covered there by its 1.8 V spec (3.0 Ω max). With NX138BK the top FET sees about 2.5 − 3 × 0.125 ≈ 2.1 V, below its only low-voltage spec point. Its 1.5 V max threshold leaves only about 0.6 V of overdrive. This is the main reason DMN62D0U is the better part, not just the 2.5 Ω versus 5 Ω number. If the four gates are driven some other way, this note changes.
3. **Voltage drop across the chain doesn't matter for the relay.** It is about 0.25 V at 25 °C for DMN62D0U and about 0.5 V for NX138BK, against 18 V must-operate. RDS(on) rises when hot. That rise is not quoted here (read Fig. 7 of each datasheet if needed), but even doubled it's under 1 V.
4. **Leakage.** At 25 °C every candidate is ≤ 1 µA at 60 V. With four in series, the chain leaks no more than its tightest FET, and the coil is off at idle anyway. None of the three datasheets gives hot IDSS, so that's UNCONFIRMED. For comparison only: Nexperia's BSS138BK, a different part, gives 10 µA max at 150 °C. That won't threaten the 60 µA idle budget, but it is not a number for these parts.
5. **The 330 Ω gate resistor is harmless.** DMN62D0U Ciss is 32 pF typical (p.2). That makes the RC about 11 ns, and the gate draws essentially no DC current.
6. **Second source with the same pinout.** None that meets ≤ 3 Ω at 2.5 V from another maker. Diodes' own DMN62D2U is the drop-in alternate, but it's the same maker. NX138BK is the cross-maker option, with a waiver.

## Rejected (checked)

| Part | Why |
|---|---|
| AOS AO3400A | 30 V (per the brief) |
| Diodes DMN61D9U | Datasheet p.1 says not recommended for new designs: "PLEASE USE THE DMN62D2U". Stock 0 (C461041). |
| Nexperia BSS138BK (C282529, 6,460) | 6.5 Ω max @ 2.5 V, 10 mA (LCSC copy, p.7) |
| ROHM BSS138BK (C3289984, 8,710) | 4.0 Ω max @ 2.5 V, and the ROHM product page marks it NRND |
| Nexperia BSS138AKA (C549756) | 13 Ω max @ 2.5 V |
| MCC SI2310B-TP (C668999, 7,250) and JSCJ CJ2310 (C75882, 187,620) | Good threshold (0.5–1.3 V and 0.5–2.0 V) and about 125 mΩ max @ 4.5 V, but **no RDS(on) max at 2.5 V**, only typical curves. The two datasheets carry identical numbers. I saved MCC-SI2310B-viaLCSC.pdf in case the lead wants a low-RDS option with a waiver. |
| Winsok WST6066A (C148352) | Claims 120 mΩ max @ 2.5 V, but its own table gives BVDSS **55 V min** and VGS(th) up to 2.5 V. Not trustworthy for a 60 V need. |
| Nexperia PMV37ENEA, Toshiba T2N7002BK, Nexperia 2N7002BK/NX7002BK/BSS138P, Diodes DMN6140L/DMN6075S/DMN65D0L/DMN62D1L, Infineon IRLML0060, onsemi NVR5198NL | No RDS(on) at 2.5 V, or VGS(th) max ≥ 2 V |
| TECH PUBLIC "DMN62D0U" (C7472902, 5,320), HXY "DMN62D0U-HXY" | Same name, different part: rated only at 5 V and 10 V, with VGS(th) up to 1.9 V |
| JLCPCB Basic parts | The only 60 V SOT-23 N-FET in Basic is the JSCJ 2N7002 (C8545), with VGS(th) up to 2.5 V |

## What needs a decision (for the lead or Wags)

- **Getting DMN62D0U or DMN62D2U at build time:** JLCPCB pre-order or global sourcing, or parts bought at DigiKey or Mouser and consigned to JLCPCB. DigiKey returned 403 and Mouser timed out, so their stock is UNCONFIRMED. Buying parts is a money step for the Owner.
- **Or a waiver** to use NX138BK at 5 Ω and 2.5 V, after checking note 2 against the real gate wiring.

## Files

- Saved and logged in `Datasheets/Downloads.tsv`: `Diodes-DMN62D0U.pdf`, `Diodes-DMN62D2U.pdf`, `Nexperia-NX138BK-viaLCSC.pdf`, `MCC-SI2310B-viaLCSC.pdf`.
- Already on file: `Omron-G5V-2.pdf`.
- Read from scratch copies but not saved (rejected parts): the DMN61D9U datasheet (https://www.diodes.com/assets/Datasheets/DMN61D9U.pdf) and the LCSC copies for C282529, C3289984, C549756, C75882, C148352 and C7464717.
