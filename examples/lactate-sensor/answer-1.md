I ran the Fig1 Atlas (Nature family) workflow on your draft. Below are five templates and my pick; I stop here
until you choose.

**What your Figure 1 must argue:** a new sensor can be built, and its response to its target is specific and
calibrated — so that the slice measurements later in the paper can be believed. That is a `tool-validation`
figure. Your "the electrode cannot resolve this" point is a second, `gap-framing` move; the atlas suggests you
either give it one panel inside the validation figure or save it for Figure 2, but do not let it lead.

Worth knowing before you choose: in this literature **26 of 80 Figure 1s contain no results at all**, and only
6 of 80 are self-contained. Nobody will expect Figure 1 to prove the biology. It has to buy you trust.

Searches I ran:

```bash
python3 scripts/search.py --role tool-validation --limit 40
python3 scripts/search.py --role tool-validation,concept-schematic --tags method-development,in-vitro-validation --limit 30
python3 scripts/search.py "new instrument validated against a known standard, calibration curve" --semantic --limit 20
python3 scripts/search.py --role system-qualification,gap-framing --panel-mix "quantitative plot" --limit 20
python3 scripts/show.py PMC10205723 PMC10017713 PMC10319884 PMC10409769 PMC10272134
python3 scripts/fetch_fig.py PMC10205723 PMC10017713 PMC10319884 PMC10409769 PMC10272134 --out fig1_refs
```

Fetched images are in `fig1_refs/`.

## Templates

### 1. Genetically encoded photocatalytic protein labeling enables spatially-resolved profiling of intracellular proteome

