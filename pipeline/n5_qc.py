"""Stage 5 (optional, runs before publish): quality flags and a by-eye spot check.

There is no cropping here, so the crop-geometry flags of the arXiv pipeline do not apply. What can
still go wrong: the image is a tiny or near-blank file, the caption is missing, the model is unsure
of the role, the model says the image is not a figure, or the "Figure 1" in the XML is really a
graphical abstract or a scheme.

  python n5_qc.py natcommun                 -> CACHE/work/qc_<key>.jsonl + a spot-check id list
  python n5_qc.py natcommun --sheet out/qc  -> labelled contact sheets of the spot-check sample
"""
import argparse, random
from collections import Counter
from pathlib import Path
from common import CACHE, JOURNALS, read_jsonl, write_jsonl


def flags_for(f, a, img):
    out = []
    if f.get("status") != "ok":
        return [f"fetch:{f.get('status')}"]
    if not img.exists():
        return ["no-image"]
    kb = img.stat().st_size / 1024
    if kb < 12:
        out.append("tiny-image")
    if not (f["fig"].get("caption") or f["fig"].get("title")):
        out.append("no-caption")
    if a is None:
        out.append("not-annotated")
        return out
    if (a.get("role_confidence") or 0) < 0.5:
        out.append("low-role-confidence")
    if a.get("is_figure") is False:
        out.append("not-a-figure")
    q = a.get("caption_quote")
    if q and not q.get("verified"):
        out.append("unverified-quote")
    return out


def sheet(ids, out, per=12, labels=None):
    from PIL import Image, ImageDraw
    W, cols = 520, 3
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    made = []
    for s in range(0, len(ids), per):
        tiles = []
        for pid in ids[s:s + per]:
            p = CACHE / "figs" / f"{pid}.jpg"
            im = Image.open(p).convert("RGB") if p.exists() else Image.new("RGB", (480, 120), "#ddd")
            im = im.resize((W - 20, max(1, round(im.height * (W - 20) / im.width))))
            if im.height > 600:
                im = im.crop((0, 0, im.width, 600))
            t = Image.new("RGB", (W, im.height + 34), "#888"); t.paste(im, (10, 28))
            ImageDraw.Draw(t).text((10, 8), f"{pid}  {(labels or {}).get(pid, '')}"[:70], fill="white")
            tiles.append(t)
        rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
        H = sum(max(t.height for t in r) for r in rows)
        sh = Image.new("RGB", (W * cols, H), "#555"); y = 0
        for r in rows:
            for j, t in enumerate(r):
                sh.paste(t, (j * W, y))
            y += max(t.height for t in r)
        f = f"{out}_{s // per}.png"
        sh.save(f); made.append(f); print(f)
    return made


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key", choices=sorted(JOURNALS))
    ap.add_argument("--spot", type=int, default=48)
    ap.add_argument("--sheet", help="also render contact sheets with this path prefix")
    a = ap.parse_args()
    fig = {r["pmcid"]: r for r in read_jsonl(CACHE / "work" / f"fig1_{a.key}.jsonl")}
    ann = {r["pmcid"]: r for r in read_jsonl(CACHE / "work" / f"annotated_{a.key}.jsonl")}
    rows = [{"id": i, "flags": flags_for(f, ann.get(i), CACHE / "figs" / f"{i}.jpg")}
            for i, f in sorted(fig.items())]
    write_jsonl(CACHE / "work" / f"qc_{a.key}.jsonl", rows)
    c = Counter(f for r in rows for f in r["flags"])
    print(f"{len(rows)} fetched; {sum(1 for r in rows if not r['flags'])} clean")
    for k, n in c.most_common():
        print(f"  {k:22s} {n}")
    ok = [r["id"] for r in rows if not r["flags"]]
    random.seed(0)
    spot = sorted(random.sample(ok, min(a.spot, len(ok))))
    p = CACHE / "work" / f"spotcheck_{a.key}.txt"
    p.write_text("\n".join(spot) + "\n")
    print("spot-check list:", p)
    if a.sheet:
        sheet(spot, a.sheet, labels={i: f"{ann[i]['role']} {ann[i].get('role_confidence')}"
                                     for i in spot if i in ann})


if __name__ == "__main__":
    main()
