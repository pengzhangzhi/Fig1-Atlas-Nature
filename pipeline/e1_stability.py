"""Evaluation 1: how stable are the labels? Compare two independent annotation runs of the same
figures, each a directory of <PMCID>.json files written by pipeline/n3_annotate.py.

Axes compared
  role              mean Jaccard of the role SET {role, role2}, plus how often `role` itself agrees
  panel_mix         mean Jaccard of the panel vocabulary, plus how often the first panel agrees
  style             same, as a secondary check
  evidence_in_figure / self_contained   booleans: agreement is the only meaningful number, so
                    Jaccard and primary agreement are both just the match rate

A set-Jaccard on role rewards a run that agrees on the primary and merely differs on whether a
secondary role was worth recording, which is the disagreement we care least about; `primary_agree`
is the strict number to quote.

  python pipeline/e1_stability.py /work/zp70/fig1-nature-cache/ann /work/zp70/fig1-nature-cache/ann_haiku
  -> docs/eval/stability.json
"""
import argparse, json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "eval" / "stability.json"
SET_AXES = {"role": ("role", "role2"), "panel_mix": ("panel_mix",), "style": ("style",)}
BOOL_AXES = ["evidence_in_figure", "self_contained"]


def jac(a, b):
    a, b = set(a), set(b)
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def labels(rec, keys):
    """Flatten one axis to an ordered label list; the first element is the primary."""
    out = []
    for k in keys:
        v = rec.get(k)
        for x in (v if isinstance(v, (list, tuple)) else [v]):
            if x not in (None, "", "null") and x not in out:
                out.append(x)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a", help="first annotation directory")
    ap.add_argument("b", help="second annotation directory")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    A, B = Path(a.a), Path(a.b)
    for d in (A, B):
        if not d.is_dir():
            raise SystemExit(f"not a directory: {d}")
    ids = sorted({p.stem for p in A.glob("*.json")} & {p.stem for p in B.glob("*.json")})
    if not ids:
        raise SystemExit(f"no shared <PMCID>.json files between {A} and {B}")

    res, confusion, models = {}, Counter(), {A.name: Counter(), B.name: Counter()}
    for i in ids:
        x = json.loads((A / f"{i}.json").read_text())
        y = json.loads((B / f"{i}.json").read_text())
        models[A.name][x.get("model")] += 1
        models[B.name][y.get("model")] += 1
        for ax, keys in SET_AXES.items():
            lx, ly = labels(x, keys), labels(y, keys)
            if not lx and not ly:
                continue
            res.setdefault(ax, []).append((jac(lx, ly), (lx[:1] or [None])[0] == (ly[:1] or [None])[0]))
        for ax in BOOL_AXES:
            if ax in x and ax in y:
                same = float(bool(x[ax]) == bool(y[ax]))
                res.setdefault(ax, []).append((same, bool(same)))
        if x.get("role") != y.get("role"):
            confusion[f"{x.get('role')} -> {y.get('role')}"] += 1

    report = {"a": str(A), "b": str(B), "n_figures": len(ids),
              "n_only_a": len(list(A.glob("*.json"))) - len(ids),
              "n_only_b": len(list(B.glob("*.json"))) - len(ids),
              "models": {k: dict(v) for k, v in models.items()}, "axes": {}}
    print(f"{len(ids)} figures compared  ({A.name} vs {B.name})")
    for ax, v in res.items():
        d = {"n": len(v), "jaccard": round(sum(j for j, _ in v) / len(v), 3),
             "primary_agree": round(sum(bool(p) for _, p in v) / len(v), 3)}
        report["axes"][ax] = d
        print(f"  {ax:20s} n={d['n']:4d}  jaccard={d['jaccard']:.3f}  primary agrees={d['primary_agree']:.1%}")
    report["role_confusion"] = dict(confusion.most_common())
    if confusion:
        print("  most common role disagreements (a -> b):")
        for k, n in confusion.most_common(8):
            print(f"    {n:3d}  {k}")
    p = Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(report, indent=1))
    print(f"wrote {p}")


if __name__ == "__main__":
    main()
