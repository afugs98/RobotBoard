# Checker's review: JLCPCB rule set, 2026-12-23

*Independent checker (Opus, high effort), ElectricalTeam, 2026-12-23. I hadn't seen the researcher's reasoning. Everything outside my scratch folder was read-only: no installs, no accounts, no quotes. KiCad ran headless only (`kicad-cli` 10.0.6).*

## Verdict: **pass after fixes**

Almost every number is right. The sources are clean: all 160 rows in `Downloads.tsv` match their files' sha256, and there are no unlogged files. Two logic faults in the rules files have to be fixed before anyone lays out a board with them. Both are small edits, and I've tested both fixes.

- **B1:** the rules file silently switches off every net-class clearance.
- **B2:** the blind/buried-via ban never fires in KiCad 10.

The Audit's three main flags are right in substance. Two of them need firmer or broader wording (S7, S8), and both drafts have moved on since the Audit read them (S10).

**What I ran** (scratch folder `/private/tmp/claude-501/s/859286711241/scratchpad/chk-jlc/`):
- **The researcher's own test:** re-run unchanged (`run1/`). It reproduces exactly: 16 hits from the 1 oz file and 19 from the 2 oz file.
- **My own board:** `MakeCheckBoard.py` and `RunCheck.sh` build a 4-layer board with 14 more cases, each placed between the JLCPCB value and the file's value, so that one specific rule must be what fires. Runs:
  - `c1`: 1 oz file;
  - `c2`: 2 oz file;
  - `c0`: no rules file;
  - `c1m`: mask-to-copper set to 0.09;
  - `fix1`, `fix2`, `slot`, `viain`: the fixes below;
  - `vt`: via-type probes;
  - `bad`: parse-failure check.

---

## Blockers

### B1. The unconditional clearance rules override every net-class clearance
**Found:**
- `JLC copper clearance, 1 oz` (no condition), `JLC SMD pad to pad` and, in the 2 oz file, `JLC copper clearance, 2 oz outer` are custom clearance rules.
- In KiCad 10, a custom rule beats the net-class clearance (an implicit rule), even when the net class asks for **more**.

**Proof** (my board):
- A net class `HV` with 0.50 mm clearance and two HV tracks 0.30 mm apart: flagged with no rules file (`c0`, "netclass 'HV' clearance 0.5000 mm; actual 0.3000"). **Not flagged** with either rules file (`c1`, `c2`).
- The same happens to the Default class's 0.15 mm (1 oz) and 0.20 mm (2 oz) working clearances from BoardSetup §C. A 0.12 mm gap passes. The researcher's own test shows this too: its "0.12 mm gap passed" ran with Default at 0.15.

**Why it's a blocker:**
- BoardSetup §C says the net-class values give routing margin. They are never checked.
- On the power board, any clearance class set for the bus or motor nets (60 A continuous, 160 A peaks, on a board that drives) would be silently ignored.

**Fix** (tested in `fix1` and `fix2`; all three behaviours confirmed):
1. Delete `JLC copper clearance, 1 oz` from both files. Board Setup's `min_clearance 0.10` already enforces the floor, and net classes add to it. In `fix2`, a net class set to 0.05 is still held to 0.10 ("board minimum clearance 0.1000 mm").
2. Limit the pad rule to Default-class pairs:
   `(condition "A.Type == 'Pad' && B.Type == 'Pad' && A.NetClass == 'Default' && B.NetClass == 'Default'")`
   It still fires in KiCad 10 (`fix2`: pads 0.12 mm apart flagged by "JLC SMD pad to pad").
3. 2 oz file: delete `JLC copper clearance, 2 oz outer`. Set Board Setup `min_clearance` to **0.16** for 2 oz projects instead. It's a floor on every layer: inner layers get 0.16 where 0.10 would do, which costs the power board nothing.
   - Or keep the rule, limited to Default pairs as in step 2, and add the line "every net class must have clearance ≥ 0.16 mm".
4. Add a line to both headers and to BoardSetup: **"Never add an unconditioned `clearance` rule: it overrides every net class."**

### B2. "JLC no blind, buried or micro vias" never catches blind or buried vias in KiCad 10
**Found:**
- The condition tests `A.Via_Type == 'Blind/buried'`. That's KiCad 9's name; KiCad 10.0.6 reports `'Blind'`, so the condition is false for blind and buried vias.
- `disallow buried_via micro_via` also leaves out blind vias.
- The researcher's sentinel test proved only that the rule parses, not that it fires.

**Proof** (`c1`, `vt`):
- A blind via (F.Cu–In1) and a buried via (In1–In2) pass.
- Only the microvia is flagged.

**Fix** (tested; flags all three, and no through via):
```
(rule "JLC no blind, buried or micro vias"
	(constraint disallow blind_via buried_via micro_via))
```
`blind_via` may not be a KiCad 9 keyword, and in this format one unknown word kills the whole file (see S1).

---

## Should-fix

### S1. The files claim "KiCad 9/10", but they only work, and were only tested, on 10
- B2 already shows that 9 and 10 name via types differently.
- The researcher's `A.Hole` note is also "UNVERIFIED in 9".

**Fix:** change both headers and BoardSetup to "KiCad 10 (tested on 10.0.6)". Add: "re-test before using on any other version".

### S2. "Check the report for `Rule: JLC` lines" doesn't work on a good board
- A clean board has no violations, so it has no `Rule: JLC` lines either. Zero lines is what you'd see whether the file parsed or not.
- I confirmed the silent failure (`bad/`): with a bad property name, kicad-cli exits 0, prints nothing, and reports 0 hits.

**Fix:** in BoardSetup's "How to use":
- **Canary:** before each release check, run `test/` against the **project's own copy** of the rules file and expect the known hit count (16 for 1 oz, 19 for 2 oz; more once my cases are added).
- **Drift:** diff the project's `.kicad_dru` against this master copy.

### S3. The DRC command doesn't refill zones
- Clearance and edge rules matter most on pours. Without `--refill-zones`, DRC checks stale or empty fills.

**Fix:** `kicad-cli pcb drc --refill-zones --exit-code-violations --severity-all --format report -o drc.rpt <Project>.kicad_pcb`. Don't add `--save-board` in a check run.

### S4. `solder_mask_to_copper_clearance` is set to 0; set it to 0.09
- JLCPCB asks for ≥ 0.09 mm from a mask opening to a neighbouring trace (CAP, read again live today). The researcher left it at 0, reasoning that 1:1 mask plus 0.10 mm copper clearance covers it.
- That reasoning fails for any pad with its own mask margin (vendor footprints often have one).

**Proof:**
- A pad with a 0.05 mm local margin and a track 0.12 mm away (0.07 mm from the opening) passes at 0 (`c1`).
- At 0.09 it's flagged (`c1m`, "solder mask aperture bridges items"). There were no false hits elsewhere on the board.

**Fix:** set it to 0.09 in §A, in the script sketch and in `MakeTestBoard.py`.

### S5. The PTH annular ring is set to the absolute minimum, which may cost more
- The 1 oz file enforces 0.15 mm, the multilayer **absolute** minimum. JLCPCB recommends 0.20 mm.
- XTRA #14 (read again live today) lists "solder ring sizes" among the "extreme production processes" that cost more. No threshold is published.

