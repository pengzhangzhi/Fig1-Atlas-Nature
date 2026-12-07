"""Probe: is Figure 1 a conventionalised genre in this literature?

Three passes, mirroring how the ML atlas's role taxonomy was built, so the numbers are comparable:

  induce   each paper's Figure 1 described in free text, with a role name the model invents
  cluster  one call groups those free-text names into a candidate taxonomy
  label    every paper labelled twice, independently, with that taxonomy

The decision number is label agreement across the two runs. The ML roles scored 0.78 Jaccard /
100% primary agreement. If this lands near that, Figure 1 here is a genre with reusable templates
and the atlas transfers. If it lands near chance, it does not, and we stop.

Usage: python p1_probe.py induce|cluster|label --run a|b
"""
import argparse, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from common import CACHE, read_jsonl, write_jsonl

OUT = CACHE / "probe"
OUT.mkdir(exist_ok=True)

INDUCE = """You are studying how biologists and other life scientists design Figure 1 of a research paper.
This is Figure 1 of a published Nature Communications paper. Read the image first, then the context below.

Title: {title}
Abstract: {abstract}
Figure 1 caption title: {fig_title}
Figure 1 caption: {caption}
How the authors cite this figure in the text:
{mentions}

Describe what job this figure does for the paper. Do NOT use a fixed vocabulary: invent the name yourself.
Return ONLY JSON with keys:
  "role_name": 2-4 words naming the figure's rhetorical job, phrased so it could apply to a paper on a
     completely different subject (good: "study design overview", "mechanism schematic with first result";
     bad: "mouse tumour imaging", which names the topic rather than the job)
  "argues": ONE sentence (<= 20 words) saying what the figure asserts, topic-free where possible
  "contents": <= 25 words listing what is physically in it (panel count, schematics, micrographs, plots, maps, gels, structures)
  "panel_mix": list of 1-4 from ["schematic", "micrograph/photo", "quantitative plot", "map", "molecular structure",
     "gel/blot", "sequence/alignment", "table", "cartoon organism", "flow/consort diagram", "text only"]
  "is_design_only": true if the figure contains no results at all (pure schematic or workflow), else false
  "self_contained": true if the figure alone would let a reader state the paper's main claim, else false
"""

CLUSTER = """Below are {n} free-text descriptions of what Figure 1 does in {n} published life-science papers.
Each line is: role_name | argues | panel_mix

Induce a taxonomy of the RHETORICAL ROLES of Figure 1 in this literature. Rules:
- Group by the job the figure does for the argument, never by subject matter.
- Between 5 and 9 roles. Every role must cover at least 3 of the inputs; drop or merge long tails.
- Roles must be mutually distinguishable by someone looking only at the figure and its caption.
- Name each role in 1-3 words, and say what it looks like, so a labeller can apply it.

Inputs:
{items}

Return ONLY JSON: {{"roles": [{{"id": "kebab-case", "name": "Short Name",
  "argues": "what a figure of this role asserts, one line",
  "look": "what it looks like on the page, one line",
  "pick": "when an author should choose it, one line",
  "n_examples": <how many inputs fall here>}}],
  "unassigned": <count that fit nothing>, "notes": "one line on what surprised you"}}"""

LABEL = """You are labelling Figure 1 of a published life-science paper with its rhetorical role.
Read the figure image first, then the context.

Role taxonomy -- pick exactly one primary role, and a secondary only if the figure clearly does two jobs:
{roles}

Title: {title}
Abstract: {abstract}
Figure 1 caption: {caption}

Return ONLY JSON: {{"role": "<id>", "role2": "<id> or null", "confidence": 0-1,
  "claim": "one sentence, <= 20 words, what the figure argues, topic-free where possible"}}"""


def rows(n=None):
    r = [x for x in read_jsonl(CACHE / "work" / "fig1_natcommun.jsonl") if x["status"] == "ok"]
    r = [x for x in r if (CACHE / "figs" / f"{x['pmcid']}.jpg").exists()]
    r.sort(key=lambda x: x["pmcid"])
    return r[:n] if n else r


def claude(prompt, img=None, model="sonnet", tools=""):
    if img:
        prompt = prompt.replace("Read the image first", f"Use the Read tool to view the image at {img} first") \
                       .replace("Read the figure image first", f"Use the Read tool to view the figure image at {img} first")
        tools = "Read"
    r = subprocess.run(["claude", "-p", prompt, "--model", model, "--allowedTools", tools,
                        "--output-format", "json"], capture_output=True, text=True, timeout=900,
                       cwd=str(CACHE / "figs"))
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-500:])
    out = json.loads(r.stdout)
    m = re.search(r"\{.*\}", out["result"], re.S)
    if not m:
        raise ValueError(out["result"][:300])
    return json.loads(m.group(0)), out.get("total_cost_usd") or 0.0


