# Evaluation: is Figure 1 a genre here, and are the labels stable?

The atlas rests on one bet: that Figure 1 in the life-science literature is **conventionalised** — that a
limited set of rhetorical moves recurs, so a figure from one field can serve as a template in another. If
Figure 1 were idiosyncratic, roles could not be assigned reliably and the atlas would be noise.

`pipeline/p1_probe.py` tests that before the build, in four steps, deliberately mirroring how the ML atlas's
taxonomy was built so the numbers are comparable.

```bash
python pipeline/p1_probe.py induce  -n 80     # free-text description + a role name the model invents
python pipeline/p1_probe.py cluster           # one call groups those names into a candidate taxonomy
python pipeline/p1_probe.py label --run a     # label all 80 with that taxonomy
python pipeline/p1_probe.py label --run b     # label them again, independently
python pipeline/p1_probe.py score             # agreement, distribution, genre statistics
```

Sample: 80 Figure 1s from CC BY Nature Communications articles, taken in PMCID order from the fetched set, each
read as an image together with its caption, abstract and the body sentences citing it. Model: Claude Sonnet via
`claude -p` for induce and label; Opus for the single clustering call. Outputs land in `$FIG1N_CACHE/probe/`
(`induce_*.json`, `taxonomy_v0.json`, `labela_*.json`, `labelb_*.json`, `score.json`).

## 1. Induction, not borrowing

The induce pass is given no vocabulary. It is asked to name the figure's rhetorical job itself, in 2-4 words,
phrased so the name could apply to a paper on a different subject. Across 80 figures it produced **79 distinct
names** — as designed, the pass does not converge on its own; the clustering call does the generalising.

Clustering 80 free-text names yielded **nine roles**, each covering at least three of the inputs. The result
differs substantively from the ML taxonomy this project started from:

| | |
|---|---|
| New roles with no ML counterpart | `background-primer`, `system-qualification`, `discovery-screen` |
| ML roles that did not survive | `before-after`, `teaser-result` |

That asymmetry is itself a finding: this literature spends Figure 1 on orienting the reader and on qualifying a
system, and almost never on a headline teaser.

The clustered taxonomy is in `taxonomy_v0.json`; `references/roles.md` is that output edited for wording, plus
the disambiguation rules and the statistics below. Reproduce with `induce` then `cluster`.

## 2. Label stability

Each figure was labelled twice, in independent calls with the same taxonomy, and the two runs compared on the
set {role, role2}:

| | This atlas | ML atlas (for comparison) |
|---|---:|---:|
| Papers labelled in both runs | 71 | 15 |
| Jaccard of the label sets | **0.915** | 0.78 |
| Primary role agrees | **97%** (69/71) | 100% |

Reproduce with `label --run a`, `label --run b`, `score`. (80 figures were induced; 71 received a usable label
in both runs — the rest lost one run to a call failure, which the probe prints and skips.)

0.915 is high enough to build on: with the induced taxonomy, two independent readings of the same figure almost
always land on the same role, and when they differ it is usually in the secondary role on a genuine hybrid.
Role distribution over the 71, from run a:

| role | n | role | n |
|---|---:|---|---:|
| `concept-schematic` | 18 | `tool-validation` | 7 |
| `headline-result` | 16 | `system-qualification` | 6 |
| `study-design` | 8 | `background-primer` | 5 |
| | | `clinical-motivation` | 4 |
| | | `gap-framing` | 4 |
| | | `discovery-screen` | 3 |

The concentration in the two largest roles is why the `concept-schematic` vs `headline-result` boundary gets a
rule of its own in `references/roles.md`: it decides about a third of all labels.

## 3. Cross-model agreement

The probe above reruns one model. `pipeline/e1_stability.py` compares two *different* models annotating the
same figures with the production prompt — Sonnet (`CACHE/ann/`) against Haiku (`CACHE/ann_haiku/`) — and
writes [`eval/stability.json`](eval/stability.json):

```bash
python pipeline/e1_stability.py $FIG1N_CACHE/ann $FIG1N_CACHE/ann_haiku
```

Snapshot at the time of writing, 92 figures annotated by both:

| axis | Jaccard | primary agrees |
|---|---:|---:|
| `role` (set of role, role2) | 0.726 | **81.5%** |
| `panel_mix` | 0.906 | 93.5% |
| `evidence_in_figure` | 0.913 | 91.3% |
| `self_contained` | 0.761 | 76.1% |
| `style` | 0.637 | 71.7% |

`primary_agree` is the number to quote; the set Jaccard forgives a run for recording a secondary role the
other left off, which is the disagreement that matters least.

