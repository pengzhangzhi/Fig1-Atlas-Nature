#!/usr/bin/env python3
"""Search the Fig1 Atlas (Nature family) for a Figure 1 template that makes the same kind of
argument as yours -- whatever the subject matter.

Ranking is deliberately topic-blind: the keyword index covers the abstracted fields (role, claim,
layout, tags, panel mix), NOT the paper title, so a query about proving a mouse model is really
diseased can surface a geochemistry figure that does the same job. Pass --include-title to put
titles back in if you really want a topical search.

  BM25 (default)      keyword relevance over the abstracted fields
  --semantic          hybrid: 0.35 * normalized BM25 + embedding cosine (what the website runs)

Filters are AND-ed across facets and OR-ed within one facet.

  python3 scripts/search.py "show my model system really has the disease phenotype"
  python3 scripts/search.py --semantic "prior methods fail, ours does not" --limit 10
  python3 scripts/search.py --role concept-schematic,gap-framing --no-evidence
  python3 scripts/search.py --panel-mix "flow/consort diagram" --year 2023-2025 --json
  python3 scripts/search.py --roles            # role counts
  python3 scripts/search.py --list-tags screen # tag vocabulary containing "screen"
"""
import argparse, json, math, os, re, sys, urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = os.environ.get("FIG1N_ATLAS_SITE", "https://pengzhangzhi.github.io/Fig1-Atlas-Nature").rstrip("/")
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
EMBED_MODEL = "BAAI/bge-small-en-v1.5"

# What BM25 reads. Title is excluded on purpose: see the module docstring.
SEARCH_FIELDS = ["role", "role2", "claim", "layout", "tags", "panel_mix"]
FACETS = ["role", "tags", "panel_mix", "journal"]      # year and evidence are handled separately

tok = lambda s: re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", (s or "").lower())
STOP = set("a an the of for and or to in on with via by from is are was were we our i my it its that this as "
           "at be been can could do does how if into need needs not so than then there they what when which "
           "who will would want wants show shows showing some any all more most".split())


sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from _data import load_index          # one dict per figure, in the order embed.py wrote vectors.bin
except ImportError:                       # standalone copy of this script
    def load_index():
        p = ROOT / "data" / "index.jsonl"
        if p.exists():
            with open(p) as f:
                return [json.loads(l) for l in f if l.strip()]
        req = urllib.request.Request(f"{SITE}/index.json", headers={"User-Agent": "fig1-atlas-nature-skill"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())


def flat(r, f):
    v = r.get(f)
    if isinstance(v, (list, tuple)):
        return " ".join(map(str, v))
    return "" if v is None else str(v)


def text_of(r, include_title=False):
    fields = (["title"] if include_title else []) + SEARCH_FIELDS
    return " ".join(flat(r, f) for f in fields)


def bm25(docs, qs):
    """Okapi BM25 (k1=1.2, b=0.75) with the kit's prefix-match bonus for words over 3 characters,
    so 'schematic' also fires on 'schematics'. Returns a list of raw scores."""
    D = [tok(d) for d in docs]
    N = max(len(D), 1)
    avg = sum(map(len, D)) / N or 1.0
    df = Counter(w for d in D for w in set(d))
    tf = [Counter(d) for d in D]
    out = []
    for c, d in zip(tf, D):
        s = 0.0
        for w in qs:
            f = c.get(w, 0)
            if len(w) > 3:
                f += 0.5 * sum(v for k, v in c.items() if k != w and k.startswith(w))
            if not f:
                continue
            n = df.get(w, 0)
            idf = math.log(1 + (N - n + 0.5) / (n + 0.5))
            s += idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * len(d) / avg))
        out.append(s)
    return out


def vectors(n):
    """Unit-normalized float32 doc vectors from data/vectors.bin, or None if not built yet."""
    import numpy as np
    bin_, man = ROOT / "data" / "vectors.bin", ROOT / "data" / "vectors.json"
    if not bin_.exists():
        return None, "data/vectors.bin is missing; run pipeline/embed.py"
    v = np.frombuffer(bin_.read_bytes(), dtype=np.int8)
    dim = json.loads(man.read_text()).get("dim") if man.exists() else None
    dim = dim or (v.size // max(n, 1))
    if v.size != n * dim:
        return None, f"data/vectors.bin holds {v.size // dim} rows but the index has {n}; re-run pipeline/embed.py"
    return v.reshape(n, dim).astype(np.float32) / 127.0, None


def embed_query(q):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBED_MODEL).encode([QUERY_PREFIX + q], normalize_embeddings=True)[0]


