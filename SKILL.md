---
name: fig1-atlas-nature
description: Find Figure 1 templates for a life-science paper being written. Searches a library of Figure 1s from openly licensed Nature Communications and sibling-journal papers by what the figure argues (its rhetorical role) rather than by topic, then proposes 3-5 concrete layouts mapped onto the user's content and drafts the one the user picks. Use when the user asks to design, sketch, plan or find templates/inspiration for a Figure 1, graphical abstract, overview figure or schematic of a biology, medicine, chemistry, materials or environmental-science paper.
---

# Fig1 Atlas (Nature family): find Figure 1 templates

Each Figure 1 in the library is annotated with its **role** (what kind of argument it makes), a one-sentence
**claim**, its **layout**, **panel_mix**, **tags**, **style** and an 80-150 word written **description**.
Retrieve by role first, topic second: a paper introducing a biosensor should see how a chip-scale magnetometer
paper earns trust in a new instrument, not only other papers about the same metabolite.

All commands run from the repo root with `python3` (standard library only, no API keys). If the repo is not
cloned, the scripts fall back to the website data automatically; `--help` is the authority on flags.

**What this literature does differently from ML papers.** Measured on the induction sample: 26 of 80 Figure 1s
contain no results at all, and only 6 of 80 are self-contained. Here Figure 1 usually *sets up* the argument
rather than delivering it. Do not push the user toward a teaser figure unless their draft really calls for one.

## Workflow

1. **Decide what Figure 1 must argue.** Read the user's draft, notes or idea. Write two lines:
   (a) the single thing Figure 1 must argue, (b) one or two candidate roles from the table below.
   If the paper has several contributions (a method, a mechanism and a cohort result), pick the one the
   title and abstract lead with; the others become small panels or later figures. Decide explicitly whether
   the figure should carry data at all — in this genre it often should not.
   Also list 3-5 tags: a few *argument-level* words (`method-development`, `in-vitro-validation`,
   `model-system-fidelity`, `baseline-vs-modified`, `study-design-overview`, `biomarker-discovery`) plus 1-2
   *topic* words. `python3 scripts/search.py --list-tags <substr>` shows the real tag vocabulary.
   `scripts/show.py` and `scripts/fetch_fig.py` take the same ids; all three fall back to the website data
   when the repo is not cloned.

2. **Search** — run these three kinds of query (each prints `id | journal year | role | title | claim`):
   ```bash
   # a) the argument in the user's own words, ranked semantically (the main shortlist)
   python3 scripts/search.py "a new sensor is built and calibrated against a known standard" --semantic --limit 30
   # b) role + tags: same argument, related subject
   python3 scripts/search.py --role tool-validation,concept-schematic --tags method-development --limit 30
   # c) role only, cross-field: the same kind of figure from any subject (layout ideas)
   python3 scripts/search.py --role tool-validation --limit 40
   ```
   The query is positional (or `--q`). Default ranking is BM25 over the abstracted fields only — **titles are
   excluded on purpose**, so results cross fields; `--include-title` puts them back if the user really wants a
   topical search. `--semantic` is a flag that switches to hybrid BM25-plus-embedding ranking, what the
   website runs, and is the best mode when you do not yet know the tag vocabulary (it needs `data/vectors.bin`
   plus numpy and sentence-transformers; fall back to BM25 if it errors).
   `--panel-mix "flow/consort diagram"` constrains what the figure is physically made of — use the exact
   vocabulary, slashes and spaces included (`schematic`, `quantitative plot`, `micrograph/photo`, `gel/blot`,
   `molecular structure`, `sequence/alignment`, `map`, `cartoon organism`, `flow/consort diagram`, `table`,
   `text only`). `--no-evidence` keeps only figures with no data in them, `--evidence` only those with data.
   `--journal` and `--year` (`2023`, `2023-2025`, `2023,2025`) filter. `--roles` prints role counts — check
   coverage before promising the user a role. `--list-tags <substr>` shows the real tag vocabulary.
   `--json` gives machine-readable output.

3. **Read the shortlist.** `python3 scripts/show.py <id> <id> ...` prints the description, the caption, the
   layout, the licence and the links. Cut to about 8 candidates whose *argument and layout* fit the user's
   claim, not whose subject matches.

4. **Look at the figures.** `python3 scripts/fetch_fig.py <ids> [--out DIR]` downloads the images outside the
   repo and prints each path; view them. Every published figure has an image (the atlas only publishes papers
   whose licence allows it), so judge from the picture, not from the description alone. A paper very close to
   the user's own work makes a weak template to copy — say so when you see one.

