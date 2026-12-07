# Licensing: what is included, and why

Short version: every figure shown in this atlas is **CC BY, CC BY-SA or CC0**, is reproduced **unmodified**,
and is attributed to its authors with a link to the source article. Nothing else is shown. Figures remain ©
their authors; this project claims nothing over them.

## What is included

| | |
|---|---|
| Source | the [PMC Open Access Subset](https://pmc.ncbi.nlm.nih.gov/tools/openftlist/) on AWS Open Data (`s3://pmc-oa-opendata`), open data, no credentials |
| Journals | Nature Communications, Scientific Reports, Communications Biology, npj Systems Biology and Applications, npj Digital Medicine |
| Figures shown | Figure 1 only, from articles PMC marks `CC BY`, `CC BY-SA` or `CC0` |
| Figures excluded | everything else, chiefly `CC BY-NC-ND` — listed in [`data/missing.jsonl`](../data/missing.jsonl) with reason `license` |
| Reproduction | the publisher's own image file, byte-for-byte, plus a 640 px thumbnail (a scaled copy, not a crop) |
| Attribution | title, authors' journal citation string, year, DOI link, PMC link, licence code and the article's full licence statement, on every record and every figure page |

The licence is not inferred or guessed. It comes from PMC's own per-article `license_code` and is stored on
each record as both the normalised `license` and the raw `license_raw`, alongside the licence statement as the
publisher wrote it.

In a 350-article sample of Nature Communications, 55.1% were CC BY and 44.9% were CC BY-NC-ND. **About 45% of
that journal is therefore invisible to this atlas**, which is a real limitation: the included half is not a
random half, and any statistic drawn from the atlas inherits that selection.

## Why unmodified reproduction

CC BY and CC BY-SA permit redistribution and adaptation with attribution; CC0 permits anything. The atlas
nonetheless reproduces figures unmodified, for two reasons.

1. **It is what the atlas is for.** The point is to show a researcher how a published Figure 1 is laid out.
   A cropped panel or a redrawn version would be less useful and would misrepresent the original.
2. **It keeps the reproduction unambiguous and the attribution honest.** No cropping, no panel extraction, no
   recomposition, no overlaid branding, and no generated artwork derived from a figure. PMC distributes each
   figure as its own file, so taking the publisher's bytes unchanged is also the simplest path
   (see [ARCHITECTURE.md](ARCHITECTURE.md)).

The thumbnail is a scaled-down copy of the whole figure, generated only so the gallery loads; the full-size
original is always one click away, as is the article.

What the atlas adds around the figure — roles, claims, layouts, descriptions, tags — is written by this
project, is clearly marked as the atlas's interpretation rather than the authors' words, and is MIT licensed.
A caption quote is the authors' words, is verified verbatim, and is dropped if it cannot be verified.

## If you adapt a layout

Borrow the **layout and the argument**, never the artwork. Redraw it with your own content and cite the paper
you borrowed from. A figure layout is not itself the kind of thing a licence governs, but crediting the paper
that taught you the structure is both courteous and good scholarship, and the agent workflow is written to
tell you which paper a recommended layout came from.

## Removal

**Authors and publishers:** to have a figure removed, or to have one added,
[open an issue](https://github.com/pengzhangzhi/Fig1-Atlas-Nature/issues) naming the DOI or PMCID. Removal
requests are honoured without argument and without asking for a reason — the figure comes off the site and out
of the image dataset, and the paper moves to `data/missing.jsonl`. If you would rather not open a public issue,
the same request through any contact route on the repository is enough.

## Open question: CC BY-NC-ND

Nearly half the corpus is CC BY-NC-ND, and whether this atlas could show those figures is **not a settled
question**. The argument that it could runs: ND forbids distributing *adaptations*, and reproducing a figure
unmodified, in full, with attribution is not an adaptation; NC forbids commercial use, and this is a
non-commercial research project. On that reading an unmodified, attributed, non-commercial reproduction would
be within the licence.

Against it: "unmodified" is doing a lot of work. Presenting one figure out of a paper, rescaled, in a gallery
alongside project-written commentary could be read as excerpting or as a derivative presentation, and the ND
clause has little settled interpretation to lean on. Publishers also sometimes assert terms beyond the licence
label.

The repo therefore **errs to the safe side and excludes them entirely** — no image hosted, no thumbnail, not
even a text-only entry. That costs the atlas roughly half its potential corpus and is the single biggest
constraint on its coverage. If it is ever revisited, the conservative first step would be text-only entries
(role, claim, layout, description, link) with no image at all, which raises no reproduction question; that
option is deliberately not taken today, because a text entry still represents the figure, and the current rule
is simpler to state and to trust: **if the licence does not clearly allow it, the figure is not here.**

This is a statement of the project's policy and its reasoning. It is not legal advice.
