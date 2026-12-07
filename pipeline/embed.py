"""Embed every figure's abstracted, topic-light fields so the atlas can be searched by what a
figure ARGUES rather than by what it is about.

  python pipeline/embed.py            -> data/vectors.bin (int8) + data/vectors.json (manifest)

Embedded: claim, layout, role, role2, panel_mix, tags, description -- deliberately NOT the title
and NOT the abstract. Including either pulls the nearest neighbours back towards subject matter,
which is exactly what this atlas exists to get away from: a cancer-biology reader has to be able to
land on a geochemistry Figure 1 that makes their argument.

`description` is not in data/index.jsonl, so it is joined in from data/papers/<id>/meta.json.
Rows are written in index.jsonl order, which is the order site/ and scripts/search.py assume.

The browser runs the same model through transformers.js (Xenova/bge-small-en-v1.5, CLS pooling,
normalized) and embeds only the *query*, with QUERY_PREFIX below. Keep that prefix and the model
in step with site/ or browser scores stop being comparable to the offline ones.

Memory: encoding is chunked and the int8 rows are appended straight to disk, so 20k records cost
~30 MB of vectors and nothing proportional in RAM.
"""
import argparse, json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
MODEL = "BAAI/bge-small-en-v1.5"          # browser twin: Xenova/bge-small-en-v1.5
BROWSER_MODEL = "Xenova/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
EMBED_FIELDS = ["claim", "layout", "role", "role2", "panel_mix", "tags", "description"]


def flat(v):
    if isinstance(v, (list, tuple)):
        return " ".join(str(x) for x in v if x)
    if v is None or isinstance(v, bool):      # `v in (None, False)` would also swallow 0
        return ""
    return str(v)


def embed_text(r):
    """The document text, identical for the offline index and anything that reproduces it."""
    return " ".join(s for s in (flat(r.get(f)) for f in EMBED_FIELDS) if s)


def load_rows(root=ROOT, need=("description",)):
    """index.jsonl, with the extra meta.json fields merged in (index order preserved)."""
    rows = []
    with open(root / "data" / "index.jsonl") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    for r in rows:
        if any(k not in r for k in need):
            p = root / "data" / "papers" / r["id"] / "meta.json"
            if p.exists():
                m = json.loads(p.read_text())
                for k in need:
                    r.setdefault(k, m.get(k))
                r["_meta"] = m
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", type=int, default=64, help="sentence-transformers batch size")
    ap.add_argument("--chunk", type=int, default=4096, help="records held in memory per flush")
    a = ap.parse_args()
    from sentence_transformers import SentenceTransformer

    rows = load_rows()
    if not rows:
        raise SystemExit("data/index.jsonl is empty; run pipeline/n4_publish.py first")
    nodesc = sum(1 for r in rows if not r.get("description"))
    m = SentenceTransformer(MODEL)
    out = ROOT / "data" / "vectors.bin"
    tmp = out.with_suffix(".bin.tmp")
    dim = None
    with open(tmp, "wb") as fh:
        for s in range(0, len(rows), a.chunk):
            part = rows[s:s + a.chunk]
            v = m.encode([embed_text(r) for r in part], batch_size=a.batch,
                         normalize_embeddings=True, show_progress_bar=False)
            dim = int(v.shape[1])
            fh.write(np.clip(np.round(v * 127), -127, 127).astype(np.int8).tobytes())
            print(f"  {min(s + a.chunk, len(rows))}/{len(rows)}", flush=True)
    tmp.replace(out)
    (ROOT / "data" / "vectors.json").write_text(json.dumps({
        "model": BROWSER_MODEL, "offline_model": MODEL, "dim": dim, "n": len(rows),
        "query_prefix": QUERY_PREFIX, "fields": EMBED_FIELDS, "quantization": "int8/127",
        "ids": [r["id"] for r in rows]}))
    print(f"embedded {len(rows)} records, dim {dim}, {out.stat().st_size // 1024} KB"
          + (f"  ({nodesc} had no description)" if nodesc else ""))


if __name__ == "__main__":
    main()
