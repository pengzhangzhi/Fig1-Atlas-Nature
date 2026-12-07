# Architecture: how the Nature-family atlas is built

Four stages, in `pipeline/`. Each is resumable and caches everything it downloads, so re-running a stage costs
nothing for papers it has already handled. The cache lives at `$FIG1N_CACHE` (default
`/work/zp70/fig1-nature-cache`); only stage 4 writes into the repo.

```
n1_collect   per journal: candidate articles + their reuse licence   -> work/papers_<key>.jsonl
n2_fetch     per article: JATS XML, Figure 1 image, caption, context -> xml/, figs/, work/fig1_<key>.jsonl
n3_annotate  per figure: role, claim, layout, description (vision)   -> ann/<pmcid>.json, work/annotated_<key>.jsonl
n5_qc        optional: quality flags + a by-eye spot-check sample     -> work/qc_<key>.jsonl, contact sheets
n4_publish   data/, thumbnails, Hugging Face image dataset           -> data/index.jsonl, data/papers/<id>/meta.json
embed.py     optional: vectors for semantic search                   -> data/vectors.bin, data/vectors.json
```

`llm.py` is the single model entry point (headless `claude -p`, local login, no API key) and `common.py` holds
the paths, the journal list and the licence normaliser. Two files are not part of the build: `p1_probe.py`, the
experiment that produced the taxonomy, and `e1_stability.py`, which compares two annotation runs — both
described in [evaluation.md](evaluation.md).

## Source

Everything comes from the **PMC Open Access Subset** on AWS Open Data (`s3://pmc-oa-opendata`, served over
HTTPS, no credentials). Per article PMC distributes:

- `<PMCID>.<v>.xml` — the publisher's JATS XML: abstract, section headings, every figure's label and full
  caption, and the body text.
- each figure as **its own image file**, as the publisher supplied it.
- `metadata/<PMCID>.<v>.json` — title, DOI, PMID, citation string, media file list, and PMC's own
  `license_code`.
- the publisher PDF.

Journals indexed are the fully open-access Nature-family titles: Nature Communications, Scientific Reports,
Communications Biology, npj Systems Biology and Applications, npj Digital Medicine. The hybrid titles (Nature,
Nature Methods and the rest) are roughly 70-80% subscription, so PMC holds too thin and too biased a slice of
them to index.

## Why there is no matching stage and no cropping stage

The ML atlas spends two of its stages on problems that do not exist here.

- **No title matching.** There, an accepted-paper list has to be matched to an arXiv preprint by title and
  authors, with a rematch pass for renamed papers. Here the PMCID *is* the key: `PMC-ids.csv.gz` from the PMC
  FTP service maps PMCID ↔ DOI ↔ journal ↔ year offline, and the bucket is addressed by that same id. Stage 1
  is one streaming pass over a 250 MB gzip plus one small metadata request per article.
- **No figure cropping.** There, Figure 1 has to be located in a PDF or LaTeX source and cropped out, which is
  where its ~6% imperfect-crop rate and its 850 unusable papers come from. Here each figure is already a
  separate file, and the caption is already a separate XML element. We take the publisher's bytes unchanged.
  Nothing is cut, scaled or recomposed — which is also what makes the reproduction defensible
  (see [licensing.md](licensing.md)).

What stage 2 does instead is assemble the *context* the annotator reads: the abstract, the section headings,
Figure 1's label and caption (with the duplicated caption title removed, since JATS nests it inside
`<caption>`), the other figures' captions, and up to six **sentences from the body that cite Figure 1** — how
the authors themselves use the figure. That last signal has no equivalent in the ML pipeline and is the main
reason a role can be assigned from the figure plus a page of text.

A small number of articles have no `<fig>` labelled as Figure 1 — corrections, comments, and a few papers whose
figures are unnumbered. They are recorded and skipped (9 of 193 in the pilot).

## Stage 3: annotation

One vision call per figure. The prompt is built from `references/roles.md` at run time: the nine role rows and
the disambiguation-rules section are read out of the markdown, so the taxonomy has exactly one definition and
editing the reference file changes the annotator. The model sees the figure image and the stage-2 context and
returns role, optional `role2`, `role_confidence`, a ≤25-word topic-free `claim`, a ≤12-word `layout`,
`panel_mix`, `style`, tags, an 80-150 word `description` written for someone who cannot see the figure,
`evidence_in_figure`, `self_contained`, a `caption_quote`, and `is_figure` (false for blank or garbled images,
which are dropped at publish).

