> **Superseded where it differs from 2026-12-23-FirstBuildCost.md** (the checked one-pager). After the costing check: the total is about $1,115 (range $1,010–1,275); a later spare costs about $330–480, not $250–300, because bare spares likely can't go back for assembly; the 2-board minimum comes from JLCPCB's assembly capabilities page, not a blog; the thermal fuse isn't $0 (it's bought separately). The Data.csv has the same thermal-fuse row at $0.

# Minimum-quantity costing at JLCPCB: one robot plus a spare, 2026-12-23

*ElectricalTeam researcher, 2026-12-23, for the Owner's question via Wags: "5 made and two assembled or something like that".*

**How this was done:**
- **Sources:** JLCPCB public pages only (plus LCSC, through a web search, for one part code). No account, no quote, no upload.
- **Records:** every fetched page is saved under `sources/` and logged in `sources/Downloads.tsv`.
- **Detail:** line-by-line figures are in `Costing-MinQty-2026-12-23.csv`.
- **Labels:** **EST** = my estimate, not a JLCPCB figure. All prices are USD, before tax, import duty and any coupons.

## Headline

**Recommended: 5 bare boards of each design. Assemble 2 main boards and 3 power boards. About $1,110 in all** (range about $1,010–1,270; option B below).

- **Main board, 2 assembled:** one robot plus a spare. JLCPCB's minimum is 2 assembled from at least 5 made, so 2 is also the floor (BLOGCOST: "JLCPCB fabricates at least 5 bare boards per order but can assemble as few as 2 of them").
- **Power board, 3 assembled, not 2:** one robot needs 2, and the third is the spare.
  - The third board adds only about **$73**: one board's parts and some X-ray.
  - Assembling a spare later means a second Standard order: setup, stencil, fixtures and 32 loading fees again (about $99), plus at least 2 boards' parts (the minimum is 2), X-ray and shipping. That's roughly **$250–300**.
  - The power board is also the board most likely to be damaged in bring-up, since it drives the motors.
- **Main board fixed costs:** most of the main board's cost is fixed and doesn't change with quantity. It's dominated by the **$1.53 loading fee on each of its 160 SMT part lines** (about $245).

## Options (totals include both boards' PCBs, assembly fees, parts and shipping)

| Option | Main: made / assembled | Power: made / assembled | PCBs (EST) | Assembly fees | Parts | Shipping (EST) | **Total (central)** | Range |
|---|---|---|---|---|---|---|---|---|
| A | 5 / 2 | 5 / 2 (no spare) | $153 | $454 | $398 | $35 | **≈ $1,040** | $935–1,200 |
| **B (recommended)** | 5 / 2 | 5 / 3 (one spare) | $153 | $468 | $458 | $35 | **≈ $1,115** | $1,010–1,275 |
| C | 5 / 2 | 5 / 4 (a full spare set) | $153 | $462 | $519 | $35 | ≈ $1,170 | $1,065–1,330 |
| D | 5 / 1 + 1 hand-built | — | — | — | — | — | **Not possible** | JLCPCB's minimum is 2 assembled (BLOGCOST) |
| E | Power: 2 now, spare later | | | | | | ≈ $1,040 now + ~$250–300 later | Dearer than B |

**Per board design** (central, with range):

| Design | Total |
|---|---|
| Main, 2 assembled | $642 ($590–725) |
| Power, 2 assembled | $364 ($326–416) |
| Power, 3 assembled | $436 ($398–488) |
| Power, 4 assembled | $492 ($454–544) |

**Why option C's fees are lower than B's:** at 4 power boards, the 56 X-ray parts fall into JLCPCB's cheaper tier ($0.49 instead of $0.82 each).

