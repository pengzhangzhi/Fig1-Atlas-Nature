"""Evaluation 2: does retrieval find figures that make the same ARGUMENT, rather than figures about
the same subject?

That is the whole claim of this atlas. A cancer biologist should be able to land on a geochemistry
Figure 1 because it does the rhetorical job they need. The test: realistic queries in the voice of a
life scientist who has to draw a Figure 1, four rankers, and a blind LLM judge scoring every pooled
candidate on two *separate* scales.

  bm25-all     keyword relevance over all text, title and abstract included (the topical baseline)
  emb-all      embedding of title + abstract + caption + the abstracted fields
  emb-struct   embedding of the abstracted, topic-light fields only (data/vectors.bin, what the site uses)
  hybrid       0.35 * normalized bm25-all + max(0, (cos_struct - 0.45) / 0.4)   (what search.py runs)

  useful  (0-2): would this figure serve as a template for the argument they described?
  topical (0-2): is it about the same research subject?

Reported per ranker: mean useful@5, mean topical@5, nDCG@5 on usefulness. The result to look for is
**useful well above topical**: high usefulness with low topicality is cross-topic analogy working,
and is the opposite of what a keyword search over titles gives you.

The judge sees candidates in a shuffled order with no ranker attribution and no scores, so it cannot
tell which system proposed what.

  python pipeline/e2_retrieval.py [--limit-queries N] [--model sonnet]
  -> docs/eval/retrieval.json

With only a few dozen records published the pools overlap almost completely and the rankers cannot
separate; the run then marks itself "smoke_test": true and the numbers are a plumbing check, not an
evaluation.
"""
import argparse, json, math, random, re, sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from embed import MODEL, QUERY_PREFIX, embed_text, load_rows      # noqa: E402
from llm import ask                                               # noqa: E402

OUT = ROOT / "docs" / "eval" / "retrieval.json"
SMOKE_BELOW = 200          # fewer published figures than this and the run is only a smoke test
RANKERS = ["bm25-all", "emb-all", "emb-struct", "hybrid"]
FULL_FIELDS = ["title", "abstract", "caption_title", "caption", "claim", "layout", "role", "role2",
               "panel_mix", "tags", "description"]

# A life scientist about to draw their own Figure 1. Each names the JOB the figure has to do, and
# each comes from a different subject area, so a ranker that keys on subject matter cannot win.
QUERIES = [
    "I need to show that my new mouse model really has the disease phenotype before any of the mechanism results.",
    "My paper proposes a mechanism nobody has shown yet. How do people draw a hypothesis before they have evidence for it?",
    "I want to open with the known pathway and mark the one step my paper interrogates, without showing any new data.",
    "Existing assays miss short-lived intermediates. I want a figure that puts the old approach next to mine so the gap is obvious.",
    "We ran a genome-wide screen and one hit mattered. How do I show the screen, the ranking and the validated hit in one figure?",
    "I built a new microscope. I need to show the instrument, a picture of the real build, and that it measures a known standard correctly.",
    "I have a 12-site field sampling campaign across a river system and need to show where and when samples were taken.",
    "I need to justify why this receptor is worth studying by showing it predicts survival in a patient cohort.",
    "I want Figure 1 to deliver the headline result straight away: knockout animals lose the phenotype and rescue brings it back.",
    "Our material has to be shown to be what we say it is -- spectra, diffraction, purity -- before any of the device results.",
    "I need a CONSORT-style flow of how 4,300 participants became the 1,100 we analysed, plus the exclusions.",
    "How do people lay out a multi-omics pipeline from sample collection through sequencing to the analysis in one Figure 1?",
    "I want to show that the structure we solved explains a binding event, combining the model with a small confirming experiment.",
    "Our organoids need to be shown faithful to the real tissue, by marker staining and a functional readout, before the drug data.",
    "I need to motivate the study by showing the problem is widespread and unevenly distributed across populations.",
    "I want one figure that both explains our engineered construct and shows the first proof it works in cells.",
]

tok = lambda s: re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", (s or "").lower())


