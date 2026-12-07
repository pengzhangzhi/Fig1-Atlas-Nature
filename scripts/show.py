#!/usr/bin/env python3
"""Print the full record for one or more figures: what the atlas thinks the figure argues, the
paper's own caption and abstract, provenance and the image URL.

  python3 scripts/show.py PMC10017713
  python3 scripts/show.py --json PMC10017713 PMC10067964     # raw meta.json, for agents
  python3 scripts/show.py --abstract PMC10017713

Fields under "this atlas's reading" are written by a model and can be wrong. "quote" is the
paper's own words, checked verbatim against the caption before publication.
"""
import argparse, json, os, sys, textwrap, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = os.environ.get("FIG1N_ATLAS_SITE", "https://pengzhangzhi.github.io/Fig1-Atlas-Nature").rstrip("/")


sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from _data import load_meta
except ImportError:                       # standalone copy of this script
    def load_meta(pid):
        p = ROOT / "data" / "papers" / pid / "meta.json"
        if p.exists():
            return json.loads(p.read_text())
        req = urllib.request.Request(f"{SITE}/p/{pid}.json", headers={"User-Agent": "fig1-atlas-nature-skill"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+", help="PMCIDs, e.g. PMC10017713")
    ap.add_argument("--json", action="store_true", help="print raw meta.json")
    ap.add_argument("--abstract", action="store_true", help="also print the paper abstract")
    ap.add_argument("--width", type=int, default=100)
    a = ap.parse_args()
    out, missing, found = [], 0, 0
    for pid in a.ids:
        try:
            m = load_meta(pid)
        except Exception as e:
            missing += 1
            print(f"== {pid}: not found ({type(e).__name__}: {e})\n", file=sys.stderr)
            continue
        found += 1
        if a.json:
            out.append(m)
            continue
        w = lambda s: textwrap.fill(" ".join(str(s or "").split()), a.width,
                                    initial_indent="  ", subsequent_indent="  ") or "  (none)"
        role = m.get("role", "?") + (f" + {m['role2']}" if m.get("role2") else "")
        print(f"== {m['id']}  |  {m.get('journal')} {m.get('year')}  |  {m.get('title')}")
        print(f"role:     {role}  (confidence {m.get('role_confidence')})")
        print(f"claim:    {m.get('claim')}")
        print(f"layout:   {m.get('layout')}")
        print(f"panels:   {', '.join(m.get('panel_mix') or []) or '-'}")
        print(f"style:    {', '.join(m.get('style') or []) or '-'}")
        print(f"tags:     {', '.join(m.get('tags') or []) or '-'}")
        print(f"contains: {'new data' if m.get('evidence') else 'no new data (schematic only)'}"
              f"; {'self-contained' if m.get('self_contained') else 'not self-contained'}")
        print("description (this atlas's reading):")
        print(w(m.get("description")))
        if m.get("quote"):
            print("quote (the paper's own words, verified verbatim):")
            print(w(f'"{m["quote"]}"'))
        print("caption" + (f" -- {m['caption_title']}" if m.get("caption_title") else "") + ":")
        print(w(m.get("caption")))
        if a.abstract:
            print("abstract:")
            print(w(m.get("abstract")))
        print(f"paper:    {m.get('url')}   pmc: {m.get('pmc_url')}   doi: {m.get('doi')}")
        print(f"license:  {m.get('license')} ({m.get('license_raw')})   annotated by: {m.get('annotated_by')}")
        print(f"citation: {m.get('citation')}")
        print(f"image:    {m.get('image_url')}")
        print(f"thumb:    {m.get('thumb_url')}")
        print()
    if a.json:
        print(json.dumps(out[0] if len(out) == 1 else out, ensure_ascii=False, indent=1))
    sys.exit(1 if missing and not found else 0)


if __name__ == "__main__":
    main()
