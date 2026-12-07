#!/usr/bin/env python3
"""Download Figure 1 images by id so an agent (or you) can actually look at them.

Images come from the Hugging Face dataset fredzzp/fig1-atlas-nature. Every figure in this atlas is
CC BY, CC BY-SA or CC0 and is redistributed unmodified; credit the paper (scripts/show.py prints
the citation) wherever you reuse one.

  python3 scripts/fetch_fig.py PMC10017713 PMC10067964
  python3 scripts/fetch_fig.py --thumb PMC10017713        # 640px WebP, much smaller
  python3 scripts/fetch_fig.py --out ./figs PMC10017713

Prints "<id>\t<local path>" per success on stdout, and failures on stderr. On the build machine,
figures the dataset has not been uploaded yet are served from the local build cache
($FIG1N_CACHE/figs) instead, so an agent can look at a figure mid-build.
"""
import argparse, os, sys, tempfile, urllib.error, urllib.request
from pathlib import Path

HF_REPO = os.environ.get("FIG1N_HF_REPO", "fredzzp/fig1-atlas-nature")
HF_BASE = f"https://huggingface.co/datasets/{HF_REPO}/resolve/main"
CACHE_FIGS = Path(os.environ.get("FIG1N_CACHE", "/work/zp70/fig1-nature-cache")) / "figs"


def hf_token():
    """Only needed while the image dataset is private."""
    t = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    p = Path(os.environ.get("HF_HOME") or (Path.home() / ".cache" / "huggingface")) / "token"
    if not t and p.exists():
        t = p.read_text().strip()
    return t


def fetch(url, dest, tries=3):
    h = {"User-Agent": "fig1-atlas-nature-skill"}
    tk = hf_token()
    if tk:
        h["Authorization"] = f"Bearer {tk}"
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=180) as r:
                body = r.read()
            tmp = dest.with_suffix(dest.suffix + ".part")
            tmp.write_bytes(body)
            tmp.replace(dest)
            return len(body)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):
                raise
            last = e
        except Exception as e:
            last = e
    raise last


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+", help="PMCIDs, e.g. PMC10017713")
    ap.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "fig1_atlas_nature_figs"),
                    help="download directory (default: <system temp>/fig1_atlas_nature_figs, outside the repo)")
    ap.add_argument("--thumb", action="store_true", help="640px WebP thumbnail instead of the full JPEG")
    ap.add_argument("--force", action="store_true", help="re-download even if the file is already there")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    bad = 0
    for pid in a.ids:
        sub, ext = ("thumbs", ".webp") if a.thumb else ("images", ".jpg")
        dest = out / (pid + ext)
        if dest.exists() and not a.force:
            print(f"{pid}\t{dest}")
            continue
        try:
            fetch(f"{HF_BASE}/{sub}/{pid}{ext}", dest)
        except urllib.error.HTTPError as e:
            src = CACHE_FIGS / f"{pid}.jpg"
            if e.code == 404 and src.exists():        # built but not uploaded yet
                dest = out / (pid + ".jpg")
                dest.write_bytes(src.read_bytes())
                print(f"{pid}\t{dest}")
                continue
            bad += 1
            why = ("not in the dataset yet -- the images may not be uploaded; check the id with "
                   "scripts/show.py" if e.code == 404 else
                   "the dataset needs a token; set HF_TOKEN or run `huggingface-cli login`")
            print(f"{pid}: HTTP {e.code} -- {why}", file=sys.stderr)
            continue
        except Exception as e:
            bad += 1
            print(f"{pid}: download failed ({type(e).__name__}: {e})", file=sys.stderr)
            continue
        print(f"{pid}\t{dest}")
    sys.exit(1 if bad and bad == len(a.ids) else 0)


if __name__ == "__main__":
    main()
