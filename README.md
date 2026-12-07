<h1 align="center">Fig1 Atlas &middot; Nature family</h1>

<p align="center">
  Hand your paper draft to Claude Code or Codex and get a Figure 1 like the open-access life-science papers that made the same argument.
</p>

<p align="center">
  <a href="https://pengzhangzhi.github.io/Fig1-Atlas-Nature/"><img alt="Browse the atlas" src="https://img.shields.io/badge/browse-the%20atlas-1a1b1a"></a>
  <a href="https://huggingface.co/datasets/fredzzp/fig1-atlas-nature"><img alt="Images on Hugging Face" src="https://img.shields.io/badge/images-Hugging%20Face-ffe45c"></a>
  <a href="SKILL.md"><img alt="Agent skill" src="https://img.shields.io/badge/agent-SKILL.md-1a1b1a"></a>
</p>

Figure 1 of openly licensed Nature Communications and sibling journal papers, each labelled with **what it argues** — so you can find a template from any field that makes your argument.

## Design your Figure 1

Open Claude Code or Codex in the folder that holds your draft and paste this. Notes or a one-paragraph idea work too.

```text
I'm writing a paper and need a Figure 1.
My draft: <path to your draft, or paste it here>

Use Fig1 Atlas (Nature family) to design it: clone https://github.com/pengzhangzhi/Fig1-Atlas-Nature
and follow its SKILL.md. Show me 3 to 5 Figure 1s from published papers that make the same kind of
argument as mine, recommend one, and map my content onto its panels. After I pick, draft the figure.
```

The agent then:

1. **Reads your draft** and writes down the one thing Figure 1 has to argue, as one of [nine roles](references/roles.md).
2. **Searches the atlas** for figures that argue that, across every subject, and looks at them.
3. **Shows you 3 to 5 templates**, each with a link, why it fits, and what goes in each panel for your paper — [worked example](examples/).
4. **Drafts the figure** you pick, in Illustrator-ready SVG, TikZ, matplotlib or slides.

No API key. The default search is plain Python (BM25) over a text index; the optional `--semantic` mode adds numpy and sentence-transformers.

## Example: a draft to a shortlist

**You give it** a rough draft,

```
# A genetically encoded near-infrared sensor for extracellular lactate in live brain tissue

We fused a bacterial lactate-binding domain to a near-infrared fluorescent protein to make
iLacSnFR, a ratiometric sensor. In vitro it responds over 0.1-10 mM with a 3.4-fold ratio
change and no response to pyruvate or glucose. In acute slices it tracks stimulation-evoked
lactate transients that a conventional enzymatic electrode cannot resolve...
```

**The agent comes back** with [five templates and a recommendation](examples/lactate-sensor/answer-1.md).

**You pick**: "2 as recommended. Use SVG."

Full run, with the real atlas records it used: [examples/lactate-sensor](examples/lactate-sensor/).

## Why "by what they argue"

The best template for your figure is rarely from your own subfield. A paper introducing a biosensor should look at how a chip-scale magnetometer paper earns trust in a new instrument. So every figure carries a **role**: the job it does for the argument, never its subject.

| Role | The figure argues |
|---|---|
| Concept Schematic | the proposed idea, design or mechanism works as follows |
| Headline Result | here is the core finding, already backed by data |
| Study Design Overview | this is how the study was set up, so the later analyses can be trusted |
| Gap / Contrast Framing | existing approaches are limited in this way; ours is not |
| Background Primer | this is the known pathway or architecture, and the gap we will examine |
| Tool Build & Validation | the new method, device or platform can be built and works as designed |
| Clinical / Observational Motivation | in real populations this factor tracks with outcomes, so the mechanism matters |
| System Qualification | the material, sample or model system is what we claim it is |
| Discovery Screen | an unbiased screen narrows many candidates to one, which we then validate |

