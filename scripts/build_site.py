#!/usr/bin/env python3
"""Assemble the GitHub Pages site into _site/: static files from site/, plus index.json,
p/<id>.json and llms.txt generated from data/. Standard library only (runs in CI).

  python scripts/build_site.py _site
  python scripts/build_site.py /tmp/preview --local-images /work/.../hf_stage/thumbs --bundle
"""
import argparse, json, re, shutil
from pathlib import Path

# PMC inlines the LaTeX source of every equation ahead of its rendered text, so a caption arrives as
#   "...distributions (\documentclass[12pt]{minimal} ... \begin{document}$${\sigma}_{1}$$\end{document}σ1 = 0.18(2))..."
# Dropping the source leaves the glyphs the printed article shows. Nothing else in the text is touched,
# so these fields stay the paper's own words.
TEX = re.compile(r"\\documentclass.*?\\begin\{document\}.*?\\end\{document\}", re.S)
WORDS = ("caption", "caption_title", "abstract", "quote")

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("out", nargs="?", default=str(ROOT / "_site"))
ap.add_argument("--local-images", help="preview build: copy <id>.webp thumbnails from this dir and link them relatively")
ap.add_argument("--bundle", action="store_true", help="preview build: one papers.json instead of p/<id>.json files")
A = ap.parse_args()
OUT = Path(A.out)
REPO_URL = "https://github.com/pengzhangzhi/Fig1-Atlas-Nature"
SITE_URL = "https://pengzhangzhi.github.io/Fig1-Atlas-Nature"

if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(ROOT / "site", OUT)
(OUT / "p").mkdir()

asp = ROOT / "data" / "aspect.json"      # thumbnail [width, height], so the grid reserves space before load
ASPECT = json.loads(asp.read_text()) if asp.exists() else {}


def wh(pid):
    """(width, height, aspect ratio) of the thumbnail, or (None, None, None)."""
    v = ASPECT.get(pid)
    if isinstance(v, (list, tuple)) and len(v) == 2 and v[1]:
        return int(v[0]), int(v[1]), round(v[0] / v[1], 3)
    if isinstance(v, (int, float)) and v:                  # a bare ratio, as the ML atlas stores it
        return None, None, round(float(v), 3)
    return None, None, None


recs, bundle = [], {}
for line in open(ROOT / "data" / "index.jsonl"):
    r = json.loads(line)
    pid = r["id"]
    m = json.loads((ROOT / "data" / "papers" / pid / "meta.json").read_text())
    for k in WORDS:
        if isinstance(m.get(k), str) and "\\documentclass" in m[k]:
            m[k] = re.sub(r"\s{2,}", " ", TEX.sub("", m[k])).strip()
    w, h, ar = wh(pid)
    if A.local_images:
        src = Path(A.local_images) / f"{pid}.webp"
        if src.exists():
            (OUT / "img").mkdir(exist_ok=True)
            shutil.copy(src, OUT / "img" / src.name)
            m["thumb_url"] = m["image_url"] = f"img/{src.name}"   # preview: thumbnails only
        else:
            m["thumb_url"] = m["image_url"] = None
    if w:
        m["thumb_w"], m["thumb_h"] = w, h
    bundle[pid] = m
    if not A.bundle:
        (OUT / "p" / f"{pid}.json").write_text(json.dumps(m, ensure_ascii=False))
    # The gallery record. Deliberately lean: at twenty thousand figures this file is the page weight,
    # so the full-size image url, caption, abstract and description stay in p/<id>.json.
    recs.append({**r, "style": m.get("style") or [], "thumb_url": m["thumb_url"], "conf": m.get("role_confidence"),
                 "sc": bool(m.get("self_contained")),
                 **({"ar": ar, **({"w": w, "h": h} if w else {})} if ar and m["thumb_url"] else {})})

if A.bundle:
    (OUT / "papers.json").write_text(json.dumps(bundle, ensure_ascii=False, separators=(",", ":")))
    shutil.rmtree(OUT / "p")
(OUT / "index.json").write_text(json.dumps(recs, ensure_ascii=False, separators=(",", ":")))

for p in OUT.glob("*.html"):             # the headline count, so it is never a stale hardcoded number
    t = p.read_text()
    if "{{COUNT}}" in t:
        p.write_text(t.replace("{{COUNT}}", f"{len(recs):,}"))

roles = ROOT / "references" / "roles.md"
ROLE_IDS = ("concept-schematic, headline-result, study-design, gap-framing, background-primer, "
            "tool-validation, clinical-motivation, system-qualification, discovery-screen")
(OUT / "llms.txt").write_text(f"""# Fig1 Atlas · Nature

> Figure 1s from open-access life-science papers (PMC Open Access Subset, CC BY / CC BY-SA / CC0),
> annotated by the job each figure does for its paper's argument: one of nine roles, a one-sentence
> claim, the layout, the panel inventory, tags, style and a written description. Use it to find
> Figure 1 templates for a paper being written. {len(recs)} figures.

Repo (preferred; contains SKILL.md and search scripts): {REPO_URL}
Index (all records, JSON array): {SITE_URL}/index.json
One paper's full metadata: {SITE_URL}/p/<id>.json   (ids are PMCIDs, e.g. p/PMC12864740.json)
Role definitions, with disambiguation rules: {REPO_URL}/blob/main/references/roles.md

## The nine roles
{ROLE_IDS}

They describe what the figure does for the argument, not its subject matter, so a cancer paper and a
geochemistry paper can share a role. Two facts about this literature, measured on the induction
sample of 80: 26 of 80 Figure 1s contain no results at all, and only 6 of 80 are self-contained
(the figure alone lets a reader state the paper's claim). Figure 1 here usually sets the argument
up rather than delivering it, so a schematic-only Figure 1 is normal and not a weakness.

## Workflow
1. Read the user's draft; write in two lines what Figure 1 must do for the argument; pick 1-2 roles
   from the list above.
2. If you can run code, clone the repo and follow SKILL.md (scripts/search.py --role ... --tags ...).
   Otherwise fetch index.json and filter: exact role match first, then panel_mix and tag overlap,
   then title/claim keywords. Filter on the primary `role`; `role2` is a secondary reading.
3. Fetch p/<id>.json for ~20 shortlisted ids; read description, layout, panel_mix and caption; cut to ~8.
4. Look at image_url. Every hosted figure is CC BY, CC BY-SA or CC0 and is reproduced unmodified.
5. Return 3-5 templates: paper + DOI link, why it fits, a panel-by-panel mapping of the user's
   content; end with one recommended pick.

## Fields
Authors' own words: caption, caption_title, abstract, quote (null unless verified verbatim). The only
change made to them is that PMC's inline LaTeX source for equations is dropped, keeping the rendered
glyphs that the printed article shows.
This atlas's interpretation, model-written and fallible: role, role2, role_confidence, claim,
layout, tags, panel_mix, style, description, evidence, self_contained.
Attribution: citation, doi, url, pmc_url, license, license_raw, license_statement. Cite the paper,
never the atlas; borrow the layout, not the artwork.
""")
(OUT / ".nojekyll").write_text("")
print(f"built {OUT} with {len(recs)} records"
      + ("" if roles.exists() else "  (warning: references/roles.md is missing)"))