**Fix:** raise the multilayer 1 oz PTH ring to **0.20 mm**. It's cheap: common THT footprints are 0.25–0.35 mm. Or keep 0.15 and state plainly in the file and the note that 0.15–0.20 may trigger a difficulty charge.

### S6. The files are 4/6-layer only, but one comment invites 2-layer use
- The track comment says "safe for 2-layer 1 oz too".
- For 2 layers, two values are too loose: the PTH ring must be ≥ 0.18 mm (not 0.15), and the plated slot ≥ 0.5 mm (not 0.35).
- The team's cost note lists a 2-layer 2 oz power board as an option.

**Fix:** either:
- state "4- and 6-layer only" in both headers and delete the 2-layer remark; or
- add a 2-layer variant (ring 0.18; 2 oz: track/space 0.16, ring 0.254).

### S7. 2 oz vias are unverified, and the 2 oz file still allows 0.2/0.45
- The 4-layer page (`sources/FourLayerPcb.txt`, the Min via hole row) lists the via options "with finished copper weight of H oz and 1 oz" only. Nothing published covers via sizes at 2 oz.
- The note and the 2 oz file don't mention this.

**Fix:**
- In the 2 oz file, set via `hole_size` min **0.30 mm** (with a diameter ≥ 0.55–0.6 mm). The power board's 0.3/0.6 mm vias already meet that.
- Mark 2 oz via sizes **UNVERIFIED** in the note, as a question for the Owner's quote.

### S8. Plated slots and PTH holes have no rule
- JLCPCB's multilayer plated-slot minimum is 0.35 mm. My 0.30 mm slot passed (`c1`).

**Fix** (tested, `slot/`):
```
(rule "JLC PTH hole and plated slot width"
	(condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole'")
	(constraint hole_size (min 0.35mm)))
```
- **Place it before `JLC castellated holes`.** When I appended it at the end, it overrode the castellated 0.5 mm hole rule, and a 0.4 mm castellated hole passed. That's the same last-rule-wins trap the researcher found, so after any edit, re-run every case.
- NPTH slots (1.0 mm minimum) are drawn on Edge.Cuts and can't be checked this way. Leave that as a written note.