Every field is phrased to transfer across subject matter, because retrieval is by argument, not topic. A role
the model invents outside the nine is treated as a failure, not silently kept. `--tag` writes to a parallel
`ann<tag>/` directory, which is how model comparisons are run without disturbing the main set.

Cost in the pilot: about **$0.08 per figure** with Sonnet.

## Stage 5: quality flags (optional)

`n5_qc.py` runs before publish and flags what can still go wrong once cropping is off the table: a tiny or
near-blank image file, a missing caption, a low `role_confidence`, the model reporting that the image is not a
figure, or an XML "Figure 1" that is really a graphical abstract or a reaction scheme. It also draws labelled
contact sheets of a random sample for a by-eye check, which is the only place a human currently looks at the
output.

## Stage 4: publish

`n4_publish.py` walks every article stage 1 collected and either publishes it or records why not:

| Written | What |
|---|---|
| `data/index.jsonl` | one short line per figure — what the site and `scripts/search.py` scan |
| `data/papers/<pmcid>/meta.json` | the full record, including provenance and the licence statement |
| `data/missing.jsonl` | every paper held but not shown, with a reason: `license`, `no_fig1`, `not-annotated`, `not-a-figure` |
| `data/aspect.json` | thumbnail dimensions, so the gallery reserves space before images load |
| Hugging Face | `images/<pmcid>.jpg` (publisher bytes) and `thumbs/<pmcid>.webp` (640 px) |

Only CC BY, CC BY-SA and CC0 papers are published. Everything else is listed in `missing.jsonl` with reason
`license` and never has an image hosted anywhere.

## Semantic search

`embed.py` embeds each record's **abstracted, topic-light fields** — claim, layout, role, role2, panel_mix,
tags, description — and deliberately not the title or the abstract, because including either pulls the nearest
neighbours back toward subject matter, which is what the atlas exists to escape. It writes int8 vectors in
`data/index.jsonl` order (`data/vectors.bin` plus a manifest), which `scripts/search.py --semantic` and the
website both read; the browser embeds only the query, with the same model and query prefix.

## Provenance rules

1. **Identity.** A record's id is the PMCID. Every record also carries the DOI, the PMID, PMC's citation
   string, a DOI link, and a PMC link, so any claim in the atlas can be traced to the article in one click.
2. **The paper's words vs. the atlas's reading.** `caption`, `caption_title` and `abstract` are the
   publisher's text, copied from the JATS XML. `role`, `role2`, `claim`, `layout`, `tags`, `panel_mix`,
   `style` and `description` are this project's interpretation and are labelled as such in the records, on the
   site and in the agent output. An interpretation is never presented as the authors' claim.
3. **One quoted field, verified.** `quote` is a verbatim span the model copied out of the caption. It is
   checked by normalised string match against the caption title and body, and a quote that does not match is
   **dropped at publish** rather than shown — so `quote: null` means "we had nothing we could verify", never
   "the authors said something close to this".
4. **Licence travels with the figure.** Each record carries `license`, `license_raw` (PMC's own code) and the
   article's full `license_statement` as the publisher wrote it.
5. **The model is named.** `annotated_by` records which model wrote the interpretation.

## Scaling

Stage 1 is one pass over `PMC-ids.csv.gz` plus one HTTP request per candidate; stage 2 is two requests per
article; both are parallel and polite, with backoff on 429 and 503. The cost that matters is stage 3, which is
one vision call per figure. At pilot rates a 10,000-figure build is roughly $800 and is the only reason the
atlas grows in batches rather than all at once.

## Relation to the ML atlas

This repo is a sibling of [Fig1-Atlas](https://github.com/pengzhangzhi/Fig1-Atlas), which indexes accepted
ICLR, ICML and NeurIPS papers. It shares the skill contract, the record shape, the site design and the
retrieve-by-argument idea, and shares no code and no taxonomy: the nine roles here were induced from these
papers, and the pipeline is different because the source is a licensed XML corpus rather than arXiv PDFs.