def do_induce(a):
    todo = [r for r in rows(a.n) if not (OUT / f"induce_{r['pmcid']}.json").exists()]
    print(f"inducing on {len(todo)} papers", flush=True)
    cost = [0.0]

    def one(r):
        p = INDUCE.format(title=r["title"], abstract=(r.get("abstract") or "")[:2000],
                          fig_title=r["fig"].get("title") or "(none)",
                          caption=(r["fig"].get("caption") or "(none)")[:2000],
                          mentions="\n".join("- " + m for m in r.get("mentions") or [])[:2000])
        try:
            d, c = claude(p, img=f"{r['pmcid']}.jpg")
        except Exception as e:
            print("  fail", r["pmcid"], e, flush=True); return
        cost[0] += c
        (OUT / f"induce_{r['pmcid']}.json").write_text(json.dumps({**d, "pmcid": r["pmcid"]}, indent=1))
        print(f"  {r['pmcid']}  {d.get('role_name')}", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(one, todo))
    print(f"cost ${cost[0]:.2f}")


def do_cluster(a):
    ind = [json.loads(p.read_text()) for p in sorted(OUT.glob("induce_*.json"))]
    items = "\n".join(f"{d.get('role_name')} | {d.get('argues')} | {','.join(d.get('panel_mix') or [])}" for d in ind)
    d, c = claude(CLUSTER.format(n=len(ind), items=items), model="opus")
    (OUT / "taxonomy_v0.json").write_text(json.dumps(d, indent=1))
    print(json.dumps(d, indent=1)); print(f"cost ${c:.2f}")


def roles_block(tax):
    return "\n".join(f"- `{r['id']}` ({r['name']}): argues {r['argues']}; looks like {r['look']}" for r in tax["roles"])


def do_label(a):
    tax = json.loads((OUT / "taxonomy_v0.json").read_text())
    rb = roles_block(tax)
    todo = [r for r in rows(a.n) if not (OUT / f"label{a.run}_{r['pmcid']}.json").exists()]
    print(f"labelling run {a.run} on {len(todo)} papers", flush=True)
    cost = [0.0]

    def one(r):
        p = LABEL.format(roles=rb, title=r["title"], abstract=(r.get("abstract") or "")[:1500],
                         caption=(r["fig"].get("caption") or "(none)")[:1500])
        try:
            d, c = claude(p, img=f"{r['pmcid']}.jpg")
        except Exception as e:
            print("  fail", r["pmcid"], e, flush=True); return
        cost[0] += c
        (OUT / f"label{a.run}_{r['pmcid']}.json").write_text(json.dumps({**d, "pmcid": r["pmcid"]}, indent=1))

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(one, todo))
    print(f"cost ${cost[0]:.2f}")


def do_score(a):
    import collections
    A = {p.stem[len("labela_"):]: json.loads(p.read_text()) for p in OUT.glob("labela_*.json")}
    B = {p.stem[len("labelb_"):]: json.loads(p.read_text()) for p in OUT.glob("labelb_*.json")}
    ids = sorted(set(A) & set(B))
    jac, prim = [], []
    for i in ids:
        sa = {A[i]["role"]} | ({A[i]["role2"]} if A[i].get("role2") else set())
        sb = {B[i]["role"]} | ({B[i]["role2"]} if B[i].get("role2") else set())
        jac.append(len(sa & sb) / len(sa | sb)); prim.append(A[i]["role"] == B[i]["role"])
    dist = collections.Counter(A[i]["role"] for i in ids)
    conf = sum(A[i].get("confidence") or 0 for i in ids) / max(len(ids), 1)
    print(f"{len(ids)} papers labelled twice")
    print(f"  jaccard        {sum(jac)/len(jac):.3f}")
    print(f"  primary agrees {sum(prim)/len(prim):.0%}")
    print(f"  mean confidence {conf:.2f}")
    print("  role distribution (run a):")
    for k, n in dist.most_common():
        print(f"    {k:28s} {n:3d}  {n/len(ids):5.1%}")
    ind = [json.loads(p.read_text()) for p in OUT.glob("induce_*.json")]
    print(f"  design-only figures: {sum(1 for d in ind if d.get('is_design_only'))}/{len(ind)}")
    print(f"  self-contained:      {sum(1 for d in ind if d.get('self_contained'))}/{len(ind)}")
    pm = collections.Counter(x for d in ind for x in d.get("panel_mix") or [])
    print("  panel mix:", ", ".join(f"{k} {v}" for k, v in pm.most_common()))
    (OUT / "score.json").write_text(json.dumps(
        {"n": len(ids), "jaccard": round(sum(jac)/len(jac), 3), "primary": round(sum(prim)/len(prim), 3),
         "dist": dict(dist), "panel_mix": dict(pm)}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["induce", "cluster", "label", "score"])
    ap.add_argument("--run", default="a", choices=["a", "b"])
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("-n", type=int, default=80, help="how many papers the probe runs on")
    a = ap.parse_args()
    {"induce": do_induce, "cluster": do_cluster, "label": do_label, "score": do_score}[a.step](a)