def parse_year(spec):
    """'2024', '2023-2025' or '2023,2025' -> a predicate on the year field."""
    if not spec:
        return lambda y: True
    ok, ranges = set(), []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"(\d{4})\s*-\s*(\d{4})", part)
        if m:
            ranges.append((int(m.group(1)), int(m.group(2))))
        elif re.fullmatch(r"\d{4}", part):
            ok.add(int(part))
        else:
            sys.exit(f"bad --year {part!r}; use 2024, 2023-2025 or 2023,2025")
    return lambda y: y is not None and (int(y) in ok or any(a <= int(y) <= b for a, b in ranges))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", nargs="*", help="free text: what your figure needs to argue")
    ap.add_argument("--q", default="", help="the same free-text query, as a flag")
    ap.add_argument("--role", default="", help="comma-separated roles (see --roles)")
    ap.add_argument("--tags", default="", help="comma-separated tags (see --list-tags)")
    ap.add_argument("--panel-mix", default="", help="comma-separated panel kinds, e.g. 'schematic,gel/blot'")
    ap.add_argument("--year", default="", help="2024, 2023-2025 or 2023,2025")
    ap.add_argument("--journal", default="", help="comma-separated journal substrings, e.g. 'Nat Commun'")
    ap.add_argument("--evidence", dest="evidence", action="store_true", default=None,
                    help="only figures that contain new data")
    ap.add_argument("--no-evidence", dest="evidence", action="store_false",
                    help="only purely schematic figures (no data)")
    ap.add_argument("--semantic", action="store_true",
                    help="hybrid ranking: 0.35 * normalized BM25 + embedding cosine")
    ap.add_argument("--include-title", action="store_true",
                    help="also keyword-match the paper title (makes the search topical)")
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--json", action="store_true", help="machine-readable output for agents")
    ap.add_argument("--roles", action="store_true", help="print role counts and exit")
    ap.add_argument("--list-tags", nargs="?", const="", metavar="SUBSTR",
                    help="print the tag vocabulary with counts and exit")
    a = ap.parse_args()

    idx = load_index()
    if not idx:
        sys.exit("no records: data/index.jsonl is empty")
    if a.roles:
        c = Counter(r.get("role") for r in idx)
        c2 = Counter(r.get("role2") for r in idx if r.get("role2"))
        for k, n in c.most_common():
            print(f"{k:22s} {n:6d} primary  {c2.get(k, 0):5d} secondary")
        print(f"{'total':22s} {len(idx):6d}")
        return
    if a.list_tags is not None:
        c = Counter(t for r in idx for t in (r.get("tags") or []) if a.list_tags.lower() in t.lower())
        print(" ".join(f"{t}({n})" for t, n in c.most_common(400)) or "(no tags match)")
        return

    q = " ".join(a.query + ([a.q] if a.q else [])).strip()
    pick = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    want_role, want_tags = set(pick(a.role)), {t.lower() for t in pick(a.tags)}
    want_panel = {p.lower() for p in pick(a.panel_mix)}
    want_journal = [j.lower() for j in pick(a.journal)]
    year_ok = parse_year(a.year)

    known_roles = ({r.get("role") for r in idx} | {r.get("role2") for r in idx}) - {None}
    bad = want_role - known_roles
    if bad:
        sys.exit(f"unknown role(s) {sorted(bad)}; run --roles for the list")

    rows = []
    for i, r in enumerate(idx):
        if want_role and not ({r.get("role"), r.get("role2")} & want_role):
            continue
        if want_tags and not ({t.lower() for t in (r.get("tags") or [])} & want_tags):
            continue
        if want_panel and not ({p.lower() for p in (r.get("panel_mix") or [])} & want_panel):
            continue
        if want_journal and not any(j in (r.get("journal") or "").lower() for j in want_journal):
            continue
        if not year_ok(r.get("year")):
            continue
        if a.evidence is not None and bool(r.get("evidence")) != a.evidence:
            continue
        rows.append((i, r))

    note = ""
    if q and rows:
        qs = [w for w in dict.fromkeys(tok(q)) if w not in STOP] or list(dict.fromkeys(tok(q)))
        raw = bm25([text_of(r, a.include_title) for _, r in rows], qs)
        mx = max(max(raw), 1e-9)
        score = [s / mx for s in raw]
        if a.semantic:
            import numpy as np
            vecs, err = vectors(len(idx))
            if vecs is None:
                note = f"(keyword only: {err})"
            else:
                cos = vecs[[i for i, _ in rows]] @ embed_query(q)
                score = [0.35 * b + max(0.0, float((c - 0.45) / 0.4)) for b, c in zip(score, cos)]
        # Relative cutoff: keep what is within reach of the best hit. A fixed floor returns the
        # whole index for a long query, because every record shares some common word.
        cut = max(0.05, 0.3 * max(score))
        rows = [(s, r) for s, (_, r) in zip(score, rows) if s >= cut]
        rows.sort(key=lambda t: -t[0])
    else:
        rows = [(0.0, r) for _, r in rows]
        rows.sort(key=lambda t: (-(t[1].get("year") or 0), t[1].get("id") or ""))

    hits = rows[:a.limit]
    if a.json:
        print(json.dumps({"query": q, "mode": "hybrid" if (a.semantic and q and not note) else "bm25",
                          "n_hits": len(rows), "n_index": len(idx), "note": note.strip("()") or None,
                          "hits": [dict(r, score=round(s, 4)) for s, r in hits]}, ensure_ascii=False, indent=1))
        return
    mode = "hybrid" if (a.semantic and q and not note) else "keyword"
    print(f"# {len(rows)} hits of {len(idx)} figures, showing {len(hits)}  [{mode}] {note}".rstrip())
    for s, r in hits:
        role = r.get("role", "?") + (f"+{r['role2']}" if r.get("role2") else "")
        panels = ", ".join(r.get("panel_mix") or []) or "-"
        print(f"\n{r['id']}  {f'{s:5.2f}' if q else '     '}  {role}  |  {r.get('journal')} {r.get('year')}"
              f"  |  {'data' if r.get('evidence') else 'schematic only'}")
        print(f"  claim:  {r.get('claim')}")
        print(f"  layout: {r.get('layout')}")
        print(f"  panels: {panels}   tags: {', '.join(r.get('tags') or [])}")
        print(f"  title:  {r.get('title')}")
    if hits:
        print(f"\n# scripts/show.py <id> for the full record; scripts/fetch_fig.py <id> to download the figure")


if __name__ == "__main__":
    main()
