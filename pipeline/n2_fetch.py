"""Stage 2: fetch the JATS XML and the Figure 1 image for each selected article.

Replaces the arXiv pipeline's s2_match + s3_extract: there is nothing to match (PMCID is the key)
and nothing to crop (each figure is already its own file). What we take from the XML is the
abstract, the section headings, every figure's label and caption, and the sentences in the body
that cite Figure 1 -- the context the annotator reads.

Output: CACHE/xml/<pmcid>.xml, CACHE/figs/<pmcid>.jpg, CACHE/work/fig1_<key>.jsonl
Usage: python n2_fetch.py natcommun [--license cc-by cc0] [--limit N]
"""
import argparse, concurrent.futures as cf, json, re, xml.etree.ElementTree as ET
import requests
from common import BUCKET, CACHE, JOURNALS, UA, clean_jats, polite_get, read_jsonl, strip_fig_prefix, write_jsonl

XLINK = "{http://www.w3.org/1999/xlink}href"
FIGNO = re.compile(r"(?:Fig(?:ure)?\.?)\s*(\d+)", re.I)


def text(el):
    return clean_jats(" ".join("".join(el.itertext()).split())) if el is not None else ""


def _decap(cap, title):
    """JATS puts the caption title inside <caption>, so itertext() yields it twice."""
    return cap[len(title):].lstrip(" .") if title and cap.startswith(title) else cap


def figures(root):
    out = []
    for f in root.iter("fig"):
        lab = text(f.find("label"))
        m = FIGNO.search(lab)
        g = f.find(".//graphic")
        out.append({"n": int(m.group(1)) if m else None, "label": lab,
                    "title": text(f.find("caption/title")) or None,
                    "caption": _decap(strip_fig_prefix(text(f.find("caption"))),
                                      text(f.find("caption/title"))),
                    "href": (g.attrib.get(XLINK) if g is not None else None)})
    return out


def mentions(root, n, limit=6):
    """Sentences in the body that cite Figure n -- how the authors themselves use the figure."""
    body = root.find("body")
    if body is None:
        return []
    out = []
    for p in body.iter("p"):
        t = text(p)
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z(])", t):
            for k in FIGNO.findall(s):
                if int(k) == n and 40 < len(s) < 600:
                    out.append(s); break
            if len(out) >= limit:
                return out
    return out


def sections(root):
    body = root.find("body")
    return [text(s.find("title")) for s in body.iter("sec") if s.find("title") is not None][:40] if body is not None else []


def license_text(root):
    lic = root.find(".//license")
    return text(lic)[:600] or None


def one(session, r, want_fig=1, force=False):
    pm, v = r["pmcid"], r["version"]
    xp = CACHE / "xml" / f"{pm}.xml"
    if not xp.exists() or force:
        g = polite_get(session, f"{BUCKET}/{pm}.{v}/{pm}.{v}.xml")
        if g is None or g.status_code != 200:
            return {"pmcid": pm, "status": "no_xml"}
        xp.write_bytes(g.content)
    try:
        root = ET.fromstring(xp.read_bytes())
    except ET.ParseError as e:
        return {"pmcid": pm, "status": f"bad_xml:{e}"}

    figs = figures(root)
    f1 = next((f for f in figs if f["n"] == want_fig), None)
    if not f1:
        return {"pmcid": pm, "status": "no_fig1", "n_figs": len(figs)}

    # the graphic href may or may not carry an extension; resolve it against the article's file list
    base = (f1["href"] or "").rsplit("/", 1)[-1]
    name = next((m for m in r.get("media") or [] if m == base or m.rsplit(".", 1)[0] == base), None)
    img = CACHE / "figs" / f"{pm}.jpg"
    if name and (not img.exists() or force):
        g = polite_get(session, f"{BUCKET}/{pm}.{v}/{name}")
        if g is not None and g.status_code == 200:
            img.write_bytes(g.content)
    meta = root.find(".//article-meta")
    return {"pmcid": pm, "status": "ok" if img.exists() else "no_image",
            "journal": r["journal"], "year": r["year"], "doi": r["doi"], "title": r["title"],
            "license": r["license"], "license_raw": r["license_raw"],
            "license_statement": license_text(root),
            "abstract": text(meta.find("abstract")) if meta is not None and meta.find("abstract") is not None else None,
            "sections": sections(root),
            "n_figs": len(figs),
            "fig": {k: f1[k] for k in ("n", "label", "title", "caption")},
            "image": name, "mentions": mentions(root, want_fig),
            "all_captions": [{"n": f["n"], "caption": f["caption"][:400]} for f in figs if f["n"]],
            }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key", choices=sorted(JOURNALS))
    ap.add_argument("--license", nargs="*", default=["cc-by", "cc0", "cc-by-sa"],
                    help="licences to fetch images for; default = the ones we may redistribute freely")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    papers = [r for r in read_jsonl(CACHE / "work" / f"papers_{a.key}.jsonl")
              if not a.license or r["license"] in a.license]
    if a.limit:
        papers = papers[:a.limit]
    out = CACHE / "work" / f"fig1_{a.key}.jsonl"
    done = {r["pmcid"]: r for r in read_jsonl(out)} if not a.force else {}
    todo = [r for r in papers if r["pmcid"] not in done]
    print(f"{len(papers)} articles; {len(done)} already fetched, {len(todo)} to go", flush=True)
    session = requests.Session(); session.headers["User-Agent"] = UA
    rows = list(done.values())
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for i, res in enumerate(ex.map(lambda r: one(session, r, force=a.force), todo), 1):
            rows.append(res)
            # checkpoint, so annotation can start on what is fetched instead of waiting for all
            if i % 250 == 0:
                write_jsonl(out, rows)
                print(f"  {i}/{len(todo)}", flush=True)
    write_jsonl(out, rows)
    from collections import Counter
    for k, n in Counter(r["status"] for r in rows).most_common():
        print(f"  {k:12s} {n}")


if __name__ == "__main__":
    main()