`PMC10205723` &middot; *Nat Commun* 2023 &middot; [10.1038/s41467-023-38565-8](https://doi.org/10.1038/s41467-023-38565-8) &middot; role `tool-validation` + `concept-schematic` &middot; `fig1_refs/PMC10205723.jpg`

- **Layout (as recorded):** 3 panels — workflow schematic on top, blot and gel bottom-left, spectra
  bottom-right. The atlas reads its argument as: *a new labeling method works by a proximity mechanism, and a
  test on a model target confirms it modifies residues as designed.*
- **Why it fits:** this is your figure's logic exactly — mechanism first, then one clean in-vitro test on a
  deliberately boring model substrate (theirs is BSA), then molecular-level proof that the thing did what was
  claimed. It is a genetically encoded protein tool, like yours, but in a different problem domain, so
  borrowing from it will not read as imitating a competitor.
- **Mapping for your paper:**
  - **(a)** the wide top strip: cartoon of iLacSnFR — binding domain inserted into the cpNIR scaffold, 690 nm
    excitation in, two emission channels out — then a block-arrow chain through the linker library (48
    variants), the selected clone, and purification. Their panel ends in a mass-spec bar plot; yours ends in
    the ratio readout.
  - **(b)** bottom left, in place of their blot/gel pair: the titration curve, 0.1-10 mM, with Kd = 1.2 mM
    and the 3.4-fold ratio change annotated on the axis.
  - **(c)** bottom right, in place of their MS/MS spectra: the two emission spectra at 0 and 10 mM lactate,
    with the ratiometric crossing marked, plus the selectivity bars (pyruvate, glucose, acetate, pH 6.8-7.6)
    as an inset.
- **Risk:** their panel (a) is dense and icon-heavy. With your simpler construct it may look thin.

### 2. Sub-micron spin-based magnetic field imaging with an organic light emitting diode — **recommended**

`PMC10017713` &middot; *Nat Commun* 2023 &middot; [10.1038/s41467-023-37090-y](https://doi.org/10.1038/s41467-023-37090-y) &middot; role `tool-validation` (confidence 0.85, no secondary role) &middot; `fig1_refs/PMC10017713.jpg`

- **Layout (as recorded):** 5 panels — photo and set-up schematic at left, three spectra and calibration plots
  at right. The atlas reads its argument as: *a new integrated sensing device can be built and gives clean,
  well-calibrated resonance signals that match the expected physical constant.*
- **Why it fits:** it is the purest "trust this instrument" figure in the shortlist, and the only one with
  **no secondary role** — nothing competes with the validation. Its closing move is the one your paper needs
  and the other four lack: a calibration panel whose fitted slope lands on an expected constant (theirs is
  γ = 28.03 GHz/T). Your titration curve with a Kd is the same move. The field is physics, not neuroscience,
  which is the point — nobody will accuse you of copying.
- **Mapping for your paper:**
  - **(a)** their false-colour micrograph of the fabricated resonator → your sensor as the physical object:
    the construct diagram, or a widefield image of iLacSnFR-expressing astrocytes in slice with a scale bar.
  - **(b)** their 3D isometric schematic of the device and measurement chain → your measurement setup: slice,
    two-photon path, 690 nm excitation, the two emission channels, the Schaffer-collateral stimulating
    electrode, and the enzymatic electrode beside it. Their panel labels every box in the signal chain; label
    every box in yours.
  - **(c)** their swept-field resonance spectrum → emission spectra at low and high lactate.
  - **(d)** their swept-frequency spectrum → the selectivity panel: ratio change for lactate vs pyruvate,
    glucose, acetate, and across pH 6.8-7.6.
  - **(e)** their resonant-field-vs-frequency line with γ annotated → your titration curve, 0.1-10 mM, with
    the Hill fit, Kd = 1.2 mM and the 3.4-fold dynamic range annotated on the curve itself.
- **Risk:** five panels of characterization and no biology at all. That is normal in this genre, but check
  that your Figure 2 opens with the slice transients so the paper does not feel like a methods note.

### 3. High-speed scanless entire bandwidth mid-infrared chemical imaging

`PMC10319884` &middot; *Nat Commun* 2023 &middot; [10.1038/s41467-023-39628-6](https://doi.org/10.1038/s41467-023-39628-6) &middot; role `tool-validation` + `concept-schematic` &middot; `evidence: false` &middot; `fig1_refs/PMC10319884.jpg`

- **Layout (as recorded):** 2 panels — concept flow strip on top, full optical setup diagram below,
  left-to-right. No data plots at all. The atlas reads it as: *a new instrument is conceived as a
  global-excitation, upconversion-and-detect pipeline, then laid out as a buildable optical system.*
- **Why it fits:** this is the option where Figure 1 carries **no validation data**, and the whole figure
  argues "here is the design, and it is buildable". Choose it if the reviewer you fear most is the one who
  doesn't understand what the sensor is, rather than the one who doubts it works.
- **Mapping for your paper:** **(a)** a left-to-right flow strip: lactate in the extracellular space →
  binding domain closes → chromophore environment shifts → ratio change → trace. **(b)** below it, the full
  optical and biological layout: AAV, astrocyte promoter, slice chamber, two-photon path, both detection
  channels, the stimulating electrode. All the in-vitro data moves to Figure 2.
- **Risk:** it concedes the trust argument entirely. With a sensor whose selling point is that it beats an
  existing electrode, I think you need at least the titration curve in Figure 1.

### 4. Spying on parahydrogen-induced polarization transfer using a half-tesla benchtop MRI

`PMC10409769` &middot; *Nat Commun* 2023 &middot; [10.1038/s41467-023-40539-9](https://doi.org/10.1038/s41467-023-40539-9) &middot; role `system-qualification` + `gap-framing` (confidence 0.5 — a genuine hybrid) &middot; `fig1_refs/PMC10409769.jpg`

- **Layout (as recorded):** 2 stacked spectra sharing a ppm axis, sharp high-field above, broad low-field
  below. Minimal, one colour, no gridlines. The atlas reads it as: *the measurement platform has coarse
  spectral resolution compared with a conventional instrument, a limitation the paper's later methods must
  work around.*
- **Why it fits:** not as your whole Figure 1 — its argument runs the opposite way to yours, since it is
  admitting a limitation rather than claiming an advantage. It fits because it is the cleanest
  **two-traces-on-aligned-axes** comparison in the atlas — same sample, same scale, one sharp and one blurred,
  nothing else on the page — and that is precisely the picture you need for "the electrode cannot separate
  this from baseline drift". Its caption states the limitation in one sentence
  (verified verbatim in the atlas: *"The inhomogeneity of the magnetic field and its limited strength render
  detailed chemical analysis impossible."*) — a model for how bluntly this comparison can be captioned.
- **Mapping for your paper:** one shared time axis; iLacSnFR ratio trace above, with the stimulus mark and the
  1.8 s rise time annotated; the co-placed enzymatic electrode trace below, the transient lost in drift. Use
  it as **one borrowed panel** inside template 2, or as your Figure 2a.
- **Risk:** as a whole Figure 1 it frames your paper around a competitor rather than around your sensor.

### 5. Dynamic active-site induced by host-guest interactions boost the Fenton-like reaction

`PMC10272134` &middot; *Nat Commun* 2023 &middot; [10.1038/s41467-023-39228-4](https://doi.org/10.1038/s41467-023-39228-4) &middot; role `system-qualification` &middot; `fig1_refs/PMC10272134.jpg`

- **Layout (as recorded):** 7 panels in a grid — spectra and plots with inset schematics, plus two
  micrographs. The atlas reads it as: *multi-technique characterization confirms the engineered material has
  the intended phase, lattice distortion, oxidation state and defect structure needed for later experiments.*
- **Why it fits:** it is the maximal version of your figure — every property a sceptic could question, each
  measured by a different technique, before any application result. I include it as a **calibration point for
  how far you could go**: if a reviewer is likely to doubt that the fused protein folds and behaves as one
  species, this is the shape that answers them (SEC trace, thermal stability, photostability, two-photon cross
  section, expression micrograph).
- **Risk:** at seven dense panels with no schematic lead-in, a reader learns nothing about *why* the sensor
  works. For a tool paper I would not open here.

## Recommendation: template 2, with one panel borrowed from template 4

Template 2 gives you the arc your draft is missing — **object → setup → signal → specificity → calibration** —
and ends on the calibration panel, which is the panel that earns trust. Swap its panel (c) for the
electrode-comparison picture from template 4 if you want the gap argument in Figure 1; otherwise keep (c) as
your emission spectra and put the comparison in Figure 2.

```
 ┌──────────────────────┬──────────────────────────────────────────────┐
 │ (a) the sensor       │ (c) spectra: ratio channels                  │
 │  binding domain      │   F690/F720 at 0 mM ─── and 10 mM ───        │
 │  inserted in cpNIR   │   crossing point marked                      │
 │  [scale bar]         ├──────────────────────────────────────────────┤
 ├──────────────────────┤ (d) specificity                              │
 │ (b) measurement      │   ΔR/R bars: lactate | pyruvate | glucose    │
 │  slice ▸ 690 nm in   │             | acetate | pH 6.8-7.6           │
 │  ▸ 2 channels out    │   only lactate rises                         │
 │  ▸ stim electrode    ├──────────────────────────────────────────────┤
 │  ▸ enzymatic         │ (e) calibration        ╭─────── 3.4×         │
 │    electrode         │   ratio vs [lactate]  ╱                      │
 │  all boxes labelled  │   0.1 ──────────── 10 mM   Kd = 1.2 mM       │
 └──────────────────────┴──────────────────────────────────────────────┘
   Caption title, in the style of this genre:
   "Design, measurement configuration and in vitro characterization of iLacSnFR."
```

Two things that layout buys you. The labelled signal chain in (b) means a reader who has never used a
ratiometric sensor can follow Figure 2 without help. And ending on (e) means the last thing they see before
the biology is a number they can check — the same role γ = 28.03 GHz/T plays in the original.

## Notes on the shortlist

- Every record above is CC BY and is reproduced in the atlas unmodified. Borrow the layout, not the artwork,
  and cite whichever paper you borrow from — for template 2 that is Nat Commun 2023;14:1441.
- `role`, `claim`, `layout` and the panel readings are the atlas's interpretation, written by a model, not the
  authors' words. The one quoted sentence in template 4 is the authors', verified verbatim against the
  caption. I looked at all five images before writing the mappings.
- No close prior work turned up: nothing in the atlas is a near-infrared metabolite sensor. That is good for
  borrowing, but it also means none of these five will match your subject vocabulary — judge them on the
  argument.

## Your call

Which template (or "2 as recommended"), and in what format: SVG for Illustrator or Inkscape, TikZ, or
matplotlib? I'd default to SVG, since panels (a) and (b) are drawn rather than plotted and you will want to
move things by hand.