5. **Return 3-5 templates.** For each:
   - paper title, journal, year, DOI link, and the local image path
   - **why it fits**: which argument it makes, and why that is the user's argument too
   - **a mapping**: panel by panel, what goes in each region for the user's paper — concrete labels, axes,
     arrows, what the micrograph or schematic would show
   End with **one recommended pick** and why, plus a rough ASCII sketch of that layout filled with the user's
   content. Then stop and let the user choose.

6. **Draft the figure once the user picks.** Build it in the format they work in (SVG for Illustrator or
   Inkscape, TikZ for LaTeX, matplotlib, or a slide; ask if the draft does not make it obvious) and keep it
   editable. Borrow the template's layout and argument, never its artwork, and tell the user which paper the
   layout came from so they can credit it.

## Roles

| role | the figure argues… |
|---|---|
| `concept-schematic` | the proposed idea, design, mechanism or hypothesis works as follows |
| `headline-result` | here is the core finding, already backed by data |
| `study-design` | this is how the study was set up, so the later analyses can be trusted |
| `gap-framing` | existing approaches are limited in a specific way; ours removes that limit |
| `background-primer` | this is the known pathway or architecture, and the gap this paper examines |
| `tool-validation` | the new method, device or platform can be built and works as designed |
| `clinical-motivation` | in real populations this factor tracks with outcomes, so its mechanism matters |
| `system-qualification` | the material, sample or model system is what we claim it is |
| `discovery-screen` | an unbiased screen narrows many candidates to one, which we then validate |

Full definitions, what each looks like on the page, and the **disambiguation rules** — read them before you
commit to a role, especially `concept-schematic` vs `headline-result`, which decides about a third of all
labels: [references/roles.md](references/roles.md). Do not restate the rules from memory; they are short.

## Reading the records

Each record separates the paper's own words from the atlas's reading. Keep that separation in what you tell
the user, and never attribute an interpretation to the authors.

| The paper's own words | The atlas's interpretation |
|---|---|
| `caption`, `caption_title`, `abstract` | `role`, `role2`, `claim`, `layout`, `tags`, `panel_mix`, `style`, `description` |
| `quote` — a verbatim caption span, verified by string match, `null` if it failed | `evidence`, `self_contained`, `role_confidence` |

`role_confidence` below about 0.6 means the figure is a genuine hybrid; look at the image before trusting the
role. `evidence: false` means the figure contains no new data — the commonest shape in this literature.

## No-code fallback

If you cannot run a shell, fetch the same data over HTTP from the site and filter it yourself:

```
https://pengzhangzhi.github.io/Fig1-Atlas-Nature/index.json      # every record's short form
https://pengzhangzhi.github.io/Fig1-Atlas-Nature/p/<id>.json     # one full record, e.g. p/PMC10017713.json
```

`index.json` carries id, title, journal, year, role, role2, claim, layout, tags and panel_mix — enough to
shortlist by role and claim. Then fetch `p/<id>.json` for the description, caption and image URL, and view the
image at its `image_url` (Hugging Face) if your tools can read images.

## The prompt to hand a researcher

```text
I'm writing a paper and need a Figure 1.
My draft: {{path to your draft, or paste it here}}

Use Fig1 Atlas (Nature family) to design it: clone https://github.com/pengzhangzhi/Fig1-Atlas-Nature
and follow its SKILL.md. Show me 3 to 5 Figure 1s from published papers that make the same kind of
argument as mine, recommend one, and map my content onto its panels. After I pick, draft the figure.
```

(`{{…}}` marks the part the reader replaces.)

## Tips

- Role choice matters most. A method paper whose selling point is *trust* → `tool-validation`; one whose
  selling point is *the idea* → `concept-schematic`. A paper whose model system is the thing a reviewer will
  doubt → `system-qualification`, which has no ML equivalent and is easy to miss.
- If the user's draft has no data worth showing in Figure 1, that is normal here. Steer them to
  `concept-schematic`, `background-primer` or `study-design` instead of padding the figure.
- Tags are free-form lowercase hyphenated words and partial matches count, so `screen` also hits
  `transcriptome-screen` and `differential-expression-screen`.
- Every figure shown is CC BY, CC BY-SA or CC0 and is reproduced unmodified. Always cite the source paper when
  adapting a layout. See [docs/licensing.md](docs/licensing.md).
- Labels are machine-written and can be wrong. If the image contradicts the role, trust the image and tell the
  user.
