# Power board FETs: which package (2026-12-23)

*ElectricalTeam, for the Owner via Wags. Checked by our checker (Reviews/2026-12-23-FetPackageThermal-Check.md). Every option runs on the same model of the real board copper. The "est." figures for the paired FETs add an estimate of the second pad on top of that model; the ring shows the model's worst case.*

![Hottest FET junction by option](2026-12-23-FetPackages-Chart.svg)

**Recommendation: two small modern FETs in parallel on each high-side switch** (2× onsemi NTMFS5C628NL, 5×6 mm), keeping today's low-side part.
- **Of the options that stay under the 150 °C limit,** it's the cheapest ($219 for 10 boards) and the best stocked at LCSC (about 5,800).
- JLCPCB builds it complete, and nothing mechanical changes.
- Pairing also roughly halves the switching spikes: about 37 V against about 68 V for one FET on 60 V parts (estimates).
- The land will be drawn to take the CSD18540Q5B as well. So if the bench heat run is tight, boards not yet built can take that part instead.

| Option | Hottest junction, 50 % / 95 % duty | FETs etc., 10 boards | Builds at JLCPCB? |
|---|---|---|---|
| One SMD FET per switch + filled vias | 113 / **161 °C** (over the limit) | $262 | Yes |
| **2× NTMFS5C628NL per high side (pick)** | 116 / 120–123 °C est. (worst case 142) | **$219** | **Yes, in stock** |
| 2× CSD18540Q5B per high side | 108 / 111–114 °C est. (worst case 129) | $383 | Yes, stock tight (445) |
| Top-cooled TOLT + gap filler | 94 / 105 °C | $474 | Placeable, but 0–17 in stock |
| TO-220 bolted to heatsink (baseline) | 95 / 106 °C | $595 + 3–5 h hand fitting | Solders only; 5 in stock |

All at 40 A per wheel in 40 °C air, with a 2 °C/W heatsink. "95 % duty" means a long hard climb.

**Heatsink sensitivity:** at 2.5 °C/W instead of 2, every option runs about 7 °C hotter. The pick then reaches about 127–130 °C at 95 % duty, with a worst case of about 149 °C.

**Why not the others:**
- **One SMD FET per switch** can't shed the heat through the board, even with filled vias.
- **Top-cooled** is coolest, but costs about twice as much, is barely stocked, and needs the heatsink moved on top. It's our V2 route if needed.
- **TO-220** is the old part the Owner wanted to avoid. It's also the dearest and hand-built, and its long leads push switching spikes to about 100–115 V on 60 V parts.

**What comes with the pick** (in the power board's next pass):
- **Firmware heat limits** (agreed with Firmware 2026-12-23; the numbers are our estimates until the bench sets them):
  - **A sustained-load limit on I² × duty** per wheel. Every option needs it, because a board sensor lags the junction by seconds.
  - **A board-temperature derate:** full power below about 70 °C, half at 90 °C, and a ramp to a stop above about 100 °C.
- **Short protection:** with paired FETs, a motor lead shorted to the bus return trips the driver's own check only at about 430–900 A, roughly double. We're adding a cheap overcurrent comparator to catch it sooner.
- **Bench checks:** a heat run, and a scope check of the switching spikes.

**Waiting on the Owner:**
1. **The FET choice:** OK with the pick?
2. **Heatsink (H1):** about 2 °C/W, 100 × 74 mm, clamped with 4 screws. See the sensitivity line above.
3. **Current rating (A5):** about 30–35 A continuous, with 60 A peaks for up to about 2 s, until the bench heat run says more.
4. **JLCPCB quote:** filled via-in-pad and 1 oz inner copper, from their account.

*Details: 2026-12-23-FetPackages-Detail.md (16 options) and -Data.csv; the review is Team/Reviews/2026-12-23-FetPackageThermal-Check.md.*