### S9. Audit and capabilities note: Economic vs Standard (including 2 oz) leans optimistic
- The power board's Economic figure (≈ $65) depends on two unknowns. The note treats them as open; I think both lean towards Standard.
  - **2 oz:** the PCBA page says Economic is "Standard stack-up only, special stack-up is not supported" (read again live today). JLCPCB's published 4-layer standard stackups are 1 oz outer / 0.5 oz inner. That makes 2 oz outer unlikely on Economic. Still unverified until the Owner's quote.
  - **Reflow:** Economic's reflow is fixed at 255 ± 5 °C. The ZS hybrids' peak rating is still unread (my search didn't find it either). If it's under about 260 °C, Economic is out on that alone.
- Standard also needs edge rails and fiducials (PCBA), which adds panel area. The Audit says this for the main board only.

**Fix:**
- Budget the power board as **Standard (≈ $99 + packing + rails)** and treat Economic as an upside.
- Add the stackup line to the Audit's §2.1–2.2 and to the note's "Copper weight: Not stated" row.
- Make the ZS reflow check a precondition for Economic, not a side note.

### S10. Audit: press-fit (the flag is right; one check is missing, and the summary is firmer than the evidence)
**What holds up:**
- Nothing published offers press-fit insertion: not on CAP, PCBA, FAQ2 (read again live), or in a fresh web search.
- Recommending that we press the terminals ourselves, or use bolt-through holes, is sound.

**What to change:**
- **Wording:** the summary (#3) and flag table (#2) say "can't fit". The evidence supports "**no published press-fit service; unconfirmed**". The body's wording is already right.
- **Missed: hole plating.** CAP gives 18 µm *average* hole plating. Press-fit holes are commonly specified with a thicker minimum copper (IEC 60352-5 practice; **UNVERIFIED** for REDCUBE, since Würth's drawings were refused).

**Fix:**
- Add plating thickness, finished-hole range (JLCPCB 0.55–2.0 mm) and finish to the list to check against Würth's REDCUBE hole spec before choosing option 1.
- Note that pressing after assembly needs board support under the terminals, which have 16.8 mm hybrids nearby.

### S11. The Audit is a draft behind on both boards
- **Main board:** the Audit read Draft7 (704 parts). The branch is now **Draft8: 717 parts**, R723 27R, about 14 new parts.
- **Power board:** the Audit read Draft3. The branch is now **Draft4**: new 5.00 k 0.1 % R116 (C862232, probably Extended) and six net ties.

**Fix:** re-run the Extended/Basic counts and loading figures on Draft8 and Draft4. Name the drafts in the Audit's header. None of the flags change.

### S12. Assembly spacing is missing
- `sources/SmdMinSpacing.txt` (JLCPCB, Sep 09, 2026) gives recommended spacing between adjacent components. For example: QFN to anything 1.0 mm, QFP 1.0–1.25 mm, BGA 1.0–2.0 mm, 0402–0402 0.15 mm.
- It was saved but isn't in the note's source table or rules. It's part of "assembly limits".

**Fix:**
- Add the table to the note §2.
- Add a layout-checklist line for it.
- Optionally add courtyard rules for QFN/QFP/BGA. Test any new rule's property names first; one bad name disables the file.

---

## Nits

1. **Edge 0.30 mm** is needed only for Economic (FAQ2 #14). For a Standard-only board (the main board), 0.2 mm is JLCPCB's figure. Keep 0.30 as the team default; just say it's conservative. FAQ2 #14 also asks for *components* ≥ 0.3 mm from the edge, which no rule checks. Add it to the layout checklist.
2. **`JLC silkscreen to pads`** has no condition, so it also applies to silk-to-silk spacing (more warnings to wade through). Rename it, or restrict it to pads, and test the result. The rule does fire for silk near a pad (`c1`, a warning).
3. **Silk line width:** JLCPCB's 0.15 mm minimum is written about characters, but thinner graphic lines fade too, and KiCad can't check them. A 0.10 mm silk line passed. Add it to the footprint checklist.
4. **Castellated "hole to board edge ≥ 1 mm"** isn't encoded. Name it in the comment as manual.
5. **Mask web:** note black/white's 0.13 mm in BoardSetup §B as a one-line "if not green" instruction. It's in the note, but easy to miss.
6. **Duplicate hits:** `JLC hole to hole, pads` reports each pad–via pair twice. It's harmless, but it affects canary counts (S2).
7. **CU wording:** the copper-weight page lists outer copper as "1oz, 2oz (standard)", while BLOGCU says 2 oz is extra cost. The note should quote both. The live quote settles it.
8. **The PTH 0.28 mm rule** also applies to a *via* hole near PTH pad copper (the A/B swap), where JLCPCB's figure is 0.2 mm. It's slightly tight, and harmless.
9. **ESP32 placement (main board):** keep the module's antenna inside the outline, using a cutout or keep-out. FIX says parts overhanging the edge need a carrier or fixture.
10. **Through-hole pads in 2 oz pours** (the Micro-Fit, J301) need thermal reliefs, or the manual soldering JLCPCB does will struggle.
11. **Test coverage:** move my cases (`MakeCheckBoard.py`: netclass, edge 0.25, via 0.2/0.42 and 0.25/0.40, outer PTH 0.26, inner 0.29 vs outer 0.29, via hole to inner copper, blind/buried/micro, castellated, silk to pad, mask margin, 2 oz ring 0.17/0.20, slot, NPTH spacing, 2 oz pad web) into `test/`. Then every rule is proven to fire, not just to parse.

---

## What I checked and found right

**Numbers against saved and live pages.** These match the saved page and the live page (read today):
- CAP: track/space 1 oz (0.10 for 2-layer, 0.09 multilayer) and 2 oz (0.16 for 2-layer, 0.15 multilayer); via 0.15/0.25 and notes ①②③; PTH ring (2-layer 0.25/0.18, multilayer 0.20/0.15, 0.254 at 2 oz); via and pad hole-to-hole 0.2/0.45; inner via hole 0.2; inner PTH hole 0.3; pad to track 0.1; SMD pad to pad 0.15; via hole to track 0.2; PTH to track 0.28; NPTH to track 0.2; NPTH 0.50; plated slot 0.5/0.35; mask 1:1; mask web 0.10/0.13/0.20; silk 0.15 line, 1.0 mm text, 0.15 to pad; edge 0.2 routed and 0.4 V-cut; castellated rules.
- CU: the 0.09 mm and 0.16 mm rows.
- XTRA: #4, #8, #9 and #14 (the 20 % / 30 % rows).
- PCBA: the full Economic vs Standard table.
- FAQ2: #12, #14, #15 and #17.

That's well over 10 live spot checks. The stackup figures (7628 0.2104 mm, core 1.065 mm, inner 0.0152 mm) match IMP.

**Choices that are sound:**
- 0.10 mm to stay out of the 3.0–3.5 mil surcharge (0.09 mm is 3.54 mil, right on the edge);
- vias of 0.3/0.4 or 0.2–0.25/0.45;
- 0.16 mm where 2 oz sources disagree.

**Rules proven to fire with their custom names.** Along with the researcher's cases, I separated each rule from the others:
- edge 0.25 mm (`JLC board edge clearance`);
- 0.2/0.42 and 0.25/0.40 vias (small-via rule only); 0.3/0.40 passes;
- outer PTH hole to track 0.26 (`JLC PTH pad hole to copper`; the researcher hadn't exercised this one);
- inner 0.29 (inner rule), while 0.29 on an outer layer passes;
- via hole to inner copper 0.15 (`JLC hole to copper`);
- castellated 0.4 mm hole and 0.4 mm spacing (`JLC castellated holes`), with no false edge-clearance hit;
- NPTH-to-NPTH and NPTH-to-via 0.30 (pads rule, as errors);
- board-level silk text 0.8 mm (warning);
- 2 oz: rings of 0.15, 0.17 and 0.20 mm flagged (0.254 rule); outer 0.12 mm gap flagged; inner 0.12 mm passes; pads 0.18 mm apart flagged by the 0.20 mask web.

Severities are as intended: errors for copper, holes and annular rings; warnings for silk and text.

**Audit flags confirmed:**
- **ESP32-WROOM-32E-N4 (C701341):** "Standard Only", Extended. Saved page and live page (today) agree. Standard is also the cheaper tier for this BOM, by the Audit's formula, over any plausible Basic/Extended split.
- **C454279:** "SMT Assembly, Economic and Standard, 16.8 mm" (live).
- **Saved part pages** for C503479, C98732, C277384, C352820, C15127, C57112, C1589, C14663, C4175647 and C90964 match the Audit's Basic/Extended, Wave/SMT and PCBA-type claims.
- **Fees:** the PRICE figures and the through-hole cost sums check out.

**The capabilities note's marking is mostly clear:**
- §1.12 and the "Standard-price" rows separate standard from costlier;
- the gaps are marked UNVERIFIED or "no figure";
- blog vs spec precedence is stated.

What it lacks: the 2 oz via caveat (S7), the stackup hint for Economic (S9), the annular-ring cost trigger (S5) and assembly spacing (S12).

---

# Re-check (V2)

*Checker, 2026-12-23, after the researcher's V2. Read-only outside my scratch folder; KiCad headless. Runs are in `/private/tmp/claude-501/s/859286711241/scratchpad/chk-jlc/`: `v2run/` (the V2 test), `mut*/` (my mutation), `cy/` and `cy2/` (courtyard probes).*

## Verdict: **pass after fixes**

Both blockers are fixed, and the fixes are proven on the test boards. Every V1 finding is fixed or answered. Three small items remain, all should-fix and none a blocker:
- **R1:** a courtyard pattern catches parts it shouldn't.
- **R2:** the canary says PASS even when a project's copy differs from the master.
- **R3:** the claim that a 6.2 mm hole "stays drilled" isn't established.

Fix those, re-run `RunTest-V2.sh`, and the rules can go to layout. I don't need to see it again.

## 1. V1 findings: fixed or answered?

| # | Status | Evidence |
|---|---|---|
| B1 net-class override | **Fixed** | No unconditioned clearance rule remains. The HV class (0.50) flags tracks (K1) and pads (K16) with both files (`v2run`, "B1 check: 2"). |
| B2 blind/buried | **Fixed** | Unconditioned `disallow blind_via buried_via micro_via`: 3 hits in both files. |
| S1 KiCad 10 only | Fixed | Headers and BoardSetup V2. |
| S2 canary | Fixed, with a gap | Counts, rule coverage and the HV check all work. But a diff from the master isn't a failure (R2). |
| S3 DRC command | Fixed | `--refill-zones --exit-code-violations`; exit 5 seen on the test boards. |
| S4 mask to copper 0.09 | Fixed | K10 flagged ("solder mask aperture bridges"). |
| S5 ring 0.20 | Fixed | 1 oz file. |
| S6 4/6-layer only | Fixed | Headers and BoardSetup. |
| S7 2 oz vias | Fixed | 0.3/0.6 rule and Board Setup; marked UNVERIFIED. The 0.3/0.6 vias on the check board pass. |
| S8 slot rule and order | Fixed | Placed before the castellated rule; the researcher's mutation shows the count drops if it's moved. |
| S9 Standard budget | Fixed | Audit V2 §2.2: ≈ $170. The sum, the X-ray (110 × $0.49) and the loading (33 × $1.53) all check. |
| S10 press-fit | Answered | The lead chose bolt-through, so the press-fit question is closed (see section 5 below). |
| S11 drafts | Fixed | Draft8 at 9fb6f05 and Draft4 at 1a7b56c; C862232 checked (Extended). |
| S12 assembly spacing | Fixed, with a bug | The table is in BoardSetup V2 §D and courtyard rules are added. One pattern over-matches (R1). |
| Nits 1–11 | Fixed or answered | Edge comment, silk rule limited to pads (K17 not flagged), checklist items, black/white web, duplicate-hit note, CU wording, PTH-0.28 comment, ESP32 antenna, thermal reliefs, test cases moved into `test/`. |

## 2. Removing the 2 oz pad rule, and the 1 oz Default class at exactly 0.15

**2 oz: right.**
- Board Setup `min_clearance` 0.16 is a floor on every pair, so it already covers JLCPCB's 0.15 mm pad-to-pad figure.
- A 0.16 pad rule would *lower* the Default class's 0.20 for pads. That's the same override as B1.
- The 0.20 mask web also catches close pads (K14 flagged).

**1 oz: correct and safe, but the rule now does nothing.**
- With the Default class at 0.15, the class itself already holds every Default pad pair to 0.15. The rule only takes over the reporting: the test hit is named "JLC SMD pad to pad" instead of "netclass 'Default'".
- The strict requirement is "Default ≤ 0.15 while the rule exists". Raising Default is what would make the rule lower it for pads. "Exactly 0.15" is a stricter, safe version of that.
- **Nit (simpler):** delete the 1 oz pad rule too, as in the 2 oz file. Then the only rule left is "every net class ≥ 0.15" (BoardSetup §C), the "keep exactly 0.15" trap disappears, and the two files work the same way. Update the expected counts if you do.

## 3. Test runs

**`test/RunTest-V2.sh`, as shipped (`v2run/`):** **PASS.**
- Hit counts: t-1oz 15, c-1oz 31, t-2oz 30 and c-2oz 45, all as expected.
- Every rule fired at least once, and the HV check gave 2 with each file.
- The per-rule tallies match BoardSetup V2 §G.

**My mutation (`mut/`, `mutrun/`):** a project copy of the 1 oz file with the board edge loosened from 0.30 to 0.26 mm.
- The canary printed "DIFFERS from the master" with the diff, then **"PASS"**, and exited 0.
- No test case sits between 0.26 and 0.30 (the edge cases are 0.15 and 0.25), so the counts didn't move.
- So a loosened value passes as long as it stays clear of the test cases. → **R2.**

## 4. Courtyard rules on `A.Library_Link`

**What works:**
- Wildcards work in KiCad 10.0.6, and matching **ignores case**: `MyLib:qfn-16` matched.
- `TDSON-8` (the power board's FETs) matches, as intended.
- VSSOP, TSSOP and the ESP32 module don't match.

**The over-match (`cy/`):**
- `'*SON*'` also matches **`PowerBoardV1:CP_Panasonic_G16_VibrationProof`** (Pana*son*ic). That's the power board's own footprint for its 16 hybrids.
- It also matches `Crystal:Resonator_SMD_…` (Re*son*ator).
- Each was flagged at a 0.31 mm courtyard gap. On the power board, every hybrid would be held 0.5 mm off every neighbour for no stated reason, and the report would name the wrong rule.

→ **R1.**

**Smaller points:**
- **Spacing estimate:** the "0.5 mm courtyard gap ≈ 1.0 mm between parts" figure assumes 0.25 mm courtyards on both parts. KiCad gives small chips (0603 and smaller) 0.15 mm, so a QFN beside an 0603 comes out at about 0.9 mm. Say "about 0.9–1.0 mm". It's guidance either way.
- **Comment vs code:** the QFN rule's comment says "Severity error", but the rule has no `(severity …)` line. It's an error only because the project's `courtyards_overlap` severity is error. Either add `(severity error)` (test it) or reword the comment.

## 5. Audit V2: bolt-through terminal notes

**18 µm plating:** the arithmetic is right.
- π × 5.3 × 0.018 ≈ 0.30 mm² (M5); π × 6.4 × 0.018 ≈ 0.36 mm² (M6).
- The conclusion is sound: clamp copper on both faces, and stitch the inner layers with vias, not the barrel.
- **Nit:** comparing the barrel to "a 4.3 mm wide 2 oz track" misleads. The barrel is only 1.6 mm long, so its resistance is about 0.09 mΩ (≈ 0.6 W at 80 A, estimate). It's a hot spot, not a long thin track. Compare by resistance and heat, or just say "don't rely on it". Also, 18 µm is an *average*, so the thinnest point is lower.

**6.2 vs 6.4 mm hole:** the tolerance math is right.
- 6.2 finished with +0.13 / −0.08 mm gives 6.12–6.33 mm, which still clears an M6 bolt (≤ 5.97 mm).
- **"Stays drilled" isn't established.** JLCPCB drills plated holes oversize to allow for plating. A 6.2 mm *finished* hole likely needs a tool of about 6.3 mm, which is right on CAP's "≥ 6.3 mm is routed" boundary. CAP also doesn't say whether that limit means finished or drilled size.
- **Routing isn't a problem anyway.** JLCPCB routes and plates big holes as a matter of course, and no extra charge for it is published. 6.4 mm is also the normal ISO 273 fine clearance hole for M6. 6.2 mm leaves only about 0.15 mm of diametral clearance, plus ±0.075 mm hole position, for a bolt that may also have to line up with a lug or heatsink.

→ **R3.**

**Stitching via count:** right.
- 150,000 holes per m² is 1,500 per 100 × 100 mm.
- 6 × 50–100 vias plus FET thermal vias is a few hundred to about 1,000: under the limit, but count it at layout. Agreed.
- Per-via current is correctly marked UNVERIFIED, and "size it at layout with a source" is the right instruction.

## Should-fix (V2)

**R1. Tighten the SON pattern.**
- Change `'*SON*'` to `'*SON-*'` in both files (A and B).
- Tested in `cy2/`: TDSON-8, the QFN, the QFP and lowercase `qfn-16` still match. Panasonic and Resonator no longer do. The check board's counts are unchanged.
- Name project QFN/SON footprints with the package code followed by a dash, e.g. `…SON-8…`.
- Add a test case: a footprint named `*Panasonic*` 0.3 mm from an 0603 must **not** be flagged.

**R2. Make the canary fail on a diff.**
- In canary mode, set `FAIL=1` when the copy differs from the master. A project-specific change belongs in a new dated master, as BoardSetup §How to use step 1 already says.
- Also add a pass case just inside each limit the test doesn't bracket yet: the edge at 0.31, and a 2 oz via at 0.3/0.55, which must fail on diameter.

**R3. Audit V2 §2.3: present 6.2 mm as an option, not a fix.**
- Say: "6.2 mm may or may not stay drilled (JLCPCB drills plated holes oversize; whether the 6.3 mm limit is finished or drilled size isn't published). Routed plated holes are normal at JLCPCB. Keep 6.4 mm (the ISO fine clearance for M6) unless the Owner's quote says routed holes cost more."
- Keep the barrel-plating conclusion, and fix the comparison as in section 5.

## Nits (V2)

1. Delete the redundant 1 oz pad rule (section 2).
2. Courtyard spacing: say "about 0.9–1.0 mm", and settle the severity comment (section 4).
3. The 2 oz test boards trip the 2 oz via rule 17 times with 1 oz via sizes. That's fine for coverage, but add one 2 oz-specific bracket (0.3/0.55 fails, 0.3/0.6 passes) so the count means something.

---

# Costing check (Costing-MinQty-2026-12-23)

*Checker, 2026-12-23. I checked `Costing-MinQty-2026-12-23.md` and `.csv`. JLCPCB's fees, part data and source pages were read from the saved copies and, where they render, from JLCPCB's live pages. No account, no quote, no upload.*

## Verdict: **pass after fixes**

The arithmetic is right throughout, and recommendation B holds; if anything the case for it is stronger. But "about $1,115" isn't yet the figure for a working robot. Before it goes to the Owner:
- the bought-elsewhere items need adding (C3);
- tax and duty need flagging as material (C4);
- the "assemble the bare spares later" idea needs correcting (C2).

None of this changes which option to pick.

## 1. Is 2 really the minimum?

**Yes, and better sources than the blog say so:**
- **PCBA capabilities page** (saved `PcbaCapabilities.txt`, read again live today): "Order Volume: 2 - 50 pcs" (Economic), "2 - 80000 pcs" (Standard).
- **PCB prototype assembly page** (saved `PrototypeAssembly.txt`, read again live today): "The minimum order quantity is 2 boards."
- **Shortage Preference Guide** (help centre, updated Sep 09 2026, read live; not saved): "If the PCBA quantity is less than the PCB quantity, the 'Accept Shortages' option becomes available". So assembling 2 of 5 is an ordinary order-form choice.
  - **Nit:** keep the default **"Require Full Quantity"**. With "Accept Shortages", JLCPCB may ship fewer bare boards, and the bare boards are the spares.
- **Five bare boards:** the smallest quantity on JLCPCB's 4-layer price options is 5 pcs (`FourLayerPcb.txt`).

**Fix:** cite PCBA and the prototype page instead of BLOGCOST, and add the shortage-guide line.

## 2. Fee arithmetic: correct

Every fee line matches PRICE (Oct 22 2026) and FIX.

| Line | Main, 2 | Power, 3 | Check |
|---|---|---|---|
| Setup / stencil / fixtures | 25.56 / 8.21 / 16.42 | same | ✓ per design; 2 fixtures for 1–29 boards (FIX) |
| Loading | 160 × 1.53 = 244.80 | 32 × 1.53 = 48.96 | ✓ (33 power lines less the through-hole J301; BLOGCOST: through-hole carries no loading fee) |
| SMT joints | 2,013 × 2 × 0.0016 = 6.44 | 713 × 3 × 0.0016 = 3.42 | ✓ |
| Through-hole | 173 × 2 × 0.0164 + 3.58 = 9.25 | 24 × 3 × 0.0164 + 3.58 = 4.76 | ✓ |
| X-ray | 8 × $1.64 = 13.12 (1–10 tier) | 42 × $0.82 = 34.44 (11–50 tier) | ✓. Power ×2: 28 × 0.82 = 22.96 ✓. Power ×4: 56 × 0.49 = 27.44 ✓ (51–200 tier) |
| Confirm / packing | 0.45 / 0.52 | 0.45 / 0.51 | ✓ (packing is within a cent) |

**Totals re-added from the CSV:**
- Main $641.99; power ×2 $363.49, ×3 $436.40, ×4 $491.67; shipping $35.
- A $1,040.5, **B $1,113.4**, C $1,168.7. The B − A difference is **$72.9**. All match the note.
- Part lines: buy × unit = cost on every row but one (C3, the thermal cutoff).

**Nit:** the headline says "$1,110 ($1,010–1,270)"; the table says "$1,115 ($1,010–1,275)". Use one.

## 3. Parts lines spot-checked (19 lines)

I checked each line against the price breaks, SMT minimum (`leastPatchNumber`) and attrition (`lossNumber`) in the saved JLCPCB page data.
- **Lines checked:** C701341, C454279, C122552, C694475, C145537, C352820, C1858395, C701649, C181233, C14663, C862232, C93965, C90964, C15725, C4175647, C503479, C277384, C98732, C25804.
- **Result:** every unit price is the right break for its buy quantity, and every buy quantity follows the stated model. Examples:
  - IPT007N06N: $3.5241 for 1–9 and $3.039 for 10–29. That break is why the third power board is cheap.
  - NTMFS: 32 at $0.4688 (30–99).
  - 100 nF: 182 + 15 attrition = 197.
  - C862232: needs 10, so bought at the 20 minimum.
  - Hybrids: $1.3657 for 30–249.
- **Pre-order minimums:** C352820's 11 and C1858395's 14 are the pages' `preMinPurchaseNum`. ✓
- **Live pages** confirm part identity, class and PCBA type but don't render prices or stock to a text fetch. So the price check rests on the saved copies (sha256-logged, read today).

**A risk the note should state (C5):**
- `preMinPurchaseNum` on these pages works out to about **$10 of parts per line**. Examples: 235 × $0.0486, 3 × $3.74, 2,006 × $0.0066.
- If a part shows no JLCPCB stock at order time, it needs a pre-order at that minimum.
- **Worst case**, if every currently-priced Extended line had to be pre-ordered: **+$205 on the main board and +$88 on the power board.** That's my calculation from the saved data. It's a ceiling, not a forecast. The note's model (in-stock Extended parts have no minimum, PartsLibraryOwn) is right while the stock holds.

## 4. PCB estimates and the 6-layer option

**Main board, 200 × 160 mm, 4 layers, 1 oz, 5 pcs, ~$55 ($40–75):** sensible.
- The area charge at the 2024 small-batch rate is about $11 (0.16 m² × $70.6).
- NewsDiscount4Layer's worked example adds about $36 of fixed charges on top.
- Standard PCBA's edge rails make the board slightly larger.
- BLOGCOST's own 140 × 75 mm 4-layer board, 2 assembled from 5, came to $140 a board, parts and PCB included. That's consistent.

**Power board, 100 × 100 mm, 4 layers, 2 oz outer, POFV, 5 pcs, ~$98 ($60–150):** plausible, and correctly labelled as from memory.
- The two add-ons (2 oz and 4-layer via-in-pad) have no published price.
- Nothing published says 2 oz outer and 4-layer POFV can be ordered together. Add that to the quote questions.

**6 layers with free via-in-pad: worth quoting. It costs only a line on the same quote.**
- **Published data point:** JLCPCB cut "6-layer PCBs (≤100x100mm) from $60 to just $35" (`NewsFreeViaInPad.txt`, Apr 2024). That's already in `sources/` but the costing doesn't use it.
- **Compared with:** the costing's own 4-layer guess of about $8 base + $45 via-in-pad, before 2 oz. 6 layers also brings two more planes for the bus currents.
- **Two things against it:**
  - 6+ layers can't have HASL (CAP), so ENIG at extra cost.
  - 2 oz outer on a 6-layer standard stackup is UNVERIFIED, as the note says.

## 5. What's missing

**C1. Tax and import duty.** They're excluded, but only in the small print. They depend on the Owner's country and the shipping terms, and can add **20 % or more** (VAT and/or tariffs on goods from China).
- **Fix:** put a line in the headline: "before tax and duty, which could add about $200–300 or more depending on country; JLCPCB's checkout shows any tax it collects".
- I haven't guessed the Owner's country.

**C2. Assembling the bare spares later at JLCPCB is probably not possible.**
- JLCPCB's assembly flow builds on PCBs made in the same order. I found nothing published that lets you send boards back (UNVERIFIED, but that's my understanding of the service).
- So the 3 bare main boards and 2 bare power boards are spares for hand assembly or another assembler, not for a cheap re-run.
- **Consequences:**
  - The "later spare" figure in the B-vs-A argument should include **new PCBs (~$60–150)**, making it about **$330–480**, not $250–300.
  - The note's line that "assembling them later costs a new order's fixed fees" should be reworded.

**C3. Bought outside JLCPCB and not costed.** The note lists some of these as Owner purchases but prices none of them, and the cable parts aren't listed at all. Add them as one EST block:
- **Heatsink ×3** (~100 × 100 × 25 mm finned; power README A3) and **insulating gap pads ×3** (1 mm, about 100 × 100 mm).
- **Bus and motor hardware:** M5/M6 bolts, ring lugs, washers and locking nuts for 6 terminals per power board, plus M3 mounting screws and standoffs.
- **Thermal cutoff F703:** the CSV row has unit $1.00 but cost **$0.00**, the only line where buy × unit ≠ cost. It's excluded because "we fit it", but it still has to be **bought** (×2, plus a spare).
- **Mating halves and cables:**
  - Micro-Fit 3.0 2×12 receptacle housings: 4 per robot (main J1802/J1803 to two power J301s);
  - crimp terminals: 24 per housing, plus spares;
  - XT60 plug;
  - Micro-Fit 1×2/1×4/1×8 and Mini-Fit Jr housings for the main board's other ports;
  - wire.
- **Crimp tool:** a genuine Molex tool is expensive, a generic one much less. Any tool is the Owner's purchase.
- **Already listed but unpriced:** blade fuses and the H7 module. Assumption A4 says V1 works without the module, so say whether it's in scope.

**C4. Shipping:** $35 (20–60) is reasonable for one DHL-class parcel. Fine as it stands.

## 6. B over A

**Recommendation B holds, and is cheaper than the note thinks:**
- **The third power board now:** +$72.9 (verified).
- **Later instead:** a second Standard order's fixed fees ($99.15), at least 2 boards' parts (about $136), X-ray and joints (about $30), shipping (about $35), and, per C2, **new PCBs (about $60–150)**. That's roughly **$330–480**, for a spare that would arrive weeks later.
- **Also say:** option C, a full spare set, costs only **$55 more than B** ($1,168.7 vs $1,113.4). The 56 X-ray parts drop into the $0.49 tier, so the fourth board costs less than the third. Give the Owner that as a one-line alternative; recommending B stays reasonable.

## Fixes before it goes to the Owner

1. **Minimum quantity:** cite PCBA's "2 – 80000 pcs" and the prototype page's "minimum order quantity is 2 boards". Add the shortage-guide line ("Require Full Quantity").
2. **Bare spares (C2):** reword them as hand-assembly spares, and raise the later-spare figure to about $330–480.
3. **Tax and duty (C1):** add the headline caveat.
4. **Items bought elsewhere (C3):** add a costed EST block (heatsinks, gap pads, terminal hardware, thermal cutoff, mating housings, crimps, wire, crimp tool). Fix the thermal-cutoff row. A full BOM isn't needed: one total with a range is enough for the Owner.
5. **Pre-order risk (C5):** add one line: "if a part is out of JLCPCB stock at order time, its line costs at least about $10 (pre-order minimum); worst case +$290 across both boards; the BOM tool at quote time shows it."
6. **PCB quote questions:** list the 6-layer option with its published $35 data point, and ask whether 2 oz and 4-layer POFV can be combined.
7. **Option C:** mention it as +$55. Make the headline and table totals agree.

---

# One-pager read (Reports/2026-12-23-FirstBuildCost.md, branch MinQtyCosting, 7b024dd)

*Checker, 2026-12-23. Read-only: `git show` of the one-pager, its chart and its copied Detail/Data files, plus `Tools/Scripts/mk_cost_chart.py`.*

## Result: **OK after two fixes.** Every number is faithful to the costing and my check.

**Numbers I checked:**
- **Totals:** A ≈ $1,040, B ≈ $1,115 ($1,010–1,275), C ≈ $1,170 (+$55).
- **Spare power board:** +$73 now against $330–480 later.
- **B's main lines:** loading $245, setup $100, parts ≈ $460, power PCB ≈ $98 est.
- **Pre-order worst case:** ≈ +$290.
- **Tax and duty:** "20 % or more".
- **Chart:** the generator's stacks sum to $1,040, $1,114 and $1,169, which round to the labels shown.
- **The 245 °C / 40 s remark** matches Audit V2's Panasonic Profile A section.
- **"Require Full Quantity"** and the 6-layer quote line are in.

## Fixes

1. **The linked "Details" file contradicts the one-pager.**
   - `2026-12-23-FirstBuildCost-Detail.md` is a byte-for-byte copy of the **unfixed** costing note, and `-Data.csv` matches the costing CSV.
   - **Detail.md still says:** $1,110 ($1,010–1,270); a later spare at "$250–300"; BLOGCOST as the minimum-quantity source; "assembling [the bare spares] later costs a new order's fixed fees".
   - **Data.csv still has:** the thermal cutoff at $0.00.
   - **Fix:** apply the costing-check fixes to `Costing-MinQty-2026-12-23.md`/`.csv`, then re-copy both. Or, at minimum, add a top line to Detail.md: "Superseded where it differs from the one-pager and Review-2026-12-23.md 'Costing check'."
2. **"Not in the total yet" gives no size.**
   - The Owner sees $1,115 with a list, but no idea whether the list is $20 or $500.
   - **Fix:** add one rough line. My own estimate (EST, not from JLCPCB, prices from general market knowledge):
     - heatsinks ×3: $45–120;
     - gap pads ×3: $15–45;
     - terminal hardware and M3 screws/standoffs: $15–30;
     - cable halves, crimps, XT60 plug and wire: $30–60;
     - thermal fuses: < $10;
     - **so about $100–250**, plus a crimp tool (about $30 generic, $300+ for a genuine Molex) if we don't have one.
   - The researcher should firm this up from real listings before the order.

## Nits

- **"We're merging duplicate part types to save about $30–45"** reads as decided, and as if the lines were duplicates. They're near-values (13 different 0.1 % resistors, 18 logic lines), and merging is a design change on the main board. Say "**merging** similar part types **could** save about $30–45".
- **Setup line:** "Setup and stencils: $100" also covers the fixtures. Say "setup, stencils and fixtures".
- **Sources:** "at least 5 bare boards" comes from JLCPCB's PCB quantity options, not from the assembly capabilities page cited beside it. Cite both, or drop the citation for the 5.
- **Missing items:** blade fuses (in the costing's "bought separately" list) and M3 mounting hardware aren't in "Not in the total yet".
- **Quote list:** add "can 2 oz copper and 4-layer filled via-in-pad be combined?" (costing-check fix 6).
- **Reflow remark:** say it's a request in the remark, not something JLCPCB has confirmed. Audit V2 notes that their time above 217 °C isn't published.
- **Chart:** it shows central values only. Add "ranges in the table" to the subtitle, or whiskers.

---

# Wheel sensor check (Jobs/2026-12-RobotBoard/Research/2026-12-23-WheelSensorOptions.md)

*Checker, 2026-12-23. Read-only. Saved datasheets read as text with pdftotext; three web pages fetched. Board circuit taken from `Reviews/2026-12-23-MainBoard-Draft11-CheckerReview.md` §3. No heavy runs.*

## Result: **OK after fixes.** The recommendation (ZF for the first robot, ATS667 later, not the LJ12A3) stands. The sources are faithful. Four fixes, mainly the board notes and the cost.

## 1. Sources spot-checked (7)

| Source | Claim in the note | What the source says | Verdict |
|---|---|---|---|
| [S1] Lorentzzi | LJ12A3 500 Hz, 15×15×1 mm St37 target, 6–36 V, NPN NO, 200 mA | Same: "up to 500 Hz", 15×15×1 mm St37-2, 4.0 mm non-flush, DC 6–36 V, NPN NO, 200 mA. It doesn't say "open collector", and gives no residual voltage or leakage. Its cable length disagrees with itself (1.2 m vs 2 m) | OK |
| [S2] datasheetcafe | 500 Hz, 12×12×1 mm mild steel, setting distance 0–3.2 mm, 300 mA | Same. No residual voltage, leakage or output-stage detail | OK |
| [S11] ZF datasheet (saved PDF) | 15 kHz; 5–24 V; 3/6 mA; NPN open collector, sinking, 20 mA; 1.5 mm gap; pull-ups 1k @ 5 V, 2.4k @ 12 V; target 5 / 2.5 / 10 / 6.35 mm | All the same. Also: 30 V max input, 24 V reverse, "external pull-up resistor is required … between the output and Vcc". The GS100502 has 20 AWG × 1 m leads, -40 to 125 °C | OK |
| [S12] Master Electronics, ZF GS100502 | "No longer being manufactured", 2,011 in stock, $34.85 / $29.50 | Same text and stock. Price breaks: 1 $34.85, **5 $30.69**, 10 $29.50. **But it also shows 357 on order and a 20-week factory lead time**, so the status is mixed; see fix 4 | OK, add the 5-off price |
| [S6] Autonics PR (saved PDF) | PR12-2DN 1.5 kHz, 0–1.4 mm, low level up to 1.5 V; test target spaced 2× | Same (PR12-2D column, residual "Max. 1.5V"; note ※1 quoted correctly) | OK |
| [S8] Allegro ATS667 (saved PDF) | 4.0–24 V, UVLO ≤3.95 V, open collector, 0–12,000 rpm on the 60-0 target, 0.5–2.5 mm (3.1 mm max) gap, reference target 120 mm OD, 3°/3°, 3 mm deep, 6 mm face | All the same | OK |
| Arithmetic | 10 mph on a 15 cm wheel, 40 teeth → ~380 Hz, 11.8 mm | 4.47 m/s ÷ 0.471 m = 9.49 rev/s; × 40 = 380 Hz; 471/40 = 11.8 mm | OK, but see fix 2 |

## 2. Board fit

The board, per Draft11 §3: per-channel LDO at 5.16 V or 11 V. A pull-up to that same rail (about 10k; I inferred that from the review's 1.9 mA at 24 V, so check it in the schematic). Then a 10k series resistor, 1 nF, a 5.1 V zener and a Schmitt on 3V3_PERIPH with VT+ ≤ 2.22 V and VT− ≥ 0.84 V.

**ZF GS100502: fits.** It's a three-wire NPN open collector (sinking), not push-pull and not a two-wire current output. ZF requires a pull-up from the output to Vcc, and that is what the board has.
- **Use the 11 V setting.** 5.16 V is legal, but only 0.16 V above ZF's 5 V minimum, before LDO tolerance.
- **Low:** ZF gives no saturation voltage. A Hall open collector sinking ~1 mA will be well under the 0.84 V VT− (EST). Measure it on the bench.
- **High:** clamped to ≤ 5.4 V by the zener, as for the ATS667.
- **Pull-up value:** ZF's chart says ~2.2k at 11 V (1.8k @ 9 V, 2.4k @ 12 V). The board's ~10k gives ~1.1 mA, well inside the 20 mA limit. ZF doesn't say why it wants a lower value; rise time with 10k + 10k into 1 nF is ~20 µs, which is fine at 380 Hz to 1 kHz.
  - Either bench-test it with 10k, or fit 2.2k on the ZF ports.
  - If you fit 2.2k: the 24 V-on-SIG back-feed (Draft11 nit 4) gets worse, (24 − 11)/2.2k ≈ 5.9 mA. That's more than the ZF's 3 mA typical draw, so WSn_PWR can rise even with the sensor connected. It's an unlikely fault, but keep it in mind.

**LJ12A3 (NPN): fits on 11 V only, with one real risk.**
- **It can't run on 5.16 V.** It needs at least 6 V.
- **Internal pull-up or LED to V+:** harmless here, because the sensor's V+ and the board's pull-up are the same 11 V rail and the zener clamps the input. That answers the note's "no source either way" worry for this board. Keep the rule: never pull up to a different rail.
- **The risk is the low level.** No LJ12A3 source gives a residual voltage. Clones with the indicator LED in series with the output can sit around 1–1.5 V when on (EST, the same issue as the PR12-2DN's 1.5 V). The Schmitt's VT− can be as low as 0.84 V, so a sensor sitting at 1–1.5 V might never read as low. Measure before trusting it.

**Fix 1 — the note's "Board notes for the lead" are wrong for this board.** "Pull up to the board's logic rail" isn't what the board does, and it shouldn't change. Replace it with:
- the board pulls up to the channel's own supply, which is right for all three open-collector options;
- ZF: use 11 V, and pick the pull-up (10k or about 2.2k) on the bench;
- LJ12A3: 11 V only, and measure the low level against VT− = 0.84 V.

## 3. The derating argument: sound

- IEC test geometry: target = face width (or 3 × Sn), spaced 2× apart, at Sn/2. That matches P+F and Autonics ※1. For a 12 mm, 4 mm-range sensor, 3 × Sn = 12 mm, so 12 mm teeth with 24 mm gaps is right.
- Timing: 0.67 / 1.33 ms on the test target at 500 Hz, against 1.34 / 1.29 ms on the ring at 380 Hz. Both are correct, and "already marginal" is fair, since the off-time is about 3 % short.
- The main point (a 5.8 mm gap is half the 12 mm face, so an unshielded sensor never fully releases) is the right one. It's correctly marked as reasoning, not a rating.
- The 0.73 / 0.83 Siemens factor is flagged as unverified; fine.

**Fix 2 — the tooth pitch assumes the ring is as big as the wheel.** 11.8 mm is the wheel's 471 mm circumference ÷ 40. A steel ring on the hub or inside the rim will be smaller, and the pitch shrinks in proportion (the frequency doesn't change):
- 40 teeth on a 120 mm ring: 9.4 mm pitch;
- 40 teeth on a 100 mm ring: 7.9 mm pitch.

That makes both the derating and the ZF gap problem worse. State the ring OD the numbers assume, and redo the pitch once the mechanical team picks one.

**Also say, for the ring design:** ZF's guideline isn't just the 10 mm gap. It also asks for 5 mm tooth height and a 6.35 mm thick target (the ATS667 reference: 3 mm deep, 6 mm face). A ring laser-cut from 2–3 mm sheet is under both, which is another "must test" item.

## 4. Tooth count: my view

Frequency depends only on tooth count: 9.49 rev/s × N, so 20 teeth → 190 Hz, 24 → 228 Hz, 40 → 380 Hz. Pitch depends on ring OD.

| Ring OD | Max teeth meeting ZF's guideline (gap ≥ 10 mm, tooth ≥ 2.5 mm; ~5 mm teeth in brackets) | Max teeth at the LJ12A3's test geometry (36 mm pitch) |
|---|---|---|
| 150 mm | 37 (31) | 13 |
| 120 mm | 30 (25) | 10 |
| 100 mm | 25 (20) | 8 |

- **ZF: yes, 20–24 teeth fixes the guideline** on any ring of about 100 mm OD or more. On a ring near wheel size, ~30 teeth also fits. A coarser ring is the cheapest way to turn "below guideline, must test" into "within guideline, confirm on the bench".
- **LJ12A3: better, but still not good.** At 20–24 teeth the gaps (about 10–15 mm) are about the size of the sensor face, not twice it. Timing gets comfortable (about 2× the test's on/off times at 230 Hz). Release on the gap is likely at a 1–1.5 mm air gap, but it's unrated (EST). I'd call it "might work, bench-test", not a fix. Its other problems remain: clone quality, unknown low level, an unshielded field near a steel hub, and no IP rating you can rely on. Only ~10–13 teeth matches its test geometry.
- **Resolution lost:** one count per 19.6 mm (24 teeth) or 23.6 mm (20) of travel, against 11.8 mm at 40 (half that if firmware counts both edges). That's 15–18° per tooth, against 9°.
  - For odometry this doesn't matter; grass slip is bigger.
  - For speed, firmware must time the period between edges, not count per window, at any tooth count: even 40 teeth gives under one count per 10 ms below ~2.6 mph.
  - The real cost is low-speed lag. At 0.1 m/s an edge arrives every ~200 ms (24 teeth) against ~120 ms (40), so stopped/creeping detection is slower and the zero-speed timeout is longer.
- **Recommendation:** keep the teeth variable as the Owner said. Make teeth-per-rev a firmware setting (the board doesn't care). For the first ring with the ZF, go to **about 24 teeth** with ≥ 10 mm gaps, 5 mm deep, in thick low-carbon steel, and bench-test 24 against 40 if a 40-tooth ring is cheap to cut too. The coarser ring also makes 1 kHz board headroom irrelevant: the max is ~230 Hz.

## 5. Cost per robot

- **The ZF figure is right:** 5 × $30.69 (the 5-off break) = $153.45 ≈ "~$150". Per robot, 4 × $30.69 ≈ $123. The note's $118–139 uses the 10 and 1 prices; fine.
- **Missing (fix 3).** Add a line "not in the ZF price" with:
  - shipping and tax (same point as costing check C1);
  - **the tone rings**, 4 per robot (thick low-carbon steel, cut or machined; uncosted, maybe ~$10–30 each EST);
  - **sensor brackets**, 4 per robot (printed or bent steel, ~$1–5 each EST). Check whether the GS100502 ships with M12 jam nuts; the datasheet text doesn't say;
  - **the board-end connector**: mating housing and crimps rated for the ZF's 20 AWG leads (~$1–3 per channel EST), and a check that J2001–J2004 accept 20 AWG;
  - **extension or splice** if the run from wheel to board is over the ZF's fixed 1 m lead;
  - strain relief or glands where the cables enter the enclosure, and sleeving near the wheel.
- **Worth one line:** the **GS100501** is the same sensor with an M12 4-pin connector (IEC 60947-5-2) instead of fixed leads. Off-the-shelf M12 cordsets set the length and make a wheel sensor a 1-minute swap. It's rated to 105 °C rather than 125 °C. Price not checked.

**Fix 4 — "no longer manufactured" needs the full picture.** The same page shows 357 on order and a 20-week factory lead time, so it may be end-of-life with final builds still running. Advice either way: if the ZF is the long-term pick, buy the spares for the planned robots now. Otherwise treat it as a first-robot part and move to the ATS667, as the note already says.

## Nits

- The table's margin column judges the LJ12A3 at 1 kHz ("0.5× fails"). 1 kHz is board headroom, not a need at 40 teeth and 10 mph. Say so in the column note.
- Name the Draft11 review as the source for the board's input thresholds, so the Owner sees the "fits" claim is checked.

---

# Sensor one-pager read (Reports/2026-12-23-WheelSensors.md, branch WheelSensors, 8cf7773)

*Checker, 2026-12-23. Read-only: `git show` of the one-pager, its chart SVG, the PDF (pdftotext; 2 pages) and the Detail copy. I didn't run mk_sensor_chart.py; I checked the SVG it produced.*

## Result: **OK after three fixes.** The prices, frequencies and tooth-count numbers match the sensor note and my check. The PDF text matches the markdown word for word. The chart bars are to scale (2.39 px per $ on every bar and range) and agree with the table.

**Numbers I checked:**
- **4 sensors:** LJ12A3 $16–28, ATS667 $32–48 (4 × $8–12), ZF $118–139 (4 × $29.50 / $34.85), PR12-2DN ≈ $164 (4 × $41).
- **Buy 5 ZF, about $150:** 5 × $30.69 = $153.
- **Frequencies:** 500 Hz / 12 kHz / 15 kHz / 1.5 kHz; 228 Hz at 24 teeth; 20 mm against 12 mm per count.
- **ATS667 work:** "about 4 h" is 4 × 45–60 min, about 3–4 h. Fine.
- **"About a third":** $32–48 against $118–139 is 27–35 %.
- **ZF status:** "about 2,000 in stock, more on order".
- **Gap guideline:** 10 mm; "≥ 100 mm ring" is right.
- **Sources:** 21, and the corrections are at the top of the note, as claimed. The Detail copy has them too.

## Fixes

1. **"Detecting a stop takes about 200 ms instead of about 120 ms at walking pace" is wrong.** Those figures are at **0.1 m/s (creeping)**. At walking pace (1.4 m/s) a pulse comes every ~14 ms against ~8 ms. Say "when creeping at 0.1 m/s (a slow crawl)".
2. **"Each wheel channel … is fused on its own" isn't true of Draft11.** Each channel has its own LDO current limit (51–200 mA), and all four share F2001 (1 A). A per-channel PTC is still the lead's open pick (Draft11 S2(a)). Say "current-limited on its own" unless the PTCs have gone in.
3. **"The board takes any of these" overstates it, and contradicts the LJ12A3 bullet just above.**
   - The board *powers* all four (the LJ12A3 and PR12-2DN on 11 V only).
   - But the LJ12A3's "on" voltage is unknown, and the PR12-2DN's can be up to 1.5 V. Either may not read below the Schmitt's 0.84 V.
   - Say: "The board powers any of these; the ZF and ATS667 read cleanly; the two inductive ones need a bench check of their 'on' voltage."

## Nits

- **Autonics "Works" at 380 Hz** (table and green bar): the note says "likely OK at 380 Hz on our ring; 1 kHz not assured". Make it "Likely works", or give the bar the amber colour. Zoro also lists it as discontinued.
- **ATS667 cost:** add the one-off ~$60 potting kit, so "a third of the cost" isn't read as the whole saving. The hours are per robot.
- **Chart subtitle** "Tone rings and brackets cost the same for every option": not quite. The ATS667's holder is its own bracket, and the LJ12A3 would want a far coarser ring. Say "Tone rings, brackets and shipping not included" instead.
- **"Teeth about 6 mm wide with 6 mm gaps"** holds only if the ring is the full 15 cm across. Add "or smaller on a hub-sized ring".
- **Not in the prices:** add "extension cable if a run is over the ZF's 1 m lead", as in the note's correction 3.
- **"Detail and 21 sources" points at Jobs/… in ElectricalTeam.** The branch also carries `Reports/2026-12-23-WheelSensors-Detail.md`; point at that too, since it's next to the page.