Read this as a **floor, not a ceiling**: Haiku is the cheaper, weaker model, so the gap between 97%
(Sonnet vs Sonnet) and 81.5% (Sonnet vs Haiku) mixes genuine figure ambiguity with Haiku being worse at the
task. It does not establish how Sonnet would compare against a stronger model, which is the more honest test
and has not been run. What *is* informative is where the two disagree: the confusions recorded in
`stability.json` concentrate on `system-qualification` → `headline-result`, `tool-validation` →
`concept-schematic` and `gap-framing` ↔ `concept-schematic` — exactly the three boundaries
`references/roles.md` writes rules for. `style` is the weakest axis (71.7%) and should be treated as a hint.

Note that this comparison and the probe in §2 measure different things on different samples: §2 is the same
model twice on the 80-figure probe set with the probe taxonomy; §3 is two models once each on whatever the
production run has annotated so far, which grows as the build proceeds. The numbers above move with it.

## 4. What the genre looks like

From the same 80 induce records (`score` prints all three):

- **26 of 80 figures contain no results at all** (`is_design_only`) — pure schematic or workflow.
- **Only 6 of 80 are self-contained** (`self_contained`), i.e. would let a reader state the paper's main claim
  from the figure alone.
- Panel vocabulary, counting each figure once per panel type: schematic 62, quantitative plot 54, micrograph or
  photo 27, molecular structure 15, cartoon organism 12, flow/CONSORT diagram 10, gel or blot 8, map 7,
  sequence alignment 6.

Schematics and quantitative plots co-occur constantly. The micrographs, structures and gels are the part an
ML-trained eye will not expect, and they are why the `panel_mix` field exists: a user with no imaging data
needs to filter out templates built around it.

Both booleans are judgements made by the same model that writes the descriptions, from the image and caption.
They are reported because they are decision-relevant — they say Figure 1 here sets up the argument rather than
delivering it — not because they are measurements of anything external.

## 5. Quote verification

The one field quoted from the paper, `caption_quote`, is checked by normalised string match against the caption
title and the caption body. On the current annotation run, **39 of 40 quotes verified verbatim (98%)**.
Unverified quotes are dropped at publish, so `quote: null` in a published record means nothing could be
verified. `pipeline/n3_annotate.py` prints this rate at the end of every run.

## 6. Licence yield

From the 350-article Nature Communications sample that stage 1 collected licences for:

| licence | n | share |
|---|---:|---:|
| CC BY | 193 | 55.1% |
| CC BY-NC-ND | 157 | 44.9% |

So roughly **45% of Nature Communications is unavailable to an image atlas** on licence grounds alone (see
[licensing.md](licensing.md)). Of the 193 CC BY articles fetched, 184 yielded a Figure 1 image; 9 had no figure
labelled Figure 1. Reproduce with `python pipeline/n1_collect.py natcommun --limit 350` and
`python pipeline/n2_fetch.py natcommun`, which both print the breakdown.

## 7. Cost

About **$0.08 per figure** for annotation with Sonnet (mean over the pilot's 40 annotated figures, recorded per
record in `cost_usd`). The probe cost a few dollars in total. Nothing else in the pipeline costs money.

## What is NOT validated

Read this before citing any number above.

- **There is no human-labelled gold set.** Not one figure in this atlas has been labelled by a person. The
  0.915 is **model-vs-model self-consistency**: the same model, same prompt, two independent calls. That
  bounds reliability — a taxonomy that cannot be applied consistently is unusable, and this one can be — but
  it says nothing about **correctness**. A systematic misreading would be perfectly consistent and perfectly
  wrong, and this probe would not see it.
- **No check against a stronger model.** The cross-model comparison in §3 runs Sonnet against Haiku, which is
  weaker, so it cannot separate figure ambiguity from the cheaper model simply being worse. The ML atlas's
  evaluation used a stronger model as the honest test; that has not been done here.
- **The taxonomy was induced by the same model family that applies it,** so the roles are, by construction,
  distinctions this model finds easy to make. Whether they are the distinctions a figure designer or a
  reviewer would make is untested.
- **Retrieval quality is unmeasured.** The ML atlas has a 36-query retrieval study with blind relevance
  judgements; this atlas has none yet. Nobody has checked whether searching by role actually surfaces figures
  a researcher finds useful, or how much better it is than keyword search.
- **The genre statistics come from 80 figures of one journal, one year-range.** Treat the panel-mix counts and
  the 26/80 and 6/80 ratios as indicative of Nature Communications, not of "the life sciences".
- **`role_confidence` is self-reported** by the model and has not been checked for calibration against the
  agreement data.

Next steps, in the order they would change what we can claim: a ~100-figure two-annotator human gold set; a
cross-model label comparison; a retrieval study with real researcher queries.