def flat(v):
    if isinstance(v, (list, tuple)):
        return " ".join(str(x) for x in v if x)
    return "" if v is None or isinstance(v, bool) else str(v)


def bm25(docs, q):
    D = [tok(d) for d in docs]
    N = max(len(D), 1)
    avg = sum(map(len, D)) / N or 1.0
    df = Counter(w for d in D for w in set(d))
    out = []
    for d in D:
        c = Counter(d)
        s = 0.0
        for w in set(tok(q)):
            f = c.get(w, 0)
            if f:
                s += math.log(1 + (N - df[w] + .5) / (df[w] + .5)) * f * 2.2 / (f + 1.2 * (.25 + .75 * len(d) / avg))
        out.append(s)
    return np.array(out)


def describe(r):
    """What the judge sees. Deliberately includes the title, so it CAN notice topic mismatch --
    hiding the subject would make the topical score meaningless."""
    return (f"{r.get('title')} ({r.get('journal')} {r.get('year')}). "
            f"Figure 1 role: {r.get('role')}"
            + (f" + {r['role2']}" if r.get("role2") else "")
            + f". It argues: {r.get('claim')} Layout: {r.get('layout')}. "
              f"Panels: {flat(r.get('panel_mix'))}. {(r.get('description') or '')[:600]}")


def judge(q, cands, model):
    items = "\n\n".join(f"[{i}] {describe(r)}" for i, r in enumerate(cands))
    prompt = f"""A researcher writing a life-science paper said: "{q}"

They are looking for a Figure 1 from a published paper to use as a TEMPLATE: a figure that makes the
same kind of argument, which they could adapt to their own subject. Rate every candidate below on
two SEPARATE scales. Do not let one scale influence the other.

useful (0-2): 2 = a strong template for what they asked -- the figure does the same rhetorical job
  and they could redraw it with their own content; 1 = partly useful; 0 = not useful. Judge this for
  their PURPOSE ONLY, completely ignoring whether the research topic matches. A figure from an
  unrelated field that does exactly the right job scores 2.
topical (0-2): 2 = same research subject as the researcher's own work; 1 = related area; 0 = a
  different subject entirely.

Candidates:
{items}

Return only JSON: {{"ratings": [{{"i": 0, "useful": 0, "topical": 0}}, ...]}} with one entry for every
candidate, {len(cands)} in total."""
    d, cost = ask(prompt, model=model)
    out = {}
    for x in d.get("ratings", []):
        try:
            out[int(x["i"])] = (max(0, min(2, int(x["useful"]))), max(0, min(2, int(x["topical"]))))
        except (KeyError, TypeError, ValueError):
            continue
    return out, cost