**Option D (1 assembled + hand-build a second): not realistic.**
- JLCPCB won't assemble just 1.
- Leftover parts aren't shipped to you: they're discarded or kept in your JLCPCB parts library for later orders (FAQ2 #4; PartsLibraryOwn). So a hand-built board's parts would be a separate LCSC purchase.
- The main board has 705 placed parts and about 2,013 SMD joints. It includes 0.5 mm-pitch VSSOP/MSOP/SOT-583 parts, TDSON-8 and TO-277 power pads, and the ESP32 module's exposed ground pad. That needs a stencil and reflow, not a soldering iron.
- The H7 module's 2×20 socket is through-hole and easy, but it's the exception.
- The power board's SO-8FL, HSOF and VQFN parts on 2 oz copper need reflow too.

## What the money goes on (option B): the lines that dominate

| # | Item | Cost | Notes |
|---|---|---|---|
| 1 | **Main: feeder loading, 160 SMT lines × $1.53** | **$245** | The single biggest item. **Every line merged saves $1.53.** |
| 2 | Setup + stencil + fixtures, two designs (2 × ($25.56 + $8.21 + $16.42)) | $100 | Fixed per design (PRICE, FIX) |
| 3 | Power: bare PCB, 5 pcs, 4 layers, 2 oz outer, 1 oz inner, via-in-pad | ~$98 **EST** ($60–150) | JLCPCB publishes no price for 2 oz or 4-layer via-in-pad |
| 4 | Power: 48 × EEHZS1H221V hybrids (16 per board × 3) | $66 | C454279, $1.3657 each at 30–249 |
| 5 | Main: bare PCB, 5 pcs, 200 × 160 mm, 4 layers, 1 oz | ~$55 **EST** ($40–75) | |
| 6 | Power: feeder loading, 32 SMT lines | $49 | |
| 7 | Power: 12 × IPT007N06N | $36 | C122552, $3.039 each at 10–29 |
| 8 | Power: X-ray, 42 leadless parts × $0.82 | $34 | DRV8701 VQFN, NTMFS SO-8FL, HSOF: 14 per board |
| 9 | Shipping, one parcel | ~$35 **EST** ($20–60) | JLCPCB's shipping page returned 404 |
| 10 | Power: 57 × 4.7 µF 100 V 1210 | $32 | C694475, 19 per board |
| 11 | Main: ADS7828 ×4 and DAC7574 ×2 | $40 | C701649 $5.01; C181233 $9.97 |

## Fees used (JLCPCB PCBA price page, "Last updated Oct 22, 2026", read 2026-12-23)

**Standard PCBA, single-sided, per design:**

| Fee | Rate |
|---|---|
| Setup | $25.56 |
| Stencil | $8.21 |
| Fixtures | 2 × $8.21 for 1–29 boards |
| Feeder loading | **$1.53 per unique part, Basic or Extended** |
| SMT | $0.0016 per joint |
| Through-hole | $0.0164 per joint, plus $3.58 labour per order. Through-hole parts carry no loading fee (BLOGCOST). |
| X-ray, per part | $1.64 (1–10 parts), $0.82 (11–50), $0.49 (51–200) |
| Packing | $0.50 + $0.00003 × cm² |
| Confirm parts placement | $0.45 (recommended) |

**Quantities behind the fees:**
- **Why Standard:** the main board is Standard because the ESP32 is "Standard only". The power board is Standard because Economic takes only standard stackups, which rules out 2 oz (Audit V2 §2.2).
- **Joint counts,** from the layout files:
  - Main (`408366a`, Layout1): 2,013 SMD pads and 173 through-hole joints. F703 is excluded; we fit it.
  - Power (`488cf33`, Layout1): 677 SMD pads, plus about 36 for the NTMFS change. 24 through-hole joints on J301.
  - The bolt terminals aren't soldered.
- **X-ray parts per board** (EST: JLCPCB decides):
  - Main: 4 (TDSON-8 ×2, ESP32, TO-277A).
  - Power: 14 (VQFN ×2, SO-8FL ×8, HSOF ×4).

## PCB prices: estimates (JLCPCB publishes none for these specs)

**What JLCPCB does publish:**
- 4-layer boards "from $2 for 5 pcs (50 × 50mm, default options)" (4L).
- A small-batch 4-layer board charge of **$70.6 per m²**, from a March 2024 news item (NewsDiscount4Layer). Its worked example adds about $36 of other charges for 1 m².
- 2 oz copper costs extra, but no figure is given (BLOGCU, BLOGDFM, XTRA #8).
- Via-in-pad (POFV) is a paid option on 4 layers and **free on 6–20 layers** (4L, POFV news). No price for the 4-layer option.

**Main board: ~$55 EST ($40–75).**
- 5 boards × 0.032 m² = 0.16 m², about $11 of board charge at the 2024 rate.
- Plus engineering and other fixed charges.
- Plus the edge rails Standard PCBA needs.

**Power board: ~$98 EST ($60–150):**
- base about $8;
- 2 oz outer about +$35;
- 1 oz inner about +$10;
- 4-layer via-in-pad about +$45.

These are my estimates from memory of JLCPCB's quote page, **not verified**. The Owner's quote replaces them.

**Price two alternatives in the same quote** (these are the "cheaper" options to check):
1. **6 layers with the free via-in-pad**, instead of 4 layers plus paid via-in-pad. Whether 2 oz outer is offered on a 6-layer standard stackup is UNVERIFIED.
2. **No via-in-pad:** thermal vias beside the pads instead. This is a thermal design choice (power README layout notes), so it's not mine to make.

## Parts: how buy quantities were set

**JLCPCB's rule:** small runs buy "a minimum quantity … or extra parts to cover possible attrition"; below the minimum, the minimum is charged (FAQ2 #4).

**Per-part figures:** each part's JLCPCB page carries an SMT minimum and an attrition count in its data:
- 0603 Basic resistors: minimum 20, +10 attrition;
- 100 nF 0603: 20, +15;
- most ICs and connectors: 0 and 0.

**The model I used (my reading of those fields; the exact formula isn't published):** buy = the larger of (need + attrition) and the minimum, priced at that quantity's break.

**Out of stock at JLCPCB:**
- These need a pre-order at the part's pre-order minimum. In-stock Extended parts have no minimum (PartsLibraryOwn).
  - **C352820** (15 A ATO holder): buy 11 for 2.
  - **C1858395** (LMR36520): buy 14 for 4.
- **Wrong first code:** three main-board lines list an out-of-stock or wrong-package part first in `design.py`. Their own listed alternates are in stock and correct, so I used those:
  - C12401 → C6085 (74LVC2G14GW);
  - C181970 → C2651913 (SN74LVC2G66DCTR);
  - C23654 → C7833 (SN74LVC1G125DCKR).

**Main board coverage:**
- **Priced from JLCPCB pages:** 47 lines.
- **No LCSC code yet (EST):** 140 lines, priced by analogue (e.g. other 0603 resistors as C25804; 0.1 % resistors as C95204; SOT-23 discretes as AO3401A C15127; connectors, relay and ICs by typical price). That's **$125 of the $262** main-board parts total.
- Each line's source is in the CSV.

**Power board:**
- **Coverage:** all 33 lines are priced from pages (Draft5 BOM).
- **The lead's FET change, applied:** CSD18540Q5B ×4 became **NTMFS5C628NLT1G ×8** per board. That's C145537, Extended, 6,300 in stock, $0.5356 at 10–29. IPT007N06N ×4 is unchanged.

**Leftovers:**
- About $50 of parts on the main order and about $3 on the power order (EST, at the same prices).
- They aren't shipped. They stay in JLCPCB's system (pre-order and global-sourcing parts in your parts library, for later PCBA orders), or they're discarded.
- **The real spares are the 3 bare main boards and the 2 bare power boards** (option B). Assembling them later costs a new order's fixed fees.

## Easy savings

- **Merge main-board part lines:** worth about $1.53 each on Standard. The main board has 13 separate 0.1 % resistor values and 18 single- and dual-gate logic lines; merging 20–30 lines saves about **$30–45**. Basic vs Extended makes no difference to loading on Standard (PRICE).
- **Swaps to Basic parts** save cents here. Basic parts are already cheap, and on Standard they pay the same loading fee. There's no big-ticket Basic swap: the expensive parts (hybrids, IPT007N06N, 100 V 1210 ceramics, ADS7828 and DAC7574) have no Basic equivalent.
- **Avoid the two pre-order minimums** (about $19 together):
  - Fit the ATO holder by hand, or pick an in-stock holder.
  - Find the in-stock code for LMR36520**ADDAR**. C1858395 is the FADDAR variant and has 0 stock.
- **Power board PCB:** quote 6 layers with free via-in-pad against 4 layers with paid via-in-pad. This could be the biggest single saving, if 6-layer 2 oz is offered (UNVERIFIED).

**Not worth it:**
- **Soldering the through-hole parts ourselves:** saves only about $9 (main) and $4 (power).
- **Panelizing the two designs together:** extra designs are $25.56 each on Standard, so no saving.

## Assumptions to confirm
- **Main board:** 200 × 160 mm (ASSUMED in the layout). Draft11 may change the line count; each line is $1.53.
- **Power board, Layout2:** FET counts as the lead gave them. Draft5 BOM otherwise.
- **Uncoded main lines:** 140, priced as estimates.
- **PCB prices and shipping:** estimates.
- **Not included:** tax and import duty.
- **Bought separately (Owner purchases, not at JLCPCB):** blade fuses, jumpers, the H7 module, bolts, lugs and washers.

## Sources (read 2026-12-23; saved in `sources/`)

| Tag | Page |
|---|---|
| PRICE | https://jlcpcb.com/help/article/pcb-assembly-price |
| PCBA | https://jlcpcb.com/capabilities/pcb-assembly-capabilities |
| FIX | https://jlcpcb.com/help/article/PCB-ASSEMBLY-FIXTURES |
| FAQ2 | https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2 (#4, minimum quantity and attrition; unused parts not sent) |
| BLOGCOST | https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype (minimum 2 assembled of ≥ 5 made; through-hole carries no loading fee; leftover parts stay in your library) |
| PartsLibraryOwn | https://jlcpcb.com/help/article/how-to-build-your-own-parts-library-in-jlcpcb (Sep 09, 2026) |
| PartsPreOrder | https://jlcpcb.com/help/article/what-is-jlcpcb-parts-pre-order-service (Sep 09, 2026) |
| NewsDiscount4Layer | https://jlcpcb.com/news/discount-on-quality-4-layer-pcbs (Mar 06, 2024: $70.6/m²) |
| 4L | https://jlcpcb.com/features/4-layer-pcb |
| POFV | https://jlcpcb.com/news/free-via-in-pad-6-20-layer-pcbs-pofv |
| XTRA | https://jlcpcb.com/help/article/In-what-cases-will-there-be-charged-extra |
| Part pages | https://jlcpcb.com/partdetail/C… (`sources/parts/`): price breaks, stock, SMT minimum and attrition from each page's data |
| LCSC | C145537 = NTMFS5C628NLT1G: code found through a web search of lcsc.com; prices and stock taken from JLCPCB's page for it |

**Couldn't read:** JLCPCB's shipping-methods help page returned 404 (logged).
