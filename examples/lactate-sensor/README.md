# Example run: a draft to a Figure 1 shortlist

One message of the Fig1 Atlas workflow, start to finish.

**The draft is fictional** — an invented sensor paper written to illustrate the workflow, with invented numbers.
The five Figure 1s the agent recommends are **real records from this atlas**, with their real roles, layouts
and DOIs; everything said about them is taken from `data/papers/<pmcid>/meta.json` and from looking at the
figures.

| File | What |
|---|---|
| `draft.md` | the input: an abstract, method notes, and where the author is stuck |
| `prompt-1.txt` | the message handed to the agent — the standard prompt from the README |
| `answer-1.md` | the agent's answer: five templates, a panel-by-panel mapping of the author's content, one recommendation and an ASCII sketch |

## What the run shows

- **The role is decided before any search.** The draft has three candidate openings (design cartoon,
  titration data, comparison against an electrode); the agent names the argument — *the tool can be built and
  is calibrated* — and that fixes the role to `tool-validation`.
- **The shortlist is cross-field on purpose.** A protein-labelling method, an OLED magnetometer, a mid-IR
  microscope, a benchtop MRI and a doped catalyst. None is about lactate, or neuroscience, or sensors of this
  kind. The one that wins is from physics.
- **The spread is deliberate.** Templates 1 and 2 are two different shapes of the same argument, 3 is the
  version with no data at all, 4 supplies one borrowed panel rather than a whole layout, and 5 is included to
  show how far the characterization could be pushed — with the reason not to.
- **The recommendation ends on a checkable number.** Template 2 closes on a calibration panel whose fit lands
  on a known constant; the mapping puts the sensor's Kd in that slot.
- **Interpretation stays labelled.** Role, claim and layout are the atlas's reading; the one sentence quoted
  from a paper is marked as verified verbatim.

To reproduce it, hand `prompt-1.txt` to Claude Code or Codex in a clone of this repo. The shortlist will
differ as the atlas grows — these five come from the 40-figure pilot.
