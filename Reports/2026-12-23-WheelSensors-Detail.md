# Wheel-speed sensor options (2026-12-23)

> **Checked 2026-12-23** (Tools/JlcpcbRules/Review-2026-12-23.md, "Wheel sensor check"): OK after these corrections, which override the text below where they differ.
> 1. **Board fit:** on this board the pull-up goes to the channel's own sensor supply (5.16 V or 11 V), not a logic rail, then the RC, a 5.1 V zener and a Schmitt input. Run the ZF on **11 V** (5.16 V is only 0.16 V over its 5 V minimum), with the pull-up chosen on the bench (ZF suggests ~2.2k at 11 V; ~10k gives ~1.1 mA and should work). Run the LJ12A3 on 11 V only, and measure its "on" low level: no source gives it, and it must go below the Schmitt's ~0.84 V.
> 2. **Pitch:** 11.8 mm assumes the ring is the full 15 cm across. A hub ring is smaller (40 teeth: 9.4 mm at 120 mm, 7.9 mm at 100 mm), which makes things worse. ZF's guidelines also want ~5 mm tooth height and ~6.35 mm thickness; 2–3 mm sheet is under both.
> 3. **Cost** (5 × $30.69 ≈ $150 for the ZF) leaves out shipping and tax, 4 tone rings (EST $10–30 each), 4 brackets (EST $1–5 each), board-end housings and crimps for 20 AWG leads, extensions past the fixed 1 m lead, glands and sleeving. The GS100501 is the same sensor with an M12 connector (105 °C rating; price not checked).
> 4. **"No longer made"** is mixed: the same page shows 357 on order and a 20-week lead time. If the ZF is the long-term pick, buy spares.
> 5. **Tooth count** (checker's view): frequency depends only on tooth count. About 24 teeth (≥ 10 mm gaps, 5 mm deep, thick low-carbon steel) meets ZF's spacing guideline on any ring ≥ ~100 mm across. It helps the LJ12A3 but doesn't fix it. Resolution cost: one count per ~20–24 mm instead of 11.8 mm; slower stop detection (a pulse every ~200 ms vs ~120 ms at 0.1 m/s). Keep the tooth count a firmware setting.

*Parts research for the RobotBoard job. Every number has a source and the date it was read (all read 2026-12-23). **EST** marks my own estimates. Nothing was bought, no accounts were made and nothing was installed.*

**The need.** One sensor per wheel, 4 per robot, reading a steel tone ring. Owner's max: 10 mph, 15 cm wheel, 40 teeth → **~380 Hz**. Tooth pitch ~11.8 mm (about 6 mm tooth, 5.8 mm gap). Board design rate: **~1 kHz per channel**. The board gives each channel 5 V or 11 V.

## Short answer

- **Don't use the LJ12A3-4-Z/BX.** It's rated 500 Hz on a big, widely spaced test target. On our fine-pitch ring it's at or past its limit at 380 Hz, and it can't reach 1 kHz at all.
- **Use a Hall gear-tooth sensor.** A homemade ATS667 sensor costs about $8–12 in parts (EST) plus about an hour of work each. The ready-made ZF GS100502 costs about $30–35 each. Both have more than 10× margin at 1 kHz and work down to zero speed.
- **Bench-test whatever we pick on the real ring** before it goes on a robot. No maker has rated any of these sensors on a 6 mm tooth / 5.8 mm gap ring.

## Comparison table

| Option | Rated frequency | Margin at 380 Hz / 1 kHz | Supply (our 5 V / 11 V) | Cost per sensor | Cost per robot (×4) | Mounting effort | Source |
|---|---|---|---|---|---|---|---|
| **LJ12A3-4-Z/BX** (NPN NO) or **/AX** (NPN NC), 12 mm inductive, 4 mm range | **500 Hz** on a 12×12 or 15×15 mm target (makers/sellers). Not rated for our ring. | 1.3× / **0.5× (fails)**. On our ring: marginal or fails at 380 Hz (see derating). | 6–36 V → **11 V only** | ~$4–7 | ~$16–28 | Low: M12 thread, two nuts, comes cabled | [S1] [S2] [S3] [S4] [S5] |
| **Autonics PR12-2DN**, 12 mm inductive, 2 mm range, shielded | **1.5 kHz** (12×12 mm target) | 3.9× / 1.5× on the test target. On our ring: likely OK at 380 Hz; 1 kHz not assured. | 12–24 V nominal (10–30 V) → **11 V only** | $41.00 (DigiKey) | ~$164 | Low: M12 thread, nuts, cabled. Working gap only 0–1.4 mm. | [S6] [S7] |
| **Allegro ATS667LSGTN-T**, bare Hall gear-tooth IC, homemade housing | **12 kHz** (12,000 rpm on a 60-tooth target), true zero speed | 31× / 12× | 4.0–24 V → **5 V or 11 V** (11 V preferred) | IC $4.37–6.26; **~$8–12 built (EST)**, plus ~1 h labor | ~$32–48 + ~4 h labor (EST) | **High**: holder, potting, cable, connector, orientation | [S8] [S9] [S10] |
| **ZF GS100502**, ready-made Hall gear-tooth sensor, M12×1 aluminum, 1 m leads | **15 kHz**, near-zero speed | 39× / 15× | 5–24 V → **11 V preferred** (5 V is the bottom of its range) | $34.85 (1), $29.50 (10) | ~$118–139 | Low: M12 thread, cabled, IP67 | [S11] [S12] |

How margin is figured: rated frequency ÷ 380 Hz, and ÷ 1,000 Hz. The inductive sensors' ratings only hold for the maker's standard test target, so their real margin on our ring is lower (next section).

## Derating: inductive sensors on small, close-spaced teeth

**How the rated frequency is measured.** EN/IEC 60947-5-2 measures it with targets as wide as the sensor face (or 3 × Sn), spaced **twice the target width** apart [S13] [S14]. Autonics uses the same method: "the standard sensing target is used and the width is set as 2 times of the standard sensing target, 1/2 of the sensing distance for the distance" [S6, note ※1]. For a 12 mm sensor, that means **12 mm teeth with 24 mm gaps (36 mm pitch), at half the rated range.**

**Our ring is three times finer.** It has a 6 mm tooth, a 5.8 mm gap and an 11.8 mm pitch.

1. **Smaller target, so shorter range.** Pepperl+Fuchs says the operating distance "suffers a noticeable decrease" when the target is smaller than standard, and gives no curve [S14]. Baumer says the real switching frequency "depends on... size or material" of the target [S15]. A Siemens BERO table, quoted in a university course document, gives a range factor of **0.83 (shielded) / 0.73 (unshielded) for a target half the standard size** [S16]. That's a secondary source, and I couldn't open the page to check it (the site didn't resolve). I couldn't get Omron's catalog or FAQ either: both returned 403.
   - For the LJ12A3-4 (unshielded, 4 mm): about 4 × 0.73 ≈ **2.9 mm range (EST)**, so about **1–2 mm working gap (EST)**.
2. **Gap narrower than the sensor face.** This is the bigger problem. The 5.8 mm gap is half the 12 mm sensing face. An unshielded sensor's field also spreads wider than its face. So while the sensor faces a gap, it still sees the teeth on both sides. The swing from "tooth" to "gap" is much smaller than in the test. The sensor may never fully release unless the air gap is very small. No maker publishes a frequency or range curve for this case, so this is a reasoned conclusion (EST), not a rated number.
3. **Timing alone is already marginal.** At the rated 500 Hz on the test target, the sensor gets 0.67 ms on a tooth and 1.33 ms off it (the 1:2 test spacing). On our ring at 380 Hz it gets 1.34 ms on a tooth but only **1.29 ms off**. That's less off-time than the test allowed, even before the small-target losses (computed from [S1]–[S3] and [S6] note ※1).

**Honest answer for the LJ12A3-4 at 380 Hz, 40 teeth, ~6 mm teeth.** It isn't reliable. At low and medium speed it will probably count, if the air gap is held small (about 1–1.5 mm, EST). At the Owner's 10 mph top speed it's at or past its limit, and missed counts are likely. It can't meet the 1 kHz board rate at all. Builder's memory of 400 Hz: I found no source saying 400 Hz. Sources say 500 Hz, and one says "100–500 Hz" (below).

**The PR12-2DN** is shielded and has a smaller 2 mm field, so the neighboring teeth bother it less than they bother the LJ12A3. It has 3.9× rated margin at 380 Hz. Its working gap is small, though: the setting distance is 0–1.4 mm on the standard target [S6], and about 1 mm on our ring (EST). It will probably work at 380 Hz. It isn't assured at 1 kHz.

**Hall gear-tooth sensors don't have this problem.** They detect tooth edges with two Hall elements 2.2 mm apart [S8], and they're rated on gear-like targets. The ATS667's reference target is a 60-tooth, 120 mm wheel with 3° teeth and 3° gaps [S8]. That's about 3.1 mm tooth and 3.1 mm gap (6.3 mm pitch), which is **finer than our ring.**

### LJ12A3-4 rated frequency: what sources say

| Source | Frequency | Test target | Notes |
|---|---|---|---|
| [S1] Lorentzzi (a Chinese maker) | 500 Hz | 15×15×1 mm St37 | 4.0 mm range, non-flush, 6–36 V, NPN NO, 200 mA |
| [S2] datasheetcafe (copy of an "ETT" datasheet) | 500 Hz | 12×12×1 mm mild steel | 4 mm range, setting distance 0–3.2 mm, 6–36 V, 300 mA |
| [S3] Phipps Electronics support page | "approximately 100 Hz to 500 Hz" | — | From the search snippet. The page itself returned 403, so I couldn't confirm it. |
| [S4] Amazon, Haldzemo 4-pack listing | 500 Hz | — | From the search snippet. The page returned 503. |
| [S5] PiShop.us | not stated | — | 6–36 V. The page lists both 4 mm and "8mm", contradicting itself. |

Note: these are generic clones from many makers, with no single maker's datasheet behind them. Before wiring one to a 3.3 V input, check that its output is truly open collector with no pull-up inside to V+. I found no source either way.

## Air gap and mounting tolerance (wheel wobble)

| Option | Air gap | Wobble it tolerates | Other mounting needs |
|---|---|---|---|
| LJ12A3-4 | Setting distance 0–3.2 mm on the standard target [S2]; about **1–2 mm on our ring (EST)** | Small. Release on the 5.8 mm gap gets worse as the gap opens, so about ±0.5 mm (EST) | Hold the face parallel to the ring. Keep other metal away from the sensing face (unshielded). |
| PR12-2DN | Setting distance **0–1.4 mm** on the standard target [S6]; about 1 mm on ours (EST) | **Tight**: about ±0.3–0.5 mm (EST). Hysteresis is max 10% of the range [S6]. | Can mount flush (shielded, EST from Autonics naming). |
| ATS667 | **0.5–2.5 mm** with full accuracy, up to **3.1 mm** with no missing edges (on the reference target) [S8] | Best of the four. Gain and thresholds adapt to air-gap changes. Duty cycle is spec'd at wobble < 0.5 mm. A single sudden outward jump of up to **40% of the air gap** is allowed (f < 500 Hz) [S8]. Set it at about 1.0–1.5 mm. | Our ring isn't characterized; Allegro says the air gap depends on target geometry and must be checked [S8, note 7]. Keep the reference target's **tooth depth ≥ 3 mm and face width ≥ 6 mm** [S8]. Point the two Hall elements (pin 1 to pin 4) along the direction of travel [S8]. **Rotation hold-angle is EST: within a few degrees.** Any cover over the face counts toward the air gap. |
| ZF GS100502 | **1.5 mm** typical, with the recommended target [S11] | Similar idea: dynamic threshold, "self-compensating to target geometry" [S11] | ZF's minimum target guideline: tooth height 5 mm, tooth width 2.5 mm, **10 mm between teeth**, 6.35 mm thick. "Smaller dimensions may work, but testing... is required." [S11] **Our 5.8 mm gap is below the guideline, so it must be tested.** Not orientation-sensitive [S11]. |

**For a lawn robot.** Hall sensors with built-in magnets pick up steel dust and filings from the soil. Keep a wiper or a guard near the face, and inspect it. Inductive sensors don't have this problem.

## ATS667 details (from Allegro's datasheet [S8], saved as `Datasheets/Allegro-ATS667.pdf`)

- **Supply:** 4.0–24 V operating. UVLO is 3.5 V typ, **3.95 V max**. On 5 V the margin is only about 1 V, so **11 V is better**. Supply current 4–12 mA. 0.1 µF bypass required at the IC. Reverse supply rating −18 V.
- **Output:** open collector/open drain, sinking. Low ≤ 250 mV at 10 mA. Current limit 25–70 mA. Needs an external pull-up; fall time 0.6 µs, rise time 10 µs typ (1 kΩ, 4.7 nF, 12 V). Pin 3 (TEST): tie to GND or float.
- **Speed:** 0–12,000 rpm on the 60-tooth reference target = **0–12 kHz**. Low-pass bandwidth 20 kHz typ (15 min). True zero speed. Power-on state is high. Needs 1–6 edges to calibrate after power-up.
- **Air gap:** 0.5–2.5 mm (3.1 mm with no missing edges), on the reference target.
- **Target:** reference is 60 teeth, 120 mm OD, 3° tooth / 3° gap, 3 mm depth, 6 mm face width, low-carbon steel. **Our 6 mm tooth / 5.8 mm gap is about twice the reference feature size.** I found no module or pitch limit in the datasheet. Bigger features with 2.2 mm element spacing should give a strong edge signal (EST), but the air gap on our ring must be measured.
- Allegro says the part is "optimized for transmission applications." Package is a 4-pin SIP, 5.5 × 5.5 mm body, leads about 24.65 mm long [S8].

## What a homemade ATS667 sensor costs (per sensor)

| Item | Cost | Source |
|---|---|---|
| ATS667LSGTN-T | $6.26 (1), $5.37 (10), $4.82 (30), **$4.37 (100)**; 1,345 in stock | LCSC C163269 [S9] |
| Same IC, other distributors | Newark $4.09–6.11, 4,780 in stock | Findchips [S10] |
| 0.1 µF 0603 bypass cap (plus a small series resistor or TVS if wanted) | ~$0.01–0.10 | EST |
| 3D-printed holder (PETG/ASA, M12×1 thread or flange, about 10 g) | ~$0.25 | EST |
| Potting epoxy (MG Chemicals 832B, 375 mL) | ~$54–62 per kit. About 5 mL per sensor ≈ $0.80, but **the kit is a ~$60 up-front buy**. A generic epoxy is cheaper (EST). | DigiKey and Master Electronics prices, via search snippets [S17] |
| 2 m of 3-core PUR or shielded cable | ~$1.50–3 | EST |
| Connector: bare pigtail to the board connector | ~$0.50–1 | EST |
| Connector, or instead: M8 3-pin female cordset, 2 m PUR (needs an M8 socket in the holder) | $9–31 (Balluff list €8.98; Murrelektronik $21.65 at Zoro; P+F $31.09) | [S18] |
| An off-the-shelf empty M12 tube | Brass tube with end stop €14.31 (Misumi/ifm). **No cheap stainless blank found.** A printed holder is cheaper. | [S19] |
| Labor: solder the cap and cable, set orientation in a fixture, pot, cure, test | **~45–60 min per sensor**, first batch (EST) | EST |
| **Total, pigtail version** | **~$8–12 in parts** + ~1 h labor (EST). Add ~$60 once for potting. | |
| **Total, M8 connector version** | ~$20–40 in parts (EST) | |

The design work also has costs: a holder design, an orientation key, and a strain relief. A homemade sensor needs its own vibration and water check. A bought sensor comes IP67 [S11].

## A ready-made housed Hall gear-tooth sensor

- **ZF GS100502**: the best cheap match I found. M12×1 anodized aluminum body, 1 m 20 AWG leads, 5–24 V, 3 mA typ / 6 mA max, NPN open-collector sinking output (20 mA max), **15 kHz**, near-zero speed, IP67, 1.5 mm typical air gap, not orientation-sensitive [S11]. **$34.85 at 1, $29.50 at 10**, with 2,011 in stock at Master Electronics. That page also says it's "no longer being manufactured" [S12]. Recommended pull-up: 1 kΩ at 5 V, 2.4 kΩ at 12 V [S11]. Datasheet saved as `Datasheets/ZF-GS1005-GS1007-viaFarnell.pdf`.
- **Standex-Meder S12-18ADSO-5KCB2**: M12 threaded, NPN, 4.2–24 V, 15 kHz. About $82–99 each per a search snippet [S20]. I couldn't open the DigiKey page (403), so that's unconfirmed. Too costly.
- **Honeywell 1GT101DC**: obsolete, about $80 [S21]. Skip it.
- **Car ABS / crank / cam sensors:** I found none with a published spec. Many ABS sensors are 2-wire current-output parts (7/14 mA), not open-collector (EST). Many crank and cam sensors assume a 12 V supply and an unknown air gap (EST). They're not worth the risk without a datasheet.
- **Cheap "Hall proximity" M12 sensors (for example, NJK-5002C)** sense a magnet, not a steel tooth [S4 listing family]. They would need 40 magnets per wheel. Not a fit.

## Recommendation

**Use a Hall gear-tooth sensor, not the LJ12A3-4.** Specifically:

1. **For the first robot, buy 4 + 1 spare ZF GS100502 (~$150 total).** It's ready-made, IP67, threaded M12 like the cheap sensor, 15 kHz (15× margin at 1 kHz), and works down to zero speed. It runs on our 11 V channel and has a plain NPN output. It needs no housing design and no potting. **Risk:** our 5.8 mm gap is below ZF's 10 mm guideline, so bench-test it on the real ring first. The part is also marked as no longer manufactured, though it's in stock.
2. **For later robots, or if the Owner wants it cheaper,** build the **ATS667** into a printed, potted M12 holder: about $8–12 in parts plus about 1 h labor each (EST). It has the same strengths: 12 kHz, zero speed, 0.5–2.5 mm air gap, and a tested reference target finer than ours. It runs on 5 V or 11 V (11 V preferred). It costs about a third as much as the ZF, but we take on housing, sealing and orientation work.
3. **Skip the PR12-2DN.** At ~$164 per robot it costs more than the ZF, and its gap is only 0–1.4 mm, too tight for a wobbling lawn wheel. Its low level can sit up to 1.5 V [S6], so the board input threshold would need checking.
4. **Skip the LJ12A3-4 for this ring.** It's cheap ($4–7), but the rated 500 Hz assumes 12 mm teeth with 24 mm gaps. On 6 mm teeth with 5.8 mm gaps it's marginal or failing at 380 Hz, and it can't reach 1 kHz. If the Owner wants to use it anyway, the ring would need far fewer, wider teeth: about 13 teeth with 12 mm teeth and 24 mm gaps → ~120 Hz at 10 mph, with one count per ~36 mm of travel (EST).

**Bench-test before committing:** spin the real ring at 10 mph equivalent and above. Check for missing counts at 1.0, 1.5 and 2.0 mm air gap, with ±0.5 mm wobble.

**Board notes for the lead:** both Hall options are open-collector, so pull up to the board's logic rail. The ATS667 needs its 0.1 µF bypass at the sensor end, not on the board.

## Sources (all read 2026-12-23)

- [S1] Lorentzzi, LJ12A3-4-Z/BX listing: https://lorentzzi.com/?p=6996
- [S2] datasheetcafe, LJ12A3-4-Z: https://datasheetcafe.com/lj12a3-4-z-datasheet-sensor/
- [S3] Phipps Electronics support page (search snippet only; the page returned 403): https://www.phippselectronics.com/support/lj12a3-4-z-bx-inductive-proximity-npn-sensor-npn-normally-open-4mm-support-documentation/
- [S4] Amazon, Haldzemo LJ12A3-4-Z/BX 4-pack (search snippet only; the page returned 503): https://www.amazon.com/Haldzemo-Inductive-Proximity-LJ12A3-4-Z-Detection/dp/B0C2PZBZDR
- [S5] PiShop.us, LJ12A3-4-Z/BX, $3.95, out of stock: https://www.pishop.us/product/inductive-proximity-sensor-switch-lj12a3-4-zbx/
- (Other LJ12A3 prices, from search snippets only: eBay about $6.76 plus shipping, https://www.ebay.com/itm/125499684863 ; ibspot 4-pack $45.97, https://ibspot.com/products/innfeeltech-lj12a3-4-z-bx-10-30v-out-200ma-inductive-proximity-sensor-switch-for-3d-printing-cnc-z-probe-car-bed-levelling-pack-of-4)
- [S6] Autonics PR series DC 3-wire datasheet, via Farnell, saved as `Datasheets/Autonics-PR-DC3Wire-viaFarnell.pdf`: https://www.farnell.com/datasheets/2367187.pdf
- [S7] DigiKey search, PR12-2DN, $41.00: https://www.digikey.com/en/products/result?keywords=PR12-2DN (Zoro lists it as discontinued per a search snippet: https://zoro.com/autonics-proximity-sensor-inductive-12-mm-round-pr12-2dn/i/G5640957)
- [S8] Allegro ATS667LSG datasheet, saved as `Datasheets/Allegro-ATS667.pdf`: https://www.allegromicro.com/-/media/files/datasheets/ats667-datasheet.pdf
- [S9] LCSC C163269 (product page plus LCSC's own product-detail data): https://www.lcsc.com/product-detail/C163269.html
- [S10] Findchips, ATS667LSGTN-T: https://www.findchips.com/search/ats667lsgtn-t
- [S11] ZF GS1005–GS1007 datasheet, via Farnell, saved as `Datasheets/ZF-GS1005-GS1007-viaFarnell.pdf`: https://www.farnell.com/datasheets/3625627.pdf
- [S12] Master Electronics, ZF GS100502: https://masterelectronics.com/en/productdetail/zf-electronics-corp/gs100502-11075144.html
- [S13] Pepperl+Fuchs North American catalog, p. 75: https://files.pepperl-fuchs.com/online-catalogs/911360/files/assets/basic-html/page75.html
- [S14] Pepperl+Fuchs knowledge base, "Operating distance as central characteristic": https://www.pepperl-fuchs.com/en-us/support/knowledge-and-literature/knowledge-bases/knowledge-base-for-inductive-sensors/detection-method-and-function/operating-distance-as-central-characteristic-gp28808
- [S15] Baumer, "Know-how: function of inductive sensors": https://www.baumer.com/gb/en/service-support/function-principle/working-principle-and-technology-of-inductive-sensors/a/Know-how_Function_Inductive-sensors
- [S16] Siemens BERO size factors, via a university course document (search snippet only; the site didn't resolve): https://ocw.ump.edu.my/mod/resource/view.php?id=2169
- [S17] MG Chemicals 832B-375ML at DigiKey (search snippet): https://azcus.digikey.com/en/products/detail/mg-chemicals/832B-375ML/1785549 ; at Master Electronics (search snippet): https://www.masterelectronics.com/en/mg-chemicals/832b375ml-36085122.html
- [S18] M8 cordsets (search snippets): Balluff BCC02M8, https://www.balluff.com/en-lt/products/BCC02M8 ; Murrelektronik at Zoro, https://www.zoro.com/murrelektronik-cordset-pur-cable-jacket-2-m-l-cable-7000-08081-2300200/i/G611208311 ; P+F V3-GM-2M-PUR at Crescent, https://www.crescentelectric.com/miscellaneous/female-cordset-single-ended-m8-3-pin-pur-cable-length-2-m-cores-3-x-025-mm2-v3-gm-2m-pur
- [S19] Misumi / ifm M12 brass tube (search snippet): https://pt.misumi-ec.com/vona2/detail/221303875629
- [S20] Standex-Meder S12-18ADSO-5KCB2 at DigiKey (search snippet; the page returned 403): https://www.digikey.com/en/products/detail/standex-meder-electronics/S12-18ADSO-5KCB2/16928283
- [S21] Honeywell 1GT101DC at Octopart (search snippet): https://octopart.com/part/honeywell/1GT101DC

**Refused or unreachable, and left alone:** ia.omron.com (403 on the FAQ and catalog PDF), Phipps (403), DigiKey product pages (403), Findchips detail page (403), Amazon (503), ocw.ump.edu.my (didn't resolve).