The roles were **induced from these papers**, not borrowed from the ML atlas: 80 Figure 1s were each described in free text with a role name the model invented, and those names were clustered. `background-primer`, `system-qualification` and `discovery-screen` have no ML counterpart; the ML roles `before-after` and `teaser-result` did not survive. Definitions, disambiguation rules and live counts: [references/roles.md](references/roles.md) and the [roles page](https://pengzhangzhi.github.io/Fig1-Atlas-Nature/roles.html).

## What Figure 1 does in this literature

Measured on the 80-figure induction sample, and worth knowing before you design yours:

- **26 of 80 contain no results at all** — pure schematic or workflow.
- **Only 6 of 80 are self-contained**, i.e. would let a reader state the paper's main claim from the figure alone.
- Panel vocabulary, by frequency: schematic 62, quantitative plot 54, micrograph or photo 27, molecular structure 15, cartoon organism 12, flow/CONSORT diagram 10, gel or blot 8, map 7, sequence alignment 6.

Here, Figure 1 usually **sets up** the argument rather than delivering it. Aim for orientation, not a teaser. See [docs/evaluation.md](docs/evaluation.md) for how each number was measured.

## Other ways to use it

**Browse.** [pengzhangzhi.github.io/Fig1-Atlas-Nature](https://pengzhangzhi.github.io/Fig1-Atlas-Nature/) filters by role, journal, year, panel mix and style. Every figure page has a prompt that makes that figure your template.

**Install as a Claude Code skill.** After this, "design my Figure 1" is enough.

```bash
git clone https://github.com/pengzhangzhi/Fig1-Atlas-Nature ~/.claude/skills/fig1-atlas-nature
```

**Search by hand.**

```bash
python3 scripts/search.py "show my model system really has the disease phenotype"
python3 scripts/search.py --role tool-validation --tags method-development --limit 20
python3 scripts/search.py "prior methods fail, ours does not" --semantic   # hybrid ranking
python3 scripts/show.py PMC10017713          # full entry
python3 scripts/fetch_fig.py PMC10017713     # download the figure
```

Titles are deliberately left out of the index, so a query about proving a mouse model is really diseased can surface a geochemistry figure that does the same job.

**Agents without a shell** can start from [llms.txt](https://pengzhangzhi.github.io/Fig1-Atlas-Nature/llms.txt), or read `index.json` and `p/<id>.json` straight from the site; see [SKILL.md](SKILL.md).

## What's in the atlas

Everything comes from the **PMC Open Access Subset** (`s3://pmc-oa-opendata`, open data on AWS, no credentials). Captions, figures and licences are the publisher's own JATS XML and per-article metadata, so nothing is scraped and no figure is cropped out of a PDF — PMC distributes each figure as its own file.

- **Only CC BY, CC BY-SA and CC0 papers are shown.** Figures are reproduced **unmodified, with attribution**, and each one belongs to its authors. **40.7%** of Nature Communications articles are CC BY-NC-ND and are excluded (17,665 of the 43,365 articles published since 2023, whose licences we read individually). [`data/missing.jsonl`](data/missing.jsonl) lists every paper we hold but cannot show, with the reason.
- **Journals:** Nature Communications, Scientific Reports, Communications Biology, npj Systems Biology and Applications, npj Digital Medicine — the fully open-access Nature-family titles. The hybrid titles are mostly subscription, so PMC holds too thin a slice of them to be worth indexing.
- **Labels are machine-written.** Roles, claims, layouts and descriptions come from a vision model and can be wrong. The interpretive fields are kept separate from the paper's own words (caption, abstract, and one verified verbatim quote); a quote that does not match the caption exactly is dropped rather than shown.
- **Coverage is a pilot** as of 2026-12-07: 40 figures published while the full build runs. The site shows live counts.

<details>
<summary>Repository layout</summary>

| Path | What |
|---|---|
| `SKILL.md` | the agent workflow |
| `references/roles.md` | the nine roles and how to tell them apart |
| `scripts/` | `search.py`, `show.py`, `fetch_fig.py` (standard library only) |
| `data/index.jsonl` | one line per figure: id, title, journal, year, role, claim, layout, tags, panel mix |
| `data/papers/<pmcid>/meta.json` | the full record: caption, abstract, verified quote, interpretation, licence, links |
| `data/missing.jsonl` | papers we hold but do not show, and why |
| `pipeline/` | how the atlas is built, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| `docs/` | [architecture](docs/ARCHITECTURE.md), [evaluation](docs/evaluation.md), [licensing](docs/licensing.md) |
| `examples/` | one full run, draft to shortlist to mapping |
| `site/` | the website |

Images are in the Hugging Face dataset [`fredzzp/fig1-atlas-nature`](https://huggingface.co/datasets/fredzzp/fig1-atlas-nature).
</details>

## The Atlas family

| | Corpus | Unit |
|---|---|---|
| [Fig1 Atlas](https://github.com/pengzhangzhi/Fig1-Atlas) | accepted ICLR, ICML, NeurIPS papers | a paper's Figure 1 |
| **Fig1 Atlas &middot; Nature family** | openly licensed Nature-family papers | a paper's Figure 1 |
| [StoryAtlas](https://github.com/pengzhangzhi/StoryAtlas) | accepted ML papers | a paper's story |
| [ExperimentAtlas](https://github.com/pengzhangzhi/ExperimentAtlas) | accepted ML papers | one experiment |
| [PlotAtlas](https://github.com/pengzhangzhi/PlotAtlas) | accepted ML papers | one plot panel |

Same skill contract in each, so an agent that can use one can use any.

## Licensing and takedown

Figures remain © their authors, under the licence the publisher assigned, and are reproduced here unmodified with attribution and a link to the source article. Borrow a layout, not the artwork, and credit the paper you borrowed from. Details and the reasoning: [docs/licensing.md](docs/licensing.md).

The code and the annotations written by this project are under the [MIT license](LICENSE).

**Authors:** to remove your figure, or to add one, [open an issue](https://github.com/pengzhangzhi/Fig1-Atlas-Nature/issues). Removal requests are honoured without argument.
