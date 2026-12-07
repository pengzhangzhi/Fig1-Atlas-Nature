# What Figure 1 does in a life-science paper

Nine roles. They describe the **job the figure does for the argument**, never its subject matter —
a cancer paper and a geochemistry paper can share a role.

The roles were induced from the data, not borrowed. 80 Figure 1s from CC BY Nature Communications
papers were each described in free text, with a role name the model invented; those 80 names were
then clustered. Three of the resulting roles (`background-primer`, `system-qualification`,
`discovery-screen`) have no counterpart in the ML-paper taxonomy this project started from, and two
of the ML roles (`before-after`, `teaser-result`) did not survive here. Labelling the same 80 papers
twice with this taxonomy agreed 0.915 (Jaccard) / 97% (primary role).

| id | name | argues | looks like | pick it when |
|---|---|---|---|---|
| `concept-schematic` | Concept Schematic | The proposed idea, design, mechanism or hypothesis works as follows, and should do what we claim. | Mostly schematic or cartoon (labelled arrows, stages, components), sometimes with a simulation or a small confirming plot; little or no raw data. | The paper's novelty is an idea or design the reader must understand before any evidence makes sense. |
| `headline-result` | Headline Result | Here is the core finding (phenotype, structure, phenomenon or performance), already backed by data. | Data-dense panels such as micrographs, blots, structures and bar or line plots with statistics, often perturbation vs control or rescue; any schematic is small. | The main discovery can be shown right away and the rest of the paper explains or extends it. |
| `study-design` | Study Design Overview | This is how the study was set up (cohort, sites, task, pipeline, sampling), so the later analyses can be trusted. | Flow or CONSORT diagrams, maps of sampling sites, task timelines and pipeline boxes, with at most a summary plot of the data collected. | The main contribution is the data or the analysis, and readers need the design or provenance first. |
| `gap-framing` | Gap / Contrast Framing | Existing approaches fail or are limited in a specific way, and our approach removes that limitation. | A side-by-side "prior vs this work" or "problem vs remedy" layout of schemes, reactions or a baseline-limitation plot, often with crossed-out or highlighted pathways. | The paper's value depends on showing a clear shortfall in the prior art. |
| `background-primer` | Background Primer | This is the known architecture or pathway of the system under study, with the regions or gaps the paper will examine. | A textbook-style diagram of a pathway, domain map, structure or device layout, with no new data; sites of interest are labelled. | Readers need orientation to an established system before new results are introduced. |
| `tool-validation` | Tool Build & Validation | The new method, device or platform can be built and works as designed. | A workflow or device schematic plus a photo or micrograph of the real build, plus calibration or benchmark plots against known targets or standards. | The paper introduces a method or instrument whose trustworthiness must be shown first. |
| `clinical-motivation` | Clinical / Observational Motivation | In real populations the factor of interest is common or unevenly distributed and is associated with outcomes, which justifies studying its mechanism. | Cohort-level plots such as survival curves, group comparisons, trends over time or distributions across lineages; mainly quantitative, with no mechanism diagram. | Observational data supply the "why care" before mechanistic experiments. |
| `system-qualification` | System Qualification | The material, sample or model system is well characterized and has the properties the experiments need. | Several characterization panels (spectra, diffraction, imaging, expression staining, physiological readouts) that confirm identity, quality or fidelity to the target condition. | Later claims rest on the reader accepting that the system or model is what it is claimed to be. |
| `discovery-screen` | Discovery Screen | An unbiased screen or mapping narrows many candidates down to one, which is then validated. | A screen or mapping workflow, a ranked hit plot (volcano, Manhattan or heatmap), and validation panels for the single highlighted candidate. | The paper's subject was found by a systematic search, and the search is part of the argument. |

## Disambiguation rules

Most Figure 1s here are hybrids — a schematic plus a first result is the single commonest shape, so
these rules decide the primary role. Assign the role the **dominant panels** serve, and use `role2`
only when the figure genuinely does two jobs at comparable weight.

- **`concept-schematic` vs `headline-result`** — the hardest boundary, and the one that decides a
  third of all labels. Ask what the figure would lose if the data panels were deleted. If the idea
  still lands, it is `concept-schematic`; if the figure becomes a claim with no support, it is
  `headline-result`.
- **`concept-schematic` vs `background-primer`** — is the mechanism shown *proposed by this paper*
  or *already textbook*? New hypothesis → concept; established pathway or architecture the paper
  will interrogate → primer. A primer contains no new data at all.
- **`study-design` vs `tool-validation`** — a design overview says *how we gathered data*; a tool
  build says *the instrument works*. A workflow plus calibration against known standards is
  validation; a workflow plus a cohort count is design.
- **`system-qualification` vs `headline-result`** — qualification panels establish that the system
  is fit for use, and nobody would call them the paper's finding. If the characterization *is* the
  discovery (a new structure, an unexpected property), it is a headline result.
- **`clinical-motivation` vs `study-design`** — motivation shows an association in a population and
  argues the question matters; design shows how participants or samples were selected. A CONSORT or
  flow diagram is design even when the cohort is clinical.
- **`discovery-screen`** requires the screen to be *in the figure*. A paper that found its target by
  screening but opens on the target's mechanism is `concept-schematic` or `headline-result`.
- **`gap-framing`** requires the prior approach to be *depicted*, not merely mentioned in the
  caption. Two panels labelled "conventional" and "this work" are the signature.

## What this literature does differently

Measured over the 80-paper induction sample:

- **26 of 80 figures contain no results at all** — pure schematic or workflow. Figure 1 is more
  often an orientation device here than in ML.
- **Only 6 of 80 are self-contained**, i.e. would let a reader state the paper's main claim from the
  figure alone. Figure 1 usually sets up the argument rather than delivering it.
- Panel vocabulary, by frequency across the sample: schematic 62, quantitative plot 54,
  micrograph or photo 27, molecular structure 15, cartoon organism 12, flow/CONSORT diagram 10,
  gel or blot 8, map 7, sequence alignment 6. Schematics and plots co-occur constantly; the
  micrographs, structures and gels are what an ML-trained eye will not expect.
