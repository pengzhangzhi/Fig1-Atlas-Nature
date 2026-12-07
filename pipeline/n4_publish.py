"""Stage 4: publish the repository data files, thumbnails and (optionally) the image dataset.

  data/index.jsonl              one short line per figure -- what the site and search scan
  data/papers/<id>/meta.json    the full record, including provenance
  data/missing.jsonl            papers we hold but cannot show, and why
  data/aspect.json              thumbnail width/height, so the gallery reserves space before load
  Hugging Face dataset          images/<id>.jpg + thumbs/<id>.webp

Every paper published here is under CC BY, CC BY-SA or CC0, so the figure may be redistributed
with attribution. Anything else is listed in missing.jsonl with reason "license" and never has an
image hosted. Interpretive fields (role, claim, layout, description) are this atlas's own reading,
not the authors' words; the one quoted field is verified verbatim or dropped.

Usage: python n4_publish.py natcommun [--upload] [--workers 16]
"""
import argparse, json, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from common import CACHE, JOURNALS, REPO, read_jsonl, write_jsonl

HF_REPO = "fredzzp/fig1-atlas-nature"
HF_BASE = f"https://huggingface.co/datasets/{HF_REPO}/resolve/main"
HOSTABLE = {"cc-by", "cc-by-sa", "cc0"}
INDEX_KEYS = ["id", "title", "journal", "year", "role", "role2", "claim", "layout", "tags",
              "panel_mix", "img", "evidence"]
THUMB_W = 640
STAGE = CACHE / "hf_stage"


def thumb(src, dst, width=THUMB_W):
    from PIL import Image
    im = Image.open(src)
    im = im.convert("RGB")
    if im.width > width:
        im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "WEBP", quality=82, method=4)
    return im.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="+", choices=sorted(JOURNALS))
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()

    data = REPO / "data"
    (data / "papers").mkdir(parents=True, exist_ok=True)
    papers, missing, aspect = [], [], {}

    for key in a.keys:
        fig = {r["pmcid"]: r for r in read_jsonl(CACHE / "work" / f"fig1_{key}.jsonl")}
        ann = {r["pmcid"]: r for r in read_jsonl(CACHE / "work" / f"annotated_{key}.jsonl")}
        allp = {r["pmcid"]: r for r in read_jsonl(CACHE / "work" / f"papers_{key}.jsonl")}
        for pm, p in sorted(allp.items()):
            f, an = fig.get(pm), ann.get(pm)
            short = lambda why: missing.append({"id": pm, "title": p.get("title"), "doi": p.get("doi"),
                                                "journal": p["journal"], "year": p["year"], "reason": why})
            if p["license"] not in HOSTABLE:
                short("license"); continue
            if not f or f["status"] != "ok":
                short((f or {}).get("status", "not-fetched")); continue
            if not an:
                short("not-annotated"); continue
            if an.get("is_figure") is False:
                short("not-a-figure"); continue
            q = an.get("caption_quote")
            papers.append({
                "id": pm, "pmcid": pm, "doi": p.get("doi"), "pmid": p.get("pmid"),
                "title": p["title"], "journal": p["journal"], "year": p["year"],
                "citation": p.get("citation"),
                "license": p["license"], "license_raw": p.get("license_raw"),
                "license_statement": f.get("license_statement"),
                "url": f"https://doi.org/{p['doi']}" if p.get("doi") else f"https://pmc.ncbi.nlm.nih.gov/articles/{pm}/",
                "pmc_url": f"https://pmc.ncbi.nlm.nih.gov/articles/{pm}/",
                # the paper's own words
                "caption": f["fig"].get("caption"), "caption_title": f["fig"].get("title"),
                "abstract": f.get("abstract"), "n_figs": f.get("n_figs"),
                "quote": q["text"] if q and q.get("verified") else None,
                # this atlas's reading
                "role": an["role"], "role2": an.get("role2"),
                "role_confidence": an.get("role_confidence"),
                "claim": an["claim"], "layout": an["layout"], "tags": an.get("tags") or [],
                "panel_mix": an.get("panel_mix") or [], "style": an.get("style") or [],
                "description": an["description"],
                "evidence": bool(an.get("evidence_in_figure")),
                "self_contained": bool(an.get("self_contained")),
                "annotated_by": an.get("model"),
                "image_url": f"{HF_BASE}/images/{pm}.jpg",
                "thumb_url": f"{HF_BASE}/thumbs/{pm}.webp",
                "img": p["license"],
            })

    # thumbnails, and the image staging tree for Hugging Face
    (STAGE / "images").mkdir(parents=True, exist_ok=True)
    (STAGE / "thumbs").mkdir(parents=True, exist_ok=True)

    def stage_one(r):
        src = CACHE / "figs" / f"{r['id']}.jpg"
        if not src.exists():
            return None
        img = STAGE / "images" / f"{r['id']}.jpg"
        if not img.exists():
            shutil.copy(src, img)
        t = STAGE / "thumbs" / f"{r['id']}.webp"
        try:
            from PIL import Image
            w, h = thumb(src, t) if not t.exists() else Image.open(t).size
        except Exception:
            return None
        return r["id"], [w, h]

    with ThreadPoolExecutor(a.workers) as ex:
        for got in ex.map(stage_one, papers):
            if got:
                aspect[got[0]] = got[1]

    for r in papers:
        d = data / "papers" / r["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "meta.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
    write_jsonl(data / "index.jsonl", [{k: r.get(k) for k in INDEX_KEYS} for r in papers])
    write_jsonl(data / "missing.jsonl", missing)
    (data / "aspect.json").write_text(json.dumps(aspect, separators=(",", ":")))

    from collections import Counter
    print(f"published {len(papers)} figures; {len(missing)} not shown")
    for k, n in Counter(m["reason"] for m in missing).most_common():
        print(f"  missing: {k:16s} {n}")
    for k, n in Counter(r["role"] for r in papers).most_common():
        print(f"  {k:22s} {n:6d}  {n/max(len(papers),1):5.1%}")

    if a.upload:
        from huggingface_hub import HfApi
        api = HfApi()
        api.create_repo(HF_REPO, repo_type="dataset", exist_ok=True)
        (STAGE / "README.md").write_text(f"""---
license: cc-by-4.0
task_categories: [image-to-text]
pretty_name: Fig1 Atlas (Nature family)
---

# Fig1 Atlas - Nature family

Figure 1 of {len(papers)} openly licensed life-science papers, with the role each figure plays in
its paper's argument. Every figure here is CC BY, CC BY-SA or CC0 and is reproduced unmodified,
with attribution, from the PMC Open Access Subset. Each figure's own paper is credited in
`metadata.jsonl` and on the website.

* `images/<pmcid>.jpg` - Figure 1 as the publisher distributed it
* `thumbs/<pmcid>.webp` - {THUMB_W}px wide thumbnail
* `metadata.jsonl` - one record per figure

Site: https://pengzhangzhi.github.io/Fig1-Atlas-Nature
Code: https://github.com/pengzhangzhi/Fig1-Atlas-Nature
""")
        write_jsonl(STAGE / "metadata.jsonl", papers)
        api.upload_large_folder(folder_path=str(STAGE), repo_id=HF_REPO, repo_type="dataset")
        print(f"uploaded to {HF_BASE}")


if __name__ == "__main__":
    main()