def dcg(xs):
    return sum((2 ** x - 1) / math.log2(j + 2) for j, x in enumerate(xs))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit-queries", type=int)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    rng = random.Random(a.seed)
    from sentence_transformers import SentenceTransformer

    rows = load_rows(need=("description", "abstract", "caption", "caption_title"))
    if not rows:
        raise SystemExit("data/index.jsonl is empty; run pipeline/n4_publish.py first")
    smoke = len(rows) < SMOKE_BELOW
    queries = QUERIES[:a.limit_queries] if a.limit_queries else QUERIES
    print(f"{len(rows)} figures, {len(queries)} queries, k={a.k}"
          + ("   *** SMOKE TEST: too few figures for the rankers to separate ***" if smoke else ""), flush=True)

    m = SentenceTransformer(MODEL)
    full_text = [" ".join(flat(r.get(f)) for f in FULL_FIELDS) for r in rows]
    vfull = m.encode(full_text, batch_size=64, normalize_embeddings=True, show_progress_bar=False)
    vbin = ROOT / "data" / "vectors.bin"
    if vbin.exists():
        vs = np.frombuffer(vbin.read_bytes(), dtype=np.int8)
        if vs.size % len(rows):
            raise SystemExit("data/vectors.bin does not divide by the index length; re-run pipeline/embed.py")
        vstruct = vs.reshape(len(rows), -1).astype(np.float32) / 127.0
    else:
        print("data/vectors.bin missing: embedding the struct fields on the fly", flush=True)
        vstruct = m.encode([embed_text(r) for r in rows], batch_size=64, normalize_embeddings=True,
                           show_progress_bar=False)

    res = {k: {"useful": [], "topical": [], "ndcg": []} for k in RANKERS}
    per_query, cost, pool_sizes = [], 0.0, []
    for q in queries:
        qv = m.encode([QUERY_PREFIX + q], normalize_embeddings=True)[0]
        b = bm25(full_text, q)
        bn = b / max(b.max(), 1e-9)
        cs = vstruct @ qv
        scores = {"bm25-all": b, "emb-all": vfull @ qv, "emb-struct": cs,
                  "hybrid": 0.35 * bn + np.maximum(0, (cs - 0.45) / 0.4)}
        tops = {k: [int(i) for i in np.argsort(-s)[:a.k]] for k, s in scores.items()}
        pool = sorted({i for t in tops.values() for i in t})
        shown = pool[:]
        rng.shuffle(shown)                       # blind: judge order carries no ranker information
        rat_shown, c = judge(q, [rows[i] for i in shown], a.model)
        cost += c
        rat = {shown[j]: v for j, v in rat_shown.items() if j < len(shown)}
        pool_sizes.append(len(pool))
        miss = [i for i in pool if i not in rat]
        if miss:
            print(f"  judge skipped {len(miss)} of {len(pool)} candidates; scored 0", flush=True)
        ideal = sorted((rat.get(i, (0, 0))[0] for i in pool), reverse=True)[:a.k]
        row = {"query": q, "pool": len(pool), "per_ranker": {}}
        for k, t in tops.items():
            u = [rat.get(i, (0, 0))[0] for i in t]
            tp = [rat.get(i, (0, 0))[1] for i in t]
            res[k]["useful"].append(float(np.mean(u)))
            res[k]["topical"].append(float(np.mean(tp)))
            res[k]["ndcg"].append(dcg(u) / max(dcg(ideal), 1e-9))
            row["per_ranker"][k] = {"useful": round(float(np.mean(u)), 3),
                                    "topical": round(float(np.mean(tp)), 3),
                                    "ids": [rows[i]["id"] for i in t]}
        per_query.append(row)
        print(f"  {q[:62]:64s} " + "  ".join(f"{k}={row['per_ranker'][k]['useful']:.2f}" for k in RANKERS), flush=True)

    report = {
        "smoke_test": smoke,
        "note": (f"Only {len(rows)} figures were published when this ran -- far too few for the four "
                 "rankers to retrieve different things, so these numbers are a plumbing check, not an "
                 "evaluation. Re-run on the full corpus." if smoke else
                 "useful@5 well above topical@5 is the cross-topic result: the top hits do the job the "
                 "researcher asked for while being about other subjects."),
        "n_figures": len(rows), "n_queries": len(queries), "k": a.k,
        "mean_pool_size": round(float(np.mean(pool_sizes)), 1),
        "max_pool_size": a.k * len(RANKERS),
        "rankers": {k: {mt: round(float(np.mean(v)), 3) for mt, v in d.items()} for k, d in res.items()},
        "judge": {"model": a.model, "cost_usd": round(cost, 2)},
        "per_query": per_query,
    }
    for k in RANKERS:
        d = report["rankers"][k]
        report["rankers"][k]["useful_minus_topical"] = round(d["useful"] - d["topical"], 3)
    p = Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print(f"\n{'ranker':12s} {'useful@'+str(a.k):>9s} {'topical@'+str(a.k):>10s} {'nDCG@'+str(a.k):>8s} {'u-t':>6s}")
    for k in RANKERS:
        d = report["rankers"][k]
        print(f"{k:12s} {d['useful']:9.3f} {d['topical']:10.3f} {d['ndcg']:8.3f} {d['useful_minus_topical']:+6.3f}")
    print(f"\njudge cost ${cost:.2f}; wrote {p}")


if __name__ == "__main__":
    main()
