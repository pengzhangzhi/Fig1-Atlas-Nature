"""Stage 3: annotate each Figure 1 with its rhetorical role and a topic-free description.

The role taxonomy and its disambiguation rules come from references/roles.md, which was induced
from the data (see p1_probe.py). Retrieval is by what the figure ARGUES, so every generated field
is phrased to transfer across subject matter.

Fields marked below as quoted come from the paper itself and are verified verbatim before publish;
everything else is this atlas's own interpretation and is labelled as such on the site.

Output: CACHE/work/annotated_<key>.jsonl (resumable; one file per paper under CACHE/ann/)
Usage: python n3_annotate.py natcommun [--limit N] [--workers 6] [--model sonnet]
"""
import argparse, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from common import CACHE, JOURNALS, REPO, read_jsonl, write_jsonl
from llm import ask

ANN = CACHE / "ann"      # reset per --tag in main()

PANELS = ["schematic", "micrograph/photo", "quantitative plot", "map", "molecular structure",
          "gel/blot", "sequence/alignment", "table", "cartoon organism", "flow/consort diagram",
          "text only"]
STYLES = ["minimal", "icon-heavy", "colorful", "photo-real", "3d-render", "hand-drawn",
          "data-dense", "text-heavy"]

PROMPT = """You are annotating Figure 1 of a published life-science paper for a library that helps
researchers find Figure 1 *templates*. Readers search by what a figure ARGUES, not by its topic, so
every field you write must be phrased to transfer to a paper on a completely different subject.

Role taxonomy -- pick exactly one primary role:
{roles}

{rules}

Paper title: {title}
Journal / year: {journal} {year}
Abstract: {abstract}
Figure 1 caption title: {fig_title}
Figure 1 caption: {caption}
How the authors cite Figure 1 in the body:
{mentions}

Look at the figure image. Return ONLY a JSON object with these keys:
  "role": one of {ids}
  "role2": one of {ids}, or null -- only if the figure does two jobs at comparable weight
  "role_confidence": 0-1
  "claim": ONE sentence of AT MOST 25 words, what the figure argues, topic-free where you can manage it
     (good: "A known pathway is redrawn to mark the step this paper will perturb.")
  "layout": <= 12 words on panel count, arrangement, reading direction, one notable device
     (e.g. "5 panels, schematic top, three validation plots below, left-to-right")
  "panel_mix": 1-4 of {panels}
  "style": 1-3 of {styles}
  "tags": 3-5 lowercase hyphenated keywords mixing what the paper does with what the figure argues
  "description": 80-150 words describing the figure concretely for someone who cannot see it:
     panels, flow, what is depicted, labelling, colour use, where the eye goes first
  "evidence_in_figure": true if the figure contains any new data, false if it is purely schematic
  "self_contained": true if the figure alone would let a reader state the paper's main claim
  "caption_quote": a verbatim span of 8-20 words copied EXACTLY from the caption above that best
     states what the figure shows, or null if none does
  "is_figure": false if the image is not a real figure (blank, garbled, a table, text only)
"""


def taxonomy():
    t = (REPO / "references" / "roles.md").read_text()
    rows = [l for l in t.splitlines() if l.startswith("| `")]
    ids = [l.split("`")[1] for l in rows]
    rules = t.split("## Disambiguation rules", 1)[1].split("## What this literature", 1)[0].strip()
    return "\n".join(rows), rules, ids


def build(r, roles, rules, ids):
    return PROMPT.format(
        roles=roles, rules=rules, ids=ids, panels=PANELS, styles=STYLES,
        title=r["title"], journal=r["journal"], year=r["year"],
        abstract=(r.get("abstract") or "")[:2500],
        fig_title=r["fig"].get("title") or "(none)",
        caption=(r["fig"].get("caption") or "(none)")[:2000],
        mentions="\n".join("- " + m for m in (r.get("mentions") or [])[:6])[:2000] or "(none)")


def verify_quote(q, *sources):
    """A quote counts as verified only if it really is in the paper's own text (the caption title
    and the caption body; JATS splits them, and the model may quote either)."""
    if not q:
        return None
    norm = lambda s: " ".join(str(s or "").split()).lower()
    hay = " ".join(norm(s) for s in sources)
    return {"text": q, "verified": norm(q) in hay}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key", choices=sorted(JOURNALS))
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--tag", default="", help="write to CACHE/ann<tag>/ instead, for model comparisons")
    ap.add_argument("--order", default="recent", choices=["recent", "id"],
                    help="recent: newest papers first, so an interrupted run leaves a corpus that "
                         "is complete by recency rather than partial at random")
    a = ap.parse_args()
    global ANN
    ANN = CACHE / f"ann{a.tag}"
    ANN.mkdir(exist_ok=True)

    roles, rules, ids = taxonomy()
    papers = [r for r in read_jsonl(CACHE / "work" / f"fig1_{a.key}.jsonl") if r["status"] == "ok"]
    papers = [r for r in papers if (CACHE / "figs" / f"{r['pmcid']}.jpg").exists()]
    papers.sort(key=(lambda r: (-r.get("year", 0), r["pmcid"])) if a.order == "recent"
                else (lambda r: r["pmcid"]))
    todo = [r for r in papers if a.redo or not (ANN / f"{r['pmcid']}.json").exists()]
    if a.limit:
        todo = todo[:a.limit]
    print(f"{len(papers)} annotatable, {len(todo)} to do", flush=True)
    cost, fails = [0.0], []

    def one(r):
        try:
            d, c = ask(build(r, roles, rules, ids), img=f"{r['pmcid']}.jpg", model=a.model)
        except Exception as e:
            fails.append((r["pmcid"], str(e)[:160])); return
        cost[0] += c
        if d.get("role") not in ids:
            fails.append((r["pmcid"], f"bad role {d.get('role')!r}")); return
        d["caption_quote"] = verify_quote(d.get("caption_quote"), r["fig"].get("title"), r["fig"].get("caption"))
        d.update(pmcid=r["pmcid"], model=a.model, cost_usd=round(c, 4))
        (ANN / f"{r['pmcid']}.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))

    with ThreadPoolExecutor(a.workers) as ex:
        for i, _ in enumerate(ex.map(one, todo), 1):
            if i % 25 == 0:
                print(f"  {i}/{len(todo)}  ${cost[0]:.2f}", flush=True)

    rows = []
    for r in papers:
        p = ANN / f"{r['pmcid']}.json"
        if p.exists():
            rows.append({**{k: r[k] for k in ("pmcid", "doi", "title", "journal", "year", "license",
                                              "license_raw", "n_figs", "image")},
                         "caption": r["fig"].get("caption"), "caption_title": r["fig"].get("title"),
                         **json.loads(p.read_text())})
    write_jsonl(CACHE / "work" / f"annotated_{a.key}{a.tag}.jsonl", rows)
    done = len(todo) - len(fails)
    print(f"wrote {len(rows)} records; {done} new this run, cost ${cost[0]:.2f}"
          + (f" (${cost[0]/done:.3f}/paper)" if done else ""))
    if fails:
        print(f"{len(fails)} failures:")
        for pm, e in fails[:10]:
            print(f"  {pm}  {e}")
    from collections import Counter
    q = [r for r in rows if r.get("caption_quote")]
    if q:
        v = sum(1 for r in q if r["caption_quote"]["verified"])
        print(f"caption quotes verified verbatim: {v}/{len(q)} ({v/len(q):.0%})")
    for k, n in Counter(r["role"] for r in rows).most_common():
        print(f"  {k:22s} {n:5d}  {n/len(rows):5.1%}")


if __name__ == "__main__":
    main()
